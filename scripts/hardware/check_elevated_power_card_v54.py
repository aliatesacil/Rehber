import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Populated v54 energy card: max-body prisms at the planned Z, fixed CAD queries,
continuous camera sweep separation and host push-switch actuation columns."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess,math
import pcbnew as p,trimesh
from shapely.geometry import MultiPoint,Polygon,box,Point
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/elevated-power-card';M=R/'mechanical/v50-elevated-power-card'
plan=json.loads((O/'packing-plan.json').read_text());native=json.loads((O/'native-check.json').read_text());assert native['native_DRC']==0
card=O/'card/rehber-v54-elevated-power.kicad_pcb';host=R/'hardware/v10/research/upper-flex-clearance/host/rehber-v53-upper-flex.kicad_pcb'
b=p.LoadBoard(str(card));fs={f.GetReference():f for f in b.GetFootprints()};assert set(fs)==set(plan['refs'])
# Max body height per part (mm). Package-class values are conservative where no MPN is fixed.
H={'XGL3512':(1.2,'Coilcraft Doc373 selector: XGL3512 3.5x3.2 base, 1.2 height'),
 'DFE252012F':(1.2,'Murata DFE252012F-R47M distributor max height 1.2'),
 'BQ25628':(.8,'RYK WQFN-HR; 0.80 used (sibling listings 0.75); TI drawing not re-read'),
 'TPS63811':(.625,'YFF DSBGA max 0.625 (secondary listing)'),
 'TPS7A02':(.4,'DQN X2SON class max 0.40; TI drawing not re-read'),
 'SOT-23':(1.2,'SOT-23 class envelope 1.2 (2N7002 vendors 1.0-1.1)'),
 'C_0603':(1.0,'0603 MLCC 10-22uF: 0.8+0.15/0.2 class, 1.0 used; MPN not fixed'),
 'C_0402':(.6,'0402 MLCC up to 4.7uF: 0.5+0.1 class, 0.6 used; MPN not fixed'),
 'R_0402':(.4,'0402 thick film 0.35+0.05'),
 'ERJ1RH':(.26,'Panasonic ERJ1RH 0201 0.23+0.03')}
def height(f):
 fp=f.GetFPID().GetUniStringLibId()
 for k,v in H.items():
  if k in fp or k in f.GetValue():return v
 raise KeyError(fp)
# Planned Z windows (packing-plan): B face 7.01..7.09, F face 7.51..7.79; +0.05 process Z, +0.05 XY.
BZ,FZ=plan['B_plane_screen_mm'],plan['F_plane_screen_mm'];prisms=[]
for ref,f in sorted(fs.items()):
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()in(p.F_CrtYd,p.B_CrtYd)];h,src=height(f)
 x0,y0=min(p.ToMM(q.GetLeft())for q in gs)-100,min(p.ToMM(q.GetTop())for q in gs)-100;x1,y1=max(p.ToMM(q.GetRight())for q in gs)-100,max(p.ToMM(q.GetBottom())for q in gs)-100
 side='F'if f.GetLayer()==p.F_Cu else'B'
 z=[FZ[0],FZ[1]+h+.05]if side=='F'else[BZ[0]-h-.05,BZ[1]]
 prisms.append({'ref':ref,'side':side,'lo':[x0-.05,y0-.05,z[0]],'hi':[x1+.05,y1+.05,z[1]],'max_body_height_mm':h,'height_source':src,'XY':'native courtyard +0.05'})
outline=plan['board_outline_world_mm'];plate={'lo_z':BZ[0],'hi_z':FZ[1]}
assert all(q['hi'][2]<9.85 for q in prisms)
lines=['//v54 populated energy card: courtyard XY, max body Z, planned plane windows. Not process-qualified.',
 'use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>',
 'use <../v22-input-feedback/rehber_input_feedback.scad>','use <../v43-merged-sim-power/merged_sim_power.scad>','use <../v48-static-main-flex-reservation/static_main_flex.scad>',
 'probe=0;part="none";$fn=48;',
 f'module plate54(){{translate([0,0,{plate["lo_z"]}])linear_extrude(height={round(plate["hi_z"]-plate["lo_z"],4)})polygon({json.dumps(outline)});}}',
 'module parts54(){']
for q in prisms:lines.append('//'+q['ref']+'\ntranslate('+json.dumps([round(v,4)for v in q['lo']])+')cube('+json.dumps([round(h-l,4)for l,h in zip(q['lo'],q['hi'])])+');')
# LS401 speaker stays on the v53 host F face (core F plane top 2.54); body+mount up to plan 6.14.
spk=[5.1,31.0,2.54,18.1,39.0,plan['speaker_body_max_plus_mount_Z_mm']]
lines+=['}','module card54(){plate54();parts54();}',f'module speaker53(){{translate({json.dumps(spk[:3])})cube({json.dumps([round(spk[3]-spk[0],4),round(spk[4]-spk[1],4),round(spk[5]-spk[2],4)])});}}',
 'if(probe==1)intersection(){card54();fixed25();}','if(probe==2)intersection(){card54();union(){cell52();tray52();aux25();servo();}}',
 'if(probe==3)intersection(){card54();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();module43();}}',
 'if(probe==4)intersection(){card54();flex52();}','if(probe==5)intersection(){card54();speaker53();}','if(part=="card")card54();']
scad=M/'elevated_card54.scad';scad.write_text('\n'.join(lines)+'\n');sources={Path(__file__),card,host,scad,O/'packing-plan.json',O/'native-check.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
D=O/'mechanical-probes';D.mkdir(exist_ok=True)
def run(job):
 label,probe,part=job;f=D/(label+'.stl');f.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=300);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:return{'label':label,'empty':True,'volume_mm3':0}
 assert q.returncode==0 and f.exists(),(label,log);mesh=trimesh.load_mesh(f,process=True);return{'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist()}
with ThreadPoolExecutor(max_workers=3)as pool:results=list(pool.map(run,[('case',1,'none'),('cell_health_servo',2,'none'),('drive_card',3,'none'),('old_static_flex',4,'none'),('speaker_LS401',5,'none'),('card_export',0,'card')]))
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';sources.add(motion);cam=[]
for q in json.loads(motion.read_text())['prisms']:
 corners=[(y-25.1,z-6.35)for y in[q['lo'][1],q['hi'][1]]for z in[q['lo'][2],q['hi'][2]]];radius=max(math.hypot(a,c)for a,c in corners)
 for n in range(45):
  low=n*math.pi/180;high=(n+1)*math.pi/180;ends=[(25.1+a*math.cos(t)-c*math.sin(t),6.35+a*math.sin(t)+c*math.cos(t))for a,c in corners for t in[low,high]];sag=radius*(1-math.cos((high-low)/2));sweep=MultiPoint(ends).convex_hull.buffer((sag+1e-6)/math.cos(math.pi/64),resolution=16)
  cam.append({'label':q['label'],'deg':[n,n+1],'loX':q['lo'][0],'hiX':q['hi'][0],'YZ':sweep})
xs=[v[0]for v in outline];ys=[v[1]for v in outline];bodies=prisms+[{'ref':'plate','lo':[min(xs),min(ys),plate['lo_z']],'hi':[max(xs),max(ys),plate['hi_z']]}]
separation=[]
for q in bodies:
 yz=box(q['lo'][1],q['lo'][2],q['hi'][1],q['hi'][2])
 d,label,deg=min((math.hypot(max(c['loX']-q['hi'][0],q['lo'][0]-c['hiX'],0),yz.distance(c['YZ'])),c['label'],c['deg'])for c in cam)
 separation.append({'ref':q['ref'],'min_camera_sweep_gap_mm':round(d,4),'limiting_prism':label,'interval_degrees':deg})
# Host push switches stay on the v53 F face. Top-push parts need a free column above
# the plunger to the case top; any card material over the plunger blocks actuation.
hb=p.LoadBoard(str(host));card_xy=Polygon(outline);buttons=[]
for f in hb.GetFootprints():
 if f.GetReference()not in('SW1','SW201'):continue
 c=Point(p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100);bb=f.GetBoundingBox(False)
 court=box(*[p.ToMM(v)-100 for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())])
 buttons.append({'ref':f.GetReference(),'value':f.GetValue(),'host_side':f.GetLayerName(),'plunger_XY_mm':[round(c.x,3),round(c.y,3)],'plunger_under_card':card_xy.contains(c),'footprint_area_under_card_mm2':round(court.intersection(card_xy).area,3),'footprint_area_mm2':round(court.area,3)})
fixed_ok=all(q['empty']for q in results if q['label']!='card_export');cam_ok=min(q['min_camera_sweep_gap_mm']for q in separation)>0;btn_ok=not any(q['plunger_under_card']for q in buttons)
report={'status':'V54_POPULATED_MAX_BODY_SCREEN','plane_windows_mm':{'B':BZ,'F':FZ},'process_Z_and_XY_allowance_mm':.05,'allowances_are_project_assumptions':True,'parts':prisms,'results':results,
 'all5_fixed_queries_empty':fixed_ok,'camera_continuous_0to45_prisms':len(cam)//45,'camera_separation':separation,'min_camera_gap_mm':min(q['min_camera_sweep_gap_mm']for q in separation),
 'host_push_switch_columns':buttons,'switch_actuation_clear':btn_ok,'mechanically_adoptable':fixed_ok and cam_ok and btn_ok,
 'heights_need_MPN_drawings':['C_0402','C_0603','BQ25628','TPS7A02'],'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k]for k in['all5_fixed_queries_empty','min_camera_gap_mm','switch_actuation_clear','mechanically_adoptable']},indent=2))
for q in results:print(q['label'],q['empty'],round(q['volume_mm3'],4),q.get('bounds_mm'))
for q in buttons:print(q)
