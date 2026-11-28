#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Diagnose held-position conflicts in a necessary subset with full geometry."""
from pathlib import Path
import argparse,hashlib,json
from refine_v11_nrf9151_placement import project
from ground_union_assumption_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=int,default=90);ap.add_argument('--drop',default='');ap.add_argument('--label',default='union-hold-core');a=ap.parse_args()
mf=B/'nrf9151-compact-complete/ground-group-problem.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json';hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json'
m=read(mf);refs={e['ref'] for e in m['entries'] if e['mandatory']};q=project(m,refs)
poses={p['ref']:p for p in read(hf)['placements'] if p['ref'] in refs};seed={p['ref']:p for p in read(sf)['solution']};poses.update(seed)
drop=set(filter(None,a.drop.split(',')));assert drop<=set(seed)
held={r:p for r,p in seed.items() if r not in drop}
files=[Path(__file__),mf,sf,hf]+[R/'scripts'/_script_path(n) for n in ['compact_assumption_solver.py','ground_union_assumption_solver.py','placement_union_intervals.py','placement_area_constraints.py','placement_fixed_union.py',
    'whole_placement_solver.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py',
    'edge_placement_constraints.py','placement_origins.py','placement_intervals.py',
    'investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
sol,d=solve_subset(q,poses,refs,seconds=a.seconds,workers=1,symmetry=False,compact=True,
    fixed_intervals=True,held_poses=held)
d.update(problem=q,source_sha256=hashes,necessary_subset_entries=len(refs),
    necessary_subset_physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),
    total_product_parts=238,full_fit_proven=False,applied=False,
    scope='Only88mandatoryentries/141members+2fixedphysicalparts; all proven ground-microvia shadows/edge/point/gap constraints retained; exact-union encoding and redundant area bounds, no geometry symmetry. Held poses are explicit CP-SAT assumptions; sufficient core is not claimed minimal. INFEASIBLE requires at least one core held pose to change; it is not an unrestricted hardware infeasibility claim. FEASIBLE would remain a subset, not full fit.')
if sol:
    d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution'])
    assert not d['audit']['violations'] and not d['edge_audit']['violations']
for f,h in hashes.items():assert sha(R/f)==h,f
(O/'reports'/(a.label+'.json')).write_text(json.dumps(d,indent=2)+'\n')
print(a.label,d['status'],'core',d.get('sufficient_held_pose_core'),flush=True)
