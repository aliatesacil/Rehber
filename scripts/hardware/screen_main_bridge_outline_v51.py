import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""A connected replacement outline hypothesis around the battery-camera corridor."""
from pathlib import Path
import json,math,subprocess,os,hashlib,re
import trimesh
from shapely.geometry import Polygon,box,MultiPoint
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/thicker-main-core-screen';M=R/'mechanical/v47-thicker-main-core-screen'
material=O/'material-check.json';mat=json.loads(material.read_text());native=Polygon(mat['native_outline_mm'])
# Preserve upper main, replace camera-side lower material with a left bridge.
shape=unary_union([native.intersection(box(-1,-1,48,24.048)),native.intersection(box(-1,31,22.8,42)),box(21.2,23.048,22.8,32),box(21.2,23.048,23.5,24.048)])
assert shape.geom_type=='Polygon'and len(shape.interiors)==0
inset=shape.buffer(-.2,join_style=2);assert inset.geom_type=='Polygon'
points=list(shape.exterior.coords)[:-1];lo,hi=1.81,2.69
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';prisms=json.loads(motion.read_text())['prisms']
# Outer rectangular cover of each X slab. It can reduce a clearance lower bound,
# never invent additional separation. No collision is inferred from bound=0.
xs=sorted({x for x,y in points});tiles=[]
for a,c in zip(xs,xs[1:]):
 g=shape.intersection(box(a,-1,c,42))
 for q in (list(g.geoms)if hasattr(g,'geoms')else[g]):
  if q.area>1e-12:tiles.append(q.bounds)
rows=[]
for c in prisms:
 corners=[(y-25.1,z-6.35)for y in[c['lo'][1],c['hi'][1]]for z in[c['lo'][2],c['hi'][2]]];radius=max(math.hypot(y,z)for y,z in corners)
 for n in range(45):
  ends=[(25.1+y*math.cos(t)-z*math.sin(t),6.35+y*math.sin(t)+z*math.cos(t))for y,z in corners for t in[n*math.pi/180,(n+1)*math.pi/180]]
  sweep=MultiPoint(ends).convex_hull.buffer((radius*(1-math.cos(math.pi/360))+1e-6)/math.cos(math.pi/64),resolution=16)
  gap=min(math.hypot(max(x0-c['hi'][0],c['lo'][0]-x1,0),box(y0,lo,y1,hi).distance(sweep))for x0,y0,x1,y1 in tiles)
  rows.append((gap,c['label'],n))
best=min(rows)
lines=['//Connected-outline hypothesis, not adopted native PCB.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>','probe=0;$fn=48;','module board51(){translate([0,0,'+str(lo)+'])linear_extrude(height='+str(hi-lo)+')polygon('+json.dumps(points)+');}','if(probe==1)intersection(){board51();fixed25();}','if(probe==2)intersection(){board51();union(){servo();battery25();tray25();aux25();}}','if(probe==3)intersection(){board51();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){board51();union(){holder40();caps40();module43();}}','if(probe==0)board51();']
scad=M/'connected-bridge-hypothesis.scad';scad.write_text('\n'.join(lines)+'\n');results=[]
for probe,label in [(1,'case'),(2,'servo_cell_health'),(3,'clutch_Hall'),(4,'merged_card_holder')]:
 out=O/'probes'/('bridge-'+label+'.stl');out.unlink(missing_ok=True);r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D','probe='+str(probe),str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180)
 log=r.stdout+r.stderr;out.with_suffix('.log').write_text(log);assert 'ERROR:'not in log and'WARNING:'not in log
 if r.returncode==1 and'Current top level object is empty.'in log:results.append({'label':label,'empty':True,'volume_mm3':0})
 else:
  assert r.returncode==0 and out.exists(),log
  mesh=trimesh.load_mesh(out,process=True);results.append({'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist()})
sources={material,motion,scad,Path(__file__).resolve()};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  p=(f.parent/rel).resolve();assert p.exists()
  if p not in sources:sources.add(p);pending.append(p)if p.suffix=='.scad'else None
report={'status':'CONNECTED_BRIDGE_OUTLINE_HYPOTHESIS_NOT_NATIVE_ADOPTION','outline_mm':points,'area_mm2':shape.area,'bridge_X_mm':[21.2,22.8],'bridge_width_mm':1.6,'after_02mm_edge_inset_connected':inset.geom_type=='Polygon','native_all_component_and_copper_fit_NOT_checked':True,'screen_Z_mm':[lo,hi],'continuous_camera_checks':len(rows)*len(tiles),'sweep_method':'Conservative X-slab rectangle cover of native-derived polygon vs endpoint convex-hull YZ sweep enlarged by analytic corner-arc sagitta+1nm with circumscribed buffer','minimum_certified_camera_gap_mm':best[0],'limiting_prism':best[1],'limiting_interval_degrees':[best[2],best[2]+1],'all_camera_gaps_ge_02mm':best[0]>=.2,'fixed_queries':results,'all4_fixed_queries_empty':all(q['empty']for q in results),'PCB_assembly_and_support_strength_mass_not_verified':True,'native_PCB_modified':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(sources)}}
(O/'bridge-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','outline_mm']},indent=2))
