import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,re,hashlib,subprocess
from concurrent.futures import ThreadPoolExecutor
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/rear-rf-main';M=R/'mechanical/v27-rear-rf';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();native=json.loads((O/'native-check.json').read_text());lower=json.loads((R/'hardware/v10/research/lowered-main-datum/datum-check.json').read_text());assert lower['conservative_board_slab_mm']==[1.96,2.54]
# All11F bodies use an UNQUALIFIED1.35mm assembled-height ceiling. The union
# 2.26..3.89 contains every such body for all .30..50 thickness/1.96..2.04 bottoms.
lines=['// Unqualified 1.35mm F-height SCREEN, not supplier maximum or full assembly.', 'use <../v25-health-under-battery/health_aux.scad>', 'use <../v24-moving-pcb/moving_pcb_reservations.scad>', 'use <../v23-dynamic-flex/carrier-port.scad>', 'use <../v23-dynamic-flex/rehber_dynamic_flex.scad>', 'use <../v22-input-feedback/rehber_input_feedback.scad>', 'use <../v21-slip-clutch/rehber_slip_clutch.scad>', 'use <../v20-helical-drive/rehber_helical_drive.scad>', 'use <../v19-collar-flanges/rehber_collar_flanges.scad>', 'use <../v16-servo-spec/rehber_servo_spec.scad>', 'angle=0;probe=0;','module front27(){']
for q in native['current_changed12_geometry']:
 if q['face']!='F':continue
 x,y,X,Y=q['courtyard_body_XY_mm'];lines+=['// '+q['ref'],f'translate([{x},{y},2.26])cube([{X-x},{Y-y},1.63]);']
lines+=['}', 'module RF27(){translate([25.9,5.9,.51])cube([12.2,11.2,1.53]);}', 'module moving27(){pose20(angle){moving24(true);ported23();camera();glass();cam();}guard(angle);flex23(angle);}', 'if(probe==0){color([.1,.6,.4])front27();color([.8,.2,.5])RF27();color([.4,.4,.4,.15])fixed25();color([.3,.5,.8,.2])moving27();}', 'if(probe==1)intersection(){front27();fixed25();}', 'if(probe==2)intersection(){front27();battery25();}', 'if(probe==3)intersection(){front27();servo();}', 'if(probe==4)intersection(){RF27();fixed25();}', 'if(probe==5)intersection(){front27();moving27();}', 'if(probe==6)intersection(){front27();union(){input_sweep21();output_sweep21();electronics22();}}']
scad=M/'rear_rf_parts.scad';scad.write_text('\n'.join(lines)+'\n');sources={Path(__file__),O/'native-check.json',R/'hardware/v10/research/lowered-main-datum/datum-check.json',scad};pending=[scad]
while pending:
 p=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',p.read_text())+re.findall(r'import\("([^"\n]+)"',p.read_text()):
  q=(p.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q) if q.suffix=='.scad' else None
initial={str(p.relative_to(R)):sha(p) for p in sorted(sources)};env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'};out=O/'height-probes';out.mkdir(exist_ok=True)
jobs=[('front_case',1,0),('front_battery',2,0),('front_servo',3,0),('RF_case',4,0),('front_clutch_and_Hall',6,0)]+[(f'front_moving_{a}',5,a) for a in [0,22.5,45]]
def run(job):
 name,probe,angle=job;target=out/(name+'.stl')
 if target.exists():target.unlink()
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'probe={probe}','-D',f'angle={angle}',str(scad)],env=env,capture_output=True,text=True,timeout=300);log=p.stdout+p.stderr;(out/(name+'.log')).write_text(log);assert 'ERROR:'not in log,log
 if p.returncode==1 and'Current top level object is empty.'in log:assert not target.exists();volume=0.;state='EMPTY_RESERVATION_INTERSECTION'
 else:assert not p.returncode and target.exists(),log;volume=abs(float(trimesh.load_mesh(target,process=False).volume));state='UNRESOLVED_RESERVATION_OVERLAP'if volume>1e-6 else'CONTACT_UNQUALIFIED'
 row={'probe':name,'angle_deg':angle,'state':state,'volume_mm3':volume};print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
(O/'height-check.json').write_text(json.dumps({'status':'NATIVE_REAR_RF_AND11_F_PARTS_CONDITIONAL_HEIGHT_SCREEN','F_refs':sorted(q['ref'] for q in native['current_changed12_geometry']if q['face']=='F'),'F_mounted_height_ceiling_mm':1.35,'height_ceiling_is_project_screen_NOT_qualified_vendor_maximum':True,'all11_height_qualification_pending':True,'F_swept_Z_envelope_mm':[2.26,3.89],'B_RF_swept_Z_envelope_mm':[.51,2.04],'RF_height_screen_mm':1.45,'results':results,'probes_not_continuous_motion_or_all295_heights':True,'old_dynamic_FPC_material_failure_NOT_overridden':True,'supports_routing_RF_totalmass_runtime_and_safety_not_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':initial},indent=2)+'\n')
