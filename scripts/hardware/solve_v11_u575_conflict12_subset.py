#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""All252 parts required; audited heuristic improves hints, never acceptance."""
from pathlib import Path
import argparse,hashlib,json,time
from ground_fixed_union_solver import solve_subset,rectangles
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-conflict12';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--seconds',type=int,default=120);a.add_argument('--radius',type=int,default=4000);args=a.parse_args()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-resume252/selected-full-hint.json';m=read(mf);h=read(hf);refs={e['ref'] for e in m['entries']};poses={q['ref']:q for q in h['placements']};assert set(poses)==refs and len(refs)==197
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};free={r for v in h['full_audit']['violations'] for r in v['entries']}
base_conflict_endpoints=sorted(free)
boxes=rectangles(m,poses);initial_free_boxes=[b for b in boxes if b['entry'] in free]
neighbors=set()
for b in boxes:
 if b['entry'] in free:continue
 for c in initial_free_boxes:
  if b['side']!=c['side']:continue
  x,z=b['rect'],c['rect'];gap=max(0,x[0]-z[2],z[0]-x[2],x[1]-z[3],z[1]-x[3])
  if gap<=args.radius:neighbors.add(b['entry']);break
free|=neighbors
while True:
 old=set(free)
 for rule in m['functional_pairs']:
  rs={m['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
  if free&rs:free|=rs
 for rule in m['functional_gaps']:
  if free&set(rule['entries']):free|=set(rule['entries'])
 if free==old:break
assert all(set(v['entries'])<=free for v in h['full_audit']['violations'])
print('All252 collision/functional closure:',len(free),'free origins/options;',len(refs)-len(free),'frozen;radius',args.radius,flush=True)
t=time.monotonic();sol,d=solve_subset(m,poses,free,seconds=args.seconds,workers=2,symmetry=True,compact=True,fixed_intervals=True)
d.update(problem=m,stage='full252-conflict-plus-geometric-neighbor-closure',neighbor_radius_um=args.radius,initial_conflict_endpoints=base_conflict_endpoints,geometric_neighbors_added=sorted(neighbors),subset=True,rigid_power_pattern_branch=False,unrestricted_model_infeasibility_not_implied=True,
 entries=197,physical_members=250,total_product_parts=252,hint_collision_count=h['independent_collisions'],hint_score=h['independent_collision_score'],body_target_mm=[47,41,9.85],source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-t,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,
 scope='All252 product parts compulsory. Selected conflict endpoints, nearby geometric neighbors and functional/gap closure move together; other required entries are fixed obstacles. All197entries and252parts retained, frozen-frozen conflicts absent. Branchfailure does not imply global infeasibility. Camera/FPC/antenna/battery/service/proximity/gaps/native copper-edge rules retained. HDI/3D/MPN/height/fullARMcamera integration/physical qualification incomplete;native98180byte camera control target preserved.')
if sol:
 merged=dict(poses);merged.update(sol);sol=merged
 d['solution']=list(sol.values());d['audit']=audit(m,d['solution']);d['edge_audit']=edge_audit(m,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
for rel,v in hashes.items():assert sha(R/rel)==v,rel
(O/f'strict12-neighbor-{args.radius}-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Full252 conflict-neighbor branch',d['status'],'wall',d.get('wall_seconds'),flush=True)
