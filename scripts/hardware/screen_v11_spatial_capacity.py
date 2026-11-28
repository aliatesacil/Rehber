#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary strip-capacity relaxation; never sufficient for a PCB placement.

For each fixed-feasible origin cell, calculate the minimum reservation area in
each strip. Different minima may use different positions, so this deliberately
underestimates occupancy. An infeasible relaxation disproves the current model;
a feasible relaxation proves no physical or complete-placement property.
"""
from pathlib import Path
import hashlib,json,time
from ortools.sat.python import cp_model
from placement_origins import allowed_origins,clipped_obstacles
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bootstrap-shift-candidate/whole-board-cp'
d=json.loads((O/'problem.json').read_text())
def union_area(rs):
    xs=sorted({v for r in rs for v in (r[0],r[2])});area=0
    for x,z in zip(xs,xs[1:]):
        spans=sorted((y,t) for l,y,r,t in rs if l<z and r>x);end=None;height=0
        for y,t in spans:
            height+=t-y if end is None else max(0,t-max(y,end))
            end=t if end is None else max(end,t)
        area+=(z-x)*height
    return area
def intersect(a,b):
    q=(max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3]))
    return q if q[0]<q[2] and q[1]<q[3] else None
cuts=[]
for side in ['F','B']:
    obstacles=clipped_obstacles(d,side)
    for axis,edges in [(0,[2000,23000,28000,34508,39000,45000]),(1,[2000,11000,21125,26175,31000,39000])]:
        for i,lo in enumerate(edges[:-1]):
            for hi in edges[i+1:]:
                window=(lo,2000,hi,39000) if axis==0 else (2000,lo,45000,hi)
                capacity=(window[2]-window[0])*(window[3]-window[1])-union_area([q for v in obstacles if (q:=intersect(v,window))])
                if capacity>0:cuts.append(dict(side=side,axis=axis,lo=lo,hi=hi,capacity_um2=capacity))

def minimum(o,cell,cut):
    axis=cut['axis'];lo,hi=cut['lo'],cut['hi'];start,end=cell[axis],cell[axis+2]
    members=[v['rect'] for v in o['members']+o['shadows'] if v['side']==cut['side']]
    points={start,end}
    for r in members:
        points.update(v for edge in [lo,hi] for v in [edge-r[axis],edge-r[axis+2]] if start<=v<=end)
    # Area is continuous piecewise linear in this single origin coordinate;
    # these are all slope changes, so its minimum occurs at a listed point.
    def value(q):
        return sum(max(0,min(hi,q+r[axis+2])-max(lo,q+r[axis]))*(r[3-axis]-r[1-axis]) for r in members)
    return min(value(q) for q in points)

model=cp_model.CpModel();terms=[[] for _ in cuts];groups=[];total=0
for e in d['entries']:
    vectors={}
    for i,o in enumerate(e['options']):
        assert all(0<=r['rect'][0]<r['rect'][2]<=o['w'] and 0<=r['rect'][1]<r['rect'][3]<=o['h'] for r in o['members']+o['shadows'])
        for cell in allowed_origins(d,e,o):
            vector=tuple(minimum(o,cell,c) for c in cuts)
            vectors.setdefault(vector,[]).append(dict(option=i,origin_cell=cell))
    choices=[]
    for index,(vector,poses) in enumerate(vectors.items()):
        v=model.new_bool_var(e['ref']+'c'+str(index));choices.append(v)
        for j,n in enumerate(vector):
            if n:terms[j].append(n*v)
    model.add_exactly_one(choices);total+=len(choices)
    groups.append(dict(ref=e['ref'],vectors=len(choices)))
for cut,terms_for_cut in zip(cuts,terms):model.add(sum(terms_for_cut)<=cut['capacity_um2'])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=60;solver.parameters.num_search_workers=4;solver.parameters.random_seed=47
start=time.monotonic();status=solver.solve(model)
report=dict(scope='Necessary area lower bounds for every component; strip minima may use different positions. FEASIBLE/OPTIMAL is not full fit.',status=solver.status_name(status),entries=len(groups),cuts=cuts,choice_vectors=total,groups=groups,elapsed_seconds=time.monotonic()-start,full_fit_proven=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'problem.json',R/'scripts/common/placement_origins.py',Path(__file__)]})
(O/'spatial-capacity-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print('Necessary spatial capacity:',report['status'],len(cuts),'cuts,',total,'choice vectors;',report['elapsed_seconds'],'seconds. NOT a placement.')
