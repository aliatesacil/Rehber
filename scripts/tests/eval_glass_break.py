#!/usr/bin/env python3
"""Cam kırılma algılayıcısı (`SoundAlert::GlassBreak`) ESC-50 ölçümü.

Yöntem:
- ESC-50 (Piczak 2015, CC BY-NC 3.0): 2000 adet 5 s'lik kayıt, 50 sınıf, 5 dilim.
  Kayıtlar `.tools/datasets/esc50/` altına indirilir (git'e girmez, ses depoya konmaz).
- 44,1 kHz kayıtlar numpy ile çok fazlı Kaiser pencereli sinc süzgeciyle 16 kHz'e indirilir
  (160/441, geçiş bandı 7,2-8,0 kHz, ~80 dB söndürme) ve önbelleğe yazılır.
- Her kayıt, gerçek `firmware/sensors/SoundAlertDetector.h`'yi içeren C++ koşturucudan
  (`scripts/tests/glass_break_eval.cpp`) taze bir algılayıcıyla geçer. Kayıt başına "cam" kararı:
  kayıtta en az bir `GlassBreak` çıktısı.
- Ayar yalnız 1-3. dilimlerde yapıldı. 4-5. dilimler ayrı tutulan ölçüm dilimidir.
- Sağlamlık (ölçüm dilimlerinde): cam kayıtları `engine`, `train`, `rain` kayıtlarıyla 10 dB ve
  0 dB SNR'de karıştırılır (her cam kaydı için aynı dilimlerden rastgele 4 gürültü kaydı). Gürültü
  camdan 2 s önce başlar (arka plan zaten vardı); yalnız camın başladığı andan sonraki algılama
  sayılır. SNR, camın etkin bölümünün (en yüksek 20 ms çerçeveden en çok 20 dB aşağıdaki
  çerçeveler) ortalama gücünün gürültü kaydının ortalama gücüne oranıdır. Kazanç
  taraması: tüm ölçüm kayıtları -20, 0, +12 dB kazançla (int16'ya kırpılarak) yeniden koşulur.

Çalıştırma:
  .tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --download
  .tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --folds 1,2,3 --no-robustness
  .tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --folds 4,5
"""
import argparse
import csv
import datetime
import json
import math
import os
import subprocess
import sys
import urllib.request
import wave
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
HARNESS_SRC = ROOT / 'scripts/tests/glass_break_eval.cpp'
DEFAULT_DATA = ROOT / '.tools/datasets/esc50'
ESC50_RAW = 'https://raw.githubusercontent.com/karolpiczak/ESC-50/master'
GLASS = 'glass_breaking'
FS_IN, FS_OUT = 44100, 16000
UP, DOWN = 160, 441
RESAMPLER_TAG = 'kaiser80-v1'
FRAME = 320
ROBUST_NOISE = ('engine', 'train', 'rain')
ROBUST_SNRS = (10, 0)
GAINS = (-20, 0, 12)
NOISE_PER_GLASS = 4
NOISE_LEAD_MS = 2000


# ---------------------------------------------------------------- resampling (numpy only)

def design_filter():
    """Kaiser-windowed sinc low-pass at the upsampled rate (44.1 kHz x 160)."""
    fs_up = FS_IN * UP
    passband, stopband, atten = 7200.0, 8000.0, 80.0
    fc = 0.5 * (passband + stopband)
    beta = 0.1102 * (atten - 8.7)
    n_taps = int(math.ceil((atten - 8.0) / (2.285 * 2.0 * math.pi * (stopband - passband) / fs_up)))
    taps_per_phase = int(math.ceil(n_taps / UP))
    length = taps_per_phase * UP - 1          # odd -> integer group delay
    n = np.arange(length) - (length - 1) / 2.0
    h = (2.0 * fc / fs_up) * np.sinc(2.0 * fc / fs_up * n) * np.kaiser(length, beta)
    h *= UP                                    # zero-stuffing gain
    h = np.concatenate([h, [0.0]])             # pad to taps_per_phase * UP
    poly = h.reshape(taps_per_phase, UP).T.astype(np.float64)   # poly[p, i] = h[p + i*UP]
    return poly, (length - 1) // 2


_POLY = None


def resample_44k_to_16k(x):
    """Polyphase 160/441 resampler; output length = ceil(len(x) * 160 / 441)."""
    global _POLY
    if _POLY is None:
        _POLY = design_filter()
    poly, delay = _POLY
    taps = poly.shape[1]
    n_out = (len(x) * UP + DOWN - 1) // DOWN
    pad = taps + 2
    xp = np.concatenate([np.zeros(pad), np.asarray(x, dtype=np.float64), np.zeros(pad + delay // UP + 2)])
    out = np.empty(n_out)
    idx_i = np.arange(taps)
    for start in range(0, n_out, 4000):
        m = np.arange(start, min(n_out, start + 4000))
        t = m * DOWN + delay
        k0 = t // UP
        p = t - k0 * UP
        gathered = xp[(k0 + pad)[:, None] - idx_i[None, :]]
        out[start:start + len(m)] = np.einsum('ij,ij->i', gathered, poly[p])
    return out


def resampler_selftest():
    t = np.arange(FS_IN * 2) / FS_IN
    rows = []
    for f in (1000.0, 4000.0, 7000.0, 9000.0, 12000.0):
        y = resample_44k_to_16k(np.sin(2 * np.pi * f * t))[2000:-2000]
        rms = float(np.sqrt(np.mean(y ** 2)) * math.sqrt(2.0))
        rows.append((f, 20 * math.log10(max(rms, 1e-12))))
    for f, db in rows:
        print(f'  sine {f:7.0f} Hz -> {db:7.2f} dB')
    ok = all(abs(db) < 0.1 for f, db in rows if f <= 7000) and all(db < -70 for f, db in rows if f >= 9000)
    print('  resampler self-test:', 'PASS' if ok else 'FAIL')
    return ok


def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != FS_IN:
            raise ValueError(f'unexpected wav format: {path}')
        return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64)


def cache_path(data, name):
    return data / 'pcm16k' / RESAMPLER_TAG / (Path(name).stem + '.s16')


def _convert(args):
    data, name = args
    dst = cache_path(data, name)
    if dst.exists():
        return name
    y = resample_44k_to_16k(read_wav(data / 'audio' / name))
    y = np.clip(np.round(y), -32768, 32767).astype('<i2')
    tmp = dst.with_suffix('.tmp')
    tmp.write_bytes(y.tobytes())
    os.replace(tmp, dst)
    return name


def ensure_cache(data, names, jobs):
    (data / 'pcm16k' / RESAMPLER_TAG).mkdir(parents=True, exist_ok=True)
    todo = [n for n in names if not cache_path(data, n).exists()]
    if not todo:
        return
    print(f'resampling {len(todo)} clips to 16 kHz ...', flush=True)
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for i, _ in enumerate(ex.map(_convert, [(data, n) for n in todo], chunksize=8)):
            if (i + 1) % 200 == 0:
                print(f'  {i + 1}/{len(todo)}', flush=True)


def load_pcm(data, name):
    return np.fromfile(cache_path(data, name), dtype='<i2').astype(np.float64)


# ---------------------------------------------------------------- dataset

def read_meta(data):
    with open(data / 'meta' / 'esc50.csv', newline='') as f:
        return [dict(r, fold=int(r['fold'])) for r in csv.DictReader(f)]


def download(data):
    (data / 'meta').mkdir(parents=True, exist_ok=True)
    (data / 'audio').mkdir(parents=True, exist_ok=True)
    meta = data / 'meta' / 'esc50.csv'
    if not meta.exists():
        urllib.request.urlretrieve(f'{ESC50_RAW}/meta/esc50.csv', meta)
    rows = read_meta(data)
    missing = [r['filename'] for r in rows if not (data / 'audio' / r['filename']).exists()]
    print(f'downloading {len(missing)} clips ...', flush=True)

    def fetch(name):
        if not name.endswith('.wav') or '/' in name or name.startswith('.'):
            raise ValueError(f'unexpected file name in metadata: {name!r}')
        tmp = data / 'audio' / (name + '.part')
        urllib.request.urlretrieve(f'{ESC50_RAW}/audio/{name}', tmp)
        os.replace(tmp, data / 'audio' / name)

    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, _ in enumerate(ex.map(fetch, missing)):
            if (i + 1) % 200 == 0:
                print(f'  {i + 1}/{len(missing)}', flush=True)


# ---------------------------------------------------------------- harness

def build_harness(build_dir):
    build_dir.mkdir(parents=True, exist_ok=True)
    exe = build_dir / 'glass_break_eval'
    deps = [HARNESS_SRC, ROOT / 'firmware/sensors/SoundAlertDetector.h', ROOT / 'firmware/haptics/TactonHaptic.h']
    if not exe.exists() or any(d.stat().st_mtime > exe.stat().st_mtime for d in deps):
        cmd = ['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', f'-I{ROOT}', str(HARNESS_SRC), '-o', str(exe)]
        subprocess.run(cmd, check=True)
    return exe


def run_harness(exe, jobs_lines):
    """jobs_lines: list of (id, path, gain_db, noise_path or None, noise_gain_db[, lead_ms]).

    Detections during a noise lead-in get negative times.

    Returns ({id: [(time_ms, alert), ...]}, stats dict)."""
    lines = []
    for job in jobs_lines:
        jid, path, gain, npath, ngain = job[:5]
        cols = [jid, str(path), f'{gain:.4f}']
        if npath is not None:
            cols += [str(npath), f'{ngain:.4f}']
            if len(job) > 5:
                cols.append(str(int(job[5])))
        lines.append('\t'.join(cols))
    proc = subprocess.run([str(exe)], input='\n'.join(lines) + '\n', capture_output=True, text=True, check=True)
    hits = defaultdict(list)
    stats = {}
    for line in proc.stdout.splitlines():
        cols = line.split('\t')
        if cols[0] == '#stats':
            stats = {k: float(v) for k, v in (c.split('=') for c in cols[1:])}
        elif len(cols) == 3:
            hits[cols[0]].append((int(cols[1]), cols[2]))
    return hits, stats


# ---------------------------------------------------------------- evaluation

def active_power(x):
    n = len(x) // FRAME
    p = np.mean(x[:n * FRAME].reshape(n, FRAME) ** 2, axis=1)
    if p.max() <= 0:
        return 0.0
    return float(np.mean(p[p >= p.max() * 0.01]))


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes out of n."""
    if not n:
        return (0.0, 1.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_upper(k, conf=0.95):
    """One-sided upper confidence bound on a Poisson mean after observing k events."""
    def cdf(lam):
        term = total = math.exp(-lam)
        for i in range(1, k + 1):
            term *= lam / i
            total += term
        return total
    lo, hi = 0.0, 10.0 + 10.0 * k
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if cdf(mid) > 1.0 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def per_clip(rows, hits, alert='GlassBreak'):
    return {r['filename']: any(a == alert for _, a in hits.get(r['filename'], [])) for r in rows}


def summarize(rows, hits, label):
    glass = [r for r in rows if r['category'] == GLASS]
    other = [r for r in rows if r['category'] != GLASS]
    det = per_clip(rows, hits)
    tp = sum(det[r['filename']] for r in glass)
    fa_clips = Counter(r['category'] for r in other if det[r['filename']])
    fa_events = Counter()
    for r in other:
        fa_events[r['category']] += sum(1 for _, a in hits.get(r['filename'], []) if a == 'GlassBreak')
    other_alerts = Counter(a for r in rows for _, a in hits.get(r['filename'], []) if a != 'GlassBreak')
    hours = len(other) * 5.0 / 3600.0
    n_fa = sum(fa_events.values())
    return {
        'label': label,
        'glass_detected': tp, 'glass_total': len(glass),
        'recall': tp / len(glass) if glass else None,
        'recall_wilson95': wilson(tp, len(glass)),
        'missed_glass': sorted(r['filename'] for r in glass if not det[r['filename']]),
        'nonglass_clips': len(other),
        'nonglass_hours': hours,
        'false_alarm_clips': sum(fa_clips.values()),
        'false_alarm_events': n_fa,
        'false_alarms_per_hour': n_fa / hours if hours else None,
        'false_alarms_per_hour_upper95': poisson_upper(n_fa) / hours if hours else None,
        'false_alarm_clips_by_class': dict(fa_clips.most_common()),
        'false_alarm_clip_names': sorted(r['filename'] for r in other if det[r['filename']]),
        'other_alerts': dict(other_alerts),
    }


def print_summary(s):
    print(f"\n== {s['label']}")
    lo, hi = s['recall_wilson95']
    print(f"  glass recall: {s['glass_detected']}/{s['glass_total']}"
          + (f" ({100 * s['recall']:.1f}%, 95% CI {100 * lo:.0f}-{100 * hi:.0f}%)" if s['recall'] is not None else ''))
    print(f"  non-glass: {s['nonglass_clips']} clips ({s['nonglass_hours']:.2f} h); "
          f"false-alarm clips {s['false_alarm_clips']}, events {s['false_alarm_events']} "
          f"-> {s['false_alarms_per_hour']:.2f} / h (95% upper bound {s['false_alarms_per_hour_upper95']:.2f} / h)")
    if s['false_alarm_clips_by_class']:
        print('  false alarms by class (clips):',
              ', '.join(f'{k} {v}' for k, v in s['false_alarm_clips_by_class'].items()))
    if s['missed_glass']:
        print('  missed glass:', ' '.join(s['missed_glass']))
    if s['other_alerts']:
        print('  other alerts raised:', s['other_alerts'])


def robustness(data, exe, rows, seed):
    rng = np.random.default_rng(seed)
    glass = [r for r in rows if r['category'] == GLASS]
    out = {'snr': {}, 'gain': {}}
    for noise_cat in ROBUST_NOISE:
        noise = [r for r in rows if r['category'] == noise_cat]
        pairs = []
        for g in glass:
            for n in rng.choice(len(noise), size=min(NOISE_PER_GLASS, len(noise)), replace=False):
                pairs.append((g, noise[int(n)]))
        for snr in ROBUST_SNRS:
            jobs = []
            for g, n in pairs:
                ps = active_power(load_pcm(data, g['filename']))
                pn = float(np.mean(load_pcm(data, n['filename']) ** 2))
                ngain = 10 * math.log10(ps / pn) - snr if pn > 0 and ps > 0 else -120.0
                jid = f"{g['filename']}+{n['filename']}"
                jobs.append((jid, cache_path(data, g['filename']), 0.0, cache_path(data, n['filename']), ngain,
                             NOISE_LEAD_MS))
            hits, _ = run_harness(exe, jobs)
            det = sum(any(a == 'GlassBreak' and t >= 0 for t, a in hits.get(j[0], [])) for j in jobs)
            lead_fa = sum(any(a == 'GlassBreak' and t < 0 for t, a in hits.get(j[0], [])) for j in jobs)
            out['snr'][f'{noise_cat}@{snr}dB'] = {'detected': det, 'total': len(jobs), 'lead_in_false_alarms': lead_fa}
    for gain in GAINS:
        jobs = [(r['filename'], cache_path(data, r['filename']), float(gain), None, 0.0) for r in rows]
        hits, _ = run_harness(exe, jobs)
        out['gain'][f'{gain:+d}dB'] = summarize(rows, hits, f'gain {gain:+d} dB')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data', type=Path, default=DEFAULT_DATA)
    ap.add_argument('--download', action='store_true', help='fetch missing ESC-50 files first')
    ap.add_argument('--folds', default='4,5', help='comma list; tuning used 1,2,3 only (default: held-out 4,5)')
    ap.add_argument('--no-robustness', action='store_true')
    ap.add_argument('--build-dir', type=Path, default=None)
    ap.add_argument('--json', type=Path, default=None, help='write the report as JSON')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--selftest', action='store_true', help='only check the resampler')
    args = ap.parse_args()

    if args.selftest:
        sys.exit(0 if resampler_selftest() else 1)
    data = args.data.resolve()
    if args.download:
        download(data)
    folds = sorted({int(f) for f in args.folds.split(',')})
    rows = [r for r in read_meta(data) if r['fold'] in folds]
    ensure_cache(data, [r['filename'] for r in rows], args.jobs)
    exe = build_harness((args.build_dir or data / 'build').resolve())

    jobs = [(r['filename'], cache_path(data, r['filename']), 0.0, None, 0.0) for r in rows]
    hits, stats = run_harness(exe, jobs)
    label = f"ESC-50 folds {','.join(map(str, folds))}" + (
        ' (tuning data)' if set(folds) <= {1, 2, 3} else ' (held-out)' if set(folds) <= {4, 5} else ' (mixed tuning + held-out)')
    summary = summarize(rows, hits, label)
    print_summary(summary)
    if stats:
        print(f"  host cost: {stats.get('ns_per_frame', 0):.0f} ns/frame over {int(stats.get('frames', 0))} frames")
    report = {
        'date': datetime.date.today().isoformat(),
        'dataset': 'ESC-50 (Piczak 2015, CC BY-NC 3.0)',
        'resampler': RESAMPLER_TAG,
        'folds': folds,
        'summary': summary,
        'detections': {k: v for k, v in hits.items()},
        'host_stats': stats,
    }
    if not args.no_robustness:
        rob = robustness(data, exe, rows, args.seed)
        report['robustness'] = rob
        print('\n== robustness (glass clips mixed with noise clips)')
        for k, v in rob['snr'].items():
            print(f"  {k:>14}: {v['detected']}/{v['total']}  (false alarms in the {NOISE_LEAD_MS} ms noise lead-in: "
                  f"{v['lead_in_false_alarms']})")
        print('== gain sweep (all clips of these folds)')
        for k, s in rob['gain'].items():
            print(f"  {k:>6}: glass {s['glass_detected']}/{s['glass_total']}, false-alarm clips "
                  f"{s['false_alarm_clips']}/{s['nonglass_clips']} ({s['false_alarms_per_hour']:.2f} / h) "
                  f"{s['false_alarm_clips_by_class']}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1, ensure_ascii=False))
        print(f'\nreport: {args.json}')


if __name__ == '__main__':
    main()
