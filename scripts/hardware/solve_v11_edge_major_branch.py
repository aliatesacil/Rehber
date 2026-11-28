#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary large-component/power/interface stage toward the complete board."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project
from edge_placement_solver import solve_subset
from edge_placement_constraints import edge_audit
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'fixture2mm/problem.json');h=read(B/'fixture2mm/initial-hint.json');seed=read(B/'reports/edge-fixture-33.json')
fixed={v['ref'] for v in seed['solution']};extra={'U1','U2','U3','U4','U201','C201','C202','U910','C908','C930','C931','C932','C933','C15','C16','C17','M501','J1','J201','J202'}
refs=fixed|extra;q=project(p,refs);poses={v['ref']:v for v in h['placements'] if v['ref'] in refs};poses.update({v['ref']:v for v in seed['solution']})
for ref,opt,x,y in [('U1',36,23055,26175),('U201',4,34508,26900),('U910',4,34508,20854),('U3',4,36210,10790),('U2',28,5950,31225),('U4',4,11944,31325),('M501',0,2000,31075),('J201',0,18100,31175),('J1',1,23000,20602),('J202',2,34508,19024)]:poses[ref]=dict(ref=ref,option=opt,x=x,y=y)
files=[Path(__file__),B/'fixture2mm/problem.json',B/'fixture2mm/initial-hint.json',B/'reports/edge-fixture-33.json']+[R/'scripts'/_script_path(n) for n in ['refine_v11_nrf9151_placement.py','edge_placement_solver.py','edge_placement_constraints.py','extend_v11_lna_sides.py','investigate_v11_radio_sides.py','nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
sol,d=solve_subset(q,poses,extra,seconds=45,workers=4,compact=True,fixed_intervals=True,fixed_options={'U1':36,'U2':28,'U3':4,'U4':4,'U201':4,'U910':4})
d.update(problem=q,entries=len(refs),physical_parts=sum(len(e['options'][0]['members']) for e in q['entries']),scope='Necessary major-component/power/interface subset with audited33part radio witness fixed. Manual origins are soft; six explicitly recorded large-component orientations are fixed. Restricted branch only. Other components omitted; no full-fit claim.',source_sha256=hashes,full_fit_proven=False,physical_test=False,applied=False)
if sol:
 d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
assert all(sha(R/f)==h for f,h in hashes.items())
(B/'reports/major-components.json').write_text(json.dumps(d,indent=2)+'\n');print(d['status'],len(refs),'entries',d['physical_parts'],'physical parts',d.get('wall_seconds'),flush=True)
