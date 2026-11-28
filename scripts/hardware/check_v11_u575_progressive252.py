#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit local failures, reject collapsed reserves, and independently check complete native candidates."""
from pathlib import Path
from collections import Counter
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-progressive252';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-options252/refine-count/selected-full-hint.json';m=read(mf);es={e['ref']:e for e in m['entries']};seed=read(hf)
assert len(es)==197 and sum(len(e['options'][0]['members']) for e in es.values())==250
assert sum(len(e['options'][0]['members'])+len(e['options'][0]['shadows']) for e in es.values())==304
assert len(m['functional_pairs'])==71 and len(m['functional_gaps'])==7 and len(m['hard_nonoverlap_pairs'])==3
inputs=[Path(__file__),mf,hf];reports=[];candidates=[]
def hashes(q,p):
 for rel,h in q.get('source_sha256',{}).items():assert sha(R/rel)==h,(p,rel)
def check(q,p,eligible=True):
 hashes(q,p);assert len(q['placements'])==197 and {v['ref'] for v in q['placements']}==set(es)
 a=audit(m,q['placements']);e=edge_audit(m,q['placements']);assert not e['violations']
 count=len(a['violations']);score=a['score'];assert count==q['independent_collisions'] and math.isclose(score,q.get('independent_score',q.get('independent_collision_score')),abs_tol=1e-7)
 if 'objective' in q:assert count<=round(q['objective'])
 assert not q.get('applied') and not q.get('full_fit_proven') and not q.get('goal_complete')
 name=str(p.relative_to(R));reports.append(dict(file=name,collisions=count,score=score,eligible=eligible))
 if eligible:candidates.append((count,score,len(candidates),name,q,a,e))
 inputs.append(p)
check(seed,hf)
local_paths=sorted(O.glob('attempt-*.json'));group_paths=sorted(O.glob('group-[0-9][0-9]-*.json'));assert len(local_paths)==18 and len(group_paths)==6
for p in local_paths+group_paths:
 q=read(p);hashes(q,p);assert q['all197_entries_retained'] and q['total_product_parts']==252
 assert q['functional_pairs']==71 and q['electrical_gaps']==7 and q['hard_nonoverlap_pairs']==3
 assert set(q['free_refs'])|set(q['frozen_refs'])==set(es) and not set(q['free_refs'])&set(q['frozen_refs'])
 if q['accepted']:
  check(q,p);assert q['independent_collisions']<q['before_collisions'] and set(q['changed_entries'])<=set(q['free_refs'])
 else:assert q['status'] in ['INFEASIBLE','INFEASIBLE_EMPTY_DOMAIN','UNKNOWN'];inputs.append(p)
for name in ['local-repair-hint.json','group-repair-hint.json']:p=O/name;check(read(p),p)
# Failed model variants are diagnostic records only and are never candidates.
f=O/'native-all-v2/failed-candidate.json';d=read(f);hashes(d,f);assert d['status']=='REJECTED_BY_INDEPENDENT_AUDIT' and d['objective']==34 and len(d['full_audit']['violations'])==45
ps={p['ref']:p for p in d['placements']};expected=[]
for ref,e in es.items():
 p=ps[ref];o=e['options'][p['option']]
 for kind in ['members','shadows']:
  for v in o[kind]:
   r=v['rect'];expected.append((ref,kind,v['ref'],int(v['side']=='B'),r[0]+p['x'],r[1]+p['y'],r[2]+p['x'],r[3]+p['y']))
actual=[(v['entry'],v['key'][0],v['key'][1],v['side'],*v['rect']) for v in d['model_boxes']];missing=list((Counter(expected)-Counter(actual)).elements());assert len(expected)==304 and len(actual)==267 and len(missing)==37 and not Counter(actual)-Counter(expected)
assert dict(Counter(v[0] for v in missing))=={'U401':15,'U501':7,'U708':15}
inputs+=[f,O/'encoding-defect-check.json'];hashes(read(O/'encoding-defect-check.json'),O/'encoding-defect-check.json')
native=[]
for folder,probe in [('native-all-seed-probe',True),('native-all-fullhint-probe',True),('native-all-v3',False),('native-all-bound14',False),('native-all-complete-hint',False)]:
 s=O/folder;p=s/'solver-check.json';d=read(p);hashes(d,p)
 assert d['entries']==197 and d['mandatory_entries']==197 and d['optional_entries']==0 and d['total_product_parts']==252 and d['member_shadow_boxes']==304
 assert d['functional_pairs']==71 and d['electrical_gaps']==7 and d['hard_nonoverlap_pairs']==3 and d['all_reservations_retained']
 assert d['all_origins_free']==(not probe) and d['all_native_options_free']==(not probe)
 if probe:assert d['status']=='OPTIMAL' and d['fixed_hint_branch'] and d['fix_variables_to_their_hinted_value'] and d['independent_collisions']==14
 if folder in ['native-all-bound14','native-all-complete-hint']:assert d['verified_incumbent_upper_bound']==14 and d['hint_conflict_limit']==100000
 files=sorted(s.glob('checkpoint-*.json'));assert len(files)==d['checkpoint_count']
 for cp in files:
  q=read(cp);assert q['all_origins_free']==(not probe) and q['all_native_options_free']==(not probe)
  check(q,cp,eligible=not probe)
 if 'placements' in d:check(d,p,eligible=not probe)
 else:inputs.append(p)
 native.append(dict(folder=folder,status=d['status'],callbacks=len(files),wall_seconds=d['wall_seconds'],all_native_options_free=not probe,all_origins_free=not probe,member_shadow_shapes=304,objective_bound=d.get('objective_bound'),independent_collisions=d.get('independent_collisions')))
nhf=O/'native-all-fullhint-probe/complete-named-hint.json';nh=read(nhf);hashes(nh,nhf)
assert nh['member_shadow_boxes']==304 and nh['objective']==14 and nh['independent_collisions']==14
assert nh['named_variable_count']==len(nh['values']) and nh['total_model_variables']>=nh['named_variable_count']
inputs.append(nhf)
complete=read(O/'native-all-complete-hint/solver-check.json')
assert complete['complete_hint_variable_count']==nh['named_variable_count'] and complete['hints_do_not_fix_variables']
# Check selected pose completeness, original reserve dimensions, pins, gaps and native copper-edge tests.
count,score,_,name,q,a,e=min(candidates,key=lambda x:(x[0],x[1],x[2]));assert count<=14
hint=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=q['placements'],independent_collisions=count,independent_collision_score=score,selected_source=name,full_audit=a,edge_audit=e,total_product_parts=252,entries=197,movable_members=250,member_shadow_shapes=304,all_reservations_retained=True,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,body_target_mm=[47,41,9.85],full_fit_proven=False,applied=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'selected-full-hint.json').write_text(json.dumps(hint,indent=2)+'\n');inputs.append(O/'selected-full-hint.json')
base={p['ref']:p for p in seed['placements']};now={p['ref']:p for p in q['placements']}
r=dict(status='COMPLETE252_NATIVE_SHAPES_AND_LOCAL_BRANCHES_AUDITED',reports=reports,native_branches=native,local_attempts=len(local_paths),group_attempts=len(group_paths),encoding_defect_detected=True,failed_model_omitted_route_shapes=37,failed_models_excluded_from_selection=True,corrected_all304_shapes_retained=True,full_parts=252,entries=197,movable_members=250,member_shadow_shapes=304,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,all_reservations_retained=True,selected_source=name,selected_collisions=count,selected_score=score,parent_collisions=14,parent_score=62.677185,changed_native_options=sum(base[r]['option']!=now[r]['option'] for r in base),changed_origins=sum((base[r]['x'],base[r]['y'])!=(now[r]['x'],now[r]['y']) for r in base),hint_applied=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'checkpoint-audit.json').write_text(json.dumps(r,indent=2)+'\n');print('Complete native304-shape/252part audit:',count,score,name,'not applied.')
