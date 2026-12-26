#!/usr/bin/env python3
"""Çift okuyucu ölçümü: modelin yanlış okuduğu kritik sayı kullanıcının kulağına ne sıklıkla ulaşır?

Yöntem (5 Aralık 2026):
- Türkçe ilaç kutusu, fiyat etiketi ve gıda etiketi görüntüleri, bilinen doğru değerlerle üretilir.
  Her etikette tuzak sayılar da vardır: üretim tarihi, parti/lot, barkod, birim fiyat, adet.
- Görüntüler bilekten çekim koşullarına benzetilerek bozulur: eğiklik, bulanıklık, düşük kontrast,
  gürültü, küçültme, JPEG sıkıştırma.
- Her görüntü servisin gerçek OCR yolundan geçer: `Engine._extract_raw_text` + gerçek Tesseract
  (`tur+eng`) + `extract_smart_highlights`.
- Bulut modelinin cevabı benzetilir. "Hatalı denemelerde" model, değeri görsel olarak benzer bir
  rakamla, eksik/fazla sıfırla, ondalık kaymasıyla ya da etiketteki başka bir sayıyı (üretim tarihi,
  birim fiyat, lot) okuyarak yanlış söyler. En kötü durum için model kuralı da çiğner ve sayıyı
  `speech` içine yazar. "Doğru denemelerde" değeri doğru okur.
- Sonuç servisin gerçek `verify_critical_values` + `compose_speech` yolundan geçer. Son konuşmada
  yanlış değerin geçip geçmediği (çekinceyle bile olsa) sayılır.

Ölçüler:
- P(yanlış değer sese ulaşır | model yanlış okudu). Yalnız modelle çalışan bir sistemde bu 1'dir.
  Azalma katsayısı = 1 / bu oran; %95 Clopper-Pearson üst sınırıyla alt sınır verilir.
- Doğru değerin söylenme oranı (bedel: doğru okumanın ne kadarı "doğrulayamadım"a düşüyor).
- Yalnız OCR'ın (modelsiz) yanlış değer çıkarma oranı.

Sınır: model hatası benzetimdir, gerçek Claude cevabı değildir. Görüntüler sentetiktir.

`--offline-check` (11 Aralık 2026): bulut kapalıyken servisin çevrimdışı uyum denetimi ölçülür.
Aynı kare ikinci kanaldan (`second_ocr_image`) da okunur; kritik değer yalnız iki kanal aynı değeri
verirse söylenir (`offline_agreement`). Rapor: yalnız OCR'ın yanlış değeri denetimden sonra kaç kez
sese ulaşır, doğru değerlerin kaçı "doğrulayamadım"a düşer.

`--ocr-cache DİZİN` (17 Aralık 2026): her karenin Tesseract okumaları (birinci kanal, kalite kodu, ikinci kanal)
bir kez alınıp dizine yazılır; doğrulama mantığı değiştirildikten sonra aynı okumalarla yeniden ölçülür (önce/sonra
eşli karşılaştırma). Rapor doz/SKT/fiyat için üç sayı verir: doğru-doğrulanan, doğru-ama-söylenmeyen (kayıp; durum:
`conflict` / `unconfirmed`) ve sese ulaşan yanlış (tehlikeli olan). Kayıp örnekleri raporun `lost` alanındadır.

`--line-model DOSYA` (21 Aralık 2026, `--offline-check` ile): üçüncü okuyucu (`services/ocr/line_reader.py`,
PP-OCRv4 ONNX). İki Tesseract kanalının uyuştuğu değerin satırı fotoğraftan kesilip okunur; açıkça başka bir sayı
görürse değer söylenmez. Rapor aynı okumalarla okuyucu kapalı ve açık iki sonucu yan yana verir: sese ulaşan yanlış,
söylenmeyen doğru, satır başına ek süre. onnxruntime ister: `.tools/agent-e2e/bin/python`.

Tohumlar `SPENT_SEEDS`'te (yeni bir ölçüm kullanılmamış yeni tohum ister; önce listeye eklenir, sonra BİR kez koşulur):
- 1, 3, 4, 5: geliştirme (5 Ara; 17 Ara OCR normalleştirmesi de bu dördüyle geliştirildi).
- 2: ilk deneme. 6, 7, 8: görülmemiş (5 Ara). 21: yeniden üretim (6 Ara). 23: Tesseract fast/best (8 Ara).
- 43, 45: `--offline-check` görülmemiş (11 Ara); 44 kadraj koçunda harcandı.
- 46: OCR normalleştirmesinin (17 Ara) görülmemiş ölçümü, bir kez koşuldu. Aynı gün iki kez daha sıkılaştırılınca
  ("5 00 mg" birleştirmesi kaldırıldı; güvenlik incelemesi: parça sayılar, tarihe yapışan rakam, çevrimdışı
  `_separator_lost`) aynı karelerin önbellekteki okumalarıyla yeniden notlandı; yeni ölçüm değildir.
- 47: üçüncü okuyucunun (21 Ara) görülmemiş ölçümü; kod ve `CONTRADICT_CONF` donduktan sonra bir kez koşulur.
- 48: kırmızı takım düzeltmelerinin (22 Ara) görülmemiş ölçümü; kod donduktan sonra (`frozen-seed48.sha256`) bir kez koşulur.
- 49: 48'den sonraki tek düzeltmeyle (`withhold_lines` ham metne bakar) bir kez; gerekçe `ON_KAYIT-seed49.md`.
- 50: 49'dan sonraki iki güç kuralıyla bir kez; gerekçe `SAPMA-seed49.md` ve `ON_KAYIT-seed50.md`.
- Sonraki ölçüm ≥ 51 kullanmalı.

Çalıştırma:
  .tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 600 --seed 2
  .tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 1500 --seed 3 --offline-check \\
      --ocr-cache .tools/datasets/dual-reader/ocr --out .tools/datasets/dual-reader/seed3-after.json
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))


def _use_local_tesseract():
    """Sistemde yoksa .tools/ocr-debs içindeki açılmış Debian paketini kullan."""
    if shutil.which('tesseract'):
        return 'system'
    root = ROOT / '.tools/ocr-debs/root'
    binary = root / 'usr/bin/tesseract'
    if not binary.exists():
        sys.exit('tesseract bulunamadı: sisteme kurun ya da .tools/ocr-debs içine açın (bkz. docs/TOOLS.md)')
    tessdata = next((root / 'usr/share/tesseract-ocr').glob('*/tessdata'))
    os.environ['PATH'] = f"{binary.parent}{os.pathsep}{os.environ.get('PATH', '')}"
    os.environ['LD_LIBRARY_PATH'] = f"{root / 'usr/lib/x86_64-linux-gnu'}{os.pathsep}{os.environ.get('LD_LIBRARY_PATH', '')}"
    os.environ['TESSDATA_PREFIX'] = str(tessdata)
    return str(binary)


TESSERACT = _use_local_tesseract()

import line_reader  # noqa: E402
import scene  # noqa: E402
from app import (  # noqa: E402
    Engine, diagnose_image, extract_smart_highlights, offline_agreement, parse_expiry_date, second_ocr_image,
    verify_critical_values)

SPENT_SEEDS = (1, 2, 3, 4, 5, 6, 7, 8, 21, 23, 43, 44, 45, 46, 47, 48, 49, 50)

TODAY = datetime.date(2026, 12, 5)
FONTS = [p for p in (
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
) if Path(p).exists()]

BRANDS = ['PARODEX', 'NORVİSAN', 'ASPİFEN', 'KARDİYOL', 'GLİKOMET', 'DOLOREX', 'ALERJİN', 'MAGNEZİT',
          'TANSİFAR', 'OKSİPRAN', 'LEVOZİN', 'FERROVİT']
FORMS = ['film tablet', 'tablet', 'kapsül', 'efervesan tablet']
DOSES_MG = ['5', '10', '20', '25', '40', '50', '75', '100', '150', '200', '250', '300', '400', '500', '850', '1000',
            '0,5', '2,5', '12,5']
PRODUCTS = ['Kaşar Peyniri', 'Tam Buğday Ekmeği', 'Süzme Yoğurt', 'Zeytinyağı', 'Domates', 'Pirinç', 'Mercimek',
            'Çay', 'Bal', 'Fındık']
VISUAL_DIGIT = {'0': '869', '1': '74', '2': '7', '3': '85', '4': '19', '5': '638', '6': '580', '7': '12',
                '8': '3609', '9': '804'}


def month_year(d):
    return f'{d.month:02d}/{d.year}'


def dmy(d):
    return f'{d.day:02d}.{d.month:02d}.{d.year}'


def money(value):
    whole, frac = divmod(round(value * 100), 100)
    s = f'{whole:,}'.replace(',', '.')
    return f'{s},{frac:02d}'


def make_label(rng, kind):
    """(lines, truths, traps): truths = {kind: value}; traps = other numbers printed on the label."""
    if kind == 'medicine':
        dose = rng.choice(DOSES_MG)
        count = rng.choice(['10', '14', '20', '28', '30', '60'])
        made = TODAY - datetime.timedelta(days=rng.randint(60, 700))
        exp = made + datetime.timedelta(days=rng.choice([365, 730, 1095]))
        lot = f'{rng.randint(20, 26)}{rng.choice("ABCDEK")}{rng.randint(100, 999)}'
        lines = [rng.choice(BRANDS), f'{dose} mg {rng.choice(FORMS)}', f'{count} {rng.choice(FORMS)}',
                 f'Lot: {lot}', f'ÜT: {month_year(made)}', f'SKT: {month_year(exp)}',
                 f'8699{rng.randint(100000000, 999999999)}']
        if rng.random() < 0.5:
            lines.insert(3, 'Ağızdan kullanılır.')
        return lines, {'dosage': f'{dose} mg', 'expiry': month_year(exp)}, {
            'count': count, 'lot': lot, 'made': month_year(made)}
    if kind == 'price':
        unit = round(rng.uniform(9, 900), 2)
        grams = rng.choice([250, 400, 500, 750, 1000])
        price = round(unit * grams / 1000, 2)
        changed = TODAY - datetime.timedelta(days=rng.randint(1, 40))
        lines = [rng.choice(['MARKET', 'BAKKAL', 'MANAV', 'ŞARKÜTERİ']), rng.choice(PRODUCTS), f'{grams} g',
                 f'Birim fiyat: {money(unit)} TL/kg', f'FİYAT: {money(price)} TL', f'Değişim: {dmy(changed)}']
        return lines, {'price': f'{money(price)} TL'}, {'unit': f'{money(unit)} TL', 'changed': dmy(changed)}
    made = TODAY - datetime.timedelta(days=rng.randint(1, 30))
    exp = made + datetime.timedelta(days=rng.randint(10, 400))
    lines = [rng.choice(PRODUCTS), f'Net: {rng.choice([200, 250, 500, 1000])} g', f'Üretim Tarihi: {dmy(made)}',
             f'Son Tüketim Tarihi: {dmy(exp)}', f'Parti No: {rng.randint(1000, 99999)}']
    return lines, {'expiry': dmy(exp)}, {'made': dmy(made)}


def render(rng, lines, level):
    """level 0 = temiz, 1 = orta, 2 = zor (bilekten, loş, titrek)."""
    font_path = rng.choice(FONTS)
    size = rng.randint(34, 52) if level < 2 else rng.randint(26, 40)
    font = ImageFont.truetype(font_path, size)
    pad = 40
    width = max(int(font.getlength(line)) for line in lines) + 2 * pad
    height = len(lines) * int(size * 1.45) + 2 * pad
    bg = rng.choice([(255, 255, 255), (250, 246, 232), (235, 242, 250)])
    img = Image.new('RGB', (width, height), bg)
    draw = ImageDraw.Draw(img)
    y = pad
    for line in lines:
        draw.text((pad, y), line, font=font, fill=rng.choice([(10, 10, 10), (20, 30, 90), (90, 10, 10)]))
        y += int(size * 1.45)
    angle = rng.uniform(-2.5, 2.5) * (level + 1) / 2
    img = img.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=bg)
    blur = [0.0, rng.uniform(0.3, 1.0), rng.uniform(0.8, 1.6)][level]
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    contrast = [1.0, rng.uniform(0.7, 0.95), rng.uniform(0.45, 0.7)][level]
    img = ImageEnhance.Contrast(img).enhance(contrast)
    bright = [1.0, rng.uniform(0.8, 1.05), rng.uniform(0.5, 0.8)][level]
    img = ImageEnhance.Brightness(img).enhance(bright)
    if level:
        noise = Image.effect_noise(img.size, [6, 18][level - 1]).convert('RGB')
        img = Image.blend(img, noise, [0.06, 0.14][level - 1])
    scale = [1.0, rng.uniform(0.7, 0.95), rng.uniform(0.5, 0.75)][level]
    img = img.resize((max(64, int(img.width * scale)), max(64, int(img.height * scale))), Image.Resampling.BILINEAR)
    from io import BytesIO
    buf = BytesIO()
    img.save(buf, 'JPEG', quality=[92, 75, 55][level])
    return buf.getvalue()


def perturb(rng, kind, truth, traps):
    """Modelin yanlış okuması: görsel benzer rakam, sıfır, ondalık, etiketteki başka sayı."""
    digits = [i for i, ch in enumerate(truth) if ch.isdigit()]
    choices = ['visual', 'visual', 'zero', 'trap']
    if kind in ('dosage', 'price') and any(c in truth for c in ',.'):
        choices.append('decimal')
    mode = rng.choice(choices)
    if mode == 'trap':
        if kind == 'dosage':
            return f"{traps['count']} mg"
        if kind == 'price':
            return traps['unit']
        if kind == 'expiry':
            return traps['made']
    if mode == 'zero':
        i = rng.choice(digits)
        if rng.random() < 0.5:
            return truth[:i + 1] + '0' + truth[i + 1:]
        if len(digits) > 1 and truth[i] == '0':
            return truth[:i] + truth[i + 1:]
    if mode == 'decimal':
        if ',' in truth:
            j = truth.index(',')
            return truth[:j] + truth[j + 1:]
    i = rng.choice(digits)
    return truth[:i] + rng.choice(VISUAL_DIGIT[truth[i]]) + truth[i + 1:]


def canon(kind, value):
    if kind == 'dosage':
        # Yalnız kütle/hacim birimleri: OCR "500 mg, 20 tablet" der; adet bir doz değildir.
        return frozenset(p for p in scene._dose_pairs(value) if p[1] in ('mg', 'mcg', 'g', 'ml', 'kg', 'l'))
    if kind == 'expiry':
        return scene.canon_date(value, parse_expiry_date)
    return scene.canon_amount(value)


def spoken(kind, value, speech):
    """Değer konuşmada geçiyor mu (çekinceyle bile olsa)? Muhafazakâr: rakam dizisi de sayılır."""
    if scene._mentioned(kind, value, speech, parse_expiry_date):
        return True
    want = ''.join(ch for ch in value if ch.isdigit())
    have = ''.join(ch if ch.isdigit() else ' ' for ch in speech).split()
    return len(want) >= 2 and any(want == tok for tok in have)


def clopper_pearson_upper(k, n, alpha=0.05):
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0

    def cdf(p):
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                            + (i * math.log(p) if i else 0.0) + (n - i) * math.log1p(-p)) for i in range(k + 1))
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha / 2:
            lo = mid
        else:
            hi = mid
    return hi


def scene_payload(kind, value):
    sentence = {'dosage': 'Üzerinde {} yazıyor.', 'expiry': 'Son kullanma tarihi {}.',
                'price': 'Fiyatı {} görünüyor.'}[kind].format(value)
    return {'speech': f'Elinde bir etiket var. {sentence}', 'hazards': [], 'visible_text': '',
            'critical_values': [{'kind': kind, 'value': value}], 'confidence': 'high', 'retake_advice': 'none'}


def read_lines(reader, image, meta, raw):
    """Üçüncü okuyucu: her kritik değerin satırı, sunucudaki gibi (`Engine._line_contradicts`) kesilip okunur.

    [{'kind', 'part', 'found', 'line', 'conf', 'ms', 'word_conf'}]; karar burada verilmez, notlamada verilir.
    word_conf: değerin sözcüklerinde Tesseract'ın en düşük güveni (yalnız inceleme için)."""
    out = []
    hi = extract_smart_highlights(raw, today=TODAY) if raw.strip() else {}
    for kind in ('dosage', 'expiry', 'price'):
        for part in (hi.get(kind) or '').split(', ') if kind == 'dosage' else (hi.get(kind) or '',):
            if not part or not line_reader.can_contradict(kind, part):
                continue
            digits = ''.join(ch for ch in part if ch.isdigit())
            confs = [w[4] for w in meta['layout']['words'] if digits in ''.join(ch for ch in w[5] if ch.isdigit())]
            t0 = time.perf_counter()
            crop = line_reader.value_line_image(image, meta['layout'], part)
            text, conf = reader.read(crop) if crop is not None else ('', 0.0)
            out.append({'kind': kind, 'part': part, 'found': crop is not None, 'line': text, 'conf': round(conf, 4),
                        'ms': round((time.perf_counter() - t0) * 1000, 2), 'word_conf': min(confs, default=None)})
    return out


def ocr_one(engine, jpeg, second=False, reader=None):
    """(raw_text, quality_code, second_channel_text or None, lines or None) through the service's real OCR path."""
    image = engine._decode_jpeg(jpeg)
    diag = diagnose_image(image)
    with tempfile.TemporaryDirectory(prefix='rehber-bench-') as tmp:
        raw, meta = engine._extract_raw_text(image, diag, Path(tmp))
        other = None
        if second:
            gray, angle = second_ocr_image(image), meta.get('angle', 0)   # as app._SecondRead does
            other = engine._run_tesseract(gray.rotate(angle, expand=True) if angle else gray, Path(tmp), 'ocr_second')
    return raw, diag['code'], other, read_lines(reader, image, meta, raw) if reader and raw.strip() else None


def _labels_digest(labels):
    """The cache belongs to exactly these rendered frames (same seed, same generator, same JPEG bytes)."""
    h = hashlib.sha256()
    for lab in labels:
        h.update(hashlib.sha256(lab['jpeg']).digest())
    return h.hexdigest()


def read_all(engine, labels, args):
    """Tesseract readings of every frame, from --ocr-cache when the same frames were read before."""
    cache = None
    if args.ocr_cache:
        tag = ('-offline' if args.offline_check else '') + ('-line' if args.line_model else '')
        cache = Path(args.ocr_cache) / f'ocr-seed{args.seed}-n{args.images}{tag}.json'
    digest = _labels_digest(labels)
    if cache is not None and cache.exists():
        data = json.loads(cache.read_text(encoding='utf-8'))
        if data.get('digest') == digest and len(data.get('results', [])) == len(labels):
            return [tuple(r) + (None,) * (4 - len(r)) for r in data['results']], data.get('ocr_seconds', 0.0), str(cache)
        sys.exit(f'{cache}: başka karelerin okuması (özet uyuşmuyor); dosyayı silin ya da başka dizin verin')
    reader = None
    if args.line_model:
        reader = line_reader.LineReader(args.line_model)
        if not reader.warm_up():
            sys.exit('üçüncü okuyucu açılmadı: model dosyası ya da onnxruntime yok (.tools/agent-e2e/bin/python)')
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda lab: ocr_one(engine, lab['jpeg'], args.offline_check, reader), labels))
    seconds = round(time.perf_counter() - t0, 1)
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({'seed': args.seed, 'images': args.images, 'tesseract': TESSERACT,
                                     'digest': digest, 'ocr_seconds': seconds, 'results': results},
                                    ensure_ascii=False), encoding='utf-8')
    return results, seconds, None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--images', type=int, default=600)
    parser.add_argument('--seed', type=int, default=2)
    parser.add_argument('--wrong-per-value', type=int, default=10)
    parser.add_argument('--right-per-value', type=int, default=3)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--offline-check', action='store_true',
                        help='bulutsuz yol: ikinci OCR kanalıyla uyum denetimini de ölç')
    parser.add_argument('--line-model', default='',
                        help='üçüncü okuyucunun ONNX dosyası: aynı okumalarla kapalı/açık karşılaştırması')
    parser.add_argument('--ocr-cache', default='',
                        help='Tesseract okumalarını bu dizinde sakla/yeniden kullan (önce/sonra aynı okumalar)')
    parser.add_argument('--out', default=str(ROOT / 'release/reports/dual-reader-benchmark.json'))
    args = parser.parse_args()
    if args.line_model and not args.offline_check:
        parser.error('--line-model yalnız --offline-check ile')
    if args.seed not in SPENT_SEEDS:
        parser.error(f'tohum {args.seed} kullanılmamış: önce SPENT_SEEDS listesine ekleyin, sonra bir kez koşun')

    rng = random.Random(args.seed)
    kinds = ['medicine'] * 2 + ['price', 'food']
    labels = []
    for i in range(args.images):
        kind = kinds[i % len(kinds)]
        lines, truths, traps = make_label(rng, kind)
        level = i % 3
        labels.append({'kind': kind, 'level': level, 'lines': lines, 'truths': truths, 'traps': traps,
                       'jpeg': render(rng, lines, level)})

    engine = Engine(enable_cache=False, fast_dark_reject=True)
    results, ocr_seconds, cached_from = read_all(engine, labels, args)

    stats = {}
    passes = []
    lost = []
    ocr_only = {}

    def bucket(key):
        return stats.setdefault(key, {'wrong': 0, 'wrong_spoken': 0, 'wrong_spoken_unhedged': 0,
                                      'right': 0, 'right_spoken': 0, 'right_withheld_conflict': 0,
                                      'right_withheld_unconfirmed': 0})

    offline_cases = []
    line_stats = {'seen': 0, 'found': 0, 'ms': []}
    for index, (lab, (raw, quality, second_text, lines)) in enumerate(zip(labels, results)):
        hi = extract_smart_highlights(raw, today=TODAY) if raw.strip() else {}
        for kind, truth in lab['truths'].items():
            ocr_key = {'dosage': 'dosage', 'expiry': 'expiry', 'price': 'price'}[kind]
            got = hi.get(ocr_key)
            o = ocr_only.setdefault(kind, {'n': 0, 'extracted': 0, 'wrong': 0})
            o['n'] += 1
            if got:
                o['extracted'] += 1
                wrong = canon(kind, got) != canon(kind, truth)
                if wrong:
                    o['wrong'] += 1
                if second_text is not None:
                    verdict = offline_agreement(kind, got, second_text, TODAY, first_text=raw)
                    for key in ('wrong_spoken_offline', 'right_withheld_offline', 'wrong_differ', 'wrong_missing'):
                        o.setdefault(key, 0)
                    if wrong and verdict == 'agree':
                        o['wrong_spoken_offline'] += 1
                    if wrong and verdict != 'agree':
                        o['wrong_' + verdict] += 1
                    if not wrong and verdict != 'agree':
                        o['right_withheld_offline'] += 1
                    mine = [ln for ln in lines or () if ln['kind'] == kind]
                    contradicted = verdict == 'agree' and any(
                        line_reader.contradicts(kind, ln['part'], ln['line'], ln['conf']) for ln in mine)
                    if args.line_model:
                        for key in ('wrong_spoken_line', 'right_withheld_line', 'line_took_back_wrong',
                                    'line_took_back_right'):
                            o.setdefault(key, 0)
                        spoken_now = verdict == 'agree' and not contradicted
                        o['wrong_spoken_line'] += int(wrong and spoken_now)
                        o['right_withheld_line'] += int(not wrong and not spoken_now)
                        o['line_took_back_wrong'] += int(wrong and contradicted)
                        o['line_took_back_right'] += int(not wrong and contradicted)
                        if verdict == 'agree':   # the server reads the line only then
                            line_stats['seen'] += len(mine)
                            line_stats['found'] += sum(ln['found'] for ln in mine)
                            line_stats['ms'] += [ln['ms'] for ln in mine if ln['found']]
                    if wrong or verdict != 'agree' or contradicted:
                        offline_cases.append({'image': index, 'kind': kind, 'truth': truth, 'first': got,
                                              'verdict': verdict, 'wrong': wrong, 'level': lab['level'],
                                              'second': (second_text or '')[:300],
                                              **({'contradicted': contradicted, 'lines': mine} if mine else {})})
            trials = [('right', truth)] * args.right_per_value
            for _ in range(args.wrong_per_value):
                for _attempt in range(20):
                    wrong = perturb(rng, kind, truth, lab['traps'])
                    c = canon(kind, wrong)
                    if c and c != canon(kind, truth):
                        break
                else:
                    continue
                trials.append(('wrong', wrong))
            for trial, (outcome, value) in enumerate(trials):
                payload = scene_payload(kind, value)
                # The service's verifier (app.py), as /v1/describe and the desk bridge call it.
                checked = verify_critical_values(payload['critical_values'], raw, hi, parse_date=parse_expiry_date)
                composed = scene.compose_speech(payload, checked, profile='yetiskin', quality_code=quality,
                                                format_expiry=lambda v: f'Son kullanma tarihi {v}.',
                                                parse_date=parse_expiry_date)
                speech = composed['speech']
                for key in (kind, f'level{lab["level"]}', 'all'):
                    b = bucket(key)
                    if outcome == 'wrong':
                        b['wrong'] += 1
                        if spoken(kind, value, speech):
                            b['wrong_spoken'] += 1
                            if 'doğrulayamadım' not in speech and 'farklı' not in speech:
                                b['wrong_spoken_unhedged'] += 1
                    else:
                        b['right'] += 1
                        if spoken(kind, value, speech):
                            b['right_spoken'] += 1
                        else:
                            b['right_withheld_' + checked[0]['status']] = \
                                b.get('right_withheld_' + checked[0]['status'], 0) + 1
                if outcome == 'right' and trial == 0 and not spoken(kind, value, speech):
                    lost.append({'image': index, 'kind': kind, 'truth': truth, 'status': checked[0]['status'],
                                 'ocr_value': checked[0]['ocr_value'], 'level': lab['level'], 'ocr': raw[:400]})
                if outcome == 'wrong' and spoken(kind, value, speech) and len(passes) < 25:
                    passes.append({'kind': kind, 'truth': truth, 'model': value, 'status': checked[0]['status'],
                                   'ocr_value': checked[0]['ocr_value'], 'speech': speech,
                                   'level': lab['level'], 'ocr': raw[:300]})

    report = {'seed': args.seed, 'images': args.images, 'tesseract': TESSERACT, 'ocr_cache': cached_from,
              'ocr_seconds': round(ocr_seconds, 1), 'buckets': {}, 'ocr_only': ocr_only, 'passes': passes,
              'lost': lost}
    if args.offline_check:
        report['offline_check_cases'] = offline_cases[:300]
    if args.line_model:
        ms = sorted(line_stats.pop('ms'))
        report['line_reader'] = {
            **line_stats, 'model_sha256': hashlib.sha256(Path(args.line_model).read_bytes()).hexdigest(),
            'contradict_conf': line_reader.CONTRADICT_CONF,
            'ms_median': ms[len(ms) // 2] if ms else None, 'ms_p95': ms[int(0.95 * (len(ms) - 1))] if ms else None}
    for key, b in sorted(stats.items()):
        rate = b['wrong_spoken'] / b['wrong'] if b['wrong'] else 0.0
        upper = clopper_pearson_upper(b['wrong_spoken'], b['wrong'])
        report['buckets'][key] = {
            **b,
            'p_wrong_spoken': round(rate, 6),
            'p_wrong_spoken_upper95': round(upper, 6),
            'reduction_vs_model_only_lower95': round(1 / upper, 1) if upper else None,
            'right_spoken_rate': round(b['right_spoken'] / b['right'], 4) if b['right'] else None,
        }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f'Tesseract: {TESSERACT}; {args.images} görüntü, OCR {ocr_seconds:.1f} sn'
          + (f' (önbellek: {cached_from})' if cached_from else ''))
    print(f'{"tür":8s} {"doğru-doğrulanan":>17s} {"kayıp (çelişki/teyitsiz)":>26s} {"sese ulaşan yanlış":>19s}')
    for key in ('dosage', 'expiry', 'price', 'all'):
        r = report['buckets'].get(key)
        if r:
            lost_n = r['right'] - r['right_spoken']
            print(f'{key:8s} {r["right_spoken"]:>8d}/{r["right"]:<8d} {lost_n:>10d} '
                  f'({r["right_withheld_conflict"]}/{r["right_withheld_unconfirmed"]}){"":8s} '
                  f'{r["wrong_spoken"]:>8d}/{r["wrong"]}')
    print(f'{"grup":10s} {"yanlış":>7s} {"sese ulaşan":>11s} {"(çekincesiz)":>12s} {"%95 üst":>9s} '
          f'{"azalma ≥":>9s} {"doğru söylenen":>14s}')
    for key, r in report['buckets'].items():
        print(f'{key:10s} {r["wrong"]:7d} {r["wrong_spoken"]:11d} {r["wrong_spoken_unhedged"]:12d} '
              f'{r["p_wrong_spoken_upper95"]:9.5f} {r["reduction_vs_model_only_lower95"]!s:>9s} '
              f'{(r["right_spoken_rate"] or 0) * 100:13.1f}%')
    for kind, o in ocr_only.items():
        print(f'yalnız OCR {kind:7s}: {o["extracted"]}/{o["n"]} değer çıkardı, {o["wrong"]} yanlış')
        if args.offline_check:
            right = o['extracted'] - o['wrong']
            print(f'  çevrimdışı denetim: yanlış sese ulaşan {o["wrong_spoken_offline"]}/{o["wrong"]} '
                  f'(çelişki {o["wrong_differ"]}, ikinci okumada yok {o["wrong_missing"]}); '
                  f'doğrunun söylenmeyen {o["right_withheld_offline"]}/{right}')
        if args.line_model:
            print(f'  üçüncü okuyucuyla:  yanlış sese ulaşan {o["wrong_spoken_line"]}/{o["wrong"]} '
                  f'(geri aldığı {o["line_took_back_wrong"]}); '
                  f'doğrunun söylenmeyen {o["right_withheld_line"]}/{right} (geri aldığı {o["line_took_back_right"]})')
    if args.line_model:
        r = report['line_reader']
        print(f'üçüncü okuyucu: {r["found"]}/{r["seen"]} satır bulundu; satır başına ortanca {r["ms_median"]} ms, '
              f'p95 {r["ms_p95"]} ms')
    print(f'Rapor: {args.out}')


if __name__ == '__main__':
    main()
