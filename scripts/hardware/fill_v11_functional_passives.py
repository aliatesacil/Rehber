#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Fill remaining R/C around a verified mandatory solution, retaining all rules."""
from pathlib import Path
from review_folder import select_review_folder
import argparse,hashlib,json,time
from passive_packing import cut,pack_pool
from functional_placement import check_functional_solution
ap=argparse.ArgumentParser();ap.add_argument('--base',default='solution-grid100-free.json');ap.add_argument('--review-folder');args=ap.parse_args();assert Path(args.base).name==args.base
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/clock-gnss-placement/whole-board-cp'
OUT=select_review_folder(ROOT,OUT.parent,args.review_folder)/'whole-board-cp'
problem=OUT/'problem.json';d=json.loads(problem.read_text());r=json.loads((OUT/args.base).read_text());es={e['ref']:e for e in d['entries']}
assert r['problem_sha256']==hashlib.sha256(problem.read_bytes()).hexdigest()
assert r['status'] in ('FEASIBLE','OPTIMAL')
chosen={a['ref']:a for a in r['placements']}
assert all(e['ref'] in chosen for e in d['entries'] if e['mandatory'])
check_functional_solution(d,r)
obstacles=list(d['fixed'])
for c in r['placements']:
 o=es[c['ref']]['options'][c['option']]
 for m in o['members']+o['shadows']:
  obstacles.append(dict(side=m['side'],rect=[m['rect'][0]+c['x'],m['rect'][1]+c['y'],m['rect'][2]+c['x'],m['rect'][3]+c['y']]))
items=[]
for e in d['entries']:
 if e['ref'] in chosen:continue
 assert not e['mandatory'] and e['ref'].startswith(('R','C')) and not e.get('region')
 assert all(len(o['members'])==1 and not o['shadows'] for o in e['options'])
 o=e['options'][0];items.append(dict(ref=e['ref'],w=o['w'],h=o['h'],kind='unchanged native courtyard'))
base=[(2000,2000,45000,39000)]
for z in d['exclusions']:base=cut(base,z)
started=time.monotonic();best=None
for seed in range(6):
 placed,missing=pack_pool(items,base,obstacles,[],seed)
 if best is None or len(placed)>len(best[1]):best=seed,placed,missing
seed,placed,missing=best;combined=list(r['placements'])
for c in placed:
 x,y,x2,y2=c['rect'];options=es[c['ref']]['options']
 indexes=[i for i,o in enumerate(options) if (o['side'],o['w'],o['h'])==(c['side'],x2-x,y2-y)]
 assert indexes,c
 combined.append(dict(ref=c['ref'],x=x,y=y,option=indexes[0]))
result=dict(solver='passive_packing.pack_pool six modes after mandatory CP solution',status='FEASIBLE',
            essential_only=False,problem_sha256=r['problem_sha256'],base_solution=args.base,
            base_solution_sha256=hashlib.sha256((OUT/args.base).read_bytes()).hexdigest(),seed=seed,
            placements=combined,unplaced=missing,placed_entries=len(combined),
            time_limit_seconds=0,elapsed_seconds=time.monotonic()-started,optimality_proven=False,full_fit_proven=False,applied=False)
check_functional_solution(d,result)
(OUT/'solution-filled.json').write_text(json.dumps(result,indent=2)+'\n')
print('Added',len(placed),'R/C;',len(missing),'R/C still outside; six modes, seed',seed)
