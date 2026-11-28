#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original full RF closure, all poses/options free, redundant side constraints."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project,rf_closure
from investigate_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
seed=read(O/'investigate-radio-module1-camera1.json');proof=read(O/'investigate-radio-side-proof.json')
assert hint['problem_sha256']==sha(B/'problem.json') and proof['certificate_status']=='PASS'
refs=rf_closure(full)|{'J701','SW201','SW202'};assert len(refs)==26
p=project(full,refs);poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in seed['solution'] if v['ref'] in refs})
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',O/'investigate-radio-module1-camera1.json',
    O/'investigate-radio-side-proof.json']+[R/'scripts'/_script_path(n) for n in [
    'investigate_v11_radio_solver.py','investigate_v11_radio_sides.py',
    'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py',
    'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
    'audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};started=time.monotonic()
solution,report=solve_subset(p,poses,refs,seconds=90,workers=4,symmetry=False,
    compact=False,fixed_intervals=True)
assert all(sha(R/f)==v for f,v in hashes.items())
report.update(entries=len(refs),physical_parts=26,omitted_physical_parts=212,
    problem=p,source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-started,
    full_fit_proven=False,applied=False,physical_test=False,
    scope='Exact necessary 26-entry RF closure plus camera and controls. All original options and poses free; all original geometry/rules retained. Does not prove complete-board fit.',
    seed_scope='Twelve-entry solution supplies soft hints for shared entries only. M502 is not in this 26-entry scope; no entry is frozen.',
    original_option_ids_preserved=True)
if solution:
    report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
    assert not report['audit']['violations']
(O/'investigate-radio-full26.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'],len(refs),report.get('wall_seconds'),flush=True)
