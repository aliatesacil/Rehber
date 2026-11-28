#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Battery-side average-current assumptions, NOT measured autonomy."""
from pathlib import Path
import json
capacity=300;usable=.8*capacity
scenarios=[('occasional_navigation',1.5,25,2,450,30,10,60,20),('heavy_use',3,60,4,700,60,20,60,20),('continuous_navigation',1.5,35,24,0,0,0,0,0)]
rows=[]
for name,idle,nav,nav_h,ocr,ocr_s,count,audio,audio_s in scenarios:
 ocr_h=count*ocr_s/3600;audio_h=count*audio_s/3600;idle_h=24-nav_h-ocr_h-audio_h
 assert idle_h>=0
 charge=idle*idle_h+nav*nav_h+ocr*ocr_h+audio*audio_h
 rows.append(dict(scenario=name,assumed_idle_mA=idle,assumed_navigation_mA=nav,navigation_h_day=nav_h,ocr_count_day=count,assumed_ocr_mA=ocr,ocr_seconds_each=ocr_s,audio_seconds_each=audio_s,assumed_audio_mA=audio,daily_mAh=round(charge,2),illustrative_hours=round(usable/charge*24,1)))
report={'status':'UNMEASURED scenarios, no runtime promise','capacity_mAh_assumed_not_sourced':capacity,'usable_fraction':.8,'currents':'At battery terminals including regulators; mutually exclusive states. Navigation paused during capture/audio. No new hardware/firmware measurement.','scenarios':rows,'peak_current_warning':'Average budget does not establish LTE peak-current delivery, voltage droop, battery protection or thermal behavior.'}
out=Path(__file__).resolve().parents[2]/'mechanical/v08/reports/power.json';out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
