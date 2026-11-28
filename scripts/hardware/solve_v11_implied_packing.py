#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""88-entry branch with derived, redundant pin-side propagation and a SAT seed."""
from pathlib import Path
import hashlib,json
from investigate_v11_radio_solver import solve_subset
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
full=read(B/'problem.json');refs={e['ref'] for e in full['entries'] if e['mandatory']};p=project(full,refs)
poses={q['ref']:q for q in read(B/'initial-hint.json')['placements'] if q['ref'] in refs}
seedpath=O/'reports/investigate-radio-module1-camera1.json';seed=read(seedpath)
assert seed['status'] in ['FEASIBLE','OPTIMAL']
assert not audit(project(full,{q['ref'] for q in seed['solution']}),seed['solution'])['violations']
poses.update({q['ref']:q for q in seed['solution']})
inputs=[Path(__file__),B/'problem.json',B/'initial-hint.json',seedpath]+[R/'scripts'/_script_path(n) for n in [
 'investigate_v11_radio_solver.py','investigate_v11_radio_sides.py','refine_v11_nrf9151_placement.py',
 'nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py',
 'placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs}
s,r=solve_subset(p,poses,refs,seconds=90,workers=4,symmetry=True,compact=True,
                fixed_intervals=True,fixed_options={'U901':1,'J701':1})
assert all(sha(R/f)==h for f,h in hashes.items())
r.update(entries=len(refs),source_sha256=hashes,problem=p,restricted_orientation_branch=True,
 scope='Original 88 mandatory entries; U901 and J701 orientations fixed to1; all positions free. UNSAT would exclude only this branch.',
 full_fit_proven=False,full_FPC_path_reserved=False,applied=False,physical_test=False)
if s:
 r['solution']=list(s.values());r['audit']=audit(p,r['solution']);assert not r['audit']['violations']
(O/'reports/constrained-bulk-implied.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['status'],len(refs),'entries',r.get('wall_seconds'),flush=True)
