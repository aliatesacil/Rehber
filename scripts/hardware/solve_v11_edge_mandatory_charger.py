#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Small explicitly restricted orientation search using native-edge-valid seeds."""
from pathlib import Path
import hashlib,json
from refine_v11_nrf9151_placement import project
from edge_placement_solver import solve_subset
from edge_placement_constraints import edge_audit
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'fixture2mm/problem.json');s=read(B/'reports/edge-fixture-33.json');fixed={v['ref'] for v in s['solution']};poses={v['ref']:v for v in s['solution']}
seedfiles=[B/'reports/core-sw1-free-charger-mcu4-esim5.json']
for f in seedfiles:
 d=read(f);assert d['status'] in ['OPTIMAL','FEASIBLE'] and not d['audit']['violations'] and not d['edge_audit']['violations'];poses.update({v['ref']:v for v in d['solution']})
mandatory=set(poses)|{e['ref'] for e in p['entries'] if e['mandatory']}
h=read(B/'fixture2mm/initial-hint.json');allposes={v['ref']:v for v in h['placements'] if v['ref'] in mandatory};allposes.update(poses);poses=allposes
q=project(p,mandatory);free=set(poses)-fixed
files=[Path(__file__),B/'fixture2mm/problem.json',B/'fixture2mm/initial-hint.json',B/'reports/edge-fixture-33.json',*seedfiles]+[R/'scripts'/_script_path(n) for n in ['refine_v11_nrf9151_placement.py','edge_placement_solver.py','edge_placement_constraints.py','extend_v11_lna_sides.py','investigate_v11_radio_sides.py','nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
for mcu,esim in [(4,5)]:
 options={'U2':28,'U3':4,'U4':4,'U201':mcu,'U910':esim}
 sol,d=solve_subset(q,poses,free,seconds=60,workers=4,compact=True,fixed_intervals=True,fixed_options=options)
 d.update(problem=q,entries=len(q['entries']),scope='All88 mandatory entries includingSW1 with33part radio fixed, five large-component orientations fixed; charger orientation free. Restricted branch only; no full fit conclusion.',source_sha256=hashes,full_fit_proven=False,physical_test=False,applied=False)
 if sol:
  d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
 assert all(sha(R/f)==h for f,h in hashes.items())
 label=f'mandatory-free-charger-mcu{mcu}-esim{esim}';(B/'reports'/(label+'.json')).write_text(json.dumps(d,indent=2)+'\n');print(label,d['status'],d.get('wall_seconds'),flush=True)
 if sol:break
