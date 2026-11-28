"""Route joint SIM/power card; all original parts preserved, both lap ports on B."""
from pathlib import Path
import os,json,math,hashlib,heapq,itertools,re,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/route-vertical-sim-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[1];O=R/'hardware/v10/research/merged-sim-power-placement';D=O/'card';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=D/'unrouted.kicad_pcb';target=D/'rehber-merged-sim-power-placement.kicad_pcb';b=p.LoadBoard(str(source));by={f.GetReference():f for f in b.GetFootprints()};STEP=.025;NX=641;NY=249;layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];existing_vias={};created=[]
def xy(v):return(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def vec(q):return p.VECTOR2I(round((100+q[0])*1000000),round((100+q[1])*1000000))
def pad(ref,num):return next(q for q in by[ref].Pads()if q.GetNumber()==num)
def track(a,c,layer,net,width):
 if math.dist(a,c)<1e-8:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(width));t.SetLayer(layers[layer]);t.SetNet(b.FindNet(net));b.Add(t);created.append(t)
def via(q,net,through=False):
 key=(*[round(v/STEP)for v in q],net)
 if key in existing_vias:return
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(layer,p.FromMM(.5))for layer in layers];v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH if through else p.VIATYPE_BLIND_BURIED);v.SetLayerPair(p.F_Cu,p.B_Cu)if through else v.SetLayerPair(p.In1_Cu,p.In2_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v);existing_vias[key]=q
# All functional component pads escape into In1 with filled/capped laser vias.
# Three deliberately NC SIM pads keep their original isolated net contracts.
Fpoints={};Bpoints={};paste_cases=[]
def micro(q,net,front):
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(l,p.FromMM(.3))for l in layers];v.SetDrill(p.FromMM(.1));v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu)if front else v.SetLayerPair(p.B_Cu,p.In2_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v)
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
   elif q.GetNumber()=='8':v=(5.1,1.325)
   elif q.GetNumber()=='4':v=(8.1,1.325)
   elif q.GetNumber()=='3':v=(7.125,2.5)
  track(a,v,0,net,.2 if net in ['PRE_3V8','NRF_MAIN_3V8','SIM_1V8','GND']else .15);Fpoints[f.GetReference(),q.GetNumber()]=v
  if f.GetReference()=='U3'and q.GetNumber()=='1':continue
  if f.GetReference()=='U3'and q.GetNumber()=='2':via(v,net,True);continue
  micro(v,net,True);paste_cases.append({'ref':f.GetReference(),'pin':q.GetNumber(),'net':net,'microvia_mm':v,'filled_capped_process_required':True})
for ref in ['J2002','J2102']:
 for q in by[ref].Pads():
  a=xy(q.GetPosition());n=q.GetNumber();net=q.GetNetname();v=(a[0],3.1 if int(n)%2 else 5.3)if ref=='J2002'else(a[0],2.1)
  if ref=='J2102'and n=='7':v=(8.375,2.1)
  track(a,v,3,net,.3 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='GND'else .15)
  if ref=='J2102'and n=='7':via(v,net,True)
  else:micro(v,net,False)
  Bpoints[ref,n]=v
track(Fpoints['U3','1'],Fpoints['U3','2'],0,'PRE_3V8',.2)
hubs={'PRE_3V8':(10.8,2.8),'NRF_MAIN_3V8':(12,2.8),'NRF_MAIN_REQ':(13.2,2.8),'NRF_MAIN_PG':(10.8,4),'SIM_1V8':(12,4),'ESIM_CLK':(13.2,4),'ESIM_IO':(10.8,5.2),'ESIM_RST':(12,5.2),'GND':(13.2,5.2)}
for net,q in hubs.items():via(q,net)
track(Fpoints['U3','4'],(8.375,2.1),1,'GND',.2)
for a,c in zip([Bpoints['J2002',n]for n in ['2','4','6']],[Bpoints['J2002',n]for n in ['4','6','8']]):track(a,c,2,'GND',.2)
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
 radius=.25 if via_mode else width/2;clear=.206;maps=[]
 for i,layer in enumerate(layers):
  gs=[g.buffer(radius+clear,join_style=2)for qid,g in padgeom.items()if next(q for q in pads if q.m_Uuid.AsString()==qid).GetNetname()!=net and next(q for q in pads if q.m_Uuid.AsString()==qid).IsOnLayer(layer)]
  for t in b.GetTracks():
   if t.GetNetname()==net or not t.IsOnLayer(layer):continue
   if isinstance(t,p.PCB_VIA):g=Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(layer))/2+radius+clear)
   else:g=LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2+radius+clear)
   gs.append(g)
  gs += [g.buffer(radius+.006,join_style=2)for g in rules[i]]
  if via_mode:
   gs += [Point(xy(t.GetPosition())).buffer(.556)for t in b.GetTracks()if isinstance(t,p.PCB_VIA)]
  if via_mode and not allow_own and i in [0,3]:gs.append(all_pad_union.buffer(radius+.05,join_style=2))
  u=unary_union(gs);mask=shapely.intersects_xy(u,flatx,flaty).reshape((NX,NY));edge=.5+radius+.006;mask|=(xx<edge)|(yy<edge)|(xx>16.0-edge)|(yy>6.2-edge);maps.append(mask)
 return maps
moves=[(1,0,10),(-1,0,10),(0,1,10),(0,-1,10),(1,1,14),(1,-1,14),(-1,1,14),(-1,-1,14)]
def search(start,goal,net,width,allow_own=False):
 blocked=obstacles(net,width);vb=obstacles(net,width,True,allow_own);s=tuple(start);g=tuple(goal)
 if blocked[s[2]][s[0],s[1]]or blocked[g[2]][g[0],g[1]]:return None,'ENDPOINT_BLOCKED'
 dist={s:0};prev={};heap=[(0,next(counter),s)];visited=0;closed=set()
 def heuristic(q):return 10*max(abs(q[0]-g[0]),abs(q[1]-g[1]))+4*min(abs(q[0]-g[0]),abs(q[1]-g[1]))+80*int(q[2]!=g[2])
 while heap:
  _,_,u=heapq.heappop(heap)
  if u in closed:continue
  closed.add(u)
  if u==g:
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
  own=(x,y,net)in existing_vias
  if own or not any(vb[L][x,y]for L in [1,2]):
   for L in [1,2]:
    if L==l:continue
    v=(x,y,L);z=value+(5 if own else 200)
    if z<dist.get(v,10**15)and not blocked[L][x,y]:dist[v]=z;prev[v]=u;heapq.heappush(heap,(z+heuristic(v),next(counter),v))
 return None,'NO_PATH'
# Core transitions are under the SIM package and need fabrication acceptance.
route_order=os.environ.get('MERGED_CARD_NET_ORDER','NRF_MAIN_3V8,PRE_3V8,ESIM_IO,ESIM_RST,ESIM_CLK,SIM_1V8,NRF_MAIN_CT,NRF_MAIN_REQ,NRF_MAIN_PG,NRF_MAIN_QOD').split(',')
for net in route_order:
 root=hubs.get(net,Fpoints['U3','7'if net=='NRF_MAIN_CT'else'5']);rootlayer=1;width=.25 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='SIM_1V8'else .15
 targets=[]
 for (ref,n),q in Fpoints.items():
  if (ref,n)==('U3','1'):continue
  if pad(ref,n).GetNetname()==net:targets.append((q,2 if(ref,n)==('U3','2')else 1,ref+'.'+n))
 for (ref,n),q in Bpoints.items():
  if pad(ref,n).GetNetname()==net:targets.append((q,2,ref+'.'+n))
 targets.sort(key=lambda q:(math.dist(root,q[0]),q[2]))
 for endpoint,layer,label in targets:
  start=(round(root[0]/STEP),round(root[1]/STEP),rootlayer);goal=(round(endpoint[0]/STEP),round(endpoint[1]/STEP),layer);path,state=search(start,goal,net,width)
  fallback=False
  if path is None:path,state=search(start,goal,net,width,True);fallback=True
  if path is None:p.SaveBoard(str(O/'attempt-last-partial.kicad_pcb'),b);(O/'attempt-last-failure.json').write_text(json.dumps({'net':net,'target':label,'search_state':state,'route_order':route_order,'global_infeasibility_claim':False},indent=2)+'\n');raise RuntimeError((net,label,state))
  run_start=path[0];previous=path[0];direction=None
  for q in path[1:]:
   if q[2]!=previous[2]:
    track((run_start[0]*STEP,run_start[1]*STEP),(previous[0]*STEP,previous[1]*STEP),previous[2],net,width);point=(q[0]*STEP,q[1]*STEP);already=(q[0],q[1],net)in existing_vias
    if not already and all_pad_union.buffer(.30,join_style=2).covers(Point(point)):via_in_pad.append({'net':net,'location_mm':point,'filled_capped_process_qualification_required':True})
    via(point,net);run_start=q;direction=None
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
 for x,y in [(.5,.5),(15.5,.5),(15.5,5.7),(.5,5.7)]:z.Outline().Append(vec((x,y)).x,vec((x,y)).y)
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
report={'status':'MERGED_SIM_POWER_ROUTES_PENDING_INDEPENDENT_NATIVE_ACCEPTANCE','routes':records,'route_order':route_order,'track_via_count':i,'buried_core_under_outer_pad_projection_cases':via_in_pad,'filled_capped_via_process_qualified':False,'grid_mm':STEP,'through_and_buried_core_via_diameter_drill_mm':[.5,.3],'buried_core_layers':['In1.Cu','In2.Cu'],'HDI_core_lamination_and_double_sided_laser_process_NOT_approved':True,'signal_GND_power_width_mm':[.15,.2,.25],'microvia_OD_drill_mm':[.3,.1],'component_laser_escape_paste_cases':paste_cases,'core_transition_hubs':hubs,'all_filled_capped_and_under_package_holes_need_manufacturer_approval':True,'host_NOT_migrated':True,'native_clearance_mm':.2,'native_GND_planes':4,'U3_GND_return_stitch_body_mm':[8.375,2.1],'thermal_or_full_connection_process_qualification_required':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/kicad_sheet_writer.py',source]}}
(O/'route-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
