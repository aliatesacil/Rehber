#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact necessary motor/radio subset plus C903; all twelve poses remain free."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project
from nrf_rf_strong_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
seed=read(O/'motor-radio-core.json')
assert hint['problem_sha256']==sha(B/'problem.json')
refs=set(seed['free_refs'])|{'C903'}
assert len(refs)==12
p=project(full,refs)
poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
for v in seed['solution']:
    poses[v['ref']]=v
inputs=[Path(__file__),B/'problem.json',B/'initial-hint.json',O/'motor-radio-core.json']+[
    R/'scripts'/_script_path(n) for n in ['nrf_rf_strong_solver.py','refine_v11_nrf9151_placement.py',
    'nrf_placement_audit.py','placement_origins.py','placement_intervals.py',
    'placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py',
    'functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs}
started=time.monotonic()
solution,report=solve_subset(p,poses,refs,seconds=90,workers=4,symmetry=False,
    compact=False,fixed_intervals=True)
assert all(sha(R/f)==h for f,h in hashes.items())
report.update(entries=len(refs),physical_parts=12,omitted_physical_parts=226,
    original_entry_count=len(full['entries']),problem=p,source_sha256=hashes,
    elapsed_including_build_seconds=time.monotonic()-started,
    seed_scope='Previously audited eleven-entry solution is a soft hint only. All twelve poses/options remain free; none are frozen.',
    scope='Exact necessary subset with original geometry, all options, original reservations and applicable functional constraints. UNSAT excludes the current full parent model only; not alternative hardware or changed geometry.',
    full_fit_proven=False,applied=False,physical_test=False)
if solution:
    report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
    assert not report['audit']['violations']
(O/'motor-radio-bulk-core.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'],len(refs),'entry necessary motor/radio/bulk core',report.get('wall_seconds'),flush=True)
