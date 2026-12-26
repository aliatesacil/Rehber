"""Kırık parça bulucunun (services/ocr/glass.py) yerel Gemma ile yerdeki parçaları ne kadar bulduğunu ölçer.

Zeminler yapay (1024x768): fayans, parke, halı, düz beton; üzerlerine bilinen yerlere parça kümesi çizilir: saydam cam
(ince parlak kenar, hafif ton farkı, parlama), beyaz seramik, yeşil şişe camı. Tuzak kareler parçasızdır: boş zemin,
su damlası, kâğıt, ışık yansıması. Her tarama 3 karedir (üretimdeki gibi); karelerin bir kısmı kol hareketiyle bulanık.
Model çağrısı üretimdekiyle aynıdır: glass.prepare_frame + GlassFinder.find.

Puanlama:
- küme bulundu: model kutularından birinin merkezi kümenin kutusunda (%40 pay) ya da kutular örtüşüyor (IoU >= 0,1).
- boş kutu: hiçbir kümeye denk gelmeyen kutu (yanlış yöne gönderir). Parçasız karede ayrıca sayılır.
Kareler çizim: gerçek kırıkla, gerçek zeminde ve bilek kamerasıyla ölçülmedi; gerçek bulma oranı bilinmiyor.

Harcanan tohumlar: 1, 2 (geliştirme, 20 Ara 2026: kutu biçimi ve tek kare istekleri bunlarla seçildi). Sonraki >= 3.

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_glass_shards.py --seeds 1,2 --reuse-seed --out x.json
  ... --service /eski/ağaç/services/ocr   (önce/sonra karşılaştırması: modül oradan yüklenir)
"""
import argparse
import io
import json
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPENT_SEEDS = (1, 2)
W, H = 1024, 768
SCANS = 12


def _jit(rnd, c, k=14):
    return tuple(max(0, min(255, v + rnd.randint(-k, k))) for v in c)


def floor(rnd, kind):
    from PIL import Image, ImageDraw, ImageFilter
    base = {'tile': (196, 192, 184), 'wood': (150, 108, 70), 'carpet': (92, 84, 110), 'concrete': (140, 140, 138)}[kind]
    base = _jit(rnd, base, 18)
    im = Image.new('RGB', (W, H), base)
    d = ImageDraw.Draw(im)
    if kind == 'tile':
        step = rnd.randint(190, 260)
        for x in range(rnd.randint(0, step), W, step):
            d.line([(x, 0), (x + rnd.randint(-12, 12), H)], fill=tuple(v - 40 for v in base), width=5)
        for y in range(rnd.randint(0, step), H, step):
            d.line([(0, y), (W, y + rnd.randint(-12, 12))], fill=tuple(v - 40 for v in base), width=5)
    elif kind == 'wood':
        y = 0
        while y < H:
            h = rnd.randint(70, 100)
            c = _jit(rnd, base, 12)
            d.rectangle([0, y, W, y + h], fill=c)
            for _ in range(5):
                gy = y + rnd.randint(5, h - 5)
                d.line([(0, gy), (W, gy + rnd.randint(-5, 5))], fill=tuple(v - 9 for v in c), width=1)
            d.line([(0, y), (W, y)], fill=tuple(v - 45 for v in base), width=3)
            y += h
    noise = Image.effect_noise((W, H), 34 if kind == 'carpet' else 14).convert('RGB')
    im = Image.blend(im, noise, 0.16 if kind == 'carpet' else 0.06)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def shard(rnd, im, x, y, r, material):
    """One angular piece around (x, y), radius r; returns its pixel box."""
    import math
    from PIL import Image, ImageDraw
    n = rnd.randint(3, 6)
    angles = sorted(rnd.uniform(0, 2 * math.pi) for _ in range(n))
    pts = [(x + math.cos(a) * r * rnd.uniform(0.6, 1.0), y + math.sin(a) * r * rnd.uniform(0.45, 0.9)) for a in angles]
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(px + 4, py + 6) for px, py in pts], fill=(0, 0, 0, 70))   # shadow
    if material == 'clear':
        d.polygon(pts, fill=(225, 240, 245, 70))
        d.line(pts + pts[:1], fill=(250, 255, 255, 235), width=3)
        d.line(pts[:2], fill=(120, 150, 150, 220), width=4)
        hx, hy = pts[0]
        d.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], fill=(255, 255, 255, 255))
    elif material == 'ceramic':
        d.polygon(pts, fill=(246, 246, 242, 255))
        d.line(pts[:2], fill=(170, 165, 160, 255), width=4)
    else:
        d.polygon(pts, fill=(40, 110, 60, 190))
        d.line(pts + pts[:1], fill=(170, 230, 180, 230), width=3)
    im.paste(layer, (0, 0), layer)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def decoy(rnd, im, kind):
    from PIL import Image, ImageDraw, ImageFilter
    d = ImageDraw.Draw(im)
    x, y = rnd.randint(200, W - 250), rnd.randint(200, H - 200)
    if kind == 'paper':
        d.polygon([(x, y), (x + 150, y + 20), (x + 130, y + 120), (x - 15, y + 95)], fill=(244, 242, 230))
        for k in range(4):
            d.line([(x + 12, y + 22 + k * 18), (x + 112, y + 34 + k * 18)], fill=(120, 120, 120), width=2)
    elif kind == 'drops':
        for _ in range(6):
            px, py, r = x + rnd.randint(-90, 90), y + rnd.randint(-70, 70), rnd.randint(7, 16)
            d.ellipse([px - r, py - r * 0.7, px + r, py + r * 0.7], fill=tuple(max(0, v - 25) for v in im.getpixel((2, 2))))
            d.ellipse([px - r * 0.4, py - r * 0.4, px - r * 0.1, py - r * 0.15], fill=(250, 250, 250))
    elif kind == 'glare':
        g = Image.new('L', im.size, 0)
        ImageDraw.Draw(g).ellipse([x - 130, y - 70, x + 130, y + 70], fill=190)
        g = g.filter(ImageFilter.GaussianBlur(38))
        im.paste(Image.new('RGB', im.size, (255, 255, 250)), (0, 0), g)


def frame(rnd, floor_kind):
    """(jpeg, truth): truth = {'clusters': [(x0, y0, x1, y1) 0..1], 'material', 'decoy', 'blur'}."""
    from PIL import ImageFilter
    im = floor(rnd, floor_kind)
    clusters, material, fake = [], None, None
    if rnd.random() < 0.6:
        material = rnd.choice(('clear', 'clear', 'ceramic', 'green'))
        for _ in range(rnd.choice((1, 1, 2))):
            for _attempt in range(20):
                cx, cy = rnd.randint(140, W - 140), rnd.randint(140, H - 120)
                if all(abs(cx - (a[0] + a[2]) / 2 * W) > 320 for a in clusters):
                    break
            else:
                continue
            boxes = [shard(rnd, im, cx + rnd.randint(-70, 70), cy + rnd.randint(-50, 50), rnd.randint(14, 58), material)
                     for _ in range(rnd.randint(3, 7))]
            clusters.append((min(b[0] for b in boxes) / W, min(b[1] for b in boxes) / H,
                             max(b[2] for b in boxes) / W, max(b[3] for b in boxes) / H))
    else:
        fake = rnd.choice((None, 'paper', 'drops', 'glare'))
        decoy(rnd, im, fake)
    blur = rnd.choice((0.0, 0.0, 0.0, 9.0))   # a frame taken while the arm was still moving
    if blur:
        im = im.filter(ImageFilter.BoxBlur(blur))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=rnd.randint(72, 88))
    return buf.getvalue(), {'clusters': clusters, 'material': material, 'decoy': fake, 'blur': blur, 'floor': floor_kind}


def build(seed):
    rnd = random.Random(seed)
    return [[frame(rnd, kind) for _ in range(3)]
            for kind in [rnd.choice(('tile', 'wood', 'carpet', 'concrete')) for _ in range(SCANS)]]


def hits(box, cluster):
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    px, py = (cluster[2] - cluster[0]) * 0.4, (cluster[3] - cluster[1]) * 0.4
    if cluster[0] - px <= cx <= cluster[2] + px and cluster[1] - py <= cy <= cluster[3] + py:
        return True
    ix = max(0.0, min(box[2], cluster[2]) - max(box[0], cluster[0]))
    iy = max(0.0, min(box[3], cluster[3]) - max(box[1], cluster[1]))
    inter = ix * iy
    union = (box[2] - box[0]) * (box[3] - box[1]) + (cluster[2] - cluster[0]) * (cluster[3] - cluster[1]) - inter
    return union > 0 and inter / union >= 0.1


def report(rows):
    ok = [r for r in rows if not r.get('error')]
    frames = [f for r in ok for f in r['frames']]
    n = sum(len(f['clusters']) for f in frames)
    sharp = [f for f in frames if not f['blur']]
    print(f"\ntarama {len(rows)}, hata {[r['error'] for r in rows if r.get('error')]}")
    print(f"küme bulundu {sum(sum(f['found']) for f in frames)}/{n}; net karelerde "
          f"{sum(sum(f['found']) for f in sharp)}/{sum(len(f['clusters']) for f in sharp)}")
    for material in ('clear', 'ceramic', 'green'):
        sel = [f for f in frames if f['material'] == material]
        print(f"  {material}: {sum(sum(f['found']) for f in sel)}/{sum(len(f['clusters']) for f in sel)}")
    empty = [f for f in frames if not f['clusters']]
    print(f"boş kutu: parçalı karelerde {sum(f['stray'] for f in frames if f['clusters'])}, parçasız {len(empty)} karenin "
          f"{sum(1 for f in empty if f['stray'])}'inde ({ {d: sum(1 for f in empty if f['decoy'] == d and f['stray']) for d in (None, 'paper', 'drops', 'glare')} })")
    with_shards = [r for r in ok if any(f['clusters'] for f in r['frames'])]
    clean = [r for r in ok if not any(f['clusters'] for f in r['frames'])]
    print(f"tarama düzeyi: parça olan {len(with_shards)} taramanın {sum(1 for r in with_shards if r['n_boxes'])}'inde bir şey "
          f"söylendi; parçasız {len(clean)} taramanın {sum(1 for r in clean if r['n_boxes'])}'inde yanlış alarm")
    if ok:
        print(f"süre medyan {statistics.median(r['ms'] for r in ok):.0f} ms, en uzun {max(r['ms'] for r in ok)} ms")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', default='1')
    ap.add_argument('--out')
    ap.add_argument('--reuse-seed', action='store_true')
    ap.add_argument('--service', default=str(ROOT / 'services' / 'ocr'))
    ap.add_argument('--deadline', type=float, default=28.0)
    ap.add_argument('--edge', type=int, default=0, help='kare boyu denemesi (glass.GLASS_MAX_EDGE yerine)')
    ap.add_argument('--save-frames')
    args = ap.parse_args(argv)
    seeds = [int(x) for x in args.seeds.split(',')]
    if any(s in SPENT_SEEDS for s in seeds) and not args.reuse_seed:
        ap.error(f'harcanmış tohum: {SPENT_SEEDS}')
    sys.path.insert(0, args.service)
    import glass  # noqa: PLC0415
    if args.edge:
        glass.GLASS_MAX_EDGE = args.edge
    finder = glass.GlassFinder(enabled=True, deadline_s=args.deadline)
    rows = []
    for seed in seeds:
        for n, scan in enumerate(build(seed)):
            if args.save_frames:
                Path(args.save_frames).mkdir(parents=True, exist_ok=True)
                for k, (jpeg, t) in enumerate(scan):
                    (Path(args.save_frames) / f's{seed}_{n:02}_{k}_{t["material"] or t["decoy"]}.jpg').write_bytes(jpeg)
            t0 = time.perf_counter()
            try:
                found = finder.find([glass.prepare_frame(j) for j, _ in scan])
            except glass.GlassUnavailable as e:
                rows.append({'seed': seed, 'n': n, 'error': e.reason})
                print(seed, n, 'HATA', e.reason, flush=True)
                continue
            ms = round((time.perf_counter() - t0) * 1000)
            frames = []
            for k, (_, truth) in enumerate(scan):
                boxes = [s['box'] for s in found['shards'] if s['frame'] == k]
                frames.append({**truth, 'boxes': boxes,
                               'found': [any(hits(b, c) for b in boxes) for c in truth['clusters']],
                               'stray': sum(1 for b in boxes if not any(hits(b, c) for c in truth['clusters']))})
            rows.append({'seed': seed, 'n': n, 'ms': ms, 'n_boxes': len(found['shards']), 'frames': frames,
                         'flags': found['frames'], 'shards': found['shards'], 'usage': found.get('usage')})
            print(f"{seed} {n:2} {scan[0][1]['floor']:8} " + ' | '.join(
                f"{(f['material'] or '-' ):7} b{f['blur']:.0f} {sum(f['found'])}/{len(f['clusters'])} boş={f['stray']}"
                for f in frames) + f' {ms} ms', flush=True)
    report(rows)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({'seeds': seeds, 'service': args.service, 'rows': rows},
                                             ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
