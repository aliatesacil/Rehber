#!/usr/bin/env python3
"""v14 anakartının bacaklarını yazılıma verir: firmware/poc/AnaKart14Pins.h.

Numaralar hardware/v14-anakart/pinmap.json'dan gelir. Hareket algılayıcısının (U9) kartta kaç derece dönük durduğu
yerleşim bitince yerlesim.json'dan okunur; dosya yokken 0 sayılır. Bacak kuralı çiğnenmişse, çizilen devre
(kicad/design.json) ya da yerleşim başka bacak kullanıyorsa yazmadan durur.

  python3 scripts/hardware/v14_pins.py           başlığı yazar
  python3 scripts/hardware/v14_pins.py --check   yazmaz; başlık eskiyse 1 ile çıkar
"""
import argparse
import json
from pathlib import Path

from v14_schematic import BASE, FORBIDDEN, MODULE, PINMAP, ROOT, signals

DESIGN = BASE / 'kicad' / 'design.json'
PLACEMENT = BASE / 'yerlesim.json'
OUT = ROOT / 'firmware' / 'poc' / 'AnaKart14Pins.h'
SENSOR = 'U9'


def verify(pinmap, design, placement):
    nets = signals(pinmap)
    drawn = next(p for p in design if p['ref'] == 'U1')['pins']
    for pad, gpio in MODULE.items():
        if drawn.get(str(pad)) != nets.get(gpio):
            raise ValueError(f'GPIO{gpio}: pinmap.json {nets.get(gpio)}, design.json {drawn.get(str(pad))}. Önce şema yeniden üretilmeli.')
    for name, gpio in (placement or {}).get('bacaklar', {}).items():
        if gpio != pinmap['sinyaller'][name]['gpio']:
            raise ValueError(f"yerlesim.json {name} için GPIO{gpio} kullanıyor, pinmap.json GPIO{pinmap['sinyaller'][name]['gpio']}.")


def turn(placement):
    """Algılayıcının dönüşü: derece, KiCad'deki gibi saat yönünün tersine."""
    if placement is None:
        return 0
    part = next((p for p in placement['parcalar'] if p['ref'] == SENSOR), None)
    if part is None or part['yuz'] != 'F' or part['donus'] % 90:
        raise ValueError(f'{SENSOR} üst yüzde ve 0, 90, 180 ya da 270 derece dönük olmalı; yerleşimde: {part}')
    return int(part['donus'] % 360)


def axes(angle):
    """Saat ekseni = tablo x yonga ekseni. Kartın sağı ele (saat +Y), yukarısı başparmaktan uzağa (saat -X) bakar."""
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[angle]
    return [[-s, -c, 0], [c, -s, 0], [0, 0, 1]]


def header(pinmap, angle):
    rows = [(name, item['gpio'], item['not']) for name, item in pinmap['sinyaller'].items()]
    rows += [(name, pinmap['sabit'][item['hat']], item['not']) for name, item in pinmap['ortak'].items()]
    pins = '\n'.join(f'constexpr uint8_t {name} = {gpio};   // {note}' for name, gpio, note in rows)
    reserved = ', '.join(map(str, sorted({*pinmap['sabit'].values(), *FORBIDDEN})))
    table = ',\n                                       '.join('{' + ', '.join(map(str, row)) + '}' for row in axes(angle))
    return f"""#pragma once
#include <cstdint>
// ELLE DEĞİŞTİRME: scripts/hardware/v14_pins.py yazdı (kaynak: hardware/v14-anakart/pinmap.json ve yerlesim.json).
// Bacak ya da yerleşim değişince betik yeniden çalıştırılır; tests/placement/v14_pins_test.py eskimiş başlığı yakalar.
namespace rehber::poc::anakart14::pins {{
{pins}
constexpr uint8_t RESERVED[] = {{{reserved}}};   // yükleme düğmesi, USB, modülün belleği; başka işe verilmez
// Hareket algılayıcısı kartta {angle} derece dönük: saat ekseni = tablo x yonga ekseni.
constexpr int IMU_TURN = {angle};
constexpr int8_t IMU_TO_WATCH[3][3] = {{{table}}};
}}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true', help='yazmadan karşılaştırır')
    ap.add_argument('--out', type=Path, default=OUT)
    args = ap.parse_args(argv)
    pinmap, design = (json.loads(p.read_text(encoding='utf-8')) for p in (PINMAP, DESIGN))
    placement = json.loads(PLACEMENT.read_text(encoding='utf-8')) if PLACEMENT.exists() else None
    try:
        verify(pinmap, design, placement)
        text = header(pinmap, turn(placement))
    except ValueError as e:
        print(f'DURDU: {e}')
        return 1
    if args.check:
        same = args.out.exists() and args.out.read_text(encoding='utf-8') == text
        print(f'{args.out.name}: ' + ('güncel' if same else 'eski ya da yok; python3 scripts/hardware/v14_pins.py ile yeniden yazılır'))
        return 0 if same else 1
    args.out.write_text(text, encoding='utf-8')
    print(f'{args.out}: {len(pinmap["sinyaller"])} hat, algılayıcı {turn(placement)} derece' + ('' if placement else ' (yerleşim henüz yok)'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
