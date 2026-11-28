import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conservative native-copper edge domains for the verified nine-edge board.

Rectangular overestimate at the concave corner; actual KiCad DRC remains required.
No clearance setting is relaxed. Coordinates are integer micrometres.
"""
import math
from placement_origins import allowed_origins as body_origins,BOUNDS

def limits(problem,option):
 rule=problem['copper_edge_rules'];m=rule['clearance_um']+rule['numerical_guard_um'];diag=math.ceil(m*math.sqrt(2))
 boxes=[v['rect'] for v in option['edge_copper_rects']];assert boxes
 a=max(2000+m-r[0] for r in boxes);b=max(2000+m-r[1] for r in boxes)
 c=min(45000-m-r[2] for r in boxes);d=min(39000-m-r[3] for r in boxes)
 pts=set((23000+m-r[0],31000+m-r[1]) for r in boxes)
 corners=sorted((x,y) for x,y in pts if not any(z>=x and t>=y and (z,t)!=(x,y) for z,t in pts))
 return dict(bounds=[a,b,c,d],corners=corners,diagonals=[41000-diag-max(r[2]-r[1] for r in boxes),82000-diag-max(r[2]+r[3] for r in boxes),35000-diag-max(r[3]-r[0] for r in boxes)])

def allowed_origins(problem,entry,option,bounds=BOUNDS):
 cells=body_origins(problem,entry,option,bounds);z=limits(problem,option);l,t,r,d=z['bounds'];cells=[(max(a,l),max(b,t),min(c,r),min(v,d)) for a,b,c,v in cells];cells=[c for c in cells if c[0]<=c[2] and c[1]<=c[3]]
 for x,y in z['corners']:
  new=[]
  for a,b,c,d in cells:
   if max(a,x)<=c:new.append((max(a,x),b,c,d))
   if a<=min(c,x-1) and max(b,y)<=d:new.append((a,max(b,y),min(c,x-1),d))
  cells=new
 # Cheap hull propagation; exact diagonal constraints are added to the solver.
 d1,d2,d3=z['diagonals'];new=[]
 for a,b,c,d in cells:
  for _ in range(4):
   a,b,c,d=max(a,b-d3),max(b,a-d1),min(c,d1+d,d2-b),min(d,d2-a,d3+c)
  if a<=c and b<=d:new.append((a,b,c,d))
 return sorted(set(new))

def add_edge_constraints(model,problem,entries,free,xs,ys,opts):
 count=0
 for ref in free:
  for i,o in enumerate(entries[ref]['options']):
   z=limits(problem,o);select=model.new_bool_var(ref+'_edge_'+str(i));model.add(opts[ref]==i).only_enforce_if(select);model.add(opts[ref]!=i).only_enforce_if(select.Not())
   x,y=xs[ref],ys[ref];d1,d2,d3=z['diagonals']
   for expr in [x-y<=d1,x+y<=d2,y-x<=d3]:model.add(expr).only_enforce_if(select);count+=1
 return count

def edge_audit(problem,placements):
 """Direct per-pad checks, independent of interval subtraction and limit reduction."""
 entries={e['ref']:e for e in problem['entries']};rule=problem['copper_edge_rules'];margin=rule['clearance_um']+rule['numerical_guard_um'];diag=math.ceil(margin*math.sqrt(2));bad=[];n=0
 for pose in placements:
  for v in entries[pose['ref']]['options'][pose['option']]['edge_copper_rects']:
   a,b,c,d=v['rect'];a+=pose['x'];c+=pose['x'];b+=pose['y'];d+=pose['y'];n+=1
   errors=[]
   if a<2000+margin or b<2000+margin or c>45000-margin or d>39000-margin:errors.append('outer_axis')
   if a<23000+margin and b<31000+margin:errors.append('concave_corner_rectangle')
   if c-b>41000-diag or c+d>82000-diag or d-a>35000-diag:errors.append('diagonal')
   if errors:bad.append(dict(entry=pose['ref'],ref=v['ref'],pad=v['number'],copper_rect_um=[a,b,c,d],violations=errors))
 return dict(pad_envelopes_checked=n,violations=bad,clearance_um=rule['clearance_um'],guard_um=rule['numerical_guard_um'],conservative_not_complete_DRC=True)
