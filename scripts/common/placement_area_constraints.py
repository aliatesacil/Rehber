import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Redundant per-face occupied-area bounds; every modelled body is retained."""
from placement_fixed_union import disjoint_union

def area(rs):return sum((c-a)*(d-b) for a,b,c,d in rs)
def option_area(option,side):
 rects=[m['rect'] for m in option['members']+option['shadows'] if m['side']==side]
 for a,b,c,d in rects:assert 0<=a<c<=option['w'] and 0<=b<d<=option['h']
 return area(disjoint_union(rects,(0,0,option['w'],option['h'])))
def add_area_constraints(model,problem,entries,free,opts,obstacles,bounds):
 records=[]
 for side in ['F','B']:
  fixed=problem['exclusions']+[q['rect'] for q in obstacles['fixed'] if q['side']==side]
  capacity=(bounds[2]-bounds[0])*(bounds[3]-bounds[1])-area(disjoint_union(fixed,bounds));values=[]
  for ref in sorted(free):
   areas=[option_area(o,side) for o in entries[ref]['options']]
   v=model.new_int_var(min(areas),max(areas),ref+'_occupied_area_'+side);model.add_element(opts[ref],areas,v);values.append(v)
  model.add(sum(values)<=capacity);records.append(dict(side=side,capacity_um2=capacity,entries=len(values),exact_union_area_per_option=True,rule_logically_redundant=True))
 return records
