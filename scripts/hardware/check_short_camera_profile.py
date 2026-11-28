import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare a shaped candidate and the retained old box against shifted dynamic coil."""
from pathlib import Path
import os,json,re,hashlib,subprocess,math
from concurrent.futures import ThreadPoolExecutor
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/ov5640-short-module';M=R/'mechanical/v34-short-camera-profile'
assert not(O/'review-manifest.json').exists();profile=json.loads((O/'profile.json').read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sources={Path(__file__),O/'profile.json'};scad=M/'short_camera_profile.scad';sources.add(scad);pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
coil_study=R/'hardware/v10/research/camera-microcoax-study/study.json';sources.add(coil_study)
for row in json.loads(coil_study.read_text())['meshes']:
 f=R/row['path'];assert sha(f)==row['SHA256'];sources.add(f)
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)}
out=O/'collision-probes';out.mkdir(exist_ok=True)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 angle,probe,label=job;f=out/(label+'_'+str(angle).replace('.','p')+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'angle={angle}','-D',f'probe={probe}',str(scad)],env=env,capture_output=True,text=True,timeout=240)
 log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log)
 assert 'ERROR:'not in log and "Can't open"not in log,(label,angle,log)
 if q.returncode==1 and'Current top level object is empty.'in log:
  assert not f.exists();status='EMPTY_RESERVATION_INTERSECTION';vol=0.
 else:
  assert q.returncode==0 and f.exists(),log
  mesh=trimesh.load_mesh(f,process=True);vol=abs(float(mesh.volume));assert math.isfinite(vol)
  status='POSITIVE_RESERVATION_COLLISION'if vol>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
 row={'angle_deg':angle,'target':label,'status':status,'volume_mm3':round(vol,9)};print(json.dumps(row),flush=True);return row
jobs=[(a,n,label)for a in [0.,11.25,22.5,33.75,45.]for n,label in [(1,'conditional_shaped_camera'),(2,'preserved_old_camera_box'),(3,'fixed_case')]]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
assert all(q['status']=='EMPTY_RESERVATION_INTERSECTION'for q in results if q['target']=='conditional_shaped_camera')
assert all(q['status']=='POSITIVE_RESERVATION_COLLISION'for q in results if q['target']=='preserved_old_camera_box')
report={'status':'CONDITIONAL_SHAPED_CAMERA_COIL_CLEARANCE_ONLY_NOT_MATING_OR_DEVICE_FIT','results':results,'query_count':len(results),'empty_intersections':sum(q['status']=='EMPTY_RESERVATION_INTERSECTION'for q in results),'positive_collisions':sum(q['status']=='POSITIVE_RESERVATION_COLLISION'for q in results),'old_camera_reservation_comparison_retained':True,'current_B_socket_NOT_connected_to_flat_profile':True,'host_port_still_outside_body':True,'PCB_carrier_other_moving_parts_full_angle_tolerances_force_life_mass_and_actual_camera_NOT_qualified':True,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
