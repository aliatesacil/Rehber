#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact necessary RF diagnostics only; never proves complete-board fit."""
from pathlib import Path
import argparse, hashlib, json, time
from nrf_rf_strong_solver import solve_subset
from nrf_placement_audit import audit
from refine_v11_nrf9151_placement import project, CORE, rf_closure

R=Path(__file__).resolve().parents[2]
BASE=R/'hardware/v10/research/molex-camera-candidate'
OUT=R/'hardware/v10/research/nrf9151-full-packing/reports'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['radio','core-controls'],default='radio')
    parser.add_argument('--seconds',type=float,default=120)
    parser.add_argument('--compact',action='store_true')
    args=parser.parse_args()
    full=read(BASE/'problem.json');hint=read(BASE/'initial-hint.json')
    assert hint['problem_sha256']==sha(BASE/'problem.json')
    refs=(rf_closure(full)|{'J701','SW201','SW202'} if args.mode=='radio'
          else CORE|{'SW201','SW202'})
    p=project(full,refs)
    poses={q['ref']:q for q in hint['placements'] if q['ref'] in refs}
    seed=read(BASE/'reports/search-core.json')
    for q in seed['solution']:
        if q['ref'] in refs:poses[q['ref']]=q
    files=[BASE/'problem.json',BASE/'initial-hint.json',BASE/'reports/search-core.json',
        Path(__file__),R/'scripts/common/nrf_rf_strong_solver.py',R/'scripts/common/nrf_placement_solver.py',
        R/'scripts/common/nrf_placement_audit.py',R/'scripts/hardware/refine_v11_nrf9151_placement.py',
        R/'scripts/common/placement_origins.py',R/'scripts/common/placement_intervals.py',
        R/'scripts/common/placement_fixed_union.py',R/'scripts/common/placement_symmetry.py',
        R/'scripts/common/audit_whole_placement.py',R/'scripts/common/functional_placement.py']
    hashes={str(f.relative_to(R)):sha(f) for f in files}
    started=time.monotonic()
    solution,report=solve_subset(p,poses,refs,seconds=args.seconds,workers=4,
        symmetry=True,compact=args.compact,fixed_intervals=True)
    assert all(sha(R/f)==v for f,v in hashes.items())
    report.update(mode=args.mode,entries=len(refs),source_sha256=hashes,
        elapsed_including_build_seconds=time.monotonic()-started,
        scope='Exact necessary subset only; omitted entries are NOT packed. Does not prove whole-board fit.',
        original_entry_count=len(full['entries']),omitted_entry_count=len(full['entries'])-len(refs),
        original_physical_part_count=238,full_fit_proven=False,applied=False,physical_test=False,
        all_selected_entries_free=True,seven_core_used_as_soft_hint_only=True,
        camera_mating_verified=False,antennas_and_full_cable_paths_reserved=False)
    if solution:
        report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
        assert not report['audit']['violations']
    suffix='compact' if args.compact else 'explicit'
    path=OUT/f'radio-strong-{args.mode}-{suffix}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(path.relative_to(R),report['status'],len(refs),report.get('wall_seconds'),flush=True)

if __name__=='__main__':main()
