#!/usr/bin/env python3
""""Rehber"i duyan küçük ağ (24 Ara 2026): saatin ses ön ucu (LogMel.h: 40 mel, 20 ms) + akan bir evrişimli ağ.

Aynı ağ köprüde (numpy, scripts/hardware/wake_word.py WakeNet) ve saatte (firmware/sensors/WakeWordNet.h, tam sayı)
çalışır. Zaman ekseninde dolgu yok: ses akarken her 160 ms'de bir yeni sütun hesaplanır, eskiler yeniden hesaplanmaz;
bir puan son RF karenin (1,42 sn) sonucudur. Eğitim GPU ister (Colab ya da yerel kart):
  python scripts/tests/wake_net.py --out net.npz [--steps 20000] [--width 1.0] [--leave mms|piper|chatterbox]
Veri: wake_voice_bank.py'nin eğitim konuşmacıları ve toplu bankası, ESC-50 kat 1-4 (arka plan ve olumsuz). dev ve
blind konuşmacıları hiç açılmaz. "Rehber" hep cümlenin başında; ne zaman bittiği yazılı değil: sözün ilk 1,7 sn'sinde
biten puanların en yüksek ikisi olumlu, "Rehber"den önce ve çok sonra biten puanlar olumsuzdur.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
for _p in ('scripts/firmware', 'scripts/tests', 'scripts/hardware'):
    sys.path.insert(0, str(ROOT / _p))
import sound_features as SF  # noqa: E402

CLIP_S = 3.2
STEM, BLOCKS = 24, [(64, 2), (64, 1), (64, 1), (96, 2), (96, 1), (128, 1)]     # (channels, stride in time and frequency)
POOL = 2                 # the last columns a score averages
HOP_FRAMES = 8           # frames between scores (the strides multiplied)


def receptive():
    rf, jump = 3, 2
    for _, s in BLOCKS:
        rf, jump = rf + 2 * jump, jump * s
    assert jump == HOP_FRAMES
    return rf + (POOL - 1) * jump


RF = receptive()         # frames one score sees
RATE = 16000


class DSBlock(nn.Module):
    def __init__(self, cin, cout, stride):
        super().__init__()
        self.dw, self.bn1 = nn.Conv2d(cin, cin, 3, stride, (0, 1), groups=cin, bias=False), nn.BatchNorm2d(cin)
        self.pw, self.bn2 = nn.Conv2d(cin, cout, 1, bias=False), nn.BatchNorm2d(cout)

    def forward(self, x):
        return F.relu(self.bn2(self.pw(F.relu(self.bn1(self.dw(x))))))


class Net(nn.Module):
    """(B, T, 40) log-mel -> (B, W) logits; score w ends at frame RF + HOP_FRAMES * w."""

    def __init__(self, mean, std, width=1.0, dropout=0.1):
        super().__init__()
        self.register_buffer('mean', torch.as_tensor(mean, dtype=torch.float32))
        self.register_buffer('inv_std', 1.0 / torch.as_tensor(std, dtype=torch.float32))
        c = int(STEM * width)
        self.stem, self.bn0 = nn.Conv2d(1, c, 3, 2, (0, 1), bias=False), nn.BatchNorm2d(c)
        layers = []
        for cout, s in BLOCKS:
            layers.append(DSBlock(c, int(cout * width), s))
            c = int(cout * width)
        self.blocks, self.drop, self.fc = nn.Sequential(*layers), nn.Dropout(dropout), nn.Linear(c, 1)

    def forward(self, mel):
        x = ((mel - self.mean) * self.inv_std).unsqueeze(1).to(memory_format=torch.channels_last)
        x = self.blocks(F.relu(self.bn0(self.stem(x)))).mean(3)
        return self.fc(self.drop(F.avg_pool1d(x, POOL, 1)).transpose(1, 2)).squeeze(2)


class LogMel(nn.Module):
    """sound_features.logmel on the GPU: (B, n) float [-1, 1] -> (B, n // 320, 40)."""

    def __init__(self):
        super().__init__()
        self.register_buffer('win', torch.tensor(SF.hann(), dtype=torch.float32))
        self.register_buffer('mel', torch.tensor(SF.mel_matrix(), dtype=torch.float32))

    def forward(self, x):
        fr = F.pad(x, (SF.PAD, 0)).unfold(1, SF.WIN, SF.HOP)
        s = torch.fft.rfft(fr * self.win, dim=2)
        return torch.log((s.real ** 2 + s.imag ** 2) @ self.mel + SF.LOG_FLOOR)


class Audio:
    """Clips end to end in one int16 tensor on the GPU."""

    def __init__(self, clips, dev):
        n = [len(c) for c in clips]
        self.start = torch.tensor(np.cumsum([0] + n[:-1]), device=dev)
        self.len = torch.tensor(n, device=dev)
        self.x = torch.from_numpy(np.concatenate(clips)).to(dev)

    def get(self, ids, size, offset):
        """Clip ids placed at `offset` samples of a silent buffer of `size` samples."""
        t = torch.arange(size, device=ids.device)[None] - offset[:, None]
        ok = (t >= 0) & (t < self.len[ids][:, None])
        return torch.where(ok, self.x[(self.start[ids][:, None] + t.clamp(min=0)).clamp(max=len(self.x) - 1)].float() / 32768, 0.0)

    def loop(self, ids, size, shift):
        """Clip ids repeated from a random point: a background."""
        t = (torch.arange(size, device=ids.device)[None] + shift[:, None]) % self.len[ids][:, None]
        return self.x[self.start[ids][:, None] + t].float() / 32768


def load(leave=''):
    """-> clips (int16), kinds. Kinds: 1 "Rehber" first, 0 speech without it, -1 everyday sound."""
    import wake_voice_bank as bank
    clips, kind = [], []
    for split in ('train', 'mass', 'inflected'):
        for p in sorted((bank.BANK / split).glob('*.npz')):
            with np.load(p, allow_pickle=False) as z:
                man, a, o = json.loads(str(z['manifest'])), z['audio'], z['offsets']
            if leave and leave in (man['speaker']['engine'], man['speaker'].get('base')):
                continue
            for i, r in enumerate(man['lines']):
                x = a[o[i]:o[i + 1]]
                if len(x) < 3200:
                    continue
                b = np.flatnonzero(np.abs(x.astype(np.int32)) > 650)
                clips.append(x[max(0, b[0] - 480):b[-1] + 1600] if len(b) else x)
                kind.append(int(r['kind'] in ('wake', 'alone')))
    n_speech = len(clips)
    esc = ROOT / '.tools/datasets/esc50/pcm16k/kaiser80-v1'
    for p in sorted(esc.glob('*.s16')):
        if p.name[0] in '1234':
            x = np.fromfile(p, '<i2')
            if np.abs(x.astype(np.int32)).max() > 300:
                clips.append(x)
                kind.append(-1)
    print(f'{n_speech} söz ({sum(k == 1 for k in kind)} "Rehber"), {len(clips) - n_speech} çevre sesi, '
          f'{sum(map(len, clips)) / RATE / 3600:.1f} sa', flush=True)
    return clips, np.array(kind)


class Mixer:
    """Batches of noisy clips on the GPU."""

    def __init__(self, clips, kind, dev, seed):
        self.dev, self.a, self.g = dev, Audio(clips, dev), torch.Generator(device=dev).manual_seed(seed)
        k = torch.tensor(kind, device=dev)
        self.pos, self.neg, self.esc = [(k == v).nonzero()[:, 0] for v in (1, 0, -1)]
        self.n = int(CLIP_S * RATE) // SF.HOP * SF.HOP

    def u(self, n, lo=0.0, hi=1.0):
        return torch.rand(n, device=self.dev, generator=self.g) * (hi - lo) + lo

    def pick(self, ids, n):
        return ids[torch.randint(len(ids), (n,), device=self.dev, generator=self.g)]

    def snr(self, x, y, db):
        act = x.abs() > 0.02 * x.abs().amax(1, keepdim=True).clamp(min=1e-6)
        ps = (x ** 2 * act).sum(1) / act.sum(1).clamp(min=1)
        return x + y * (ps / (10 ** (db / 10)) / (y ** 2).mean(1).clamp(min=1e-10)).sqrt()[:, None]

    def batch(self, b):
        """-> audio (b, n), is-Rehber (b,), word onset (samples)."""
        n_pos, n_esc = int(b * 0.42), int(b * 0.08)
        ids = torch.cat([self.pick(self.pos, n_pos), self.pick(self.neg, b - n_pos - n_esc), self.pick(self.esc, n_esc)])
        y = torch.zeros(b, device=self.dev)
        y[:n_pos] = 1
        on = (self.u(b, 0.1, 1.2) * RATE).long()
        x = self.a.get(ids, self.n, on)
        # someone may already be talking when "Rehber" comes: the end of another sentence before it
        k = (self.u(b) < 0.25).nonzero()[:, 0]
        if len(k):
            o = self.pick(self.neg, len(k))
            gap = (self.u(len(k), 0.12, 0.6) * RATE).long()
            x[k] = x[k] + self.a.get(o, self.n, on[k] - gap - self.a.len[o]) * self.u(len(k), 0.3, 1.0)[:, None]
        # room
        k = (self.u(b) < 0.5).nonzero()[:, 0]
        if len(k):
            t = torch.arange(int(0.6 * RATE), device=self.dev) / RATE
            ir = torch.randn(len(k), len(t), device=self.dev, generator=self.g) * torch.exp(-6.91 * t[None] / self.u(len(k), 0.12, 0.8)[:, None])
            ir[:, 0] = ir[:, 1:200].abs().amax(1) * self.u(len(k), 1.0, 5.0)
            m = self.n + len(t)
            w = torch.fft.irfft(torch.fft.rfft(x[k], m) * torch.fft.rfft(ir, m), m)[:, :self.n]
            x[k] = w / w.abs().amax(1, keepdim=True).clamp(min=1e-6) * x[k].abs().amax(1, keepdim=True)
        # one microphone is not another: a random smooth colouring
        X = torch.fft.rfft(x)
        f = torch.linspace(0, 1, X.shape[1], device=self.dev)[None]
        db = sum(self.u(b, -5, 5)[:, None] * torch.cos(np.pi * j * f + self.u(b, 0, 6.28)[:, None]) for j in (1, 2, 3, 5))
        x = torch.fft.irfft(X * 10 ** (db / 20), self.n)
        # background: people talking, everyday sounds, hiss
        r = self.u(b)
        bg = torch.zeros_like(x)
        k = (r < 0.36).nonzero()[:, 0]
        for part in (k, k[self.u(len(k)) < 0.4]):
            if len(part):
                o = self.pick(self.neg, len(part))
                bg[part] += self.a.loop(o, self.n, (self.u(len(part)) * self.a.len[o]).long())
        k = ((r >= 0.36) & (r < 0.64)).nonzero()[:, 0]
        o = self.pick(self.esc, len(k))
        bg[k] = self.a.loop(o, self.n, (self.u(len(k)) * self.a.len[o]).long())
        k = ((r >= 0.64) & (r < 0.9)).nonzero()[:, 0]
        N = torch.fft.rfft(torch.randn(len(k), self.n, device=self.dev, generator=self.g))
        fr = torch.arange(N.shape[1], device=self.dev).clamp(min=1)[None].float()
        bg[k] = torch.fft.irfft(N * fr ** (-self.u(len(k), 0, 1.0)[:, None]), self.n)
        has = bg.abs().amax(1) > 0
        lo = torch.where(r < 0.36, 2.0, 0.0)
        x = torch.where(has[:, None], self.snr(x, bg, lo + self.u(b) * (22 - lo)), x)
        x = x / x.abs().amax(1, keepdim=True).clamp(min=1e-6) * (10 ** (self.u(b, -34, -0.5) / 20))[:, None]
        x = x + torch.randn_like(x) * (10 ** (self.u(b, -78, -58) / 20))[:, None]
        return (x * 32767).round().clamp(-32768, 32767) / 32768, y, on


def loss_fn(z, y, on):
    """z: (B, W) logits. Positive clips: the two best windows that can hold the whole word; the rest as in the docstring."""
    end = (torch.arange(z.shape[1], device=z.device) * HOP_FRAMES + RF)[None] * SF.HOP - on[:, None]      # samples after the word's onset
    pos = y[:, None] > 0
    may = pos & (end >= 0.4 * RATE) & (end <= 1.7 * RATE)
    never = ~pos | (end < 0.2 * RATE) | (end > (1.5 + RF * 0.02) * RATE)
    bce = F.binary_cross_entropy_with_logits
    top = torch.where(may, z, torch.full_like(z, -1e4)).topk(2, dim=1).values[y > 0]
    lp = F.softplus(-top.clamp(min=-50)).mean()
    neg = torch.where(never, z, torch.full_like(z, -50.0))
    hard = F.softplus(neg.topk(3, dim=1).values)
    return lp + hard.mean() + 0.5 * bce(z[never], torch.zeros_like(z[never]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True)
    ap.add_argument('--steps', type=int, default=20000)
    ap.add_argument('--batch', type=int, default=256)
    ap.add_argument('--lr', type=float, default=3e-3)
    ap.add_argument('--width', type=float, default=1.0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--init', help='bu ağdan başla (.pt; --out x.npz yanına x.pt yazılır)')
    ap.add_argument('--leave', default='', help='bu ses üreticisini eğitime katma')
    a = ap.parse_args()
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    torch.manual_seed(a.seed)
    clips, kind = load(a.leave)
    # held-out sentences, only to watch the training (the exam is wake_exam.py)
    va = np.random.default_rng(0).random(len(clips)) < 0.04
    tr = Mixer([c for c, v in zip(clips, va) if not v], kind[~va], dev, a.seed)
    vm = Mixer([c for c, v in zip(clips, va) if v], kind[va], dev, 99)
    fe = LogMel().to(dev)
    m = torch.cat([fe(tr.batch(256)[0]).reshape(-1, SF.MELS) for _ in range(6)])
    net = Net(m.mean(0).cpu(), m.std(0).cpu(), a.width).to(dev)
    if a.init:
        net.load_state_dict(torch.load(a.init, map_location=dev))
    print(f'{sum(p.numel() for p in net.parameters())} ağırlık, {dev}', flush=True)
    opt = torch.optim.AdamW(net.parameters(), a.lr, weight_decay=0.02)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, a.lr, total_steps=a.steps, pct_start=0.1)
    ema, t0 = {k: v.clone() for k, v in net.state_dict().items()}, time.time()
    amp = lambda: torch.autocast(dev, dtype=torch.bfloat16, enabled=dev == 'cuda')      # noqa: E731
    for step in range(1, a.steps + 1):
        with torch.no_grad():
            x, y, on = tr.batch(a.batch)
            mel = fe(x)
        with amp():
            z = net(mel).float()
        loss = loss_fn(z, y, on)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 2.0)
        opt.step()
        sch.step()
        with torch.no_grad():
            for k, v in net.state_dict().items():
                ema[k].lerp_(v, 0.002) if v.is_floating_point() and step > 200 else ema[k].copy_(v)
        if step % max(1, a.steps // 12) == 0:
            cur = {k: v.clone() for k, v in net.state_dict().items()}
            net.load_state_dict(ema)
            net.eval()
            P, Y = [], []
            with torch.no_grad(), amp():
                for _ in range(10):
                    x, y, _ = vm.batch(512)
                    P.append(net(fe(x)).float().amax(1))
                    Y.append(y)
            P, Y = torch.cat(P), torch.cat(Y)
            q = {f: float((P[Y > 0] > torch.quantile(P[Y == 0], 1 - f)).float().mean()) for f in (0.02, 0.005)}
            print(f'  {step}/{a.steps} kayıp {loss.item():.3f} | yanlış %2 iken Rehber {q[0.02]:.3f}, %0,5 iken {q[0.005]:.3f} | '
                  f'{time.time() - t0:.0f} sn', flush=True)
            net.load_state_dict(cur)
            net.train()
    net.load_state_dict(ema)
    net.eval()
    save(net, a)


def fold(conv, bn):
    """Batch normalisation folded into the convolution, as the firmware's blob has it."""
    s = bn.weight / torch.sqrt(bn.running_var + bn.eps)
    return (conv.weight * s.reshape(-1, 1, 1, 1)).detach().cpu().numpy(), (bn.bias - bn.running_mean * s).detach().cpu().numpy()


def save(net, a):
    out = {'mean': net.mean.cpu().numpy(), 'inv_std': net.inv_std.cpu().numpy()}
    out['stem_w'], out['stem_b'] = fold(net.stem, net.bn0)
    for i, b in enumerate(net.blocks):
        out[f'dw{i}_w'], out[f'dw{i}_b'] = fold(b.dw, b.bn1)
        out[f'pw{i}_w'], out[f'pw{i}_b'] = fold(b.pw, b.bn2)
    out['fc_w'], out['fc_b'] = net.fc.weight.detach().cpu().numpy(), net.fc.bias.detach().cpu().numpy()
    out['strides'] = np.array([s for _, s in BLOCKS])
    out['pool'] = np.array(POOL)
    out['meta'] = np.array(json.dumps({'trained': 'scripts/tests/wake_net.py', 'args': vars(a)}, ensure_ascii=False))
    np.savez(a.out, **out)
    torch.save(net.state_dict(), Path(a.out).with_suffix('.pt'))
    print('->', a.out, flush=True)


if __name__ == '__main__':
    main()
