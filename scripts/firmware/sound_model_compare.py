#!/usr/bin/env python3
"""Ses modeli denemelerini ve karar kurallarını aynı pencerelerde yan yana ölçer (PyTorch, hızlı).

Karşılaştırılanlar:
- CV koşuları (--runs): sound_model_train.py --cv ile eğitilmiş modeller. Her bölünmenin test katı o modele hiç
  gösterilmedi; eşikler yine yalnız doğrulama katında seçilir.
- Karar kuralları: bugünkü "son 3 pencerenin k'sı" (kofn) ile üstel ortalama + çift eşik (ema): p' = a·p + (1 − a)·p'
  açma eşiğini geçince uyarı, yeniden kurulmak için kapatma eşiğinin (açmanın yarısı) altına inmesi gerekir. İkisinin
  parametreleri aynı ölçütle aynı doğrulama katında seçilir.

Koşullar: temiz, −20 dB, +12 dB (int16'ya kırpılarak), test katının motor/tren/yağmur kayıtlarıyla 10 ve 0 dB SNR
(yalnız hedef kayıtlar), Türkçe konuşma akışı. Yalnız model uyarıları: kural algılayıcıları ve sessizlik kapısı
burada yok (onlar dahil ölçüm: sound_model_eval.py).

UYARI: ESC-50'nin bütün katları 7 Aralık 2026'dan beri görülmüş durumda. Buradaki fark bir geliştirme ölçümüdür,
genelleme kanıtı değildir.

Koşullar sırayla üretilip ölçülür (bellek ≈ 1 GB). Küçük koşu için --splits ve --conditions.

  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_compare.py --runs cv1 --json .tools/datasets/esc50/reports/...
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_compare.py --runs devA devB --splits 1,2,3 \\
      --rules kofn --conditions clean "-20 dB" "engine 10 dB"
"""
import argparse
import datetime
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_features as SF  # noqa: E402
import sound_ml_common as C  # noqa: E402
import sound_model_export as X  # noqa: E402
import sound_model_train as T  # noqa: E402

ALPHAS = (0.4, 0.5, 0.6, 0.8)
OFF_RATIO = 0.5
LEAD = 2 * 16000
COND_SEED = 20261220


def scaled(x, gain_db):
    return np.clip(np.rint(x.astype(np.float64) * 10 ** (gain_db / 20.0)), -32768, 32767).astype(np.int16)


GAINS = {'clean': 0, '-20 dB': -20, '+12 dB': 12}
CONDITIONS = tuple(GAINS) + tuple(f'{cat} {snr} dB' for cat in C.ROBUST_NOISE for snr in (10, 0))


def condition(name, meta):
    """[(row, pcm, lead windows to ignore for a catch)]"""
    if name in GAINS:
        return [(r, scaled(C.load_s16(C.cache_path(r['filename'])), GAINS[name]), 0) for r in meta]
    cat, snr, _ = name.split()
    rng = np.random.default_rng((COND_SEED, CONDITIONS.index(name)))
    items = []
    for r in meta:
        pool = [n for n in meta if n['category'] == cat and n['fold'] == r['fold']]
        pick = pool[int(rng.integers(len(pool)))]
        if C.label_of(r['category']) == 0:
            continue
        pcm, nx = C.load_s16(C.cache_path(r['filename'])), C.load_s16(C.cache_path(pick['filename'])).astype(np.float64)
        x = np.concatenate([np.zeros(LEAD), pcm.astype(np.float64)])
        ps, pn = C.active_power(pcm), float(np.mean(nx ** 2))
        if ps > 0 and pn > 0:
            x = x + np.resize(nx, len(x)) * math.sqrt(ps / pn / 10 ** (int(snr) / 10))
        items.append((r, scaled(x, 0), LEAD // SF.HOP))
    return items


def featurize(items):
    """Windows of every clip and, per clip, (row, first window, end, windows inside the noise lead-in)."""
    wins, spans, at = [], [], 0
    for r, x, lead in items:
        w, ends = T.clip_windows(x)
        spans.append((r, at, at + len(w), sum(1 for e in ends if e <= lead)))
        at += len(w)
        wins.append(w)
    return np.concatenate(wins), spans


def window_probs(models, feats, offset):
    """Probabilities per clip from the split whose test fold (offset 0) or validation fold (offset 1) holds it;
    clips of a fold without a model are left out."""
    w, spans = feats
    split = [(r['fold'] - 1 - offset) % 5 + 1 for r, _, _, _ in spans]
    owner = np.concatenate([np.full(b - a, k) for k, (_, a, b, _) in zip(split, spans)])
    p = np.zeros((len(w), T.N_CLASSES), np.float32)
    for k, m in models.items():
        p[owner == k] = T.predict(m, w[owner == k], batch=128)
    return [(C.label_of(r['category']), p[a:b], lead, r) for k, (r, a, b, lead) in zip(split, spans) if k in models]


def ema_alerts(p, thr, alpha, cooldown):
    hits, m, armed, last = [], 0.0, True, -10 ** 9
    for i, v in enumerate(p):
        m += alpha * (v - m)
        if m < thr * OFF_RATIO:
            armed = True
        if armed and m >= thr and i - last >= cooldown:
            hits.append(i)
            last, armed = i, False
    return hits


def alerts(rule, probs, c, par, cooldown):
    if rule == 'kofn':
        return T.alerts_for_class(probs, c, par[0], int(par[1]), cooldown_windows=cooldown)
    return ema_alerts(probs[:, c], par[0], par[1], cooldown)


def choose(rule, items, speech):
    """Same criterion as sound_model_train.choose_thresholds, for either rule."""
    out = {}
    for c in range(1, T.N_CLASSES):
        cd = int(C.COOLDOWN_S[C.LABELS[c]] * 2)
        best = None
        for second in ((1, 2) if rule == 'kofn' else ALPHAS):
            for thr in T.THR_GRID:
                par = (thr, second)
                tp = sum(1 for lab, p, _, _ in items if lab == c and alerts(rule, p, c, par, cd))
                fa = sum(len(alerts(rule, p, c, par, cd)) for lab, p, _, _ in items if lab != c)
                fa += len(alerts(rule, speech, c, par, cd))
                ok = fa <= T.FA_BUDGET
                key = (ok, tp if ok else -fa, -fa, thr, second if rule == 'kofn' else -second)
                if best is None or key > best[0]:
                    best = (key, par)
        out[c] = best[1]
    return out


def score(rule, items, pars):
    tp, pos = np.zeros(T.N_CLASSES, int), np.zeros(T.N_CLASSES, int)
    fa_other = fa_clips = 0
    for lab, p, lead, r in items:
        par = pars[r['fold']]
        for c in range(1, T.N_CLASSES):
            h = [i for i in alerts(rule, p, c, par[c], int(C.COOLDOWN_S[C.LABELS[c]] * 2)) if i >= lead]
            if c == lab:
                tp[c] += bool(h)
            elif h:
                fa_clips += 1
                fa_other += len(h) if lab == 0 else 0
        pos[lab] += 1
    hours = pos[0] * 5.0 / 3600.0
    return {'caught': int(tp.sum()), 'targets': int(pos[1:].sum()),
            'per_class': {C.LABELS[c]: int(tp[c]) for c in range(1, T.N_CLASSES)}, 'false_clip_alerts': fa_clips,
            'other_false_per_hour': fa_other / hours if hours else None, 'other_false': fa_other}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--runs', nargs='+', required=True)
    ap.add_argument('--rules', nargs='+', default=['kofn', 'ema'], choices=['kofn', 'ema'])
    ap.add_argument('--conditions', nargs='+', default=list(CONDITIONS), choices=CONDITIONS)
    ap.add_argument('--splits', default='1,2,3,4,5')
    ap.add_argument('--json', type=Path)
    ap.add_argument('--threads', type=int, default=4)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    splits = [int(x) for x in args.splits.split(',')]
    meta = C.read_meta()
    models = {run: {k: X.load_model(C.MODELS / run / f'split{k}.pt') for k in splits} for run in args.runs}
    rows = C.read_speech_manifest()
    speech = {f: T.clip_windows(T.speech_stream([C.load_s16(C.SPEECH / 'pcm' / r['file']) for r in rows
                                                 if r['fold'] == f]))[0]
              for f in sorted({g for k in splits for g in (k, k % 5 + 1)})}
    hours = sum(len(speech[k]) for k in splits) * 0.5 / 3600
    report = {'date': datetime.date.today().isoformat(), 'splits': splits, 'speech_hours': hours, 'runs': {},
              'note': 'development measurement: every ESC-50 fold had been seen before'}
    clean = featurize(condition('clean', meta))
    pars = {}
    for run in args.runs:
        val = window_probs(models[run], clean, 1)
        sp_val = {k: T.predict(m, speech[k % 5 + 1], batch=128) for k, m in models[run].items()}
        sp_test = {k: T.predict(m, speech[k], batch=128) for k, m in models[run].items()}
        for rule in args.rules:
            pr = {k: choose(rule, [v for v in val if v[3]['fold'] == k % 5 + 1], sp_val[k]) for k in splits}
            sp = sum(len(alerts(rule, sp_test[k], c, pr[k][c], int(C.COOLDOWN_S[C.LABELS[c]] * 2)))
                     for k in splits for c in range(1, T.N_CLASSES))
            pars[run, rule] = pr
            report['runs'][f'{run}/{rule}'] = {
                'conditions': {}, 'speech_false': sp,
                'parameters': {k: {C.LABELS[c]: v for c, v in p.items()} for k, p in pr.items()}}
            print(f'{run} / {rule}: speech {sp} false alerts in {hours * 60:.0f} min', flush=True)
    for name in args.conditions:
        feats = clean if name == 'clean' else featurize(condition(name, meta))
        print(f'\n== {name}')
        for run in args.runs:
            items = window_probs(models[run], feats, 0)
            for rule in args.rules:
                r = score(rule, items, pars[run, rule])
                report['runs'][f'{run}/{rule}']['conditions'][name] = r
                other = (f", Other {r['other_false']} = {r['other_false_per_hour']:.1f}/h"
                         if r['other_false_per_hour'] is not None else '')
                print(f"{run + '/' + rule:12s} caught {r['caught']}/{r['targets']}, false alerts on other clips "
                      f"{r['false_clip_alerts']}{other}  " + ' '.join(f'{a}:{b}' for a, b in r['per_class'].items()),
                      flush=True)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=1))
        print(f'\nreport: {args.json}')


if __name__ == '__main__':
    main()
