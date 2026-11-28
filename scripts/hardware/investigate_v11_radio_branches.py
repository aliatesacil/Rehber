#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original twelve-entry geometry, partitioned by module/camera orientations."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project
from investigate_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json');seed=read(O/'motor-radio-core.json')
assert hint['problem_sha256']==sha(B/'problem.json')
refs=set(seed['free_refs'])|{'C903'};p=project(full,refs)
poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in seed['solution']})
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',O/'motor-radio-core.json']+[
    R/'scripts'/_script_path(n) for n in ['investigate_v11_radio_solver.py','investigate_v11_radio_sides.py',
    'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py',
    'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
    'audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};out=[]
for module,camera in [(0,1),(0,0),(1,1),(1,0),(2,1),(2,0),(3,1),(3,0)]:
    started=time.monotonic()
    solution,report=solve_subset(p,poses,refs,seconds=10,workers=4,symmetry=False,
        compact=False,fixed_intervals=True,fixed_options={'U901':module,'J701':camera})
    assert all(sha(R/f)==v for f,v in hashes.items())
    report.update(entries=len(refs),physical_parts=12,omitted_physical_parts=226,
        problem=p,source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-started,
        full_fit_proven=False,applied=False,physical_test=False,
        scope='Restricted orientation branch of exact necessary twelve-entry model. All selected origins and other options free; all original geometry/rules retained. Individual UNSAT excludes only this orientation branch.',
        camera_canonical_orientation_scope='Only camera0/1 searched here. Camera2/3 have equal union rectangles, but no global UNSAT claim is made solely by this runner.')
    if solution:
        report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
        assert not report['audit']['violations']
    path=O/f'investigate-radio-module{module}-camera{camera}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    out.append(dict(module=module,camera=camera,status=report['status'],wall_seconds=report.get('wall_seconds')))
    print(module,camera,report['status'],report.get('wall_seconds'),flush=True)
    if solution:break
(O/'investigate-radio-branches-summary.json').write_text(json.dumps(dict(results=out,
    source_sha256=hashes,full_fit_proven=False,applied=False),indent=2)+'\n')
