#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Brute-force small cases and exhaustive arrangement-cell coverage audit."""
from pathlib import Path
import hashlib,json,random
from placement_origins import allowed_origins,origin_bounds,clipped_obstacles
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bootstrap-shift-candidate/whole-board-cp'
def direct(d,e,o,x,y,bounds):
    a,b,c,t=origin_bounds(e,o,bounds)
    if not a<=x<=c or not b<=y<=t:return False
    for m in o['members']+o['shadows']:
        l,t,r,b=m['rect'];moved=(l+x,t+y,r+x,b+y)
        if any(overlaps(moved,q) for q in clipped_obstacles(d,m['side'],bounds)):return False
    return True
def contains(cells,x,y):return sum(a<=x<=c and b<=y<=d for a,b,c,d in cells)
rng=random.Random(47041985);cases=0
for _ in range(250):
    bounds=(0,0,12,12);w,h=rng.randint(1,8),rng.randint(1,8)
    parts=[]
    for i in range(rng.randint(1,4)):
        x,y=rng.randrange(w),rng.randrange(h)
        parts.append(dict(side=rng.choice(['F','B']),rect=[x,y,rng.randint(x+1,w),rng.randint(y+1,h)]))
    o=dict(w=w,h=h,members=parts,shadows=[]);e={}
    if rng.random()<.3:e['region']=[rng.randrange(4),rng.randrange(4),rng.randrange(8,13),rng.randrange(8,13)]
    d=dict(exclusions=[],fixed=[])
    for i in range(rng.randrange(8)):
        x,y=rng.randrange(-3,13),rng.randrange(-3,13)
        d['fixed'].append(dict(side=rng.choice(['F','B']),rect=[x,y,x+rng.randint(1,7),y+rng.randint(1,7)]))
    cells=allowed_origins(d,e,o,bounds)
    for x in range(-1,14):
        for y in range(-1,14):assert contains(cells,x,y)==int(direct(d,e,o,x,y,bounds))
    cases+=1
d=json.loads((O/'problem.json').read_text());count=points=total=0;impossible=[]
for e in d['entries']:
    for index,o in enumerate(e['options']):
        bounds=(2000,2000,45000,39000);a,b,c,t=origin_bounds(e,o,bounds)
        cells=allowed_origins(d,e,o);total+=len(cells);count+=1
        if not cells:impossible.append(dict(ref=e['ref'],option=index))
        if a>c or b>t:assert not cells;continue
        # Independent transition coordinates from strict overlap inequalities.
        # The truth value is constant between these consecutive integer cuts.
        xs={a,c+1};ys={b,t+1}
        for m in o['members']+o['shadows']:
            l,top,r,bottom=m['rect']
            for x,y,z,w in clipped_obstacles(d,m['side']):
                xs.update(q for q in [x-r+1,z-l] if a<=q<=c+1)
                ys.update(q for q in [y-bottom+1,w-top] if b<=q<=t+1)
        for l,top,r,bottom in cells:
            xs.update([l,r+1]);ys.update([top,bottom+1])
        for x in sorted(xs)[:-1]:
            for y in sorted(ys)[:-1]:
                assert contains(cells,x,y)==int(direct(d,e,o,x,y,bounds)),(e['ref'],index,x,y)
                points+=1
report=dict(passed=True,scope='Exact integer-origin equivalence to fixed-obstacle constraints only; dynamic collisions remain solver constraints',random_exhaustive_cases=cases,native_options=count,arrangement_cells_checked=points,allowed_origin_cells=total,impossible_fixed_options=impossible,full_fit_proven=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'problem.json',Path(__file__),R/'scripts/common/placement_origins.py',R/'scripts/common/solve_v11_power_groups.py']})
(O/'origin-cells-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Origin cells exact equivalence PASS:',cases,'random cases;',count,'native options;',points,'arrangement cells;',total,'origin cells;',len(impossible),'impossible fixed options.')
