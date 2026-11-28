#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Advance complete238-part placement; necessary subsets are labeled explicitly."""
from pathlib import Path
import argparse,hashlib,json,time
from refine_v11_nrf9151_placement import project
from whole_placement_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research'
O=B/'nrf9151-compact-complete';(O/'reports').mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['extend-mandatory','extend-all','all','cell-extension'],required=True)
ap.add_argument('--seconds',type=int,default=120);ap.add_argument('--release',default='');ap.add_argument('--label');a=ap.parse_args()
source=O/'ground-group-problem.json';m=read(source)
seedfile=B/'nrf9151-compact-io-escape/reports/extend.json';seed=read(seedfile)
hintfile=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json'
poses={p['ref']:p for p in read(hintfile)['placements']}
poses.update({p['ref']:p for p in seed['solution']})
refs={e['ref'] for e in m['entries'] if a.mode!='extend-mandatory' or e['mandatory']}
if a.mode=='cell-extension':refs={p['ref'] for p in seed['solution']}|{'U501','U708'}
q=project(m,refs);poses={r:p for r,p in poses.items() if r in refs}
fixed={p['ref'] for p in seed['solution']}
released=set(filter(None,a.release.split(',')));assert released<=fixed
free=refs if a.mode=='all' else (refs-fixed)|released
files=[Path(__file__),R/'scripts/hardware/derive_v11_compact_ground_model.py',O/'ground-model-delta.json',source,seedfile,hintfile]+[R/'scripts'/_script_path(n) for n in [
    'whole_placement_solver.py','refine_v11_nrf9151_placement.py','placement_geometry_symmetry.py',
    'placement_symmetry.py','edge_placement_constraints.py','nrf_placement_audit.py',
    'placement_intervals.py','placement_origins.py','placement_fixed_union.py',
    'investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};t=time.monotonic()
solution,d=solve_subset(q,poses,free,seconds=a.seconds,workers=4,symmetry=True,compact=True,
    fixed_intervals=True,fixed_options={'U901':1,'J701':1} if a.mode=='all' else {})
d.update(problem=q,entries=len(q['entries']),physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),
    total_product_physical_parts=238,subset=a.mode in ['extend-mandatory','cell-extension'],released_checked_entries=sorted(released),
    checked_seed_parts=82,body_target_mm=[47,41,9.85],source_sha256=hashes,
    elapsed_including_build_seconds=time.monotonic()-t,applied=False,full_fit_proven=False,
    manufacturing_qualified=False,physical_test=False,
    scope='Native-backed GND microvia model: only U501/U708 opposite-face via boxes removed; all native edge, camera/FPC, other shadows and electrical proximity constraints retained. Extend modes freeze seed except recorded released entries. Exact integer-micrometre search. Mandatory mode is necessary intermediate subset only; all mode retains all183entries/236members+2fixedphysicalparts. No routing/height/process/physical claim.')
if solution:
    d['solution']=list(solution.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution'])
    assert not d['audit']['violations'] and not d['edge_audit']['violations']
for f,h in hashes.items():assert sha(R/f)==h,f
(O/'reports'/((a.label or ('micro-'+a.mode))+'.json')).write_text(json.dumps(d,indent=2)+'\n')
print(a.mode,d['status'],'physical members',d['physical_members'],'wall',d.get('wall_seconds'),flush=True)
