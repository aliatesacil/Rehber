import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native Boolean pilot and continuous cam/follower/port geometric bounds."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,subprocess,json,math,hashlib
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';O=R/'hardware/v10/research/helical-drive';O.mkdir(exist_ok=True)
cli='/tmp/rehber-build-tools/kicad/usr/bin/openscad';env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
inputs=[M/'rehber_helical_drive.scad',M/'probe.scad',M/'stl/cam.stl',M/'stl/yoke.stl',M/'stl/carrier-final.stl',R/'mechanical/v19-collar-flanges/stl/carrier.stl',R/'mechanical/v19-collar-flanges/stl/fixed.stl',R/'mechanical/v16-servo-spec/stl/keeper_left.stl',R/'mechanical/v16-servo-spec/stl/keeper_right.stl',Path(__file__)]
inputs += [R/'mechanical'/rel for rel in ['v19-collar-flanges/rehber_collar_flanges.scad','v16-servo-spec/rehber_servo_spec.scad','v11/rehber_mini.scad','v11/components.scad']]
initial={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in inputs}
def components(mesh):
 parent=list(range(len(mesh.faces)))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 owners={}
 for i,face in enumerate(mesh.faces):
  for a,b in [(face[0],face[1]),(face[1],face[2]),(face[2],face[0])]:
   key=tuple(sorted([int(a),int(b)]))
   if key in owners:parent[root(i)]=root(owners[key])
   else:owners[key]=i
 return len({root(i)for i in range(len(parent))})
meshes={n:trimesh.load_mesh(M/'stl'/(n+'.stl'))for n in ['cam','yoke','carrier-final']}
topology={n:{'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'connected_components':components(m),'watertight':bool(m.is_watertight)}for n,m in meshes.items()}
assert all(v['connected_components']==1 and v['watertight']for v in topology.values()),topology
def run(job):
 probe,angle=job;name=f'p{probe}_{angle}'.replace('.','p');dest=M/'reports'/(name+'.stl')
 if dest.exists():dest.unlink()
 r=subprocess.run([cli,'-o',str(dest),'-D',f'probe={probe}','-D',f'angle={angle}',str(M/'probe.scad')],env=env,capture_output=True,text=True,timeout=90);(M/'reports'/(name+'.log')).write_text(r.stdout+r.stderr)
 assert 'ERROR:'not in r.stderr,(name,r.stderr[-1200:])
 if r.returncode==1 and 'Current top level object is empty.'in r.stderr:
  assert not dest.exists();volume=0.;status='EMPTY'
 else:
  assert r.returncode==0 and dest.exists(),(name,r.stderr[-1200:]);witness=trimesh.load_mesh(dest);volume=abs(float(witness.volume));status='ZERO_DEPTH_CONTACT'if volume<1e-7 else'POSITIVE_COLLISION'
 if 'WARNING:'in r.stderr:
  # This is an intentional zero-thickness witness against the OEM BOX datum,
  # never a manufacturing solid or a verified physical slider attachment.
  assert probe==3 and status=='ZERO_DEPTH_CONTACT' and np.allclose(witness.vertices[:,2],9.45,atol=1e-6),(name,r.stderr[-1200:])
  status='SERVO_ENVELOPE_DATUM_SURFACE_ONLY_UNQUALIFIED'
 print(name,status,volume,flush=True)
 return {'probe':probe,'angle_deg':angle,'status':status,'intersection_mm3':volume,'native_surface_witness_warning':('WARNING:'in r.stderr)}
angles=[0,11.25,22.5,33.75,45]
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(run,[(p,a)for p in range(11)for a in angles]))
failed=[v for v in rows if v['status']=='POSITIVE_COLLISION']
# The hulls cover chordal paths. Inflated tool polyhedra have conservative
# inradius>=90% nominal sphere radius; arc sagitta is bounded independently.
travel=3*math.pi/4
slot_sagitta=1.35*(1-math.cos(math.radians(1.25)))
follower_clearance=.17*.9-.125-slot_sagitta
distal_r=math.hypot(25.1-21.9,7.9-6.35)
port_sagitta=distal_r*(1-math.cos(math.radians(2.5)))
port_clearance=.075*.9-port_sagitta
assert follower_clearance>.027 and port_clearance>.05
# Prefix sections excluded from the relief tool cannot reach the parent's
# frontmostY=24.05 at any angle. Check all trig extrema of each box vertex.
prefix_boxes=[([33.25,8,9.45],[34.75,18.95,9.55]),([33.25,18.8,7.8],[34.75,18.95,9.55]),([33.25,18.8,7.8],[34.75,21.9,7.9])]
max_y=-math.inf
for lo,hi in prefix_boxes:
 for y in [lo[1],hi[1]]:
  for z in [lo[2],hi[2]]:
   a,b=y-25.1,z-6.35;ts=[0.,math.pi/4];s=math.atan2(b,a);ts += [s+k*math.pi for k in range(-2,3)if 0<=s+k*math.pi<=math.pi/4]
   max_y=max(max_y,*[25.1+a*math.cos(t)+b*math.sin(t)for t in ts])
assert max_y<24.0
old=trimesh.load_mesh(R/'mechanical/v19-collar-flanges/stl/carrier.stl');removed=float(old.volume-meshes['carrier-final'].volume);assert removed>=0
d={'status':'HELICAL_CAM_NOMINAL_PILOT_NOT_PHYSICAL_ACTUATOR','angles_deg':angles,'Boolean_checks':len(rows),'positive_collisions':failed,'results':rows,'topology':topology,'stroke_for45_deg_mm':travel,'servo_catalog_stroke_mm':9,'cam_advance_mm_per_radian':3,'follower_diameter_mm':.25,'slot_nominal_diameter_mm':.34,'continuous_cam_follower_nominal_min_clearance_bound_mm':follower_clearance,'continuous_port_nominal_min_clearance_bound_mm':port_clearance,'excluded_yoke_prefix_max_inverse_Y_mm':max_y,'parent_carrier_min_Y_mm':24.05,'fixed_servo_body_position_unchanged':True,'exact_servo_slider_attachment_measured':False,'force_limiter_implemented':False,'unpowered_hold_verified':False,'clutch_force_target_N_not_safety_threshold':.25,'corresponding_nominal_output_torque_target_mNm':.25*3,'rigid_gravity_design_case_mNm':.420705,'remaining_torque_for_FPC_friction_other_losses_mNm':.75-.420705,'cam_and_yoke_mass_g_at_assumed8g_per_cm3':(meshes['cam'].volume+meshes['yoke'].volume)*.008,'carrier_removed_volume_mm3':removed,'complete_mass_budget_reconciled':False,'assembly_and_retention_qualified':False,'all354_body_fit':False,'pinch_force_qualified':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
assert all(hashlib.sha256((R/f).read_bytes()).hexdigest()==sha for f,sha in initial.items())
(O/'pilot-check.json').write_text(json.dumps(d,indent=2)+'\n');print('COMPLETE',len(rows),'checks;',len(failed),'positive collisions.',flush=True)
