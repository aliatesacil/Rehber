import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Route standalone power-blade prototype; host migration and supply qualification remain open."""
from pathlib import Path
import os,json,math,hashlib,heapq,itertools,re,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/route-vertical-sim-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';D=O/'card';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=D/'unrouted.kicad_pcb';target=D/'rehber-power-blade.kicad_pcb';b=p.LoadBoard(str(source));by={f.GetReference():f for f in b.GetFootprints()};STEP=.025;NX=481;NY=249;layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];existing_vias={};created=[]
def xy(v):return(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def vec(q):return p.VECTOR2I(round((100+q[0])*1000000),round((100+q[1])*1000000))
def pad(ref,num):return next(q for q in by[ref].Pads()if q.GetNumber()==num)
def track(a,c,layer,net,width):
 if math.dist(a,c)<1e-8:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(width));t.SetLayer(layers[layer]);t.SetNet(b.FindNet(net));b.Add(t);created.append(t)
def via(q,net):
 key=(*[round(v/STEP)for v in q],net)
 if key in existing_vias:return
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(layer,p.FromMM(.5))for layer in layers];v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v);existing_vias[key]=q
# Bare lap lands have no paste. Through vias lie below the lap row.
portvias={}
for i in range(1,13):
 a=xy(pad('J2102',str(i)).GetPosition());q=(a[0],2.0);n=pad('J2102',str(i)).GetNetname();track(a,q,0,n,.3 if n in ['PRE_3V8','NRF_MAIN_3V8']else .2 if n=='GND'else .15);via(q,n);portvias[str(i)]=q
# Escape all eight original fine-pitch switch pins with F/In1 laser vias.
escapes={'1':(6.6,3.95),'2':(6.6,4.5),'3':(6.6,5.0),'4':(7.7,5.4),'5':(8.8,5.0),'6':(8.85,4.5),'7':(8.8,4.0),'8':(7.7,3.5)}
for n,q in escapes.items():
 net=pad('U3',n).GetNetname();track(xy(pad('U3',n).GetPosition()),q,0,net,.2 if net in ['PRE_3V8','NRF_MAIN_3V8','GND']else .15)
 if n=='4':via(q,net);continue
 v=p.PCB_VIA(b);v.SetPosition(vec(q));[v.SetWidth(l,p.FromMM(.3))for l in layers];v.SetDrill(p.FromMM(.1));v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu);v.SetNet(b.FindNet(net));b.Add(v);created.append(v)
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
  if via_mode and not allow_own:gs.append(all_pad_union.buffer(radius+.05,join_style=2))
  u=unary_union(gs);mask=shapely.intersects_xy(u,flatx,flaty).reshape((NX,NY));edge=.5+radius+.006;mask|=(xx<edge)|(yy<edge)|(xx>12.0-edge)|(yy>6.2-edge);maps.append(mask)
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
  if own or not any(mask[x,y]for mask in vb):
   for L in range(len(layers)):
    if L==l:continue
    v=(x,y,L);z=value+(5 if own else 200)
    if z<dist.get(v,10**15)and not blocked[L][x,y]:dist[v]=z;prev[v]=u;heapq.heappush(heap,(z+heuristic(v),next(counter),v))
 return None,'NO_PATH'
# Every branch is independently accepted later by native DRC and pad graph.
route_order=os.environ.get('POWER_BLADE_NET_ORDER','PRE_3V8,NRF_MAIN_3V8,NRF_MAIN_CT,NRF_MAIN_REQ,NRF_MAIN_PG,NRF_MAIN_QOD').split(',')
for net in route_order:
 pin={'PRE_3V8':'1','NRF_MAIN_3V8':'5','GND':'3','NRF_MAIN_REQ':'9','NRF_MAIN_PG':'11'}.get(net)
 root=portvias[pin]if pin else escapes['7'if net=='NRF_MAIN_CT'else'5'];rootlayer=2 if pin else 1
 width=.25 if net in ['PRE_3V8','NRF_MAIN_3V8']else .2 if net=='GND'else .15
 targets=[]
 for f in by.values():
  for q in f.Pads():
   if q.GetNetname()!=net:continue
   if f.GetReference()=='J2102':
    if q.GetNumber()!=pin:targets.append((portvias[q.GetNumber()],3,'port_'+q.GetNumber()))
   elif f.GetReference()=='U3':targets.append((escapes[q.GetNumber()],1,'U3.'+q.GetNumber()))
   else:targets.append((xy(q.GetPosition()),0,f.GetReference()+'.'+q.GetNumber()))
 targets.sort(key=lambda q:math.dist(root,q[0]))
 for endpoint,layer,label in targets:
  start=(round(root[0]/STEP),round(root[1]/STEP),rootlayer);goal=(round(endpoint[0]/STEP),round(endpoint[1]/STEP),layer);path,state=search(start,goal,net,width)
  fallback=False
  if path is None:path,state=search(start,goal,net,width,True);fallback=True
  if path is None:p.SaveBoard(str(O/'attempt-last-partial.kicad_pcb'),b);(O/'attempt-last-failure.json').write_text(json.dumps({'net':net,'target':label,'search_state':state,'route_order':route_order,'global_infeasibility_claim':False},indent=2)+'\n');raise RuntimeError((net,label,state))
  if layer==0:track(endpoint,(goal[0]*STEP,goal[1]*STEP),0,net,width)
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
# C17.2's F-side island needs its own return stitch to the inner GND planes.
via((3.7,5.4),'GND')
# Proper native GND pours, filled after signal routing with original rules.
for layer in layers:
 z=p.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet('GND'));z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.1));z.SetThermalReliefGap(p.FromMM(.2));z.SetThermalReliefSpokeWidth(p.FromMM(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
 for x,y in [(.5,.5),(11.5,.5),(11.5,5.7),(.5,5.7)]:z.Outline().Append(vec((x,y)).x,vec((x,y)).y)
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
  uid=ident('power-blade/conductor/'+str(i));i+=1;edits.append((a,z,re.sub(r'\(uuid "[^"\n]+"\)',lambda m:'(uuid "'+uid+'")',t)))
for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
target.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';q=subprocess.run([cli,'pcb','drc','--format','json','--schematic-parity','-o',str(D/'drc.json'),str(target)],capture_output=True,text=True,timeout=120);(D/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0
report={'status':'STANDALONE_POWER_BLADE_ROUTES_PENDING_INDEPENDENT_ACCEPTANCE','routes':records,'route_order':route_order,'track_via_count':i,'via_in_pad_or_pad_close_cases':via_in_pad,'filled_capped_via_process_qualified':False,'grid_mm':STEP,'through_via_diameter_drill_mm':[.5,.3],'signal_GND_power_width_mm':[.15,.2,.25],'microvia_OD_drill_mm':[.3,.1],'manual_U3_escape_positions':escapes,'U3_GND_throughvia_paste_overlap_requires_filled_capped_process':True,'host_NOT_migrated':True,'native_clearance_mm':.2,'native_GND_planes':4,'C17_GND_return_stitch_body_mm':[3.7,5.4],'thermal_or_full_connection_process_qualification_required':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/kicad_sheet_writer.py',source]}}
(O/'route-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
