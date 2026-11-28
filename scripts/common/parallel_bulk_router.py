import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Deterministic F/In1 grid routes; native DRC remains authoritative."""
import math,heapq,itertools,uuid
import numpy as np
import shapely
from shapely.geometry import box,Point,LineString
from shapely.ops import unary_union
import pcbnew as p
NS=uuid.UUID('2d1968c1-224a-4944-b5e0-7753d60ec129')
class Router:
 def __init__(self,board,outline,layers=None,ground_area=None):
  self.b=board;self.outline=outline;self.step=.025;self.x0=23.6;self.y0=5.7;self.nx=833;self.ny=793;self.xx,self.yy=np.meshgrid(self.x0+np.arange(self.nx)*self.step,self.y0+np.arange(self.ny)*self.step);self.layers=layers or[p.F_Cu,p.In1_Cu];self.ground_area=ground_area or box(23.8,8,44.0,24.7);self.copper=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];self.items=[];self.allpads=[];self.pad_layers=[];self.holes=[];self.newids=[];self.routes=[];self.vias=[]
  self.by={f.GetReference():f for f in board.GetFootprints()};self.codes={q.GetNetname():q.GetNetCode() for f in board.GetFootprints()for q in f.Pads()if q.GetNetname()}
  for f in board.GetFootprints():
   for pad in f.Pads():
    bb=pad.GetBoundingBox();r=box(p.ToMM(bb.GetX())-100,p.ToMM(bb.GetY())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)
    self.allpads.append(r)
    for l in self.copper:
     if pad.IsOnLayer(l):self.items.append((l,pad.GetNetname(),r));self.pad_layers.append((l,r))
  for q in board.GetTracks():
   if isinstance(q,p.PCB_VIA):
    at=self.pos(q.GetPosition());r=Point(at).buffer(p.ToMM(q.GetWidth(p.F_Cu))/2)
    self.holes.append((Point(at),p.ToMM(q.GetDrillValue())/2))
    for l in self.copper:
     if q.IsOnLayer(l):self.items.append((l,q.GetNetname(),r))
   elif q.GetLayer() in self.copper:self.items.append((q.GetLayer(),q.GetNetname(),LineString([self.pos(q.GetStart()),self.pos(q.GetEnd())]).buffer(p.ToMM(q.GetWidth())/2)))
 def pos(self,q):return (p.ToMM(q.x)-100,p.ToMM(q.y)-100)
 def xy(self,q):return p.VECTOR2I(p.FromMM(float(q[0]+100)),p.FromMM(float(q[1]+100)))
 def pad(self,ref,num):return next(q for q in self.by[ref].Pads()if q.GetNumber()==str(num))
 def uid(self,obj,name):obj.m_Uuid.Clone(p.KIID(str(uuid.uuid5(NS,name))));self.newids.append(obj.m_Uuid.AsString())
 def masks(self,net,width):
  out=[];domain=self.outline.buffer(-.5-width/2-.002)
  for layer in self.layers:
   shapes=[g for l,n,g in self.items if l==layer and n!=net and g.intersects(box(self.x0-1,self.y0-1,45.5,26.5))];blocked=unary_union(shapes).buffer(.205+width/2+self.step/math.sqrt(2))
   out.append(shapely.contains_xy(domain,self.xx,self.yy)&~shapely.intersects_xy(blocked,self.xx,self.yy))
  return np.array(out)
 def via_mask(self,net,micro=True):
  layers=self.layers if micro else self.copper;radius=.15 if micro else .3;drill=.05 if micro else .15
  shapes=[g for l,n,g in self.items if l in layers and n!=net and g.intersects(box(self.x0-1,self.y0-1,45.5,26.5))];blocked=unary_union(shapes).buffer(radius+.205+self.step/math.sqrt(2))
  pads=[g for l,g in self.pad_layers if l in layers and g.intersects(box(self.x0-1,self.y0-1,45.5,26.5))];holes=unary_union(pads).buffer(drill+.10+self.step/math.sqrt(2));hole_spacing=unary_union([g.buffer(r+drill+.255+self.step/math.sqrt(2))for g,r in self.holes]);allowed=self.outline.buffer(-.505-radius)
  hall=unary_union([box(x-1.15,19.25,x+1.15,21.55)for x in [32.75,37.25]]+[box(x-.7,19.7,x+.7,21.1)for x in [30.5,39.5]]).buffer(radius+.1+self.step/math.sqrt(2))
  return ~shapely.intersects_xy(hall,self.xx,self.yy)&shapely.contains_xy(allowed,self.xx,self.yy)&~shapely.intersects_xy(blocked,self.xx,self.yy)&~shapely.intersects_xy(holes,self.xx,self.yy)&~shapely.intersects_xy(hole_spacing,self.xx,self.yy)
 def snap(self,xy):return (round((xy[0]-self.x0)/self.step),round((xy[1]-self.y0)/self.step))
 def coord(self,x,y):return (round(float(self.x0+x*self.step),6),round(float(self.y0+y*self.step),6))
 def via(self,net,xy,name,micro=True):
  diameter,drill,kind=(.3,.1,p.VIATYPE_MICROVIA)if micro else(.6,.3,p.VIATYPE_THROUGH);start,end=((p.F_Cu,p.In1_Cu)if self.layers[0]==p.F_Cu else(p.In2_Cu,p.B_Cu))if micro else(p.F_Cu,p.B_Cu)
  q=p.PCB_VIA(self.b);q.SetPosition(self.xy(xy));q.SetWidth(p.F_Cu,p.FromMM(diameter));q.SetDrill(p.FromMM(drill));q.SetViaType(kind);q.SetLayerPair(start,end);q.SetNetCode(self.codes[net]);self.uid(q,name);self.b.Add(q)
  shape=Point(xy).buffer(diameter/2)
  for l in (self.layers if micro else self.copper):self.items.append((l,net,shape))
  self.holes.append((Point(xy),drill/2));self.vias.append({'uuid':q.m_Uuid.AsString(),'net':net,'body_XY_mm':list(xy),'diameter_mm':diameter,'drill_mm':drill,'type':('MICROVIA_F_In1'if self.layers[0]==p.F_Cu else'MICROVIA_In2_B')if micro else'THROUGH_F_B'});return q
 def addtrack(self,net,a,b,layer,width,name):
  if math.dist(a,b)<1e-7:return
  q=p.PCB_TRACK(self.b);q.SetStart(self.xy(a));q.SetEnd(self.xy(b));q.SetLayer(layer);q.SetWidth(p.FromMM(width));q.SetNetCode(self.codes[net]);self.uid(q,name);self.b.Add(q);self.items.append((layer,net,LineString([a,b]).buffer(width/2)))
 def route(self,net,start,end,width,label,startlayer=0,endlayer=0,allow_vias=True):
  masks=self.masks(net,width);via=self.via_mask(net) if allow_vias else None;sx,sy=self.snap(start);tx,ty=self.snap(end);s=(startlayer,sx,sy);t=(endlayer,tx,ty)
  for l,x,y in [s,t]:assert 0<=x<self.nx and 0<=y<self.ny and masks[l,y,x],(label,'blocked endpoint',l,x,y,start,end)
  def heuristic(q):return math.hypot(q[1]-tx,q[2]-ty)+(0 if q[0]==endlayer else 20)
  heap=[(heuristic(s),0,s)];dist={s:0};prev={};done=False
  while heap:
   _,g,q=heapq.heappop(heap)
   if g!=dist[q]:continue
   if q==t:done=True;break
   l,x,y=q
   for dx,dy in [(1,0),(0,1),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
    X,Y=x+dx,y+dy
    if not(0<=X<self.nx and 0<=Y<self.ny and masks[l,Y,X]):continue
    Q=(l,X,Y);ng=g+math.hypot(dx,dy)
    if ng<dist.get(Q,math.inf):dist[Q]=ng;prev[Q]=q;heapq.heappush(heap,(ng+heuristic(Q),ng,Q))
   if allow_vias and via[y,x] and masks[1-l,y,x]:
    Q=(1-l,x,y);ng=g+24
    if ng<dist.get(Q,math.inf):dist[Q]=ng;prev[Q]=q;heapq.heappush(heap,(ng+heuristic(Q),ng,Q))
  assert done,(label,'no path',len(dist))
  path=[t]
  while path[-1]!=s:path.append(prev[path[-1]])
  path.reverse();pieces=[];current=[start,self.coord(sx,sy)];layer=startlayer
  for u,v in zip(path,path[1:]):
   if u[0]!=v[0]:
    pieces.append((layer,current));xy=self.coord(u[1],u[2]);self.via(net,xy,label+'_via_'+str(len(pieces)));layer=v[0];current=[xy]
   else:current.append(self.coord(v[1],v[2]))
  current.append(end);pieces.append((layer,current));length=0;segments=[]
  for l,points in pieces:
   clean=[]
   for pt in points:
    if clean and math.dist(pt,clean[-1])<1e-8:continue
    if len(clean)>1:
     a,b=clean[-2:];cross=(b[0]-a[0])*(pt[1]-b[1])-(b[1]-a[1])*(pt[0]-b[0]);dot=(b[0]-a[0])*(pt[0]-b[0])+(b[1]-a[1])*(pt[1]-b[1])
     if abs(cross)<1e-10 and dot>=0:clean.pop()
    clean.append(pt)
   for a,b in zip(clean,clean[1:]):
    if math.dist(a,b)<1e-8:continue
    self.addtrack(net,a,b,self.layers[l],width,label+'_segment_'+str(len(segments)));length+=math.dist(a,b);segments.append({'layer':self.b.GetLayerName(self.layers[l]),'start':list(a),'end':list(b)})
  row={'label':label,'net':net,'width_mm':width,'start_body_XY_mm':list(start),'end_body_XY_mm':list(end),'trace_length_mm':length,'segments':segments};self.routes.append(row);print(label,round(length,3),'mm',len(pieces)-1,'layer changes',flush=True);return row
 def connect(self,a,b,width,label):
  A,B=self.pad(*a),self.pad(*b);assert A.GetNetname()==B.GetNetname();return self.route(A.GetNetname(),self.pos(A.GetPosition()),self.pos(B.GetPosition()),width,label)
 def ground(self,ref,num):
  pad=self.pad(ref,num);assert pad.GetNetname()=='GND';width=.15 if ref in ['R12','C14']else .25;xy=self.pos(pad.GetPosition());mask=self.via_mask('GND',micro=True);candidates=[]
  for iy,ix in zip(*np.where(mask)):
   pt=self.coord(ix,iy);d=math.dist(xy,pt)
   if .5<=d<=1.5 and self.ground_area.covers(Point(pt)):candidates.append((d,pt))
  for _,pt in sorted(candidates)[:24]:
   try:row=self.route('GND',xy,pt,width,'ground_'+ref,allow_vias=False)
   except AssertionError:continue
   via=self.via('GND',pt,'ground_via_'+ref,micro=True);row['target_via_uuid']=via.m_Uuid.AsString();return
  reusable=sorted((math.dist(xy,v['body_XY_mm']),v)for v in self.vias if v['net']=='GND'and math.dist(xy,v['body_XY_mm'])<=3.5)
  for _,v in reusable:
   try:row=self.route('GND',xy,v['body_XY_mm'],width,'ground_'+ref,allow_vias=False)
   except AssertionError:continue
   row['target_via_uuid']=v['uuid'];row['shared_existing_local_GND_via']=True;return
  raise AssertionError(('no ground route',ref))
