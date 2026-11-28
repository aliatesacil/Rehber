#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary vertical/current screens for alternative stacks; no fit certification."""
from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/battery-stack'
paths=['mechanical/v11/interface.json','mechanical/v10/reports/power.json','mechanical/v11/rehber_mini.scad','hardware/current-requirements.json']
m=json.loads((root/paths[0]).read_text());power=json.loads((root/paths[1]).read_text())['peak']
req=json.loads((root/paths[3]).read_text())
assert m['body_mm']==[47,41,req['body_limit_mm']['depth']]
items={a['ref']:a for a in m['items']};bat=items['BAT'];lte=items['LTE']
floor=1.0
assert 'translate([1,1,1])' in (root/paths[2]).read_text(), 'Review shell floor extraction after CAD changes'
# These clearances are explicit planning assumptions, not certified tolerances.
lid_gap=.20; cell_separation=.20; floor_clearance=.10; board_to_cell=.10
underside_height=1.40; underside_clearance=.20
board_min_z=floor+underside_height+underside_clearance
assert abs(board_min_z-m['board']['z'])<1e-6
lid=m['cover']['split_z_mm'];lte_top=lte['origin'][2]+lte['size'][2]
above_lte=lid-lid_gap-cell_separation-lte_top
max_battery_bottom=lid-lid_gap-bat['size'][2]
required_A=(power['modem_rail_V']*power['modem_rail_A']+power['other_load_allowance_W'])/(power['assumed_cell_min_V']*power['assumed_efficiency'])
assert abs(round(required_A,3)-power['estimated_cell_A'])<1e-9
cells=[]
for c in json.loads((out/'sources.json').read_text())['cells']:
 amps=c['capacity_mAh']/1000*c['c_rate'];thick=c['nominal_TWL_mm'][0]
 cells.append(dict(mpn=c['mpn'],catalog_current_A=amps,required_current_A=required_A,current_margin_A=amps-required_A,
  nominal_cell_thickness_mm=thick,max_complete_pack_above_LTE_mm=above_lte,
  thickness_excess_before_pack_allowance_mm=thick-above_lte,
  passes_catalog_current_screen=amps>=required_A,passes_nominal_vertical_screen=thick<=above_lte,
  approved=False,XY_shape_and_pack_not_qualified=True))
under=[]
for thickness in [.6,.4,.1]:
 for component in [0,.4]:
  bottom=floor+floor_clearance+component+thickness+board_to_cell
  under.append(dict(board_thickness_mm=thickness,bottom_assembled_component_height_mm=component,
   battery_bottom_required_mm=round(bottom,4),maximum_battery_bottom_mm=round(max_battery_bottom,4),
   vertical_margin_mm=round(max_battery_bottom-bottom,4),nominal_vertical_screen_pass=bottom<=max_battery_bottom,
   note='0.1mm is a flex-only assumption; no components means routing area only. Different board elevation requires a new connection and support architecture.'))
report=dict(scope='Necessary current and Z-space screening only; original outline and active electrical board unchanged',
 source_sha256={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},body_mm=m['body_mm'],
 planning_clearances_mm=dict(lid_to_pack=lid_gap,modem_to_pack=cell_separation,floor_to_component=floor_clearance,board_to_pack=board_to_cell,underside_component_height=underside_height,main_board_underside_clearance=underside_clearance),
 main_board_min_z_mm=round(board_min_z,4),LTE_top_mm=lte_top,lid_underside_mm=lid,max_complete_pack_above_LTE_mm=round(above_lte,4),
 present_battery_envelope_height_mm=bat['size'][2],maximum_battery_bottom_mm=round(max_battery_bottom,4),required_cell_current_A=required_A,
 candidates=cells,under_battery_options=under,
 conclusion='No examined catalog variant passes both necessary current and above-LTE height screens. A bare thin flex under the present battery may fit nominally but does not provide component placement area. Do not remove PCB cutout or shrink camera projection from this evidence.',
 camera_note='M0031 primary product page states21x12.5x5.85mm overall; separate lens body/tail dimensioned drawing not obtained. Keep full projection. Current module dimensions remain unchanged.',
 camera_source=items['CAM']['source'],
 limitations=['Power is an unmeasured design scenario, not a measured peak waveform. C-rate multiplication does not qualify voltage sag, heating, PCM or contacts.',
 'Published cell thickness does not include a qualified protected pack, swelling, insulation and tolerances; passing nominal screening would not approve a cell.',
 'No XY placement, RF shielding/coexistence, thermal, flex routing, retention or impact verification.',
 'Only three exact catalog variants evaluated; this is not proof that no suitable battery exists.',
 'Current7.1mm battery envelope itself is unqualified; this calculation preserves it instead of silently reducing allowance.'],
 full_fit_proven=False,active_PCB_changed=False,physical_test=False)
(out/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['max_complete_pack_above_LTE_mm','maximum_battery_bottom_mm','required_cell_current_A','full_fit_proven']},indent=2))
# Diagram uses the actual report numbers; cell/clearance distinctions remain visible.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="720" viewBox="0 0 1080 720">','<rect width="1080" height="720" fill="#f8fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#20394a">','<text x="35" y="42" font-size="25">9,85 mm kasa: pil ve kartı üst üste koyma sınırları</text>','<text x="35" y="77" font-size="17">Gerekli koşul hesabı • Yeni yerleşim veya üretim onayı değildir</text>']
def block(x,z,t,label,color):
 y=540-(z+t)*39
 svg.append(f'<rect x="{x}" y="{y:.1f}" width="390" height="{t*39:.1f}" fill="{color}" stroke="#526574"/>')
 if t>.45:svg.append(f'<text x="{x+12}" y="{y+t*39/2+5:.1f}" font-size="16">{label}</text>')
for x,title in [(45,'A • Mevcut LTE üzerinde pil'),(595,'B • Mevcut pil altında kart')]:
 svg.append(f'<text x="{x}" y="126" font-size="19">{title}</text>')
 block(x,0,1,'Kasa tabanı','#9eb7c6');block(x,lid,1,'Kapak','#9eb7c6')
block(45,m['board']['z'],.6,'PCB','#75baa3');block(45,lte['origin'][2],lte['size'][2],'LTE','#b0c8e0')
block(45,lte_top+cell_separation,above_lte,f'Tam pil paketi: en fazla {above_lte:.2f} mm','#eac778')
block(595,max_battery_bottom,bat['size'][2],'Mevcut pil zarfı: 7,10 mm','#eac778')
svg += ['<text x="45" y="580" font-size="17">Gerekli hücre akımı ≈ 3,24 A (ölçülmemiş senaryo)</text>','<text x="45" y="616" font-size="16">250 mAh / 8C → 2,00 A: elendi. 420 mAh / 10C → 4,20 A; 5 mm kalınlık sığmıyor.</text>','<text x="45" y="650" font-size="16">B: pilin alt yüzü en fazla 1,55 mm olabilir. Çıplak 0,6 mm kart için gereken: 1,80 mm.</text>','<text x="45" y="684" font-size="16">Boşluklar tasarım varsayımıdır; pil şişmesi, paket, ısı ve gerçek toleranslar doğrulanmadı.</text>','</g></svg>']
(out/'section.svg').write_text('\n'.join(svg))
