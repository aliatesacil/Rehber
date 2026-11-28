#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check partial seeds independently and calculate a necessary area bound."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/supervisor-drv-candidate/whole-board-cp';p=O/'problem.json';d=json.loads(p.read_text());sha=hashlib.sha256(p.read_bytes()).hexdigest();es={e['ref']:e for e in d['entries']}
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and b[2]<=a[2] and b[3]<=a[3]
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
bounds=[2000,2000,45000,39000];results=[]
for f in sorted(O.glob('repair-*-anchor.json')):
 a=json.loads(f.read_text());assert a['problem_sha256']==sha
 refs={v['ref'] for v in a['placements']};assert len(refs)==len(a['placements'])
 assert refs.isdisjoint(a['unplaced']) and refs|set(a['unplaced'])==set(es)
 assert {e['ref'] for e in es.values() if e['mandatory']}-refs==set(a['mandatory_released'])
 assert {'U604','J201','U202'}<=refs
 boxes=[(v['side'],v['rect']) for v in d['fixed']]
 for v in a['placements']:
  e=es[v['ref']];assert e['mandatory'];o=e['options'][v['option']];x,y=v['x'],v['y'];outer=[x,y,x+o['w'],y+o['h']]
  assert contains(bounds,outer)
  if e.get('region'):assert contains(e['region'],outer)
  for m in o['members']+o['shadows']:
   r=[m['rect'][0]+x,m['rect'][1]+y,m['rect'][2]+x,m['rect'][3]+y]
   assert contains(bounds,r) and not any(overlap(r,q) for q in d['exclusions'])
   assert not any(s==m['side'] and overlap(r,q) for s,q in boxes)
   boxes.append((m['side'],r))
 results.append(dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),anchors=len(refs),released=len(a['mandatory_released'])))
def union_area(rects):
 rects=[[max(bounds[0],r[0]),max(bounds[1],r[1]),min(bounds[2],r[2]),min(bounds[3],r[3])] for r in rects]
 rects=[r for r in rects if r[0]<r[2] and r[1]<r[3]];xs=sorted({x for r in rects for x in (r[0],r[2])});area=0
 for left,right in zip(xs,xs[1:]):
  intervals=sorted((r[1],r[3]) for r in rects if r[0]<=left and right<=r[2]);end=0;length=0
  for low,high in intervals:
   length+=max(0,high-max(low,end));end=max(end,high)
  area+=(right-left)*length
 return area
available={s:((bounds[2]-bounds[0])*(bounds[3]-bounds[1])-union_area(d['exclusions']+[q['rect'] for q in d['fixed'] if q['side']==s]))/1e6 for s in ('F','B')}
required={key:sum(min(sum((q['rect'][2]-q['rect'][0])*(q['rect'][3]-q['rect'][1]) for q in o['members']+o['shadows']) for o in e['options']) for e in es.values() if bool(e['mandatory'])==mandatory)/1e6 for key,mandatory in [('mandatory',True),('remaining_required_passives',False)]}
r=dict(problem_sha256=sha,seeds=results,available_mm2=available,minimum_entry_area_mm2=required,necessary_total_area_margin_mm2=sum(available.values())-sum(required.values()),scope='Independent partial-seed boxes/regions/shadows check. Area is a necessary aggregate bound only, not a packability or routing proof. Model optional passives remain required circuit components.',full_fit_proven=False,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(O/'repair-seed-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
