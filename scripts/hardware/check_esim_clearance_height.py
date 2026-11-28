import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native moved-part Z screens and conservative camera-box sweep, not safety certification."""
from pathlib import Path
import os,json,math,hashlib,re,subprocess
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import box,MultiPoint
from shapely.ops import unary_union
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esim-camera-clearance';M=R/'mechanical/v39-esim-clearance';M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
native=json.loads((O/'native-check.json').read_text());policy=json.loads((O/'height-policy.json').read_text());moving_file=R/'hardware/v10/research/main-camera-reservation/build-check.json';motion=json.loads(moving_file.read_text());lines=['// Height/case reservation screen only; not supplier or physical assembly acceptance.','use <../v25-health-under-battery/health_aux.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v38-guard-fit-mount/guard_fit_mount.scad>','probe=0;angle=0;','module bodies40(){'];rows=[]
for q in native['world']:
 height=policy['U910']['mounted_height_screen_mm']if q['ref']=='U910'else policy['other_selected_refs']['mounted_height_screen_mm'];x,y,X,Y=q['courtyard_XY_mm'];lo=1.96-height;hi=2.04
 lines += ['// '+q['ref'],f'translate([{x},{y},{lo}])cube([{X-x},{Y-y},{hi-lo}]);'];rows.append({**q,'height_screen_mm':height,'swept_Z_mm':[lo,hi],'height_vendor_qualified':False,'U910_package_Amax_published_but_assembly_standoff_and_XY_max_NOT_qualified':q['ref']=='U910'})
lines += ['}', 'if(probe==0){color([.2,.6,.3])bodies40();color([.3,.5,.7,.2])fixed25();}', 'if(probe==1)intersection(){bodies40();fixed25();}','if(probe==2)intersection(){bodies40();union(){servo();battery25();aux25();}}','if(probe==3)intersection(){bodies40();union(){input_sweep21();output_sweep21();electronics22();}}','if(probe==4)intersection(){bodies40();pose(angle){moving38();camera38();carrier38();}}']
scad=M/'esim_clearance.scad';scad.write_text('\n'.join(lines)+'\n');sources={Path(__file__),scad,O/'native-check.json',O/'height-policy.json',moving_file};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};out=O/'height-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,angle=job;f=out/(label+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'angle={angle}',str(scad)],env=env,capture_output=True,text=True,timeout=300);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:state='EMPTY_RESERVATION_INTERSECTION';v=0.;assert not f.exists()
 else:assert q.returncode==0 and f.exists(),log;v=abs(float(trimesh.load_mesh(f,process=True).volume));state='UNRESOLVED_RESERVATION_OVERLAP'
 row={'label':label,'angle_deg':angle,'status':state,'volume_mm3':round(v,9)};print(json.dumps(row),flush=True);return row
jobs=[('case',1,0.),('servo_battery_health',2,0.),('clutch_Hall',3,0.)]+[(f'camera_carrier_{a}',4,a)for a in [0.,22.5,45.]]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
# Bound the complete modeled rigid camera/PCB/carrier box sweep for the lower
# selected-part Z bands, rather than misusing the main slab reservation at Z1.96.
continuous=[]
for height in sorted({q['height_screen_mm']for q in rows}):
 zlo,zhi=1.96-height,2.04;parts=[]
 for q in motion['prisms']:
  x,y,z=q['lo'];X,Y,Z=q['hi'];corners=[(y,z),(y,Z),(Y,z),(Y,Z)];rho=max(math.hypot(v-25.1,w-6.35)for v,w in corners);sag=rho*(1-math.cos(math.radians(.5)))+1e-8
  for a in range(45):
   pts=[]
   for t in [a,a+1]:
    c=math.cos(math.radians(t));s=math.sin(math.radians(t))
    for v,w in corners:
     V=25.1+(v-25.1)*c-(w-6.35)*s;W=6.35+(v-25.1)*s+(w-6.35)*c;pts += [(V+dy,W+dz)for dy in [-.2-sag,.2+sag]for dz in [-.2-sag,.2+sag]]
   section=MultiPoint(pts).convex_hull.intersection(box(-100,zlo,100,zhi))
   if not section.is_empty and section.area>1e-12:
    lo,_,hi,_=section.bounds;parts.append(box(x-.2,lo,X+.2,hi))
 sweep=unary_union(parts)
 for q in rows:
  if q['height_screen_mm']!=height:continue
  area=box(*q['courtyard_XY_mm']).intersection(sweep).area;continuous.append({'ref':q['ref'],'swept_Z_mm':[zlo,zhi],'continuous_0_to45_model_XY_overlap_mm2':area,'project_camera_clearance_mm':.2})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'SELECTED15_B_HEIGHT_CASE_AND_RIGID_CAMERA_MODEL_SCREEN_NOT_ASSEMBLY_APPROVAL','rows':rows,'native_intersections':results,'continuous_rigid_camera_PCB_carrier_box_checks':continuous,'all6_native_queries_empty':all(q['status']=='EMPTY_RESERVATION_INTERSECTION'for q in results),'all15_continuous_box_sweep_overlaps_empty':all(q['continuous_0_to45_model_XY_overlap_mm2']<1e-10 for q in continuous),'guard_folding_cable_force_life_and_all_other297_component_heights_NOT_proven':True,'tolerance_envelopes_are_unions_of_different_mount_positions_NOT_simultaneous_board_overlap':True,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'height-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
