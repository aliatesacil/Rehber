import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Route joint SIM/power card; all original parts preserved, both lap ports on B."""
from pathlib import Path
import os,json,math,hashlib,heapq,itertools,re,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/route-vertical-sim-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';D=O/'card';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=D/'unrouted.kicad_pcb';target=D/'rehber-merged-sim-power-routing.kicad_pcb';b=p.LoadBoard(str(source));b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.4));by={f.GetReference():f for f in b.GetFootprints()};STEP=.025;NX=641;NY=241;layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu];existing_vias={};existing_via_layers={};created=[]
def xy(v):return(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def vec(q):return p.VECTOR2I(round((100+q[0])*1000000),round((100+q[1])*1000000))
def pad(ref,num):return next(q for q in by[ref].Pads()if q.GetNumber()==num)
def track(a,c,layer,net,width):
 if math.dist(a,c)<1e-8:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(width));t.SetLayer(layers[layer]);t.SetNet(b.FindNet(net));b.Add(t);created.append(t)
def via(q,net,through=False,stack=False):
 key=(*[round(v/STEP)for v in q],net)
 if key in existing_vias and not stack:return
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(layer,p.FromMM(.5))for layer in layers];v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH if through else p.VIATYPE_BLIND_BURIED);v.SetLayerPair(p.F_Cu,p.B_Cu)if through else v.SetLayerPair(p.In2_Cu,p.In3_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v);existing_vias[key]=q;existing_via_layers[key]=sorted(set(existing_via_layers.get(key,[]))|set(list(range(6))if through else[2,3]))
# All functional component pads escape into In1 with filled/capped laser vias.
# Three deliberately NC SIM pads keep their original isolated net contracts.
Fpoints={};Bpoints={};paste_cases=[]
def micro(q,net,front):
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(l,p.FromMM(.3))for l in layers];v.SetDrill(p.FromMM(.1));v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu)if front else v.SetLayerPair(p.B_Cu,p.In4_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v);key=(*[round(t/STEP)for t in q],net);existing_vias[key]=q;existing_via_layers[key]=[0,1]if front else[4,5]
def inner_micro(q,net,front):
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(l,p.FromMM(.3))for l in layers];v.SetDrill(p.FromMM(.1));v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.In1_Cu,p.In2_Cu)if front else v.SetLayerPair(p.In3_Cu,p.In4_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v);key=(*[round(t/STEP)for t in q],net);existing_vias[key]=q;existing_via_layers[key]=sorted(set(existing_via_layers.get(key,[]))|set([1,2]if front else[3,4]))
for f in by.values():
 if f.GetReference()in ['J2002','J2102']:continue
 for q in f.Pads():
  net=q.GetNetname()
  if net.startswith('unconnected-'):continue
  a=xy(q.GetPosition());v=tuple(round(t/STEP)*STEP for t in a);v=(max(.65,min(15.35,v[0])),max(.65,min(5.35,v[1])))
  if f.GetReference()=='U3'and q.GetNumber()in ['7','5']:
   assert abs(f.GetOrientationDegrees()-90)<1e-6;v=(round((a[0]+(-.635 if q.GetNumber()=='7'else .765))/STEP)*STEP,round(a[1]/STEP)*STEP)
  if f.GetReference()=='U3':
   if q.GetNumber()=='1':v=(6.125,2.5)
   elif q.GetNumber()=='2':v=(6.5,3.1)
   elif q.GetNumber()=='8':v=(5.55,1.325)
   elif q.GetNumber()=='4':v=(8.1,1.325)
   elif q.GetNumber()=='3':v=(7.25,2.85)
  if f.GetReference()=='C908'and q.GetNumber()=='1':v=(5.75,5.225)
  if f.GetReference()in ['C930','C931']and q.GetNumber()=='1':v=(v[0],.8)
  if(f.GetReference(),q.GetNumber())==('C932','1'):v=(4.275,3.825)
  track(a,v,0,net,.2 if net in ['PRE_3V8','NRF_MAIN_3V8','SIM_1V8','GND']else .15);Fpoints[f.GetReference(),q.GetNumber()]=v
  if f.GetReference()=='U3'and q.GetNumber()=='1':continue
  if f.GetReference()=='U3'and q.GetNumber()in ['2','3']:via(v,net,True);continue
  if f.GetReference()=='C908'and q.GetNumber()=='1':via(v,net,True);continue
  if f.GetReference()=='U910'and q.GetNumber()!='1':via(v,net,True);continue
  micro(v,net,True)
  if net!='GND':inner_micro(v,net,True)
  paste_cases.append({'ref':f.GetReference(),'pin':q.GetNumber(),'net':net,'microvia_mm':v,'filled_capped_process_required':True})
for ref in ['J2002','J2102']:
 for q in by[ref].Pads():
  a=xy(q.GetPosition());n=q.GetNumber();net=q.GetNetname();v=(a[0],3.1 if int(n)%2 else 5.3)if ref=='J2002'else(a[0],2.1)
  if ref=='J2102'and n=='7':v=(8.375,2.1)
  if ref=='J2102'and n in ['9','11']:v=(a[0],2.7 if n=='9'else 3.3)
  track(a,v,5,net,.3 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='GND'else .15)
  if ref=='J2102'and n=='7':via(v,net,True)
  else:
   micro(v,net,False)
   if net!='GND'and(ref,n)!=('J2002','3'):inner_micro(v,net,False)
  Bpoints[ref,n]=v
track(Fpoints['U3','1'],Fpoints['U3','2'],0,'PRE_3V8',.2)
hubs={}
for(ref,n),q in sorted(Bpoints.items(),key=lambda row:(row[0][0],int(row[0][1]))):
 net=pad(ref,n).GetNetname()
 if net!='GND':hubs.setdefault(net,q)
# Plan all constrained terminal escapes before global routing; no component moves.
core_under_F=[('U3','6'),('U3','8'),('R11','2'),('R12','1'),('C13','1'),('C17','1'),('C902','1'),('C930','1'),('C931','1'),('C932','1')]
core_under_B=[]
for key in core_under_F:via(Fpoints[key],pad(*key).GetNetname(),stack=True)
for key in core_under_B:via(Bpoints[key],pad(*key).GetNetname(),stack=True)
port_core_entries={('J2002','5'):(3.475,3.65),('J2002','7'):(4.85,3.1),('J2102','9'):(10,2.05),('J2102','11'):(11.6,2.65)}
for(ref,n),core in port_core_entries.items():
 net=pad(ref,n).GetNetname();via(core,net);track(Bpoints[ref,n],core,3,net,.15)
shifted_core_entries=[('U3','7',(5.0,.8)),('U3','5',(7.9,1.4)),('C933','1',(3.5,1.25)),('R923','1',(1.1,1.5))]
for ref,pin,core in shifted_core_entries:
 net=pad(ref,pin).GetNetname();via(core,net);track(Fpoints[ref,pin],core,2,net,.2 if net=='SIM_1V8'else .15)
track(Fpoints['C18','1'],Fpoints['R11','2'],2,'NRF_MAIN_3V8',.25)
track(Fpoints['R923','2'],Fpoints['C931','1'],2,'ESIM_IO',.15)
track(Bpoints['J2102','5'],Fpoints['U3','6'],3,'NRF_MAIN_3V8',.25)
for a,c in zip([(3.6,2.1),(4.4,2.1),(5.2,1.9),(6.15,2.0),(6.15,3.1)],[(4.4,2.1),(5.2,1.9),(6.15,2.0),(6.15,3.1),(6.5,3.1)]):track(a,c,3,'PRE_3V8',.25)
for a,c in zip([Bpoints['J2002','1'],(.875,3.1),(.875,1.5)],[(.875,3.1),(.875,1.5),(1.1,1.5)]):track(a,c,3,'SIM_1V8',.2)
inner_micro((4.275,4.425),'ESIM_CLK',False);track(Bpoints['J2002','3'],(4.275,4.425),4,'ESIM_CLK',.15);track((4.275,4.425),Fpoints['C932','1'],3,'ESIM_CLK',.15)
track(Fpoints['U3','4'],(8.375,2.1),1,'GND',.2)
for a,c in zip([Bpoints['J2002',n]for n in ['2','4','6']],[Bpoints['J2002',n]for n in ['4','6','8']]):track(a,c,4,'GND',.2)
# Check manual geometry before running the grid search. Dangling escapes
# are expected at this intermediate stage; copper/holes/edges must already pass.
fan=D/'fanout-geometry.kicad_pcb';p.SaveBoard(str(fan),b)
import shutil
shutil.copyfile(D/'rehber-merged-sim-power-routing.kicad_pro',fan.with_suffix('.kicad_pro'))
q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--format','json','-o',str(O/'fanout-drc.json'),str(fan)],capture_output=True,text=True,timeout=120);(O/'fanout-drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0
fv=json.loads((O/'fanout-drc.json').read_text())['violations'];assert not[v for v in fv if v['type']not in ['via_dangling','track_dangling','holes_co_located']],fv
pads=[q for f in by.values()for q in f.Pads()];padgeom={}
for q in pads:
 bb=q.GetBoundingBox();padgeom[q.m_Uuid.AsString()]=box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)
all_pad_union=unary_union(list(padgeom.values()));rules=[[]for _ in layers]
for f in by.values():
 for z in f.Zones():
  if not z.GetIsRuleArea():continue
  ps=z.Outline()
  for k in range(ps.OutlineCount()):
   ring=ps.COutline(k);g=Polygon([xy(ring.CPoint(j))for j in range(ring.PointCount())])
   for i,layer in enumerate(layers):
    if z.IsOnLayer(layer):rules[i].append(g)
xx,yy=np.meshgrid(np.arange(NX)*STEP,np.arange(NY)*STEP,indexing='ij');flatx=xx.ravel();flaty=yy.ravel();counter=itertools.count();records=[];via_in_pad=[]
def obstacles(net,width,via_mode=False,allow_own=False):
 radius=(.15 if via_mode in ['laser12','laser34']else .25)if via_mode else width/2;span=[1,2]if via_mode=='laser12'else[3,4]if via_mode=='laser34'else[2,3];new_drill_radius=.05 if via_mode in ['laser12','laser34']else .15;clear=.206;maps=[]
 for i,layer in enumerate(layers):
  gs=[g.buffer(radius+clear,join_style=2)for qid,g in padgeom.items()if next(q for q in pads if q.m_Uuid.AsString()==qid).GetNetname()!=net and next(q for q in pads if q.m_Uuid.AsString()==qid).IsOnLayer(layer)]
  for t in b.GetTracks():
   if t.GetNetname()==net or not t.IsOnLayer(layer):continue
   if isinstance(t,p.PCB_VIA):g=Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(layer))/2+radius+clear)
   else:g=LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2+radius+clear)
   gs.append(g)
  gs += [g.buffer(radius+.006,join_style=2)for g in rules[i]]
  if via_mode:
   gs += [Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetDrillValue())/2+new_drill_radius+.25+.006)for t in b.GetTracks()if isinstance(t,p.PCB_VIA)and any(t.IsOnLayer(layers[L])for L in span)]
  if via_mode and not allow_own and i in [0,5]:gs.append(all_pad_union.buffer(radius+.05,join_style=2))
  u=unary_union(gs);mask=shapely.intersects_xy(u,flatx,flaty).reshape((NX,NY));edge=.5+radius+.006;mask|=(xx<edge)|(yy<edge)|(xx>16.0-edge)|(yy>6.0-edge);maps.append(mask)
 return maps
moves=[(1,0,10),(-1,0,10),(0,1,10),(0,-1,10),(1,1,14),(1,-1,14),(-1,1,14),(-1,-1,14)]
def search(start,goal,net,width,allow_own=False):
 blocked=obstacles(net,width);vb=obstacles(net,width,True,allow_own);v12=obstacles(net,width,'laser12',allow_own);v34=obstacles(net,width,'laser34',allow_own);s=tuple(start);goals=set(goal);gx=[q[0]for q in goals];gy=[q[1]for q in goals];bounds=(min(gx),max(gx),min(gy),max(gy))
 if blocked[s[2]][s[0],s[1]]:return None,'ENDPOINT_BLOCKED'
 dist={s:0};prev={};heap=[(0,next(counter),s)];visited=0;closed=set()
 def heuristic(q):
  dx=max(bounds[0]-q[0],0,q[0]-bounds[1]);dy=max(bounds[2]-q[1],0,q[1]-bounds[3]);return 10*max(dx,dy)+4*min(dx,dy)
 while heap:
  _,_,u=heapq.heappop(heap)
  if u in closed:continue
  closed.add(u)
  if u in goals:
   path=[u]
   while u in prev:u=prev[u];path.append(u)
   return path[::-1],visited
  visited+=1
  if visited>600000:return None,'SEARCH_LIMIT'
  x,y,l=u;value=dist[u]
  for dx,dy,c in moves:
   X,Y=x+dx,y+dy
   if not(0<=X<NX and 0<=Y<NY)or blocked[l][X,Y]:continue
   if dx and dy and(blocked[l][X,y]or blocked[l][x,Y]):continue
   v=(X,Y,l);z=value+c
   if z<dist.get(v,10**15):dist[v]=z;prev[v]=u;heapq.heappush(heap,(z+heuristic(v),next(counter),v))
  own=(x,y,net)in existing_vias and l in existing_via_layers[x,y,net]
  options=[(L,5)for L in existing_via_layers[x,y,net]if L!=l]if own else[]
  for pair,masks,cost in [([1,2],v12,120),([2,3],vb,200),([3,4],v34,120)]:
   if l in pair and not any(masks[L][x,y]for L in pair):options.append((pair[1]if l==pair[0]else pair[0],cost))
  for L,cost in options:
   v=(x,y,L);z=value+cost
   if z<dist.get(v,10**15)and not blocked[L][x,y]:dist[v]=z;prev[v]=u;heapq.heappush(heap,(z+heuristic(v),next(counter),v))
 return None,'NO_PATH'
# Core transitions are under the SIM package and need fabrication acceptance.
if os.environ.get('MERGED_ROUTE_ANALYZE_ONLY'):
 exec((R/'scripts/hardware/analyze_merged_sim_power_escape.py').read_text(),globals());raise SystemExit(0)
route_order=os.environ.get('MERGED_CARD_NET_ORDER','NRF_MAIN_CT,NRF_MAIN_QOD,NRF_MAIN_3V8,ESIM_RST,ESIM_IO,ESIM_CLK,SIM_1V8,NRF_MAIN_REQ,NRF_MAIN_PG,PRE_3V8').split(',')
trees={}
for phase in [0,1]:
 for net in (route_order if phase==0 else sorted(route_order,key=lambda n:n in ['NRF_MAIN_3V8','PRE_3V8'])):
  root=hubs.get(net,Fpoints['U3','7'if net=='NRF_MAIN_CT'else'5']);rootlayer=1;width=.25 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='SIM_1V8'else .15
  connected=trees.setdefault(net,{(round(root[0]/STEP),round(root[1]/STEP),L)for L in existing_via_layers[round(root[0]/STEP),round(root[1]/STEP),net]});targets=[]
  for (ref,n),q in Fpoints.items():
   if (ref,n)==('U3','1'):continue
   if pad(ref,n).GetNetname()==net:targets.append((q,4 if(ref,n)in [('U3','2'),('U3','3'),('C908','1')]or(ref=='U910'and n!='1')else 2,ref+'.'+n))
  for (ref,n),q in Bpoints.items():
   if pad(ref,n).GetNetname()==net:targets.append((q,4 if(ref,n)==('J2002','3')else 3,ref+'.'+n))
  has_port=any(pad(ref,n).GetNetname()==net for ref,n in Bpoints)
  critical={'U3.6','U910.8','C908.1','C933.1','R923.1','C13.1'}
  targets=[q for q in targets if ((q[2].startswith('J')or q[2]in critical)if phase==0 and has_port else(not q[2].startswith('J')and q[2]not in critical)if phase==1 and has_port else phase==0)]
  targets.sort(key=lambda q:(0 if q[2].startswith('J')else 1,math.dist(root,q[0]),q[2]))
  for endpoint,layer,label in targets:
   start=(round(endpoint[0]/STEP),round(endpoint[1]/STEP),layer);path,state=search(start,connected,net,width)
   fallback=False
   if path is None:path,state=search(start,connected,net,width,True);fallback=True
   if path is None:p.SaveBoard(str(O/'attempt-last-partial.kicad_pcb'),b);(O/'attempt-last-failure.json').write_text(json.dumps({'net':net,'target':label,'search_state':state,'route_order':route_order,'global_infeasibility_claim':False},indent=2)+'\n');raise RuntimeError((net,label,state))
   connected.update(path);run_start=path[0];previous=path[0];direction=None
   for q in path[1:]:
    if q[2]!=previous[2]:
     track((run_start[0]*STEP,run_start[1]*STEP),(previous[0]*STEP,previous[1]*STEP),previous[2],net,width);point=(q[0]*STEP,q[1]*STEP);already=(q[0],q[1],net)in existing_vias
     if not already and all_pad_union.buffer(.30,join_style=2).covers(Point(point)):via_in_pad.append({'net':net,'location_mm':point,'filled_capped_process_qualification_required':True})
     if not already:
      if sorted([previous[2],q[2]])==[1,2]:inner_micro(point,net,True)
      elif sorted([previous[2],q[2]])==[3,4]:inner_micro(point,net,False)
      else:via(point,net)
     run_start=q;direction=None
    else:
     d=(q[0]-previous[0],q[1]-previous[1])
     if direction is not None and d!=direction:track((run_start[0]*STEP,run_start[1]*STEP),(previous[0]*STEP,previous[1]*STEP),previous[2],net,width);run_start=previous
     direction=d
    previous=q
   track((run_start[0]*STEP,run_start[1]*STEP),(previous[0]*STEP,previous[1]*STEP),previous[2],net,width)
   records.append({'net':net,'target':label,'search_visited':state,'own_pad_via_fallback_used':fallback,'grid_steps':len(path)});print(net,label,'routed',flush=True)
# Proper native GND pours, filled after signal routing with original rules.
for layer in layers:
 z=p.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'));z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.1));z.SetThermalReliefGap(p.FromMM(.2));z.SetThermalReliefSpokeWidth(p.FromMM(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
 for x,y in [(.5,.5),(15.5,.5),(15.5,5.5),(.5,5.5)]:z.Outline().Append(vec((x,y)).x,vec((x,y)).y)
 b.Add(z)
p.ZONE_FILLER(b).Fill(b.Zones())
# Normalize new conductor UUIDs, without altering the transferred pads.
p.SaveBoard(str(target),b);raw=target.read_text();pattern=r'\((segment|via)\b(?:(?!\n\t\)).)*?\n\t\)'
# Use lexical top-level splitting from a small local scan.
def blocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
edits=[];i=0
for a,z,t in blocks(raw):
 if t.startswith('(segment')or t.startswith('(via'):
  uid=ident('merged-sim-power/conductor/'+str(i));i+=1;edits.append((a,z,re.sub(r'\(uuid "[^"\n]+"\)',lambda m:'(uuid "'+uid+'")',t)))
for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';q=subprocess.run([cli,'pcb','drc','--format','json','--schematic-parity','-o',str(D/'drc.json'),str(target)],capture_output=True,text=True,timeout=120);(D/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0
report={'status':'MERGED_SIM_POWER_ROUTES_PENDING_INDEPENDENT_NATIVE_ACCEPTANCE','routes':records,'route_order':route_order,'track_via_count':i,'buried_core_under_outer_pad_projection_cases':via_in_pad,'filled_capped_via_process_qualified':False,'grid_mm':STEP,'through_and_buried_core_via_diameter_drill_mm':[.5,.3],'buried_core_layers':['In2.Cu','In3.Cu'],'copper_layers':6,'target_thickness_mm':.4,'HDI_core_lamination_and_double_sided_laser_process_NOT_approved':True,'signal_GND_power_width_mm':[.15,.2,.25],'microvia_OD_drill_mm':[.3,.1],'component_laser_escape_paste_cases':paste_cases,'core_transition_hubs':hubs,'all_filled_capped_and_under_package_holes_need_manufacturer_approval':True,'host_NOT_migrated':True,'native_clearance_mm':.2,'native_GND_planes':6,'U3_GND_return_stitch_body_mm':[8.375,2.1],'thermal_or_full_connection_process_qualification_required':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/kicad_sheet_writer.py',source]}}
(O/'route-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
