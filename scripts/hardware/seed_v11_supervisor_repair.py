#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Insert all three changed groups before asking CP-SAT to repair displaced groups.
Grid and ranked candidates restrict this search; never infer global impossibility.
"""
from pathlib import Path
import hashlib,json,itertools,time
from passive_packing import cut
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/supervisor-drv-candidate/whole-board-cp';p=O/'problem.json';d=json.loads(p.read_text());digest=hashlib.sha256(p.read_bytes()).hexdigest();es={e['ref']:e for e in d['entries']};hint=json.loads((O/'essential-hint.json').read_text());prior={q['ref']:q for q in hint['placements']};names=sorted(prior);bits={name:1<<i for i,name in enumerate(names)}
def overlaps(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def boxes(v):return [(q['side'],[q['rect'][0]+v['x'],q['rect'][1]+v['y'],q['rect'][2]+v['x'],q['rect'][3]+v['y']]) for q in es[v['ref']]['options'][v['option']]['members']+es[v['ref']]['options'][v['option']]['shadows']]
old={ref:boxes(v) for ref,v in prior.items()};fixed=[(q['side'],q['rect']) for q in d['fixed']]
# Move interdependent functional entries together when releasing an anchor.
closures={b:b for b in bits.values()}
for _ in range(len(names)):
 changed=False
 for rule in d['functional_pairs']:
  refs={d['functional_points'][rule[k]].get('entry') for k in ('from','to')}&set(names);mask=0
  for ref in refs:mask|=closures[bits[ref]]
  for ref in refs:
   if closures[bits[ref]]!=mask:closures[bits[ref]]=mask;changed=True
 if not changed:break
def close(mask):
 out=0
 for bit,val in closures.items():
  if mask&bit:out|=val
 return out
areas={bits[ref]:sum((q[1][2]-q[1][0])*(q[1][3]-q[1][1]) for q in bs) for ref,bs in old.items()}
cache={}
def score(mask):
 if mask not in cache:cache[mask]=(sum(a for b,a in areas.items() if mask&b),mask.bit_count())
 return cache[mask]
start=time.monotonic();choices={};counts={}
for ref in ['U604','J201','U202']:
 rows=[];trials=0
 for i,o in enumerate(es[ref]['options']):
  for x,y in itertools.product(sorted(set(range(2000,45001-o['w'],1000))|{45000-o['w']}),sorted(set(range(2000,39001-o['h'],1000))|{39000-o['h']})):
   trials+=1;v=dict(ref=ref,x=x,y=y,option=i);bs=boxes(v)
   if any(overlaps(r,e) for _,r in bs for e in d['exclusions']):continue
   if any(s==t and overlaps(r,z) for s,r in bs for t,z in fixed):continue
   mask=0
   for name,ob in old.items():
    if any(s==t and overlaps(r,z) for s,r in bs for t,z in ob):mask|=bits[name]
   mask=close(mask);rows.append((mask,v,bs))
 choices[ref]=sorted(rows,key=lambda a:(score(a[0]),a[1]['y'],a[1]['x'],a[1]['option']))
 counts[ref]=dict(trials=trials,avoids_fixed=len(rows))
# Keep sixteen distinct release sets for the largest new group.
selected=[];seen=set()
for c in choices['U604']:
 if c[0] not in seen:selected.append(c);seen.add(c[0])
 if len(selected)==16:break
solutions={}
for cm in selected:
 services=[];seen=set()
 for cj in sorted(choices['J201'],key=lambda q:score(cm[0]|q[0])):
  mask=cm[0]|cj[0]
  if mask in seen or any(s==t and overlaps(r,z) for s,r in cm[2] for t,z in cj[2]):continue
  services.append(cj);seen.add(mask)
  if len(services)==4:break
 for cj in services:
  for cu in sorted(choices['U202'],key=lambda q:score(cm[0]|cj[0]|q[0])):
   if any(s==t and overlaps(r,z) for s,r in cu[2] for t,z in cm[2]+cj[2]):continue
   mask=cm[0]|cj[0]|cu[0]
   if mask not in solutions:solutions[mask]=[cm[1],cj[1],cu[1]]
   break
def necessary_screen(mask, insertions):
 free={side:[(2000,2000,45000,39000)] for side in ('F','B')}
 for side in free:
  for rect in d['exclusions']:free[side]=cut(free[side],rect)
 for side,rect in fixed:free[side]=cut(free[side],rect)
 for v in [v for name,v in prior.items() if not mask&bits[name]]+insertions:
  for side,rect in boxes(v):free[side]=cut(free[side],rect)
 failed=[];tested=[]
 for ref,bit in bits.items():
  if not mask&bit:continue
  entry=es[ref]
  if not all(len(o['members'])==1 and o['members'][0]['rect']==[0,0,o['w'],o['h']] and not o['shadows'] for o in entry['options']):continue
  tested.append(ref);region=entry.get('region') or [2000,2000,45000,39000]
  if not any(min(r[2],region[2])-max(r[0],region[0])>=o['w'] and min(r[3],region[3])-max(r[1],region[1])>=o['h'] for o in entry['options'] for r in free[o['side']]):failed.append(ref)
 return dict(tested=tested,failed=failed)
screens=[];passing=[]
for mask,insertions in sorted(solutions.items(),key=lambda q:score(q[0])):
 result=necessary_screen(mask,insertions)
 screens.append(dict(released=sorted(n for n,b in bits.items() if mask&b),insertions=insertions,**result))
 if not result['failed']:passing.append((mask,insertions))
records=[]
for rank,(mask,insertions) in enumerate(passing[:4]):
 released=sorted(name for name,bit in bits.items() if mask&bit);kept=[v for name,v in prior.items() if name not in released]+insertions
 for i,v in enumerate(kept):
  for w in kept[i+1:]:assert not any(s==t and overlaps(r,z) for s,r in boxes(v) for t,z in boxes(w)),(v['ref'],w['ref'])
 prefix=f'repair-{rank:02d}';obj=dict(problem_sha256=digest,placements=kept,unplaced=sorted(set(es)-{v['ref'] for v in kept}),mandatory_released=released,all_mandatory_present=not released,scope='Three changed groups inserted; displaced required groups must be restored before acceptance',full_fit_proven=False)
 for kind in ['anchor','hint']:(O/(prefix+'-'+kind+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
 records.append(dict(prefix=prefix,insertions=insertions,released=released,released_area_mm2=score(mask)[0]/1e6,anchors=len(kept)))
report=dict(scope='1000um grid plus far boundaries;16 eSIM release sets,4 service choices each;restricted repair seeds,not feasibility or impossibility proof',candidate_counts=counts,combinations=len(solutions),necessary_screen_scope="Single full rectangle entries including region restrictions; excludes complex groups. Failure rejects this anchor set only; passing is not feasibility.",necessary_screens=screens,passing_screen=len(passing),selected=records,elapsed_seconds=time.monotonic()-start,problem_sha256=digest,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [p,O/'essential-hint.json',Path(__file__)]},full_fit_proven=False)
(O/'repair-seeds.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
