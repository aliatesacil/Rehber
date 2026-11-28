#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary area inequalities from complete origin cells; not a fit witness."""
from pathlib import Path
import hashlib,json,argparse,time
from ortools.sat.python import cp_model
from edge_placement_solver import rectangles
from edge_placement_constraints import allowed_origins,BOUNDS
from placement_fixed_union import disjoint_union
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/nrf9151-edge-placement';O=R/'hardware/v10/research/nrf9151-whole-placement'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--mode',choices=['mandatory','all'],default='all');a.add_argument('--freeze-radio',action='store_true');args=a.parse_args()
p=read(S/'fixture2mm/problem.json');radio=read(S/'reports/edge-fixture-33.json');frozen={v['ref']:v for v in radio['solution']} if args.freeze_radio else {};fixed=p['fixed']+rectangles(p,frozen);q=dict(p,fixed=fixed)
# Overlapping zones are independent necessary inequalities; their capacity is
# never added together. Every one includes exact union of fixed reservations.
zones=[('whole',list(BOUNDS))]
for x in [23000,28000,34000,39000]:zones += [('x-left-'+str(x),[2000,2000,x,39000]),('x-right-'+str(x),[x,2000,45000,39000])]
for y in [15000,22000,27000,31000,35000]:zones += [('y-top-'+str(y),[2000,2000,45000,y]),('y-bottom-'+str(y),[2000,y,45000,39000])]
def area(rs):return sum((c-a)*(d-b) for a,b,c,d in rs)
def intersection(r,z):return max(0,min(r[2],z[2])-max(r[0],z[0]))*max(0,min(r[3],z[3])-max(r[1],z[1]))
capacities={}
for side in ['F','B']:
 obstacles=p['exclusions']+[v['rect'] for v in fixed if v['side']==side]
 for name,z in zones:capacities[side,name]=intersection(z,z)-area(disjoint_union(obstacles,z))
model=cp_model.CpModel();sums={k:[] for k in capacities};records=[];empty=[]
for e in p['entries']:
 if e['ref'] in frozen or (args.mode=='mandatory' and not e['mandatory']):continue
 alternatives=[]
 for i,o in enumerate(e['options']):
  union={side:disjoint_union([m['rect'] for m in o['members']+o['shadows'] if m['side']==side],(0,0,o['w'],o['h'])) for side in ['F','B']}
  for cell in allowed_origins(q,e,o):
   # Minima per disjoint body at the four corners are conservative. Each
   # 1D intersection length has its minimum at an endpoint of this interval.
   corners=[(x,y) for x in [cell[0],cell[2]] for y in [cell[1],cell[3]]]
   weights=[]
   for side,name in capacities:
    z=dict(zones)[name];weights.append(sum(min(intersection([a+x,b+y,c+x,d+y],z) for x,y in corners) for a,b,c,d in union[side]))
   alternatives.append((i,*weights))
 unique=sorted(set(tuple(v[1:]) for v in alternatives))
 if not unique:empty.append(e['ref']);continue
 selected=[]
 for j,weights in enumerate(unique):
  v=model.new_bool_var(e['ref']+'_area'+str(j));selected.append(v)
  for k,w in zip(capacities,weights):
   if w:sums[k].append(w*v)
 model.add_exactly_one(selected);records.append(dict(ref=e['ref'],area_vectors=len(unique),valid_origin_option_cells=len(alternatives)))
for k,terms in sums.items():model.add(sum(terms)<=capacities[k])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=20;solver.parameters.num_search_workers=1;start=time.monotonic();status=solver.solve(model) if not empty else None
out=dict(status=solver.status_name(status) if status is not None else 'INFEASIBLE_EMPTY_DOMAIN',mode=args.mode,frozen_refs=sorted(frozen),empty_refs=empty,entries=len(records),capacity_mm2=[dict(side=k[0],zone=k[1],area=v/1e6) for k,v in capacities.items()],entry_domains=records,wall_seconds=time.monotonic()-start,scope='Necessary lower area bounds over origin-cell supersets. FEASIBLE/OPTIMAL cannot prove packing. INFEASIBLE excludes only the documented fixed-pose branch.',full_fit_proven=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),S/'fixture2mm/problem.json',S/'reports/edge-fixture-33.json',R/'scripts/common/edge_placement_solver.py',R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/placement_fixed_union.py',R/'scripts/common/placement_origins.py']})
label='area-'+args.mode+('-fixed33' if frozen else '-free');(O/'reports'/(label+'.json')).write_text(json.dumps(out,indent=2)+'\n');print(label,out['status'],out['wall_seconds'],'whole capacity',[v for v in out['capacity_mm2'] if v['zone']=='whole'],flush=True)
