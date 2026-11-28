#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact local repairs with all252 parts retained; frozen-frozen overlap remains invalid."""
from pathlib import Path
import hashlib,json,time
from ground_fixed_union_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-progressive252';O.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-options252/refine-count/selected-full-hint.json';m=read(mf);h=read(hf);poses={q['ref']:q for q in h['placements']};assert len(poses)==197 and h['independent_collisions']==14
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]]
hashes={str(p.relative_to(R)):sha(p) for p in inputs};attempts=[];selected=[]
# First allow each colliding part to find a legal pose without moving its neighbors.
initial_endpoints={r for v in h['full_audit']['violations'] for r in v['entries']}
order=['SW1','C17','C903','C904','C905','C906','U904','U906','J201','Q1201','C1111','C1112','U201','NRF_DEBUG','J902','U901','SW202','SW201']
for ref in order:
 if ref not in initial_endpoints:continue
 before=audit(m,list(poses.values()));touching=[v for v in before['violations'] if ref in v['entries']]
 if not touching:continue
 t=time.monotonic();sol,d=solve_subset(m,poses,{ref},seconds=6,workers=2,symmetry=False,compact=True,fixed_intervals=True)
 d.update(free_entries=[ref],all197_entries_retained=True,total_product_parts=252,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,before_collisions=len(before['violations']),before_score=before['score'],elapsed_including_build_seconds=time.monotonic()-t,source_sha256=hashes,scope='Only selected entry must avoid all fixed obstacles; frozen-frozen overlaps retained and explicitly invalid. All197poses/252parts present. Local failure does not imply whole-product infeasibility.',applied=False,full_fit_proven=False,physical_test=False,goal_complete=False)
 if sol:
  a=audit(m,list(sol.values()));e=edge_audit(m,list(sol.values()));assert not e['violations']
  assert not any(ref in v['entries'] for v in a['violations'])
  assert len(a['violations'])<len(before['violations'])
  assert all(sol[r]==poses[r] for r in poses if r!=ref)
  d.update(placements=list(sol.values()),full_audit=a,edge_audit=e,independent_collisions=len(a['violations']),independent_collision_score=a['score'],accepted=True,changed_entries=[r for r in poses if poses[r]!=sol[r]])
  poses=sol;selected.append(ref)
 else:d['accepted']=False
 name=f'attempt-{len(attempts)+1:02d}-{ref}.json';tmp=O/(name+'.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(O/name);attempts.append(dict(file=name,ref=ref,status=d['status'],accepted=d['accepted'],collisions=d.get('independent_collisions',len(before['violations']))))
 print('Local repair',attempts[-1],flush=True)
 for rel,v in hashes.items():assert sha(R/rel)==v,rel
final=audit(m,list(poses.values()));edge=edge_audit(m,list(poses.values()));assert not edge['violations']
inputs+=[O/q['file'] for q in attempts]
d=dict(status='INVALID_OVERLAP_HINT' if final['violations'] else 'MODEL_GEOMETRY_CANDIDATE',placements=list(poses.values()),attempts=attempts,accepted_refs=selected,independent_collisions=len(final['violations']),independent_collision_score=final['score'],full_audit=final,edge_audit=edge,entries=197,movable_members=250,total_product_parts=252,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,body_target_mm=[47,41,9.85],all_reservations_retained=True,full_fit_proven=False,applied=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'local-repair-hint.json').write_text(json.dumps(d,indent=2)+'\n');print('Full252 progressive local repair:',d['independent_collisions'],d['independent_collision_score'],selected,flush=True)
