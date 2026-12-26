#!/usr/bin/env python3
"""Bileklikteki ses sınıflandırıcısını eğitir (log-mel + küçük DS-CNN, 11 çıktı).

Çıktılar (Other + DoorKnock, Cough, BabyCry, Dog, Cat, WaterRunning, Beep, GlassBreak, Siren, CarHorn) ve
ESC-50 eşlemesi `sound_ml_common.py`'dedir. Girdi: 1 s'lik bağlam (50 adım × 40 mel), `sound_features.py`
(LogMel.h'nin numpy ikizi) ile.

Kipler:
  --cv      5 katlı çapraz doğrulama. Test katı k için doğrulama katı v = k mod 5 + 1, eğitim kalan 3 kat.
            Test katı ne eğitimde ne eşik seçiminde kullanılır. Eşikler (sınıf başına olasılık eşiği ve
            "3 pencerenin k'sı") doğrulama katında seçilir. Gürültü karıştırma için arka plan sesleri ve
            konuşma da yalnız eğitim katlarından gelir.
  --final   Gönderilen model: bütün katlarla, aynı ayarlarla eğitilir. Eşikler CV'de seçilen eşiklerin
            sınıf başına ortancasıdır (sound_model_export.py yazar).

Artırma (her örnek için, belirlenimci tohumla): rastgele kazanç −20…+12 dB (int16'ya kırpılarak), zaman
kaydırma (olay penceresinin rastgele yerinde), ESC-50 ortam sesleriyle (yağmur, rüzgâr, motor, tren, ateş,
dalga, uçak, helikopter, süpürge, çamaşır makinesi, böcek) 0–20 dB SNR'de karıştırma, arka planda konuşma,
rastgele EQ/eğim (bilek mikrofonunun bilinmeyen tepkisi), ±%8 hız (konuşmada ±%25, perde değişimi),
mikrofon öz gürültüsü.

İsteğe bağlı denemeler (20 Ara 2026; varsayılan hepsi kapalı = gönderilen modelin tarifi). Sonuçlar:
firmware/sensors/README.md. ESC-50'nin bütün katları daha önce görüldüğü için bunlar geliştirme ölçümüdür.
  --specaug P       P olasılıkla 2 zaman (≤ 8 adım) + 2 frekans (≤ 6 bant) maskesi
  --mixup A         iki pencerenin güçleri Beta(A, A) oranıyla karışır, etiketler de
  --clip-aug P      P olasılıkla kazanç +6…+18 dB (temel tarif zaten −20…+12 dB'yi int16'ya kırparak uygular)
  --hard-neg W      ayak sesi, aksırık, gıcırdayan kapı ve kutu açma "Diğer" içinde W kat sık seçilir
  --window-norm     her pencerenin ortalama düzeyi çıkarılır (düzeyden bağımsızlık); SoundClassifier.h desteklemez
  --synth N         sınıf başına N yapay siren ve N yapay korna eğitim havuzuna katılır, gerçek kayıtlar aynı sayıya
                    tekrarlanır (sound_synth.py); doğrulama ve test katlarına girmez
  --device cuda     dönemler ekran kartında (cuda'lı torch ister: .tools/tts-chatterbox/bin/python)
  --bank N          N artırılmış pencere bir kez üretilir, dönemler oradan çekilir (hızlı karşılaştırma koşusu)

Çalıştırma:
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_train.py --cv --run cv1
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_train.py --final --run final1 --cv-run cv1
  (varsayılan tarif: 60 dönem × 16 384 pencere; bir bölünme ≈ 6,5 dk, 16 çekirdek)
"""
import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_features as SF  # noqa: E402
import sound_ml_common as C  # noqa: E402
import sound_synth  # noqa: E402

WIN_SAMPLES = (C.WINDOW_FRAMES - 1) * SF.HOP + SF.WIN  # 16192: 50 frames
N_CLASSES = len(C.LABELS)

# Architecture (mirrored by firmware/sensors/SoundClassifier.h through the generated weights header).
STEM = 16
BLOCKS = [(48, 2), (48, 1), (56, 1), (96, 2), (96, 1)]  # (out channels, stride) of depthwise-separable blocks

# Training recipe (fixed before looking at any test fold).
P_TARGET, P_SPEECH = 0.5, 0.15
P_NOISE, P_SPEECH_BG, P_EQ, P_SPEED = 0.5, 0.12, 0.7, 0.5
GAIN_DB = (-20.0, 12.0)
SNR_DB = (0.0, 20.0)
THR_GRID = [round(x, 2) for x in np.arange(0.30, 0.951, 0.05)]
CONFIRM_N = 3
FA_BUDGET = 1  # validation false alarms allowed per class when choosing its threshold

# Options (see the docstring). The hard negatives were picked from the CV confusions of run cv1, i.e. after
# seeing every fold: a gain with them is optimistic.
HARD_NEGATIVES = ('footsteps', 'sneezing', 'door_wood_creaks', 'can_opening')
CLIP_GAIN_DB = (6.0, 18.0)
SPECAUG_TIME, SPECAUG_FREQ = 8, 6


# ------------------------------------------------------------------ model

class DSBlock(nn.Module):
    def __init__(self, cin, cout, stride):
        super().__init__()
        self.dw = nn.Conv2d(cin, cin, 3, stride, 1, groups=cin, bias=False)
        self.bn1 = nn.BatchNorm2d(cin)
        self.pw = nn.Conv2d(cin, cout, 1, bias=False)
        self.bn2 = nn.BatchNorm2d(cout)

    def forward(self, x):
        return F.relu(self.bn2(self.pw(F.relu(self.bn1(self.dw(x))))))


class SoundNet(nn.Module):
    def __init__(self, mean=None, std=None, dropout=0.2, window_norm=False):
        super().__init__()
        self.window_norm = window_norm
        self.register_buffer('mean', torch.zeros(SF.MELS) if mean is None else torch.as_tensor(mean, dtype=torch.float32))
        self.register_buffer('inv_std', torch.ones(SF.MELS) if std is None else 1.0 / torch.as_tensor(std, dtype=torch.float32))
        self.stem = nn.Conv2d(1, STEM, 3, 2, 1, bias=False)
        self.bn0 = nn.BatchNorm2d(STEM)
        layers, cin = [], STEM
        for cout, stride in BLOCKS:
            layers.append(DSBlock(cin, cout, stride))
            cin = cout
        self.blocks = nn.Sequential(*layers)
        self.drop = nn.Dropout(dropout)
        self.fc = nn.Linear(cin, N_CLASSES)

    def forward(self, mel):  # (B, 50, 40) log-mel
        if self.window_norm:
            mel = mel - mel.mean((1, 2), keepdim=True)
        x = ((mel - self.mean) * self.inv_std).unsqueeze(1)
        x = F.relu(self.bn0(self.stem(x)))
        x = self.blocks(x)
        return self.fc(self.drop(x.mean((2, 3))))


def model_cost():
    """MACs per inference, parameter count (after BN folding), activation scratch (floats)."""
    t, f = C.WINDOW_FRAMES, SF.MELS
    t, f = (t + 1) // 2, (f + 1) // 2
    macs = t * f * STEM * 9
    params = STEM * 9 + STEM
    cin = STEM
    for cout, s in BLOCKS:
        t2, f2 = (t + 2 - 3) // s + 1, (f + 2 - 3) // s + 1
        macs += t2 * f2 * cin * 9 + t2 * f2 * cin * cout
        params += cin * 9 + cin + cin * cout + cout
        t, f, cin = t2, f2, cout
    macs += cin * N_CLASSES
    params += cin * N_CLASSES + N_CLASSES + 2 * SF.MELS
    return macs, params


# ------------------------------------------------------------------ data

class Pool:
    """Clips of one split, in memory (int16), with per-clip event frames."""

    def __init__(self, folds, speech_folds, with_speech=True, hard_neg=1.0, clip_aug=0.0, synth=0, synth_seed=77):
        self.clip_aug = clip_aug
        rows = [r for r in C.read_meta() if r['fold'] in folds]
        C.ensure_esc50_cache(rows)
        self.clips = []    # (pcm int16, label, active frame indices, active power, category)
        self.by_label = {i: [] for i in range(N_CLASSES)}
        self.ambient = []
        for r in rows:
            x = C.load_s16(C.cache_path(r['filename']))
            lab = C.label_of(r['category'])
            act, pw = active_frames(x)
            i = len(self.clips)
            self.clips.append((x, lab, act, pw, r['category']))
            self.by_label[lab].append(i)
            if r['category'] in C.AMBIENT:
                self.ambient.append(i)
        other = self.by_label[0]
        w = np.array([hard_neg if self.clips[i][4] in HARD_NEGATIVES else 1.0 for i in other])
        self.other_cdf = None if hard_neg == 1.0 else np.cumsum(w) / w.sum()
        self.speech = []
        if with_speech and (C.SPEECH / 'manifest.csv').exists():
            for r in C.read_speech_manifest():
                if r['fold'] in speech_folds:
                    x = C.load_s16(C.SPEECH / 'pcm' / r['file'])
                    act, pw = active_frames(x)
                    self.speech.append((x, 0, act, pw, 'speech'))
        if synth:
            rng = np.random.default_rng(synth_seed)
            for name, make in sound_synth.MAKERS.items():
                lab, new = C.LABELS.index(name), []
                for _ in range(synth):
                    x = make(rng)
                    act, pw = active_frames(x)
                    new.append(len(self.clips))
                    self.clips.append((x, lab, act, pw, 'synth'))
                self.by_label[lab] = self.by_label[lab] * round(synth / len(self.by_label[lab])) + new


def active_frames(x):
    n = len(x) // SF.HOP
    p = np.mean((x[:n * SF.HOP].astype(np.float64).reshape(n, SF.HOP)) ** 2, axis=1)
    if n == 0 or p.max() <= 0:
        return np.arange(max(n, 1)), 0.0
    act = np.nonzero(p >= p.max() * 0.01)[0]
    return act, float(np.mean(p[act]))


def take(x, start, length):
    """x[start:start+length] with zeros outside the clip."""
    out = np.zeros(length)
    a, b = max(start, 0), min(start + length, len(x))
    if b > a:
        out[a - start:b - start] = x[a:b]
    return out


def take_loop(x, start, length):
    idx = (start + np.arange(length)) % len(x)
    return x[idx].astype(np.float64)


def random_eq(rng, seg):
    """Smooth random spectral tilt + resonance + band limits, applied in the FFT domain."""
    n = len(seg)
    spec = np.fft.rfft(seg)
    f = np.fft.rfftfreq(n, 1.0 / SF.SR)
    lf = np.log2(np.maximum(f, 20.0) / 1000.0)
    db = rng.uniform(-3.0, 3.0) * lf                                   # tilt, dB/octave
    fc, q, g = rng.uniform(300, 5000), rng.uniform(0.5, 2.0), rng.uniform(-8.0, 8.0)
    db += g * np.exp(-0.5 * ((np.log2(np.maximum(f, 20.0)) - math.log2(fc)) * q * 2.0) ** 2)  # broad bump
    db = np.clip(db, -15.0, 15.0)
    hp = rng.uniform(40, 400)
    lp = rng.uniform(4500, 8000)
    mag = 10 ** (db / 20.0) / np.sqrt(1 + (hp / np.maximum(f, 1.0)) ** 4) / np.sqrt(1 + (f / lp) ** 8)
    return np.fft.irfft(spec * mag, n)


def speed(rng, x, start, length, factor):
    """Read `length` samples starting at `start`, played back `factor` times faster (linear interp)."""
    src = take(x, start, int(math.ceil(length * factor)) + 2)
    pos = np.arange(length) * factor
    return np.interp(pos, np.arange(len(src)), src)


def make_sample(pool, rng, train=True):
    r = rng.random()
    is_speech = False
    if r < P_TARGET:
        lab = int(rng.integers(1, N_CLASSES))
        x, _, act, pw, _ = pool.clips[pool.by_label[lab][int(rng.integers(len(pool.by_label[lab])))]]
        anchor = int(act[int(rng.integers(len(act)))])
        start_f = anchor - int(rng.integers(5, C.WINDOW_FRAMES - 5))
    elif r < P_TARGET + P_SPEECH and pool.speech:
        lab = 0
        is_speech = True
        x, _, act, pw, _ = pool.speech[int(rng.integers(len(pool.speech)))]
        nfr = len(x) // SF.HOP
        start_f = int(rng.integers(-C.WINDOW_FRAMES // 2, max(nfr - C.WINDOW_FRAMES // 2, 1)))
    else:
        lab = 0
        k = (int(rng.integers(len(pool.by_label[0]))) if pool.other_cdf is None
             else int(np.searchsorted(pool.other_cdf, rng.random(), side='right')))
        x, _, act, pw, _ = pool.clips[pool.by_label[0][k]]
        nfr = len(x) // SF.HOP
        start_f = int(rng.integers(0, max(nfr - C.WINDOW_FRAMES, 0) + 1))
    start = start_f * SF.HOP - (SF.WIN - SF.HOP)
    if train and rng.random() < P_SPEED:
        fac = rng.uniform(0.8, 1.25) if is_speech else rng.uniform(0.92, 1.08)
        seg = speed(rng, x, start, WIN_SAMPLES, fac)
    else:
        seg = take(x, start, WIN_SAMPLES)
    if train:
        if rng.random() < P_EQ:
            seg = random_eq(rng, seg)
        ref = pw if pw > 0 else 1.0
        if pool.ambient and rng.random() < P_NOISE:
            nx = pool.clips[pool.ambient[int(rng.integers(len(pool.ambient)))]][0]
            n = take_loop(nx, int(rng.integers(len(nx))), WIN_SAMPLES)
            if rng.random() < 0.5:
                n = random_eq(rng, n)
            pn = float(np.mean(n ** 2))
            if pn > 0:
                snr = rng.uniform(*SNR_DB)
                seg = seg + n * math.sqrt(ref / pn / 10 ** (snr / 10.0))
        if pool.speech and not is_speech and rng.random() < P_SPEECH_BG:
            sx, _, _, spw, _ = pool.speech[int(rng.integers(len(pool.speech)))]
            sp = take_loop(sx, int(rng.integers(len(sx))), WIN_SAMPLES)
            if spw > 0:
                seg = seg + sp * math.sqrt(ref / spw / 10 ** (rng.uniform(5.0, 20.0) / 10.0))
        gain = CLIP_GAIN_DB if pool.clip_aug and rng.random() < pool.clip_aug else GAIN_DB
        seg = seg * 10 ** (rng.uniform(*gain) / 20.0)
        seg = seg + rng.standard_normal(WIN_SAMPLES) * 32768.0 * 10 ** (rng.uniform(-95.0, -70.0) / 20.0)
    seg = np.clip(np.round(seg), -32768, 32767)
    return window_features(seg).astype(np.float32), lab


def window_features(seg):
    """(50, 40) log-mel of one 16192-sample segment (frame j = seg[j*320 : j*320+512])."""
    idx = np.arange(C.WINDOW_FRAMES)[:, None] * SF.HOP + np.arange(SF.WIN)[None, :]
    return SF.logmel_frames(seg[idx] / 32768.0)


class TrainSet(torch.utils.data.Dataset):
    def __init__(self, pool, n, seed):
        self.pool, self.n, self.seed, self.epoch = pool, n, seed, 0

    def __len__(self):
        return self.n

    def __getitem__(self, i):
        rng = np.random.default_rng((self.seed, self.epoch, i))
        x, y = make_sample(self.pool, rng)
        return torch.from_numpy(x), y


class BankSet(torch.utils.data.Dataset):
    """--bank: N windows augmented once; every epoch draws its samples from them."""

    def __init__(self, pool, n, bank, args):
        gen = TrainSet(pool, bank, args.seed)
        dl = torch.utils.data.DataLoader(gen, batch_size=256, num_workers=args.workers)
        parts = [(x.half(), y) for x, y in dl]
        self.x, self.y = torch.cat([p[0] for p in parts]), torch.cat([p[1] for p in parts])
        self.n, self.seed, self.epoch = n, args.seed, 0

    def batches(self, batch):
        g = torch.Generator().manual_seed(self.seed * 1000 + self.epoch)
        idx = torch.randperm(len(self.x), generator=g)[:self.n]
        for i in range(0, len(idx) - batch + 1, batch):
            j = idx[i:i + batch]
            yield self.x[j].float(), self.y[j]


def spec_augment(x, p, g):
    """Masks set to the window's mean level."""
    b, t, f = x.shape
    fill = x.mean((1, 2), keepdim=True)
    on = torch.rand(b, 1, 1, generator=g) < p
    mask = torch.zeros(b, t, f, dtype=torch.bool)
    tt, ff = torch.arange(t).view(1, t, 1), torch.arange(f).view(1, 1, f)
    for axis, size, span in ((tt, t, SPECAUG_TIME), (ff, f, SPECAUG_FREQ)):
        for _ in range(2):
            w = torch.randint(0, span + 1, (b, 1, 1), generator=g)
            s = (torch.rand(b, 1, 1, generator=g) * (size - w + 1)).long()
            mask |= (axis >= s) & (axis < s + w)
    return torch.where(mask & on, fill, x)


def mix_windows(x, perm, lam):
    """Power-domain mix of two log-mel windows (amplitudes lam and 1 - lam, uncorrelated sources)."""
    return torch.logaddexp(x + 2.0 * torch.log(lam), x[perm] + 2.0 * torch.log1p(-lam))


# ------------------------------------------------------------------ streaming windows + decisions

def clip_windows(pcm):
    """Windows exactly as the device sees them after a reset: features of a fresh stream, one window of
    the last 50 frames every 25 frames, the first one after 50 frames."""
    mel = SF.logmel(pcm).astype(np.float32)
    ends = list(range(C.WINDOW_FRAMES, len(mel) + 1, C.CLASSIFY_EVERY))
    if not ends:
        return np.zeros((0, C.WINDOW_FRAMES, SF.MELS), np.float32), []
    return np.stack([mel[e - C.WINDOW_FRAMES:e] for e in ends]), ends


@torch.no_grad()
def predict(model, windows, batch=512):
    model.eval()
    out = []
    for i in range(0, len(windows), batch):
        out.append(torch.softmax(model(torch.from_numpy(windows[i:i + batch])), dim=1).numpy())
    return np.concatenate(out) if out else np.zeros((0, N_CLASSES), np.float32)


def alerts_for_class(probs, c, thr, k, n=CONFIRM_N, cooldown_windows=10 ** 9):
    """Window indices where class c fires: >= k of the last n windows above thr, then cooldown."""
    hits, hist, last = [], [], -10 ** 9
    for i, p in enumerate(probs[:, c]):
        hist.append(p >= thr)
        hist = hist[-n:]
        if sum(hist) >= k and i - last >= cooldown_windows:
            hits.append(i)
            last = i
            hist = []
    return hits


def choose_thresholds(val_items, speech_probs, speech_hours):
    """val_items: [(label, probs[nw, C])]. Per class: maximise clip recall subject to <= FA_BUDGET false
    alarms on everything else (other validation clips + the validation speech stream)."""
    out = {}
    for c in range(1, N_CLASSES):
        cd = int(C.COOLDOWN_S[C.LABELS[c]] * 2)
        best = None
        for k in (1, 2):
            for thr in THR_GRID:
                tp = sum(1 for lab, p in val_items if lab == c and alerts_for_class(p, c, thr, k))
                fa = sum(len(alerts_for_class(p, c, thr, k, cooldown_windows=cd)) for lab, p in val_items if lab != c)
                fa += len(alerts_for_class(speech_probs, c, thr, k, cooldown_windows=cd)) if len(speech_probs) else 0
                key = (fa <= FA_BUDGET, tp if fa <= FA_BUDGET else -fa, -fa, thr, k)
                if best is None or key > best[0]:
                    best = (key, thr, k, tp, fa)
        npos = sum(1 for lab, _ in val_items if lab == c)
        out[C.LABELS[c]] = {'thr': best[1], 'k': best[2], 'n': CONFIRM_N, 'val_tp': best[3], 'val_pos': npos,
                            'val_fa': best[4]}
    return out


def speech_stream(utts, gap_s=0.3):
    gap = np.zeros(int(gap_s * SF.SR), np.int16)
    parts = []
    for x in utts:
        parts += [x, gap]
    return np.concatenate(parts) if parts else np.zeros(0, np.int16)


# ------------------------------------------------------------------ training

def compute_norm(pool, seed, n=3000, window_norm=False):
    rng = np.random.default_rng((seed, 99))
    feats = np.stack([make_sample(pool, rng)[0] for _ in range(n)])
    if window_norm:
        feats = feats - feats.mean(axis=(1, 2), keepdims=True)
    return feats.mean(axis=(0, 1)), feats.std(axis=(0, 1)) + 1e-3


def train_model(train_folds, args, log, test_fold=0):
    torch.manual_seed(args.seed)
    pool = Pool(train_folds, train_folds, hard_neg=args.hard_neg, clip_aug=args.clip_aug, synth=args.synth,
                synth_seed=77 + test_fold)
    mean, std = compute_norm(pool, args.seed, window_norm=args.window_norm)
    model = SoundNet(mean, std, window_norm=args.window_norm).to(args.device)
    if args.bank:
        ds = BankSet(pool, args.samples, args.bank, args)
    else:
        ds = TrainSet(pool, args.samples, args.seed)
        dl = torch.utils.data.DataLoader(ds, batch_size=args.batch, shuffle=False, num_workers=args.workers,
                                         persistent_workers=False, drop_last=True)
    aug = torch.Generator().manual_seed(args.seed + 1)     # SpecAugment / Mixup only: the default recipe never draws
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.wd)
    steps = args.epochs * (args.samples // args.batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=steps, pct_start=0.1)
    for ep in range(args.epochs):
        ds.epoch = ep
        model.train()
        t0, tot, correct, n = time.time(), 0.0, 0, 0
        for xb, yb in ds.batches(args.batch) if args.bank else dl:
            lam = None
            if args.mixup:
                a = torch.full((len(xb),), args.mixup)
                ga = torch._standard_gamma(a, generator=aug)
                gb = torch._standard_gamma(a, generator=aug)
                lam = (ga / (ga + gb).clamp_min(1e-12)).clamp(1e-3, 1 - 1e-3)
                lam = torch.maximum(lam, 1 - lam)
                perm = torch.randperm(len(xb), generator=aug)
                xb = mix_windows(xb, perm, lam.view(-1, 1, 1))
            if args.specaug:
                xb = spec_augment(xb, args.specaug, aug)
            xb, yb = xb.to(args.device), yb.to(args.device)
            logits = model(xb)
            if lam is None:
                loss = F.cross_entropy(logits, yb, label_smoothing=args.smoothing)
            else:
                lam, perm = lam.to(args.device), perm.to(args.device)
                loss = (lam * F.cross_entropy(logits, yb, label_smoothing=args.smoothing, reduction='none') +
                        (1 - lam) * F.cross_entropy(logits, yb[perm], label_smoothing=args.smoothing,
                                                    reduction='none')).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            tot += float(loss.detach()) * len(yb)
            correct += int((logits.argmax(1) == yb).sum())
            n += len(yb)
        log(f'  epoch {ep + 1:3d}/{args.epochs}: loss {tot / n:.4f} acc {correct / n:.3f} ({time.time() - t0:.1f} s)')
    return model.cpu(), pool, (mean, std)


def eval_items(model, rows, data_fn):
    items = []
    for r in rows:
        w, _ = clip_windows(data_fn(r))
        items.append((C.label_of(r['category']), predict(model, w), r['filename']))
    return items


def run_split(test_fold, args, out_dir, log):
    folds = [1, 2, 3, 4, 5]
    val_fold = test_fold % 5 + 1
    train_folds = [f for f in folds if f not in (test_fold, val_fold)]
    log(f'== split: test fold {test_fold}, validation fold {val_fold}, training folds {train_folds}')
    model, pool, (mean, std) = train_model(train_folds, args, log, test_fold)
    meta = C.read_meta()
    val_rows = [r for r in meta if r['fold'] == val_fold]
    val = eval_items(model, val_rows, lambda r: C.load_s16(C.cache_path(r['filename'])))
    sp_rows = [r for r in C.read_speech_manifest() if r['fold'] == val_fold] if (C.SPEECH / 'manifest.csv').exists() else []
    sp = speech_stream([C.load_s16(C.SPEECH / 'pcm' / r['file']) for r in sp_rows])
    spw, _ = clip_windows(sp)
    sp_probs = predict(model, spw)
    thr = choose_thresholds([(lab, p) for lab, p, _ in val], sp_probs, len(sp) / SF.SR / 3600)
    acc = np.mean([np.argmax(p.max(0)[1:]) + 1 == lab for lab, p, _ in val if lab > 0])
    log(f'  validation: per-class thresholds {json.dumps({k: (v["thr"], v["k"], v["val_tp"], v["val_fa"]) for k, v in thr.items()})}')
    log(f'  validation: clip-level top target class correct on target clips {acc:.3f}')
    torch.save(checkpoint(model, mean, std), out_dir / f'split{test_fold}.pt')
    (out_dir / f'split{test_fold}.json').write_text(json.dumps({
        'test_fold': test_fold, 'val_fold': val_fold, 'train_folds': train_folds, 'thresholds': thr,
        'speech_val_seconds': len(sp) / SF.SR, 'recipe': recipe(args)}, indent=1))
    return thr


def checkpoint(model, mean, std):
    """Plain tensors and lists only, so it loads with torch.load(weights_only=True)."""
    return {'state': model.state_dict(), 'mean': [float(v) for v in mean], 'std': [float(v) for v in std],
            'stem': STEM, 'blocks': [list(b) for b in BLOCKS], 'labels': list(C.LABELS),
            'window_norm': model.window_norm}


def recipe(args):
    macs, params = model_cost()
    return {'stem': STEM, 'blocks': BLOCKS, 'macs': macs, 'params': params, 'epochs': args.epochs,
            'samples_per_epoch': args.samples, 'batch': args.batch, 'lr': args.lr, 'wd': args.wd,
            'smoothing': args.smoothing, 'seed': args.seed, 'p_target': P_TARGET, 'p_speech': P_SPEECH,
            'p_noise': P_NOISE, 'p_speech_bg': P_SPEECH_BG, 'p_eq': P_EQ, 'p_speed': P_SPEED,
            'gain_db': GAIN_DB, 'snr_db': SNR_DB, 'thr_grid': THR_GRID, 'confirm_n': CONFIRM_N,
            'fa_budget': FA_BUDGET, 'specaug': args.specaug, 'mixup': args.mixup, 'clip_aug': args.clip_aug,
            'hard_neg': args.hard_neg, 'window_norm': args.window_norm, 'bank': args.bank,
            'synth': args.synth}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cv', action='store_true')
    ap.add_argument('--final', action='store_true')
    ap.add_argument('--run', required=True, help='output name under .tools/datasets/sound-models/')
    ap.add_argument('--cv-run', help='(final) CV run whose thresholds are recorded with the model')
    ap.add_argument('--splits', default='1,2,3,4,5', help='(cv) test folds to run')
    ap.add_argument('--epochs', type=int, default=60)
    ap.add_argument('--samples', type=int, default=16384, help='augmented windows per epoch')
    ap.add_argument('--batch', type=int, default=128)
    ap.add_argument('--lr', type=float, default=3e-3)
    ap.add_argument('--wd', type=float, default=1e-2)
    ap.add_argument('--smoothing', type=float, default=0.05)
    ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--specaug', type=float, default=0.0, metavar='P')
    ap.add_argument('--mixup', type=float, default=0.0, metavar='A')
    ap.add_argument('--clip-aug', type=float, default=0.0, metavar='P')
    ap.add_argument('--hard-neg', type=float, default=1.0, metavar='W')
    ap.add_argument('--window-norm', action='store_true')
    ap.add_argument('--bank', type=int, default=0, metavar='N')
    ap.add_argument('--synth', type=int, default=0, metavar='N')
    ap.add_argument('--device', choices=('cpu', 'cuda'), default='cpu')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--threads', type=int, default=8)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    out_dir = C.MODELS / args.run
    out_dir.mkdir(parents=True, exist_ok=True)
    logf = open(out_dir / 'train.log', 'a')

    def log(s):
        print(s, flush=True)
        logf.write(s + '\n')
        logf.flush()

    macs, params = model_cost()
    log(f'model: stem {STEM}, blocks {BLOCKS}: {params} params ({params * 4 / 1024:.1f} KiB float32), {macs / 1e6:.2f} M MACs')
    if args.cv:
        for k in [int(s) for s in args.splits.split(',')]:
            run_split(k, args, out_dir, log)
    if args.final:
        model, _, (mean, std) = train_model([1, 2, 3, 4, 5], args, log)
        torch.save(checkpoint(model, mean, std), out_dir / 'final.pt')
        (out_dir / 'final.json').write_text(json.dumps({'train_folds': [1, 2, 3, 4, 5], 'cv_run': args.cv_run,
                                                        'recipe': recipe(args)}, indent=1))
        log(f'final model -> {out_dir / "final.pt"}')


if __name__ == '__main__':
    main()
