#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prove passive relabelling preserves the exported XY constraints and occupancy."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,random
from placement_rectangles import passive_symmetry_classes
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/audio-wlp-candidate/whole-board-cp';d=json.loads((O/'problem.json').read_text());es={e['ref']:e for e in d['entries']};groups=passive_symmetry_classes(d)
refs=[r for g in groups for r in g];assert len(set(refs))==len(refs)
functional={p['entry'] for p in d['functional_points'].values() if 'entry' in p}
functional.update(r for g in d['functional_gaps'] for r in g['entries']);assert set(refs).isdisjoint(functional)
def signature(e):return (e.get('region'),[(o['side'],o['w'],o['h'],[(m['side'],m['rect']) for m in o['members']],o['shadows']) for o in e['options']])
for group in groups:
 for ref in group:assert not es[ref]['mandatory'] and signature(es[ref])==signature(es[group[0]])
def occupancy(values):
 c=Counter()
 for v in values:
  o=es[v['ref']]['options'][v['option']]
  for m in o['members']+o['shadows']:
   a,b,z,t=m['rect'];c[(m['side'],v['x']+a,v['y']+b,v['x']+z,v['y']+t)]+=1
 return c
rng=random.Random(947041);trials=0
for _ in range(200):
 for group in groups:
  values=[]
  for ref in group:
   i=rng.randrange(len(es[ref]['options']));o=es[ref]['options'][i]
   values.append(dict(ref=ref,x=rng.randint(2000,45000-o['w']),y=rng.randint(2000,39000-o['h']),option=i))
  ordered=sorted(values,key=lambda v:(v['x'],v['y']))
  renamed=[dict(v,ref=ref) for ref,v in zip(group,ordered)]
  assert occupancy(values)==occupancy(renamed)
  assert {v['ref'] for v in values}=={v['ref'] for v in renamed}
  assert all(a['x']*37001+a['y']<=b['x']*37001+b['y'] for a,b in zip(renamed,renamed[1:]))
  trials+=1
# Functional, region, shadow and mandatory distinctions must prevent grouping.
toy=copy.deepcopy(d);first=groups[0][0];next(e for e in toy['entries'] if e['ref']==first)['mandatory']=True
assert first not in [r for g in passive_symmetry_classes(toy) for r in g]
# Hard anchors/option locks and partial optional counts are rejected by caller;
# the reduction is not sound for arbitrary per-reference extra constraints.
files=[O/'problem.json',R/'scripts/common/placement_rectangles.py',R/'scripts/common/solve_v11_power_groups.py',Path(__file__)]
r=dict(passed=True,scope='XY reservation relabelling only; preserves all components and exact occupied geometry. Does not establish routability or permit electrical substitution.',classes=groups,classified_passives=len(refs),permutation_checks=trials,requires_all_optional_passives=True,forbids_hard_anchors_and_option_locks=True,excludes_all_functional_references=True,full_fit_proven=False,sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(O/'passive-symmetry-check.json').write_text(json.dumps(r,indent=2)+'\n');print('XY symmetry audit PASS:',len(groups),'classes/',len(refs),'passives;',trials,'permutations preserve exact occupied geometry')
