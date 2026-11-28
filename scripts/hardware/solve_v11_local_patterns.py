#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Solve unchanged full model, using necessary mandatory stage only to seed full completion."""
from pathlib import Path
import argparse,hashlib,json,time
from joint_local_pattern_solver import solve_subset
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-joint-layout';(O/'reports').mkdir(parents=True,exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--stage',choices=['mandatory','full'],required=True);a.add_argument('--seconds',type=int,default=120)
a.add_argument('--seed',default='hardware/v10/research/nrf9151-compact-complete/reports/micro-six-part-extension.json');a.add_argument('--release',default='');a.add_argument('--label');args=a.parse_args()
mf=B/'nrf9151-compact-complete/ground-group-problem.json';sf=R/args.seed;hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json'
m=read(mf);s=read(sf);assert s['status'] in ['OPTIMAL','FEASIBLE'];checked={x['ref']:x for x in s['solution']}
refs={e['ref'] for e in m['entries'] if args.stage=='full' or e['mandatory']};q=project(m,refs)
poses={x['ref']:x for x in read(hf)['placements'] if x['ref'] in refs};poses.update({r:x for r,x in checked.items() if r in refs})
released=set(filter(None,args.release.split(',')));assert released<=set(checked)
free=(refs-set(checked))|released
inputs=[Path(__file__),mf,sf,hf]+[R/'scripts'/_script_path(n) for n in ['capacity_placement_solver.py','ground_union_solver.py','ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_fixed_union.py',
 'placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py',
 'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
pf=O/'local-patterns.json';patterns=read(pf)['groups'];inputs += [pf,R/'scripts/common/joint_local_pattern_solver.py']+[R/x['source'] for x in patterns]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};t=time.monotonic()
sol,d=solve_subset(q,poses,free,seconds=args.seconds,workers=4,symmetry=False,compact=True,fixed_intervals=True,local_patterns=patterns)
d.update(problem=q,stage=args.stage,subset=args.stage!='full',entries=len(q['entries']),physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),
 total_product_parts=238,body_target_mm=[47,41,9.85],source_sha256=hashes,released_checked_entries=sorted(released),elapsed_including_build_seconds=time.monotonic()-t,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,
 scope='Exact unchanged ground-microvia model; camera/FPC, mechanical reservations, native pad-edge, overlap, proximity and electrical gaps retained. Explicit constrained translation-only branch uses verified local patterns; original overlap/edge/functional constraints retained. This branch is not unrestricted infeasibility proof. Mandatory stage necessary intermediate only; full stage183entries/236members+2fixed product reservations. No physical/full routing proof.')
if sol:
 d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution'])
 assert not d['audit']['violations'] and not d['edge_audit']['violations']
for f,h in hashes.items():assert sha(R/f)==h,f
(O/'reports'/((args.label or ('fixed-union-'+args.stage))+'.json')).write_text(json.dumps(d,indent=2)+'\n')
print(args.stage,d['status'],'members',d['physical_members'],'free',len(free),'wall',d.get('wall_seconds'),flush=True)
