import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Clearance of populated merged placement, not solder/flex/holding/full device proof."""
from pathlib import Path
import os,json,re,math,hashlib,subprocess
from concurrent.futures import ThreadPoolExecutor
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/merged-mech-'+k.lower())
import pcbnew as p,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-placement';D=O/'card';M=R/'mechanical/v43-merged-sim-power';assert not(O/'review-manifest.json').exists();M.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=D/'unrouted.kicad_pcb';host=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb';solution=json.loads((O/'placement-solution.json').read_text());b=p.LoadBoard(str(source));rows=[]
def courts(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd;gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==layer]or[f.GetBoundingBox(False,False)]
 return[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)]
lines=['// Original15 component project-height screens. Both static flexes and holding NOT qualified.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','probe=0;part="none";$fn=48;','module orient43(){translate([21.65,2.0,3.0])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}','module card43(){orient43()cube([16,6,.4]);}','module parts43(){orient43(){']
for f in b.GetFootprints():
 x,y,X,Y=courts(f);h=solution['heights_mm'].get(f.GetReference(),.17);z=.4 if f.GetLayer()==p.F_Cu else-h;lines.append(f'// {f.GetReference()} conditional mounted-height {h}\ntranslate([{x},{y},{z}])cube([{X-x},{Y-y},{h}]);');rows.append({'ref':f.GetReference(),'face':b.GetLayerName(f.GetLayer()),'native_courtyard_mm':[x,y,X,Y],'mounted_height_screen_mm':h})
lines+=['}}','module module43(){card43();parts43();}','module host43(){'];hb=p.LoadBoard(str(host))
for f in hb.GetFootprints():
 x,y,X,Y=courts(f)
 if X<20 or x>25 or Y<1 or y>19:continue
 z,h=(2.26,.45 if f.GetReference()=='J2001'else 5.28)if f.GetLayer()==p.F_Cu else(-3.04,5.08);lines.append(f'// unchanged host {f.GetReference()}, project height bound\ntranslate([{x},{y},{z}])cube([{X-x},{Y-y},{h}]);')
lines+=['}','if(probe==1)intersection(){module43();fixed25();}','if(probe==2)intersection(){module43();union(){servo();battery25();tray25();aux25();}}','if(probe==3)intersection(){module43();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){module43();host43();}','if(probe==5)intersection(){module43();union(){holder40();caps40();}}','if(part=="module")module43();']
scad=M/'merged_sim_power.scad';scad.write_text('\n'.join(lines)+'\n');sources={Path(__file__),source,host,scad,O/'placement-solution.json',R/'hardware/v10/research/power-blade-prototype/height-research.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
out=O/'mechanical-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,part=job;file=out/(label+'.stl')
 if file.exists():file.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(file),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],env=env,capture_output=True,text=True,timeout=180);log=q.stdout+q.stderr;file.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:row={'label':label,'probe':probe,'empty':True,'volume_mm3':0}
 else:
  assert q.returncode==0 and file.exists(),(label,log);mesh=trimesh.load_mesh(file,process=True);row={'label':label,'probe':probe,'empty':False,'volume_mm3':abs(float(mesh.volume)),'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'bounds_mm':mesh.bounds.tolist()}
 print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('retained_case',1,'none'),('servo_cell_health',2,'none'),('clutch_Hall_sweeps',3,'none'),('native_host',4,'none'),('retained_holder_caps',5,'none'),('module_export',0,'module')]))
# Y bound for all0..45 rigid camera boxes and CAD guard primitives.
def rotated_min(points):
 values=[]
 for y,z in points:
  a=y-25.1;bb=z-6.35;angles=[0,math.pi/4]
  for k in range(-2,3):
   t=math.atan2(-bb,a)+k*math.pi
   if 0<=t<=math.pi/4:angles.append(t)
  values.extend(25.1+a*math.cos(t)-bb*math.sin(t)for t in angles)
 return min(values)
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';prisms=json.loads(motion.read_text())['prisms'];rigid=min(rotated_min([(y,z)for y in [q['lo'][1],q['hi'][1]]for z in [q['lo'][2],q['hi'][2]]])for q in prisms);sources.add(motion)
guard=R/'mechanical/v19-collar-flanges/rehber_collar_flanges.scad';seam=R/'mechanical/v38-guard-fit-mount/guard_seam.scad';g=guard.read_text();a={k:json.loads(re.search(r'\b'+k+r'=(\[\[.*?\]\]);',g).group(1))for k in ['A','B','BI']};sb=json.loads(re.search(r'seam_B38=(\[\[.*?\]\]);',seam.read_text()).group(1));guard_min=min(min(v[1]for v in a['A'])-.05,rotated_min([(v[1],v[2])for v in a['B']+a['BI']])-.05,rotated_min([(v[1],v[2]-.01)for v in sb])-.055,rotated_min([(sb[i][1],sb[i][2]-.03)for i in [4,5]])-.08);sources.update([guard,seam]);coil=[]
for tag in ['0p0','11p25','22p5','33p75','45p0']:
 f=R/('mechanical/v37-camera-carrier-deck/stl/coil_'+tag+'.stl');mesh=trimesh.load_mesh(f,process=False);coil.append({'pose':tag,'min_Y_mm':float(mesh.bounds[0][1]),'new_assembly_Y_gap_mm':float(mesh.bounds[0][1])-18.2});sources.add(f)
contacts=[]
for f in b.GetFootprints():
 if f.GetReference()!='J2002':continue
 for q in sorted(f.Pads(),key=lambda q:int(q.GetNumber())):
  pos=q.GetPosition();contacts.append({'pin':q.GetNumber(),'net':q.GetNetname(),'world_surface_XYZ_mm':[21.65,2+p.ToMM(pos.x)-100,3+p.ToMM(pos.y)-100]})
report={'status':'MERGED_17_REF_NOMINAL_RESERVATION_SCREEN_NOT_FLEX_HOLDING_OR_FULL_SYSTEM_PROOF','native_component_rows':rows,'results':results,'all5_fixed_queries_empty':all(q['empty']for q in results if q['probe']),'proper_rotation_determinant':1,'world_card_box_mm':[[21.65,2,3],[22.05,18,9]],'retained_holder_maxY_mm':18.2,'U3_height0p85_uses_existing_MPN0p8max_plus_unqualified0p05solder':True,'other_source_height_screens_NOT_lowered':True,'rigid_camera_0to45_Ymin_mm':rigid,'rigid_camera_Y_gap_including_retained_holder_mm':rigid-18.2,'guard_CAD_0to45_Ymin_bound_mm':guard_min,'guard_CAD_Y_gap_including_retained_holder_mm':guard_min-18.2,'guard_bound_uses_source_hulls_spheres_X_axis_rotation_subtraction_removes_only':True,'guard_material_folding_force_life_and_real_clearances_NOT_proved':True,'coil5savedposes_only':coil,'SIM_new_B_surface_contacts':contacts,'SIM_source_F_surface_contacts_shift_mm':[-.4,0,2.6],'old_static_SIM_flex_DOES_NOT_match_new_B_face_height':True,'new_combined_power_and_SIM_static_flex_NOT_designed':True,'source_host8power_parts_NOT_migrated_and_old_main_camera_interference_NOT_resolved':True,'full_fit_mass_runtime_health_OCR_operator_NOT_verified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');assert report['all5_fixed_queries_empty'];assert rigid-18.2>.2 and guard_min-18.2>.2 and all(q['new_assembly_Y_gap_mm']>.2 for q in coil);assert all(q['watertight']and q['winding_consistent']for q in results if not q['probe']);print(report['status'])
