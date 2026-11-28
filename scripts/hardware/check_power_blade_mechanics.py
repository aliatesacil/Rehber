import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native-courtyard upright-card clearance screen, including clutch and Hall motion.
No mounting, force, material, whole-product fit or manufacturing acceptance.
"""
from pathlib import Path
import os,json,re,hashlib,subprocess,math
from concurrent.futures import ThreadPoolExecutor
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/blade-mech-'+k.lower())
import pcbnew as p,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';M=R/'mechanical/v41-power-blade';assert not(O/'review-manifest.json').exists();M.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
card=O/'card/rehber-power-blade.kicad_pcb';old=O/'attempts/transverse-14p8/card/rehber-power-blade.kicad_pcb';host=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb'
lines=['// Conditional native courtyard/height reservations only; no retention design.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v38-guard-fit-mount/guard_fit_mount.scad>','use <../v38-guard-fit-mount/guard_seam.scad>','angle=0;probe=0;part="none";$fn=48;','module orient41(){translate([21.15,18.7,2.8])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}','module oldorient41(){translate([44.2,18.8,2.8])multmatrix([[-1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]])children();}']
rows={}
def courts(board):
 for f in board.GetFootprints():
  l=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd;gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==l]or[f.GetBoundingBox(False,False)]
  yield f,[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)]
for file,name,width,orient in [(card,'blade41',12,'orient41'),(old,'oldblade41',14.8,'oldorient41')]:
 b=p.LoadBoard(str(file));lines.append(f'module {name}(){{{orient}()union(){{cube([{width},6.2,.4]);');rs=[]
 for f,(x,y,X,Y)in courts(b):
  assert f.GetLayer()==p.F_Cu;h=.17 if f.GetReference()=='J2102'else 1.35
  lines.append(f'// {f.GetReference()} height {h} PROJECT SCREEN, not supplier maximum\ntranslate([{x},{y},.4])cube([{X-x},{Y-y},{h}]);');rs.append({'ref':f.GetReference(),'courtyard_native_mm':[x,y,X,Y],'mounted_height_screen_mm':h})
 lines.append('}}');rows[name]=rs
lines.append('module nativehost41(){')
for f,(x,y,X,Y)in courts(p.LoadBoard(str(host))):
 if X<20 or x>24 or Y<18 or y>32:continue
 z,h=(2.26,5.28)if f.GetLayer()==p.F_Cu else(-3.04,5.08)
 lines.append(f'// unchanged host {f.GetReference()} broad height screen\ntranslate([{x},{y},{z}])cube([{X-x},{Y-y},{h}]);')
lines += ['}','module mechanism41(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}',
 'if(probe==1)intersection(){blade41();fixed25();}',
 'if(probe==2)intersection(){blade41();union(){servo();battery25();tray25();aux25();mod40();holder40();caps40();flexbody40();}}',
 'if(probe==3)intersection(){blade41();mechanism41();}',
 'if(probe==4)intersection(){blade41();nativehost41();}',
 'if(probe==5)intersection(){blade41();union(){pose(angle){carrier38();moving38();camera38();}guard38(angle);coil38();}}',
 'if(probe==6)intersection(){oldblade41();mechanism41();}',
 'if(part=="module")blade41();if(part=="oldmodule")oldblade41();']
source=M/'power_blade.scad';source.write_text('\n'.join(lines)+'\n')
viewer=M/'assembly_review.scad';viewer.write_text('''// Prototype only. Main source PCB remains uncut/unmigrated; old camera collisions persist.
use <power_blade.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v38-guard-fit-mount/guard_fit_mount.scad>
use <../v38-guard-fit-mount/guard_seam.scad>
angle=0;$fn=48;
color([.6,.65,.7,.15])fixed25();color([.25,.6,.3,.5])battery25();color([.8,.6,.2,.4])servo();
color([.8,.3,.1])blade41();color([.3,.5,.7,.4])mod40();color([.6,.3,.7,.4])flexbody40();
color([.6,.6,.7,.35])mechanism41();color([.9,.1,.1,.2])main35();
color([.2,.65,.3,.4])pose(angle)moving38();color([.3,.6,.8,.4])pose(angle)carrier38();color([.9,.5,.1,.4])pose(angle)camera38();color([.5,.6,.8,.15])guard38(angle);color([.2,.7,.7])coil38();
''')
sources={Path(__file__),source,viewer,card,old,host};pending=[source,viewer]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
sources.update(R/('mechanical/v37-camera-carrier-deck/stl/coil_'+tag+'.stl')for tag in ['0p0','11p25','22p5','33p75','45p0'])
out=O/'mechanical-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,angle,part=job;file=out/(label+'.stl')
 if file.exists():file.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(file),'-D',f'probe={probe}','-D',f'angle={angle}','-D',f'part="{part}"',str(source)],env=env,capture_output=True,text=True,timeout=180);log=q.stdout+q.stderr;file.with_suffix('.log').write_text(log);assert 'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:row={'label':label,'probe':probe,'angle':angle,'empty':True,'volume_mm3':0}
 else:
  assert q.returncode==0 and file.exists(),(label,log);m=trimesh.load_mesh(file,process=True);row={'label':label,'probe':probe,'angle':angle,'empty':False,'volume_mm3':abs(float(m.volume)),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'bounds_mm':m.bounds.tolist()}
 print(json.dumps(row),flush=True);return row
jobs=[('case',1,0,'none'),('fixed_parts',2,0,'none'),('clutch_Hall_sweeps',3,0,'none'),('unchanged_native_host',4,0,'none'),*[('camera_guard_coil_'+str(a),5,a,'none')for a in [0,11.25,22.5,33.75,45]],('REJECTED_transverse_clutch_collision',6,0,'none'),('module_export',0,0,'module')]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';prisms=json.loads(motion.read_text())['prisms'];xmin=min(q['lo'][0]for q in prisms);gap=xmin-22.9;sources.add(motion)
new=[q for q in results if q['probe']in [1,2,3,4,5]];oldrow=next(q for q in results if q['probe']==6);ex=next(q for q in results if q['probe']==0);assert not oldrow['empty']and oldrow['volume_mm3']>0
report={'status':'REJECTED_SIDE_CORRIDOR_PLACEMENT_CASE_AND_GUARD_COLLISIONS_RETAINED','native_card_courtyard_rows':rows,'results':results,'all9_new_queries_empty':all(q['empty']for q in new),'initial_transverse_placement_REJECTED':oldrow,'proper_rotation_determinant':1,'new_native_uvz_to_world':'[21.15+z,18.7+u,2.8+v]','new_reserved_world_bounds_mm':[[21.15,18.7,2.8],[22.9,30.7,9.0]],'retained_cell_Xmax_mm':20.9,'cell_axis_gap_mm':.25,'continuous_rigid_camera_box_Xmin_mm':xmin,'continuous_rigid_camera_0to45_X_axis_gap_mm':gap,'continuous_X_separation_reason':'hinge rotation about X leaves X coordinates unchanged for all 68 inherited rigid prisms','rigid_box_gap_above_project_0p2_mm':gap-.2,'guard_coil_tests_are_only_five_discrete_poses_not_continuous_proof':True,'component_1p35mm_height_assumptions_NOT_vendor_qualified':True,'current_placement_REJECTED':True,'default_main_project_NOT_changed':True,'holder_static_power_flex_and_host_migration_NOT_designed':True,'host_original_main_slab_camera_interference_NOT_resolved':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');assert report['all9_new_queries_empty']and ex['watertight']and ex['winding_consistent'];assert gap>.2;print(report['status'])
