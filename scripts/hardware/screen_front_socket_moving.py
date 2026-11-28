import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native courtyard-height proxies at candidate datum, not supplier or physical fit."""
from pathlib import Path
import os,json,hashlib,re,subprocess,math
from concurrent.futures import ThreadPoolExecutor
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-front-moving-height-'+k.lower())
import pcbnew as p
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/front-socket-moving-camera';M=R/'mechanical/v35-front-socket-moving';M.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
check=json.loads((O/'native-check.json').read_text());hp=R/'hardware/v10/research/compact-moving-camera/height-policy.json';heights={q['ref']:q for q in json.loads(hp.read_text())['height_rows']}
main=R/'hardware/v10/research/wider-modem-power/rehber-v38-wider-modem-power.kicad_pcb';b=p.LoadBoard(str(main));poly=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(poly)and poly.OutlineCount()==1
points=[[p.ToMM(poly.Outline(0).CPoint(i).x)-100,p.ToMM(poly.Outline(0).CPoint(i).y)-100]for i in range(poly.Outline(0).PointCount())];assert b.GetDesignSettings().GetBoardThickness()==400000
lines=['// Candidate datum and inherited height proxies only. Current mating UNQUALIFIED.',
'use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v23-dynamic-flex/carrier-port.scad>','use <../v25-health-under-battery/health_aux.scad>',
'use <../v34-short-camera-profile/short_camera_profile.scad>','use <../v33-camera-microcoax/microcoax_envelope.scad>','angle=0;probe=0;',
'module pcb35(){translate([23.25,24.6,2.85])linear_extrude(.4)polygon([[0,0],[21.7,0],[21.7,13.9],[20.4,15.2],[0,15.2]]);}',
'module bodies35(socket=true){']
rows=[]
for q in check['native_rectangles']:
 ref,face=q['ref'],q['face'];l,t,r,bot=[v/1000 for v in q['rect_um']];h=heights[ref]['proxy_height_mm'];z=3.25 if face=='F'else 2.85-h
 prefix='if(socket)'if ref=='J701'else''
 lines.append(f'{prefix}translate([{23.25+l},{24.6+t},{z}])cube([{r-l},{bot-t},{h}]);')
 rows.append({**heights[ref],'face':face,'body_origin_mm':[23.25+l,24.6+t,z],'courtyard_size_mm':[r-l,bot-t]})
j=next(q for q in rows if q['ref']=='J701');assert j['face']=='F'
lines+=['}','module moving35(socket=true){pcb35();bodies35(socket);}',
'module socket35(){translate('+json.dumps(j['body_origin_mm'])+')cube('+json.dumps([*j['courtyard_size_mm'],j['proxy_height_mm']])+');}',
'module coil35(){translate([3.56,0,0])coil33(angle);}',
'module main35(){translate([0,0,2.00])linear_extrude(.4)polygon('+json.dumps(points)+');}',
'if(probe==0){color([.2,.6,.3])pose(angle)moving35();color([.9,.5,.2,.4])pose(angle)camera34();color([.1,.6,.7])coil35();}',
'if(probe==1)intersection(){moving35(false);camera34();}',
'if(probe==2)intersection(){pose(angle)moving35();coil35();}',
'if(probe==3)intersection(){pose(angle)moving35();fixed25();}',
'if(probe==4)intersection(){moving35();ported23();}',
'if(probe==5)intersection(){pose(angle)moving35();main35();}',
'if(probe==6)intersection(){moving35();union(){servo();battery();}}',
'if(probe==7)intersection(){socket35();camera34();}']
scad=M/'front_socket_moving.scad';scad.write_text('\n'.join(lines)+'\n')
(O/'height-policy.json').write_text(json.dumps({'status':'INHERITED_HEIGHT_PROXIES_NOT_COMPONENT_MAX_QUALIFICATION','board_origin_mm':[23.25,24.6,2.85],'board_size_mm':[21.7,15.2,.4],'main_PCB_actual_native_XY_candidate_Z_mm':[2.,2.4],'rows':rows,'coil_translation_X_from_v33_mm':3.56,'socket_camera_contact_intersection_is_UNQUALIFIED_mating_NOT_removed':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
sources={Path(__file__),O/'native-check.json',hp,main,O/'height-policy.json',scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
source=R/'hardware/v10/research/camera-microcoax-study/study.json';sources.add(source)
for q in json.loads(source.read_text())['meshes']:
 f=R/q['path'];assert sha(f)==q['SHA256'];sources.add(f)
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)}
jobs=[('camera_without_socket',1,0.),*[('coil_'+str(a),2,a)for a in [0.,11.25,22.5,33.75,45.]],*[('case_'+str(a),3,a)for a in [0.,22.5,45.]],('old_carrier',4,0.),*[('native_main_'+str(a),5,a)for a in [0.,22.5,45.]],('servo_battery',6,0.),('socket_camera_mating_proxy',7,0.)]
out=O/'height-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,angle=job;f=out/(label.replace('.','p')+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'angle={angle}',str(scad)],env=env,capture_output=True,text=True,timeout=300);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log)
 assert 'ERROR:'not in log and "Can't open"not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:assert not f.exists();state='EMPTY_RESERVATION_INTERSECTION';volume=0.
 else:
  assert q.returncode==0 and f.exists(),(label,log)
  mesh=trimesh.load_mesh(f,process=True);volume=abs(float(mesh.volume));assert math.isfinite(volume);state='UNRESOLVED_RESERVATION_OVERLAP'if volume>1e-6 else'SURFACE_CONTACT_UNQUALIFIED'
 row={'probe':label,'angle_deg':angle,'status':state,'volume_mm3':round(volume,9)};print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'FRONT_SOCKET_NATIVE_BOARD_HEIGHT_SCREEN_NOT_FULL_MATING_OR_FIT_ACCEPTANCE','results':results,'queries':len(results),'no_old_geometry_removed_to_obtain_fit':True,'mating_proxy_overlap_NOT_exact_contact_geometry':True,'current_camera_rails_sensor_mode_and_module_SKU_NOT_qualified':True,'all_heights_mount_Z_and_FPC_planes_NOT_physically_qualified':True,'not_continuous_sweep_or_full_force_life_mass_safety_proof':True,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'height-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
