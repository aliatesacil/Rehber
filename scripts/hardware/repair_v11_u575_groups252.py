#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Repair geometric neighborhoods exactly; no omissions or frozen-overlap fit claims."""
from pathlib import Path
import hashlib,json,time
from ground_fixed_union_solver import solve_subset,rectangles
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-progressive252';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=O/'local-repair-hint.json';m=read(mf);h=read(hf);poses={q['ref']:q for q in h['placements']};assert len(poses)==197
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','placement_union_fixed.py','placement_union_intervals.py','placement_area_constraints.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]];hashes={str(p.relative_to(R)):sha(p) for p in inputs};attempts=[]
for center,radius in [('SW1',1000),('SW1',3000),('C17',1500),('Q1201',2000),('C1111',1500),('C905',1500)]:
 before=audit(m,list(poses.values()));ends={r for v in before['violations'] for r in v['entries']}
 if center not in ends:continue
 bs=rectangles(m,poses);cs=[b for b in bs if b['entry']==center];free={center}
 for b in bs:
  for c in cs:
   if b['side']!=c['side']:continue
   x,z=b['rect'],c['rect'];gap=max(0,x[0]-z[2],z[0]-x[2],x[1]-z[3],z[1]-x[3])
   if gap<=radius:free.add(b['entry']);break
 # Every pair/gap remains enforced even when its endpoint is frozen; no closure deletion.
 t=time.monotonic();print('Group start',center,radius,len(free),'free',flush=True)
 sol,d=solve_subset(m,poses,free,seconds=20,workers=2,symmetry=True,compact=True,fixed_intervals=True)
 d.update(center=center,radius_um=radius,all197_entries_retained=True,total_product_parts=252,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,before_collisions=len(before['violations']),before_score=before['score'],elapsed_including_build_seconds=time.monotonic()-t,source_sha256=hashes,scope='Selected geometric neighborhood must avoid all remaining fixed obstacles. Frozen-frozen overlaps remain invalid; all252 product parts included. No functional/gap rule removed for frozen endpoints; no whole-product infeasibility inference.',full_fit_proven=False,applied=False,physical_test=False,goal_complete=False)
 if sol:
  a=audit(m,list(sol.values()));e=edge_audit(m,list(sol.values()));assert not e['violations']
  assert not any(set(v['entries'])&free for v in a['violations'])
  assert len(a['violations'])<len(before['violations'])
  assert all(sol[r]==poses[r] for r in poses if r not in free)
  d.update(placements=list(sol.values()),full_audit=a,edge_audit=e,independent_collisions=len(a['violations']),independent_collision_score=a['score'],accepted=True,changed_entries=[r for r in poses if poses[r]!=sol[r]])
  poses=sol
 else:d['accepted']=False
 name=f'group-{len(attempts)+1:02d}-{center}-{radius}.json';tmp=O/(name+'.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(O/name);attempts.append(dict(file=name,center=center,radius_um=radius,free_count=len(free),status=d['status'],accepted=d['accepted'],collisions=d.get('independent_collisions',len(before['violations']))))
 print('Group end',attempts[-1],flush=True)
 for rel,v in hashes.items():assert sha(R/rel)==v,rel
final=audit(m,list(poses.values()));edge=edge_audit(m,list(poses.values()));assert not edge['violations'];inputs+=[O/q['file'] for q in attempts]
d=dict(status='INVALID_OVERLAP_HINT' if final['violations'] else 'MODEL_GEOMETRY_CANDIDATE',placements=list(poses.values()),attempts=attempts,independent_collisions=len(final['violations']),independent_collision_score=final['score'],full_audit=final,edge_audit=edge,entries=197,movable_members=250,total_product_parts=252,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,body_target_mm=[47,41,9.85],all_reservations_retained=True,full_fit_proven=False,applied=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'group-repair-hint.json').write_text(json.dumps(d,indent=2)+'\n');print('Full252 grouped repair:',d['independent_collisions'],d['independent_collision_score'],flush=True)
