#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Candidate signal search around the wide modem power path, never fabrication approval.
Run build_v10_board.py --skip-detours first, then this with pcbnew/numpy/Pillow,
then rebuild the board normally and run exact DRC/connectivity/ground checks.
Only inner signal layers are searched; the adjacent GND plane is preserved.
"""
import json,math,heapq,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import pcbnew as p
root=Path(__file__).resolve().parents[2];b=p.LoadBoard(str(root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'))
step=.05;ox=100.;oy=100.;W=920;H=800
layers=[p.In1_Cu,p.In2_Cu,p.In3_Cu]
mm=p.ToMM
px=lambda xy:(int(round((xy[0]-ox)/step)),int(round((xy[1]-oy)/step)))
xy=lambda q:(round(ox+q[0]*step,3),round(oy+q[1]*step,3))
point=lambda v:(mm(v.x),mm(v.y))
outline=[px((x+100,y+100)) for x,y in json.loads((root/'mechanical/v11/interface.json').read_text())['board']['outline_xy']]

def canvas(margin):
 im=Image.new('1',(W,H),1);d=ImageDraw.Draw(im);d.polygon(outline,fill=0)
 d.line(outline+[outline[0]],fill=1,width=math.ceil(2*margin/step))
 R=margin/step
 for x,y in outline:d.ellipse((math.floor(x-R),math.floor(y-R),math.ceil(x+R),math.ceil(y+R)),fill=1)
 return im,d

def capsule(d,a,c,r):
 u=px(a);v=px(c);R=r/step
 d.line([u,v],fill=1,width=math.ceil(2*R)+1)
 for x,y in [u,v]:d.ellipse((math.floor(x-R),math.floor(y-R),math.ceil(x+R),math.ceil(y+R)),fill=1)

def masks(net):
 ims=[canvas(.5+.075+.06) for _ in layers];vm,vd=canvas(.5+.25+.06)
 for t in b.GetTracks():
  if t.GetNetname()==net:continue
  if isinstance(t,p.PCB_VIA):
   a=point(t.GetPosition());r=mm(t.GetWidth(p.F_Cu))/2
   for im,d in ims:capsule(d,a,a,r+.15+.075+.04)
   capsule(vd,a,a,r+.15+.25+.04)
  else:
   a=point(t.GetStart());c=point(t.GetEnd());r=mm(t.GetWidth())/2
   if t.GetLayer() in layers:capsule(ims[layers.index(t.GetLayer())][1],a,c,r+.15+.075+.04)
   capsule(vd,a,c,r+.15+.25+.04)
 for f in b.GetFootprints():
  for pad in f.Pads():
   if pad.GetNetname()==net:continue
   # Through-via candidate must clear copper and holes on both outer sides.
   box=pad.GetBoundingBox();a=point(box.GetOrigin());z=point(box.GetEnd());m=.15+.25+.06
   vd.rectangle([px((a[0]-m,a[1]-m)),px((z[0]+m,z[1]+m))],fill=1)
 # Footprint keepouts are not included in board.Zones(). Respect both, using
 # transformed board coordinates; never drill through the eSIM/core keepouts.
 rule_areas=list(b.Zones())+[z for f in b.GetFootprints() for z in f.Zones()]
 for z in rule_areas:
  if not z.GetIsRuleArea():continue
  for i in range(z.Outline().OutlineCount()):
   contour=z.Outline().COutline(i)
   pts=[point(contour.CPoint(j)) for j in range(contour.PointCount())]
   targets=[]
   if z.GetDoNotAllowVias():targets.append((vd,.25+.04))
   if z.GetDoNotAllowTracks():
    targets.extend((ims[j][1],.075+.04) for j,layer in enumerate(layers) if z.GetLayerSet().Contains(layer))
   for draw,margin in targets:
    draw.polygon([px(a) for a in pts],fill=1)
    for a,c in zip(pts,pts[1:]+pts[:1]):capsule(draw,a,c,margin)
 return np.array([np.asarray(im,dtype=bool) for im,d in ims]),np.asarray(vm,dtype=bool)

steps=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,math.sqrt(2)),(1,-1,math.sqrt(2)),(-1,1,math.sqrt(2)),(-1,-1,math.sqrt(2))]

def route(net,start,end):
 blocks,via=masks(net);sx,sy=px(start);ex,ey=px(end)
 goals={(k,ex,ey) for k in range(3) if not blocks[k,ey,ex]}
 starts=[(k,sx,sy) for k in range(3) if not blocks[k,sy,sx]]
 assert starts and goals,(net,'endpoints blocked',starts,goals)
 dist={q:0 for q in starts};parent={};heap=[];counter=0
 def h(x,y):return math.hypot(ex-x,ey-y)
 for q in starts:heapq.heappush(heap,(h(sx,sy),0,q))
 found=None
 while heap:
  _,g,u=heapq.heappop(heap)
  if g!=dist.get(u):continue
  if u in goals:found=u;break
  k,x,y=u
  candidates=[]
  for dx,dy,cost in steps:
   nx,ny=x+dx,y+dy
   if not(0<=nx<W and 0<=ny<H) or blocks[k,ny,nx]:continue
   if dx and dy and (blocks[k,y,nx] or blocks[k,ny,x]):continue
   candidates.append(((k,nx,ny),cost))
  if not via[y,x]:
   for j in range(3):
    if j!=k and not blocks[j,y,x]:candidates.append(((j,x,y),50))
  for v,cost in candidates:
   alt=g+cost
   if alt+1e-8<dist.get(v,math.inf):
    dist[v]=alt;parent[v]=u;heapq.heappush(heap,(alt+h(v[1],v[2]),alt,v))
  counter+=1
  if counter%100000==0:print(net,'explored',counter,flush=True)
 assert found is not None,(net,'no path',counter)
 chain=[found]
 while chain[-1] in parent:chain.append(parent[chain[-1]])
 chain.reverse();groups=[];vias=[];pts=[xy(chain[0][1:])];layer=chain[0][0];prev_dir=None
 for old,new in zip(chain,chain[1:]):
  if new[0]!=old[0]:
   pt=xy(old[1:]);
   if pts[-1]!=pt:pts.append(pt)
   groups.append(dict(layer=b.GetLayerName(layers[layer]),points=pts));vias.append(pt)
   pts=[pt];layer=new[0];prev_dir=None;continue
  direction=(new[1]-old[1],new[2]-old[2])
  if prev_dir is not None and direction!=prev_dir:pts.append(xy(old[1:]))
  prev_dir=direction
 if pts[-1]!=xy(chain[-1][1:]):pts.append(xy(chain[-1][1:]))
 groups.append(dict(layer=b.GetLayerName(layers[layer]),points=pts))
 # Greedy visibility simplification stays inside the conservative free raster.
 for group in groups:
  li=layers.index(b.GetLayerID(group['layer']));points=group['points'];simple=[points[0]];i=0
  while i<len(points)-1:
   for j in range(len(points)-1,i,-1):
    a=np.array(px(points[i]));z=np.array(px(points[j]));n=max(2,int(np.linalg.norm(z-a)*3)+1)
    ray=np.rint(np.linspace(a,z,n)).astype(int)
    if not np.any(blocks[li,ray[:,1],ray[:,0]]):break
   simple.append(points[j]);i=j
  group['points']=simple
 groups[0]['points'][0]=start;groups[-1]['points'][-1]=end
 netcode=b.FindNet(net).GetNetCode()
 def vec(a):return p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1]))
 for g in groups:
  for a,z in zip(g['points'],g['points'][1:]):
   t=p.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(z));t.SetWidth(p.FromMM(.15));t.SetLayer(b.GetLayerID(g['layer']));t.SetNetCode(netcode);b.Add(t)
 for a in vias:
  v=p.PCB_VIA(b);v.SetPosition(vec(a));v.SetWidth(p.F_Cu,p.FromMM(.5));v.SetDrill(p.FromMM(.3));v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetViaType(p.VIATYPE_THROUGH);v.SetNetCode(netcode);b.Add(v)
 print(net,'PASS candidate',counter,'nodes',sum(len(g['points'])-1 for g in groups),'segments',len(vias),'new vias',flush=True)
 return dict(paths=groups,vias=vias)
if __name__=='__main__':
    adc='--adc' in sys.argv
    targets=[('ADC_LTE',(134.22,112.08),(136.25,124.25))] if adc else [('MCU_EN',(135.15,114.18),(124.8,122.45)),('BB_EN',(128.9,107.8),(133.2,119.95)),('CHARGE_ALLOW',(130.1,108),(104,132.8))]
    for net,_,_ in targets:
        assert not any(t.GetNetname()==net and not isinstance(t,p.PCB_VIA) and t.GetLayer() in layers for t in b.GetTracks()), 'Build with --skip-adc or --skip-detours first'
    result={'scope':'Raster candidates; exact KiCad DRC and connectivity verification required','grid_mm':step,'input_board_sha256':hashlib.sha256((root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest(),'nets':{}}
    for net,a,z in targets:result['nets'][net]=route(net,a,z)
    name='adc-routes.json' if adc else 'signal-detours.json'
    (root/'hardware/v10/electrical'/name).write_text(json.dumps(result,indent=2)+'\n')
