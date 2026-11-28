import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Static two-flap flex reservation and source-native partition inventory."""
from pathlib import Path
from collections import defaultdict
import json,os,subprocess,hashlib,re,math
import pcbnew as p,trimesh
from shapely.geometry import box,Polygon,MultiPoint
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/static-main-flex-reservation';M=R/'mechanical/v48-static-main-flex-reservation'
O.mkdir(exist_ok=True);M.mkdir(exist_ok=True);D=O/'probes';D.mkdir(exist_ok=True)
source=R/'hardware/v10/research/core-power-routing/host/rehber-v49-core-power.kicad_pcb';b=p.LoadBoard(str(source));nets=defaultdict(list);parts=[]
for f in b.GetFootprints():
 x,y=p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100;region='lower_centroid'if 1<x<24 and 30<y<40 else'other'
 row={'ref':f.GetReference(),'value':f.GetValue(),'side':f.GetLayerName(),'position_mm':[x,y],'region':region,'uuid':f.m_Uuid.AsString(),'pads':[]}
 for q in f.Pads():
  if q.GetNumber() and q.GetNetname():
   pad={'number':q.GetNumber(),'net':q.GetNetname(),'uuid':q.m_Uuid.AsString()};row['pads'].append(pad);nets[q.GetNetname()].append({'ref':f.GetReference(),**pad})
 parts.append(row)
lower={q['ref']for q in parts if q['region']=='lower_centroid'}
cross={n:{'lower_pads':[q for q in pads if q['ref']in lower],'other_pads':[q for q in pads if q['ref']not in lower]}for n,pads in nets.items()if any(q['ref']in lower for q in pads)and any(q['ref']not in lower for q in pads)}
(O/'partition-inventory.json').write_text(json.dumps({'status':'CENTROID_INVENTORY_NOT_ADOPTED_FUNCTIONAL_PARTITION','source':str(source.relative_to(R)),'lower_refs':sorted(lower),'crossing_net_count':len(cross),'crossing_nets':cross,'all_284_parts':parts,'pad_UUID_contract_retained':True,'no_component_duplicated_or_migrated':True},indent=2)+'\n')
# Full envelope only: 0.1mm flex, 1mm nominal neutral-axis bend radius;
# two independently folded tabs. No strain/current/routing approval.
scad=M/'static_main_flex.scad'
scad.write_text('''//Static flex reservation; no adopted PCB or qualified fold process.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
probe=0;$fn=96;
module xz(y,len){multmatrix([[1,0,0,0],[0,0,1,y],[0,1,0,0],[0,0,0,1]])linear_extrude(height=len)children();}
module arc52(x,y,len,left=true){xz(y,len)intersection(){
 translate([x,2.8])difference(){circle(r=1.05);circle(r=.95);}
 translate([left?x-1.1:x,1.7])square([1.1,1.1]);}}
module flex52(){
 translate([20.75,19.8,2.79])cube([.1,14.95,5.01]);
 arc52(21.8,19.8,3.4,true);
 translate([21.79,19.8,1.75])cube([11.91,3.4,.1]);
 arc52(19.8,31.35,3.4,false);
 translate([3,31.35,1.75])cube([16.81,3.4,.1]);
}
module cell52(){translate([-.35,.2,0])battery25();}
module tray52(){translate([-.35,.2,0])tray25();}
if(probe==1)intersection(){flex52();fixed25();}
if(probe==2)intersection(){flex52();union(){servo();cell52();tray52();aux25();}}
if(probe==3)intersection(){flex52();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){flex52();union(){holder40();caps40();module43();}}
if(probe==5)intersection(){union(){cell52();tray52();}fixed25();}
if(probe==6)intersection(){union(){cell52();tray52();}aux25();}
if(probe==7)intersection(){union(){cell52();tray52();}servo();}
if(probe==0)flex52();
''')
results=[]
for probe,label in[(1,'flex_case'),(2,'flex_servo_cell_health'),(3,'flex_clutch_Hall'),(4,'flex_merged_card_holder'),(5,'shifted_cell_case'),(6,'shifted_cell_health'),(7,'shifted_cell_servo')]:
 out=D/(label+'.stl');out.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D','probe='+str(probe),str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180)
 log=q.stdout+q.stderr;out.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log
 if q.returncode==1 and'Current top level object is empty.'in log:results.append({'label':label,'empty':True,'volume_mm3':0})
 else:
  assert q.returncode==0 and out.exists(),log
  mesh=trimesh.load_mesh(out,process=True);results.append({'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist()})
# Conservative boxes fully enclosing all flex solids, including the curved tabs.
flex_boxes=[('vertical',[20.75,19.8,2.79],[20.85,34.75,7.8]),('top_arc',[20.75,19.8,1.75],[21.85,23.2,2.85]),('top_flat',[21.79,19.8,1.75],[33.7,23.2,1.85]),('lower_arc',[19.75,31.35,1.75],[20.85,34.75,2.85]),('lower_flat',[3,31.35,1.75],[19.81,34.75,1.85])]
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';prisms=json.loads(motion.read_text())['prisms'];rows=[]
for c in prisms:
 corners=[(y-25.1,z-6.35)for y in[c['lo'][1],c['hi'][1]]for z in[c['lo'][2],c['hi'][2]]];radius=max(math.hypot(y,z)for y,z in corners)
 for n in range(45):
  ends=[(25.1+y*math.cos(t)-z*math.sin(t),6.35+y*math.sin(t)+z*math.cos(t))for y,z in corners for t in[n*math.pi/180,(n+1)*math.pi/180]];sweep=MultiPoint(ends).convex_hull.buffer((radius*(1-math.cos(math.pi/360))+1e-6)/math.cos(math.pi/64),resolution=16)
  for label,lo,hi in flex_boxes:rows.append((math.hypot(max(lo[0]-c['hi'][0],c['lo'][0]-hi[0],0),box(lo[1],lo[2],hi[1],hi[2]).distance(sweep)),label,c['label'],n))
best=min(rows)
# Conservative courtyard projections expose unchanged B-side parts requiring relocation.
conflicts=[]
for f in b.GetFootprints():
 if f.GetLayer()!=p.B_Cu:continue
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.B_CrtYd]
 if not gs:continue
 poly=box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))
 for label,lo,hi in flex_boxes:
  if label.endswith('_flat')and poly.intersection(box(lo[0],lo[1],hi[0],hi[1])).area>1e-12:conflicts.append({'ref':f.GetReference(),'flex_region':label,'courtyard_overlap_area_mm2':poly.intersection(box(lo[0],lo[1],hi[0],hi[1])).area,'actual_height_contact_NOT_proven':True})
sources={source,motion,scad,Path(__file__).resolve(),O/'partition-inventory.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  pth=(f.parent/rel).resolve();assert pth.exists()
  if pth not in sources:sources.add(pth);pending.append(pth)if pth.suffix=='.scad'else None
report={'status':'STATIC_TWO_FLAP_FLEX_RESERVATION_NOT_NATIVE_ASSEMBLY','source_refs':len(parts),'centroid_lower_refs':len(lower),'crossing_nets':len(cross),'battery_translation_mm':[-.35,.2,0],'battery_new_origin_mm':[1.55,3.1,1.81],'battery_remains_main_body':True,'flex_thickness_mm':.1,'neutral_bend_radius_mm':1,'CAD_tangent_join_overlap_mm':.01,'vertical_strip_width_mm':5,'nominal_vertical_to_shifted_cell_gap_mm':.20,'fixed_queries':results,'all7_queries_empty':all(q['empty']for q in results),'continuous_camera_checks':len(rows),'minimum_certified_camera_gap_mm':best[0],'limiting_flex_region':best[1],'limiting_camera_prism':best[2],'limiting_interval_degrees':[best[3],best[3]+1],'all_camera_gaps_ge_02':best[0]>=.2,'unchanged_B_courtyard_flat_flap_conflicts':conflicts,'bend_stack_strain_current_signal_ports_attachment_retention_supplier_limits_NOT_qualified':True,'no_physical_battery_shift_or_PCB_migration_claim':True,'native_PCB_unchanged':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted(sources)}}
(O/'screen-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','unchanged_B_courtyard_flat_flap_conflicts']},indent=2));print('B courtyard flap conflicts:',len(conflicts))
