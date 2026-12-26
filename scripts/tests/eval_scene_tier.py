"""Sahne katmanının (services/ocr/scene.py) yönü ve cümlesi: Gemma'nın "sağında / solunda / saat N" sözü mü doğru,
verdiği kutunun koordinatı mı; `visible_text` alanı üretilmeyince cümle bozuluyor mu, kaç jeton kazanılıyor?

Kareler yapay: eval_live_look.py'nin çizimleri (kapı, açık kapı, direk, kişi, hız tabelası, okul tabelası, ilaç kutusu),
her nesne bilinen bir yanda (sol / orta / sağ, eşit sayıda). Her kare iki soruyla gider: boş soru ("önümde ne var") ve
"X nerede?". Model çağrısı üretimdekiyle aynıdır: SceneDescriber.build_request + local_vlm.chat_json, 768 piksel (hızlı)
ya da 640x480 ne verirse. Türler (--variants):
- base: kutusuz istek (kullanıcı yer sormadıkça üretimdeki).
- notext: visible_text üretilmez (yalnız ölçüm: üretimde yok).
- box: cümlede ilk anılan şeyin kutusu da istenir; yön kutudan hesaplanır (üretimde yalnız "nerede" sorusunda).
Puanlama: nesneden söz etti mi (eval_live_look.TOPIC_WORDS); cümledeki yön sözü doğru / ters / yok; kutunun yanı
doğru / yanlış / yok; kullanıcının duyacağı cümlenin yönü (scene.settle_direction sonrası) doğru / yanlış / yok.

Harcanan tohumlar (eval_live_look ile aynı çizim tohumları: 1, 2, 3, 7). Sonraki tohum >= 8.

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_scene_tier.py --seeds 1,2 --reuse-seed \\
      --out .tools/datasets/scene-eval/dir-s12.json
"""
import argparse
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
sys.path.insert(0, str(ROOT / 'scripts' / 'tests'))
import eval_live_look as ell  # noqa: E402
import live_look  # noqa: E402
import local_vlm  # noqa: E402
import scene  # noqa: E402

SPENT_SEEDS = ell.SPENT_SEEDS
W = ell.W
X = {'left': 0.2, 'mid': 0.5, 'right': 0.8}
ASK = {'door': 'Kapı nerede?', 'open_door': 'Kapı nerede?', 'pole': 'Direk nerede?', 'person': 'Kimse var mı, nerede?',
       'speed_sign': 'Tabela nerede?', 'school_sign': 'Tabela nerede?', 'medicine': 'İlaç kutusu nerede?'}
SIDE_TR = {'solda': 'left', 'önünde': 'mid', 'sağda': 'right'}


def frames(seed):
    rnd = random.Random(seed)
    out = []
    places = {'corridor': ell.Scene(rnd, 'corridor'), 'street': ell.Scene(rnd, 'street'),
              'table': ell.Scene(rnd, 'table')}
    specs = [('corridor', {'kind': k, 'side': s}) for k in ('door', 'open_door') for s in ('left', 'right')]
    for pos, f in X.items():
        x = W * f
        specs += [('street', {'kind': 'pole', 'x': x}), ('street', {'kind': 'speed_sign', 'x': x, 'value': '50'}),
                  ('street', {'kind': 'school_sign', 'x': x}),
                  ('street', {'kind': 'person', 'person': True, 'px': x, 'shirt': (30, 90, 200)}),
                  ('table', {'kind': 'medicine', 'x': {'left': 20, 'mid': 190, 'right': 350}[pos],
                             'name': 'PAROL', 'stripe': (200, 40, 40)})]
    for place, what in specs:
        im, box = ell.render(places[place], what, rnd)
        out.append({'kind': what['kind'], 'box': box, 'side': SIDE_TR[live_look.side_of(box)],
                    'jpeg': ell.encode(im, rnd.randrange(70, 90))})
    return out


def request(tier, variant, jpeg, question):
    payload = tier.build_request(jpeg, question=question, locate=variant == 'box')
    if variant == 'notext':
        full = payload['format']
        payload['format'] = {**full, 'properties': {k: v for k, v in full['properties'].items() if k != 'visible_text'},
                             'required': [k for k in full['required'] if k != 'visible_text']}
    return payload


def label_run(tier, variants, seed, count):
    """Text-rich product labels (benchmark_dual_reader's, known truth): does dropping `visible_text`, which Gemma
    writes before critical_values, cost the values? Only Gemma's own reading is graded; Tesseract checks it later."""
    import benchmark_dual_reader as bdr  # noqa: PLC0415
    rng = random.Random(seed)
    labels = []
    for i in range(count):
        lines, truths, traps = bdr.make_label(rng, (['medicine'] * 2 + ['price', 'food'])[i % 4])
        labels.append((truths, bdr.render(rng, lines, i % 3), i % 3))
    rows = []
    for variant in variants:
        for i, (truths, jpeg, level) in enumerate(labels):
            payload = request(tier, variant, jpeg, 'Bunda ne yazıyor?')
            t0 = time.perf_counter()
            try:
                data, _usage, _ = local_vlm.chat_json(tier.url, payload, 60)
                got = scene.validate_scene({'visible_text': '', **data})
            except (local_vlm.LocalModelError, scene.SceneUnavailable) as e:
                rows.append({'variant': variant, 'i': i, 'level': level, 'error': e.reason})
                continue
            ms = round((time.perf_counter() - t0) * 1000)
            grades = {}
            for kind, truth in truths.items():
                read = [v['value'] for v in got['critical_values'] if v['kind'] == kind]
                want = bdr.canon(kind, truth)
                grades[kind] = ('right' if any(bdr.canon(kind, v) == want for v in read) else
                                'wrong' if any(bdr.canon(kind, v) for v in read) else 'missing')
            rows.append({'variant': variant, 'i': i, 'level': level, 'truths': truths, 'grades': grades,
                         'critical': got['critical_values'], 'speech': got['speech'],
                         'visible_text': got['visible_text'], 'ms': ms, 'timing': dict(local_vlm.TIMINGS[-1])})
    for variant in variants:
        ok = [r for r in rows if r['variant'] == variant and 'error' not in r]
        tally = {}
        for r_ in ok:
            for g in r_['grades'].values():
                tally[g] = tally.get(g, 0) + 1
        print(f"{variant}: {len(ok)} etiket, hata {[r_['error'] for r_ in rows if r_['variant'] == variant and 'error' in r_]}; "
              f"değerler {tally}; jeton medyan {statistics.median(r_['timing'].get('output', 0) for r_ in ok):.0f}, üretim "
              f"{statistics.median(r_['timing'].get('eval_ms', 0) for r_ in ok):.0f} ms, toplam "
              f"{statistics.median(r_['ms'] for r_ in ok):.0f} ms", flush=True)
    return rows


_CLOCK = {'bir': 'right', 'iki': 'right', 'üç': 'right', 'dört': 'right', 'beş': 'right', 'on iki': 'mid', 'altı': 'mid',
          'yedi': 'left', 'sekiz': 'left', 'dokuz': 'left', 'on bir': 'left', 'on': 'left'}


def word_side(text):
    """'left' | 'right' | 'mid' | 'both' | None: the side a sentence names (sağ / sol / saat N / önünde)."""
    t = scene.tr_lower(text)
    m = re.search(r'\bsaat\s+(on bir|on iki|on|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz)\s+yön', t)
    if m:
        return _CLOCK[m.group(1)]
    left = bool(re.search(r'\bsol(?!uk|uc|un?um|ucan)\w*', t))
    right = bool(re.search(r'\bsağ(?!la|lı|ır|an)\w*', t))
    if left and right:
        return 'both'
    if left or right:
        return 'left' if left else 'right'
    return 'mid' if re.search(r'\b(?:tam )?(?:önünde|önünüzde|karşında|karşıda|ortada|ortasında)\b', t) else None


def side_grade(got, want):
    if got is None:
        return 'none'
    if got == want:
        return 'ok'
    return 'opposite' if {got, want} == {'left', 'right'} else 'off'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', default='1')
    ap.add_argument('--variants', default='base,notext,box')
    ap.add_argument('--out')
    ap.add_argument('--reuse-seed', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--labels', type=int, default=0, help='yön yerine bu kadar yazılı etiket (tohum --seeds\'in ilki)')
    args = ap.parse_args(argv)
    seeds = [int(s) for s in args.seeds.split(',')]
    if not args.reuse_seed and any(s in SPENT_SEEDS for s in seeds):
        ap.error(f'harcanmış tohum: {SPENT_SEEDS}')
    tier = scene.SceneDescriber(enabled=True)
    if args.labels:
        rows = label_run(tier, args.variants.split(','), seeds[0], args.labels)
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps({'seed': seeds[0], 'rows': rows}, ensure_ascii=False, indent=1),
                                      encoding='utf-8')
        return 0
    rows = []
    for variant in args.variants.split(','):
        for seed in seeds:
            items = frames(seed)
            for n, item in enumerate(items[:args.limit or None]):
                for q in ('', ASK[item['kind']]):
                    payload = request(tier, variant, item['jpeg'], q)
                    t0 = time.perf_counter()
                    try:
                        data, usage, _ = local_vlm.chat_json(tier.url, payload, 60)
                        got = scene.validate_scene({'visible_text': '', **data})
                    except (local_vlm.LocalModelError, scene.SceneUnavailable) as e:
                        rows.append({'variant': variant, 'seed': seed, 'n': n, 'kind': item['kind'], 'q': q,
                                     'error': e.reason})
                        continue
                    ms = round((time.perf_counter() - t0) * 1000)
                    box = live_look.valid_box(got.get('box'))
                    heard = scene.settle_direction(got['speech'], got.get('box')) if variant == 'box' else got['speech']
                    row = {'variant': variant, 'seed': seed, 'n': n, 'kind': item['kind'], 'q': q, 'want': item['side'],
                           'truth_box': item['box'], 'speech': got['speech'], 'hazards': got['hazards'], 'box': box,
                           'raw_box': data.get('box'),
                           'visible_text': got.get('visible_text'), 'critical': got['critical_values'],
                           'topic': bool(re.search(ell.TOPIC_WORDS[item['kind']], live_look.fold(got['speech']))),
                           'word': side_grade(word_side(got['speech']), item['side']),
                           'box_side': side_grade(SIDE_TR[live_look.side_of(box)] if box else None, item['side']),
                           'heard': heard, 'heard_side': side_grade(word_side(heard), item['side']),
                           'ms': ms, 'timing': dict(local_vlm.TIMINGS[-1]) if local_vlm.TIMINGS else {}}
                    rows.append(row)
                    print(f"{variant:6} s{seed} {n:2} {item['kind']:11} {item['side']:5} {'?' if q else ' '} "
                          f"topic={int(row['topic'])} word={row['word']:8} box={row['box_side']:8} "
                          f"heard={row['heard_side']:8} {row['timing'].get('output')} jeton {ms} ms | {heard[:110]}",
                          flush=True)
    for variant in args.variants.split(','):
        for label, sel in (('boş soru', [r for r in rows if r['variant'] == variant and not r['q']]),
                           ('"nerede"', [r for r in rows if r['variant'] == variant and r['q']])):
            ok = [r for r in sel if 'error' not in r]
            if not ok:
                continue

            def count(key, _ok=ok):
                c = {}
                for r in _ok:
                    c[r[key]] = c.get(r[key], 0) + 1
                return dict(sorted(c.items()))
            print(f"\n{variant} {label}: {len(ok)} kare, hata {len(sel) - len(ok)}; nesneden söz {sum(r['topic'] for r in ok)}"
                  f"; söz {count('word')}; kutu {count('box_side')}; duyulan {count('heard_side')}")
            print(f"   üretilen jeton medyan {statistics.median(r['timing'].get('output', 0) for r in ok):.0f}, "
                  f"üretim {statistics.median(r['timing'].get('eval_ms', 0) for r in ok):.0f} ms, "
                  f"toplam {statistics.median(r['ms'] for r in ok):.0f} ms; cümle "
                  f"{statistics.median(len(r['speech'].split()) for r in ok):.0f} sözcük")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({'seeds': seeds, 'rows': rows}, ensure_ascii=False, indent=1),
                                  encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
