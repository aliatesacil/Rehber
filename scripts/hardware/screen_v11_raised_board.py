#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary screens for raised PCB; no packing of the full circuit or fit approval."""
from pathlib import Path
from itertools import product
import json,hashlib,csv
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/raised-board'
load=lambda p:json.loads((root/p).read_text())
m=load('mechanical/v11/interface.json');req=load('hardware/current-requirements.json')
power=load('mechanical/v10/reports/power.json')['peak']
source=load('hardware/v10/research/raised-board/sources.json')
placement=load('hardware/v10/research/camera-power-groups/joint-placement/joint-xy.json')
assert m['body_mm']==[47,41,9.85] and req['body_limit_mm']['depth']==9.85
lte=next(x for x in m['items'] if x['ref']=='LTE')
lr=next(x for x in placement['placements'] if x['ref']=='U601')['rect_mm']
lte_court=[round(lr[2]-lr[0],5),round(lr[3]-lr[1],5)]
# Preserve actual module dimensions; rotations are explicitly enumerated.
modem=source['modem'];lte_body=modem['nominal_LWH_mm'][:2]
lte_max=[round(x+y,6) for x,y in zip(modem['nominal_LWH_mm'],modem['plus_tolerance_LWH_mm'])]
lte_max_court=[round(x+2*modem['assembly_clearance_mm'],6) for x in lte_max[:2]]
assert sorted(lte_body)==[15.8,17.7]
floor=1.;gap=.2;lid=m['cover']['split_z_mm'];pcb=m['board']['thickness']
current=(power['modem_rail_V']*power['modem_rail_A']+power['other_load_allowance_W'])/(power['assumed_cell_min_V']*power['assumed_efficiency'])
# Energy comparison is not runtime: different voltage curves/loads/efficiencies are unknown.
baseline_Wh=.270*3.8
candidates=[];xy=[];zs=[]
def pair_options(a,b,box):
 results=[]
 for ar,br,axis in product(range(2),range(2),range(2)):
  aa=a[::(-1 if ar else 1)];bb=b[::(-1 if br else 1)]
  span=[max(aa[0],bb[0]),max(aa[1],bb[1])]
  span[axis]=aa[axis]+bb[axis]+gap
  results.append(dict(cell_rotated=bool(ar),modem_rotated=bool(br),separation_axis='XY'[axis],span_mm=span,inside=all(span[i]<=box[i]+1e-8 for i in range(2))))
 return results
for c in source['cells']:
 t,w,l=c['nominal_TWL_mm'];amps=c['capacity_mAh']/1000*c['continuous_C'];wh=c['nominal_V']*c['capacity_mAh']/1000
 candidates.append(dict(mpn=c['mpn'],catalog_current_A=amps,current_margin_A=amps-current,current_screen=amps>=current,nominal_energy_Wh=wh,nominal_energy_change_percent=100*(wh/baseline_Wh-1),approved=False))
 for container,box in [('optimistic_case_inner_rectangle',[45.,39.]),('current_board_bounding_rectangle',[43.,37.])]:
  for model,cell in [('nominal_cell',[w,l]),('assumed_pack_XY_plus1mm',[w+1,l+1])]:
   for lm,b in [('module_body',lte_body),('maximum_module_body',lte_max[:2]),('unchanged_KiCad_courtyard',lte_court),('maximum_body_plus3mm',lte_max_court)]:
    options=pair_options(cell,b,box)
    xy.append(dict(mpn=c['mpn'],container=container,container_mm=box,cell_model=model,cell_XY_mm=cell,modem_model=lm,modem_XY_mm=b,options=options,necessary_pair_fit=any(x['inside'] for x in options)))
 for topheight,desc in [(1.6,'two existing SOT23 allocations'),(1.9,'existing switch assembled allocation'),(2.55,'nominal LTE2.4 plus assumed0.15solder'),(2.75,'maximum LTE2.6 plus assumed0.15solder')]:
  maxboard=lid-gap-pcb-topheight;maxpack=maxboard-gap-(floor+gap)
  for allowance in [0.,.3,.7]:
   pack=t+allowance;requiredboard=floor+gap+pack+gap;top=requiredboard+pcb+topheight
   zs.append(dict(mpn=c['mpn'],upper_component_allocation_mm=topheight,upper_component_context=desc,nominal_cell_mm=t,total_extra_pack_allowance_mm=allowance,pack_envelope_mm=round(pack,6),required_PCB_bottom_mm=round(requiredboard,6),maximum_PCB_bottom_mm=round(maxboard,6),maximum_pack_mm=round(maxpack,6),vertical_margin_mm=round((lid-gap)-top,6),necessary_vertical_fit=top<=lid-gap+1e-8))
paths=['mechanical/v11/interface.json','hardware/current-requirements.json','mechanical/v10/reports/power.json','hardware/v10/research/camera-power-groups/joint-placement/joint-xy.json','hardware/v10/research/raised-board/sources.json']
cx=(lr[0]+lr[2])/2;cy=(lr[1]+lr[3])/2
expanded=[round(cx-lte_max_court[0]/2,6),round(cy-lte_max_court[1]/2,6),round(cx+lte_max_court[0]/2,6),round(cy+lte_max_court[1]/2,6)]
impacts=[]
for row in placement['placements']:
 if row['side']!='F' or row['ref']=='U601':continue
 a=row['rect_mm'];dx=min(a[2],expanded[2])-max(a[0],expanded[0]);dy=min(a[3],expanded[3])-max(a[1],expanded[1])
 if dx>1e-8 and dy>1e-8:impacts.append(dict(ref=row['ref'],rect_mm=a,overlap_XY_mm=[round(dx,6),round(dy,6)],scope='Assembly-box overlap,not copper short'))
r=dict(scope='Two rectangular objects and vertical stack only; not complete PCB/camera/assembly fit',body_mm=m['body_mm'],proposed_modem_reservation_mm=expanded,existing_placement_assembly_conflicts=impacts,required_cell_A=current,baseline_nominal_energy_Wh=baseline_Wh,lte_body_XY_mm=lte_body,lte_existing_courtyard_XY_mm=lte_court,lte_maximum_body_mm=lte_max,lte_maximum_body_plus3mm_XY_mm=lte_max_court,existing_courtyard_shortfall_full_extent_mm=[round(lte_max_court[i]-sorted(lte_court,reverse=True)[i],6) for i in range(2)],assumptions=dict(floor_mm=floor,lid_underside_mm=lid,PCB_thickness_mm=pcb,each_vertical_gap_mm=gap,pair_gap_mm=gap,XY_pack_extra_total_per_axis_mm=1.,pack_height_extras_mm=[0,.3,.7]),candidates=candidates,XY_screens=xy,Z_screens=zs,source_sha256={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},limitations=['Case rectangle ignores rounded corners,fixings,motors,antennas and camera; board rectangle ignores existing L-cutout. These are necessary upper-bound screens,not placement.','The1mm XY and0.3/0.7mm Z additions are scenario allowances,not certified pack maxima; published Padre cell tolerances consume part of these additions.','Modem courtyard retained as conservative assembly reservation. Battery removability could change assembly interaction but is not yet justified.','Raised PCB requires new camera opening/flex path,speaker location,switch actuators,charge contacts and motor harness; previous geometry checks do not apply.','No runtime ratio claimed from nominal energy;current rail/charger remain unchanged and no new cell charging is authorized.'],full_fit_proven=False,active_board_changed=False,pack_qualified=False,physical_test=False)
(out/'screen.json').write_text(json.dumps(r,indent=2)+'\n')
with (out/'vertical-scenarios.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=list(zs[0]));writer.writeheader();writer.writerows(zs)
with (out/'pair-screens.csv').open('w') as f:
 keys=['mpn','container','cell_model','modem_model','necessary_pair_fit'];writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows({k:x[k] for k in keys} for x in xy)
print(json.dumps({'candidates':candidates,'XY_cases':len(xy),'orientation_checks':sum(len(x['options']) for x in xy),'Z_cases':len(zs),'LTE_courtyard':lte_court},indent=2))
