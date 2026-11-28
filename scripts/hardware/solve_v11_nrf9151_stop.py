#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Require every actual part in one full nRF9151 placement search."""
from pathlib import Path
import argparse,hashlib,json,time
from nrf_placement_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement/relocated-stop'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--seconds',type=float,default=120);args=parser.parse_args()
problem=read(O/'problem.json');hint=read(O/'initial-hint.json');assert hint['problem_sha256']==sha(O/'problem.json')
poses={r['ref']:r for r in hint['placements']};assert set(poses)=={e['ref'] for e in problem['entries']}
inputs=[O/'problem.json',O/'initial-hint.json',Path(__file__)]+[R/'scripts'/_script_path(n) for n in ['nrf_placement_solver.py','nrf_placement_audit.py','audit_whole_placement.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};start=time.monotonic()
result,record=solve_subset(problem,poses,set(poses),seconds=args.seconds,symmetry=True,compact=True,fixed_intervals=True)
assert all(sha(R/f)==h for f,h in hashes.items())
record.update(scope='All185entries/238physical footprints required; relocated STOP25/19mm; no subset or omitted RC. New RF/power/SIM proximity and7minimum separations enforced.',
    functional_pairs=len(problem['functional_pairs']),separation_pairs=len(problem['functional_gaps']),
    elapsed_including_build_seconds=time.monotonic()-start,source_sha256=hashes,
    full_fit_proven=False,applied=False,physical_test=False,antennas_and_full_cable_paths_reserved=False)
if result:
    check=audit(problem,list(result.values()));assert not check['violations']
    record['solution']=dict(check,placements=list(result.values()),unplaced=[],essential_only=False)
(O/'all-required.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['status'],record.get('interval_rectangles'),'rectangles;',record.get('wall_seconds'),'seconds; every185entry required.')
