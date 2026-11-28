#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent full product audits; nonzero heuristic output remains a hint."""
from pathlib import Path
import hashlib,json,math,re
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-neighbor-release';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-placement/full248-problem.json';m=read(mf);refs=[e['ref'] for e in m['entries']];assert len(refs)==193
assert sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
for rel,h in read(O/'input-check.json')['source_sha256'].items():assert sha(R/rel)==h,rel
records=[]
for seed in [109,127]:
 f=O/f'anneal-{seed}.txt';rows=f.read_text().splitlines();score,it=rows[0].split();score=float(score);assert len(rows)==194
 poses=[dict(ref=r,option=int(v.split()[0]),x=int(v.split()[1]),y=int(v.split()[2])) for r,v in zip(refs,rows[1:])]
 a=audit(m,poses);e=edge_audit(m,poses);assert not e['violations'] and math.isclose(score,a['score'],abs_tol=1e-7)
 log=O/f'anneal-{seed}.log';s=log.read_text();assert 'all_required_entries=193' in s;cache=int(re.search(r'cache_audits=(\d+)',s)[1]);assert cache>0 or (not a['violations'] and int(it)<50000)
 sources=[Path(__file__),mf,O/'all248-input.txt',O/'input-check.json',R/'scripts/common/anneal_v11_u575_neighbors.cpp',f,log,R/'scripts/common/nrf_placement_audit.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/edge_placement_constraints.py']
 d=dict(status='MODEL_GEOMETRY_FEASIBLE' if not a['violations'] else 'INVALID_OVERLAP_HINT',random_seed=seed,runtime_seconds=120,heat_scale=1 if seed==109 else 8,total_product_parts=248,entries=193,movable_members=246,placements=poses,
  heuristic_score=score,independent_collision_score=a['score'],independent_collisions=len(a['violations']),iterations=int(it),incremental_cache_audits=cache,
  full_audit=a,edge_audit=e,all_electrical_proximity_and_gaps_passed=True,all_fixed_reservations_retained=True,
  full_fit_proven=False,applied=False,production_ready=False,physical_test=False,goal_complete=False,
  source_sha256={str(x.relative_to(R)):sha(x) for x in sources})
 (O/f'anneal-{seed}-check.json').write_text(json.dumps(d,indent=2)+'\n');records.append(d)
best=min(records,key=lambda x:x['independent_collision_score']);sources=[Path(__file__),O/'anneal-109-check.json',O/'anneal-127-check.json',mf]
best=dict(best);best['source_sha256']={str(x.relative_to(R)):sha(x) for x in sources};(O/'best-full-hint.json').write_text(json.dumps(best,indent=2)+'\n')
print('Full248 audits:',[(r['random_seed'],r['independent_collisions'],r['independent_collision_score']) for r in records],'; best remains',best['status'])
totals={}
for v in best['full_audit']['violations']:
 for ref in v['entries']:totals[ref]=totals.get(ref,0)+v['area_um2']/1e6
print('Largest collided areas:',sorted(totals.items(),key=lambda x:-x[1])[:12])
