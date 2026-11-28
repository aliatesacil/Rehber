import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,re,subprocess
from concurrent.futures import ThreadPoolExecutor
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/compact-moving-camera';M=R/'mechanical/v24-moving-pcb';M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
check=json.loads((O/'native-check.json').read_text());outline=json.loads((O/'native-main-outline.json').read_text());pts=[[x-100,y-100]for x,y in outline['points_mm']]
lines=['// Nominal reservation study ONLY. Full old camera/servo/battery retained.', 'use <../v23-dynamic-flex/carrier-port.scad>', 'use <../v21-slip-clutch/rehber_slip_clutch.scad>', 'use <../v20-helical-drive/rehber_helical_drive.scad>', 'use <../v16-servo-spec/rehber_servo_spec.scad>', 'angle=0;probe=0;legacy_connector_height=false;', 'module pcb24(){translate([23.25,25.8,2.85])linear_extrude(.4)polygon([[0,0],[21.7,0],[21.7,12.3],[20.4,13.6],[0,13.6]]);}', 'module bodies24(legacy=false){']
heights=[]
for q in check['native_rectangles']:
 ref,face=q['ref'],q['face'];x,y,z,w=q['rect_um'];x,y,z,w=[v/1000 for v in [x,y,z,w]]
 if ref=='U1801':h=1.21;basis='SiP max1.06+project solder0.15'
 elif ref=='J701':h=1.15;basis='Molex nominal1.0+project solder0.15;MAX_UNKNOWN'
 elif ref.startswith('J'):h=.07;basis='BARE_COPPER_ONLY;actual contact/flex/fixture height UNKNOWN'
 elif ref.startswith('R'):h=.55;basis='PROJECT conservative proxy;manufacturer lot/height not qualified'
 elif ref in check['changed_capacitors']or ref=='C1802':h=.48;basis='TDK max0.33+project solder0.15'
 elif face=='F':h=.70;basis='PROJECT candidate0.55+solder0.15;not physical confirmation'
 else:h=1.35;basis='PROJECT conservative proxy1.2+solder0.15;not supplier max'
 zh='(legacy?2.15:1.15)'if ref=='J701'else str(h);base='3.25'if face=='F'else'(2.85-'+zh+')'
 lines.append(f'// {ref}: {basis}\ntranslate([{23.25+x},{25.8+y},{base}])cube([{z-x},{w-y},{zh}]);')
 heights.append({'ref':ref,'face':face,'proxy_height_mm':h,'basis':basis,'height_qualified':False})
lines+=['}', 'module moving24(legacy=false){pcb24();bodies24(legacy);}', 'module main24(){translate([0,0,2.15])linear_extrude(.6)polygon('+json.dumps(pts)+');}', 'if(probe==0){color([.2,.6,.3])pose20(angle)moving24(legacy_connector_height);color([.8,.2,.2,.3])pose20(angle)camera();}', 'if(probe==1)intersection(){moving24();camera();}', 'if(probe==2)intersection(){moving24();ported23();}', 'if(probe==3)intersection(){pose20(angle)moving24();main24();}', 'if(probe==4)intersection(){moving24(legacy_connector_height);fixed21();}', 'if(probe==5)intersection(){moving24();union(){servo();battery();}}']
scad=M/'moving_pcb_reservations.scad';scad.write_text('\n'.join(lines)+'\n');(O/'height-policy.json').write_text(json.dumps({'moving_board_global_origin_mm':[23.25,25.8,2.85],'board_mm':[21.7,13.6,.4],'native_main_XY_translation_mm':[-100,-100],'main_Z_from_old_mechanical_candidate_mm':[2.15,2.75],'height_rows':heights,'same_face_XY_proof_is_not_assembled_height_fit':True,'interface_and_module_mating_heights_not_qualified':True,'old_full_camera_box_preserved':True,'carrier_or_fixed_board_not_cut_to_obtain_fit':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
# Follow actual use/include/import dependencies; no omitted parent geometry.
sources={Path(__file__),O/'native-check.json',O/'native-main-outline.json',R/outline['source'],scad};pending=[scad]
while pending:
 p=pending.pop();text=p.read_text()
 refs=re.findall(r'(?:use|include)\s*<([^>]+)>',text)+re.findall(r'import\("([^"\n]+)"',text)
 for rel in refs:
  f=(p.parent/rel).resolve();assert f.is_file(),f
  if f not in sources:sources.add(f);pending.append(f)if f.suffix=='.scad'else None
initial={str(p.relative_to(R)):sha(p)for p in sorted(sources)};logs=O/'height-probes';logs.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
jobs=[('camera',1,0,False),('carrier',2,0,False),('main0',3,0,False),('main22',3,22.5,False),('main45',3,45,False),('case_nominal_connector',4,0,False),('case_legacy_unknown_connector',4,0,True),('servo_battery',5,0,False)]
def run(job):
 label,probe,angle,legacy=job;f=logs/(label+'.stl')
 if f.exists():f.unlink()
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D','probe='+str(probe),'-D','angle='+str(angle),'-D','legacy_connector_height='+str(legacy).lower(),str(scad)],capture_output=True,text=True,env=env,timeout=180);out=p.stdout+p.stderr;(logs/(label+'.log')).write_text(out);assert 'ERROR:'not in out,(label,out)
 if p.returncode==1 and'Current top level object is empty.'in out:assert not f.exists();volume=0.;state='EMPTY_RESERVATION_INTERSECTION'
 else:assert not p.returncode and f.exists(),out;mesh=trimesh.load_mesh(f,process=False);volume=abs(float(mesh.volume));state='UNRESOLVED_RESERVATION_OVERLAP'if volume>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
 result={'probe':label,'angle_deg':angle,'legacy_connector_2mm_unknown_screen':legacy,'status':state,'volume_mm3':volume,'physical_material_collision_not_claimed':True};print(json.dumps(result),flush=True);return result
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'NATIVE_HEIGHT_RESERVATION_SCREEN_WITH_UNRESOLVED_CONFLICTS_RETAINED','results':results,'no_geometry_erased_for_fit':True,'camera_module_and_contact_assembly_max_heights_unknown':True,'proxies_use_courtyard_boxes_not_exact_component_bodies':True,'not_continuous_motion_or_full_assembly_proof':True,'physical_test':False,'goal_complete':False,'source_sha256':initial};(O/'height-check.json').write_text(json.dumps(report,indent=2)+'\n')
