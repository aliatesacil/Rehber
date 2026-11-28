import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary all310 area and copper-domain screen for the new internal macro.

Retains physical member geometry and all electrical rules; changes mechanical
exclusions, servo reservation and a proposed STOP position only. Never applies
an infeasible study to the native PCB. No all-component height qualification.
"""
from pathlib import Path
import copy,hashlib,json
from shapely.geometry import box
from shapely.ops import unary_union
from ortools.sat.python import cp_model
from placement_fixed_union import disjoint_union
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-internal-battery'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
p=read(B/'servo-full310/full310-problem.json');m=copy.deepcopy(p)
m['exclusions']=[[2000,2000,21300,31500]]+p['exclusions'][1:]+[[20850,23300,22900,26900]]
m['fixed'][-1].update(rect=[23300,3100,45500,19100],kind='New same-size macro servo reservation at23.3,3.1;body23.8,3.6,3. Not full310 fit.')
e=next(e for e in m['entries']if e['ref']=='SW202');old_region=e['region'];e['region']=[35200,19600,38954,22804]
m.update(scope='ALL310 INTERNAL BATTERY rearchitecture necessary area/domain study only; existing270mAh envelope/camera/servo sizes retained. Left supported hinge moved;STOP proposed position shifted. All104proximity/7gap/3hard/camera/batteryFPC/antenna/shadow rules retained. Full2D model INFEASIBLE;no native application.',battery_inside_main_body=True,servo_inside_main_body=True,architecture_selected=False,native_applied=False,edge_revision='INTERNAL_BATTERY_SUPPORT_AND_RIGHT_SERVO_STUDY',STOP_region_proposed_only=True)
# Independently calculate each option union with integer strip rectangles.
outer=(2000,2000,45000,39000)
area=lambda rs,bd:sum((c-a)*(d-b)for a,b,c,d in disjoint_union(rs,bd))
capacity={s:43000*37000-area(m['exclusions']+[q['rect']for q in m['fixed']if q['side']==s],outer)for s in ['F','B']}
shapelycap={s:round(box(*outer).difference(unary_union([box(*q)for q in m['exclusions']]+[box(*q['rect'])for q in m['fixed']if q['side']==s])).area)for s in ['F','B']};assert capacity==shapelycap
model=cp_model.CpModel();vars={s:[]for s in ['F','B']};minimum=0;tables={}
for e in m['entries']:
 rows=[]
 for i,o in enumerate(e['options']):
  row=[i]+[area([q['rect']for q in o['members']+o['shadows']if q['side']==s],(0,0,o['w'],o['h']))for s in ['F','B']];rows.append(row)
 minimum+=min(t[1]+t[2]for t in rows);tables[e['ref']]=rows
 o=model.new_int_var(0,len(rows)-1,e['ref']+'_option');a=[model.new_int_var(0,max(t[i]for t in rows),e['ref']+'_'+str(i))for i in [1,2]]
 model.add_allowed_assignments([o,*a],rows)
 for s,v in zip(['F','B'],a):vars[s].append(v)
for s in ['F','B']:model.add(sum(vars[s])<=capacity[s])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10;solver.parameters.num_search_workers=2;status=solver.solve(model)
assert solver.status_name(status)=='INFEASIBLE' and minimum>sum(capacity.values())
assert all(tables[r]==a['options_area_um2']for r,a in read(B/'servo-full310/volume-area-audit.json')['entry_areas'].items())
# This domain diagnostic deliberately ignores copper-edge distances, so empty
# means impossible even in a relaxation. A nonempty domain is NOT feasible fit.
counts={e['ref']:[len(allowed_origins(m,e,o))for o in e['options']]for e in m['entries']}
refs=[v['ref']for e in m['entries']for v in e['options'][0]['members']]+['J2','LS401'];assert len(refs)==len(set(refs))==310
for key in ['functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert m[key]==p[key],key
for e1,e2 in zip(m['entries'],p['entries']):
 q=copy.deepcopy(e1)
 if q['ref']=='SW202':q['region']=old_region
 assert q==e2,e1['ref']
assert m['fixed'][:-1]==p['fixed'][:-1]
m['source_sha256'].update({str(f.relative_to(R)):sha(f)for f in [Path(__file__),B/'servo-full310/full310-problem.json',R/'scripts/common/placement_fixed_union.py',R/'scripts/common/placement_origins.py',R/'mechanical/v14-internal-battery/rehber_internal_battery.scad']})
(O/'all310-problem.json').write_text(json.dumps(m,indent=2)+'\n')
report=dict(status='INFEASIBLE_FIXED_TWO_FACE_BOARD_AFTER_INTERNAL_MACRO_REVISION',native_parts=310,entries=255,all_member_option_geometry_preserved=True,all_104_proximity_7_gap_3_hard_pairs_preserved=True,nrf_F_only_and_full_opposite_ground_shadow_preserved=True,all_camera_FPC_battery_FPC_antenna_fixed_shapes_retained=True,original_STOP_region_um=old_region,proposed_STOP_region_um=[35200,19600,38954,22804],STOP_mechanical_port_not_applied=True,exclusions_um=m['exclusions'],servo_F_reservation_um=m['fixed'][-1]['rect'],independent_integer_and_shapely_area_equal=True,minimum_required_um2=minimum,optimistic_available_um2=capacity,combined_optimistic_available_um2=sum(capacity.values()),necessary_area_deficit_mm2=(minimum-sum(capacity.values()))/1e6,area_relaxation_status=solver.status_name(status),domain_empty_refs_even_without_copper_edge_margin=[r for r,c in counts.items()if not any(c)],domains_without_copper_edge_margin=counts,complete_coordinate_solver_run=False,coordinate_solver_skipped_because_necessary_area_infeasible=True,proof_scope='This fixed lower two-face board model with retained full310 member/shadow geometry;not every internal architecture. Area ignores routing/copper/height so cannot be repaired by coordinates alone.',direct_missing_height_records=sum(e.get('height_max_mm')is None for e in m['entries']),battery_capacity_reduced=False,new_battery_pack_selected=False,battery_pack_qualified=False,architecture_selected=False,native_PCB_changed=False,all310_physical_fit=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'all310-problem.json',B/'servo-full310/volume-area-audit.json',R/'scripts/common/placement_fixed_union.py',R/'scripts/common/placement_origins.py']})
(O/'area-domain-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('All310 retained; fixed two-face board area deficit',report['necessary_area_deficit_mm2'],'mm2;empty relaxed domains',report['domain_empty_refs_even_without_copper_edge_margin'],';notapplied.',flush=True)
