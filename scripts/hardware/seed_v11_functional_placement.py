#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Construct a checked seven-part clock/GNSS anchor, not a full-board solution."""
from pathlib import Path
import argparse,hashlib,json
from functional_placement import check_functional_solution
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--clock-dx-um',type=int,default=0);ap.add_argument('--clock-dy-um',type=int,default=0);ap.add_argument('--prefix',default='');args=ap.parse_args()
assert not any(c in args.prefix for c in '/\\.')
OUT=ROOT/'hardware/v10/research/clock-gnss-placement/whole-board-cp'
path=OUT/'problem.json';d=json.loads(path.read_text());entries={a['ref']:a for a in d['entries']}
anchors=[dict(ref=ref,x=x,y=y,option=o) for ref,x,y,o in [
 ('U201',30000,10300,0),('Y201',33300,4000,3),('L202',35500,8300,2),
 ('C212',36854,4540,2),('C213',31426,6740,2),
 ('C302',40263,31425,3),('C303',42925,26793,3)]]
for c in anchors:
 if c['ref'] not in ('C302','C303'):c['x']+=args.clock_dx_um;c['y']+=args.clock_dy_um
def boxes(c):
 o=entries[c['ref']]['options'][c['option']]
 return [dict(ref=m['ref'],side=m['side'],rect=[m['rect'][0]+c['x'],m['rect'][1]+c['y'],m['rect'][2]+c['x'],m['rect'][3]+c['y']]) for m in o['members']+o['shadows']]
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
occupied=list(d['fixed'])
for c in anchors:
 for a in boxes(c):
  x,y,x2,y2=a['rect'];assert 2000<=x<x2<=45000 and 2000<=y<y2<=39000
  assert not any(overlap(a['rect'],z) for z in d['exclusions'])
  assert not any(a['side']==b['side'] and overlap(a['rect'],b['rect']) for b in occupied),a
  occupied.append(a)
r=dict(problem_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),placements=anchors,scope='Seven-part placement anchor; remaining full circuit unsolved',full_fit_proven=False)
r['pair_checks']=check_functional_solution(d,r)
(OUT/(args.prefix+'functional-anchor.json')).write_text(json.dumps(r,indent=2)+'\n')
old=json.loads((OUT/'initial-hint.json').read_text());chosen=list(anchors);anchored={c['ref'] for c in anchors}
for c in old['placements']:
 if c['ref'] in anchored or not entries[c['ref']]['mandatory']:continue
 bb=boxes(c)
 if any(a['side']==b['side'] and overlap(a['rect'],b['rect']) for a in bb for b in occupied):continue
 chosen.append(c);occupied.extend(bb)
known={c['ref'] for c in chosen}
hint=dict(problem_sha256=r['problem_sha256'],placements=chosen,unplaced=sorted(set(entries)-known),
          scope='Collision-free partial hint; missing mandatory entries remain to be solved',
          missing_mandatory=sorted(ref for ref,a in entries.items() if a['mandatory'] and ref not in known),full_fit_proven=False)
(OUT/(args.prefix+'anchor-hint.json')).write_text(json.dumps(hint,indent=2)+'\n')
print('7 anchor parts/7 pairs verified;',len(chosen),'mandatory entries hinted; missing',hint['missing_mandatory'])
