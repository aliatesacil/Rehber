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

Hedef: kesik yazıda doğru yön ≥ %95; tamamen kadrajdaki yazıda gereksiz öneri ≤ %5.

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
from app import Engine, diagnose_image  # noqa: E402

SCENARIOS = ('right', 'left', 'up', 'down', 'farther', 'closer', 'ok')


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
    if scenario == 'closer':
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
    parser.add_argument('--out', default=str(bdr.ROOT / 'release/reports/framing-benchmark.json'))
    args = parser.parse_args()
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
        if pred == scenario or (scenario == 'ok' and pred in ('ok', 'none')):
            row['correct'] += 1
    cut = [s for s in SCENARIOS if s not in ('ok', 'closer')]
    k = sum(table[s]['correct'] for s in cut)
    n = sum(table[s]['n'] for s in cut)
    ok_false = table['ok']['n'] - table['ok']['correct']
    report = {'seed': args.seed, 'trials_per_scenario': args.trials, 'seconds': round(seconds, 1),
              'tesseract': bdr.TESSERACT, 'scenarios': table,
              'cut_direction_accuracy': round(k / n, 4), 'cut_direction_ci95': [round(x, 4) for x in wilson(k, n)],
              'ok_false_hint_rate': round(ok_false / table['ok']['n'], 4),
              'ok_false_hint_ci95': [round(x, 4) for x in wilson(ok_false, table['ok']['n'])]}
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
    print(f'Rapor: {args.out}')


if __name__ == '__main__':
    main()
