#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary MFF2 fit test in exact free rectangles with original groups fixed."""
from pathlib import Path
import hashlib,json
from passive_packing import cut
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp'
p=OUT/'problem.json';a=OUT/'essential-anchor.json';d=json.loads(p.read_text());anchor=json.loads(a.read_text())
assert anchor['problem_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
es={v['ref']:v for v in d['entries']};free={s:[(2000,2000,45000,39000)] for s in ['F','B']}
for s in free:
 for e in d['exclusions']:free[s]=cut(free[s],e)
for row in d['fixed']:free[row['side']]=cut(free[row['side']],row['rect'])
for row in anchor['placements']:
 o=es[row['ref']]['options'][row['option']]
 for z in o['members']+o['shadows']:
  r=z['rect'];free[z['side']]=cut(free[z['side']],[r[0]+row['x'],r[1]+row['y'],r[2]+row['x'],r[3]+row['y']])
fits=[]
for side,rs in free.items():
 for r in rs:
  for i,o in enumerate(es['U604']['options']):
   if o['side']==side and o['w']<=r[2]-r[0] and o['h']<=r[3]-r[1]:fits.append(dict(side=side,rect=r,option=i))
report=dict(scope='Exact axis-aligned free-rectangle screen with original54 mandatory positions fixed; excludes two required SIM caps, so only a necessary local test',U604_body_candidates=fits,fits_count=len(fits),original_anchors_cannot_fit_U604=(len(fits)==0),not_global_impossibility=True,problem_sha256=anchor['problem_sha256'],anchor_sha256=hashlib.sha256(a.read_bytes()).hexdigest())
(OUT/'anchor-free-space-screen.json').write_text(json.dumps(report,indent=2)+'\n');print(len(fits),'U604 body options fit original anchored free space')
