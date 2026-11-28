#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rank concrete eSIM group pockets by native mandatory groups they displace."""
from pathlib import Path
import hashlib,json,time
from passive_packing import overlap
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp'
p=OUT/'problem.json';d=json.loads(p.read_text());es={a['ref']:a for a in d['entries']};h=json.loads((OUT/'initial-hint.json').read_text());digest=hashlib.sha256(p.read_bytes()).hexdigest()
def boxes(v):
 o=es[v['ref']]['options'][v['option']]
 return [dict(side=z['side'],rect=[z['rect'][0]+v['x'],z['rect'][1]+v['y'],z['rect'][2]+v['x'],z['rect'][3]+v['y']]) for z in o['members']+o['shadows']]
old={v['ref']:boxes(v) for v in h['placements']};mandatory={k:v for k,v in old.items() if es[k]['mandatory']}
areas={k:sum((z['rect'][2]-z['rect'][0])*(z['rect'][3]-z['rect'][1]) for z in v) for k,v in mandatory.items()}
best={};trials=valid=0;start=time.monotonic()
for i,o in enumerate(es['U604']['options']):
 xs=sorted(set(range(2000,45001-o['w'],500))|{45000-o['w']});ys=sorted(set(range(2000,39001-o['h'],500))|{39000-o['h']})
 for x in xs:
  for y in ys:
   trials+=1;c=dict(ref='U604',x=x,y=y,option=i);bs=boxes(c)
   if any(overlap(z['rect'],e) for z in bs for e in d['exclusions']):continue
   if any(z['side']==f['side'] and overlap(z['rect'],f['rect']) for z in bs for f in d['fixed']):continue
   valid+=1;released={k for k,v in mandatory.items() if any(z['side']==a['side'] and overlap(z['rect'],a['rect']) for z in bs for a in v)}
   while True:
    before=set(released)
    for rule in d['functional_pairs'][:5]:
     names={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
     if names&released:released|=names
    if before==released:break
   key=tuple(sorted(released));area=sum(areas[k] for k in released)
   # Prefer small displaced native area, then fewer groups. Do not weaken rules.
   score=(area,len(released),y,x,i)
   if key not in best or score<best[key][0]:best[key]=(score,c)
ranked=sorted(best.items(),key=lambda v:v[1][0]);rows=[]
for rank,(released,(score,c)) in enumerate(ranked[:8]):
 bs=boxes(c);removed=set(released)|{k for k,v in old.items() if any(z['side']==a['side'] and overlap(z['rect'],a['rect']) for z in bs for a in v)}
 kept=[v for v in h['placements'] if v['ref'] not in removed];anchors=[v for v in kept if es[v['ref']]['mandatory']]+[c];hint=kept+[c]
 prefix=f'pocket-{rank:02d}'
 for kind,placements in [('anchor',anchors),('hint',hint)]:
  r=dict(problem_sha256=digest,placements=placements,unplaced=sorted(set(es)-{v['ref'] for v in placements}),scope='Concrete rigid eSIM pocket with released intersecting groups; no feasibility claim until all mandatory entries restored',mandatory_released=list(released),all_mandatory_present=False,full_fit_proven=False)
  (OUT/(prefix+'-'+kind+'.json')).write_text(json.dumps(r,indent=2)+'\n')
 rows.append(dict(prefix=prefix,position=c,mandatory_released=list(released),released_area_mm2=score[0]/1e6,anchors=len(anchors)))
r=dict(scope='500um grid plus far boundaries; selected group geometry only; not exhaustive placement proof',trials=trials,pockets_avoiding_fixed=valid,distinct_release_sets=len(best),elapsed_seconds=time.monotonic()-start,selected=rows,problem_sha256=digest,full_fit_proven=False)
(OUT/'pocket-screen.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
