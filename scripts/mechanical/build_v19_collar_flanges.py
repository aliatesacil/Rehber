import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Split shaft-end covers, typed membrane bond and UNSUPPORTED seam witness.
No suppression of actual parts; generatedfiles immutable withinrun;contactsretained.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v19-collar-flanges';O=R/'hardware/v10/research/servo-collar-flanges';P=R/'mechanical/v16-servo-spec';S=M/'rehber_collar_flanges.scad';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[Path(__file__),S,P/'rehber_servo_spec.scad',P/'stl/polymer_fixed.stl',P/'reports/servo-height-geometry.json',R/'mechanical/v17-guard-interface/stl/guard_0.stl',R/'mechanical/v17-guard-interface/stl/guard_45.stl',R/'hardware/v10/research/servo-guard-interface/validation.json',R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/components.scad'];initial={str(f.relative_to(R)):sha(f)for f in inputs}
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
def export(job):
 part,angle,label=job;name=label or part+'_'+str(angle).replace('.','p');dest=M/'stl'/(name+'.stl');assert not dest.exists(),name
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),'-D',f'part="{part}"','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True)
 log=M/'reports'/(name+'-build.txt');log.write_text(p.stdout+p.stderr);row=dict(part=part,angle=angle,name=name,log=str(log.relative_to(R)))
 if 'ERROR:' in p.stderr:row.update(status='BOOLEAN_ERROR',returncode=p.returncode)
 elif p.returncode==1 and 'Current top level object is empty.' in p.stderr:assert not dest.exists();row.update(status='EMPTY',volume_mm3=0)
 else:
  assert p.returncode==0 and dest.exists(),(name,p.stderr[-1200:]);m=trimesh.load_mesh(dest);row.update(status='ZERO_DEPTH_CONTACT'if abs(m.volume)<1e-8 else'MESH',volume_mm3=float(m.volume),bounds_mm=None if m.bounds is None else m.bounds.tolist(),watertight=m.is_watertight,faces=len(m.faces))
 print(name,row['status'],flush=True);return row
static=[(p,0,p)for p in ['cup_left','cup_right','cups','lower_cups','upper_cups','lower_polymer','upper_polymer','polymer_fixed','fixed','collar_bond_zone','closed_body','flanges','carrier','moving','cup_pin','cup_sector','cup_BAT','cup_servo','keeper_base','roof_base','roof_keepers']]
# Firstpilot poses expose unsupportedskin BEFOREcommitting any sealclaim.
poses=[(p,a,None)for a in [0,15,30,45]for p in ['raw_guard','guard','bond_contact','unbacked_edge','unintended_fixed_contact','guard_moving','guard_pin','guard_sector','guard_BAT','guard_servo','cup_moving']]
insert=[('insertion',a,'insertion_'+str(a).replace('.','p'))for a in [0,.1,1,3,5,10,20]]
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(export,static+poses+insert))
assert all(sha(R/n)==h for n,h in initial.items())
load=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
retained=[]
for a in [0,45]:
 p=R/'mechanical/v17-guard-interface/stl'/f'guard_{a}.stl';new=load('raw_guard_'+str(a));old=trimesh.load_mesh(p)
 assert np.allclose(new.bounds,old.bounds,atol=2e-5)and abs(new.volume-old.volume)<1e-5;retained.append(a)
body=load('closed_body');assert np.allclose(body.bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
increment=(load('polymer_fixed').volume-trimesh.load_mesh(P/'stl/polymer_fixed.stl').volume)*.93/1000
assert increment>0;budget=math.ceil((57.2+increment+.10)*10)/10
assert budget<60
fail=[q for q in rows if q['part']not in {p for p,a,n in static if p not in ['cup_pin','cup_sector','cup_BAT','cup_servo','keeper_base','roof_base','roof_keepers']}and q['part']not in ['raw_guard','guard','bond_contact']and q['status']not in ['EMPTY','ZERO_DEPTH_CONTACT']]
d=dict(status='COLLAR_AND_CO_MOVING_FLANGE_PILOT_RESULTS_NOT_PHYSICAL_QUALIFICATION',previous_goal_turn_classification='Progress:v17guardgeometry,120pose checks,newhybridseam and reviewedpackages completed;40contacts persisted;goalunfinished.',rows=rows,checked_angles_deg=[0,15,30,45],full_continuous_sweep_proven=False,blind_left_cover_bounds_mm=load('cup_left').bounds.tolist(),blind_right_cover_bounds_mm=load('cup_right').bounds.tolist(),outer_radius_mm=3.45,inner_radius_mm=3.15,nominal_radial_wall_mm=.30,nominal_axial_blind_wall_mm=.20,split_plane_z_mm=6.35,sector_nominal_radial_gap_mm=.15,left_camera_nominal_axial_gap_mm=.15,right_camera_nominal_axial_gap_mm=.15,blind_wall_to_pin_nominal_left_mm=.30,blind_wall_to_pin_nominal_right_mm=.25,skin_cut_radius_mm=3.35,only_allowed_fixed_skin_overlap='Actualfixedmaterialinsideaxialcupspansandradial3.35..3.45annulus;allotherpositivecontactsFAIL.',planned_band_radial_width_mm=.10,unbacked_skin_cut_witness_radial_width_mm=.01,unbacked_witness_axial_span_not_preclipped_to_hide_failures=True,raw0_and45_guard_geometry_retained=True,camera_servo_BAT_nrf_pin_keepers_components_not_relocated_or_suppressed=True,carrier_side_relief_mm=.15,moving_composite_flanges_added=True,flange_recess_cut_into_carrier=True,outer_raw_guard_edge_witness_does_not_qualify_all_flange_bonds=True,split_cover_nominal_pin_insertion_results_retained=True,closed_bounds_mm=body.bounds.tolist(),nominal_net_added_polymer_mass_g=increment,additional_unqualified_clamp_bond_mass_allocation_g=.10,development_mass_budget_g=budget,actual_total_mass_g=None,pilot_unresolved_results=fail,seam_or_endcover_bond_retention_fabrication_tolerances_cycles_pinch_force_or_durability_qualified=False,actual_servo_cable_port_drive_clutch_passivehold_and_dynamicFPC_complete=False,all310_native_layout_or_newCup_topface_component_height_fit_proven=False,physical_test=False,manufacturing_ready=False,goal_complete=False,source_sha256=initial)
(O/'geometry-pilot-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PILOTFINISHED',len(rows),'results;',len(fail),'unresolved results;budget',budget,'notmeasured.',flush=True)
