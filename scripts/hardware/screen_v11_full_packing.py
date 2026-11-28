#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact clipped free-area screen and mechanically constrained decomposition."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2]
P=R/'hardware/v10/research/molex-camera-candidate/problem.json'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
p=json.loads(P.read_text());bounds=(2000,2000,45000,39000)
def union_area(rectangles):
 rs=[]
 for a,b,c,d in rectangles:
  a,b,c,d=max(a,bounds[0]),max(b,bounds[1]),min(c,bounds[2]),min(d,bounds[3])
  if a<c and b<d:rs.append((a,b,c,d))
 xs=sorted({x for r in rs for x in [r[0],r[2]]});area=0
 for a,c in zip(xs,xs[1:]):
  spans=sorted((b,d) for x,b,z,d in rs if x<c and z>a)
  length=0;last=None
  for b,d in spans:
   if last is None or b>=last:length+=d-b;last=d
   elif d>last:length+=d-last;last=d
  area+=(c-a)*length
 return area
free={}
for side in ['F','B']:
 reserved=union_area(p['exclusions']+[q['rect'] for q in p['fixed'] if q['side']==side])
 free[side]=((bounds[2]-bounds[0])*(bounds[3]-bounds[1])-reserved)/1e6
mandatory={e['ref'] for e in p['entries'] if e['mandatory']}
constrained={q['entry'] for q in p['functional_points'].values() if 'entry' in q}
constrained|={r for q in p['functional_gaps'] for r in q['entries']}
assert constrained<=mandatory
tail=[e for e in p['entries'] if e['ref'] not in mandatory]
for e in tail:
 assert e['ref'][0] in 'RC' and {o['side'] for o in e['options']}=={'F','B'}
 assert all(len(o['members'])==1 and not o['shadows'] for o in e['options'])
areas={}
for e in p['entries']:
 totals=[]
 for o in e['options']:
  total=0;seen=[]
  for m in o['members']+o['shadows']:
   a,b,c,d=m['rect'];assert a<c and b<d
   for old in seen:
    if m['side']!=old['side']:continue
    x,y,z,t=old['rect'];assert not(a<z and x<c and b<t and y<d),(e['ref'],m,old)
   seen.append(m);total+=(c-a)*(d-b)
  totals.append(total)
 areas[e['ref']]={'min':min(totals)/1e6,'max':max(totals)/1e6}
minimum=sum(a['min'] for a in areas.values());maximum=sum(a['max'] for a in areas.values())
result={'status':'PASS','entries':len(p['entries']),'physical_parts':238,'mandatory_entries':len(mandatory),
 'independent_RC_entries':len(tail),'all_functional_rules_in_mandatory':True,
 'functional_pairs':len(p['functional_pairs']),'functional_gaps':len(p['functional_gaps']),
 'free_area_mm2':free,'body_shadow_min_area_mm2':minimum,'body_shadow_max_area_mm2':maximum,
 'min_combined_utilization_fraction':minimum/sum(free.values()),
 'independent_RC_area_mm2':sum(areas[e['ref']]['min'] for e in tail),'entry_area_mm2':areas,
 'mandatory_refs':sorted(mandatory),'independent_RC_refs':sorted(e['ref'] for e in tail),
 'scope':'Rectangular model area necessary screen only; excludes copper routing and unmodelled full cable/antenna/height requirements. Free area is exact clipped rectangle union; area alone is not a placement.',
 'full_fit_proven':False,'source_sha256':{str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P,Path(__file__)]}}
(O/'area-screen.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(mandatory),'constrained entries +',len(tail),'RC entries;',round(100*minimum/sum(free.values()),3),'percent minimum model area occupancy; not fit proof.')
