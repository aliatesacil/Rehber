#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Engineering estimates, not measured device performance."""
import argparse
p=argparse.ArgumentParser();p.add_argument('--capacity',type=float,default=500);p.add_argument('--usable',type=float,default=.8);p.add_argument('--base-ma',type=float,default=3);p.add_argument('--cues-per-day',type=float,default=300);p.add_argument('--motor-ma',type=float,default=60);p.add_argument('--seconds-per-cue',type=float,default=.22);p.add_argument('--gps-hours-day',type=float,default=2);p.add_argument('--gps-ma',type=float,default=18);a=p.parse_args()
assert a.capacity>0 and 0<a.usable<=1 and a.base_ma>0 and a.cues_per_day>=0 and a.motor_ma>=0 and a.seconds_per_cue>=0 and 0<=a.gps_hours_day<=24 and a.gps_ma>=0
motor=a.motor_ma*a.cues_per_day*a.seconds_per_cue/86400
avg=a.base_ma+motor+a.gps_ma*a.gps_hours_day/24
print(f'GPS varsayımı: günde {a.gps_hours_day:g} saat, GPS + UART ek akım {a.gps_ma:g} mA')
print(f'Varsayım: {a.capacity:g} mAh × {a.usable:g} kullanılabilir; ortalama {avg:.3f} mA')
print(f'Hesap: {a.capacity*a.usable/avg:.1f} saat / {a.capacity*a.usable/avg/24:.1f} gün. Ölçülmüş sonuç değildir.')
