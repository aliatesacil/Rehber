#!/usr/bin/env python3
"""Exhaustive label-permutation oracle and counterexamples for geometry ordering."""
from pathlib import Path
from collections import Counter
from itertools import permutations,product
import copy,hashlib,json,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'scripts'))
from placement_geometry_symmetry import interchangeable_geometry
from placement_symmetry import canonical_hint
from edge_placement_constraints import allowed_origins
S=R/'hardware/v10/research/nrf9151-edge-placement';O=R/'hardware/v10/research/nrf9151-whole-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(S/'fixture2mm/problem.json');entries={e['ref']:e for e in p['entries']};free=set(entries)
domains={r:[[i,*v] for i,o in enumerate(e['options']) for v in allowed_origins(p,e,o)] for r,e in entries.items()}
groups=interchangeable_geometry(p,free,domains,{'U901':1,'J701':1});assert ['U701','U702','U703'] in groups and ['U704','U705','U706','U707'] in groups
# Independent complete multiset of placed bodies, reservations and pad envelopes:
# all refs retain their own original options, so an inappropriate exchange is seen.
def physical(problem,poses):
 out=[]
 for e in problem['entries']:
  if e['ref'] not in poses:continue
  v=poses[e['ref']];o=e['options'][v['option']]
  for role in ['members','shadows']:
   for m in o[role]:
    a,b,c,d=m['rect'];out.append((role,m['side'],a+v['x'],b+v['y'],c+v['x'],d+v['y']))
  for m in o.get('edge_copper_rects',[]):
   a,b,c,d=m['rect'];out.append(('copper','any',a+v['x'],b+v['y'],c+v['x'],d+v['y']))
 return Counter(out)
permutation_checks=0
for g in [v for v in groups if v[0] in ['U701','U704']]:
 n=len(g)
 # Every orientation index is exercised, including the added180deg options.
 for offset in range(len(entries[g[0]]['options'])):
  initial={r:dict(ref=r,option=(i+offset)%len(entries[r]['options']),x=4000+7000*i,y=35000-7000*i) for i,r in enumerate(g)};expected=physical(p,initial)
  for order in permutations(g):
   poses={r:dict(initial[s],ref=r) for r,s in zip(g,order)}
   assert physical(p,poses)==expected
   canon=canonical_hint(poses,[g],(2000,2000,45000,39000));assert physical(p,canon)==expected
   assert [canon[r]['x']+43001*canon[r]['y'] for r in g]==sorted(canon[r]['x']+43001*canon[r]['y'] for r in g)
   permutation_checks+=1
# Guard counterexamples: every externally relevant distinction must split classes.
a=copy.deepcopy(entries['U701']);b=copy.deepcopy(entries['U702']);toy=dict(entries=[a,b],functional_points={},functional_gaps=[],hard_nonoverlap_pairs=[],native_centered_refs=[])
ds={r:copy.deepcopy(domains[r]) for r in ['U701','U702']};assert interchangeable_geometry(toy,set(ds),ds)==[['U701','U702']]
checks=[]
for kind in ['pin','gap','hard_pair','native_center','fixed_option','region','body','shadow','copper','origin_domain']:
 q=copy.deepcopy(toy);d=copy.deepcopy(ds);opts={}
 if kind=='pin':q['functional_points']={'U701:1':dict(entry='U701')}
 elif kind=='gap':q['functional_gaps']=[dict(entries=['U701','OTHER'],min_um=1)]
 elif kind=='hard_pair':q['hard_nonoverlap_pairs']=[['U701','OTHER']]
 elif kind=='native_center':q['native_centered_refs']=['U701']
 elif kind=='fixed_option':opts={'U701':1}
 elif kind=='region':q['entries'][0]['region']=[1000,2000,3000,4000]
 elif kind=='body':q['entries'][0]['options'][0]['members'][0]['rect'][0]+=1
 elif kind=='shadow':q['entries'][0]['options'][0]['shadows'].append(dict(ref='SHADOW',side='B',rect=[0,0,1000,1000]))
 elif kind=='copper':q['entries'][0]['options'][0]['edge_copper_rects'][0]['rect'][0]+=1
 elif kind=='origin_domain':d['U701'][0][1]+=1
 assert not interchangeable_geometry(q,set(d),d,opts),kind;checks.append(kind)
# Exhaust all feasible labelled placements in a tiny two-face packing space,
# independently compare the canonical result's full occupied-cell multiset.
tiny=dict(entries=[],functional_points={},functional_gaps=[],hard_nonoverlap_pairs=[],native_centered_refs=[])
for r in ['A','B','C']:
 opts=[]
 for side in ['F','B']:opts.append(dict(w=1,h=1,members=[dict(ref=r,side=side,rect=[0,0,1,1])],shadows=[],edge_copper_rects=[dict(rect=[0,0,1,1])]))
 tiny['entries'].append(dict(ref=r,region=None,options=opts))
td={r:[[s,0,0,1,1] for s in range(2)] for r in ['A','B','C']};tg=interchangeable_geometry(tiny,set(td),td);assert tg==[['A','B','C']]
feasible=0
for choices in product(list(product(range(2),range(2),range(2))),repeat=3):
 if len(set(choices))!=3:continue
 poses={r:dict(ref=r,option=s,x=x,y=y) for r,(s,x,y) in zip(['A','B','C'],choices)}
 canon=canonical_hint(poses,tg,(0,0,2,2));assert physical(tiny,canon)==physical(tiny,poses)
 feasible+=1
assert feasible==336
files=[Path(__file__),R/'scripts/common/placement_geometry_symmetry.py',R/'scripts/common/placement_symmetry.py',R/'scripts/common/edge_placement_constraints.py',S/'fixture2mm/problem.json']
(O/'reports/symmetry-oracle.json').write_text(json.dumps(dict(status='PASS',actual_classes=groups,actual_DVP_group_permutations=permutation_checks,guard_counterexamples=checks,exhaustive_feasible_toy_placements=feasible,scope='Permutation invariance of the exact geometric model only; no electrical equivalence or full board fit claim.',source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n')
print('PASS:',len(groups),'geometry classes;',permutation_checks,'actual group permutations;10 exclusions;336 independent feasible toy placements.')
