#!/usr/bin/env python3
"""Deney A masa düzeneği (protokol A.5): gerçek boyda masa şablonu ve kart tutucu.

sablon   docs/tubitak-2204a/duzenek/masa_sablonu.pdf: A4 yatay, kuş bakışı. Merceğin durduğu 10, 15 ve 20 cm çizgileri ve
         ürünün ön yüzünün dayandığı 0°, 20°, 40° çizgileri. Üç açı çizgisi de aynı eksenden geçer; ürünün ön yüzü çizgiye
         dayanınca etiketin ortasıyla mercek arası üç açıda da aynı kalır. Döner tabla ve açıölçer gerekmez.
tutucu   mechanical/deney-a/stl/kamera-tutucu.stl: kartı paket lastiğiyle dik tutan ayak; dilimleyip check.json yazar.
         OPENSCAD ve PRUSA_SLICER ortam değişkenlerini ister. Çizim ve dilimleme denetimidir, baskı değildir.

  .tools/placement-python/bin/python scripts/tubitak/deney_a_masa.py sablon
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_ortak as o  # noqa: E402

SABLON = ROOT / 'docs/tubitak-2204a/duzenek/masa_sablonu.pdf'
PARCA = ROOT / 'mechanical/deney-a'
EKSEN = (72, 100)                 # etiketin ortası (mm, sayfanın sol üstünden)
MESAFELER = (10, 15, 20)          # cm; 10 ve 20 yalnız punto kartında
YARIM = 50                        # açı çizgisinin yarı boyu (mm)


def _cizgi(ad, x1, y1, x2, y2, kalin=0.3, kesik='', renk='#000'):
    return (f'<line id="{ad}" x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{renk}" stroke-width="{kalin}"'
            + (f' stroke-dasharray="{kesik}"' if kesik else '') + '/>')


def _yazi(x, y, mm, metin, hiza='start', kalin=False):
    return (f'<text x="{x:g}" y="{y:g}" font-family="Liberation Sans, Arial, sans-serif" font-size="{mm}" '
            f'text-anchor="{hiza}"{" font-weight=" + chr(34) + "bold" + chr(34) if kalin else ""}>{metin}</text>')


def svg():
    x0, y0 = EKSEN
    c = [_yazi(12, 14, 5, 'REHBER · Deney A masa şablonu', kalin=True),
         _yazi(12, 20, 3.4, '%100 ölçekte basın ("sayfaya sığdır" kapalı), masaya bantlayın. Alttaki çizgi cetvelle 100 mm çıkmalı.'),
         _cizgi('eksen', 12, y0, 287, y0, 0.15, '4 2', '#777')]
    for aci, kesik in ((0, ''), (20, '5 1.5'), (40, '1.5 1.5')):
        s, k = math.sin(math.radians(aci)) * YARIM, math.cos(math.radians(aci)) * YARIM
        c.append(_cizgi(f'aci-{aci}', x0 - s, y0 + k, x0 + s, y0 - k, 0.5, kesik))
        c.append(_yazi(x0 + s * 1.06, y0 - k * 1.06, 5, f'{aci}°', 'middle' if not aci else 'start', True))
    for cm in MESAFELER:
        x = x0 + cm * 10
        c.append(_cizgi(f'mercek-{cm}', x, y0 - 38, x, y0 + 38, 0.8 if cm == 15 else 0.3, '' if cm == 15 else '3 2'))
        c.append(_yazi(x, y0 - 41, 5, f'{cm} cm', 'middle', True))
        c.append(_yazi(x, y0 + 43, 3.2, 'mercek: ürünler' if cm == 15 else 'yalnız punto kartı', 'middle'))
    c += [f'<circle cx="{x0}" cy="{y0}" r="1.2"/>',
          _yazi(12, y0 - 4, 3.6, 'ÜRÜN bu yanda'), _yazi(12, y0 + 6, 3.2, 'gövdesi çizginin'), _yazi(12, y0 + 10.5, 3.2, 'solunda kalır'),
          _yazi(x0 + 175, y0 - 4, 3.6, 'KAMERA bu yanda', 'middle')]
    for i, m in enumerate((
            '1. Kartı tutucuya bağlayın. Merceğin ön yüzü 15 cm çizgisinin tam üstünde olsun (gönyeyle bakın); tutucuyu masaya bantlayın.',
            '2. Ürünün ön yüzünü açının çizgisine dayayın, etiketin ortası noktanın üstüne gelsin. Yuvarlak üründe en öndeki yer çizgiye değer.',
            '3. Etiketin ortası mercekle aynı yükseklikte olsun; alçak ürünün altına kitap ya da kutu koyun.',
            '4. Lüksü etiket yüzeyinde, telefon kameraya bakarken ölçün. Lamba bütün deneyde aynı yerde durur.')):
        c.append(_yazi(12, 162 + i * 6, 3.4, m))
    c += [_cizgi('olcek', 12, 194, 112, 194, 0.4), *(_cizgi(f'olcek-{x}', x, 191.5, x, 196.5, 0.4) for x in (12, 112)),
          _yazi(115, 195.2, 3.4, '100 mm')]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">'
            '<rect width="297" height="210" fill="#fff"/>' + '\n'.join(c) + '</svg>')


def sablon():
    import cairosvg
    o.atomik_yaz(SABLON, cairosvg.svg2pdf(bytestring=svg().encode('utf-8')))
    print(f'Yazıldı: {o.goster(SABLON)}')


def tutucu(openscad, slicer):
    import subprocess
    import tempfile
    sys.path.insert(0, str(ROOT / 'scripts/mechanical'))
    import maket_hissedilmez84 as maket
    import trimesh
    stl = PARCA / 'stl/kamera-tutucu.stl'
    with tempfile.TemporaryDirectory() as td:
        yeni = Path(td) / 'out.stl'
        p = subprocess.run([openscad, '-o', str(yeni), str(PARCA / 'kamera_tutucu.scad')], env=maket.tool_env(openscad),
                           capture_output=True, text=True, timeout=600)
        if p.returncode or not yeni.exists():
            raise SystemExit(f'OpenSCAD hatası\n{p.stderr[-800:]}')
        o.atomik_yaz(stl, yeni.read_bytes())
    ag = trimesh.load(stl, force='mesh')
    kutle, sure, uyari = maket.slice_mass(slicer, stl, 15.0)
    # Bant yapıştırılmadan da devrilmesin: levhanın 12 mm önünde asılı 25 g'lık kartla (varsayım) ağırlık merkezi tabanın içinde.
    on, arka = float(ag.bounds[0][1]), float(ag.bounds[1][1])
    ag_y = float(ag.center_mass[1])
    kartli = (ag_y * kutle - 12.0 * 25) / (kutle + 25)
    rapor = {'note': 'Çizim ve dilimleme denetimi; parça basılmadı.', 'watertight': bool(ag.is_watertight),
             'size_mm': [round(float(v), 2) for v in ag.extents],
             'slicer': {'infill_pct': 15.0, 'mass_g': kutle, 'print_time': sure, 'warnings': uyari},
             'centre_of_mass_from_front_mm': {'empty': round(ag_y - on, 1), 'with_25g_board': round(kartli - on, 1),
                                              'base_depth': round(arka - on, 1)}}
    rapor['ok'] = rapor['watertight'] and not uyari and min(kartli - on, arka - kartli) > 10
    o.json_yaz(PARCA / 'check.json', rapor)
    print(json.dumps(rapor, ensure_ascii=False))
    return 0 if rapor['ok'] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('komut', choices=['sablon', 'tutucu'])
    a = ap.parse_args(argv)
    if a.komut == 'sablon':
        sablon()
        return 0
    araclar = [os.environ.get(x) for x in ('OPENSCAD', 'PRUSA_SLICER')]
    if not all(araclar):
        ap.error('OPENSCAD ve PRUSA_SLICER ortam değişkenleri gerekli')
    return tutucu(*araclar)


if __name__ == '__main__':
    sys.exit(main())
