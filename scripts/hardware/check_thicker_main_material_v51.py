import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual native main outline material against source moving reservations."""
from pathlib import Path
import json,math,os,subprocess,hashlib
import pcbnew as p,trimesh
from shapely.geometry import Polygon,box
from shapely.ops import polygonize,unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/thicker-main-core-screen';M=R/'mechanical/v47-thicker-main-core-screen'
source=O/'screen-check.json';d=json.loads(source.read_text());pcb=R/'hardware/v10/research/core-power-routing/host/rehber-v49-core-power.kicad_pcb';b=p.LoadBoard(str(pcb))
segments=[]
for q in b.GetDrawings():
 if q.GetLayer()==p.Edge_Cuts:
  assert q.GetShapeStr()=='Line'
  segments.append([(p.ToMM(q.GetStart().x)-100,p.ToMM(q.GetStart().y)-100),(p.ToMM(q.GetEnd().x)-100,p.ToMM(q.GetEnd().y)-100)])
polys=list(polygonize(segments));assert len(polys)==1
outline=polys[0];points=list(outline.exterior.coords)[:-1]
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';prisms=json.loads(motion.read_text())['prisms']
# An actual pose witness is tested in CAD, not a false whole-interval AABB collision.
witnesses=[]
for q in prisms:
 for y in[q['lo'][1],q['hi'][1]]:
  for z in[q['lo'][2],q['hi'][2]]:
   a=y-25.1;c=z-6.35
   ts=[0,math.pi/4]+[math.atan2(-a,-c)+k*math.pi*2 for k in[-1,0,1]if 0<=math.atan2(-a,-c)+k*math.pi*2<=math.pi/4]
   for t in ts:
    yy=25.1+a*math.cos(t)-c*math.sin(t);zz=6.35+a*math.sin(t)+c*math.cos(t)
    if outline.intersection(box(q['lo'][0],yy-1e-7,q['hi'][0],yy+1e-7)).area>0:witnesses.append((zz,t,q['label']))
zmin,theta,label=min(witnesses)
rows=[]
for v in [{'name':'baseline_04','local17_screen_pass':True}]+d['variants']:
 name=v['name'];bs,fs={'baseline_04':(0,0),'F_anchor':(-.2,0),'centre_anchor':(-.1,.1),'B_anchor':(0,.2)}[name]
 ub=.1 if name=='F_anchor'else(.05 if name=='centre_anchor'else 0)
 uf=.1 if name=='B_anchor'else(.05 if name=='centre_anchor'else 0)
 low=1.96+bs-ub;high=2.54+fs+uf
 lines=['//Native main outline and rigid source-camera prism witness; not physical hardware.','$fn=48;probe=0;','module plate51(){translate([0,0,'+str(low)+'])linear_extrude(height='+str(high-low)+')polygon('+json.dumps(points)+');}','module moving51(){translate([0,25.1,6.35])rotate(['+str(math.degrees(theta))+',0,0])translate([0,-25.1,-6.35])union(){']
 for q in prisms:lines.append('translate('+json.dumps(q['lo'])+')cube('+json.dumps([h-l for l,h in zip(q['lo'],q['hi'])])+');')
 lines+=['}}','if(probe==1)intersection(){plate51();moving51();}','if(probe==0){color([.1,.6,.3,.7])plate51();color([.7,.4,.1,.4])moving51();}']
 scad=M/(name+'-main-material.scad');scad.write_text('\n'.join(lines)+'\n');out=O/'probes'/(name+'-main-camera-material.stl')
 out.unlink(missing_ok=True);r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D','probe=1',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180)
 log=r.stdout+r.stderr;out.with_suffix('.log').write_text(log);assert 'ERROR:'not in log and'WARNING:'not in log
 if r.returncode==1 and'Current top level object is empty.'in log:result={'empty':True,'volume_mm3':0}
 else:
  assert r.returncode==0 and out.exists(),log
  mesh=trimesh.load_mesh(out,process=True);result={'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist(),'watertight':bool(mesh.is_watertight)}
 rows.append({'variant':name,'material_screen_Z_mm':[low,high],'witness_degrees':math.degrees(theta),'intersection_with_source_reservations':result,'local17_pass':v['local17_screen_pass'],'whole_main_material_pass':False if not result['empty']else None,'empty_one_pose_does_NOT_prove_continuous_clearance':True})
keep=box(23.048,24.048,45.002,39.002);trimmed=outline.difference(keep)
# 0.15mm is an explicit design screening edge margin, not a factory rule.
eroded=trimmed.buffer(-.15,join_style=2)
report={'status':'THICKER_MAIN_MATERIAL_REQUIRES_OUTLINE_OR_PARTITION_REDESIGN','native_outline_mm':points,'source_motion_prisms':len(prisms),'analytic_minimum_corner_above_outline_mm':zmin,'limiting_prism':label,'witness_pose_degrees':math.degrees(theta),'variants':rows,'camera_rule_area_cut_screen':{'rule_area_bbox_mm':[23.048,24.048,45.002,39.002],'left_material_neck_width_mm':round(23.048-23,6),'trimmed_polygon_components':len(trimmed.geoms)if hasattr(trimmed,'geoms')else 1,'components_after_015mm_edge_inset':len(eroded.geoms)if hasattr(eroded,'geoms')else 1,'edge_inset_is_project_screen_NOT_factory_approval':True,'simple_rule_area_cut_is_NOT_accepted_outline':True},'source_reservations_not_manufacturer_qualified_solid_bodies':True,'baseline_included_to_distinguish_inherited_outline_issue':True,'decision':'No 0.6mm accommodation adopted: F-anchor fails local MCU-case screen; centre/B-anchor overlap moving source reservations at an actual witness angle. Must redesign board outline/partition and complete connector/support checks.','native_PCB_or_moving_geometry_modified':False,'physical_collision_claim':False,'full_assembly_fit':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):hashlib.sha256(q.read_bytes()).hexdigest()for q in[source,pcb,motion,Path(__file__).resolve()]+sorted(M.glob('*-main-material.scad'))}}
(O/'material-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
