#!/usr/bin/env python3
"""v14'ün arka kapaktaki nabız kartı: yerleşim, yollar, dolgu, denetim. İşlevler v14_board.py'nindir; burada yalnız bu kartın ölçüleri var.

Eksenler: kartın DERİYE bakan yüzü üst yüzdür (parçalar orada), köşesi sıfırdır; mm. Saatin iç boşluğunda x = 48,8 − u, y = 13,2 + v.
Bütün parçaların yeri elle verildi. Kart konum alıcısının altındaki boşlukta, arka kapağın üstünde durur; teller öbür yüzdeki J20'ye lehimlenir.

  v14_wrist.py --out klasör [--tries 6]   ayrı tohumlarla çeker, hepsini klasöre yazar, sonuçları yazdırır
  v14_wrist.py --record klasör/tohum-1.kicad_pcb   seçileni projeye yazar ve şemayla birlikte denetler
Kart üretilmedi; hiçbir değer ölçülmedi. Tıbbi cihaz olarak sunulmaz.
"""
import argparse
import json
from pathlib import Path
import sys

import v14_board as B
import v14_schematic as schematic

WHERE = schematic.BOARDS['nabiz']
BOARD, RESULT = WHERE.out / 'rehber-v14-nabiz.kicad_pcb', schematic.BASE / 'sonuc-nabiz.json'
SIZE = (10.4, 6.0)
CUT = 0.92                                              # kameranın köşegenine değmesin
IN_CASE = lambda u, v: (48.8 - u, 13.2 + v)             # kart -> saatin iç boşluğu

B.KICAD = WHERE.out
B.CASE, B.OUTLINE = SIZE, [(CUT, 0.0, 0.3), (SIZE[0], 0.0, 0.3), (SIZE[0], SIZE[1], 0.3), (0.0, SIZE[1], 0.3), (0.0, CUT, 0.3)]
B.HOLES, B.UNDER, B.V33, B.MODULE = [], None, 'NABIZ_V', (0, 0, 0, 0)
B.EDGE = 0.25
B.MIDDLE, B.POWER, B.RF, B.CRITICAL = {'GND', 'NABIZ_V', '1V8'}, set(), set(), ['1V8']
B.EP, B.HEAVY = set(), {('U20', '4'): 1, ('U20', '12'): 1, ('U20', '9'): 1, ('U21', '2'): 1, ('C60', '1'): 1, ('C60', '2'): 1, ('C61', '2'): 1, ('C62', '2'): 1, ('C63', '2'): 1, ('J20', '1'): 2, ('J20', '2'): 2}
B.NAMES, B.TITLES, B.SIGN = {'J20': ('V', '−', 'DA', 'CL')}, {}, None
PLACE = {
    'U20': ('F', 7.16, 3.38, 270), 'U21': ('F', 2.07, 2.15, 0), 'J20': ('B', 5.2, 2.45, 180),
    'C61': ('F', 5.55, 0.80, 180), 'C63': ('F', 7.60, 0.80, 0), 'C60': ('F', 1.15, 4.65, 0), 'C62': ('F', 3.05, 4.65, 0),
}


def one(folder, seed, rounds=60):
    lib = B.Library({d['ref']: d for d in schematic.wrist()})
    path = Path(folder) / f'tohum-{seed}.kicad_pcb'
    b = B.make_board(lib.design, lib, PLACE, path)
    wired, grid = B.route(lib, b, folder, rounds, seed, f'iz-{seed}')
    more = B.stitch(lib, b, grid, 1.6)
    lost = B.labels(lib, b, PLACE)
    B.planes(lib, b, path)
    found = B.drc(path)
    print(json.dumps({'tohum': seed, 'baglanti': wired[0], 'cekilemeyen': wired[1], 'kapali': wired[2], 'dikis': more, 'yazisiz': lost, 'cekilmemis': found['cekilmemis'], 'drc': found['say']}, ensure_ascii=False), flush=True)
    for v in found['ham']['violations'] + found['ham']['unconnected_items']:
        if v['severity'] == 'error':
            print('  ', v['type'], ' / '.join(i['description'] for i in v['items']))
    return found


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--out', type=Path)
    a.add_argument('--tries', type=int, default=6)
    a.add_argument('--record', type=Path, metavar='KART')
    args = a.parse_args()
    if args.record:
        return B.publish(args.record, WHERE, BOARD, RESULT)
    args.out.mkdir(parents=True, exist_ok=True)
    good = [seed for seed in range(1, args.tries + 1) if not (f := one(args.out, seed))['cekilmemis'] and not any(k.startswith('error') for k in f['say'])]
    print('temiz tohumlar:', good)
    return int(not good)


if __name__ == '__main__':
    sys.exit(main())
