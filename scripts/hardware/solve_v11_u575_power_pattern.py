#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Solve the full product with an explicit rigid18-part power-pattern branch."""
from pathlib import Path
import argparse,hashlib,json,time
from ground_fixed_union_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--seconds',type=int,default=180);args=a.parse_args()
mf=O/'full248-power-pattern-problem.json';hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json'
m=read(mf);refs={e['ref'] for e in m['entries']};assert len(refs)==176
poses={q['ref']:q for q in read(hf)['placements'] if q['ref'] in refs};poses.update({q['ref']:q for q in read(sf)['solution'] if q['ref'] in refs})
for i,ref in enumerate(sorted(refs-set(poses))):poses[ref]=dict(ref=ref,option=0,x=27000+1800*(i%4),y=3000+1800*(i//4))
inputs=[Path(__file__),mf,hf,sf]+[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_fixed_union.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};t=time.monotonic()
sol,d=solve_subset(m,poses,refs,seconds=args.seconds,workers=4,symmetry=True,compact=True,fixed_intervals=True)
d.update(problem=m,stage='full248-native-power-pattern',subset=False,rigid_power_pattern_branch=True,unrestricted_model_infeasibility_not_implied=True,
 entries=176,physical_members=246,total_product_parts=248,body_target_mm=[47,41,9.85],source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,
 scope='All248 product parts compulsory,176entries including native18powercell/8poses. Failure of this explicit rigid pattern does not exclude unrestricted193entry model. Complete case/camera/FPC/antenna/RF/eSIM/service/edge rules retained. RoutedHDI/groundloop/MPN/currentheight and assembly unqualified.')
if sol:
 d['solution']=list(sol.values());d['audit']=audit(m,d['solution']);d['edge_audit']=edge_audit(m,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
for rel,h in hashes.items():assert sha(R/rel)==h,rel
(O/'reports/full-native-power-pattern.json').write_text(json.dumps(d,indent=2)+'\n');print('Full248 pattern',d['status'],'wall',d.get('wall_seconds'),flush=True)
