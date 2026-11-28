import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Itemised mass budget for the 47x41x9.85 mm body plus strap options.

CAD volumes come from OpenSCAD exports of the current parts; densities encode the
v57 material decisions. Catalogue masses carry their source; estimates say so.
Not a weighing: actual mass remains unverified until parts are built."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,math,os,subprocess
import pcbnew as p,trimesh
from shapely.geometry import Polygon
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v57-decisions';O.mkdir(exist_ok=True);D=O/'mass-parts';D.mkdir(exist_ok=True)
scad=R/'mechanical/v51-host-button-relocation/mass_parts57.scad'
scad.write_text('\n'.join(['//Volume exports for the v57 mass budget; part selector only.',
 'use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v19-collar-flanges/rehber_collar_flanges.scad>','use <../v20-helical-drive/rehber_helical_drive.scad>',
 'use <../v25-health-under-battery/health_aux.scad>','part="none";$fn=48;',
 'if(part=="polymer")new_polymer();','if(part=="keepers")union(){keeper_left();keeper_right();}',
 'if(part=="steel")union(){front_plate();rear_plate();plate25();}','if(part=="adhesive")union(){front_bond();rear_bond();bond25();}',
 'if(part=="film")union(){front_insulation();rear_insulation();dielectric25();}','if(part=="guard")guard(0);',
 'if(part=="carrier")driven_carrier();','if(part=="cam_yoke")union(){cam();yoke(0);}','if(part=="window")glass();','if(part=="optical")windows25();'])+'\n')
# density g/cm3 and the decision each one encodes
MAT={'polymer':(1.20,'PC (polycarbonate) body: highest notched impact of the cheap mouldable polymers'),
 'keepers':(1.20,'PC'),'steel':(7.95,'316L stainless plates (skin-contact, corrosion)'),'adhesive':(1.10,'structural epoxy / PSA'),
 'film':(1.42,'polyimide insulation'),'guard':(1.12,'LSR 30A silicone bellows (moulded, tear-resistant; replaces Ecoflex 00-10 for durability)'),
 'carrier':(1.20,'PC'),'cam_yoke':(7.95,'stainless (v20 assumed 8.0)'),'window':(1.20,'PC with hard coat: shatter-proof camera window'),'optical':(1.20,'PC optical windows')}
env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}
def vol(part):
 f=D/(part+'.stl');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'part="{part}"',str(scad)],capture_output=True,text=True,env=env,timeout=900)
 assert q.returncode==0 and f.exists(),(part,q.stderr[-500:]);m=trimesh.load_mesh(f,process=True);return part,abs(float(m.volume))
with ThreadPoolExecutor(max_workers=3)as pool:vols=dict(pool.map(vol,MAT))
items=[{'item':k,'volume_mm3':round(v,2),'density_g_cm3':MAT[k][0],'mass_g':round(v*MAT[k][0]/1000,3),'basis':'CAD volume x density: '+MAT[k][1]}for k,v in vols.items()]
# Boards: native outlines x 0.6 mm FR-4 (1.85 g/cm3); components: courtyard area x 0.35 mm x 2.3 g/cm3 (estimate).
host=R/'hardware/v10/research/no-wake-button/host/rehber-v57-two-buttons.kicad_pcb';card=R/'hardware/v10/research/elevated-power-card/card/rehber-v54-elevated-power.kicad_pcb'
def board(path):
 b=p.LoadBoard(str(path));s=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(s);a=0
 for i in range(s.OutlineCount()):
  o=s.Outline(i);a+=Polygon([(p.ToMM(o.CPoint(k).x),p.ToMM(o.CPoint(k).y))for k in range(o.PointCount())]).area
  for h in range(s.HoleCount(i)):hh=s.Hole(i,h);a-=Polygon([(p.ToMM(hh.CPoint(k).x),p.ToMM(hh.CPoint(k).y))for k in range(hh.PointCount())]).area
 edge=b.GetBoardEdgesBoundingBox();ex=[p.ToMM(v)for v in(edge.GetLeft(),edge.GetTop(),edge.GetRight(),edge.GetBottom())]
 ca=0
 for f in b.GetFootprints():
  c=f.GetBoundingBox(False);x0,y0,x1,y1=[p.ToMM(v)for v in(c.GetLeft(),c.GetTop(),c.GetRight(),c.GetBottom())]
  if x0>=ex[0]-1 and x1<=ex[2]+1 and y0>=ey(ex)[0]and y1<=ey(ex)[1]:ca+=(x1-x0)*(y1-y0)
 return a,ca
ey=lambda ex:(ex[1]-1,ex[3]+1)
ha,hc=board(host);energy=set(json.loads((R/'hardware/v10/research/elevated-power-card/packing-plan.json').read_text())['refs'])
# The 30 power parts are counted once (on the card); the host keeps their courtyards until migration.
ca_,cc=board(card)
pcbs=[('main PCB (v57 outline, 0.6 mm 4-layer FR-4)',ha*.6*1.85/1000),('power card (v54, 0.6 mm)',ca_*.6*1.85/1000),
 ('health PCB (pcb25 17x25x0.3)',17*25*.3*1.85/1000),('moving camera PCB (21.7x15.2x0.4)',21.7*15.2*.4*1.85/1000)]
for k,v in pcbs:items.append({'item':k,'mass_g':round(v,3),'basis':'outline area x thickness x 1.85 g/cm3'})
items.append({'item':'SMD components (all placed courtyards, main+card)','mass_g':round((hc)*.7*2.3/1000,3),'basis':'ESTIMATE: courtyard area x 0.70 mm effective height x 2.3 g/cm3 (doubled for SiP/MCU/inductors); card parts already inside the host count'})
CAT=[('servo AFRC D1015 Pro',1.5,'hk-afrc.com product page: 1.5 g excluding wire'),('servo lead + flex allowance',.3,'ESTIMATE'),
 ('battery 270 mAh LiPo (19x28x7.1 reserve)',6.0,'ESTIMATE from Grepow family: 225 mAh 4017040 = 5.5 g net'),
 ('camera module (OV3660 + M5 lens, 6x6x4.4 mm custom CCM)',.6,'ESTIMATE: 6x6x4.4 mm envelope; no vendor mass yet'),
 ('speaker LS401 + haptic M501',1.2,'ESTIMATE: 12x8 mm micro speaker and 3.4 mm coin/LRA class'),
 ('gaskets, button membranes, vents, labels',.6,'ESTIMATE: LSR button skins over READ/STOP, 2 ePTFE vents, foam'),
 ('screws/inserts, magnets, clutch spring',.4,'ESTIMATE'),('LTE/GNSS antennas, camera/battery FPCs',.8,'ESTIMATE'),
 ('conformal coating (acrylic, both boards)',.3,'ESTIMATE: ~25 um over ~2000 mm2 plus fillets')]
for k,v,s in CAT:items.append({'item':k,'mass_g':v,'basis':s})
body=sum(i['mass_g']for i in items)
# Strap: 24 mm wide, LSR 50A (1.15). Fit model: wrist C = 47 body chord + short arm + used long arm.
def strap(short,long,t,holes_frac=.12,buckle=.9):
 v=24*(short+long)*t*(1-holes_frac*long/(short+long));return v*1.15/1000+buckle
wrist=[140,200];tail_min=20;tip=8
long_needed=(wrist[1]-47-55)+tail_min+tip
options=[{'option':'v56 baseline 55/145, 2.0 mm','short_long_mm':[55,145],'thickness_mm':2.0,'mass_g':round(strap(55,145,2.0),3)},
 {'option':'v57 decision 55/130, 1.6 mm, POM buckle','short_long_mm':[55,5*math.ceil(long_needed/5)],'thickness_mm':1.6,'mass_g':round(strap(55,5*math.ceil(long_needed/5),1.6),3)}]
dec=options[1];CONT=.20;total=body*(1+CONT)+dec['mass_g']
report={'status':'V57_ITEMISED_MASS_BUDGET_ESTIMATE','items':items,'body_mass_g':round(body,2),'body_contingency':CONT,
 'strap_fit_model':{'wrist_circumference_range_mm':wrist,'body_chord_mm':47,'short_arm_mm':55,'long_arm_needed_mm':long_needed,'keeper_tail_min_mm':tail_min,'tip_mm':tip},
 'strap_options':options,'strap_decision':dec,'total_mass_g':round(total,2),'limit_g':60,'margin_g':round(60-total,2),
 'estimates_dominate':[i['item']for i in items if i['basis'].startswith('ESTIMATE')],'actual_mass_g':None,'physical_test':False,
 'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad,host,card]}}
(O/'mass-budget.json').write_text(json.dumps(report,indent=2)+'\n')
for i in sorted(items,key=lambda i:-i['mass_g']):print(f"{i['mass_g']:7.3f} g  {i['item']}")
print('body',round(body,2),'x1.2=',round(body*1.2,2),'strap',dec['mass_g'],'TOTAL',round(total,2),'margin',round(60-total,2),'| baseline strap',options[0]['mass_g'],'long needed',long_needed)
