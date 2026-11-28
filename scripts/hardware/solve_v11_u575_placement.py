#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full248 search, or clearly marked necessary local supply-cell diagnosis."""
from pathlib import Path
import argparse,hashlib,json,time,copy
from ground_fixed_union_solver import solve_subset
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';(O/'reports').mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--stage',choices=['full','core'],required=True);a.add_argument('--seconds',type=int,default=120);a.add_argument('--label');args=a.parse_args()
mf=O/'full248-problem.json';hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json'
m=read(mf);entries={e['ref']:e for e in m['entries']}
if args.stage=='full':refs=set(entries)
else:refs={'U201','C201','C202','C211'}|{f'C11{i:02}' for i in range(1,15)}
q=project(m,refs)
# Diagnostic cell area is explicit and never treated as full-product proof.
if args.stage=='core':
 for e in q['entries']:e['region']=[26000,3000,36500,13500]
poses={v['ref']:v for v in read(hf)['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in read(sf)['solution'] if v['ref'] in refs})
for i,ref in enumerate(sorted(refs-set(poses))):poses[ref]=dict(ref=ref,option=0,x=27000+1500*(i%5),y=3500+1400*(i//5))
inputs=[Path(__file__),mf,hf,sf]+[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_fixed_union.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};t=time.monotonic()
sol,d=solve_subset(q,poses,refs,seconds=args.seconds,workers=4,symmetry=True,compact=True,fixed_intervals=True)
d.update(problem=q,stage=args.stage,subset=args.stage!='full',entries=len(q['entries']),physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),total_product_parts=248,body_target_mm=[47,41,9.85],source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,
 scope='Full stage requires all193 entries/246 physical members+2 fixed parts and complete unchanged mechanical/RF/flex reservations. Core stage only18parts in10.5mm square, a necessary engineering diagnosis; no reduced product. New16supply/NRST pairs allow cross-face projectedL1<=1.498mm, not actual3D routed paths. HDI/loop/bypass assembly remain unqualified.')
if sol:
 d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution'])
 assert not d['audit']['violations'] and not d['edge_audit']['violations']
for rel,h in hashes.items():assert sha(R/rel)==h,rel
(O/'reports'/((args.label or args.stage)+'.json')).write_text(json.dumps(d,indent=2)+'\n')
print(args.stage,d['status'],'entries',len(q['entries']),'members',d['physical_members'],'wall',d.get('wall_seconds'),flush=True)
