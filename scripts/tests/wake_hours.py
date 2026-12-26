"""The "Rehber" network (wake_net.py) alone, without the bridge's text, as the watch uses it: how many calls it hears (the
sentences of wake_exam.py), and how often it wakes by itself in hours of ordinary Turkish speech and of everyday sounds.

    .tools/agent-e2e/bin/python scripts/tests/wake_hours.py --split dev      # to choose the thresholds
    .tools/agent-e2e/bin/python scripts/tests/wake_hours.py --split blind    # once, after they are chosen

The speech is synthetic (wake_voice_bank.py --what talk: sentences and voice settings no network was trained on, the same
Piper and MMS engines), read one sentence after another at changing loudness. Everyday sounds: ESC-50 fold 5, not in the
training. --int8 (needs .tools/sound-ml/bin/python): the whole-number network of the watch (firmware/sensors/WakeWordNet.h).
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[_v] = '1'   # one process per core instead
import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for _p in ('scripts/hardware', 'scripts/firmware', 'services/ocr', 'scripts/tests'):
    sys.path.insert(0, str(ROOT / _p))
SHARDS = {'dev': range(0, 10), 'blind': range(10, 100)}   # of bank/talk
REST_S = 2.0                                              # as the watch: one call at most every two seconds
NET = None


def start(path, int8):
    global NET
    import wake_word as ww
    NET = ww.WakeNet.load(path)
    if int8:
        import wake_net_quantize as q
        NET = q.Int8Net(NET, q.quantize(NET, q.calibration(300)))


def scores(x):
    t, p = NET.score_clip(x)
    return list(zip(t.tolist(), p.tolist()))


def calls(row, threshold):
    n, last = 0, -REST_S
    for t, p in row:
        if p >= threshold and t - last >= REST_S:
            n, last = n + 1, t
    return n


def speech(split):
    """Minutes of talk: float32 16 kHz."""
    import wake_voice_bank as bank
    out, rng = [], np.random.default_rng(1)
    for sp, clips in bank.load('talk'):
        if int(sp['name'][4:]) not in SHARDS[split]:
            continue
        cur = []
        for x, _, _ in clips:
            cur += [x * 10 ** (rng.uniform(-20, 0) / 20), np.zeros(int(rng.uniform(0.15, 0.9) * 16000), np.float32)]
            if sum(map(len, cur)) > 60 * 16000:
                y = np.concatenate(cur)
                out.append((y + rng.normal(0, 3e-4, len(y))).astype(np.float32))
                cur = []
    return out


def main():
    import eval_wake_word as ew
    import wake_word as ww
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--split', default='dev', choices=sorted(SHARDS))
    ap.add_argument('--net', default=str(ww.NET_FILE))
    ap.add_argument('--int8', action='store_true')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 4))
    a = ap.parse_args()
    t0 = time.time()
    import wake_exam
    exam = list(wake_exam.clips(a.split))
    sets = {'konuşma': speech(a.split),
            'çevre sesi': [np.fromfile(p, '<i2').astype(np.float32) / 32768 for p in sorted((ew.ESC / 'pcm16k' / 'kaiser80-v1').glob('5-*.s16'))]}
    with ProcessPoolExecutor(a.jobs, initializer=start, initargs=(a.net, a.int8)) as pool:
        got = {k: list(pool.map(scores, v, chunksize=2)) for k, v in sets.items()}
        best = [max((p for _, p in r), default=0.0) for r in pool.map(scores, [x for _, x in exam], chunksize=8)]
    hours = {k: sum(map(len, v)) / 16000 / 3600 for k, v in sets.items()}
    print(f"{Path(a.net).name}{' (int8)' if a.int8 else ''}, {a.split}: " + ', '.join(f'{h:.2f} sa {k}' for k, h in hours.items()) + f', {time.time() - t0:.0f} sn')
    for thr in (0.5, 0.7, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998):
        n = {k: sum(calls(r, thr) for r in v) for k, v in got.items()}
        hit = {w: [p >= thr for (r, _), p in zip(exam, best) if r['wake'] == w] for w in (True, False)}
        print(f'  eşik {thr}: "Rehber" {sum(hit[True])}/{len(hit[True])}, başka söz {sum(hit[False])}/{len(hit[False])}, yanlış uyanma: '
              + ', '.join(f'{k} {n[k]} ({n[k] / hours[k]:.1f}/sa)' for k in n))
    thr = ww.WakeNet.load(a.net).watch
    rows = [(r['cond'], p >= thr) for (r, _), p in zip(exam, best) if r['wake']]
    print(f'  saatin eşiği {thr}: ' + ', '.join(f'{c} {sum(h for k, h in rows if k == c)}/{sum(k == c for k, _ in rows)}' for c in wake_exam.CONDITIONS))
    wrong = {}
    for (r, _), p in zip(exam, best):
        if not r['wake'] and p >= thr:
            wrong[r['said']] = wrong.get(r['said'], 0) + 1
    print('  uyandıran başka sözler:', ', '.join(f'{t} {n}' for t, n in sorted(wrong.items(), key=lambda t: -t[1])[:6]) or 'yok')


if __name__ == '__main__':
    main()
