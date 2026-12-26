#!/usr/bin/env python3
"""Kadraj koçu ölçümü: yazı kadrajdan taşınca doğru yön önerisi veriliyor mu?

Yöntem (5 Aralık 2026):
- `benchmark_dual_reader.py` ile aynı Türkçe etiket metinleri, yazı bloğunun konumu bilinerek büyük
  bir tuvale çizilir.
- Senaryolar:
  - "sağ/sol/üst/alt": görüntü yazının içinden, bir kenarda satırları ya da kelimeleri keserek kırpılır.
  - "uzak": iki yandan birden kesilir.
  - "yakın": yazı görüntüye göre çok küçük.
  - "tamam": yazı kenarlardan uzakta, tamamen kadrajda.
- Bilekten çekime benzer hafif bozma uygulanır: eğiklik, bulanıklık, kontrast, gürültü, JPEG.
- Görüntü servisin gerçek yolundan geçer: `Engine._extract_raw_text` → gerçek Tesseract `txt tsv`
  → `analyze_framing`.

  - "yazısız" (`notext`, 11 Aralık 2026): düz kâğıt, ahşap damarı, kareli kumaş, barkod, kareli
    defter, şekiller. Yazı yokken "yaklaş" denmemeli (küçük yazı sezicisi `detect_small_text`).

Hedef: kesik yazıda doğru yön ≥ %95; tamamen kadrajdaki yazıda gereksiz öneri ≤ %5.
11 Aralık 2026: Tesseract'ın hiç kelime bulamadığı çok küçük yazıda "yaklaş", kelime kutusu yerine
satır izinden (`detect_small_text`) çıkar; yazısız karede yanlış "yaklaş" oranı ayrıca raporlanır.

Çalıştırma:
  .tools/placement-python/bin/python scripts/tests/benchmark_framing.py --trials 600 --seed 12
"""
import argparse
import json
import math
import random
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark_dual_reader as bdr  # noqa: E402  (Tesseract yolunu da ayarlar)
import app as app_module  # noqa: E402
from app import Engine, diagnose_image  # noqa: E402

SCENARIOS = ('right', 'left', 'up', 'down', 'farther', 'closer', 'ok', 'notext')
NOTEXT_KINDS = ('paper', 'wood', 'checker', 'barcode', 'grid', 'shapes')


def draw_notext(rng):
    """A frame with no text at all: what the wrist camera also sees between labels."""
    size = (rng.randint(1200, 1800), rng.randint(1200, 1800))
    kind = rng.choice(NOTEXT_KINDS)
    bg = rng.choice([(250, 248, 240), (214, 184, 140), (200, 205, 215), (238, 238, 238)])
    img = Image.new('RGB', size, bg)
    draw = ImageDraw.Draw(img)
    dark = tuple(max(0, c - rng.randint(60, 140)) for c in bg)
    w, h = size
    if kind == 'wood':
        y = 0
        while y < h:
            amp, period, phase = rng.uniform(2, 14), rng.uniform(150, 600), rng.uniform(0, 6.3)
            pts = [(x, y + amp * math.sin(x / period * 6.283 + phase)) for x in range(0, w + 20, 20)]
            draw.line(pts, fill=dark, width=rng.randint(1, 3))
            y += rng.randint(5, 22)
    elif kind == 'checker':
        cell = rng.randint(6, 28)
        for yy in range(0, h, cell):
            for xx in range((yy // cell) % 2 * cell, w, 2 * cell):
                draw.rectangle((xx, yy, xx + cell - 1, yy + cell - 1), fill=dark)
    elif kind == 'barcode':
        x = rng.randint(200, 500)
        top, bottom = rng.randint(300, 600), rng.randint(800, 1100)
        while x < w - 200:
            bw = rng.randint(2, 9)
            draw.rectangle((x, top, x + bw, bottom), fill=(20, 20, 20))
            x += bw + rng.randint(2, 9)
    elif kind == 'grid':
        step = rng.randint(14, 30)
        for xx in range(0, w, step):
            draw.line((xx, 0, xx, h), fill=dark, width=1)
        for yy in range(0, h, step):
            draw.line((0, yy, w, yy), fill=dark, width=1)
    elif kind == 'shapes':
        for _ in range(rng.randint(3, 12)):
            x0, y0 = rng.randint(0, w - 100), rng.randint(0, h - 100)
            box = (x0, y0, x0 + rng.randint(40, 400), y0 + rng.randint(40, 400))
            (draw.ellipse if rng.random() < 0.5 else draw.rectangle)(box, fill=dark)
    return img


def draw_block(rng, lines, font_size, canvas, origin):
    font = ImageFont.truetype(rng.choice(bdr.FONTS), font_size)
    img = Image.new('RGB', canvas, rng.choice([(255, 255, 255), (250, 246, 232), (235, 242, 250)]))
    draw = ImageDraw.Draw(img)
    x, y = origin
    boxes = []
    step = int(font_size * 1.45)
    for line in lines:
        draw.text((x, y), line, font=font, fill=(15, 15, 15))
        boxes.append(draw.textbbox((x, y), line, font=font))
        y += step
    return img, boxes


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def make_trial(rng, scenario):
    kind = rng.choice(['medicine', 'medicine', 'price', 'food'])
    lines, _truths, _traps = bdr.make_label(rng, kind)
    if scenario == 'notext':
        img = draw_notext(rng)
        crop = (0, 0, img.width, img.height)
    elif scenario == 'closer':
        size = rng.randint(15, 19)
        canvas = (rng.randint(1500, 1800), rng.randint(1700, 2000))
        img, boxes = draw_block(rng, lines, size, canvas, (rng.randint(200, 500), rng.randint(300, 700)))
        crop = (0, 0, canvas[0], canvas[1])
    else:
        size = rng.randint(34, 48)
        img, boxes = draw_block(rng, lines, size, (1900, 1500), (300, 300))
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        margin = lambda: rng.randint(40, 160)  # noqa: E731
        left, top, right, bottom = x0 - margin(), y0 - margin(), x1 + margin(), y1 + margin()
        rights = sorted(b[2] for b in boxes)
        lefts = sorted(b[0] for b in boxes)
        heights = [b[3] - b[1] for b in boxes]
        if scenario in ('right', 'farther'):
            # Satırların en az yarısını kelime ortasından kes.
            limit = rights[len(rights) // 2]
            right = int(x0 + (limit - x0) * rng.uniform(0.55, 0.9))
        if scenario in ('left', 'farther'):
            left = int(x0 + (min(rights) - x0) * rng.uniform(0.08, 0.3))
        if scenario == 'up':
            i = rng.randint(0, 1)
            top = int(boxes[i][1] + heights[i] * rng.uniform(0.3, 0.7))
        if scenario == 'down':
            i = len(boxes) - 1 - rng.randint(0, 1)
            bottom = int(boxes[i][1] + heights[i] * rng.uniform(0.3, 0.7))
        crop = (max(0, left), max(0, top), min(img.width, right), min(img.height, bottom))
        _ = lefts
    img = img.crop(crop)
    img = img.rotate(rng.uniform(-1.5, 1.5), resample=Image.Resampling.BICUBIC, expand=False,
                     fillcolor=img.getpixel((0, 0)))
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.0, 0.9)))
    img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.7, 1.0))
    noise = Image.effect_noise(img.size, 10).convert('RGB')
    img = Image.blend(img, noise, rng.uniform(0.0, 0.08))
    buf = BytesIO()
    img.save(buf, 'JPEG', quality=rng.randint(70, 92))
    return buf.getvalue()


def run_one(engine, jpeg):
    image = engine._decode_jpeg(jpeg)
    diag = diagnose_image(image)
    with tempfile.TemporaryDirectory(prefix='rehber-frame-') as tmp:
        _raw, meta = engine._extract_raw_text(image, diag, Path(tmp))
    framing = meta.get('framing')
    return framing['aim'] if framing else 'none'


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--trials', type=int, default=600, help='senaryo başına deneme sayısı')
    parser.add_argument('--seed', type=int, default=12)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--without-small-text', action='store_true',
                        help='önceki davranış: küçük yazı sezicisi kapalı (aynı tohumda önce/sonra için)')
    parser.add_argument('--out', default=str(bdr.ROOT / 'release/reports/framing-benchmark.json'))
    args = parser.parse_args()
    if args.without_small_text:
        app_module.detect_small_text = lambda gray: None
    rng = random.Random(args.seed)
    jobs = [(s, make_trial(rng, s)) for s in SCENARIOS for _ in range(args.trials)]
    engine = Engine(enable_cache=False)
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        preds = list(pool.map(lambda job: run_one(engine, job[1]), jobs))
    seconds = time.perf_counter() - t0

    table = {}
    for (scenario, _), pred in zip(jobs, preds):
        row = table.setdefault(scenario, {'n': 0, 'correct': 0, 'predicted': {}})
        row['n'] += 1
        row['predicted'][pred] = row['predicted'].get(pred, 0) + 1
        if pred == scenario or (scenario in ('ok', 'notext') and pred in ('ok', 'none')):
            row['correct'] += 1
    cut = [s for s in SCENARIOS if s not in ('ok', 'closer', 'notext')]
    k = sum(table[s]['correct'] for s in cut)
    n = sum(table[s]['n'] for s in cut)
    ok_false = table['ok']['n'] - table['ok']['correct']
    report = {'seed': args.seed, 'trials_per_scenario': args.trials, 'seconds': round(seconds, 1),
              'small_text_detector': not args.without_small_text,
              'tesseract': bdr.TESSERACT, 'scenarios': table,
              'cut_direction_accuracy': round(k / n, 4), 'cut_direction_ci95': [round(x, 4) for x in wilson(k, n)],
              'ok_false_hint_rate': round(ok_false / table['ok']['n'], 4),
              'ok_false_hint_ci95': [round(x, 4) for x in wilson(ok_false, table['ok']['n'])]}
    closer_k, closer_n = table['closer']['correct'], table['closer']['n']
    notext_closer = table['notext']['predicted'].get('closer', 0)
    report['closer_recall'] = round(closer_k / closer_n, 4)
    report['closer_recall_ci95'] = [round(x, 4) for x in wilson(closer_k, closer_n)]
    report['notext_false_closer_rate'] = round(notext_closer / table['notext']['n'], 4)
    report['notext_false_closer_ci95'] = [round(x, 4) for x in wilson(notext_closer, table['notext']['n'])]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(jobs)} görüntü, {seconds:.1f} sn (tohum {args.seed})')
    for s in SCENARIOS:
        row = table[s]
        lo, hi = wilson(row['correct'], row['n'])
        print(f'{s:8s} doğru {row["correct"]:4d}/{row["n"]:<4d} = {row["correct"] / row["n"]:6.1%} '
              f'[%95: {lo:.1%}–{hi:.1%}]  tahminler: {row["predicted"]}')
    lo, hi = wilson(k, n)
    print(f'Kesik yazıda doğru yön: {k}/{n} = {k / n:.1%} [%95: {lo:.1%}–{hi:.1%}]')
    lo, hi = wilson(ok_false, table['ok']['n'])
    print(f'Tam kadrajda gereksiz öneri: {ok_false}/{table["ok"]["n"]} = {ok_false / table["ok"]["n"]:.1%} '
          f'[%95: {lo:.1%}–{hi:.1%}]')
    print(f'Yaklaş (çok küçük yazı): {closer_k}/{closer_n} = {closer_k / closer_n:.1%}; '
          f'yazısız karede yanlış "yaklaş": {notext_closer}/{table["notext"]["n"]}')
    print(f'Rapor: {args.out}')


if __name__ == '__main__':
    main()
