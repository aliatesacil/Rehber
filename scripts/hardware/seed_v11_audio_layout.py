#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Explicit sparse layout scaffold for a restricted repair, never a full solution."""
from pathlib import Path
import argparse,copy,hashlib,json
from placement_rectangles import overlaps
ap=argparse.ArgumentParser();ap.add_argument('--candidate',choices=['audio-wlp-candidate','bootstrap-shift-candidate'],default='bootstrap-shift-candidate');args=ap.parse_args()
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research'/args.candidate/'whole-board-cp';d=json.loads((O/'problem.json').read_text());es={e['ref']:e for e in d['entries']};old=json.loads((O/'initial-hint.json').read_text());prior={v['ref']:v for v in old['placements']}
def boxes(v):
 o=es[v['ref']]['options'][v['option']]
 return [dict(ref=v['ref'],side=m['side'],rect=[m['rect'][0]+v['x'],m['rect'][1]+v['y'],m['rect'][2]+v['x'],m['rect'][3]+v['y']]) for m in o['members']+o['shadows']]
def errors(values):
 occupied=list(d['fixed']);bad=[]
 for v in values:
  e=es[v['ref']];o=e['options'][v['option']];x,y=v['x'],v['y']
  if not (2000<=x and 2000<=y and x+o['w']<=45000 and y+o['h']<=39000):bad.append((v['ref'],'bounds'))
  if e.get('region'):
   a,b,c,z=e['region']
   if not(a<=x and b<=y and x+o['w']<=c and y+o['h']<=z):bad.append((v['ref'],'region'))
  for q in boxes(v):
   if any(overlaps(q['rect'],r) for r in d['exclusions']):bad.append((v['ref'],'outline'))
   for z in occupied:
    if q['side']==z['side'] and overlaps(q['rect'],z['rect']):bad.append((v['ref'],z['ref']))
   occupied.append(q)
 return bad
anchors=[copy.deepcopy(prior[r]) for r in ['U1','U2','C302','C303']]
anchors += [dict(ref=r,x=x,y=y,option=o) for r,x,y,o in [('U604',35000,21150,0),('U501',18800,31000,1),('U708',18800,36100,0)]]
assert not errors(anchors),errors(anchors)
# Preserve collision-free old mandatory groups only as soft hints. They are
# not anchors and may move. This intentionally omits all independent passives.
kept=list(anchors);rejected=[]
for ref,v in prior.items():
 if ref in {a['ref'] for a in anchors} or not es[ref]['mandatory']:continue
 bad=errors(kept+[v])
 if bad:rejected.append(dict(ref=ref,conflicts=bad))
 else:kept.append(copy.deepcopy(v))
r=dict(problem_sha256=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest(),placements=anchors,scope='Seven explicitly fixed groups chosen for one restricted repair. Does not prove remaining full circuit can fit.',full_fit_proven=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'problem.json',O/'initial-hint.json',Path(__file__)]})
(O/'audio-layout-anchor.json').write_text(json.dumps(r,indent=2)+'\n')
hint=dict(problem_sha256=r['problem_sha256'],placements=kept,unplaced=sorted(set(es)-{v['ref'] for v in kept}),scope='Collision-free partial mandatory hint; functional proximity for omitted/moved parts still requires solving',missing_mandatory=sorted(e['ref'] for e in d['entries'] if e['mandatory'] and e['ref'] not in {v['ref'] for v in kept}),full_fit_proven=False,rejected_old_hints=rejected)
(O/'audio-layout-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('Sparse scaffold:',len(anchors),'fixed groups,',len(kept),'collision-free mandatory hints;missing',hint['missing_mandatory'])
