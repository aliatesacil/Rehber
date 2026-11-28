#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Create a bounded ejection chain: give displaced parts actual replacement slots."""
from pathlib import Path
import argparse,hashlib,json,time
from passive_packing import overlap
ap=argparse.ArgumentParser();ap.add_argument('--steps',type=int,default=4);args=ap.parse_args();assert 1<=args.steps<=8
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp'
p=OUT/'problem.json';d=json.loads(p.read_text());es={a['ref']:a for a in d['entries']};digest=hashlib.sha256(p.read_bytes()).hexdigest()
seed=json.loads((OUT/'pocket-00-anchor.json').read_text());anchors={v['ref']:v for v in seed['placements']};locked={'U604'}|{ref for ref in anchors if es[ref].get('region')};history=[]
initial=json.loads((OUT/'initial-hint.json').read_text())
def boxes(v):
 o=es[v['ref']]['options'][v['option']]
 return [dict(side=m['side'],rect=[m['rect'][0]+v['x'],m['rect'][1]+v['y'],m['rect'][2]+v['x'],m['rect'][3]+v['y']]) for m in o['members']+o['shadows']]
def collides(a,z):return any(q['side']==r['side'] and overlap(q['rect'],r['rect']) for q in a for r in z)
def area(ref):return min(sum((m['rect'][2]-m['rect'][0])*(m['rect'][3]-m['rect'][1]) for m in o['members']+o['shadows']) for o in es[ref]['options'])
start=time.monotonic()
for step in range(args.steps):
 missing={k for k,v in es.items() if v['mandatory'] and k not in anchors}
 if not missing:break
 ref=max(missing,key=lambda k:(area(k),k));best=None
 anchorboxes={k:boxes(v) for k,v in anchors.items()}
 for i,o in enumerate(es[ref]['options']):
  xs=sorted(set(range(2000,45001-o['w'],500))|{45000-o['w']});ys=sorted(set(range(2000,39001-o['h'],500))|{39000-o['h']})
  for x in xs:
   for y in ys:
    if es[ref].get('region'):
     a,b,c,e=es[ref]['region']
     if not (a<=x and b<=y and x+o['w']<=c and y+o['h']<=e):continue
    v=dict(ref=ref,x=x,y=y,option=i);bs=boxes(v)
    if any(overlap(z['rect'],e) for z in bs for e in d['exclusions']):continue
    if collides(bs,d['fixed']) or any(collides(bs,anchorboxes[k]) for k in locked):continue
    released={k for k,b in anchorboxes.items() if collides(bs,b)}
    while True:
     before=set(released)
     for rule in d['functional_pairs'][:5]:
      keys={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
      if keys&released:released|=(keys&set(anchors))
     if before==released:break
    if released&locked:continue
    score=(sum(area(k) for k in released),len(released),y,x,i)
    if best is None or score<best[0]:best=score,v,released
 if best is None:
  history.append(dict(step=step,target=ref,no_candidate=True));break
 score,v,released=best
 for k in released:anchors.pop(k)
 anchors[ref]=v;locked.add(ref)
 history.append(dict(step=step,placed=v,released=sorted(released),released_area_mm2=score[0]/1e6,remaining_mandatory=sorted(k for k,a in es.items() if a['mandatory'] and k not in anchors)))
 # Save every depth; later searches can relax these explicit positions if needed.
 prefix=f'rehome-{step+1:02d}'
 for kind,placements in [('anchor',list(anchors.values()))]:
  r=dict(problem_sha256=digest,placements=placements,unplaced=sorted(set(es)-set(anchors)),scope='Bounded ejection chain on500um grid; new slot for displaced part; no complete feasibility claim',locked_rehomed=sorted(locked),history=history.copy(),all_mandatory_present=not history[-1]['remaining_mandatory'],full_fit_proven=False)
  (OUT/(prefix+'-'+kind+'.json')).write_text(json.dumps(r,indent=2)+'\n')
r=dict(scope='Proposed actual replacement slots, preserved dimensions/constraints, not a routed or feasible board',problem_sha256=digest,steps=history,elapsed_seconds=time.monotonic()-start,full_fit_proven=False)
(OUT/'rehome-screen.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
