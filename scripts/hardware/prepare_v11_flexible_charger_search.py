#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Seed/export every required group and passive with exact fixed-feasible cells."""
from pathlib import Path
import copy,hashlib,json,argparse
from placement_origins import allowed_origins
from placement_rectangles import overlaps
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
d=json.loads((O/'problem.json').read_text());es=d['entries'];refs=[e['ref'] for e in es];ids={r:i for i,r in enumerate(refs)}
ap=argparse.ArgumentParser();ap.add_argument('--hint',default='initial-hint.json');args=ap.parse_args();assert Path(args.hint).name==args.hint
hint=json.loads((O/args.hint).read_text());assert hint['problem_sha256']==hashlib.sha256((O/'problem.json').read_bytes()).hexdigest()
poses={v['ref']:v.copy() for v in hint['placements']};check_functional_solution(d,hint)
assert not d['functional_gaps']
byref={e['ref']:e for e in es}
def boxes(e,v):
 o=e['options'][v['option']];x,y=v['x'],v['y']
 return [dict(ref=r['ref'],side=r['side'],rect=[r['rect'][0]+x,r['rect'][1]+y,r['rect'][2]+x,r['rect'][3]+y]) for r in o['members']+o['shadows']]
occupied=[b for ref,v in poses.items() for b in boxes(byref[ref],v)]
seed_log=[]
# Large passives first, exact small free cells first. If none exists, explicitly
# retain the required part in a least-overlap sampled position, never omit it.
for e in sorted([e for e in es if e['ref'] not in poses],key=lambda e:-min(o['w']*o['h'] for o in e['options'])):
 local=copy.deepcopy(d);local['fixed']=d['fixed']+occupied;candidates=[]
 for i,o in enumerate(e['options']):
  for l,t,r,b in allowed_origins(local,e,o):candidates.append(((r-l+1)*(b-t+1),t,l,i))
 fallback=False
 if candidates:
  _,y,x,i=min(candidates)
 else:
  fallback=True;candidates=[]
  for i,o in enumerate(e['options']):
   for l,t,r,b in allowed_origins(d,e,o):
    for x,y in [(l,t),(l,b),(r,t),(r,b),((l+r)//2,(t+b)//2)]:
     cost=0
     for v in boxes(e,dict(option=i,x=x,y=y)):
      for other in occupied:
       if v['side']==other['side'] and overlaps(v['rect'],other['rect']):
        a,c=v['rect'],other['rect'];dx=min(a[2],c[2])-max(a[0],c[0]);dy=min(a[3],c[3])-max(a[1],c[1]);cost+=dx*dy/1e6+min(dx,dy)/20000
     candidates.append((cost,y,x,i))
  assert candidates,e['ref'];_,y,x,i=min(candidates)
 v=dict(ref=e['ref'],option=i,x=x,y=y);poses[e['ref']]=v;occupied.extend(boxes(e,v));seed_log.append(dict(v,sampled_overlap_fallback=fallback))
assert set(poses)==set(refs) and len(refs)==183
check_functional_solution(d,dict(placements=list(poses.values())))
def rotated_rect(rect,w,h,turns):
 a,b,c,z=rect
 for _ in range(turns):a,b,c,z,w,h=b,w-c,z,w-a,h,w
 return [a,b,c,z]
def rotation_maps(entry,index):
 o=entry['options'][index];result=[];points=[v for v in d['functional_points'].values() if v.get('entry')==entry['ref']]
 for turn in [1,2,3]:
  w,h=(o['h'],o['w']) if turn%2 else (o['w'],o['h'])
  boxes0=sorted((m['ref'],m['side'],*rotated_rect(m['rect'],o['w'],o['h'],turn)) for m in o['members']+o['shadows']);matches=[]
  for j,v in enumerate(entry['options']):
   if (v['w'],v['h'])!=(w,h) or v['side']!=o['side']:continue
   if boxes0!=sorted((m['ref'],m['side'],*m['rect']) for m in v['members']+v['shadows']):continue
   valid=True
   for point in points:
    a,b=point['options'][index],point['options'][j];x,y=a['offset_um'];ww,hh=o['w'],o['h']
    for _ in range(turn):x,y,ww,hh=y,ww-x,hh,ww
    if [x,y]!=b['offset_um'] or a['side']!=b['side']:valid=False
   if valid:matches.append(j)
  result.append(matches[0] if matches else -1)
 return result
out=[str(len(es))];rotation_checks=[]
for e in es:
 out.append(str(len(e['options'])))
 for index,o in enumerate(e['options']):
  maps=rotation_maps(e,index);rotation_checks.append(dict(ref=e['ref'],option=index,maps=maps));rs=o['members']+o['shadows'];cells=allowed_origins(d,e,o)
  out.append(' '.join(map(str,[len(rs),len(cells),o['w'],o['h'],*maps])))
  out.extend(' '.join(map(str,[int(v['side']=='B'),*v['rect']])) for v in rs);out.extend(' '.join(map(str,v)) for v in cells)
 v=poses[e['ref']];out.append(f"{v['option']} {v['x']} {v['y']}")
points=d['functional_points'];names=list(points);out.append(str(len(names)))
for point in points.values():
 if 'fixed_um' in point:out.extend(['-1 1',' '.join(map(str,[*point['fixed_um'],point['side']]))])
 else:
  out.append(f"{ids[point['entry']]} {len(point['options'])}");out.extend(' '.join(map(str,[*v['offset_um'],v['side']])) for v in point['options'])
out.append(str(len(d['functional_pairs'])))
for pair in d['functional_pairs']:out.append(f"{names.index(pair['from'])} {names.index(pair['to'])} {pair['max_L1_um']-2}")
out.append(str(len(d['hard_nonoverlap_pairs'])))
for a,b in d['hard_nonoverlap_pairs']:out.append(f'{ids[a]} {ids[b]}')
(O/'full-input.txt').write_text('\n'.join(out)+'\n')
(O/'full-seed.json').write_text(json.dumps(dict(problem_sha256=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest(),placements=list(poses.values()),status='UNVALIDATED_HINT',unplaced=[],full_fit_proven=False,applied=False,passive_seeding=seed_log),indent=2)+'\n')
(O/'full-manifest.json').write_text(json.dumps(dict(refs=refs,scope='All183requiredentries including128independentR/C; no omissions',collision_count_penalty=.25,problem_sha256=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest(),source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),O/args.hint,R/'scripts/common/anneal_v11_hard_clusters.cpp',R/'scripts/common/placement_origins.py',O/'full-input.txt']}),indent=2)+'\n')
(O/'full-rotation-maps.json').write_text(json.dumps(dict(checks=rotation_checks,scope='Exact original member/shadow rectangles and model functional pad offsets; no tolerance relaxation'),indent=2)+'\n')
print('Exported all',len(es),'required entries;',sum(v['sampled_overlap_fallback'] for v in seed_log),'passive seeds require overlap repair')
