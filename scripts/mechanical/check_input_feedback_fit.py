import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native macro/envelope collisions for candidate input magnet and sensors."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,os,json,hashlib,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v22-input-feedback';O=R/'hardware/v10/research/input-feedback-fit';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__),M/'rehber_input_feedback.scad',M/'probe.scad',R/'mechanical/v21-slip-clutch/rehber_slip_clutch.scad',R/'mechanical/v20-helical-drive/stl/carrier-final.stl']+list((M/'stl').glob('*.stl'));initial={str(p.relative_to(R)):sha(p)for p in files}
meshes={p.stem:trimesh.load_mesh(p)for p in(M/'stl').glob('*.stl')};assert len(meshes)==10
assert all(m.is_watertight and m.is_winding_consistent and m.volume>0 and (m.area_faces>1e-12).all()for m in meshes.values())
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
allowed={5:[7.5],20:[6.4],21:[6.45],22:[7.35]}
def run(job):
 probe,angle=job;tag=f'p{probe}_{angle}'.replace('.','p');dest=M/'reports'/(tag+'.stl')
 if dest.exists():dest.unlink()
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),'-D',f'probe={probe}','-D',f'angle={angle}',str(M/'probe.scad')],env=env,capture_output=True,text=True,timeout=90);(M/'reports'/(tag+'.log')).write_text(p.stdout+p.stderr)
 assert 'ERROR:'not in p.stderr,(tag,p.stderr)
 if p.returncode==1 and'Current top level object is empty.'in p.stderr:assert not dest.exists();state='EMPTY'
 else:
  assert p.returncode==0 and dest.exists(),(tag,p.stderr);w=trimesh.load_mesh(dest,process=False)
  assert probe in allowed,(tag,'UNEXPECTED INTERSECTION',w.bounds.tolist())
  assert all(any(np.allclose(t[:,2],z,atol=1e-6,rtol=0)for z in allowed[probe])for t in w.triangles),(tag,w.bounds.tolist());state='PLANNED_BOND_INTERFACE_ONLY_UNQUALIFIED'
 if 'WARNING:'in p.stderr:assert state=='PLANNED_BOND_INTERFACE_ONLY_UNQUALIFIED',(tag,p.stderr)
 print(tag,state,flush=True);return{'probe':probe,'angle_deg':angle,'status':state}
jobs=[(p,0)for p in range(14)]+[(p,a)for p in [14,15,16,17]for a in [0,11.25,22.5,33.75,45]]+[(p,0)for p in range(18,24)]
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(run,jobs))
assert len(rows)==40
# Bare PCB interface2.75;all new fixed reservations end3.25. The previously
# audited rigid moving assembly has minZ3.65 throughout0..45;v20 removes material.
parent=json.loads((R/'hardware/v10/research/body-full354/independent-check.json').read_text())
native_gap=float(meshes['holder_sweep'].bounds[0,2]-meshes['sensors'].bounds[1,2])
assert abs(native_gap-1.95)<1e-6
nominal_bottom=float(meshes['magnet'].bounds[0,2]);maximum_bottom=float(meshes['magnet_max'].bounds[0,2])
assert abs(nominal_bottom-5.5)<1e-6 and abs(maximum_bottom-5.45)<1e-6
body=trimesh.load_mesh(R/'mechanical/v19-collar-flanges/stl/closed_body.stl');bounds=body.bounds.copy()
for m in meshes.values():bounds[0]=np.minimum(bounds[0],m.bounds[0]);bounds[1]=np.maximum(bounds[1],m.bounds[1])
assert np.allclose(bounds,[[0,0,0],[47,41,9.85]],atol=1e-6)
result={'status':'INPUT_MAGNET_HOLDER_AND_CONSERVATIVE_SENSOR_RESERVATION_PILOT_NOT_FULL358_FIT','native_checks':40,'results':rows,'unexpected_material_intersections':0,'closed_outer_bounds_mm':bounds.tolist(),'independent_input_stroke_X_mm':[30.5,39.5],'holder_full_sweep_covers_all_internal_parts':True,'holder_reservations_minZ_gap_mm':native_gap,'max_magnet_envelope_mm':[2.1,.8],'nominal_magnet_mm':[2,.7],'nominal_magnet_catalog_mass_g':.0167,'nominal_magnet_bottom_Z_mm':nominal_bottom,'maximum_magnet_bottom_Z_mm':maximum_bottom,'project_Z_active_points_mm':3,'project_magnetic_gap_mm':nominal_bottom-3.0,'maximum_magnet_envelope_gap_mm':maximum_bottom-3.0,'sensor_Z_active_X_mm':[32.75,37.25],'sensor_reservations_XY_mm':[2.3,2.3],'sensor_reservations_Z_mm':[2.75,3.25],'package_orientation_and_active_position_tolerances_qualified':False,'cup_wall_nominal_mm':.2,'cup_floor_mm':.2,'guide_neck_radial_nominal_gap_mm':.01,'guide_neck_native_facet_radial_lower_bound_mm':1.1*math.cos(math.pi/48)-1.09,'magnet_native_facet_radial_lower_bound_mm':1.1*math.cos(math.pi/48)-1.05,'material_density_not_selected':True,'cup_cap_potting_and_bonds_volume_mm3':sum(float(meshes[n].volume)for n in ['cup','cap','potting','seam','topbond']),'field_motor_steel_spring_and_frame_interaction_not_qualified':True,'retention_sealing_insertion_and_durability_physically_verified':False,'all358_other_components_FPC_mounts_and_wiring_fitted':False,'native_KiCad_footprints_moved':False,'firmware_changed':False,'physical_test':False,'total_mass_verified':False,'goal_complete':False,'parts':{n:{'bounds_mm':m.bounds.tolist(),'volume_mm3':float(m.volume)}for n,m in meshes.items()},'source_sha256':initial}
assert all(sha(R/f)==h for f,h in initial.items());(O/'check.json').write_text(json.dumps(result,indent=2)+'\n');print('DONE40 pilot checks;not a full358 fit or safety qualification.')
