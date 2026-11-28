#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent grid enumeration for strip lower bounds and fixed-area unions."""
from pathlib import Path
import hashlib,json,random
from placement_capacity import union_area,minimum
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bootstrap-shift-candidate/whole-board-cp'
rng=random.Random(985);tests=0
for _ in range(400):
    rects=[]
    for i in range(rng.randrange(1,6)):
        a,b=rng.randrange(-3,8),rng.randrange(-3,8)
        rects.append([a,b,a+rng.randrange(1,6),b+rng.randrange(1,6)])
    exact=sum(any(a<=x<c and b<=y<d for a,b,c,d in rects) for x in range(-4,14) for y in range(-4,14))
    assert union_area(rects)==exact
    cell=[rng.randrange(-3,1),rng.randrange(-3,1),rng.randrange(1,8),rng.randrange(1,8)]
    opt={'members':[{'side':'F','rect':r} for r in rects],'shadows':[]}
    for axis in [0,1]:
        cut={'axis':axis,'lo':0,'hi':7,'side':'F'}
        got=minimum(opt,cell,cut);values=[]
        for x in range(cell[0],cell[2]+1):
            for y in range(cell[1],cell[3]+1):
                value=0
                for a,b,c,d in rects:
                    if axis==0:value+=sum(0<=xx<7 for xx in range(a+x,c+x))*(d-b)
                    else:value+=sum(0<=yy<7 for yy in range(b+y,d+y))*(c-a)
                values.append(value)
        assert got==min(values),(axis,got,min(values))
        assert minimum(opt,cell,dict(cut,side='B'))==0
        tests+=1
report=dict(passed=True,union_cases=400,strip_minimum_cases=tests,scope='Exhaustive integer-grid comparison; lower bound exact per strip/cell, different strips may minimize at different positions',full_fit_proven=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),R/'scripts/common/placement_capacity.py',R/'scripts/common/solve_v11_power_groups.py']})
(O/'spatial-capacity-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Independent geometry PASS:400union/800strip minimum cases; empty opposite face checked.')
