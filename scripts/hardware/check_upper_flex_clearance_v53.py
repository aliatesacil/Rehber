import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three real native poses vs fixed assemblies and continuous camera reservations."""
from pathlib import Path
import json,math,os,re,subprocess,hashlib
import pcbnew as p,trimesh
from shapely.geometry import box,MultiPoint
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/upper-flex-clearance';M=R/'mechanical/v49-upper-flex-clearance';M.mkdir(exist_ok=True);D=O/'probes';D.mkdir(exist_ok=True)
source=O/'host/rehber-v53-upper-flex.kicad_pcb';b=p.LoadBoard(str(source));fs={f.GetReference():f for f in b.GetFootprints()};prisms=[]
for ref,height in [('U101',.4),('R403',.7),('C23',.33)]:
 f=fs[ref];gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.F_CrtYd]
 if ref=='U101':
  x,y=p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100;lo=[x-1.10,y-1.10,2.26];hi=[x+1.10,y+1.10,2.54+height+.05]
 elif ref=='C23':
  x,y=p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100;lo=[x-.365,y-.215,1.96-.33-.05];hi=[x+.365,y+.215,2.04]
 else:
  lo=[min(p.ToMM(q.GetLeft())-100 for q in gs)-.05,min(p.ToMM(q.GetTop())-100 for q in gs)-.05,2.26];hi=[max(p.ToMM(q.GetRight())-100 for q in gs)+.05,max(p.ToMM(q.GetBottom())-100 for q in gs)+.05,2.54+height+.05]
 prisms.append({'ref':ref,'lo':lo,'hi':hi,'body_basis':'NXP2.1x2.1x0.4max+XY0.05'if ref=='U101'else'TDK0.63x0.33x0.33max+XY0.05'if ref=='C23'else'full native courtyard+XY0.05; height is project screening bound NOT selected vendor maximum','height_bound_mm':height,'process_Z_margin_mm':.05})
lines=['//Selected3 native poses. R/C height bounds are not manufacturer qualification.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>','use <../v48-static-main-flex-reservation/static_main_flex.scad>','probe=0;$fn=48;','module selected53(){']
for q in prisms:lines.append('//'+q['ref']+'\ntranslate('+json.dumps(q['lo'])+')cube('+json.dumps([h-l for l,h in zip(q['lo'],q['hi'])])+');')
lines+=['}','module flex53(){difference(){flex52();translate([33.6,-1,-1])cube([20,50,20]);}}','if(probe==1)intersection(){selected53();fixed25();}','if(probe==2)intersection(){selected53();union(){servo();cell52();tray52();aux25();}}','if(probe==3)intersection(){selected53();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){selected53();union(){holder40();caps40();module43();}}','if(probe==5)intersection(){selected53();flex53();}','if(probe==0)flex53();'];scad=M/'upper_flex_clearance.scad';scad.write_text('\n'.join(lines)+'\n')
results=[]
for probe,label in[(1,'case'),(2,'servo_cell_health'),(3,'clutch_Hall'),(4,'merged_card_holder'),(5,'new_parts_flex')]:
 out=D/(label+'.stl');out.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D','probe='+str(probe),str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180);log=q.stdout+q.stderr;out.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log
 if q.returncode==1 and'Current top level object is empty.'in log:results.append({'label':label,'empty':True,'volume_mm3':0})
 else:
  assert q.returncode==0 and out.exists(),log
  mesh=trimesh.load_mesh(out,process=True);results.append({'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist()})
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';cam=json.loads(motion.read_text())['prisms'];rows=[]
for q in prisms:
 tests=[];yz=box(q['lo'][1],q['lo'][2],q['hi'][1],q['hi'][2])
 for c in cam:
  corners=[(y-25.1,z-6.35)for y in[c['lo'][1],c['hi'][1]]for z in[c['lo'][2],c['hi'][2]]];radius=max(math.hypot(y,z)for y,z in corners)
  for n in range(45):
   ends=[(25.1+y*math.cos(t)-z*math.sin(t),6.35+y*math.sin(t)+z*math.cos(t))for y,z in corners for t in[n*math.pi/180,(n+1)*math.pi/180]];sweep=MultiPoint(ends).convex_hull.buffer((radius*(1-math.cos(math.pi/360))+1e-6)/math.cos(math.pi/64),resolution=16);tests.append((math.hypot(max(q['lo'][0]-c['hi'][0],c['lo'][0]-q['hi'][0],0),yz.distance(sweep)),c['label'],n))
 best=min(tests);rows.append({'ref':q['ref'],'certified_camera_gap_mm':best[0],'limiting_prism':best[1],'interval_degrees':[best[2],best[2]+1]})
flaps={'top':box(21.79,19.8,33.6,23.2),'lower':box(3,31.35,19.81,34.75)};conflicts=[]
for f in b.GetFootprints():
 if f.GetLayer()!=p.B_Cu:continue
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.B_CrtYd]
 if not gs:continue
 shape=box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))
 for label,flap in flaps.items():
  if shape.intersection(flap).area>1e-12:conflicts.append({'ref':f.GetReference(),'flap':label,'court_overlap_mm2':shape.intersection(flap).area})
sources={source,scad,motion,Path(__file__).resolve(),R/'hardware/v10/research/static-main-flex-reservation/screen-check.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists()
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
report={'status':'THREE_PART_NATIVE_FRONT_PLACEMENT_AND_TRIMMED_FLEX_SCREEN','parts':prisms,'fixed_queries':results,'all5_fixed_queries_empty':all(q['empty']for q in results),'continuous_checks':len(prisms)*len(cam)*45,'camera_separation':rows,'all_camera_gaps_ge02':all(q['certified_camera_gap_mm']>=.2 for q in rows),'trimmed_FPC_maxX_mm':33.6,'trimmed_FPC_is_subset_of_validated_v52_reservation':True,'B_flap_courtyard_conflicts':conflicts,'upper_flap_conflicts':sum(q['flap']=='top'for q in conflicts),'lower_flap_conflicts':sum(q['flap']=='lower'for q in conflicts),'F_side_part_to_flat_FPC_Z_gap_lower_bound_mm':2.26-1.85,'C23_to_top_FPC_XY_gap_lower_bound_mm':23.65-.215-23.2,'package_primary_source':'https://www.nxp.com/docs/en/package-information/SOT1895-1.pdf','R403_vendor_height_NOT_qualified':True,'C23_vendor_max_body_mm':[.63,.33,.33],'actual_FPC_ports_or_card_split_NOT_done':True,'whole_assembly_fit':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted(sources)}}
(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','parts','B_flap_courtyard_conflicts']},indent=2));assert report['all5_fixed_queries_empty']and report['all_camera_gaps_ge02']and report['upper_flap_conflicts']==0
