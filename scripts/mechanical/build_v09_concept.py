#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Revise only dimensional concept from v08; do not claim sourced parts or circuit completion."""
from pathlib import Path
import json,csv
root=Path(__file__).resolve().parents[2];old=root/'mechanical/v08';out=root/'mechanical/v09'
d=json.loads((old/'interface.json').read_text());d['revision']='0.9 revised dimensional feasibility, NOT engineered product';d['body_mm']=[47,41,9.85];d['axis_note']='User Height=47 Width=41; long 47mm axis remains parallel to strap for landscape orientation.'
d['board']['origin']=[2,2,4.45];d['board']['size']=[43,37,.6]
for item in d['items']:
 if item['origin'][2]>5:
  item['origin']=[item['origin'][0]+3,item['origin'][1]+3,5.05]
 elif item['ref']=='BAT':item['origin']=[5,5.5,1.1];item['size']=[37,30,2.95]
 elif item['ref']=='HAPTIC_L':item['origin'][1]+=3
 elif item['ref']=='HAPTIC_R':item['origin'][0]+=6;item['origin'][1]+=3
for i,a in enumerate(d['antenna_reservations']):
 a['origin'][1]+=3
 if i:a['origin'][0]+=6
# Existing radio/camera/firmware sourcing blockers are unchanged.
d['critical_unresolved']=[s.replace('v08 firmware','v09 firmware') for s in d['critical_unresolved']]
d['battery']['capacity_planning_mAh']=300
(out/'interface.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
lines=['// Generated requirement envelopes; dimensions are not a complete PCB assembly.','module electronic_envelopes(){']
for i in d['items']:
 color='Orange' if ('UNSOURCED' in i['status'] or 'AREA' in i['status']) else 'DarkSlateGray'
 lines.append(f'color("{color}")translate({json.dumps(i["origin"])})cube({json.dumps(i["size"])}); // {i["ref"]}: {i["status"]}')
lines.append('}');(out/'components.scad').write_text('\n'.join(lines)+'\n')
s=(old/'rehber_mini.scad').read_text().replace('v08','v09').replace('41 x 35 x 10.7','47 x 41 x 9.85').replace('10.7mm','9.85mm')
s=s.replace('W=41; L=35; D=10.7; split=9.5;','W=47; L=41; D=9.85; split=8.65;')
s=s.replace('cube([2.8,L-6,4.1])','cube([2.8,L-6,3.1])').replace('[x,5.2,1.7])cube([1.9,24.6,2.2])','[x,8.2,1.5])cube([1.9,24.6,1.8])')
s=s.replace('[30,7.5,','[33,10.5,').replace('[[9,8],[9,16]]','[[12,11],[12,19]]').replace('[25:2:33]','[28:2:36]').replace('[x,26,-.1]','[x,29,-.1]').replace('[18,28,-.1]','[21,31,-.1]')
s=s.replace('translate([2,2,5.3])rr(37,31,.6,2.5)','translate([2,2,4.45])rr(43,37,.6,2.5)')
s=s.replace('[1.6,29.5,2]','[1.6,32.5,1.65]').replace('[W-1.6,5.5,2]','[W-1.6,8.5,1.65]').replace('[-short_l-4,3.5,1.8]','[-short_l-4,6.5,1.45]').replace('[-short_l+12,4,1.1]','[-short_l+12,7,.75]')
s=s.replace('10.15+explode','9.30+explode').replace('[9,8+8*i,10.1+explode]','[12,11+8*i,9.25+explode]').replace('cube([400,117.5,100])','cube([400,120.5,100])')
(out/'rehber_mini.scad').write_text(s)
(out/'collision_check.scad').write_text('use <rehber_mini.scad>\nintersection(){union(){electronic_envelopes();board();}shell();}\n')
with (root/'hardware/v09/component_candidates.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['ref','candidate_or_requirement','size_mm','status','source']);w.writerows([(i['ref'],i['name'],'x'.join(map(str,i['size'])),i['status'],i['source']) for i in d['items']])
print('New target 47x41x9.85; PCB 43x37x0.6; battery requirement 37x30x2.95. No sourced cell or camera claim.')
