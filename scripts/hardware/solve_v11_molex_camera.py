#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Run the real changed-model all-part search or its explicit necessary core."""
from pathlib import Path
import argparse,hashlib,json,time
from nrf_placement_solver import solve_subset
from nrf_placement_audit import audit
from refine_v11_nrf9151_placement import project,CORE,rf_closure
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/molex-camera-candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
args=argparse.ArgumentParser();args.add_argument('--mode',choices=['all','core','radio'],required=True);args.add_argument('--seconds',type=float,default=120);a=args.parse_args()
p=read(O/'problem.json');h=read(O/'initial-hint.json');assert h['problem_sha256']==sha(O/'problem.json')
if a.mode=='core':p=project(p,CORE)
elif a.mode=='radio':p=project(p,rf_closure(p)|{'J701','SW201','SW202'})
refs={e['ref'] for e in p['entries']};poses={x['ref']:x for x in h['placements'] if x['ref'] in refs}
inputs=[O/'problem.json',O/'initial-hint.json',Path(__file__),R/'scripts/common/nrf_placement_solver.py',R/'scripts/common/nrf_placement_audit.py',R/'scripts/hardware/refine_v11_nrf9151_placement.py']
hashes={str(f.relative_to(R)):sha(f) for f in inputs};t=time.monotonic()
solution,report=solve_subset(p,poses,refs,seconds=a.seconds,symmetry=True,compact=True,fixed_intervals=True)
assert all(sha(R/f)==v for f,v in hashes.items())
report.update(mode=a.mode,entries=len(refs),scope='All185entries/238physicalparts required; no omissions.' if a.mode=='all' else 'Necessary subset only; does not prove whole-board fit.',
    source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,full_fit_proven=False,applied=False,
    camera_mating_verified=False,antennas_and_full_cable_paths_reserved=False,physical_test=False)
if solution:
    report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
    assert not report['audit']['violations']
(O/'reports'/('search-'+a.mode+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(a.mode,report['status'],len(refs),'entries;',report.get('wall_seconds'),'seconds',flush=True)
