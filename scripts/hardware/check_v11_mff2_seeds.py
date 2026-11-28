#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check partial fixed seeds without claiming the missing groups can be restored."""
from pathlib import Path
import hashlib,json
from passive_packing import overlap,contains
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp'
p=OUT/'problem.json';d=json.loads(p.read_text());digest=hashlib.sha256(p.read_bytes()).hexdigest();es={a['ref']:a for a in d['entries']};rows=[]
for f in sorted(list(OUT.glob('pocket-*-anchor.json'))+list(OUT.glob('rehome-*-anchor.json'))):
 r=json.loads(f.read_text());assert r['problem_sha256']==digest
 chosen={v['ref']:v for v in r['placements']};assert len(chosen)==len(r['placements']);boxes=list(d['fixed'])
 for v in r['placements']:
  a=es[v['ref']];o=a['options'][v['option']];assert contains([2000,2000,45000,39000],[v['x'],v['y'],v['x']+o['w'],v['y']+o['h']])
  if a.get('region'):assert contains(a['region'],[v['x'],v['y'],v['x']+o['w'],v['y']+o['h']])
  for z in o['members']+o['shadows']:
   box=dict(side=z['side'],ref=z['ref'],rect=[z['rect'][0]+v['x'],z['rect'][1]+v['y'],z['rect'][2]+v['x'],z['rect'][3]+v['y']])
   assert contains([2000,2000,45000,39000],box['rect']) and not any(overlap(box['rect'],e) for e in d['exclusions']);boxes.append(box)
 for i,a in enumerate(boxes):
  for z in boxes[i+1:]:assert a['side']!=z['side'] or not overlap(a['rect'],z['rect']),(f.name,a['ref'],z['ref'])
 def point(name):
  a=d['functional_points'][name]
  if 'fixed_um' in a:return (*a['fixed_um'],a['side'])
  v=chosen.get(a['entry'])
  if v is None:return None
  o=a['options'][v['option']];return (v['x']+o['offset_um'][0],v['y']+o['offset_um'][1],o['side'])
 checked=0
 for rule in d['functional_pairs']:
  a,z=point(rule['from']),point(rule['to'])
  if a is None or z is None:continue
  assert a[2]==z[2] and abs(a[0]-z[0])+abs(a[1]-z[1])<=rule['max_L1_um']-2;(checked:=checked+1)
 rows.append(dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),anchors=len(chosen),missing_mandatory=sorted(k for k,a in es.items() if a['mandatory'] and k not in chosen),present_functional_pairs_checked=checked))
(OUT/'seed-check.json').write_text(json.dumps(dict(scope='Partial fixed seed boxes/regions/shadows and present functional pairs pass; missing mandatory entries still require placement',seeds=rows,problem_sha256=digest,full_fit_proven=False),indent=2)+'\n');print(len(rows),'partial seeds valid; does not mean missing mandatory groups fit')
