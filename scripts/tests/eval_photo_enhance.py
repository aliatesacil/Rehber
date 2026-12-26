#!/usr/bin/env python3
"""Telefon tarzı işleme (photo_enhance) okumayı iyileştiriyor mu? Gemma ve Tesseract, ham ↔ işlenmiş kare.

Yöntem (10 Aralık 2026):
- Sayfalar yapay: 1600×1200 kare, masa zemini üstünde kâğıt/etiket, Türkçe gerçekçi metin (ilaç kutusu, fiyat
  etiketi, kitap kapağı, duyuru, durak), 26–70 px yazı. Doğru metin bilinir.
- Bozulmalar bu kameraya benzetilir (son gerçek okuma karesi: Laplace 20, ortalama 90/255, p5–p95 60–162):
  dim (parlaklık ×0,2–0,45 + algılayıcı gürültüsü σ 3–8), flat (kontrast ×0,25–0,5), soft (odak, Gauss σ 1,8–3,2),
  motion (9–21 px çizgi bulanıklığı), dim_soft (gerçek karedeki gibi loş + düz ×0,55–0,75 + odak σ 1,6–2,6),
  clean (yalnız JPEG; zarar görmek için). Hepsine ±3° eğiklik ve JPEG kalitesi 60–80. Yazı 18–40 px (başlık 40–70).
  İlk sürüm (daha yumuşak bozulma, 26–48 px) tohum 40'ta Gemma için fark göstermedi (48 sayfanın 47'si hatasız).
- Her sayfa Gemma'nın (köprüdeki aynı istem, OllamaReader.transcribe) ve Tesseract'ın (köprünün yolu) iki
  okumasından geçer: ham ve photo_enhance.enhance sonrası.
- CER: Türkçe küçük harfe çevrilmiş, noktalama atılmış metinde Levenshtein / doğru metin uzunluğu (en çok 1).

Karar kuralı (plan, Task 3): bir okuyucu için işlenmiş kare, ortalama CER ham'dan düşükse VE temiz sayfalarda
ortalama kötüleşme ≤ 0,005 ise kullanılır.

Harcanan tohumlar (bu ölçümün kendi dizisi; 10 Aralık 2026, gemma4:e4b-it-q4_K_M, 48 sayfa):
- 40 (ayar): ilk, yumuşak bozulmalı sürümde Gemma 48 sayfanın 47'sini hatasız okudu (fark ölçülemedi); bozulmalar
  sertleştirildi. Sonra üç ayar:
  - varsayılan (gamma + CLAHE 2,0 + keskinlik 0,6): Gemma CER ,0152 → ,0230 (1 iyi, 5 kötü); Tesseract ,256 → ,240
    ama bulanıkta ,264 → ,500.
  - yumuşak (CLAHE 1,5, keskinlik 0,35): Gemma ,0124 → ,0167; Tesseract ,256 → ,212, bulanıkta yine ,264 → ,486.
  - yalnız aydınlatma (CLAHE 0, keskinlik 0): Gemma ,0124 → ,0140 (1 iyi, 1 kötü); Tesseract ,256 → ,184
    (12 iyi, 5 kötü), loşta ,428 → ,145, temizde +,0035.
- 41 (doğrulama, yalnız aydınlatma, bir kez): Gemma ,0136 → ,0136 (fark yok); Tesseract ,248 → ,155 (11 iyi, 8 kötü),
  loşta ,674 → ,003, temizde −,0034; loş+bulanıkta ,328 → ,399 kötü. Karar kuralı: Tesseract işlenmiş, Gemma ham.
  Bu ölçümden sonra: yapılacak bir şey yoksa (aydınlık kare) enhance artık özgün baytları döndürüyor (JPEG'i yeniden
  kodlamanın Tesseract'ta yarattığı küçük oynamalar biter; loş karelerin sonucu değişmez).
Sonraki tohum >= 42.

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_photo_enhance.py --seed 40 --out /tmp/enh40.json
"""
import argparse
import datetime
import io
import json
import math
import random
import re
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import photo_enhance  # noqa: E402

SPENT_SEEDS = (40, 41)
KINDS = ('dim', 'flat', 'soft', 'motion', 'dim_soft', 'clean')
FONTS = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
         '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']

DRUGS = ['PAROL', 'ARVELES', 'MAJEZİK', 'NUROFEN', 'MINOSET', 'AUGMENTIN', 'DOLOREX', 'APRANAX']
GOODS = ['Domates', 'Salatalık', 'Beyaz peynir', 'Zeytinyağı', 'Çay', 'Mercimek', 'Simit', 'Süt']
BOOKS = [('SUÇ VE CEZA', 'Dostoyevski'), ('KÜRK MANTOLU MADONNA', 'Sabahattin Ali'), ('İNCE MEMED', 'Yaşar Kemal'),
         ('SEFİLLER', 'Victor Hugo'), ('ÇALIKUŞU', 'Reşat Nuri Güntekin'), ('SAATLERİ AYARLAMA ENSTİTÜSÜ', 'A. H. Tanpınar')]
NOTICES = [['Asansör bakımdadır', 'Lütfen merdiveni kullanınız'], ['Islak zemin', 'Dikkatli yürüyünüz'],
           ['Toplantı salonu', 'Saat 14.00 te başlar'], ['Kapı otomatiktir', 'Yaklaşınca açılır']]
STOPS = ['Kızılay', 'Ulus', 'Bahçelievler', 'Çankaya', 'Sıhhiye', 'Keçiören', 'Etimesgut']


def page_lines(rng):
    kind = rng.choice(['drug', 'price', 'book', 'notice', 'stop'])
    if kind == 'drug':
        return [rng.choice(DRUGS) + f' {rng.choice([100, 200, 250, 500])} mg', f'{rng.choice([10, 20, 30])} film tablet',
                f'SKT {rng.randint(1, 12):02d}.{rng.randint(2026, 2029)}', f'Parti No {rng.randint(1000, 9999)}']
    if kind == 'price':
        return [rng.choice(GOODS), f'{rng.randint(5, 180)},{rng.choice(["00", "50", "90", "95"])} TL',
                f'Birim fiyat {rng.randint(10, 400)},{rng.randint(0, 99):02d} TL kg']
    if kind == 'book':
        title, author = rng.choice(BOOKS)
        return [title, author, f'{rng.randint(2, 40)}. baskı']
    if kind == 'notice':
        return list(rng.choice(NOTICES))
    return [f'Durak {rng.choice(STOPS)}', f'Hat {rng.randint(100, 599)}', 'Her 15 dakikada bir']


def render(rng, lines):
    w, h = 1600, 1200
    desk = np.full((h, w, 3), rng.randint(90, 150), np.uint8)
    desk = cv2.GaussianBlur(desk + np.random.default_rng(rng.randint(0, 2**31)).integers(0, 18, (h, w, 3), dtype=np.uint8),
                            (0, 0), 3)
    im = Image.fromarray(desk)
    d = ImageDraw.Draw(im)
    pw, ph = rng.randint(1000, 1400), rng.randint(700, 1000)
    x0, y0 = (w - pw) // 2 + rng.randint(-60, 60), (h - ph) // 2 + rng.randint(-40, 40)
    paper = tuple(rng.randint(225, 250) for _ in range(3))
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=paper)
    y = y0 + rng.randint(50, 90)
    for i, line in enumerate(lines):
        size = rng.randint(40, 70) if i == 0 else rng.randint(18, 40)
        font = ImageFont.truetype(rng.choice(FONTS), size)
        ink = tuple(rng.randint(10, 60) for _ in range(3))
        d.text((x0 + rng.randint(40, 90), y), line, fill=ink, font=font)
        y += int(size * rng.uniform(1.5, 1.9))
    arr = np.asarray(im)
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-3, 3), 1.0)
    return cv2.warpAffine(arr, m, (w, h), borderMode=cv2.BORDER_REPLICATE)


def degrade(rng, img, kind):
    out = img.astype(np.float32)
    nrng = np.random.default_rng(rng.randint(0, 2**31))
    if kind in ('flat', 'dim_soft'):
        g = out.mean()
        out = g + (out - g) * (rng.uniform(0.25, 0.5) if kind == 'flat' else rng.uniform(0.55, 0.75))
    if kind in ('dim', 'dim_soft'):
        out *= rng.uniform(0.2, 0.45)
        out += nrng.normal(0, rng.uniform(3, 8), out.shape)
    if kind == 'soft':
        out = cv2.GaussianBlur(out, (0, 0), rng.uniform(1.8, 3.2))
    if kind == 'dim_soft':   # like the real 10 Dec frame: dim, flat and out of focus together
        out = cv2.GaussianBlur(out, (0, 0), rng.uniform(1.6, 2.6))
    if kind == 'motion':
        n = rng.randint(9, 21)
        k = np.zeros((n, n), np.float32)
        k[n // 2, :] = 1.0 / n
        k = cv2.warpAffine(k, cv2.getRotationMatrix2D((n / 2 - 0.5, n / 2 - 0.5), rng.uniform(0, 180), 1.0), (n, n))
        out = cv2.filter2D(out, -1, k / max(k.sum(), 1e-6))
    out = np.clip(out, 0, 255).astype(np.uint8)
    return cv2.imencode('.jpg', cv2.cvtColor(out, cv2.COLOR_RGB2BGR),
                        [cv2.IMWRITE_JPEG_QUALITY, rng.randint(60, 80)])[1].tobytes()


def build(seed, pages):
    rng = random.Random(seed)
    items = []
    for i in range(pages):
        kind = KINDS[i % len(KINDS)]
        lines = page_lines(rng)
        items.append({'i': i, 'kind': kind, 'truth': '\n'.join(lines), 'jpeg': degrade(rng, render(rng, lines), kind)})
    return items


_TR_LOWER = str.maketrans({'I': 'ı', 'İ': 'i'})


def norm(text):
    t = unicodedata.normalize('NFC', (text or '')).translate(_TR_LOWER).lower()
    t = re.sub(r'[^\w\s]', ' ', t)
    return ' '.join(t.split())


def cer(truth, got):
    a, b = norm(truth), norm(got)
    if not a:
        return 0.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return min(1.0, prev[-1] / len(a))


def readers(model):
    import usb_read_bridge as ub
    r = ub.OllamaReader(model=model)
    r.check()
    app = r.app

    def gemma(jpeg):
        return r.transcribe(jpeg)[0] or ''

    def tess(jpeg):
        image = r.engine._decode_jpeg(jpeg)
        diag = app.diagnose_image(image, profile='yetiskin')
        with tempfile.TemporaryDirectory(prefix='enh-eval-') as tmp:
            text, _ = r.engine._extract_raw_text(image, diag, Path(tmp))
        return text or ''
    return gemma, tess


def summarize(rows):
    out = {}
    for reader in ('gemma', 'tess'):
        raw = [r[f'cer_{reader}_raw'] for r in rows]
        enh = [r[f'cer_{reader}_enh'] for r in rows]
        clean = [(r[f'cer_{reader}_enh'] - r[f'cer_{reader}_raw']) for r in rows if r['kind'] == 'clean']
        by_kind = {}
        for k in KINDS:
            sel = [r for r in rows if r['kind'] == k]
            if sel:
                by_kind[k] = (round(sum(r[f'cer_{reader}_raw'] for r in sel) / len(sel), 4),
                              round(sum(r[f'cer_{reader}_enh'] for r in sel) / len(sel), 4))
        mean_raw, mean_enh = sum(raw) / len(raw), sum(enh) / len(enh)
        clean_harm = sum(clean) / len(clean) if clean else 0.0
        out[reader] = {'mean_raw': round(mean_raw, 4), 'mean_enh': round(mean_enh, 4),
                       'better': sum(e < r - 1e-9 for r, e in zip(raw, enh)), 'worse': sum(e > r + 1e-9 for r, e in zip(raw, enh)),
                       'clean_harm': round(clean_harm, 4), 'by_kind': by_kind,
                       'use_enhanced': mean_enh < mean_raw and clean_harm <= 0.005}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--pages', type=int, default=48)
    ap.add_argument('--out', required=True)
    ap.add_argument('--model', default='gemma4:e4b-it-q4_K_M')
    ap.add_argument('--params', default='', help='photo_enhance.enhance parametreleri: target_mean=118,clahe_clip=2,...')
    ap.add_argument('--save-frames', help='ham ve işlenmiş kareleri bu klasöre yaz (göz kontrolü)')
    args = ap.parse_args(argv)
    if args.seed in SPENT_SEEDS:
        ap.error(f'tohum {args.seed} harcandı: {SPENT_SEEDS}')
    params = {k: float(v) for k, v in (kv.split('=') for kv in args.params.split(',') if kv)}
    if 'clahe_grid' in params:
        params['clahe_grid'] = int(params['clahe_grid'])
    gemma, tess = readers(args.model)
    rows, t0 = [], time.perf_counter()
    for item in build(args.seed, args.pages):
        enh, info = photo_enhance.enhance(item['jpeg'], **params)
        row = {'i': item['i'], 'kind': item['kind'], 'truth': item['truth'], 'enhance': info}
        for reader, fn in (('gemma', gemma), ('tess', tess)):
            row[f'{reader}_raw'], row[f'{reader}_enh'] = fn(item['jpeg']), fn(enh)
            row[f'cer_{reader}_raw'] = round(cer(item['truth'], row[f'{reader}_raw']), 4)
            row[f'cer_{reader}_enh'] = round(cer(item['truth'], row[f'{reader}_enh']), 4)
        rows.append(row)
        print(f"{item['i']:3d} {item['kind']:8s} gemma {row['cer_gemma_raw']:.3f}->{row['cer_gemma_enh']:.3f}  "
              f"tess {row['cer_tess_raw']:.3f}->{row['cer_tess_enh']:.3f}  enh {info.get('ms')} ms", flush=True)
        if args.save_frames:
            d = Path(args.save_frames)
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{item['i']:03d}-{item['kind']}-raw.jpg").write_bytes(item['jpeg'])
            (d / f"{item['i']:03d}-{item['kind']}-enh.jpg").write_bytes(enh)
    summary = summarize(rows)
    Path(args.out).write_text(json.dumps({'seed': args.seed, 'pages': args.pages, 'params': params, 'model': args.model,
                                          'date': datetime.date.today().isoformat(), 'summary': summary, 'rows': rows},
                                         ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f'süre {time.perf_counter() - t0:.0f} s')


if __name__ == '__main__':
    main()
