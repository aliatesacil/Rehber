#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Deterministic two-layer grid routing. KiCad DRC is authoritative, not this router."""
import pcbnew as p, math, heapq, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];path=ROOT/'hardware/v02/rehber.kicad_pcb';b=p.LoadBoard(str(path))
for tr in list(b.GetTracks()):b.Remove(tr)
STEP=.2;W=211;H=256;CLEAR=.2;TW=.3;VR=.325
# Layer 0 front, layer 1 back; grid maps record inflated foreign copper.
occ=[{},{}];padarea=set();groups={};pads=[];vias={}
def grid(v):return round((p.ToMM(v)-100)/STEP)
def mm(n):return 100+n*STEP
def circle_cells(x,y,r):
 for a in range(math.floor(x-r),math.ceil(x+r)+1):
  for c in range(math.floor(y-r),math.ceil(y+r)+1):
   if (a-x)**2+(c-y)**2 <= r*r+.001:yield a,c
for fp in b.GetFootprints():
 for pad in fp.Pads():
  n=pad.GetNetCode();v=pad.GetPosition();x=grid(v.x);y=grid(v.y)
  ls=[0,1] if pad.GetAttribute() in (p.PAD_ATTRIB_PTH,p.PAD_ATTRIB_NPTH) else [0]
  box=pad.GetBoundingBox();loX=(p.ToMM(box.GetX())-100)/STEP;loY=(p.ToMM(box.GetY())-100)/STEP
  hiX=loX+p.ToMM(box.GetWidth())/STEP;hiY=loY+p.ToMM(box.GetHeight())/STEP
  inflate=(CLEAR+TW/2+.12)/STEP
  for i in range(math.floor(loX-inflate),math.ceil(hiX+inflate)+1):
   for j in range(math.floor(loY-inflate),math.ceil(hiY+inflate)+1):
    for l in ls:occ[l].setdefault((i,j),set()).add(n if n else -99)
  for i in range(math.floor(loX-1),math.ceil(hiX+1)+1):
   for j in range(math.floor(loY-1),math.ceil(hiY+1)+1):padarea.add((i,j))
  if n:
   groups.setdefault(n,[]).append((x,y,ls,v,fp.GetReference(),pad.GetNumber()))
for l in (0,1):
 for x in range(W):
  for y in range(H):
   if x<4 or y<4 or x>W-5 or y>H-5 or (14.5<=x*STEP<=27.5 and 18.3<=y*STEP<=26):occ[l].setdefault((x,y),set()).add(-1)
def free(l,x,y,n):return 0<=x<W and 0<=y<H and not (occ[l].get((x,y),set())-{n})
def viafree(x,y,n):
 if (x,y) in padarea:return False
 if any((x-a)**2+(y-c)**2<9 and (x,y)!=(a,c) for a,c in vias):return False
 return all(free(l,a,c,n) for l in (0,1) for a,c in circle_cells(x,y,1.6))
def route(src,tgt,n):
 goals={(tgt[0],tgt[1],l) for l in tgt[2]};starts=[(src[0],src[1],l) for l in src[2]]
 h=lambda x,y:abs(x-tgt[0])+abs(y-tgt[1]);q=[];dist={};prev={}
 for s in starts:dist[s]=0;heapq.heappush(q,(h(*s[:2]),0,s))
 while q:
  _,d,cur=heapq.heappop(q)
  if dist.get(cur)!=d:continue
  if cur in goals:
   out=[cur]
   while cur in prev:cur=prev[cur];out.append(cur)
   return out[::-1]
  x,y,l=cur
  nxt=[(x+1,y,l,1),(x-1,y,l,1),(x,y+1,l,1),(x,y-1,l,1)]
  if viafree(x,y,n):nxt.append((x,y,1-l,14))
  for a,c,k,cost in nxt:
   if not free(k,a,c,n):continue
   s=(a,c,k);nd=d+cost
   if nd<dist.get(s,1e12):dist[s]=nd;prev[s]=cur;heapq.heappush(q,(nd+h(a,c),nd,s))
 return None
def point(x,y):return p.VECTOR2I(p.FromMM(mm(x)),p.FromMM(mm(y)))
def track(a,c,layer,n):
 if a==c:return
 t=p.PCB_TRACK(b);t.SetStart(a);t.SetEnd(c);t.SetWidth(p.FromMM(TW));t.SetLayer(p.F_Cu if layer==0 else p.B_Cu);t.SetNetCode(n);b.Add(t)
def install(path,src,tgt,n):
 track(src[3],point(*path[0][:2]),path[0][2],n);track(point(*path[-1][:2]),tgt[3],path[-1][2],n)
 for x,y,l in path:
  for a,c in circle_cells(x,y,(TW+CLEAR+.10)/STEP):occ[l].setdefault((a,c),set()).add(n)
 # Compress collinear grid segments.
 start=path[0];prev=path[0];direction=None
 for cur in path[1:]:
  if cur[2]!=prev[2]:
   track(point(*start[:2]),point(*prev[:2]),prev[2],n)
   v=p.PCB_VIA(b);v.SetPosition(point(*cur[:2]));v.SetWidth(p.F_Cu,p.FromMM(VR*2));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNetCode(n);
   if (cur[0],cur[1]) not in vias:b.Add(v);vias[(cur[0],cur[1])]=n
   for l in (0,1):
    for a,c in circle_cells(cur[0],cur[1],(VR+CLEAR+TW/2+.12)/STEP):occ[l].setdefault((a,c),set()).add(n)
   start=cur;direction=None
  else:
   d=(cur[0]-prev[0],cur[1]-prev[1])
   if direction is not None and d!=direction:track(point(*start[:2]),point(*prev[:2]),prev[2],n);start=prev
   direction=d
  prev=cur
 track(point(*start[:2]),point(*prev[:2]),prev[2],n)
# Small nets first, ground last. Tree routing from closest connected pad.
failed=[]
for n,ps in sorted(groups.items(),key=lambda kv:(0 if b.FindNet(kv[0]).GetNetname() in ('BAT_FUSED','DRAIN_L','VMOTOR','GND','VBAT','GATE_L') else 1,len(kv[1]),kv[0])):
 connected=[ps[0]];todo=ps[1:]
 while todo:
  choices=sorted(((abs(s[0]-t[0])+abs(s[1]-t[1]),i,s,t) for i,t in enumerate(todo) for s in connected),key=lambda x:x[0]);found=False
  for _,i,src,tgt in choices:
   path=route(src,tgt,n)
   if path is not None:
    install(path,src,tgt,n);connected.append(todo.pop(i));found=True;break
  if not found:
   failed.extend([(n,t[4],t[5]) for t in todo]);break
 print(b.FindNet(n).GetNetname(),len(ps),'pads', 'FAILED' if not found and len(ps)>1 else 'OK',flush=True)
p.SaveBoard(str(ROOT/'hardware/v02/rehber.kicad_pcb'),b)
(ROOT/'hardware/v02/routing.json').write_text(json.dumps({'unrouted':failed,'track_width_mm':TW,'via_diameter_mm':VR*2,'via_drill_mm':.3},indent=2))
if failed:raise SystemExit('Unrouted: '+str(failed))
