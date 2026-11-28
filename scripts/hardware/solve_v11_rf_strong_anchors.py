#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Restricted exact-origin RF diagnostic with two fixed candidate anchors."""
from pathlib import Path
import hashlib,json,time
from nrf_rf_strong_solver import solve_subset
from nrf_placement_audit import audit
from refine_v11_nrf9151_placement import project,rf_closure
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports/radio-strong-alternate-anchors.json'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'problem.json');h=read(B/'initial-hint.json')
assert h['problem_sha256']==sha(B/'problem.json')
refs=rf_closure(p)|{'J701','SW201','SW202'}
q=project(p,refs)
poses={v['ref']:v for v in h['placements'] if v['ref'] in refs}
for v in read(B/'reports/search-core.json')['solution']:
    if v['ref'] in refs:poses[v['ref']]=v
anchors=[dict(ref='U901',option=1,x=23000,y=3500),
         dict(ref='J701',option=1,x=35596,y=2000)]
for a in anchors:poses[a['ref']]=a
files=[B/'problem.json',B/'initial-hint.json',B/'reports/search-core.json',Path(__file__),
       *[R/'scripts'/_script_path(n) for n in ['nrf_rf_strong_solver.py','nrf_placement_solver.py',
       'nrf_placement_audit.py','refine_v11_nrf9151_placement.py','placement_origins.py',
       'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
       'audit_whole_placement.py','functional_placement.py']]]
hashes={str(f.relative_to(R)):sha(f) for f in files}
t=time.monotonic()
solution,report=solve_subset(q,poses,refs-{'U901','J701'},seconds=30,workers=4,
    symmetry=True,compact=False,fixed_intervals=True)
assert all(sha(R/f)==v for f,v in hashes.items())
report.update(entries=len(refs),original_entry_count=len(p['entries']),
    omitted_entry_count=len(p['entries'])-len(refs),original_physical_part_count=238,
    restricted_fixed_anchors=anchors,origin_resolution_um=1,
    scope='Restricted necessary RF subset with two fixed candidate anchors. UNSAT would exclude only these anchors; SAT does NOT prove whole-board fit.',
    source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,
    full_fit_proven=False,applied=False,physical_test=False,
    camera_mating_verified=False,antennas_and_full_cable_paths_reserved=False)
if solution:
    report['solution']=list(solution.values());report['audit']=audit(q,report['solution'])
    assert not report['audit']['violations']
O.write_text(json.dumps(report,indent=2)+'\n')
print(O.relative_to(R),report['status'],report.get('wall_seconds'),flush=True)
