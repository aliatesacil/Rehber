#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bounded local repair for the existing six program contacts; no rule edits."""
from pathlib import Path
import hashlib,json
from refine_v11_nrf9151_placement import project
from extend_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-packing-extension'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'spacing-candidate/problem.json');h=read(B/'spacing-candidate/initial-hint.json');s=read(B/'reports/revised-radio27-constructive.json')
refs={v['ref'] for v in s['solution']}|{'NRF_DEBUG'};q=project(p,refs)
poses={v['ref']:v for v in h['placements'] if v['ref'] in refs};poses.update({v['ref']:v for v in s['solution']})
free={'U901','C901','C902','C903','C904','C905','C906','C907','FB901','R919','NRF_DEBUG'}
sol,rep=solve_subset(q,poses,free,seconds=40,workers=4,compact=True,fixed_intervals=True,fixed_options={'U901':1})
files=[Path(__file__),B/'spacing-candidate/problem.json',B/'spacing-candidate/initial-hint.json',B/'reports/revised-radio27-constructive.json']+[R/'scripts'/_script_path(x) for x in ['refine_v11_nrf9151_placement.py','extend_v11_radio_solver.py','extend_v11_lna_sides.py','investigate_v11_radio_sides.py','nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','audit_whole_placement.py','functional_placement.py']]
rep.update(problem=q,source_sha256={str(f.relative_to(R)):sha(f) for f in files},full_fit_proven=False,physical_test=False,applied=False,scope='Local restricted28entry/33physical-part search. All16 non-free entries frozen. No parent rule edited; restricted infeasibility does not exclude the full model.')
if sol:
 rep['solution']=list(sol.values());rep['audit']=audit(q,rep['solution']);assert not rep['audit']['violations']
(B/'reports/revised-debug-local.json').write_text(json.dumps(rep,indent=2)+'\n')
print(rep['status'],rep.get('wall_seconds'),flush=True)
