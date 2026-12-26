#!/usr/bin/env python3
"""Ses modelinin int8 sürümünü üretir (eğitim sonrası nicemleme; yeniden eğitim yok).

Şema (firmware/sensors/SoundClassifierInt8.h ile aynı tam sayı aritmetiği):
- Ağırlıklar: çıkış kanalı başına simetrik int8 (ölçek = en büyük |w| / 127).
- Etkinleştirmeler: kanal başına bir ölçek. Girdi simetrik int8; ReLU çıktıları uint8 (sıfır noktası 0).
  Derinlemesine katman kanalları karıştırmadığı için ölçek çarpana, noktasal ve son katmanda ağırlığa girer;
  cihazdaki aritmetik değişmez, yalnız tablolar değişir.
- Biriktirici int32. Sonraki katmana geçiş: acc * mult / 2^shift, yarım yukarı yuvarlama, 0..255'e kırpma.
- Havuz toplamı int32. Son katmanın ağırlıkları int8, logit float (11 çarpma).
Etkinleştirme ölçekleri eğitimdeki artırılmış pencerelerden seçilir (`--calib` pencere; CV modelinde yalnız o
bölünmenin eğitim katları). Belirlenimci: aynı model ve tohum aynı dosyayı verir.

  --blob OUT    değerlendirme koşturucusu için ikili dosya (sound_model_eval.py --int8 bunu kendisi çağırır)
  --header      firmware/sensors/SoundModelWeightsInt8.h ve tests/media/sound_model_int8_fixture.h

Çalıştırma:
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_quantize.py \\
      --model .tools/datasets/sound-models/final1/final.pt --header
"""
import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_features as SF  # noqa: E402
import sound_ml_common as C  # noqa: E402
import sound_model_export as X  # noqa: E402
import sound_model_train as T  # noqa: E402

HEADER = C.ROOT / 'firmware/sensors/SoundModelWeightsInt8.h'
FIXTURE = C.ROOT / 'tests/media/sound_model_int8_fixture.h'
MAGIC = 0x38514E53  # "SNQ8"
CALIB_SEED = 20261220
PERCENTILE = 99.99   # activation scale: this percentile of the calibration values (rare spikes saturate)


def folded_layers(model):
    """[(kind, stride, w (out-channel first), b)] with BatchNorm folded, in network order."""
    w, b = X.fold_bn(model.stem.weight, model.bn0)
    out = [('conv', 2, w.numpy().astype(np.float64), b.numpy().astype(np.float64))]
    for blk, (_, st) in zip(model.blocks, T.BLOCKS):
        w, b = X.fold_bn(blk.dw.weight, blk.bn1)
        out.append(('dw', st, w.numpy().astype(np.float64), b.numpy().astype(np.float64)))
        w, b = X.fold_bn(blk.pw.weight, blk.bn2)
        out.append(('pw', 1, w.numpy().astype(np.float64), b.numpy().astype(np.float64)))
    return out


@torch.no_grad()
def activation_scales(model, windows):
    """Scale of the input (int8) and, per channel, of every ReLU output (uint8)."""
    taps = []
    hooks = []

    def tap(_, __, y):
        taps.append(torch.relu(y).numpy().transpose(1, 0, 2, 3).reshape(y.shape[1], -1))
    hooks.append(model.bn0.register_forward_hook(tap))
    for blk in model.blocks:
        hooks.append(blk.bn1.register_forward_hook(tap))
        hooks.append(blk.bn2.register_forward_hook(tap))
    vals = None
    x_in = []
    for i in range(0, len(windows), 256):
        taps.clear()
        xb = torch.from_numpy(windows[i:i + 256])
        x_in.append(((xb - model.mean) * model.inv_std).abs().numpy().ravel())
        model(xb)
        vals = [[v] for v in taps] if vals is None else [a + [v] for a, v in zip(vals, taps)]
    for h in hooks:
        h.remove()
    s_in = float(np.percentile(np.concatenate(x_in), PERCENTILE)) / 127.0
    act = []
    for v in vals:
        top = np.percentile(np.concatenate(v, axis=1), PERCENTILE, axis=1)
        act.append(np.maximum(top, top.max() * 1e-2) / 255.0)   # a (nearly) dead channel keeps a sane scale
    return s_in, act


def fixed_point(m):
    """m -> (mult, shift) with mult in [2^30, 2^31) and m ~ mult / 2^shift."""
    shift = 0
    while m < (1 << 30):
        m *= 2.0
        shift += 1
    mult = int(round(m))
    if mult == 1 << 31:
        mult, shift = 1 << 30, shift - 1
    assert 1 <= shift <= 62, (m, shift)
    return mult, shift


def quantize(model, windows):
    s_in, s_act = activation_scales(model, windows)
    layers = folded_layers(model)
    q = {'in_mean': model.mean.numpy().astype(np.float32),
         'in_scale': (model.inv_std.numpy().astype(np.float64) / s_in).astype(np.float32), 'layers': []}
    prev = np.full(1, s_in)                                # scale of every input channel of the layer
    for (kind, stride, w, b), s_out in zip(layers, s_act):
        if kind == 'dw':
            carry = prev                                   # one input channel per output channel
        else:
            w = w * prev.reshape(1, -1, 1, 1)              # channels are summed: scale them in the weight
            carry = 1.0
        s_w = np.maximum(np.abs(w).reshape(len(w), -1).max(1), 1e-12) / 127.0
        wq = np.clip(np.round(w / s_w.reshape(-1, 1, 1, 1)), -127, 127).astype(np.int8)
        bq = np.round(b / (s_w * carry)).astype(np.int64)
        assert np.abs(bq).max() < 2 ** 30
        ms = [fixed_point(v) for v in s_w * carry / s_out]
        q['layers'].append({'kind': kind, 'stride': stride, 'w': wq, 'b': bq.astype(np.int32),
                            'mult': np.array([m for m, _ in ms], np.int32),
                            'shift': np.array([s for _, s in ms], np.uint8)})
        prev = s_out
    fw = model.fc.weight.detach().numpy().astype(np.float64) * prev
    s_w = np.abs(fw).max(1) / 127.0
    q['fc_w'] = np.clip(np.round(fw / s_w[:, None]), -127, 127).astype(np.int8)
    q['fc_scale'] = s_w.astype(np.float32)                 # per pooled mean; the device divides the sum by t*f
    q['fc_b'] = model.fc.bias.detach().numpy().astype(np.float32)
    return q


# ------------------------------------------------------------------ integer reference

def requant(acc, mult, shift):
    v = acc.astype(np.int64) * mult.astype(np.int64)
    v = (v + (np.int64(1) << (shift.astype(np.int64) - 1))) >> shift.astype(np.int64)
    return np.clip(v, 0, 255)


def int8_logits(q, window):
    """One window through the integer network, channels last; the C++ header must give the same integers."""
    x = np.float32(window) - q['in_mean']
    x = x * q['in_scale']                                  # float32, like the device
    x = np.clip(np.where(x >= 0, np.floor(x + np.float32(0.5)), np.ceil(x - np.float32(0.5))), -127, 127)
    x = x.astype(np.int64)[:, :, None]
    for L in q['layers']:
        t, f, c = x.shape
        st = L['stride']
        if L['kind'] == 'pw':
            acc = x @ L['w'][:, :, 0, 0].astype(np.int64).T
        else:
            to, fo = (t + 2 - 3) // st + 1, (f + 2 - 3) // st + 1
            xp = np.zeros((t + 2, f + 2, c), np.int64)
            xp[1:-1, 1:-1] = x
            w = L['w'].astype(np.int64)                    # (out, 1, 3, 3)
            acc = np.zeros((to, fo, len(w)), np.int64)
            for kt in range(3):
                for kf in range(3):
                    acc += xp[kt:kt + st * to:st, kf:kf + st * fo:st][:to, :fo] * w[:, 0, kt, kf]
        x = requant(acc + L['b'].astype(np.int64), L['mult'], L['shift'])
    s = x.reshape(-1, x.shape[2]).sum(0)
    acc = q['fc_w'].astype(np.int64) @ s
    n = np.float32(1.0) / np.float32(x.shape[0] * x.shape[1])
    return acc.astype(np.float32) * (q['fc_scale'] * n) + q['fc_b'], acc


def flat(q):
    """Device order: int8 weights, int32 bias / mult, uint8 shift, per layer; then the float tables."""
    w, b, m, s = [], [], [], []
    for L in q['layers']:
        if L['kind'] == 'pw':
            w.append(L['w'].reshape(-1))                                       # [co][ci]
        else:
            w.append(np.transpose(L['w'], (2, 3, 1, 0)).reshape(-1))            # [kt][kf][c]
        b.append(L['b'])
        m.append(L['mult'])
        s.append(L['shift'])
    w.append(q['fc_w'].reshape(-1))
    return (np.concatenate(w).astype(np.int8), np.concatenate(b).astype(np.int32), np.concatenate(m).astype(np.int32),
            np.concatenate(s).astype(np.uint8))


def nbytes(q):
    w, b, m, s = flat(q)
    return (w.nbytes + b.nbytes + m.nbytes + s.nbytes + q['in_mean'].nbytes + q['in_scale'].nbytes +
            q['fc_scale'].nbytes + q['fc_b'].nbytes)


def write_blob(q, path):
    w, b, m, s = flat(q)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'wb') as f:
        np.array([MAGIC, len(w), len(b)], '<u4').tofile(f)
        for a in (q['in_mean'], q['in_scale'], q['fc_scale'], q['fc_b']):
            a.astype('<f4').tofile(f)
        b.astype('<i4').tofile(f)
        m.astype('<i4').tofile(f)
        s.tofile(f)
        w.tofile(f)


def calibration_windows(train_folds, n):
    pool = T.Pool(train_folds, train_folds)
    rng = np.random.default_rng(CALIB_SEED)
    return np.stack([T.make_sample(pool, rng)[0] for _ in range(n)])


def fmt_ints(a, per_line):
    return '\n'.join('    ' + ', '.join(str(int(v)) for v in a[i:i + per_line]) + ','
                     for i in range(0, len(a), per_line))


def write_header(q, float_id):
    w, b, m, s = flat(q)
    digest = hashlib.sha256(w.tobytes() + b.tobytes() + m.tobytes() + s.tobytes()).hexdigest()[:12]
    txt = f"""#pragma once
// GENERATED by scripts/firmware/sound_model_quantize.py -- do not edit by hand.
// int8 version of model {float_id} (post-training quantisation, per-output-channel symmetric weights;
// activation scales from {{calib}} augmented training windows). Same data and licence note as SoundModelWeights.h:
// trained on ESC-50 (CC BY-NC 3.0). {nbytes(q)} bytes of tables (float32: {T.model_cost()[1] * 4}).
// Layout and arithmetic: SoundClassifierInt8.h.
#include <cstddef>
#include <cstdint>

namespace rehber::sensors::sound_model_int8 {{

constexpr char kModelId[] = "{float_id}-int8-{digest}";
constexpr char kFloatModelId[] = "{float_id}";
constexpr size_t kWeightCount = {len(w)};
constexpr size_t kChannelCount = {len(b)};
inline constexpr float kInMean[{SF.MELS}] = {{
{X.fmt_floats(q['in_mean'])}
}};
inline constexpr float kInScale[{SF.MELS}] = {{
{X.fmt_floats(q['in_scale'])}
}};
inline constexpr float kFcScale[{len(C.LABELS)}] = {{
{X.fmt_floats(q['fc_scale'])}
}};
inline constexpr float kFcBias[{len(C.LABELS)}] = {{
{X.fmt_floats(q['fc_b'])}
}};
inline constexpr int32_t kBias[kChannelCount] = {{
{fmt_ints(b, 12)}
}};
inline constexpr int32_t kMult[kChannelCount] = {{
{fmt_ints(m, 10)}
}};
inline constexpr uint8_t kShift[kChannelCount] = {{
{fmt_ints(s, 30)}
}};
alignas(4) inline constexpr int8_t kWeights[kWeightCount] = {{
{fmt_ints(w, 26)}
}};

}}  // namespace rehber::sensors::sound_model_int8
"""
    return txt, f'{float_id}-int8-{digest}'


def write_fixture(q, model, model_id):
    """Integer reference outputs for the C++ parity test: exact FC accumulators + logits."""
    wins = [SF.lcg_mel_window(s) for s in X.FIXTURE_SEEDS]
    sig = np.concatenate([SF.lcg_signal(1, 30, X.E2E_SEED), SF.lcg_signal(0, 30, X.E2E_SEED + 1)])
    wins.append(SF.logmel(sig).astype(np.float32)[-C.WINDOW_FRAMES:])
    res = [int8_logits(q, w) for w in wins]
    acc = '\n'.join('    {' + ', '.join(str(int(v)) for v in a) + '},' for _, a in res)
    txt = f"""#pragma once
// GENERATED by scripts/firmware/sound_model_quantize.py -- do not edit by hand.
// Output accumulators of the integer reference (numpy) for {model_id}: the C++ network must give the
// same integers. Windows 0-{len(X.FIXTURE_SEEDS) - 1}: lcg_mel_window(seed), seeds as in sound_model_fixture.h.
#include <cstdint>

namespace sound_model_int8_fixture {{

constexpr char kModelId[] = "{model_id}";
constexpr int32_t kAcc[{len(X.FIXTURE_SEEDS)}][{len(C.LABELS)}] = {{
{chr(10).join(acc.splitlines()[:len(X.FIXTURE_SEEDS)])}
}};

}}  // namespace sound_model_int8_fixture
"""
    FIXTURE.write_text(txt)
    print(f'wrote {FIXTURE}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--model', type=Path, required=True)
    ap.add_argument('--train-folds', default='1,2,3,4,5', help='folds the model was trained on (calibration data)')
    ap.add_argument('--calib', type=int, default=3000, help='calibration windows')
    ap.add_argument('--blob', type=Path)
    ap.add_argument('--header', action='store_true')
    ap.add_argument('--threads', type=int, default=4)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    model = X.load_model(args.model)
    folds = [int(v) for v in args.train_folds.split(',')]
    wins = calibration_windows(folds, args.calib)
    q = quantize(model, wins)
    fl = T.predict(model, wins)
    n = min(len(wins), 400)
    lg = np.stack([int8_logits(q, w)[0] for w in wins[:n]])
    pr = np.exp(lg - lg.max(1, keepdims=True))
    pr /= pr.sum(1, keepdims=True)
    print(f'{args.model}: {nbytes(q)} bytes; {n} calibration windows: top-1 agreement '
          f'{np.mean(pr.argmax(1) == fl[:n].argmax(1)):.4f}, mean |dp| {np.abs(pr - fl[:n]).mean():.5f}, '
          f'max |dp| {np.abs(pr - fl[:n]).max():.3f}')
    if args.blob:
        write_blob(q, args.blob)
        print(f'wrote {args.blob}')
    if args.header:
        digest = hashlib.sha256(X.flatten(model).tobytes()).hexdigest()[:12]
        txt, mid = write_header(q, f'{args.model.parent.name}-{digest}')
        HEADER.write_text(txt.replace('{calib}', str(args.calib)))
        print(f'wrote {HEADER} (id {mid})')
        write_fixture(q, model, mid)


if __name__ == '__main__':
    main()
