#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent exhaustive integer-grid audit of the diamond/cell intersection."""
from pathlib import Path
import ast,hashlib,json,math,random
R=Path(__file__).resolve().parents[2];source=R/'scripts/hardware/repair_v11_insertion.py'
tree=ast.parse(source.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='cell_point');ns={'math':math}
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(source),'exec'),ns)
r=random.Random(47041)
for i in range(10000):
    a,b=r.randint(-8,8),r.randint(-8,8);cell=(a,b,a+r.randint(0,10),b+r.randint(0,10))
    u,v=r.randint(-20,20),r.randint(-20,20);diamond=(u,u+r.randint(0,15),v,v+r.randint(0,15))
    p=ns['cell_point'](cell,diamond,(r.randint(-20,20),r.randint(-20,20)))
    feasible=[(x,y) for x in range(cell[0],cell[2]+1) for y in range(cell[1],cell[3]+1) if diamond[0]<=x+y<=diamond[1] and diamond[2]<=x-y<=diamond[3]]
    assert (p is None)==(not feasible),(cell,diamond,p,feasible)
    if p is not None:assert p in feasible
O=R/'hardware/v10/research/precision-probe-candidate/reports'
(O/'insertion-geometry-check.json').write_text(json.dumps(dict(passed=True,exhaustive_grid_cases=10000,scope='Diamond intersection only; not a full PCB placement proof',source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,Path(__file__)]}),indent=2)+'\n')
print('Diamond/cell feasibility:10000 exhaustive comparisons PASS')
