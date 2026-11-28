#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact necessary subset adds the opposite-face motor and bypass constraints."""
from pathlib import Path
import argparse,hashlib,json
from refine_v11_nrf9151_placement import project
from nrf_rf_strong_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
a=argparse.ArgumentParser();a.add_argument('--seconds',type=float,default=120);args=a.parse_args()
refs={'U901','C904','C905','C907','U907','C925','R919','J902','J701','M502','SW202'}
p=project(json.loads((B/'problem.json').read_text()),refs)
poses={v['ref']:v for v in json.loads((B/'initial-hint.json').read_text())['placements'] if v['ref'] in refs}
inputs=[Path(__file__),B/'problem.json',B/'initial-hint.json']+[R/'scripts'/_script_path(n) for n in ['nrf_rf_strong_solver.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();hashes={str(f.relative_to(R)):sha(f) for f in inputs}
s,r=solve_subset(p,poses,refs,seconds=args.seconds,workers=4,symmetry=False,compact=False,fixed_intervals=True)
assert all(sha(R/f)==h for f,h in hashes.items())
r.update(entries=len(refs),physical_parts=11,omitted_physical_parts=227,problem=p,source_sha256=hashes,
 scope='Exact necessary subset only; all selected options, reservations and applicable functional rules unchanged. UNSAT excludes current parent geometry, not alternative hardware/motor regions.',
 full_fit_proven=False,applied=False,physical_test=False)
if s:r['solution']=list(s.values());r['audit']=audit(p,r['solution']);assert not r['audit']['violations']
(O/'motor-radio-core.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['status'],len(refs),'entry necessary motor/radio/bypass core',r.get('wall_seconds'),flush=True)
