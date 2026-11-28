#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit second refinement without rewriting its immutable seed or earlier records."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-options252';S=O/'refine-count'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';m=read(mf);seed=read(O/'anneal-count-check.json');options={q['ref']:q['option'] for q in seed['placements']}
f=S/'fixed-options-check.json';d=read(f);callbacks=sorted(S.glob('checkpoint-*.json'));assert len(callbacks)==d['checkpoint_count']
assert d['native_options_fixed']==options and d['free_origins']==197 and d['total_product_parts']==252
assert d['functional_pairs_retained']==71 and d['electrical_gaps_retained']==7 and d['hard_nonoverlap_pairs_retained']==3
reports=[];candidates=[];inputs=[Path(__file__),mf,O/'best-full-hint.json',O/'checkpoint-audit.json',O/'anneal-count-check.json',f,*callbacks]
for path in [O/'best-full-hint.json',*callbacks,f]:
 q=read(path)
 for rel,h in q['source_sha256'].items():assert sha(R/rel)==h,(path,rel)
 if 'placements' not in q:continue
 assert len(q['placements'])==197
 if path!=O/'best-full-hint.json':assert {p['ref']:p['option'] for p in q['placements']}==options
 a=audit(m,q['placements']);e=edge_audit(m,q['placements']);assert not e['violations']
 count=len(a['violations']);score=a['score'];assert count==q['independent_collisions'] and math.isclose(score,q.get('independent_score',q.get('independent_collision_score')),abs_tol=1e-7)
 name=str(path.relative_to(O));reports.append(dict(file=name,collisions=count,score=score));candidates.append((count,score,name,q,a,e))
count,score,name,q,a,e=min(candidates,key=lambda v:(v[0],v[1],v[2]))
hint=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=q['placements'],total_product_parts=252,entries=197,movable_members=250,independent_collisions=count,independent_collision_score=score,selected_source=name,full_audit=a,edge_audit=e,selection='Fewest independent collisions, then area; native geometry/all parts and reservations unchanged.',applied=False,full_fit_proven=False,production_ready=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
hf=S/'selected-full-hint.json';hf.write_text(json.dumps(hint,indent=2)+'\n');inputs.append(hf)
previous=read(O/'checkpoint-audit.json')
report=dict(status='ALL252_SECOND_NATIVE_OPTION_REFINEMENT_CHECKED',reports=reports,first_branch_audit='checkpoint-audit.json',refinement_status=d['status'],refinement_callbacks=d['checkpoint_count'],prior_refinement_status=previous['refinement_status'],prior_refinement_callbacks=previous['refinement_callbacks'],selected_source=name,selected_collisions=count,selected_score=score,parent_collisions=22,parent_score=82.498717,full_parts=252,entries=197,movable_members=250,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,all_reservations_retained=True,native_options_varied_in_heuristics=True,native_options_fixed_in_refinement=True,full_fit_proven=False,applied=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'refinement-count-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('Final all252:',count,'overlaps;',score,'score;',name,'not applied.')
