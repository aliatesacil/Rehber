import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal rear pocket with all retained battery/servo/camera macro envelopes.
No complete PCB, physical retention or safety claim. Never overwrite frozen stages.
"""
from pathlib import Path
import hashlib,json,os,subprocess,math
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v16-servo-spec';old=R/'mechanical/v15-nrf-pocket';S=M/'rehber_servo_spec.scad';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[Path(__file__),S,old/'rehber_nrf_pocket.scad',old/'stl/polymer_fixed.stl',old/'stl/moving.stl',old/'stl/battery.stl',old/'reports/pocket-geometry.json',R/'hardware/v10/research/servo-spec-correction/manufacturer-evidence.json',R/'hardware/v10/research/servo-spec-correction/torque-audit.json',R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/components.scad'];initial={str(f.relative_to(R)):sha(f)for f in inputs}
for d in ['stl','reports','preview']:(M/d).mkdir(exist_ok=True)
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
def export(part,angle=0,label=None,empty=False,contact=False):
 name=label or part;target=M/'stl'/(name+'.stl');assert not target.exists(),target
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'part="{part}"','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True)
 (M/'reports'/(name+'-build.txt')).write_text(p.stdout+p.stderr)
 if empty:
  assert p.returncode==1 and 'Current top level object is empty.'in p.stderr and not target.exists(),(name,p.stderr[-500:]);return 0.
 assert p.returncode==0 and target.exists(),(name,p.stderr[-500:]);m=trimesh.load_mesh(target)
 if contact:
  assert np.allclose(m.vertices[:,2],2.15,atol=1e-9)and abs(m.volume)<1e-9
 else:assert m.is_watertight,(name,'non-watertight')
 return abs(float(m.volume))
mesh=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
vs={p:export(p)for p in ['fixed','polymer_fixed','base_assembly','roof','keeper_left','keeper_right','supports','pin','carrier','moving','servo','servo_reservation','battery','rear_plate','rear_bond','rear_insulation','nrf_rear','main_pcb_patch','ground_shadow','rear_stack','closed_body','open_body','front_plate','front_bond','front_insulation','legacy_height_collision']}
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
for n in ['moving','battery']:
 assert np.allclose(mesh(n).bounds,trimesh.load_mesh(old/'stl'/(n+'.stl')).bounds,atol=2e-5)and abs(mesh(n).volume-trimesh.load_mesh(old/'stl'/(n+'.stl')).volume)<1e-5,n
checks=[]
for p in ['battery_fixed_collision','battery_servo_collision','battery_pin_collision','battery_keeper_collision','servo_fixed_collision','servo_pin_collision','pin_fixed_collision','pin_keeper_collision','keeper_base_collision','sector_fixed_collision','nrf_fixed_collision','nrf_battery_collision','nrf_servo_collision','plate_polymer_collision','bond_polymer_collision','insulation_polymer_collision','front_plate_polymer_collision','front_bond_polymer_collision','front_insulation_polymer_collision','servo_PCB_collision']:
 checks.append(dict(part=p,intersection_mm3=export(p,empty=True)))
for a in range(0,46,5):
 for p in ['moving_fixed_collision','moving_servo_collision','battery_moving_collision','nrf_moving_collision']:
  checks.append(dict(part=p,angle=a,intersection_mm3=export(p,a,p+'_'+str(a),True)))
for z in [0,.1,1,3,5,10,20]:checks.append(dict(part='insertion_collision',lift_mm=z,intersection_mm3=export('insertion_collision',z,'insertion_'+str(z).replace('.','p'),True)))
contact=export('nrf_pcb_collision',contact=True)

assert abs(vs['legacy_height_collision']-79.5)<1e-4
assert np.allclose(mesh('servo').bounds,[[23.8,3.6,2.95],[45,18.6,9.45]],atol=2e-5)
assert np.allclose(mesh('servo_reservation').bounds,[[23.3,3.1,2.85],[45.5,19.1,9.60]],atol=2e-5)
nom_gap=9.85-.15-.07-(2.95+6.5)
conditional_gap=9.85-(.15+.03)-(.07+.019)-(2.95+.02+6.5+.05)
assert abs(nom_gap-.18)<1e-9 and abs(conditional_gap-.061)<1e-9
removed=trimesh.load_mesh(old/'stl/polymer_fixed.stl').volume-vs['polymer_fixed'];assert removed>0
plate_mass=vs['front_plate']*7.9/1000;removed_mass=removed*.93/1000
increment=plate_mass-removed_mass+.10
budget=math.ceil((56.8+increment)*10)/10
assert budget<60 and increment>0
# Triangle adjacency connectivity; no scipy dependency.
m=mesh('polymer_fixed');parents=list(range(len(m.faces)))
def root(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
for a,b in m.face_adjacency:
 a,b=root(a),root(b)
 if a!=b:parents[b]=a
groups={}
for i in range(len(parents)):groups.setdefault(root(i),[]).append(i)
components=[dict(volume_mm3=float(q.volume),bounds_mm=q.bounds.tolist())for f in groups.values()for q in [m.submesh([f],append=True)]]
assert len([q for q in components if q['volume_mm3']>0])==1
assert all(sha(R/n)==h for n,h in initial.items())
d=dict(status='PASS_NOMINAL_CONSERVATIVE_SERVO_HEIGHT_AND_LOCAL_FRONT_PATCH_ONLY',closed_bounds_mm=mesh('closed_body').bounds.tolist(),open45_bounds_mm=mesh('open_body').bounds.tolist(),same270mAh_battery_and_moving_camera_geometry=True,battery_entirely_in_body=True,servo_entirely_in_closed_body=True,servo_height_screening_mm=6.5,manufacturer_height_disagreement_not_resolved=True,servo_origin_mm=[23.8,3.6,2.95],servo_reservation_bounds_mm=mesh('servo_reservation').bounds.tolist(),old_roof_collision_with_6p5mm_servo_at_old_Z_mm3=vs['legacy_height_collision'],positive_volume_intersection_empty_checks=checks,empty_check_count=len(checks),nrf_PCB_contact_surface_zero_depth=True,nrf_PCB_contact_volume_mm3=contact,main_PCB_allocation_z_mm=[2.15,2.75],servo_reserve_bottom_to_PCB_top_mm=.10,front_plate_nominal_thickness_mm=.15,front_insulation_nominal_mm=.070,nominal_insulation_to_servo_gap_mm=nom_gap,reservation_to_insulation_gap_mm=.03,conditional_stack_gap_mm=conditional_gap,scenario_assumptions=dict(steel_positive_tolerance_allocation_mm=.03,insulation92_catalog_positive_tolerance_mm=.019,servo_positive_height_tolerance_allocation_mm=.05,servo_Z_positive_mount_tolerance_allocation_mm=.02),supplier_guaranteed_max_height_or_tolerance_unknown=True,front_plate_volume_mm3=vs['front_plate'],front_plate_typical_mass_g=plate_mass,removed_polymer_volume_mm3=removed,removed_typical_polymer_mass_g=removed_mass,additional_tape_mass_allocation_g=.10,nominal_mass_increment_with_tape_allocation_g=increment,development_mass_budget_g=budget,actual_total_mass_g=None,material_density_from_frozen_v15_evidence=True,steel_nominal_same_span_Et3_ratio_to_PA2200_0p6mm=200*.15**3/(1.65*.6**3),Et3_proxy_not_actual_strength_or_case_deflection=True,one_connected_polymer_case_and_bearing_supports=True,polymer_components=components,front_plate_bond_flange_area_mm2=vs['front_bond']/.132,remaining_polymer_at_front_flange_mm=.318,front_roof_retention_bond_seal_RF_thermal_skin_or_durability_qualified=False,rear_nrf_battery_camera_macro_geometry_preserved=True,full310_parts_wires_bypass_height_placement_or_routing_complete=False,all310_lowerboard_necessary_area_deficit_unchanged_mm2=161.32844,actual_mount_holes_output_geometry_clutch_bellows_FPC_complete=False,physical_pinch_force_or_holding_qualified=False,physical_test=False,goal_complete=False,source_sha256=initial)
(M/'reports/servo-height-geometry.json').write_text(json.dumps(d,indent=2)+'\n')
print('PASS:',len(checks),'empty macro checks; old roof conflict79.5mm3; nominalgap0.18mm; conditionalgap0.061mm; developmentmass',budget,'notmeasured.',flush=True)
