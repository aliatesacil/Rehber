#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit every persisted CP solution; choose count then area, never waive parts."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-packing-checkpoints'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-neighbor-release/full248-vdd11-problem.json';hf=B/'stm32u575-radio-flex/best-full-hint.json';model=read(mf);parent=read(hf);options={q['ref']:q['option'] for q in parent['placements']}
assert len(model['entries'])==193 and sum(len(e['options'][0]['members']) for e in model['entries'])+2==248
final=O/'fixed-options-check.json';d=read(final)
assert d['status']=='FEASIBLE' and d['search_workers']==2 and not d['repair_hint'] and d['hint_conflict_limit']==100
assert d['free_origins']==193 and d['frozen_origins']==0 and d['total_product_parts']==248 and d['functional_pairs_retained']==66 and d['electrical_gaps_retained']==7 and d['hard_nonoverlap_pairs_retained']==3
assert d['initial_collision_objective']==25 and d['objective_bound']==0 and not d['applied'] and not d['full_fit_proven']
files=sorted(O.glob('checkpoint-*.json'));assert len(files)==d['checkpoint_count']==9
candidates=[];reports=[]
for path in files+[final,O/'best-checkpoint.json']:
 q=read(path)
 for rel,h in q['source_sha256'].items():assert sha(R/rel)==h,(path,rel)
 assert q['native_options_fixed']==options and len(q['placements'])==193 and {v['ref'] for v in q['placements']}==set(options)
 assert all(v['option']==options[v['ref']] for v in q['placements'])
 a=audit(model,q['placements']);e=edge_audit(model,q['placements']);assert not e['violations']
 score=q.get('independent_score',q.get('independent_collision_score'));count=q['independent_collisions']
 assert count==len(a['violations'])<=round(q['objective']) and math.isclose(score,a['score'],abs_tol=1e-7)
 candidates.append((count,score,path.name,q,a,e));reports.append(dict(file=path.name,independent_collisions=count,score=score,solver_objective=q['objective'],objective_can_overcount_real_collisions=True))
count,score,name,q,a,e=min(candidates,key=lambda v:(v[0],v[1],v[2]))
assert count==16 and count<parent['independent_collisions']==25
assert score>parent['independent_collision_score'] and name=='best-checkpoint.json'
# best-checkpoint is byte-identical to its saved original checkpoint.
matches=[f.name for f in files if f.read_bytes()==(O/'best-checkpoint.json').read_bytes()];assert matches==['checkpoint-009.json']
hint=dict(status='INVALID_OVERLAP_HINT',total_product_parts=248,entries=193,movable_members=246,placements=q['placements'],independent_collision_score=score,independent_collisions=count,full_audit=a,edge_audit=e,
 selection='Lowest independently audited collision count, then area score among nine callbacks/final. This does not minimize global area or prove fit.',selected_checkpoint=matches[0],final_collisions=d['independent_collisions'],final_score=d['independent_collision_score'],parent_collisions=25,parent_score=parent['independent_collision_score'],collision_count_improved=True,collision_area_worsened=True,
 full_fit_proven=False,applied=False,physical_test=False,production_ready=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),mf,hf,final,O/'best-checkpoint.json',*files]})
(O/'best-full-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
(O/'checkpoint-audit.json').write_text(json.dumps(dict(status='ALL_NINE_CHECKPOINTS_AND_FINAL_GEOMETRY_AUDITED',reports=reports,selected_checkpoint=matches[0],full_parts=248,selected_collisions=count,selected_score=score,parent_score=parent['independent_collision_score'],collision_area_worsened=True,full_fit_proven=False,goal_complete=False,source_sha256={**hint['source_sha256'],str((O/'best-full-hint.json').relative_to(R)):sha(O/'best-full-hint.json')}),indent=2)+'\n')
print('All9 callbacks+final PASS geometry audit;25→16 overlaps,area',parent['independent_collision_score'],'→',score,'worse;not applied/not fit.')
