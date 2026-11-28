import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check the folded candidate against fixed case and native host height reservations."""
from pathlib import Path
import os,json,hashlib,re,subprocess,math
from concurrent.futures import ThreadPoolExecutor
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-vertical-mech-'+k.lower())
import pcbnew as p,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vertical-esim';M=R/'mechanical/v40-vertical-esim';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();scad=M/'vertical_esim.scad';source=M/'mechanical_probes.scad';host=O/'host/rehber-v41-esim-host.kicad_pcb';b=p.LoadBoard(str(host));lines=['use <vertical_esim.scad>','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','probe=0;hostF=2.4;part="none";','module mainparts40(){']
for f in b.GetFootprints():
 if f.GetReference()=='J2001':continue # intentional solder-lap contact handled separately
 side=f.GetLayer();gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==(p.F_CrtYd if side==p.F_Cu else p.B_CrtYd)]
 if not gs:gs=[f.GetBoundingBox(False,False)]
 x=min(p.ToMM(q.GetLeft())-100 for q in gs);y=min(p.ToMM(q.GetTop())-100 for q in gs);X=max(p.ToMM(q.GetRight())-100 for q in gs);Y=max(p.ToMM(q.GetBottom())-100 for q in gs)
 if X<20 or x>26 or Y<2 or y>20:continue
 # A broad5mm height screen only. No claim that all remaining parts are sourced
 # or fit; this query checks new card/flex against plausible host reservations.
 zlo,zhi=(2.26,7.54)if side==p.F_Cu else(-3.04,2.04);lines += ['// '+f.GetReference(),f'translate([{x},{y},{zlo}])cube([{X-x},{Y-y},{zhi-zlo}]);']
lines+=['}','if(probe==1)intersection(){mod40();fixed25();}','if(probe==2)intersection(){mod40();union(){servo();battery25();aux25();}}','if(probe==3)intersection(){mod40();mainparts40();}','if(probe==4)intersection(){flexbody40(hostF);union(){fixed25();servo();battery25();aux25();mainparts40();}}','if(probe==5)intersection(){union(){holder40();caps40();}union(){mod40();battery25();servo();aux25();mainparts40();}}','if(probe==6)intersection(){difference(){union(){holder40();caps40();}translate([20,0,0])cube([4,20,1.001]);}fixed25();}','if(part=="module")mod40();if(part=="flex")flexbody40(hostF);if(part=="holder"){holder40();caps40();}']
source.write_text('\n'.join(lines)+'\n');sources={Path(__file__),source,scad,host,O/'link-check.json'};pending=[source,scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};out=O/'mechanical-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,z,part=job;file=out/(label+'.stl')
 if file.exists():file.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(file),'-D',f'probe={probe}','-D',f'hostF={z}','-D',f'part="{part}"',str(source)],capture_output=True,text=True,env=env,timeout=300);log=q.stdout+q.stderr;file.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:state='EMPTY_RESERVATION_INTERSECTION';v=0.;extra={};assert not file.exists()
 else:
  assert q.returncode==0 and file.exists(),(label,log);m=trimesh.load_mesh(file,process=True);v=abs(float(m.volume));state='EXPORTED_CANDIDATE'if probe==0 else'UNRESOLVED_RESERVATION_OVERLAP';extra={'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'bounds_mm':m.bounds.tolist()}
 row={'label':label,'probe':probe,'hostF':z,'status':state,'volume_mm3':round(v,9),**extra};print(json.dumps(row),flush=True);return row
jobs=[('card_case',1,2.4,'none'),('card_servo_cell_health',2,2.4,'none'),('card_native_host',3,2.4,'none'),*[('flex_'+str(z),4,z,'none')for z in [2.26,2.4,2.54]],('holder_parts',5,2.4,'none'),('holder_case_except_root',6,2.4,'none'),('module_export',0,2.4,'module'),('holder_export',0,2.4,'holder'),*[('flex_export_'+str(z),0,z,'flex')for z in [2.26,2.4,2.54]]]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
# Conservative all-angle separation for modeled rigid camera/PCB/carrier boxes.
motion_file=R/'hardware/v10/research/main-camera-reservation/build-check.json';motion=json.loads(motion_file.read_text());mins=[]
for q in motion['prisms']:
 vals=[]
 for y in [q['lo'][1],q['hi'][1]]:
  for z in [q['lo'][2],q['hi'][2]]:
   a=y-25.1;bb=z-6.35;angles=[0,math.pi/4]
   for k in range(-2,3):
    t=math.atan2(-bb,a)+k*math.pi
    if 0<=t<=math.pi/4:angles.append(t)
   vals.extend(25.1+a*math.cos(t)-bb*math.sin(t)for t in angles)
 mins.append(min(vals))
maxY=max(r['bounds_mm'][1][1]for r in results if r['probe']==0);gap=min(mins)-maxY;assert gap>.2
assert all(sha(R/f)==h for f,h in initial.items());initial[str(motion_file.relative_to(R))]=sha(motion_file)
report={'status':'VERTICAL_CARD_FOLDED_LINK_AND_HOLDER_RESERVATION_SCREEN_NOT_RETENTION_OR_FAB_APPROVAL','results':results,'all8_intersection_queries_empty':all(q['status']=='EMPTY_RESERVATION_INTERSECTION'for q in results if q['probe']),'five_exports_closed_and_consistent':all(q['watertight']and q['winding_consistent']for q in results if not q['probe']),'continuous_0to45_rigid_camera_box_min_Y_mm':min(mins),'new_assembly_max_Y_mm':maxY,'rigid_camera_axis_separation_mm':gap,'guard_material_folding_cable_host_leads_and_real_height_tolerances_NOT_qualified':True,'holder_root_case_contact_intentionally_excluded_below_Z_mm':1.001,'host5mm_height_prisms_are_project_screen_NOT_vendor_maxima':True,'host_lap_contact_is_intentional_main_PCB_plane_NOT_collision_tested_against_bonded_flex':True,'full_native_main_slab_camera_interferences_NOT_changed':True,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
