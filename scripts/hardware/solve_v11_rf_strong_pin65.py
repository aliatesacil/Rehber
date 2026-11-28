#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Two-entry diagnostics for the proposed rotated nRF module anchor."""
from pathlib import Path
import hashlib,json,time
from nrf_rf_strong_solver import solve_subset,rectangles
from refine_v11_nrf9151_placement import project
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports/radio-strong-pin65-anchor-proof.json'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'problem.json');h=read(B/'initial-hint.json')
assert h['problem_sha256']==sha(B/'problem.json')
anchor=dict(ref='U901',option=1,x=23000,y=3500)
files=[B/'problem.json',B/'initial-hint.json',Path(__file__),
       *[R/'scripts'/_script_path(n) for n in ['nrf_rf_strong_solver.py','nrf_placement_solver.py',
       'nrf_placement_audit.py','refine_v11_nrf9151_placement.py','placement_origins.py',
       'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
       'audit_whole_placement.py','functional_placement.py']]]
hashes={str(f.relative_to(R)):sha(f) for f in files}
reports=[];started=time.monotonic()
for cap in ['C905','C906']:
    q=project(p,{'U901',cap})
    poses={v['ref']:v for v in h['placements'] if v['ref'] in {'U901',cap}}
    poses['U901']=anchor
    solution,report=solve_subset(q,poses,{cap},seconds=5,workers=4,
        symmetry=False,compact=False,fixed_intervals=True)
    assert solution is None and report['status']=='INFEASIBLE'
    obstacles=dict(q);obstacles['fixed']=q['fixed']+rectangles(q,{'U901':anchor})
    pin=q['functional_points']['U901:65']['options'][1]
    target=(anchor['x']+pin['offset_um'][0],anchor['y']+pin['offset_um'][1])
    entry=next(e for e in q['entries'] if e['ref']==cap)
    point=q['functional_points'][cap+':1']
    candidates=[]
    for i,o in enumerate(entry['options']):
        offset=point['options'][i]
        if offset['side']!=pin['side']:continue
        dx,dy=offset['offset_um']
        for l,t,r,b in allowed_origins(obstacles,entry,o):
            x=max(l,min(r,target[0]-dx));y=max(t,min(b,target[1]-dy))
            candidates.append(dict(option=i,x=x,y=y,
                pin_xy_um=[x+dx,y+dy],distance_L1_um=abs(x+dx-target[0])+abs(y+dy-target[1])))
    closest=min(candidates,key=lambda v:v['distance_L1_um'])
    rule=q['functional_pairs'][0]
    assert closest['distance_L1_um']>rule['max_L1_um']-2
    report.update(entry=cap,fixed_anchor=anchor,target_pin='U901:65',target_xy_um=target,
        closest_possible_pin_under_geometry=closest,required_max_L1_um=rule['max_L1_um']-2,
        exact_distance_lower_bound_method='Clamp target-minus-pin-offset independently to each inclusive allowed-origin cell for every same-face option; enumerate minimum. Module physical courtyard and opposite-face shadow retained as obstacles.',
        scope='Two-entry fixed-anchor necessary diagnostic. Excludes this exact module pose only; no complete hardware infeasibility claim.',
        full_fit_proven=False,applied=False)
    reports.append(report)
assert all(sha(R/f)==v for f,v in hashes.items())
result=dict(source_sha256=hashes,diagnostics=reports,
    elapsed_including_build_seconds=time.monotonic()-started,full_fit_proven=False,applied=False,
    original_entry_count=len(p['entries']),original_physical_part_count=238,
    conclusion='Both C905 and C906 individually cannot satisfy pin65 proximity at the proposed U901 pose. Moving U901 away from the left battery exclusion is necessary for this orientation; no rule was relaxed.')
O.write_text(json.dumps(result,indent=2)+'\n')
print(O.relative_to(R),[(r['entry'],r['status'],r['closest_possible_pin_under_geometry']['distance_L1_um']) for r in reports],flush=True)
