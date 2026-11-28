import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Supplemental whole moving-board/camera/glass fixed-scene queries at new datum."""
from pathlib import Path
import os,json,hashlib,re,subprocess,math
from concurrent.futures import ThreadPoolExecutor
import trimesh,numpy as np
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';M=R/'mechanical/v38-guard-fit-mount';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
scad=M/'fixed_scene_audit.scad';scad.write_text('''use <guard_fit_mount.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <guard_seam.scad>
angle=0;probe=1;$fn=48;
if(probe==1)intersection(){pose(angle){moving38();camera38();glass();}union(){fixed25();servo();battery25();}}
if(probe==2)intersection(){pose(angle)moving38();guard38(angle);}
if(probe==3)guard38(angle);
''')
sources={Path(__file__),scad,O/'build-check.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};out=O/'fixed-scene-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
jobs=[('PCB_camera_glass_fixed_'+str(a),1,a)for a in [0.,22.5,45.]]+[('PCB_guard_'+str(a),2,a)for a in [11.25,33.75]]+[('guard_mesh_'+str(a),3,a)for a in [0.,22.5,45.]]
def run(job):
 label,probe,a=job;f=out/(label+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','--export-format','binstl','-o',str(f),'-D',f'probe={probe}','-D',f'angle={a}',str(scad)],env=env,capture_output=True,text=True,timeout=300);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert 'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:assert not f.exists();status='EMPTY_RESERVATION_INTERSECTION';v=0.
 else:
  assert q.returncode==0 and f.exists(),(label,log)
  mesh=trimesh.load_mesh(f,process=True);v=abs(float(mesh.volume));assert math.isfinite(v);status='UNRESOLVED_RESERVATION_OVERLAP'if v>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
  if probe==3:
   assert mesh.is_watertight and mesh.is_winding_consistent
   if a==0:assert np.all(mesh.bounds[0]>=-1e-5)and np.all(mesh.bounds[1]<=[47.00001,41.00001,9.85001])
   status='EXPORTED_ADDITIVE_SEAM_GUARD_CANDIDATE'
 extra={'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'bounds_mm':mesh.bounds.tolist(),'closed_envelope_export_numeric_tolerance_mm':1e-5,'manufacturing_tolerances_NOT_qualified':True}if probe==3 else{}
 row={'label':label,'angle_deg':a,'status':status,'volume_mm3':round(v,9),**extra};print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
(O/'fixed-scene-check.json').write_text(json.dumps({'status':'FORWARD_MOUNT_ADDITIONAL_FIXED_SCENE_AND_GUARD_QUERIES_NOT_FULL_SAFETY_PROOF','results':results,'source_sha256':initial,'physical_test':False,'goal_complete':False},indent=2)+'\n')
