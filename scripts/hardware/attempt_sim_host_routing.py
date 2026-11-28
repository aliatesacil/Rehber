import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""UNACCEPTED exploratory local router. Failure is expected; never updates the review PCB."""
from pathlib import Path
import os,json,math,hashlib,heapq,itertools,re
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/sim-host-route-'+k.lower())
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/sim-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists()
b=p.LoadBoard(str(H/'refilled-before-routing.kicad_pcb'));by={f.GetReference():f for f in b.GetFootprints()};layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];STEP=.025;X0=22;Y0=2;NX=361;NY=401;created=[];records=[]
xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def vec(q):return p.VECTOR2I(round((100+q[0])*1000000),round((100+q[1])*1000000))
def pad(ref,num):return next(q for q in by[ref].Pads()if q.GetNumber()==num)
def track(a,c,layer,net,width):
 if math.dist(a,c)<1e-8:return
 t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(c));t.SetWidth(p.FromMM(width));t.SetLayer(layers[layer]);t.SetNet(b.FindNet(net));b.Add(t);created.append(t)
def via(q,net,pair=None):
 v=p.PCB_VIA(b);v.SetPosition(vec(q));v.SetNet(b.FindNet(net));micro=pair is not None
 for l in layers:v.SetWidth(l,p.FromMM(.3 if micro else .5))
 v.SetDrill(p.FromMM(.1 if micro else .3));v.SetViaType(p.VIATYPE_MICROVIA if micro else p.VIATYPE_BLIND_BURIED);v.SetLayerPair(*(pair if micro else[p.In1_Cu,p.In2_Cu]));b.Add(v);created.append(v)
# Alternating F/In1 signal and return microvia columns clear the 0.4 mm lap pitch.
for i in range(1,9):
 a=xy(pad('J2001',str(i)).GetPosition());q=(24.75 if i%2 else 25.25,a[1]);n=pad('J2001',str(i)).GetNetname();track(a,q,0,n,.10 if i%2==0 else .20 if i==1 else .15);via(q,n,[p.F_Cu,p.In1_Cu])
# Each signal gets a reserved inner-layer escape before the shared routing step.
for i in [1,3,5,7]:
 n=pad('J2001',str(i)).GetNetname();y=xy(pad('J2001',str(i)).GetPosition())[1];track((24.75,y),(23.8,y),1,n,.2 if i==1 else .15);via((23.8,y),n)
# Separate B/In2 laser escapes avoid four 0.5 mm through vias on 0.5 mm pitch.
for n in ['16','17','18','19']:
 a=xy(pad('U901',n).GetPosition());q=(26.775,a[1]);net=pad('U901',n).GetNetname();track(a,q,3,net,.2 if n=='19'else .15);via(q,net,[p.B_Cu,p.In2_Cu])
r_escapes={}
for ref,y in [('R922',4.6),('R921',5.3),('R920',4.6)]:
 for n,dx in [('1',-.4),('2',.4)]:
  a=xy(pad(ref,n).GetPosition());q=(round((a[0]+dx)/STEP)*STEP,y);net=pad(ref,n).GetNetname();q=(24.425,4.1)if(ref,n)==('R922','1')else q;track(a,q,3,net,.15);via(q,net,[p.B_Cu,p.In2_Cu]);r_escapes[ref,n]=q
pads=[q for f in by.values()for q in f.Pads()];padgeom={}
for q in pads:
 bb=q.GetBoundingBox();padgeom[q.m_Uuid.AsString()]=box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)
all_pad_union=unary_union(list(padgeom.values()));rules=[[]for _ in layers]
for z in list(b.Zones())+[z for f in by.values()for z in f.Zones()]:
 if not z.GetIsRuleArea():continue
 ps=z.Outline()
 for k in range(ps.OutlineCount()):
  ring=ps.COutline(k);g=Polygon([xy(ring.CPoint(j))for j in range(ring.PointCount())])
  for i,l in enumerate(layers):
   if z.IsOnLayer(l):rules[i].append(g)
xx,yy=np.meshgrid(X0+np.arange(NX)*STEP,Y0+np.arange(NY)*STEP,indexing='ij');flatx=xx.ravel();flaty=yy.ravel();counter=itertools.count()
def obstacles(net,width,via_mode=False):
 radius=.25 if via_mode else width/2;clear=.206;maps=[]
 for i,layer in enumerate(layers):
  gs=[padgeom[q.m_Uuid.AsString()].buffer(radius+clear,join_style=2)for q in pads if q.GetNetname()!=net and q.IsOnLayer(layer)]
  for t in b.GetTracks():
   if t.GetNetname()==net or not t.IsOnLayer(layer):continue
   gs.append(Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(layer))/2+radius+clear)if isinstance(t,p.PCB_VIA)else LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2+radius+clear))
  gs += [g.buffer(radius+.006,join_style=2)for g in rules[i]]
  if via_mode:
   gs += [Point(xy(t.GetPosition())).buffer(.25+.15+p.ToMM(t.GetDrillValue())/2+.006)for t in b.GetTracks()if isinstance(t,p.PCB_VIA)]
   # Buried core via does not enter the two outer paste/land layers.
   if i in [0,3]:gs.append(all_pad_union.buffer(radius+.05,join_style=2))
  u=unary_union(gs);mask=shapely.intersects_xy(u,flatx,flaty).reshape((NX,NY));mask|=(xx<23.5+radius+.006)|(yy<2.5+radius+.006);maps.append(mask)
 return maps
moves=[(1,0,10),(-1,0,10),(0,1,10),(0,-1,10),(1,1,14),(1,-1,14),(-1,1,14),(-1,-1,14)]
def grid(q,l):return(round((q[0]-X0)/STEP),round((q[1]-Y0)/STEP),l)
def point(q):return(X0+q[0]*STEP,Y0+q[1]*STEP)
def search(start,goal,net,width):
 blocked=obstacles(net,width);vb=obstacles(net,width,True);s=grid(*start);g=grid(*goal)
 
 if blocked[s[2]][s[0],s[1]]:p.SaveBoard(str(O/'blocked-start.kicad_pcb'),b);raise RuntimeError(('START_BLOCKED',net,start))
 assert not blocked[g[2]][g[0],g[1]],('GOAL_BLOCKED',net,goal)
 own={}
 for v in b.GetTracks():
  if isinstance(v,p.PCB_VIA)and v.GetNetname()==net:
   x,y,_=grid(xy(v.GetPosition()),0);own.setdefault((x,y),set()).update(i for i,l in enumerate(layers)if v.IsOnLayer(l))
 dist={s:0};prev={};heap=[(0,next(counter),s)];closed=set()
 def h(q):return 10*max(abs(q[0]-g[0]),abs(q[1]-g[1]))+4*min(abs(q[0]-g[0]),abs(q[1]-g[1]))+80*int(q[2]!=g[2])
 while heap:
  _,_,u=heapq.heappop(heap)
  if u in closed:continue
  closed.add(u)
  if u==g:
   path=[u]
   while u in prev:u=prev[u];path.append(u)
   return path[::-1],len(closed)
  if len(closed)>600000:raise RuntimeError(('SEARCH_LIMIT',net))
  x,y,l=u;value=dist[u]
  candidates=[]
  for dx,dy,c in moves:
   X,Y=x+dx,y+dy
   if not(0<=X<NX and 0<=Y<NY)or blocked[l][X,Y]:continue
   if dx and dy and(blocked[l][X,y]or blocked[l][x,Y]):continue
   candidates.append(((X,Y,l),c))
  allowed=own.get((x,y),set())
  if l in allowed:
   candidates += [((x,y,L),5)for L in allowed if L!=l and not blocked[L][x,y]]
  if l in [1,2] and not any(vb[L][x,y]for L in [1,2]):
   candidates += [((x,y,L),200)for L in [1,2]if L!=l and not blocked[L][x,y]]
  for v,c in candidates:
   z=value+c
   if z<dist.get(v,10**15):dist[v]=z;prev[v]=u;heapq.heappush(heap,(z+h(v),next(counter),v))
 p.SaveBoard(str(O/'failed-local-search.kicad_pcb'),b);(O/'failed-local-search.json').write_text(json.dumps({'net':net,'start':start,'goal':goal,'earlier_routes':records,'local_search_failure_NOT_global_infeasibility':True},indent=2)+'\n');raise RuntimeError(('NO_PATH',net,start,goal))
def route(net,a,al,c,cl,width):
 path,visited=search((a,al),(c,cl),net,width);s=path[0];previous=s;direction=None
 track(a,point(s),al,net,width);track(c,point(path[-1]),cl,net,width)
 for q in path[1:]:
  if q[2]!=previous[2]:
   track(point(s),point(previous),previous[2],net,width)
   pp=point(q);existing=any(isinstance(v,p.PCB_VIA)and v.GetNetname()==net and math.dist(xy(v.GetPosition()),pp)<1e-6 and v.IsOnLayer(layers[q[2]])and v.IsOnLayer(layers[previous[2]])for v in b.GetTracks())
   if not existing:via(pp,net)
   s=q;direction=None
  else:
   d=(q[0]-previous[0],q[1]-previous[1])
   if direction is not None and d!=direction:track(point(s),point(previous),previous[2],net,width);s=previous
   direction=d
  previous=q
 track(point(s),point(previous),previous[2],net,width);records.append({'net':net,'visited':visited,'grid_steps':len(path)});print(net,'routed',flush=True)
connections=[('R922','3','ESIM_CLK','18','SIM_CLK_1V8'),('R921','5','ESIM_IO','17','SIM_IO_1V8'),('R920','7','ESIM_RST','16','SIM_RST_1V8')]
order=os.environ.get('SIM_HOST_ROUTE_ORDER','R922,R921,R920').split(',');connections.sort(key=lambda q:order.index(q[0]))
route('SIM_1V8',(23.8,xy(pad('J2001','1').GetPosition())[1]),2,(26.775,7.25),2,.20)
for ref,pin,net,mpin,mnet in connections:
 y=xy(pad('U901',mpin).GetPosition())[1];route(mnet,r_escapes[ref,'1'],2,(26.775,y),2,.15)
 y=xy(pad('J2001',pin).GetPosition())[1];route(net,(23.8,y),2,r_escapes[ref,'2'],2,.15)
# Explicit common return tree; existing thermal-bank through via is its root.
for n in ['2','4','6','8']:
 route('GND',(25.25,xy(pad('J2001',n).GetPosition())[1]),1,(29.15,8.25),1,.15)
p.ZONE_FILLER(b).Fill(b.Zones());target=O/'routing-candidate.kicad_pcb';p.SaveBoard(str(target),b)
# Stable UUIDs only for new copper; original object identities never changed.
raw=target.read_text()
for i,t in enumerate(created):raw=raw.replace(t.m_Uuid.AsString(),ident('sim-host/new-copper/'+str(i)))
target.write_text(raw)
(O/'route-check.json').write_text(json.dumps({'status':'ROUTED_SEVEN_SIGNAL_SUPPLY_BRANCHES_PENDING_NATIVE_ACCEPTANCE','routes':records,'new_copper_items':len(created),'microvia_OD_drill_mm':[.3,.1],'microvia_layer_pairs':['F.Cu-In1.Cu','B.Cu-In2.Cu'],'throughvia_OD_drill_mm':[.5,.3],'source_rules_NOT_relaxed':True,'zone_fill_recomputed_with_keepouts':True,'HDI_stack_and_lap_process_NOT_supplier_approved':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
