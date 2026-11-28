#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary face-area relaxation; never a spatial placement proof."""
from pathlib import Path
import hashlib,json
from ortools.sat.python import cp_model
from placement_origins import allowed_origins
from audit_whole_placement import audit

R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/neighborhood-repair'
P=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/problem.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads(P.read_text());h=json.loads((O/'seed.json').read_text())
checked=audit(d,h['placements'])
def union_area(rs):
    xs=sorted({v for r in rs for v in (r[0],r[2])});result=0
    for x,z in zip(xs,xs[1:]):
        spans=sorted((r[1],r[3]) for r in rs if r[0]<z and r[2]>x)
        end=-10**9
        for a,b in spans:
            result+=(z-x)*max(0,b-max(a,end));end=max(end,b)
    return result
assert union_area([[0,0,2,2],[1,1,3,3]])==7
assert union_area([[0,0,2,2],[0,0,2,2]])==4
capacity={};m=cp_model.CpModel();totals={'F':[],'B':[]};choice_vars={}
for side in ['F','B']:
    rs=[]
    for r in d['exclusions']+[q['rect'] for q in d['fixed'] if q['side']==side]:
        a,b,c,z=max(2000,r[0]),max(2000,r[1]),min(45000,r[2]),min(39000,r[3])
        if a<c and b<z:rs.append([a,b,c,z])
    capacity[side]=43*37*10**6-union_area(rs)
for i,e in enumerate(d['entries']):
    choices=[];choice_vars[e['ref']]={}
    for oi,o in enumerate(e['options']):
        if not allowed_origins(d,e,o):continue
        chosen=m.new_bool_var(f'{i}_{oi}');choices.append(chosen);choice_vars[e['ref']][oi]=chosen
        for side in ['F','B']:
            area=sum((q['rect'][2]-q['rect'][0])*(q['rect'][3]-q['rect'][1]) for q in o['members']+o['shadows'] if q['side']==side)
            totals[side].append(area*chosen)
    assert choices,e['ref'];m.add_exactly_one(choices)
peak=m.new_int_var(0,1000000,'peak_face_utilization_ppm')
for side in ['F','B']:m.add(sum(totals[side])*1000000<=capacity[side]*peak)
m.minimize(peak)
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10
status=solver.solve(m)
assert status in [cp_model.OPTIMAL,cp_model.FEASIBLE]
record=dict(scope='Exact union of fixed/excluded rectangles, then necessary face-area relaxation only. No positions/corridors/routing imposed.',
            status=solver.status_name(status),free_static_area_mm2={s:v/1e6 for s,v in capacity.items()},
            current_sum_member_shadow_area_mm2=checked['member_and_shadow_area_mm2'],
            current_area_sum_fraction={s:checked['member_and_shadow_area_mm2'][s]/(capacity[s]/1e6) for s in capacity},
            relaxation_peak_fraction=solver.value(peak)/1e6,
            relaxation_best_bound_ppm=solver.best_objective_bound,
            relaxation_option_choices={r:next(i for i,v in opts.items() if solver.value(v)) for r,opts in choice_vars.items()},
            relaxation_chosen_area_mm2={s:solver.value(sum(totals[s]))/1e6 for s in capacity},
            minimum_peak_proven=status==cp_model.OPTIMAL,
            note='Summed reservations, not unique occupied copper: current65overlaps are still present. Relaxation feasibility does not prove rectangle packing.',
            full_fit_proven=False,source_sha256={str(p.relative_to(R)):sha(p) for p in [P,O/'seed.json',Path(__file__),R/'scripts/common/placement_origins.py',R/'scripts/common/audit_whole_placement.py']})
(O/'area-screen.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['source_sha256','relaxation_option_choices']},indent=2))
