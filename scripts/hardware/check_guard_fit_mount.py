import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native carrier component exports and selected interface/collision queries."""
from pathlib import Path
import os,json,hashlib,re,subprocess,math
from concurrent.futures import ThreadPoolExecutor
import trimesh,numpy as np
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';M=R/'mechanical/v38-guard-fit-mount';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();scad=M/'guard_fit_mount.scad'
sources={Path(__file__),O/'build-check.json',scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
wire=R/'hardware/v10/research/camera-carrier-deck/coil-profile.json';sources.add(wire)
for row in json.loads(wire.read_text())['meshes']:
 f=R/row['path'];assert sha(f)==row['SHA256'];sources.add(f)
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};out=O/'native-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def components(mesh):
 parent=list(range(len(mesh.faces)));edges={}
 def root(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 for i,face in enumerate(mesh.faces):
  for a,b in zip(face,np.roll(face,-1)):
   key=tuple(sorted((int(a),int(b))))
   if key in edges:parent[root(i)]=root(edges[key])
   else:edges[key]=i
 return len({root(i)for i in range(len(parent))})
def run(job):
 label,part,probe,angle=job;f=out/(label+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'part="{part}"','-D',f'probe={probe}','-D',f'angle={angle}',str(scad)],env=env,capture_output=True,text=True,timeout=300);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log)
 assert 'ERROR:'not in log,(label,log)
 warnings=[line for line in log.splitlines()if 'WARNING:'in line]
 if warnings:assert probe!=0 and all('not be a valid 2-manifold'in line for line in warnings),(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:assert not f.exists();status='EMPTY_RESERVATION_INTERSECTION';volume=0.;extra={}
 else:
  assert q.returncode==0 and f.exists(),(label,log)
  mesh=trimesh.load_mesh(f,process=True);volume=abs(float(mesh.volume));assert math.isfinite(volume)
  status='EXPORTED_CANDIDATE_PART'if probe==0 else'SURFACE_OR_NON_MANIFOLD_CONTACT_UNQUALIFIED'if warnings else'UNRESOLVED_RESERVATION_OVERLAP'if volume>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
  extra={'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'edge_connected_components':components(mesh),'bounds_mm':mesh.bounds.tolist()}if probe==0 else{}
 if probe==21:status='ADDED_SEAM_VOLUME_PROXY'
 if probe==14:status='CONTACT_AREA_UNIT_HEIGHT_PROXY';extra={'contact_area_mm2':round(volume,9),'extrusion_for_area_mm':1.0}
 row={'label':label,'part':part,'probe':probe,'angle_deg':angle,'status':status,'volume_mm3':None if warnings else round(volume,9),'native_warnings':warnings,**extra};print(json.dumps(row),flush=True);return row
jobs=[(part,part,0,0.)for part in ['polymer','steel','insulation','frame_bond','camera_bond','spacers','PCB_bond','carrier']]
jobs +=[(label,'none',probe,a)for label,probe,a in [('PCB',1,0.),*[('coil_'+str(a),2,a)for a in [0.,11.25,22.5,33.75,45.]],*[('case_'+str(a),3,a)for a in [0.,22.5,45.]],('camera',4,0.),('retained_hinge_core_difference',5,0.),('cam',6,0.),('pin',7,0.),('servo_battery',8,0.),('glass',9,0.),*[('guard_'+str(a),10,a)for a in [0.,22.5,45.]],('guard_backing_loss_witness',11,0.),*[('PCB_guard_'+str(a),12,a)for a in [0.,22.5,45.]],*[('camera_guard_'+str(a),13,a)for a in [0.,22.5,45.]],('PCB_bond_contact_area_unit_height',14,0.),*[('PCB_camera_coil_'+str(a),15,a)for a in [0.,11.25,22.5,33.75,45.]],*[('native_main_'+str(a),16,a)for a in [0.,22.5,45.]],*[('guard_outside_moving_bond_'+str(a),17,a)for a in [0.,11.25,22.5,33.75,45.]],*[('guard_outside_fixed_bond_'+str(a),18,a)for a in [0.,22.5,45.]],*[('original_guard_removed_'+str(a),20,a)for a in [0.,22.5,45.]],*[('seam_added_'+str(a),21,a)for a in [0.,22.5,45.]]]]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'FORWARD_MOUNT_NATIVE_GUARD_FIT_SCREEN_NOT_STRENGTH_OR_COMPLETE_FIT','results':results,'part_export_count':8,'selected_query_count':len(results)-8,'component_tests_use_native_STL_edge_adjacency_not_material_bond_strength':True,'volumes_are_not_measured_weights':True,'material_densities_grades_adhesives_dielectrics_AND_force_life_safety_NOT_qualified':True,'PCB_camera_FPC_mount_Z_and_height_proxies_NOT_qualified':True,'main_native_board_cut_host_cable_leads_and_routing_NOT_modified':True,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
