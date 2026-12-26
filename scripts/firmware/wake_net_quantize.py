#!/usr/bin/env python3
""""Rehber" ağının (scripts/tests/wake_net.py) saatte koşan tam sayı sürümü.

Şema SoundClassifierInt8.h ile aynı: ağırlıklar çıkış kanalı başına simetrik int8, etkinleştirmeler kanal başına ölçekli
uint8, biriktirici int32, katman arası acc * mult / 2^shift. Ölçekler eğitim konuşmacılarının seslerinden seçilir
(--calib söz, gürültülü ve gürültüsüz); dev ve blind konuşmacıları açılmaz.
  .tools/sound-ml/bin/python scripts/firmware/wake_net_quantize.py --net .tools/wake-models/rehber_net.npz --header
--header: firmware/sensors/WakeWordWeightsInt8.h ve tests/media/wake_word_net_fixture.h (C++ testinin beklediği tam sayılar).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _p in ('scripts/firmware', 'scripts/hardware', 'scripts/tests'):
    sys.path.insert(0, str(ROOT / _p))
import sound_features as SF  # noqa: E402
import sound_model_export as X  # noqa: E402
import sound_model_quantize as Q  # noqa: E402
from wake_word import WakeNet  # noqa: E402

HEADER = ROOT / 'firmware/sensors/WakeWordWeightsInt8.h'
FIXTURE = ROOT / 'tests/media/wake_word_net_fixture.h'
FIXTURE_FRAMES, FIXTURE_SEEDS = 128, (11, 2026)
CALIB_SEED = 20261224


def layers(net):
    z = net.z
    out = [('conv', 2, z['stem_w'], z['stem_b'])]
    for i, s in enumerate(net.strides):
        out += [('dw', s, z[f'dw{i}_w'], z[f'dw{i}_b']), ('pw', 1, z[f'pw{i}_w'], z[f'pw{i}_b'])]
    return [(k, s, w.astype(np.float64), b.astype(np.float64)) for k, s, w, b in out]


def activations(net, mel):
    """The scaled input and every layer's ReLU output of the float network, (c, t * f)."""
    x = ((mel - net.z['mean']) * net.z['inv_std'])[None].astype(np.float32)
    yield x.reshape(1, -1)
    for kind, s, w, b in layers(net):
        if kind == 'pw':
            c, t, f = x.shape
            x = np.maximum(w[:, :, 0, 0].astype(np.float32) @ x.reshape(c, -1) + b[:, None].astype(np.float32), 0).reshape(-1, t, f)
        else:
            x = net._conv(x, w.astype(np.float32), b.astype(np.float32), s)
        yield x.reshape(len(x), -1)


def calibration(n):
    """Log-mels of training speakers, two in three with an everyday sound or another voice behind them."""
    import wake_voice_bank as bank
    rng = np.random.default_rng(CALIB_SEED)
    files = sorted((bank.BANK / 'train').glob('*.npz')) + sorted((bank.BANK / 'mass').glob('*.npz'))
    noise = [p for p in sorted((ROOT / '.tools/datasets/esc50/pcm16k/kaiser80-v1').glob('*.s16')) if p.name[0] in '1234']
    per, out = -(-n // len(files)), []
    for p in files:
        with np.load(p, allow_pickle=False) as z:
            a, o = z['audio'], z['offsets']
        for i in rng.choice(len(o) - 1, min(per, len(o) - 1), replace=False):
            x = a[o[i]:o[i + 1]].astype(np.float64)
            x = np.concatenate([np.zeros(SF.HOP * 40), x, np.zeros(SF.HOP * 30)])
            if rng.random() < 0.67:
                y = np.fromfile(noise[rng.integers(len(noise))], '<i2').astype(np.float64)
                y = np.resize(y, len(x))
                x = x + y * np.sqrt((x ** 2).mean() / max((y ** 2).mean(), 1.0) / 10 ** (rng.uniform(0, 20) / 10))
            x = x / max(np.abs(x).max(), 1) * 32767 * 10 ** (rng.uniform(-34, -1) / 20) + rng.normal(0, 8, len(x))
            out.append(SF.logmel(np.clip(np.round(x), -32768, 32767)).astype(np.float32))
    return out[:n]


def quantize(net, mels):
    taps = None
    for m in mels:
        got = [np.abs(a) for a in activations(net, m)]
        taps = [[a] for a in got] if taps is None else [t + [a] for t, a in zip(taps, got)]
    top = [np.percentile(np.concatenate(t, axis=1), Q.PERCENTILE, axis=1) for t in taps]
    s_in = float(top[0][0]) / 127
    s_act = [np.maximum(v, v.max() * 1e-2) / 255 for v in top[1:]]
    q = {'in_mean': net.z['mean'].astype(np.float32), 'in_scale': (net.z['inv_std'].astype(np.float64) / s_in).astype(np.float32), 'layers': []}
    prev = np.full(1, s_in)
    for (kind, stride, w, b), s_out in zip(layers(net), s_act):
        if kind == 'dw':
            carry = prev
        else:
            w, carry = w * prev.reshape(1, -1, 1, 1), 1.0
        s_w = np.maximum(np.abs(w).reshape(len(w), -1).max(1), 1e-12) / 127
        bq = np.round(b / (s_w * carry)).astype(np.int64)
        assert np.abs(bq).max() < 2 ** 30
        ms = [Q.fixed_point(v) for v in s_w * carry / s_out]
        q['layers'].append({'kind': kind, 'stride': stride, 'w': np.clip(np.round(w / s_w.reshape(-1, 1, 1, 1)), -127, 127).astype(np.int8),
                            'b': bq.astype(np.int32), 'mult': np.array([m for m, _ in ms], np.int32), 'shift': np.array([s for _, s in ms], np.uint8)})
        prev = s_out
    fw = net.z['fc_w'].astype(np.float64) * prev
    s_w = np.abs(fw).max(1) / 127
    q.update(fc_w=np.clip(np.round(fw / s_w[:, None]), -127, 127).astype(np.int8), fc_scale=s_w.astype(np.float32),
             fc_b=net.z['fc_b'].astype(np.float32), pool=net.pool)
    return q


class Int8Net(WakeNet):
    """WakeNet with the integer arithmetic of firmware/sensors/WakeWordNet.h: same scores as the watch."""

    def __init__(self, net, q):
        super().__init__(net.z)
        self.threshold, self.q = net.threshold, q

    def accumulators(self, mel):
        q = self.q
        x = (np.float32(mel) - q['in_mean']) * q['in_scale']
        x = np.clip(np.where(x >= 0, np.floor(x + np.float32(0.5)), np.ceil(x - np.float32(0.5))), -127, 127).astype(np.int64)[:, :, None]
        for L in q['layers']:
            w = L['w'].astype(np.int64)
            if L['kind'] == 'pw':
                acc = x @ w[:, :, 0, 0].T
            else:
                s, (t, f, c) = L['stride'], x.shape
                to, fo = (t - 3) // s + 1, (f - 1) // s + 1
                xp = np.pad(x, ((0, 0), (1, 1), (0, 0)))
                acc = sum(xp[kt:kt + s * to:s, kf:kf + s * fo:s][:to, :fo] * w[:, 0, kt, kf] for kt in range(3) for kf in range(3))
            x = Q.requant(acc + L['b'].astype(np.int64), L['mult'], L['shift'])
        col = x.sum(1)                                                         # (columns, channels)
        self.cells = x.shape[1] * q['pool']
        return np.stack([col[i:i + q['pool']].sum(0) for i in range(len(col) - q['pool'] + 1)]) @ q['fc_w'][0].astype(np.int64)

    def logits(self, mel):
        if len(mel) < self.rf:
            return np.zeros(0, np.float32)
        acc = self.accumulators(mel)
        return acc.astype(np.float32) * (self.q['fc_scale'][0] / np.float32(self.cells)) + self.q['fc_b'][0]


def write_header(net, q, meta):
    w, b, m, s = Q.flat(q)
    mid = 'rehber-' + hashlib.sha256(w.tobytes() + b.tobytes() + m.tobytes() + s.tobytes()).hexdigest()[:12]
    outs = [len(L['w']) for L in q['layers'] if L['kind'] == 'pw']
    size = w.nbytes + b.nbytes + m.nbytes + s.nbytes + 2 * 4 * SF.MELS
    HEADER.write_text(f"""#pragma once
// GENERATED by scripts/firmware/wake_net_quantize.py -- do not edit by hand.
// The "Rehber" network of scripts/tests/wake_net.py in whole numbers ({size} bytes of tables). Trained on synthetic
// Turkish voices only (wake_voice_bank.py) with ESC-50 (Piczak 2015, CC BY-NC 3.0) as background; no recording of a person.
// Layout and arithmetic: WakeWordNet.h.
#include <cstddef>
#include <cstdint>

namespace rehber::sensors::wake_model {{

constexpr char kModelId[] = "{mid}";
constexpr int kMels = {SF.MELS}, kStem = {len(q['layers'][0]['w'])}, kNumBlocks = {len(outs)}, kPool = {q['pool']};
constexpr int kBlockOut[kNumBlocks] = {{{', '.join(map(str, outs))}}};
constexpr int kBlockStride[kNumBlocks] = {{{', '.join(map(str, net.strides))}}};
constexpr float kThreshold = {net.watch:.4f}f;
constexpr float kFcScale = {X.fmt_floats(q['fc_scale']).strip().rstrip(',')};
constexpr float kFcBias = {X.fmt_floats(q['fc_b']).strip().rstrip(',')};
constexpr size_t kWeightCount = {len(w)};
constexpr size_t kChannelCount = {len(b)};
inline constexpr float kInMean[kMels] = {{
{X.fmt_floats(q['in_mean'])}
}};
inline constexpr float kInScale[kMels] = {{
{X.fmt_floats(q['in_scale'])}
}};
inline constexpr int32_t kBias[kChannelCount] = {{
{Q.fmt_ints(b, 12)}
}};
inline constexpr int32_t kMult[kChannelCount] = {{
{Q.fmt_ints(m, 10)}
}};
inline constexpr uint8_t kShift[kChannelCount] = {{
{Q.fmt_ints(s, 30)}
}};
alignas(4) inline constexpr int8_t kWeights[kWeightCount] = {{
{Q.fmt_ints(w, 26)}
}};

}}  // namespace rehber::sensors::wake_model
""")
    i8 = Int8Net(net, q)
    rows = [i8.accumulators(SF.lcg_mel_window(s, FIXTURE_FRAMES)) for s in FIXTURE_SEEDS]
    sig = np.concatenate([SF.lcg_signal(1, 60, 5), SF.lcg_signal(0, 40, 6)])
    p = 1 / (1 + np.exp(-i8.logits(SF.logmel(sig).astype(np.float32))))
    FIXTURE.write_text(f"""#pragma once
// GENERATED by scripts/firmware/wake_net_quantize.py -- do not edit by hand.
// What the integer reference (numpy) gives for {mid}: the C++ network must give the same integers.
#include <cstdint>

namespace wake_word_net_fixture {{

constexpr char kModelId[] = "{mid}";
constexpr int kFrames = {FIXTURE_FRAMES}, kScores = {len(rows[0])}, kFirst = {net.rf}, kHop = {net.hop};
constexpr uint32_t kSeeds[] = {{{', '.join(f'{s}u' for s in FIXTURE_SEEDS)}}};
constexpr int32_t kAcc[{len(rows)}][kScores] = {{
{chr(10).join('    {' + ', '.join(str(int(v)) for v in r) + '},' for r in rows)}
}};
// sound_features.lcg_signal(1, 60, 5) then (0, 40, 6) through LogMel: the probabilities
constexpr int kE2eScores = {len(p)};
constexpr float kE2eProbs[kE2eScores] = {{
{X.fmt_floats(p)}
}};

}}  // namespace wake_word_net_fixture
""")
    print(f'{HEADER.name}: {mid}, {size} bayt; {meta}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--net', type=Path, required=True)
    ap.add_argument('--calib', type=int, default=600)
    ap.add_argument('--header', action='store_true')
    a = ap.parse_args()
    net = WakeNet.load(a.net)
    mels = calibration(a.calib)
    q = quantize(net, mels)
    i8 = Int8Net(net, q)
    d = np.concatenate([1 / (1 + np.exp(-i8.logits(m))) - 1 / (1 + np.exp(-net.logits(m))) for m in mels[:150]])
    print(f'{len(d)} puan: tam sayı ile ondalık arasındaki fark ortalama {np.abs(d).mean():.4f}, en çok {np.abs(d).max():.3f}')
    if a.header:
        write_header(net, q, json.dumps({'calib': len(mels)}))


if __name__ == '__main__':
    main()
