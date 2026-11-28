#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Try free-rectangle repair of a partial seed; never discard required parts."""
from pathlib import Path
import argparse,json,random
from passive_packing import cut,contains,overlap
from functional_placement import check_functional_solution
ap=argparse.ArgumentParser();ap.add_argument('--hint',default='lower-anchor-hint.json');ap.add_argument('--trials',type=int,default=20);ap.add_argument('--output',default='repaired-functional-hint.json');args=ap.parse_args()
assert Path(args.hint).name==args.hint and Path(args.output).name==args.output and 1<=args.trials<=1000
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/clock-gnss-placement/whole-board-cp'
d=json.loads((OUT/'problem.json').read_text());initial=json.loads((OUT/args.hint).read_text());es={e['ref']:e for e in d['entries']}
def boxes(c):
 o=es[c['ref']]['options'][c['option']]
 return [dict(side=m['side'],rect=[m['rect'][0]+c['x'],m['rect'][1]+c['y'],m['rect'][2]+c['x'],m['rect'][3]+c['y']]) for m in o['members']+o['shadows']]
best=None
for seed in range(args.trials):
 rng=random.Random(seed);chosen=list(initial['placements']);known={p['ref'] for p in chosen};occupied=list(d['fixed'])
 for c in chosen:occupied.extend(boxes(c))
 free={s:[(2000,2000,45000,39000)] for s in ['F','B']}
 for s in free:
  for r in d['exclusions']+[a['rect'] for a in occupied if a['side']==s]:free[s]=cut(free[s],r)
 missing=[r for r in es if es[r]['mandatory'] and r not in known]
 if seed%3==2:rng.shuffle(missing)
 elif seed%3==1:missing.sort(key=lambda r:(es[r].get('region') is None,len(es[r]['options']),-es[r]['options'][0]['w']*es[r]['options'][0]['h']))
 else:missing.sort(key=lambda r:-es[r]['options'][0]['w']*es[r]['options'][0]['h'])
 for ref in missing:
  candidates=[]
  for i,o in enumerate(es[ref]['options']):
   for f in free[o['side']]:
    if f[2]-f[0]<o['w'] or f[3]-f[1]<o['h']:continue
    for x in [f[0],f[2]-o['w']]:
     for y in [f[1],f[3]-o['h']]:
      c=dict(ref=ref,x=x,y=y,option=i);bb=boxes(c)
      if any(any(a['side']==b['side'] and overlap(a['rect'],b['rect']) for b in occupied) or any(overlap(a['rect'],z) for z in d['exclusions']) or not contains((2000,2000,45000,39000),a['rect']) for a in bb):continue
      if es[ref].get('region') and not contains(es[ref]['region'],[x,y,x+o['w'],y+o['h']]):continue
      score=rng.random() if seed else (f[2]-f[0])*(f[3]-f[1])-o['w']*o['h']
      candidates.append((score,c,bb))
  if not candidates:continue
  _,c,bb=min(candidates,key=lambda c:c[0]);chosen.append(c);known.add(ref);occupied.extend(bb)
  for a in bb:free[a['side']]=cut(free[a['side']],a['rect'])
 remaining=sorted(r for r in es if es[r]['mandatory'] and r not in known)
 if best is None or len(remaining)<len(best['missing_mandatory']):
  best=dict(problem_sha256=initial['problem_sha256'],placements=chosen,unplaced=sorted(set(es)-known),missing_mandatory=remaining,
            seed=seed,scope='Free-rectangle seed repair; no electrical/native/routing qualification',full_fit_proven=False)
  check_functional_solution(d,best)
  print('seed',seed,'missing mandatory',remaining,flush=True)
 if not remaining:break
best.update(trials_requested=args.trials,trials_run=seed+1,input_hint=args.hint)
(OUT/args.output).write_text(json.dumps(best,indent=2)+'\n')
