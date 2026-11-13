"""Exact consolidation of disjoint reservation rectangles for CP interval count.
No physical margin is changed. Options with internal overlap keep their original
rectangles: otherwise unioning could hide an infeasible original option.
"""
def overlaps(a,b):
 return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]

def consolidate(rectangles):
 rectangles=[tuple(r) for r in rectangles]
 assert all(len(r)==4 and r[0]<r[2] and r[1]<r[3] for r in rectangles)
 if any(overlaps(a,b) for i,a in enumerate(rectangles) for b in rectangles[i+1:]):
  return rectangles
 xs=sorted({v for r in rectangles for v in (r[0],r[2])});out=[];previous={}
 for x,x2 in zip(xs,xs[1:]):
  spans=sorted((b,e) for a,b,c,e in rectangles if a<x2 and c>x);merged=[]
  for y,y2 in spans:
   if merged and y==merged[-1][1]:merged[-1]=(merged[-1][0],y2)
   else:merged.append((y,y2))
  active={}
  for y,y2 in merged:
   key=(y,y2);i=previous.get(key)
   if i is not None and out[i][2]==x:out[i]=(out[i][0],y,x2,y2)
   else:i=len(out);out.append((x,y,x2,y2))
   active[key]=i
  previous=active
 # Exact union may use more strips than the input on a sparse layout.
 return out if len(out)<len(rectangles) else rectangles

def reservations(option,merge=False):
 original=option['members']+option['shadows']
 if not merge:return original
 return [dict(side=side,rect=list(r)) for side in ['F','B']
         for r in consolidate([v['rect'] for v in original if v['side']==side])]
