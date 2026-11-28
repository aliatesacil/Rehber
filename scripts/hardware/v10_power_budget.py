#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Planning only; combine a catalog cell with explicit, unmeasured current scenarios."""
from pathlib import Path
import json
r=Path(__file__).resolve().parents[2]
cell=next(p for p in json.loads((r/'hardware/v10/research/selected-candidates.json').read_text())['parts'] if p['ref']=='BAT')
capacity=cell['capacity_mAh'];usable=.8*capacity
rows=[]
for name,idle,nav,nav_h,ocr,ocr_s,count,audio,audio_s in [('light',1.5,25,2,450,30,10,60,20),('heavy',3,60,4,700,60,20,60,20),('continuous_navigation',1.5,35,24,0,0,0,0,0)]:
 ocr_h=count*ocr_s/3600;audio_h=count*audio_s/3600;idle_h=24-nav_h-ocr_h-audio_h
 daily=idle*idle_h+nav*nav_h+ocr*ocr_h+audio*audio_h
 rows.append(dict(scenario=name,idle_mA=idle,navigation_mA=nav,navigation_h=nav_h,ocr_mA=ocr,ocr_s=ocr_s,ocr_count=count,audio_mA=audio,audio_s=audio_s,daily_mAh=round(daily,2),hours=round(usable/daily*24,1)))
# Power balance, not a regulator or cell proof: conservative modem rail load 2A at 3.8V.
peak=dict(assumed_cell_min_V=3.3,assumed_efficiency=.85,modem_rail_V=3.8,modem_rail_A=2,other_load_allowance_W=1.5)
required=(peak['modem_rail_V']*peak['modem_rail_A']+peak['other_load_allowance_W'])/(peak['assumed_cell_min_V']*peak['assumed_efficiency'])
peak.update(estimated_cell_A=round(required,3),catalog_cell_A=cell['catalog_current_A'],nominal_margin_A=round(cell['catalog_current_A']-required,3),qualified=False)
report=dict(status='ALL runtime currents and efficiency UNMEASURED; capacity is catalog value, not a tested pack',capacity_mAh=capacity,usable_fraction=.8,scenarios=rows,peak=peak,HV_warning='4.35V cell exceeds 4.3V modem limit. Dedicated regulated rail required. No direct battery connection.',limits=['No promised runtime','Catalog C-rate is not a voltage-sag or thermal guarantee','Charging to 4.2V reduces available capacity by an uncharacterized amount','Battery/PCM/NTC and regulator selection are open','Navigation paused during capture/audio in these mutually exclusive scenarios'])
(r/'mechanical/v10/reports/power.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
