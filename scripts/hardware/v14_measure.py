#!/usr/bin/env python3
"""v14 anakartının çekilmiş bakırını KiCad'siz ölçer: bağlılık, boşluk, besleme direnci ve düşümü, kısa durması gereken yollar.

KiCad denetiminden bağımsız ikinci gözdür; ölçü işlevleri v84_rev_a_measure.py'nindir. Kart üretilmedi:
buradaki her sayı çizimden hesaptır, hiçbir şey ölçü aletiyle ölçülmedi.

  .tools/placement-python/bin/python scripts/hardware/v14_measure.py [kart.kicad_pcb]   yazdırır; sınırı aşan varsa 1 ile çıkar
  ... --record   hardware/v14-anakart/bakir.json'a da yazar
"""
import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import sys

import numpy as np

import v84_rev_a_measure as m
import v14_schematic as schematic

BOARD = schematic.OUT / 'rehber-v14.kicad_pcb'
OUT = schematic.BASE / 'bakir.json'

# Besleme yolları: (ad, hat, kaynak bacaklar, varış bacakları, akım A). Akım, yazılımın üst üste bindirmeyi yasakladığı en kötü hâl
# (Wi-Fi + kamera + odak + ses + motor + ışık, pil 3,3 V: arastirma/inceleme/guc.md).
SUPPLY = [
    ('pil teli → ters pil anahtarı', 'BAT_RAW', [('J2', '1')], [('Q1', '3')], 1.1),
    ('anahtar → şarj yongası', 'VBAT', [('Q1', '2')], [('U2', '2'), ('U2', '3')], 1.1),
    ('şarj yongası → 3,3 V çevirici', 'VSYS', [('U2', '10'), ('U2', '11')], [('U3', '10')], 0.8),
    ('şarj yongası → ses yükselteci', 'VSYS', [('U2', '10'), ('U2', '11')], [('U7', '7'), ('U7', '8')], 0.5),
    ('şarj girişi → şarj yongası', 'CHARGE_5V', [('J1', '2')], [('U2', '13')], 0.5),
    ('çevirici → bobin', 'LX1', [('U3', '9')], [('L1', '1')], 0.8), ('bobin → çevirici', 'LX2', [('U3', '7')], [('L1', '2')], 0.8),
    ('çevirici → işlemci', '3V3', [('U3', '6')], [('U1', '2')], 0.36), ('çevirici → kamera beslemesi', '3V3', [('U3', '6')], [('U5', '4')], 0.28),
    ('işlemci → pil eksisi', 'GND', [('U1', '41')], [('J2', '3')], 0.36), ('çevirici → pil eksisi', 'GND', [('U3', '8')], [('J2', '3')], 0.8),
    ('yükselteç → pil eksisi', 'GND', [('U7', '17')], [('J2', '3')], 0.5),
]
DROP_MV = 80                                            # pilden işlemciye giden bütün bakırın izin verilen düşümü (çeviriciden önce)

# Bakır boyunca en uzun yol (mm): (parça.bacak, parça.bacak, sınır). Sınırlar üreticilerin "bitişik" dediği yerlerdir.
SHORT = [
    ('C4.1', 'U3.10', 2.5), ('C4.2', 'U3.8', 3.0), ('C5.1', 'U3.6', 2.5), ('C5.2', 'U3.8', 3.0), ('L1.1', 'U3.9', 2.5), ('L1.2', 'U3.7', 2.5), ('R6.2', 'U3.4', 3.0), ('R7.1', 'U3.4', 3.0),
    ('C1.1', 'U2.13', 3.0), ('C2.1', 'U2.2', 3.0), ('C3.1', 'U2.10', 3.0), ('C8.1', 'U4.4', 6.5),
    ('C20.1', 'U5.4', 3.5), ('C21.1', 'U5.1', 3.5), ('C29.1', 'U6.4', 3.5), ('C22.1', 'U6.1', 3.5), ('C25.1', 'J4.4', 5.0), ('C26.1', 'J4.10', 5.0), ('C27.1', 'J4.11', 5.0),
    ('C40.1', 'U7.7', 3.5), ('C41.1', 'U7.8', 3.0), ('C42.1', 'U8.1', 3.5), ('C43.1', 'U8.10', 3.5), ('C44.1', 'U9.8', 3.5), ('C45.1', 'U9.5', 3.5), ('C47.1', 'MK1.1', 3.5),
    ('C50.1', 'U11.A2', 3.5), ('C53.1', 'U10.8', 5.0), ('C52.1', 'U10.8', 6.0), ('C51.1', 'U10.7', 7.0), ('J8.1', 'R53.1', 5.0), ('R53.2', 'FL1.1', 5.0), ('L2.1', 'R53.2', 3.0), ('FL1.4', 'U10.11', 7.0),
]
FAST = ('CAM_XCLK', 'CAM_XCLK_M', 'CAM_PCLK', 'CAM_PCLK_M', 'MIC_CLK', 'MIC_CLK_M', 'USB_DP', 'USB_DM', 'LX1', 'LX2', 'FB_3V3')


def through_pads(track, pads):
    """Kendi hattının pedinin içinden durmadan geçen izi orada ikiye böler; ölçü işlevleri izi yalnız uçlarından bağlı sayar."""
    a, b = np.array(track['a']), np.array(track['b'])
    size, cuts = float((b - a) @ (b - a)), []
    for pad in pads:
        if pad['net'] != track['net'] or pad['layer'] != track['layer'] or not size:
            continue
        c, s = math.cos(pad['rot']), math.sin(pad['rot'])
        k = np.linspace(0, 1, 2 + int(math.sqrt(size) / 0.05))[1:-1]
        x, y = (a + k[:, None] * (b - a) - np.array(pad['at'])).T
        x, y = c * x - s * y, s * x + c * y
        inside = np.nonzero((abs(x) <= pad['w'] / 2) & (abs(y) <= pad['h'] / 2))[0]
        if len(inside):                                 # pedin ortasına en yakın nokta
            cuts.append(float(k[inside[np.argmin(np.hypot(x, y)[inside])]]))
    pts = [track['a'], *(tuple(a + k * (b - a)) for k in sorted(set(cuts))), track['b']]
    return [{**track, 'a': u, 'b': v} for u, v in zip(pts, pts[1:])]


def read(path):
    data = m.read(path)
    data['tracks'] = [piece for t in data['tracks'] for piece in through_pads(t, data['pads'])]
    for z in data['zones']:                             # dizi olunca `covers` her seferinde yeniden çevirmez
        z['alan'] = [np.asarray(a) for a in z['alan']]
    return data


def _ohm(job):
    path, net, a, b = job
    m.GRID = 0.2 if net == m.board.GND else 0.1         # üç toprak dolgusu birlikte büyük: ızgara seyreltilir
    return m.resistance(read(path), net, a, b)


def _islands(job):
    path, nets = job
    data = read(path)
    return {n: k - 1 for n in nets if (k := m.islands(data, n)) > 1}


def _path(job):
    path, a, b = job
    return m.copper_path(read(path), tuple(a.split('.')), tuple(b.split('.')))


def measure(path):
    path, data = str(path), read(path)
    if not data['tracks']:
        raise SystemExit(f'{path}: kartta iz yok; yollar çekilmemiş.')
    nets = sorted({p['net'] for p in data['pads']}, key=lambda n: -sum(p['net'] == n for p in data['pads']))
    have = {p['ref'] for p in data['pads']}
    short = [row for row in SHORT if row[0].split('.')[0] in have]
    with ProcessPoolExecutor(8) as pool:
        ohms = pool.map(_ohm, [(path, net, a, b) for _, net, a, b, _ in SUPPLY])
        long = pool.map(_path, [(path, a, b) for a, b, _ in short])
        apart = pool.map(_islands, [(path, nets[k::7]) for k in range(7)])
        ohms, long, apart = list(ohms), list(long), {n: k for part in apart for n, k in part.items()}
    gap, where = m.closest(data)
    paths = {f'{a}–{b}': (round(v, 2), limit) for (a, b, limit), v in zip(short, long)}
    rows = [{'yol': name, 'hat': net, 'miliohm': round(ohm * 1000, 1), 'akim_a': amp, 'dusum_mv': round(ohm * amp * 1000, 1)} for (name, net, _, _, amp), ohm in zip(SUPPLY, ohms)]
    tracks = {layer: round(sum(math.dist(t['a'], t['b']) for t in data['tracks'] if t['layer'] == layer)) for layer in sorted({t['layer'] for t in data['tracks']})}
    return {'durum': 'Çizimden hesap; kart üretilmedi.', 'kopuk_hatlar': apart, 'en_dar_bosluk_mm': round(gap, 3), 'en_dar_bosluk_yeri': where, 'iz_mm': tracks, 'gecis': len(data['vias']),
            'besleme': rows, 'pilden_ceviriciye_dusum_mv': round(sum(r['dusum_mv'] for r in (*rows[:3], rows[10])), 1),
            'kisa_yollar_mm': {k: v for k, (v, _) in paths.items()}, 'sinirini_asan': {k: {'mm': v, 'sinir': limit} for k, (v, limit) in paths.items() if v > limit},
            'hizli_hatlar_mm': {n: m.length(data, n) for n in FAST if n in nets}}


def faults(r):
    out = [f'{n}: {k + 1} parça' for n, k in r['kopuk_hatlar'].items()] + [f"{k}: {v['mm']} mm, sınır {v['sinir']}" for k, v in r['sinirini_asan'].items()]
    if r['en_dar_bosluk_mm'] < 0.12:
        out.append(f"boşluk {r['en_dar_bosluk_mm']} mm ({r['en_dar_bosluk_yeri']})")
    if r['pilden_ceviriciye_dusum_mv'] > DROP_MV:
        out.append(f"pilden çeviriciye {r['pilden_ceviriciye_dusum_mv']} mV")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kart', nargs='?', type=Path, default=BOARD)
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args(argv)
    r = {'kart_sha256': hashlib.sha256(a.kart.read_bytes()).hexdigest(), **measure(a.kart)}
    text = json.dumps(r, ensure_ascii=False, indent=1) + '\n'
    print(text)
    if a.record:
        OUT.write_text(text, encoding='utf-8')
    bad = faults(r)
    print('\n'.join(['SINIR AŞILDI:', *bad]) if bad else 'Sınırların hepsi tutuyor.')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
