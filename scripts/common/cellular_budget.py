#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Camera/LTE scenario calculator. All currents are battery-side assumptions."""
import argparse
import math


def calculate(capacity=1000.0, usable=0.8, reads=30.0, link_seconds=30.0,
              link_ma=450.0, speech_seconds=20.0, speech_ma=120.0,
              jpeg_kb=200.0, audio_kb=640.0, overhead=0.2, base_ma=3.0):
    values = (capacity, usable, reads, link_seconds, link_ma,
              speech_seconds, speech_ma, jpeg_kb, audio_kb, overhead, base_ma)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Bütün değerler sonlu olmalı.')
    if capacity <= 0 or not 0 < usable <= 1 or any(v < 0 for v in values[2:]):
        raise ValueError('Kapasite pozitif, kullanılabilir pay (0,1], diğer değerler sıfır veya pozitif olmalı.')
    if reads * (link_seconds + speech_seconds) > 86400:
        raise ValueError('Bir gündeki işlem süreleri 24 saati aşamaz.')
    base_mah = base_ma * 24
    gps_mah = 18 * 2
    motor_mah = 60 * 300 * 0.22 / 3600
    ocr_mah = reads * (link_ma * link_seconds + speech_ma * speech_seconds) / 3600
    daily_mah = base_mah + gps_mah + motor_mah + ocr_mah
    return {
        'daily_mah': daily_mah,
        'average_ma': daily_mah / 24,
        'hours': capacity * usable / daily_mah * 24,
        'capacity_for_72h': daily_mah * 3 / usable,
        'monthly_mb': reads * 30 * (jpeg_kb + audio_kb) * (1 + overhead) / 1000,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in [('capacity', 1000), ('base-ma', 3), ('usable', .8), ('reads', 30),
                          ('link-seconds', 30), ('link-ma', 450),
                          ('speech-seconds', 20), ('speech-ma', 120),
                          ('jpeg-kb', 200), ('audio-kb', 640), ('overhead', .2)]:
        parser.add_argument('--' + name, type=float, default=default)
    args = parser.parse_args()
    try:
        result = calculate(**vars(args))
    except ValueError as error:
        parser.error(str(error))
    print('ÖLÇÜM DEĞİL: kamera ve modem ihtiyaç dışında tamamen kapalı varsayılır.')
    print(f'Temel {args.base_ma:g} mA; GPS 18 mA × 2 saat/gün; titreşim 60 mA × 300 × 0,22 s/gün.')
    print(f'Günde {args.reads:g} okuma; bağlantı {args.link_seconds:g} s × {args.link_ma:g} mA; '
          f'ses {args.speech_seconds:g} s × {args.speech_ma:g} mA.')
    print(f'Toplam: {result["daily_mah"]:.2f} mAh/gün; ortalama {result["average_ma"]:.2f} mA.')
    print(f'{args.capacity:g} mAh × %{args.usable * 100:g}: {result["hours"]:.1f} saat.')
    print(f'72 saat için hesaplanan nominal kapasite: {result["capacity_for_72h"]:.0f} mAh.')
    print(f'30 günlük veri: {result["monthly_mb"]:.1f} MB (onluk birim; ek yük payı %{args.overhead * 100:g}).')


if __name__ == '__main__':
    main()
