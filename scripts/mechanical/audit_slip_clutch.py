import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent mesh envelope and arithmetic audit; no physical force claim."""
from pathlib import Path
import hashlib,json,math,subprocess,os
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v21-slip-clutch';O=R/'hardware/v10/research/slip-clutch'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((O/'check.json').read_text());build=json.loads((O/'build-check.json').read_text())
for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
for f,h in build['files'].items():assert sha(R/f)==h,f
assert len(d['results'])==45 and d['unexpected_material_intersections']==0
assert sum(v['status']=='EMPTY'for v in d['results'])==43
assert sum(v['status']=='PLANNED_NORMAL_CONTACTS_UNCALIBRATED'for v in d['results'])==1
assert sum(v['status']=='OEM_ENVELOPE_DATUM_ONLY_UNMEASURED'for v in d['results'])==1
parent=trimesh.load_mesh(R/'mechanical/v19-collar-flanges/stl/closed_body.stl');bounds=parent.bounds.copy();parts={}
for f in (M/'stl').glob('*.stl'):
 m=trimesh.load_mesh(f);assert m.is_watertight and m.is_winding_consistent and m.volume>0 and (m.area_faces>1e-12).all()
 if f.stem not in ['spring_free','input_sweep','output_sweep']:
  bounds[0]=np.minimum(bounds[0],m.bounds[0]);bounds[1]=np.maximum(bounds[1],m.bounds[1])
 clean=json.loads((M/'reports'/(f.stem+'-cleanup.json')).read_text());assert clean['output_SHA256']==sha(f)
 parts[f.stem]={'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'min_face_area_mm2':float(m.area_faces.min())}
assert np.allclose(bounds,[[0,0,0],[47,41,9.85]],atol=1e-6)
# Independent Euler-Bernoulli calculation from area moment of inertia.
I=1.5*.1**3/12;normal=.625;E=185000.;L=2.
deflection=normal*L**3/(3*E*I);stress=normal*L*(.1/2)/I
assert abs(deflection-d['spring_point_load_screen']['preload_delta_mm'])<1e-12
assert abs(stress-500)<1e-9
gravity=.006*9.80665*.00715 # Nm
required=gravity/.003
assert abs(required-d['min_rigid_gravity_input_hold_N_without_FPC_loss'])<2e-6
low,high=d['project_sensitivity_slip_force_N'];assert low<required and high>.25
# Native subset proof: the new distal output is contained by the previously
# checked yoke strictly beyondY21.9. The rail's boundary face atY21.9
# is excluded from this distal claim. Both parts translate identically in X, so one
# base-pose set difference covers every angle of the ideal kinematic mapping.
source=M/'reports/distal-subset.scad';dest=source.with_suffix('.stl')
source.write_text('use <../rehber_slip_clutch.scad>\nuse <../../v20-helical-drive/rehber_helical_drive.scad>\ndifference(){intersection(){output21(0);translate([0,21.9,0])cube([60,30,20]);}yoke(0);}\n')
if dest.exists():dest.unlink()
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),str(source)],env=env,capture_output=True,text=True,timeout=90)
(M/'reports/distal-subset.log').write_text(p.stdout+p.stderr)
assert p.returncode==0 and 'ERROR:'not in p.stderr and dest.exists(),p.stderr
witness=trimesh.load_mesh(dest,process=False)
assert np.allclose(witness.triangles[:,:,1],21.9,atol=1e-6,rtol=0)
assert all(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))>0 for t in witness.triangles)
out={'status':'MESH_ENVELOPE_DISTAL_SUBSET_AND_FORCE_ASSUMPTION_AUDIT','pilot_native_checks':45,'additional_native_subset_check':1,'closed_aggregate_outer_bounds_mm':bounds.tolist(),'distal_output_contained_in_v20_yoke_continuous_ideal_X_translation':True,'distal_claim_strictly_Y_above_mm':21.9,'subset_remainder_is_only_rail_boundary_face_Y_mm':21.9,'subset_witness_all_triangles_planar':True,'firmware_absolute_slider_offset_and_post_slip_rehoming_unqualified':True,'spring_area_moment_I_mm4':I,'independent_spring_deflection_mm':deflection,'independent_nominal_spring_stress_MPa':stress,'independent_rigid_gravity_hold_N':required,'nominal_sliding_target_N':.25,'project_sensitivity_range_N':[low,high],'sensitivity_satisfies_hold_and_force_target':False,'CAD_candidate_accepted_as_calibrated_force_limiter':False,'force_measurement_friction_material_root_retention_and_passive_hold_pending':True,'physical_test':False,'full354_fit':False,'total_mass_measured':False,'goal_complete':False,'parts':parts,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'check.json',O/'build-check.json',source,R/'mechanical/v19-collar-flanges/stl/closed_body.stl',R/'mechanical/v20-helical-drive/rehber_helical_drive.scad']}}
(O/'independent-check.json').write_text(json.dumps(out,indent=2)+'\n');print('Closed envelope,10 meshes, distal subset and force assumptions verified; force qualification FAILED/PENDING.')
