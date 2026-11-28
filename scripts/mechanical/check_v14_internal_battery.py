import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent read-only native, geometry and relaxed-area checks before stage freeze."""
from pathlib import Path
import copy,hashlib,json,math
import numpy as np,trimesh,pcbnew
from placement_fixed_union import disjoint_union
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-internal-battery';M=R/'mechanical/v14-internal-battery';old=R/'mechanical/v13-servo-hinge'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());mesh=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
g=read(M/'reports/macro-geometry.json');a=read(O/'area-domain-check.json');p=read(O/'all310-problem.json');parent=read(B/'servo-full310/full310-problem.json')
for proof in [g,a]:
 for n,h in proof['source_sha256'].items():assert sha(R/n)==h,n
for f in (M/'stl').glob('*.stl'):assert trimesh.load_mesh(f).is_watertight,f
assert len(g['fixed_connected_components'])==1 and g['fixed_connected_components'][0]['volume_mm3']>0
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
assert np.allclose(mesh('battery').bounds,[[1.9,3.1,1.2],[20.9,31.1,8.3]],atol=2e-5)
assert np.allclose(mesh('servo').bounds,[[23.8,3.6,3],[45,18.6,9]],atol=2e-5)
assert np.allclose(mesh('pin').bounds,[[21.55,24.5,5.75],[46.45,25.7,6.95]],atol=2e-5)
assert np.allclose(mesh('moving').bounds,trimesh.load_mesh(old/'stl/moving.stl').bounds,atol=2e-5)
assert abs(mesh('moving').volume-trimesh.load_mesh(old/'stl/moving.stl').volume)<1e-5
# Continuous 0..45 macroscope: x is rotation-invariant; y minimum follows
# corner extrema. Existing fixed-shell well and right support did not move.
bat=mesh('battery').bounds;moving=g['continuous_moving_bounds_mm'];servo=mesh('servo_reservation').bounds
assert bat[1,0]<moving[0][0] and servo[1,1]<moving[0][1]
assert moving[0][0]>22.65 and moving[1][0]<45.5 and moving[0][1]>21.8 and moving[1][1]<40.2 and moving[0][2]>3.3
assert len(g['sampled_checks'])==47
for c in g['sampled_checks']:
 name=c['part']
 if 'angle'in c:name+='_'+str(c['angle'])
 if 'vertical_lift_mm'in c:name='insertion_'+str(c['vertical_lift_mm']).replace('.','p')
 assert not (M/'stl'/(name+'.stl')).exists(),name
 assert 'Current top level object is empty.'in (M/'reports'/(name+'-build.txt')).read_text(),name
 assert c['intersection_mm3']==0
poly=sum(mesh(n).volume for n in ['fixed','keeper_left','keeper_right'])-sum(trimesh.load_mesh(old/'stl'/(n+'.stl')).volume for n in ['fixed','keeper_left','keeper_right'])
pin=mesh('pin').volume-trimesh.load_mesh(old/'stl/pin.stl').volume
assert abs(g['nominal_mass_change_vs_v13_g']-(poly*.93+pin*8)/1000)<1e-9
assert g['nominal_mass_change_vs_v13_g']<0 and g['development_mass_budget_g']==56.1
for n in ['functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert p[n]==parent[n],n
for e,b in zip(p['entries'],parent['entries']):
 q=copy.deepcopy(e)
 if q['ref']=='SW202':q['region']=b['region']
 assert q==b,e['ref']
assert p['fixed'][:-1]==parent['fixed'][:-1]
bd=(2000,2000,45000,39000);area=lambda rs,b:sum((c-x)*(d-y)for x,y,c,d in disjoint_union(rs,b))
cap={s:43000*37000-area(p['exclusions']+[v['rect']for v in p['fixed']if v['side']==s],bd)for s in ['F','B']}
tables=read(B/'servo-full310/volume-area-audit.json')['entry_areas'];minimum=sum(min(t[1]+t[2]for t in tables[e['ref']]['options_area_um2'])for e in p['entries'])
assert cap==a['optimistic_available_um2'] and minimum==a['minimum_required_um2']
assert minimum-sum(cap.values())==310016056 and a['area_relaxation_status']=='INFEASIBLE'
assert set(a['domain_empty_refs_even_without_copper_edge_margin'])=={'U901','J701'}
native=B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb'
board=pcbnew.LoadBoard(str(native));refs={f.GetReference()for f in board.GetFootprints()};members=[v['ref']for e in p['entries']for v in e['options'][0]['members']]+['J2','LS401']
assert len(list(board.GetFootprints()))==len(refs)==len(members)==len(set(members))==310 and set(members)==refs
# The old STOP area intersects the new servo bay: never silently retain port.
def overlap(r,s):return max(0,min(r[2],s[2])-max(r[0],s[0]))*max(0,min(r[3],s[3])-max(r[1],s[1]))
servo_rect=p['fixed'][-1]['rect'];assert overlap(a['original_STOP_region_um'],servo_rect)>0
assert overlap(a['proposed_STOP_region_um'],servo_rect)==0
j2=next(v for v in p['fixed']if v['ref']=='J2')['rect'];hole=p['exclusions'][-1];over=overlap(j2,hole)
assert over>0 # XY projection conflict remains; no actual Z route evidence.
files=[Path(__file__),M/'rehber_internal_battery.scad',M/'reports/macro-geometry.json',M/'interface.json',O/'area-domain-check.json',O/'all310-problem.json',native,*sorted((M/'stl').glob('*.stl'))]
d=dict(status='PASS_RIGID_INTERNAL_MACRO_AND_INDEPENDENT_ALL310_INFEASIBILITY_CHECK',battery_inside_body=True,servo_inside_body=True,camera_in_closed_body=True,closed_body_mm=[47,41,9.85],macro_checks=47,moving_camera_geometry_preserved=True,battery270mAh_size_unchanged=True,servo_sizes_preserved=True,mechanical_BAT_servo_intersection_mm3=0,all310_native_refs_reopened=True,all104_7_3_rules_preserved=True,current_proposed_lower_board_area_deficit_mm2=310.016056,old_STOP_port_conflict_found=True,new_STOP_only_model_proposal=True,solved_native_placement=False,old_J2_FPC_projection_and_new_support_hole_overlap_mm2=over/1e6,battery_FPC_route_Z_or_reworked_mating_qualified=False,camera_dynamic_FPC_qualified=False,physical_assembly_retention_cycles_or_pinch_measured=False,full_3D_fit=False,actual_mass_g=None,development_budget_g=56.1,native_modified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in files})
(O/'independent-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS native310 preserved;47macro checks;all310 fixedboard310.016056mm2 deficit;J2/support XY overlap',over/1e6,'mm2;physical/fullgoal incomplete.',flush=True)
