"""Menü okumayı (services/ocr/menu.py) yerel Gemma + Tesseract ile, çizilmiş lokanta menülerinde ölçer.

Menü A4, 1600 x 1200 kare, 55 derece mercekle 30 cm'den (4 mm harfler), hafif eğik ve bulanık. Yazı türü, zemin, noktalı
çizgi, TL / ₺ ve satır sayısı tohuma göre değişir. Asıl ölçü: SÖYLENEN YANLIŞ FİYAT (0 olmalı). Ayrıca doğru söylenen,
"emin değilim" denen ve atlanan satırlar.

Harcanan tohumlar (23 Ara 2026, gemma4:e4b-it-q4_K_M): 1-12 ve 201-212 geliştirme, 221-232 bir kez; sonuçlar hardware/v13-modullu/BAKIS.md'de.
Kareler çizim; gerçek menüyle, bilek kamerasıyla ve insanla ölçülmedi.

  .tools/placement-python/bin/python scripts/tests/eval_menu.py --seeds 241-250
"""
import argparse
import io
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/tests'), str(ROOT / 'services/ocr')]
import benchmark_dual_reader  # noqa: E402,F401 - finds the local Tesseract
import menu  # noqa: E402

FONTS = ('dejavu/DejaVuSerif', 'dejavu/DejaVuSans')
DISHES = {
    'ÇORBALAR': 'Mercimek Çorbası|Ezogelin Çorbası|Yayla Çorbası|İşkembe Çorbası|Tavuk Suyu Çorba',
    'KEBAPLAR': 'Adana Kebap|Urfa Kebap|Tavuk Şiş|Kuzu Şiş|İskender|Beyti Sarma',
    'PİDELER': 'Kıymalı Pide|Kaşarlı Pide|Kuşbaşılı Pide|Karışık Pide',
    'SALATALAR': 'Çoban Salata|Mevsim Salata|Gavurdağı Salata',
    'TATLILAR': 'Künefe|Sütlaç|Kazandibi|Baklava|Fırın Sütlaç',
    'İÇECEKLER': 'Ayran|Şalgam|Kola|Su|Çay|Türk Kahvesi',
    'KAHVALTI': 'Serpme Kahvaltı|Menemen|Sucuklu Yumurta|Simit Tabağı',
    'BURGERLER': 'Klasik Burger|Peynirli Burger|Tavuk Burger|Mantarlı Burger'}
PRICES = (25, 35, 40, 45, 60, 75, 90, 110, 120, 140, 165, 180, 220, 240, 280, 320, 350, 385, 420, 1250)


def draw(seed, mm=5.1):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    r = random.Random(seed)
    family = r.choice(FONTS)

    def font(size, bold=False):
        return ImageFont.truetype(f"/usr/share/fonts/truetype/{family}{'-Bold' if bold else ''}.ttf", int(size * mm))
    sign, leaders = r.choice(('TL', '₺')), r.random() < 0.6
    ground, ink, head = r.choice((((250, 246, 235), (30, 30, 30), (120, 30, 20)), ((255, 255, 255), (20, 20, 20), (20, 60, 120)),
                                  ((38, 36, 40), (235, 230, 220), (240, 190, 80))))
    page = Image.new('RGB', (int(200 * mm), int(285 * mm)), ground)
    d = ImageDraw.Draw(page)
    title = r.choice(('ANADOLU SOFRASI', 'LEZZET LOKANTASI', 'KÖŞE KEBAP', 'SAHİL RESTORAN'))
    d.text(((page.width - d.textlength(title, font=font(9, True))) / 2, 10 * mm), title, fill=head, font=font(9, True))
    y, truth = 28 * mm, {}
    for section in r.sample(list(DISHES), 4):
        d.text((18 * mm, y), section, fill=head, font=font(5.5, True))
        y += 9 * mm
        dishes = DISHES[section].split('|')
        for name in r.sample(dishes, min(len(dishes), r.choice((3, 4, 5)))):
            price = r.choice(PRICES)
            shown = f'{price:,}'.replace(',', '.') + (',00 TL' if sign == 'TL' else ' ₺')
            d.text((20 * mm, y), name, fill=ink, font=font(4))
            x = page.width - 18 * mm - d.textlength(shown, font=font(4))
            d.text((x, y), shown, fill=ink, font=font(4))
            dot = 22 * mm + d.textlength(name, font=font(4))
            while leaders and dot < x - 2 * mm:
                d.text((dot, y), '.', fill=(125, 125, 125), font=font(4))
                dot += 1.8 * mm
            truth[menu.fold(name)] = price * 100
            y += 7.6 * mm
        y += 5 * mm
    table = r.choice(((120, 84, 56), (180, 175, 168), (60, 70, 66)))
    page = page.resize((int(page.width * 1160 / page.height), 1160), Image.LANCZOS)
    page = page.rotate(r.uniform(-4, 4), expand=True, fillcolor=table, resample=Image.BICUBIC)
    out = Image.new('RGB', (1600, 1200), table)
    out.paste(page, ((1600 - page.width) // 2, (1200 - page.height) // 2))
    buf = io.BytesIO()
    out.filter(ImageFilter.GaussianBlur(r.uniform(0.5, 1.0))).save(buf, 'JPEG', quality=r.randrange(75, 92))
    return buf.getvalue(), truth, sign


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', required=True)
    ap.add_argument('--out')
    args = ap.parse_args()
    first, _, last = args.seeds.partition('-')
    from agent import LiveVision
    vision = LiveVision(enabled=True)
    total = dict.fromkeys(('rows', 'right', 'wrong', 'unsure', 'lost', 'invented', 'model_wrong'), 0)
    kept, seconds = [], []
    for seed in range(int(first), int(last or first) + 1):
        jpeg, truth, sign = draw(seed)
        start = time.perf_counter()
        read, said = menu.read(jpeg, vision.ask)
        seconds.append(time.perf_counter() - start)
        rows = read.rows() if read else []
        got = {menu.fold(row.name): row for row in rows}
        one = {'rows': len(truth), 'right': sum(1 for n, p in truth.items() if n in got and got[n].sure and got[n].price == p),
               'wrong': sum(1 for n, row in got.items() if row.sure and row.price != truth.get(n)),
               'unsure': sum(1 for n in truth if n in got and not got[n].sure), 'lost': sum(1 for n in truth if n not in got),
               'invented': sum(1 for n in got if n not in truth),
               'model_wrong': sum(1 for n, row in got.items() if n in truth and row.price not in (None, truth[n]))}
        for k, v in one.items():
            total[k] += v
        noted = bool(read and read.skipped)
        kept.append({'seed': seed, **one, 'noted': noted, 'said': said, 'invented_names': [n for n in got if n not in truth]})
        print(f"{seed} {sign:2} satır {one['rows']:2}: doğru söylenen {one['right']:2}, YANLIŞ söylenen {one['wrong']}, emin değil "
              f"{one['unsure']}, atlanan {one['lost']}{' (uyardı)' if noted else ''}, uydurma {one['invented']}, Gemma'nın "
              f"yanlışı {one['model_wrong']}  {seconds[-1]:.1f} sn", flush=True)
    print('TOPLAM', total, f'ortanca {sorted(seconds)[len(seconds) // 2]:.1f} sn')
    if args.out:
        Path(args.out).write_text(json.dumps({'total': total, 'menus': kept}, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
