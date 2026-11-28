import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent 0.6mm PCB accommodation screen; does not mutate reviewed PCB."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,json,math,re,hashlib,subprocess
import trimesh
from shapely.geometry import MultiPoint,box
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/thicker-main-core-screen';M=R/'mechanical/v47-thicker-main-core-screen'
O.mkdir(exist_ok=True);M.mkdir(exist_ok=True);D=O/'probes';D.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=R/'hardware/v10/research/host-core-cluster/mechanical-check.json';src=json.loads(source.read_text())
for name,digest in src['source_sha256'].items():assert sha(R/name)==digest,name
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json'
cam=[]
for c in json.loads(motion.read_text())['prisms']:
 corners=[(y-25.1,z-6.35)for y in[c['lo'][1],c['hi'][1]]for z in[c['lo'][2],c['hi'][2]]]
 radius=max(math.hypot(y,z)for y,z in corners)
 for n in range(45):
  ends=[(25.1+y*math.cos(t)-z*math.sin(t),6.35+y*math.sin(t)+z*math.cos(t))for y,z in corners for t in[n*math.pi/180,(n+1)*math.pi/180]]
  sweep=MultiPoint(ends).convex_hull.buffer((radius*(1-math.cos(math.pi/360))+1e-6)/math.cos(math.pi/64),resolution=16)
  cam.append((c['label'],n,c['lo'][0],c['hi'][0],sweep))
variants=[];jobs=[];sources={source,motion,Path(__file__).resolve()}
for name,b_shift,f_shift in [('F_anchor',-.2,0),('centre_anchor',-.1,.1),('B_anchor',0,.2)]:
 parts=[]
 for q in src['parts']:
  q=json.loads(json.dumps(q));shift=b_shift if q['side']=='B'else f_shift
  # Existing placement/process reserves preserved. Additional +/-0.10mm
  # thickness uncertainty is assigned only to the face not held by the datum.
  uncertainty=.10 if ((name=='F_anchor'and q['side']=='B')or(name=='B_anchor'and q['side']=='F'))else(.05 if name=='centre_anchor'else 0)
  q['lo'][2]+=shift-uncertainty;q['hi'][2]+=shift+uncertainty;parts.append(q)
 rows=[]
 for q in parts:
  yz=box(q['lo'][1],q['lo'][2],q['hi'][1],q['hi'][2]);best=min((math.hypot(max(xlo-q['hi'][0],q['lo'][0]-xhi,0),yz.distance(sweep)),label,n)for label,n,xlo,xhi,sweep in cam)
  rows.append({'ref':q['ref'],'certified_camera_gap_mm':best[0],'limiting_prism':best[1],'interval_degrees':[best[2],best[2]+1]})
 lines=['//0.6mm theoretical PCB accommodation; manufacturing/mount tolerances unqualified.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>','probe=0;$fn=48;','module core51(){']
 for q in parts:lines+=['//'+q['ref'],'translate('+json.dumps(q['lo'])+')cube('+json.dumps([b-a for a,b in zip(q['lo'],q['hi'])])+');']
 lines+=['}','if(probe==1)intersection(){core51();fixed25();}','if(probe==2)intersection(){core51();union(){servo();battery25();tray25();aux25();}}','if(probe==3)intersection(){core51();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){core51();union(){holder40();caps40();module43();}}']
 f=M/(name+'.scad');f.write_text('\n'.join(lines)+'\n');sources.add(f)
 variant={'name':name,'nominal_B_F_planes_mm':[2+b_shift,2.4+f_shift],'parts':parts,'camera_separation':rows,'all_camera_gaps_ge_0p2':all(q['certified_camera_gap_mm']>=.2 for q in rows)};variants.append(variant)
 for probe,label in [(1,'case'),(2,'servo_cell_health'),(3,'clutch_Hall'),(4,'merged_card_holder')]:jobs.append((name,probe,label,f))
def run(job):
 name,probe,label,f=job;out=D/(name+'-'+label+'.stl');out.unlink(missing_ok=True)
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D','probe='+str(probe),str(f)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180)
 log=p.stdout+p.stderr;out.with_suffix('.log').write_text(log);assert 'ERROR:'not in log and'WARNING:'not in log,(job,log)
 if p.returncode==1 and'Current top level object is empty.'in log:return {'variant':name,'query':label,'empty':True,'volume_mm3':0}
 assert p.returncode==0 and out.exists(),(job,log)
 mesh=trimesh.load_mesh(out,process=True)
 return {'variant':name,'query':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist(),'watertight':bool(mesh.is_watertight)}
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
for v in variants:
 v['fixed_queries']=[q for q in results if q['variant']==v['name']];v['all4_fixed_queries_empty']=all(q['empty']for q in v['fixed_queries']);v['local17_screen_pass']=v['all4_fixed_queries_empty']and v['all_camera_gaps_ge_0p2']
# Hash transitive SCAD dependencies too.
pending=[p for p in sources if p.suffix=='.scad']
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  p=(f.parent/rel).resolve();assert p.exists(),p
  if p not in sources:sources.add(p);pending.append(p)if p.suffix=='.scad'else None
report={'status':'THICKER_MAIN_CORE17_TOLERANCE_SCREEN_NOT_COMPLETE_ASSEMBLY','previous_goal_turn':'progress: identified actual manufacturer-specific thickness/core mismatch and recorded battery constraint','native_source_17_poses_retained':True,'new_PCB_nominal_thickness_mm':.6,'native_stack_arithmetic_core_mm':.354,'factory_approved_stack':False,'additional_thickness_uncertainty_mm':.1,'uncertainty_note':'Conservative additional allowance beyond v48 mounting/process margins; anchored face held, opposite face +/-0.1; centred faces +/-0.05 with shared error. Not measured process capability.','variants':variants,'continuous_checks':len(cam)*17*3,'continuous_sweep_method':'Convex hull of endpoint rectangles enlarged by analytic corner-arc sagitta +1nm using circumscribed buffer.','full_host_PCB_cut_height_flex_mass_force_life_runtime_vitals_NOT_verified':True,'PCB_files_modified':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in sorted(sources)}}
(O/'screen-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([{k:v[k]for k in ['name','nominal_B_F_planes_mm','all4_fixed_queries_empty','all_camera_gaps_ge_0p2','local17_screen_pass','fixed_queries']}for v in variants],indent=2))
