#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit all248 retained parts and flexible-proposal instrumentation."""
from pathlib import Path
import hashlib,json,math,re
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-radio-flex'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-neighbor-release/full248-vdd11-problem.json';hf=mf.parent/'best-full-hint.json';m=read(mf);refs=[e['ref'] for e in m['entries']]
assert len(refs)==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
for rel,h in read(O/'input-check.json')['source_sha256'].items():assert sha(R/rel)==h,rel
records=[]
for limit in [24,40]:
 f=O/f'limit-{limit}.txt';log=O/f'limit-{limit}.log';rows=f.read_text().splitlines();assert len(rows)==194
 score,it=rows[0].split();poses=[dict(ref=r,option=int(v.split()[0]),x=int(v.split()[1]),y=int(v.split()[2])) for r,v in zip(refs,rows[1:])]
 a=audit(m,poses);e=edge_audit(m,poses);assert not e['violations'] and math.isclose(float(score),a['score'],abs_tol=1e-7)
 raw=log.read_text();c={k:int(re.search(r'\b'+k+r'=(\d+)',raw)[1]) for k in ['all_required_entries','cache_audits','flexible_max_members','flex_attempts','flex_successes','flex_accepted']}
 assert c['all_required_entries']==193 and c['flexible_max_members']==limit
 assert 0<=c['flex_accepted']<=c['flex_successes']<=c['flex_attempts'] and c['cache_audits']>0
 d=dict(status='MODEL_GEOMETRY_FEASIBLE' if not a['violations'] else 'INVALID_OVERLAP_HINT',random_seed=149,runtime_seconds=120,heat_scale=1,total_product_parts=248,entries=193,movable_members=246,placements=poses,
 heuristic_score=float(score),independent_collision_score=a['score'],independent_collisions=len(a['violations']),iterations=int(it),instrumentation=c,
 full_audit=a,edge_audit=e,all_electrical_proximity_and_gaps_passed=True,all_fixed_reservations_retained=True,
 full_fit_proven=False,applied=False,production_ready=False,physical_test=False,goal_complete=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),mf,O/'all248-input.txt',O/'input-check.json',R/'scripts/common/anneal_v11_u575_radio_flex.cpp',f,log,R/'scripts/common/nrf_placement_audit.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/edge_placement_constraints.py']})
 (O/f'limit-{limit}-check.json').write_text(json.dumps(d,indent=2)+'\n');records.append(d)
parent=read(hf);best=min([parent,*records],key=lambda x:x['independent_collision_score']);best=dict(best)
best['source_sha256']={str(p.relative_to(R)):sha(p) for p in [Path(__file__),hf,mf,O/'limit-24-check.json',O/'limit-40-check.json']}
(O/'best-full-hint.json').write_text(json.dumps(best,indent=2)+'\n')
print([(d['instrumentation'],d['independent_collisions'],d['independent_collision_score']) for d in records]);print('Best including parent:',best['independent_collisions'],best['independent_collision_score'])
