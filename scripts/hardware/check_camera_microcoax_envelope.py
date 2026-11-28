import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native collision queries for the dynamic-only microcoax group envelope."""
from pathlib import Path
import os,json,re,hashlib,subprocess,math
from concurrent.futures import ThreadPoolExecutor
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-microcoax-study';M=R/'mechanical/v33-camera-microcoax'
assert not(O/'review-manifest.json').exists();study=json.loads((O/'study.json').read_text())
scad=M/'microcoax_envelope.scad';scad.write_text('''// Dynamic section ONLY. Tails, terminations and strain relief are absent.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;
function tag33(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module coil33(a=angle){assert(a==0||a==11.25||a==22.5||a==33.75||a==45);import(str("stl/coil_",tag33(a),".stl"));}
if(probe==0){color([.1,.6,.7])coil33();color([.5,.5,.5,.2])fixed25();color([.8,.3,.2,.25])pose(angle)camera();}
if(probe==1)intersection(){coil33();pose(angle)camera();}
if(probe==2)intersection(){coil33();fixed25();}
''')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sources={Path(__file__),O/'study.json',scad};pending=[scad]
for row in study['meshes']:
 f=R/row['path'];assert sha(f)==row['SHA256'];sources.add(f)
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)}
out=O/'collision-probes';out.mkdir(exist_ok=True)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 angle,probe,label=job;f=out/(label+'_'+str(angle).replace('.','p')+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'angle={angle}','-D',f'probe={probe}',str(scad)],env=env,capture_output=True,text=True,timeout=240)
 log=q.stdout+q.stderr;(f.with_suffix('.log')).write_text(log)
 assert 'ERROR:'not in log and "Can't open"not in log,(label,angle,log)
 if q.returncode==1 and'Current top level object is empty.'in log:
  assert not f.exists();status='EMPTY_RESERVATION_INTERSECTION';vol=0.
 else:
  assert q.returncode==0 and f.exists(),log
  mesh=trimesh.load_mesh(f,process=True);vol=abs(float(mesh.volume))
  assert math.isfinite(vol)
  status='POSITIVE_RESERVATION_COLLISION'if vol>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
 row={'angle_deg':angle,'target':label,'status':status,'volume_mm3':round(vol,9)}
 print(json.dumps(row),flush=True);return row
jobs=[(a,n,label)for a in [0.,11.25,22.5,33.75,45.]for n,label in [(1,'preserved_full_camera_box'),(2,'fixed_case')]]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
collisions=[q for q in results if q['status']=='POSITIVE_RESERVATION_COLLISION']
assert collisions,'Unexpected clearance: still no acceptance without tails/ports/material qualification'
report={'status':'MICROCOAX_DYNAMIC_RESERVATION_NOT_ADOPTED_CAMERA_OR_CASE_COLLISIONS_REMAIN',
 'results':results,'positive_reservation_collisions':len(collisions),'query_count':len(results),
 'camera_box_is_preserved_21p2x12p5x5p3_reservation_NOT_exact_selected_module_mesh':True,
 'full_angle_continuous_collision_proof_NOT_claimed':True,
 'tails_contacts_clamps_other_moving_mechanisms_ampacity_and_actual_assembly_life_NOT_proven':True,
 'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
