#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary single-member free-rectangle test for each proposed fixed pocket."""
from pathlib import Path
import hashlib,json
from passive_packing import cut
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp'
p=OUT/'problem.json';d=json.loads(p.read_text());es={a['ref']:a for a in d['entries']};digest=hashlib.sha256(p.read_bytes()).hexdigest();results=[]
for f in sorted(OUT.glob('pocket-*-anchor.json')):
 a=json.loads(f.read_text());assert a['problem_sha256']==digest
 free={s:[(2000,2000,45000,39000)] for s in ['F','B']}
 for side in free:
  for r in d['exclusions']:free[side]=cut(free[side],r)
 for z in d['fixed']:free[z['side']]=cut(free[z['side']],z['rect'])
 for v in a['placements']:
  o=es[v['ref']]['options'][v['option']]
  for m in o['members']+o['shadows']:
   r=m['rect'];free[m['side']]=cut(free[m['side']],[r[0]+v['x'],r[1]+v['y'],r[2]+v['x'],r[3]+v['y']])
 failures=[];tested=[]
 for ref in a['mandatory_released']:
  if not all(len(o['members'])==1 and o['members'][0]['rect']==[0,0,o['w'],o['h']] for o in es[ref]['options']):continue
  tested.append(ref)
  if not any(any(r[2]-r[0]>=o['w'] and r[3]-r[1]>=o['h'] for r in free[o['side']]) for o in es[ref]['options']):failures.append(ref)
 results.append(dict(anchor_file=f.name,anchor_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),single_rectangle_entries_checked=tested,cannot_fit_even_without_other_released_parts=failures,restricted_model_rejected=bool(failures)))
r=dict(scope='Exact free rectangles of fixed anchors; considers single full-rectangle members only. Skips nonrectangular groups and ignores constraints that only further restrict a fit. Passing is not proof of feasibility; failing rules out only these fixed anchors.',pockets=results,problem_sha256=digest,full_fit_proven=False)
(OUT/'pocket-necessary-check.json').write_text(json.dumps(r,indent=2)+'\n');print('Necessary screen:',[(v['anchor_file'],v['cannot_fit_even_without_other_released_parts']) for v in results])
