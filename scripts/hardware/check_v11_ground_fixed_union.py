#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare entire fixed-obstacle union by every boundary slab, for actual held cases."""
from pathlib import Path
import hashlib,json
from whole_placement_solver import rectangles
from placement_fixed_union import disjoint_union
from placement_union_intervals import coalesce
from edge_placement_constraints import BOUNDS
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
mf=B/'nrf9151-compact-complete/ground-group-problem.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json'
m=read(mf);seed={x['ref']:x for x in read(sf)['solution']};released={'C15','C16','C17','C201','C202','C903','C904','C908','C930','C931','C932','C933','J701','NRF_DEBUG','U1','U101','U2','U201','U3','U4','U910'}
def spans(rs,x,z):
 a=sorted((y,t) for l,y,r,t in rs if l<z and r>x);out=[]
 for y,t in a:
  if out and y<=out[-1][1]:out[-1][1]=max(out[-1][1],t)
  else:out.append([y,t])
 return out
rows=[]
for label,held in [('all183free',{}),('hold88',seed),('release21',{r:p for r,p in seed.items() if r not in released})]:
 fixed=m['fixed']+rectangles(m,held)
 for side in ['F','B']:
  rs=m['exclusions']+[v['rect'] for v in fixed if v['side']==side];old=disjoint_union(rs,BOUNDS);new=coalesce(rs,BOUNDS)
  xs=sorted({v for a in old+new for v in (a[0],a[2])})
  assert all(spans(old,x,z)==spans(new,x,z) for x,z in zip(xs,xs[1:]))
  area=lambda a:sum((r-l)*(t-y) for l,y,r,t in a);assert area(old)==area(new)
  rows.append(dict(case=label,face=side,old_rectangles=len(old),union_rectangles=len(new),
                   boundary_slabs_checked=len(xs)-1,exact_union_equal=True,area_mm2=area(new)/1e6))
files=[Path(__file__),mf,sf]+[R/'scripts'/_script_path(n) for n in ['placement_union_fixed.py','placement_union_intervals.py','placement_fixed_union.py','whole_placement_solver.py','edge_placement_constraints.py']]
(O/'fixed-union-check.json').write_text(json.dumps(dict(status='EXACT_FIXED_UNION_PASS',cases=rows,physical_reservations_unchanged=True,full_fit_proven=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n')
print('Fixed union PASS:',[(x['case'],x['face'],x['old_rectangles'],x['union_rectangles']) for x in rows])
