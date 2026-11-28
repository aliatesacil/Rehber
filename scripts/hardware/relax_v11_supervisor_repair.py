#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Release nearby old anchors while preserving all three inserted interface groups."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/supervisor-drv-candidate/whole-board-cp'
p=O/'problem.json';d=json.loads(p.read_text());es={e['ref']:e for e in d['entries']}
prior={v['ref']:v for v in json.loads((O/'essential-hint.json').read_text())['placements']}
def boxes(v):
 o=es[v['ref']]['options'][v['option']]
 return [(q['side'],[q['rect'][0]+v['x'],q['rect'][1]+v['y'],q['rect'][2]+v['x'],q['rect'][3]+v['y']]) for q in o['members']+o['shadows']]
def near(a,b,g):return a[0]<b[2]+g and b[0]<a[2]+g and a[1]<b[3]+g and b[1]<a[3]+g
records=[]
for index,gap in [(0,1000),(3,1500)]:
 source=O/f'repair-{index:02d}-anchor.json';a=json.loads(source.read_text());release=set(a['mandatory_released'])
 obstacles=[q for ref in release for q in boxes(prior[ref])]
 for v in a['placements']:
  if v['ref'] in ('U604','U202','J201'):continue
  if any(s==t and near(r,z,gap) for s,r in boxes(v) for t,z in obstacles):release.add(v['ref'])
 changed=True
 while changed:
  changed=False
  for rule in d['functional_pairs']:
   refs={d['functional_points'][rule[k]].get('entry') for k in ('from','to')}&set(prior)
   if refs&release and not refs<=release:release|=refs;changed=True
 a['placements']=[v for v in a['placements'] if v['ref'] not in release]
 a['unplaced']=sorted(set(es)-{v['ref'] for v in a['placements']});a['mandatory_released']=sorted(release)
 a['scope']='Restricted repair with adjacent original groups released; required entries remain mandatory in solver model'
 prefix=f'repair-{index:02d}-relaxed'
 for kind in ('anchor','hint'):(O/f'{prefix}-{kind}.json').write_text(json.dumps(a,indent=2)+'\n')
 records.append(dict(prefix=prefix,neighborhood_um=gap,anchors=len(a['placements']),released=sorted(release),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
r=dict(problem_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),records=records,full_fit_proven=False)
(O/'relaxed-seeds.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
