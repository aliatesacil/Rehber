import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Tolerance-screened17-body core reservation and continuous source-camera AABBs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess,math
import pcbnew as p,trimesh
from shapely.geometry import MultiPoint,box
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-core-cluster';M=R/'mechanical/v46-mcu-core-cluster';assert not(O/'review-manifest.json').exists();M.mkdir(exist_ok=True);target=O/'host/rehber-v48-core-cluster.kicad_pcb';b=p.LoadBoard(str(target));fs={f.GetReference():f for f in b.GetFootprints()};parts=json.loads((O/'component-candidates.json').read_text())['parts'];prisms=[]
for s in parts:
 f=fs[s['ref']];x,y=p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100;le,wi,ht=[v+s['tolerance']for v in s['body']]
 if round(f.GetOrientationDegrees()/90)%2:le,wi=wi,le
 # Manufacturer max body +0.05mm placement margin on all XY sides.
 lo=[x-le/2-.05,y-wi/2-.05,2.26 if f.GetLayer()==p.F_Cu else 1.96-ht-.05];hi=[x+le/2+.05,y+wi/2+.05,2.54+ht+.05 if f.GetLayer()==p.F_Cu else 2.04];prisms.append({'ref':s['ref'],'lo':lo,'hi':hi,'vendor_max_body_mm':[v+s['tolerance']for v in s['body']],'side':'F'if f.GetLayer()==p.F_Cu else'B','MPN':s['MPN']})
f=fs['U201'];gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.B_CrtYd];prisms.append({'ref':'U201','lo':[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),1.27],'hi':[max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs),2.04],'side':'B','source':'ST0.59max +0.10project allowance; full native courtyard conservatively used'})
assert len(prisms)==17 and all(all(0<=q['lo'][i]<q['hi'][i]<[47,41,9.85][i]for i in range(3))for q in prisms)
lines=['//17 real native poses; process/placement allowances not qualified.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>','probe=0;part="none";$fn=48;','module core46(){']
for q in prisms:lines.append('//'+q['ref']+'\ntranslate('+json.dumps(q['lo'])+')cube('+json.dumps([h-l for l,h in zip(q['lo'],q['hi'])])+');')
lines+=['}','if(probe==1)intersection(){core46();fixed25();}','if(probe==2)intersection(){core46();union(){servo();battery25();tray25();aux25();}}','if(probe==3)intersection(){core46();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){core46();union(){holder40();caps40();module43();}}','if(part=="core")core46();'];scad=M/'host_core_cluster.scad';scad.write_text('\n'.join(lines)+'\n');sources={Path(__file__),R/'scripts/common/power_host_native_utils.py',target,scad,O/'component-candidates.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
D=O/'mechanical-probes';D.mkdir(exist_ok=True)
def run(job):
 label,probe,part=job;f=D/(label+'.stl');f.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:return{'label':label,'empty':True,'volume_mm3':0}
 assert q.returncode==0 and f.exists(),(label,log);mesh=trimesh.load_mesh(f,process=True);return{'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist(),'watertight':bool(mesh.is_watertight)}
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('case',1,'none'),('servo_cell_health',2,'none'),('clutch_Hall',3,'none'),('merged_card_holder',4,'none'),('core_export',0,'core')]))
def extrema(a,c,low=0,high=math.pi/4):
 ts=[low,high]+[math.atan2(c,a)+k*math.pi for k in range(-2,3)if low<=math.atan2(c,a)+k*math.pi<=high];vs=[a*math.cos(t)+c*math.sin(t)for t in ts];return min(vs),max(vs)
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';sources.add(motion);cam=[]
for q in json.loads(motion.read_text())['prisms']:
 corners=[(y-25.1,z-6.35)for y in[q['lo'][1],q['hi'][1]]for z in[q['lo'][2],q['hi'][2]]];radius=max(math.hypot(a,c)for a,c in corners)
 for n in range(45):
  low=n*math.pi/180;high=(n+1)*math.pi/180;ends=[(25.1+a*math.cos(t)-c*math.sin(t),6.35+a*math.sin(t)+c*math.cos(t))for a,c in corners for t in[low,high]];sag=radius*(1-math.cos((high-low)/2));outset=(sag+1e-6)/math.cos(math.pi/64);sweep=MultiPoint(ends).convex_hull.buffer(outset,resolution=16)
  cam.append({'label':q['label'],'interval_degrees':[n,n+1],'loX':q['lo'][0],'hiX':q['hi'][0],'YZ_sweep':sweep,'maximum_corner_arc_sagitta_mm':sag})
separation=[]
for q in prisms:
 rows=[];fixedYZ=box(q['lo'][1],q['lo'][2],q['hi'][1],q['hi'][2])
 for c in cam:
  dx=max(c['loX']-q['hi'][0],q['lo'][0]-c['hiX'],0);dyz=fixedYZ.distance(c['YZ_sweep']);gap=math.hypot(dx,dyz);rows.append((gap,c['label'],c['interval_degrees']))
 d,label,angle=min(rows);separation.append({'ref':q['ref'],'min_certified_camera_surface_gap_mm':d,'limiting_camera_prism':label,'limiting_interval_degrees':angle})
report={'status':'CORE17_MAX_BODY_AND_PROJECT_ALLOWANCE_CONTINUOUS_ROTATION_RESERVATION_SCREEN','parts':prisms,'native_B_plane_screen_mm':[1.96,2.04],'native_F_plane_screen_mm':[2.26,2.54],'cap_process_Z_allowance_mm':.05,'cap_XY_placement_margin_each_side_mm':.05,'MCU_process_Z_allowance_mm':.10,'all_allowances_are_project_assumptions_NOT_process_qualification':True,'results':results,'all4_fixed_queries_empty':all(q['empty']for q in results if q['label']!='core_export'),'continuous0to45_camera_prisms':len(cam)//45,'interval_count_per_prism':45,'analytic_sagitta_enclosure_of_corner_arcs_NOT_point_angle_sampling':True,'interval_sweep_method':'convex hull of endpointYZrectangles,buffer by analytic maximum sagitta plus1nm;polygonbuffer circumscribed with1/cos(pi/64)', 'max_corner_sagitta_mm':max(c['maximum_corner_arc_sagitta_mm']for c in cam),'continuous_checks':17*len(cam),'camera_separation_by_part':separation,'min_camera_certified_surface_gap_mm':min(q['min_certified_camera_surface_gap_mm']for q in separation),'all17_camera_surface_gaps_ge0p2':all(q['min_certified_camera_surface_gap_mm']>=.2 for q in separation),'flex_guard_folding_force_life_fullmain_fit_mass_runtime_vitals_NOT_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}};(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['parts','source_sha256']},indent=2));assert report['all4_fixed_queries_empty']and report['all17_camera_surface_gaps_ge0p2']
