#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent exact coordinate-cell proof of equivalent reservation unions."""
from pathlib import Path
import hashlib,json,random
from placement_rectangles import consolidate,reservations
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/audio-wlp-candidate/whole-board-cp'
def same(before,after):
 xs=sorted({v for r in before+after for v in (r[0],r[2])});ys=sorted({v for r in before+after for v in (r[1],r[3])})
 for x,x2 in zip(xs,xs[1:]):
  for y,y2 in zip(ys,ys[1:]):
   a=sum(l<=x and x2<=r and t<=y and y2<=b for l,t,r,b in before)
   z=sum(l<=x and x2<=r and t<=y and y2<=b for l,t,r,b in after)
   assert a==z,(before,after,(x,y,x2,y2),a,z)
 # Coverage multiplicities are preserved, including intentionally infeasible
 # overlapping inputs. This also proves that holes have not been filled.
cases=[[],[(0,0,1,1)],[(0,0,1,1),(1,0,2,1)],[(0,0,1,1),(0,1,1,2)],[(0,0,2,2),(1,1,3,3)],[(0,0,1,3),(1,0,2,1),(1,2,2,3)],[(0,0,1,1),(1,1,2,2)], [(-5,-7,-1,0),(-1,-7,4,0)]]
rng=random.Random(47041)
for _ in range(400):
 cells=[]
 for x in range(7):
  for y in range(7):
   if rng.random()<.5:cells.append((x*13-39,y*17-51,(x+1)*13-39,(y+1)*17-51))
 rng.shuffle(cells);cases.append(cells)
for before in cases:same(before,consolidate(before))
d=json.loads((O/'problem.json').read_text());before_count=after_count=option_count=0;changed=[]
for entry in d['entries']:
 for i,option in enumerate(entry['options']):
  before=reservations(option);after=reservations(option,True)
  for side in ['F','B']:same([v['rect'] for v in before if v['side']==side],[v['rect'] for v in after if v['side']==side])
  before_count+=len(before);after_count+=len(after);option_count+=1
  if len(after)!=len(before):changed.append(dict(ref=entry['ref'],option=i,before=len(before),after=len(after)))
files=[O/'problem.json',R/'scripts/common/placement_rectangles.py',R/'scripts/common/solve_v11_power_groups.py',Path(__file__)]
r=dict(passed=True,scope='Exact coverage multiplicity on every coordinate cell, including holes and overlapping-option infeasibility; physical geometry unchanged',unit_and_random_cases=len(cases),native_model_options=option_count,rectangles_before=before_count,rectangles_after=after_count,changed=changed,full_fit_proven=False,sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(O/'reservation-union-check.json').write_text(json.dumps(r,indent=2)+'\n');print('Exact reservation equivalence PASS:',len(cases),'cases,',option_count,'options;',before_count,'->',after_count,'rectangles')
