#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""All248 parts required; audited heuristic improves hints, never acceptance."""
from pathlib import Path
import argparse,hashlib,json,time
from ground_fixed_union_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-unrestricted';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--seconds',type=int,default=180);args=a.parse_args()
mf=B/'stm32u575-placement/full248-problem.json';hf=O/'best-full-hint.json';m=read(mf);h=read(hf);refs={e['ref'] for e in m['entries']};poses={q['ref']:q for q in h['placements']};assert set(poses)==refs and len(refs)==193
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};free={r for v in h['full_audit']['violations'] for r in v['entries']}
while True:
 old=set(free)
 for rule in m['functional_pairs']:
  rs={m['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
  if free&rs:free|=rs
 for rule in m['functional_gaps']:
  if free&set(rule['entries']):free|=set(rule['entries'])
 if free==old:break
assert all(set(v['entries'])<=free for v in h['full_audit']['violations'])
t=time.monotonic();sol,d=solve_subset(m,poses,free,seconds=args.seconds,workers=4,symmetry=True,compact=True,fixed_intervals=True)
d.update(problem=m,stage='full248-unrestricted-conflict-closure',subset=True,rigid_power_pattern_branch=False,unrestricted_model_infeasibility_not_implied=True,
 entries=193,physical_members=246,total_product_parts=248,hint_collision_count=h['independent_collisions'],hint_score=h['independent_collision_score'],body_target_mm=[47,41,9.85],source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,
 scope='All248 product parts compulsory. Selected conflict endpoints and functional/gap closure move together; other required entries are fixed obstacles. All193entries and248parts retained, frozen-frozen conflicts absent. Branchfailure does not imply global infeasibility. Camera/FPC/antenna/battery/service/proximity/gaps/native copper-edge rules retained. HDI/3D loops/MPN/height/ARM/physical qualification incomplete.')
if sol:
 merged=dict(poses);merged.update(sol);sol=merged
 d['solution']=list(sol.values());d['audit']=audit(m,d['solution']);d['edge_audit']=edge_audit(m,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
for rel,v in hashes.items():assert sha(R/rel)==v,rel
(O/'conflict-closure-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Full248 allfree seeded',d['status'],'wall',d.get('wall_seconds'),flush=True)
