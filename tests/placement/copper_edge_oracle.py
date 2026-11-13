"""Independent polygon/segment-distance oracle for accepted copper envelopes."""
import json,math,random,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'scripts'))
from edge_placement_constraints import edge_audit,limits
p=json.loads((R/'hardware/v10/research/nrf9151-edge-placement/fixture2mm/problem.json').read_text());poly=p['copper_edge_rules']['outline_um'];segments=list(zip(poly,poly[1:]+poly[:1]))
def inside(pt):
 x,y=pt;hit=False
 for a,b in segments:
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:hit=not hit
 return hit

def point_distance(pt,a,b):
 v=[b[i]-a[i] for i in range(2)];w=[pt[i]-a[i] for i in range(2)];t=max(0,min(1,sum(x*y for x,y in zip(v,w))/sum(x*x for x in v)))
 return math.hypot(*(pt[i]-a[i]-t*v[i] for i in range(2)))
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def distance(a,b,c,d):
 if orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0 and max(min(a[0],b[0]),min(c[0],d[0]))<=min(max(a[0],b[0]),max(c[0],d[0])) and max(min(a[1],b[1]),min(c[1],d[1]))<=min(max(a[1],b[1]),max(c[1],d[1])):return 0
 return min(point_distance(a,c,d),point_distance(b,c,d),point_distance(c,a,b),point_distance(d,a,b))
rng=random.Random(47041985);rects=[]
for _ in range(2400):
 x=rng.randrange(1500,45100);y=rng.randrange(1500,39100);w=rng.choice([300,600,1000,1870,3000]);h=rng.choice([300,900,1550,2010]);rects.append([x,y,x+w,y+h])
for x,y in [(23000,2000),(23000,31000),(45000,4000),(45000,37000),(43000,39000),(4000,39000),(2000,31000)]:
 for dx in [-1000,-502,-500,0,500,502,1000]:
  for dy in [-1000,-502,-500,0,500,502,1000]:rects.append([x+dx,y+dy,x+dx+1000,y+dy+1000])
accepted=0;counter=0
for rect in rects:
 a,b,c,d=rect;o=dict(edge_copper_rects=[dict(ref='T',number='1',rect=[0,0,c-a,d-b])]);test=dict(copper_edge_rules=p['copper_edge_rules'],entries=[dict(ref='T',options=[o])]);ok=not edge_audit(test,[dict(ref='T',option=0,x=a,y=b)])['violations'];z=limits(test,o)
 l,t,r,v=z['bounds'];d1,d2,d3=z['diagonals'];reduced=l<=a<=r and t<=b<=v and all(a>=x or b>=y for x,y in z['corners']) and a-b<=d1 and a+b<=d2 and b-a<=d3
 assert ok==reduced
 if not ok:continue
 pts=[(a,b),(c,b),(c,d),(a,d)];edges=list(zip(pts,pts[1:]+pts[:1]));assert all(inside(pt) for pt in pts)
 closest=min(distance(x,y,u,v) for x,y in edges for u,v in segments);assert closest>=502-1e-7,(rect,closest);accepted+=1
# The thirteen previous native DRC failures must also be rejected by the model.
seed=json.loads((R/'hardware/v10/research/nrf9151-packing-extension/reports/revised-inline-28.json').read_text());old=edge_audit(p,seed['solution']);assert len(old['violations'])==13
out=dict(status='PASS',cases=len(rects),accepted_cases=accepted,independent_polygon_distance_checks=accepted,old_native_DRC_failures_rejected=13,scope='Sound acceptance against independent point-in-polygon/segment-distance oracle; conservative rejection is allowed. Not a full routing or manufacturing proof.')
print(json.dumps(out,indent=2))
