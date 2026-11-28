#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exhaustive small shapes plus all production-model options prove exact unions."""
from pathlib import Path
import hashlib,json
from placement_union_intervals import coalesce,union_entry
from placement_fixed_union import disjoint_union
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
def cover(rs,x,y):return any(a<=x<c and b<=y<d for a,b,c,d in rs)
for mask in range(512):
 rs=[(i%3,i//3,i%3+1,i//3+1) for i in range(9) if mask&(1<<i)]
 new=coalesce(rs,(0,0,3,3))
 assert all(cover(rs,x+.5,y+.5)==cover(new,x+.5,y+.5) for x in range(3) for y in range(3))
 assert sum((c-a)*(d-b) for a,b,c,d in new)==len(rs)
source=B/'nrf9151-compact-complete/ground-group-problem.json';m=read(source);rows=[]
for e in m['entries']:
 n=union_entry(e)
 for i,(o,u) in enumerate(zip(e['options'],n['options'])):
  for side in ['F','B']:
   old=[v['rect'] for v in o['members']+o['shadows'] if v['side']==side];new=[v['rect'] for v in u['members'] if v['side']==side]
   xs=sorted({x for r in old+new for x in [r[0],r[2]]});ys=sorted({y for r in old+new for y in [r[1],r[3]]})
   assert all(cover(old,(x+z)/2,(y+t)/2)==cover(new,(x+z)/2,(y+t)/2) for x,z in zip(xs,xs[1:]) for y,t in zip(ys,ys[1:]))
  rows.append(dict(ref=e['ref'],option=i,original_rectangles=len(o['members']+o['shadows']),union_rectangles=len(u['members']),same_covered_area_by_boundary_cell=True))
files=[Path(__file__),source,R/'scripts/common/placement_union_intervals.py',R/'scripts/common/placement_fixed_union.py',R/'scripts/common/placement_intervals.py']
(O/'union-check.json').write_text(json.dumps(dict(status='EXACT_UNION_ENCODING_PASS',exhaustive_small_shapes=512,model_options=len(rows),options=rows,
 old_option_rectangles=sum(x['original_rectangles'] for x in rows),new_option_rectangles=sum(x['union_rectangles'] for x in rows),
 unchanged_physical_model=True,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n')
print('Exact union PASS:512 shapes/',len(rows),'native model options; rectangles',sum(x['original_rectangles'] for x in rows),'->',sum(x['union_rectangles'] for x in rows))
