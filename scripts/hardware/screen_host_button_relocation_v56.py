import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Grid screen for new host F-face poses of SW201 (READ) and SW1 (ship/wake).

A pose passes when its native courtyard stays inside the host outline (0.3 mm),
misses every remaining host courtyard and footprint rule area, leaves the v54
energy card outline (+1.0 mm pin clearance), and its plunger column (+/-HW mm, argv[1], default 0.6,
Z 2.6..9.85) misses the projected fixed bodies and the continuous camera sweep.
The case shell is reported separately: the user-facing opening is not designed."""
from pathlib import Path
import json,math,os,re,subprocess,sys
import pcbnew as p
from shapely.geometry import Polygon,MultiPoint,box,Point
from shapely.ops import unary_union
from power_host_native_utils import sha
HW=float(sys.argv[1])if len(sys.argv)>1 else .6
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-button-relocation';O.mkdir(exist_ok=True);M=R/'mechanical/v51-host-button-relocation';M.mkdir(exist_ok=True)
host=R/'hardware/v10/research/upper-flex-clearance/host/rehber-v53-upper-flex.kicad_pcb';plan=json.loads((R/'hardware/v10/research/elevated-power-card/packing-plan.json').read_text())
energy=set(plan['refs']);b=p.LoadBoard(str(host));mm=lambda v:p.ToMM(v)-100
def court(f):
 gs=[q for q in f.GraphicalItems()if q.GetLayer()in(p.F_CrtYd,p.B_CrtYd)]
 return unary_union([box(mm(g.GetBoundingBox().GetLeft()),mm(g.GetBoundingBox().GetTop()),mm(g.GetBoundingBox().GetRight()),mm(g.GetBoundingBox().GetBottom()))for g in gs]).envelope
edge=b.GetBoardEdgesBoundingBox();outline=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline)
ol=outline.Outline(0);H=Polygon([(mm(ol.CPoint(i).x),mm(ol.CPoint(i).y))for i in range(ol.PointCount())])
holes=[Polygon([(mm(outline.Hole(0,k).CPoint(i).x),mm(outline.Hole(0,k).CPoint(i).y))for i in range(outline.Hole(0,k).PointCount())])for k in range(outline.HoleCount(0))]
board=H.difference(unary_union(holes))if holes else H
fs={f.GetReference():f for f in b.GetFootprints()}
others=unary_union([court(f)for r,f in fs.items()if f.GetLayer()==p.F_Cu and r not in energy|{'SW1','SW201'}])
rules=[]
for z in b.Zones():
 if z.GetIsRuleArea()and z.GetDoNotAllowFootprints()and z.GetLayerSet().Contains(p.F_Cu):
  o=z.Outline().Outline(0);rules.append(Polygon([(mm(o.CPoint(i).x),mm(o.CPoint(i).y))for i in range(o.PointCount())]))
rules=unary_union(rules);card=Polygon(plan['board_outline_world_mm']).buffer(1.0)
# Fixed bodies above the host F face, projected from a Z 2.6..9.85 slab (case shell excluded).
scad=M/'button_column_screen.scad'
scad.write_text('\n'.join(['//Fixed non-case bodies in the button-column slab; projection only.',
 'use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>',
 'use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>',
 'use <../v48-static-main-flex-reservation/static_main_flex.scad>','use <../v50-elevated-power-card/elevated_card54.scad>','probe=0;part="none";$fn=32;',
 'module bodies56(){union(){cell52();tray52();aux25();servo();input_sweep21();output_sweep21();holder_sweep22();electronics22();holder40();caps40();module43();flex52();card54();speaker53();}}',
 'module case56(){fixed25();}',
 'if(part=="bodies")projection()intersection(){bodies56();translate([-5,-5,2.6])cube([60,60,7.25]);}',
 'if(part=="case")projection()intersection(){case56();translate([-5,-5,2.6])cube([60,60,6.0]);}'])+'\n')
def project(part):
 out=O/(part+'-projection.svg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(out),'-D',f'part="{part}"',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=600)
 assert q.returncode==0 and 'ERROR:'not in q.stdout+q.stderr,q.stderr;polys=[]
 for d in re.findall(r' d="([^"]+)"',out.read_text()):
  for ring in re.split(r'(?=M)',d):
   pts=[(float(x),-float(y))for x,y in re.findall(r'(-?[\d.]+),(-?[\d.]+)',ring)]
   if len(pts)>2:polys.append(Polygon(pts).buffer(0))
 # OpenSCAD writes holes as extra rings of one path: even-odd, not union.
 acc=Polygon()
 for q in polys:acc=acc.symmetric_difference(q)
 return acc
bodies=project('bodies');case_low=project('case')
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';cam=[]
for q in json.loads(motion.read_text())['prisms']:
 corners=[(y-25.1,z-6.35)for y in[q['lo'][1],q['hi'][1]]for z in[q['lo'][2],q['hi'][2]]];radius=max(math.hypot(a,c)for a,c in corners)
 for n in range(45):
  lo,hi=n*math.pi/180,(n+1)*math.pi/180;ends=[(25.1+a*math.cos(t)-c*math.sin(t),6.35+a*math.sin(t)+c*math.cos(t))for a,c in corners for t in[lo,hi]]
  cam.append((q['lo'][0],q['hi'][0],MultiPoint(ends).convex_hull.buffer((radius*(1-math.cos((hi-lo)/2))+1e-6)/math.cos(math.pi/64),resolution=16)))
def cam_gap(x0,y0,x1,y1):
 yz=box(y0,2.6,y1,9.85);return min(math.hypot(max(a-x1,x0-c,0),yz.distance(s))for a,c,s in cam)
def screen(ref):
 f=fs[ref];base=court(f);px,py=mm(f.GetPosition().x),mm(f.GetPosition().y);rows=[]
 for rot in[0,90]:
  from shapely import affinity
  c0=affinity.rotate(affinity.translate(base,-px,-py),rot,origin=(0,0))
  for i in range(int(2/.25),int(45/.25)+1):
   for j in range(int(2/.25),int(39/.25)+1):
    x,y=i*.25,j*.25;c=affinity.translate(c0,x,y);col=box(x-HW,y-HW,x+HW,y+HW)
    if not board.buffer(-.3).contains(c)or c.intersects(others)or c.intersects(rules)or col.intersects(card)or c.intersects(card.buffer(-1.0)):continue
    if col.intersects(bodies):continue
    g=cam_gap(x-HW,y-HW,x+HW,y+HW)
    if g<=.3:continue
    rows.append({'XY_mm':[x,y],'rotation_deg':(f.GetOrientationDegrees()+rot)%360,'camera_gap_mm':round(g,3),'case_shell_below_Z8p6':col.intersects(case_low),'move_mm':round(math.hypot(x-px,y-py),3)})
 return {'ref':ref,'value':f.GetValue(),'source_XY_mm':[round(px,3),round(py,3)],'candidates':len(rows),'best':sorted(rows,key=lambda r:(r['case_shell_below_Z8p6'],r['move_mm']))[:12]}
res=[screen('SW201'),screen('SW1')]
report={'status':'HOST_BUTTON_POSE_SCREEN_NOT_ADOPTED','grid_mm':.25,'column_halfwidth_mm':HW,'column_Z_mm':[2.6,9.85],'card_clearance_mm':1.0,'camera_gap_min_mm':.3,'results':res,
 'case_opening_NOT_designed':True,'physical_test':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),host,scad,motion,R/'hardware/v10/research/elevated-power-card/packing-plan.json']}}
(O/('button-screen-'+f'{HW:.1f}'.replace('.','p')+'.json')).write_text(json.dumps(report,indent=2)+'\n')
for r in res:print(r['ref'],r['candidates'],[ (c['XY_mm'],c['rotation_deg'],c['move_mm'],c['camera_gap_mm'],c['case_shell_below_Z8p6']) for c in r['best'][:6]])
