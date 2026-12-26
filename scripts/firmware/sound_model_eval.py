#!/usr/bin/env python3
"""Ses tanımanın dürüst ölçümü: 5 katlı çapraz doğrulama, bileklikteki C++ yolunun tamamıyla.

Her bölünme k için o bölünmenin modeli (sound_model_train.py --cv; test katı k ne eğitimde ne eşik
seçiminde kullanıldı) ham float32 olarak dışa aktarılır ve `sound_model_eval.cpp` koşturucusuna verilir.
Koşturucu gerçek başlıkları kullanır: SoundAlertDetector (kurallar) + LogMel + SoundClassifier +
SoundRecognizer (eşik, "3 pencerenin k'sı", sınıf başına bekleme, cam/siren/korna için VEYA birleşimi).
Her kayıt taze bir boru hattından geçer (sessizlikten sonra geliyormuş gibi).

Ölçülenler (test katlarının toplamı):
- Sınıf başına kayıt düzeyinde duyarlılık (kendi sınıfında en az bir uyarı) ve kesinlik, sayılarla.
- Hedef dışı seste saatlik yanlış alarm: ESC-50 "Other" kayıtları (40 sınıf × 40) ve Piper/espeak-ng
  Türkçe konuşma akışı (test katının cümleleri).
- Sağlamlık: hedef kayıtları test katının `engine`/`train`/`rain` kayıtlarıyla 10 ve 0 dB SNR'de
  (gürültü 2 s önce başlar); bütün kayıtlarda −20 / 0 / +12 dB kazanç.
- Cam, siren, korna: yalnız kural / yalnız model / VEYA birleşimi.

--int8          aynı ölçüm tam sayı ağıyla (SoundClassifierInt8.h; her bölünme yalnız kendi eğitim katlarıyla nicemlenir)
--gate off      sınıflandırıcının önündeki sessizlik kapısı (SoundActivityGate.h) olmadan
--gate-check    yalnız kapı: kapılı ve kapısız koşunun uyarıları kayıt kayıt karşılaştırılır (kaçan olay, atlanan
                çıkarım), değişik düzeylerde ve 10 s'lik sessiz oda / oda uğultusu girişinden sonra

Not: ESC-50'nin 4–5. katları, eski elle ayarlı cam algılayıcısının test kümesi olarak bir kez kullanıldı
(firmware/sensors/README.md). Burada model için olağan çapraz doğrulama katlarıdır.

Çalıştırma:
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_eval.py --cv-run cv1 \\
      --json .tools/datasets/esc50/reports/sound_model_cv.json
"""
import argparse
import datetime
import json
import math
import os
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_ml_common as C  # noqa: E402

HARNESS = C.ROOT / 'scripts/firmware/sound_model_eval.cpp'
TARGETS = C.LABELS[1:]
RULE_ONLY = ['SmokeAlarm', 'Doorbell', 'Kettle']
FUSED = ['GlassBreak', 'Siren', 'CarHorn']
SNRS = (10, 0)
GAINS = (-20, 12)
LEAD_MS = 2000


def build_harness(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    exe = out_dir / 'sound_model_eval'
    deps = [HARNESS] + sorted((C.ROOT / 'firmware/sensors').glob('*.h')) + [C.ROOT / 'firmware/haptics/TactonHaptic.h']
    if not exe.exists() or any(d.stat().st_mtime > exe.stat().st_mtime for d in deps):
        subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror', f'-I{C.ROOT}', str(HARNESS),
                        '-o', str(exe)], check=True)
    return exe


def run_harness(exe, jobs, args, workers=8):
    """jobs: [(id, path, gain_db[, noise_path, noise_gain_db, lead_ms])] -> ({id: [(t, alert, src)]}, stats)."""
    chunks = [jobs[i::workers] for i in range(workers) if jobs[i::workers]]

    def one(chunk):
        lines = []
        for j in chunk:
            cols = [j[0], str(j[1]), f'{j[2]:.4f}']
            if len(j) > 3:
                cols += [str(j[3]), f'{j[4]:.4f}', str(int(j[5]))]
            lines.append('\t'.join(cols))
        p = subprocess.run([str(exe)] + args, input='\n'.join(lines) + '\n', capture_output=True, text=True,
                           check=True)
        return p.stdout

    hits, stats = defaultdict(list), Counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out in ex.map(one, chunks):
            for line in out.splitlines():
                c = line.split('\t')
                if c[0] == '#stats':
                    kv = dict(x.split('=') for x in c[1:])
                    stats['frames'] += int(kv['frames'])
                    stats['windows'] += int(kv['windows'])
                    stats['due'] += int(kv['due'])
                    stats['ns_frame_sum'] += float(kv['ns_per_frame']) * (int(kv['frames']) - int(kv['windows']))
                    stats['ns_window_sum'] += float(kv['ns_per_window']) * int(kv['windows'])
                elif len(c) == 4:
                    hits[c[0]].append((int(c[1]), c[2], c[3]))
    return hits, stats


def policy_arg(thresholds):
    vals = []
    for lab in TARGETS:
        vals += [f"{thresholds[lab]['thr']:.4f}", str(int(thresholds[lab]['k']))]
    return ['--policy', ','.join(vals)]


def export_blob(pt, out):
    if not out.exists() or out.stat().st_mtime < pt.stat().st_mtime:
        subprocess.run([sys.executable, '-I', str(C.ROOT / 'scripts/firmware/sound_model_export.py'), '--model', str(pt),
                        '--blob', str(out)], check=True, capture_output=True)
    return out


def export_int8(pt, train_folds, out):
    import sound_model_quantize as Q
    deps = [pt, Path(Q.__file__)]
    if not out.exists() or any(d.stat().st_mtime > out.stat().st_mtime for d in deps):
        subprocess.run([sys.executable, '-I', Q.__file__, '--model', str(pt), '--train-folds',
                        ','.join(str(f) for f in train_folds), '--blob', str(out)], check=True, capture_output=True)
    return out


# ------------------------------------------------------------------ gate check

GATE_LEVELS = (0.0, -20.0, -30.0)
GATE_LEAD_MS = 10000
# Quiet rooms in front of the clip: int16 rms after the PoC's +12 dB gain, and the noise colour (1/f^n power).
# Synthetic, no recording: white 8 ~ a quiet bedroom, pink 30 / brown 60 ~ a fridge or fan in the next room.
GATE_ROOMS = {'white8': (8, 0), 'pink30': (30, 1), 'brown60': (60, 2)}
SAFETY = ('GlassBreak', 'Siren', 'CarHorn', 'BabyCry', 'DoorKnock', 'Beep')


def room_noise(rms, power, seconds=30, seed=7):
    rng = np.random.default_rng(seed)
    n = seconds * 16000
    f = np.fft.rfftfreq(n, 1 / 16000)
    spec = np.fft.rfft(rng.standard_normal(n)) * np.where(f > 13, np.maximum(f, 13.0) ** (-power / 2), 0.0)
    x = np.fft.irfft(spec, n)
    return np.rint(x / np.std(x) * rms).astype('<i2')


def gate_check(exe, run_dir, splits, workers):
    meta = C.read_meta()
    rooms = {}
    for name, (rms, power) in GATE_ROOMS.items():
        rooms[name] = run_dir / f'room_{name}.s16'
        room_noise(rms, power).tofile(rooms[name])
    conds = [(f'{g:+.0f} dB', g, None) for g in GATE_LEVELS]
    conds += [(f'{g:+.0f} dB after {r}', g, r) for r in rooms for g in (0.0, -20.0)]
    out = {}
    for name, gain, room in conds:
        hits, stats = {'on': {}, 'off': {}}, {'on': Counter(), 'off': Counter()}
        for k in splits:
            info = json.loads((run_dir / f'split{k}.json').read_text())
            base = ['--weights', str(export_blob(run_dir / f'split{k}.pt', run_dir / f'split{k}.f32'))]
            base += policy_arg(info['thresholds'])
            jobs = []
            for r in (r for r in meta if r['fold'] == k):
                j = (r['filename'], C.cache_path(r['filename']), gain)
                jobs.append(j + (rooms[room], 0.0, GATE_LEAD_MS) if room else j)
            for g in ('off', 'on'):
                h, st = run_harness(exe, jobs, base + ['--gate', g], workers)
                hits[g].update(h)
                stats[g].update(st)
        lab = {r['filename']: label_name(r['category']) for r in meta}

        def caught(g):
            return {(f, a) for f, hs in hits[g].items() for t, a, _ in hs if lab[f] == a and t >= 0}
        off, on = caught('off'), caught('on')
        fa = {g: sum(1 for f, hs in hits[g].items() for t, a, _ in hs if lab[f] != a) for g in hits}
        lost, gained = sorted(off - on), sorted(on - off)
        s = stats['on']
        out[name] = {'caught_off': len(off), 'caught_on': len(on), 'lost': lost, 'gained': gained,
                     'lost_safety': [x for x in lost if x[1] in SAFETY], 'false_alerts_off': fa['off'],
                     'false_alerts_on': fa['on'], 'windows_due': s['due'], 'windows_classified': s['windows'],
                     'skipped_share': 1 - s['windows'] / s['due']}
        d = out[name]
        print(f"{name:24s} caught {len(off)} -> {len(on)} (lost {dict(Counter(a for _, a in lost))}, safety lost "
              f"{len(d['lost_safety'])}); false alerts {fa['off']} -> {fa['on']}; classifier runs skipped "
              f"{s['due'] - s['windows']}/{s['due']} = {100 * d['skipped_share']:.1f} %", flush=True)
    for name, path in rooms.items():   # an empty room on its own: 30 s of noise looped to 5 minutes
        x = np.tile(np.fromfile(path, '<i2'), 10)
        long = run_dir / f'room_{name}_5min.s16'
        x.tofile(long)
        h, s = run_harness(exe, [(name, long, 0.0)], [], 1)
        long.unlink()
        out[f'empty room {name}'] = {'windows_due': s['due'], 'windows_classified': s['windows'],
                                     'alerts': len(h.get(name, []))}
        print(f"empty room {name:9s} 5 min: classifier runs {s['windows']}/{s['due']}, alerts {len(h.get(name, []))}")
    return out


def speech_stream_file(fold, out_dir):
    import sound_model_train as T
    rows = [r for r in C.read_speech_manifest() if r['fold'] == fold]
    x = T.speech_stream([C.load_s16(C.SPEECH / 'pcm' / r['file']) for r in rows])
    path = out_dir / f'speech_fold{fold}.s16'
    x.astype('<i2').tofile(path)
    return path, len(x) / 16000.0


def label_name(category):
    return C.ESC_TO_LABEL.get(category, 'Other')


# ------------------------------------------------------------------ aggregation

def clip_scores(rows, hits, classes):
    """Per class: positives, TP clips, FP clips (non-class clips with that alert), FP events."""
    out = {}
    for lab in classes:
        pos = [r for r in rows if label_name(r['category']) == lab]
        tp = sum(1 for r in pos if any(a == lab and t >= 0 for t, a, _ in hits.get(r['id'], [])))
        fp_clips = [r for r in rows if label_name(r['category']) != lab and
                    any(a == lab for t, a, _ in hits.get(r['id'], []))]
        out[lab] = {'positives': len(pos), 'tp': tp, 'fp_clips': len(fp_clips),
                    'fp_by_category': dict(Counter(r['category'] for r in fp_clips).most_common())}
        d = out[lab]
        d['recall'] = tp / len(pos) if pos else None
        d['recall_wilson95'] = C.wilson(tp, len(pos))
        d['precision'] = tp / (tp + len(fp_clips)) if tp + len(fp_clips) else None
    return out


def fa_per_hour(rows, hits, which='Other'):
    """Alert events on clips whose label is `which` (Other), by alert class."""
    neg = [r for r in rows if label_name(r['category']) == which]
    hours = len(neg) * 5.0 / 3600.0
    ev = Counter()
    src = Counter()
    by_cat = defaultdict(Counter)
    for r in neg:
        for t, a, so in hits.get(r['id'], []):
            ev[a] += 1
            src[f'{a}/{so}'] += 1
            by_cat[a][r['category']] += 1
    n = sum(ev.values())
    return {'clips': len(neg), 'hours': hours, 'events': n, 'per_hour': n / hours if hours else None,
            'per_hour_upper95': C.poisson_upper(n) / hours if hours else None,
            'by_alert': dict(ev.most_common()), 'by_alert_source': dict(src.most_common()),
            'by_alert_category': {a: dict(c.most_common()) for a, c in by_cat.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cv-run', required=True)
    ap.add_argument('--json', type=Path)
    ap.add_argument('--workers', type=int, default=max(2, (os.cpu_count() or 4) - 2))
    ap.add_argument('--seed', type=int, default=20261208)
    ap.add_argument('--quick', action='store_true', help='clean condition only')
    ap.add_argument('--int8', action='store_true')
    ap.add_argument('--gate', choices=('on', 'off'), default='on')
    ap.add_argument('--gate-check', action='store_true')
    ap.add_argument('--splits', default='1,2,3,4,5', help='test folds to evaluate (all five for the report)')
    args = ap.parse_args()
    run_dir = C.MODELS / args.cv_run
    exe = build_harness(run_dir / 'build')
    if args.gate_check:
        res = gate_check(exe, run_dir, [int(x) for x in args.splits.split(',')], args.workers)
        if args.json:
            args.json.write_text(json.dumps({'date': datetime.date.today().isoformat(), 'cv_run': args.cv_run,
                                             'conditions': res}, indent=1))
        return
    meta = C.read_meta()
    rng = np.random.default_rng(args.seed)
    cond = defaultdict(lambda: {'rows': [], 'hits': {}})   # condition -> rows (with id) + hits
    speech = defaultdict(lambda: {'hours': 0.0, 'events': Counter()})
    snr_res = defaultdict(lambda: {'tp': Counter(), 'pos': Counter(), 'lead_fa': Counter(), 'jobs': 0})
    split_info = {}
    stats_total = Counter()
    for k in [int(x) for x in args.splits.split(',')]:
        info = json.loads((run_dir / f'split{k}.json').read_text())
        assert info['test_fold'] == k
        thr = info['thresholds']
        split_info[k] = {'val_fold': info['val_fold'], 'train_folds': info['train_folds'],
                         'thresholds': {lab: (v['thr'], v['k']) for lab, v in thr.items()}}
        blob = export_blob(run_dir / f'split{k}.pt', run_dir / f'split{k}.f32')
        base = ['--weights', str(blob)] + policy_arg(thr) + ['--gate', args.gate]
        if args.int8:
            base += ['--int8', str(export_int8(run_dir / f'split{k}.pt', info['train_folds'], run_dir / f'split{k}.i8'))]
        rows = [dict(r, id=r['filename']) for r in meta if r['fold'] == k]
        clean_jobs = [(r['id'], C.cache_path(r['filename']), 0.0) for r in rows]
        for fusion in (['either', 'rule', 'model'] if not args.quick else ['either']):
            hits, st = run_harness(exe, clean_jobs, base + ['--fusion', fusion], args.workers)
            stats_total.update(st)
            cond[f'clean/{fusion}']['rows'] += rows
            cond[f'clean/{fusion}']['hits'].update(hits)
        print(f'split {k}: clean done', flush=True)
        sp_path, sp_s = speech_stream_file(k, run_dir)
        for g in ([0] if args.quick else [0, 12]):
            hits, _ = run_harness(exe, [('speech', sp_path, float(g))], base, 1)
            speech[f'{g:+d}dB']['hours'] += sp_s / 3600.0
            speech[f'{g:+d}dB']['events'].update(f'{a}/{so}' for _, a, so in hits.get('speech', []))
        if args.quick:
            continue
        for g in GAINS:
            jobs = [(r['id'], C.cache_path(r['filename']), float(g)) for r in rows]
            hits, _ = run_harness(exe, jobs, base, args.workers)
            cond[f'gain{g:+d}dB']['rows'] += rows
            cond[f'gain{g:+d}dB']['hits'].update(hits)
        targets = [r for r in rows if label_name(r['category']) != 'Other']
        for ncat in C.ROBUST_NOISE:
            noise = [r for r in rows if r['category'] == ncat]
            pairs = [(t, noise[int(rng.integers(len(noise)))]) for t in targets]
            for snr in SNRS:
                jobs = []
                for t, n in pairs:
                    ps = C.active_power(C.load_s16(C.cache_path(t['filename'])))
                    pn = float(np.mean(C.load_s16(C.cache_path(n['filename'])).astype(np.float64) ** 2))
                    ng = 10 * math.log10(ps / pn) - snr if ps > 0 and pn > 0 else -120.0
                    jobs.append((f"{t['id']}+{n['filename']}", C.cache_path(t['filename']), 0.0,
                                 C.cache_path(n['filename']), ng, LEAD_MS))
                hits, _ = run_harness(exe, jobs, base, args.workers)
                key = f'{ncat}@{snr}dB'
                for (t, n), j in zip(pairs, jobs):
                    lab = label_name(t['category'])
                    h = hits.get(j[0], [])
                    snr_res[key]['pos'][lab] += 1
                    snr_res[key]['tp'][lab] += int(any(a == lab and tt >= 0 for tt, a, _ in h))
                    snr_res[key]['lead_fa'][lab] += int(any(tt < 0 and a in TARGETS for tt, a, _ in h))
                snr_res[key]['jobs'] += len(jobs)
        print(f'split {k}: robustness done', flush=True)

    report = {'date': datetime.date.today().isoformat(), 'cv_run': args.cv_run, 'int8': args.int8, 'gate': args.gate,
              'dataset': 'ESC-50 (Piczak 2015, CC BY-NC 3.0), 5-fold CV; Turkish TTS speech (Piper + espeak-ng)',
              'note': 'ESC-50 folds 4-5 were used once as the test set of the earlier glass heuristic.',
              'splits': split_info, 'conditions': {}, 'speech': {}, 'robustness_snr': {}}
    for name, c in cond.items():
        report['conditions'][name] = {
            'scores': clip_scores(c['rows'], c['hits'], TARGETS + RULE_ONLY),
            'other_fa': fa_per_hour(c['rows'], c['hits']),
            'alerts': {k: v for k, v in c['hits'].items() if v},
        }
    for g, s in speech.items():
        n = sum(s['events'].values())
        report['speech'][g] = {'hours': s['hours'], 'events': n, 'per_hour': n / s['hours'] if s['hours'] else None,
                               'per_hour_upper95': C.poisson_upper(n) / s['hours'] if s['hours'] else None,
                               'by_alert': dict(s['events'].most_common())}
    for key, s in snr_res.items():
        report['robustness_snr'][key] = {lab: {'tp': s['tp'][lab], 'pos': s['pos'][lab], 'lead_in_fa': s['lead_fa'][lab]}
                                         for lab in TARGETS}
    if stats_total['frames']:
        report['host_cost'] = {
            'ns_per_frame': stats_total['ns_frame_sum'] / max(1, stats_total['frames'] - stats_total['windows']),
            'ns_per_window': stats_total['ns_window_sum'] / max(1, stats_total['windows']),
            'windows_due': stats_total['due'], 'windows_classified': stats_total['windows']}
    print_report(report)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=list))
        print(f'\nreport: {args.json}')


def print_report(rep):
    c = rep['conditions']['clean/either']
    print('\n== clean, 5 test folds (clip level; recall = clips of the class with >= 1 alert of the class)')
    print(f"{'class':13s} {'recall':>12s} {'precision':>14s}  false-positive clips by category")
    for lab, s in c['scores'].items():
        if not s['positives'] and not s['fp_clips']:
            continue
        lo, hi = s['recall_wilson95']
        prec = f"{s['tp']}/{s['tp'] + s['fp_clips']}" if s['tp'] + s['fp_clips'] else '-'
        rec = f"{s['tp']}/{s['positives']}" if s['positives'] else '-'
        print(f"{lab:13s} {rec:>12s} {prec:>14s}  {s['fp_by_category']}")
    fa = c['other_fa']
    print(f"Other clips: {fa['clips']} ({fa['hours']:.2f} h): {fa['events']} alerts -> {fa['per_hour']:.1f}/h "
          f"(95% upper {fa['per_hour_upper95']:.1f}/h) {fa['by_alert_source']}")
    for a, cats in fa['by_alert_category'].items():
        print(f"    {a}: {cats}")
    for g, s in rep['speech'].items():
        print(f"speech {g}: {s['hours'] * 60:.1f} min, {s['events']} alerts -> {s['per_hour']:.1f}/h "
              f"(95% upper {s['per_hour_upper95']:.1f}/h) {s['by_alert']}")
    for name in ('clean/rule', 'clean/model', 'clean/either'):
        if name in rep['conditions']:
            sc = rep['conditions'][name]['scores']
            fa = rep['conditions'][name]['other_fa']['by_alert']
            print(f"{name:13s} " + '  '.join(f"{lab} {sc[lab]['tp']}/{sc[lab]['positives']} fp {sc[lab]['fp_clips']} "
                                          f"(Other ev {fa.get(lab, 0)})" for lab in FUSED))
    for name, cc in rep['conditions'].items():
        if name.startswith('gain'):
            sc = cc['scores']
            print(f"{name}: " + ' '.join(f"{lab} {sc[lab]['tp']}/{sc[lab]['positives']}" for lab in TARGETS)
                  + f"; Other FA {cc['other_fa']['events']} ({cc['other_fa']['per_hour']:.1f}/h)")
    for key, s in rep['robustness_snr'].items():
        tp = sum(v['tp'] for v in s.values())
        pos = sum(v['pos'] for v in s.values())
        lead = sum(v['lead_in_fa'] for v in s.values())
        print(f"{key:12s} {tp}/{pos}: " + ' '.join(f"{lab} {v['tp']}/{v['pos']}" for lab, v in s.items())
              + f"; lead-in FA {lead}")
    if 'host_cost' in rep:
        print(f"host cost: {rep['host_cost']['ns_per_frame'] / 1000:.1f} us/frame, "
              f"{rep['host_cost']['ns_per_window'] / 1000:.1f} us/window (x86, -O2; indicative only)")


if __name__ == '__main__':
    main()
