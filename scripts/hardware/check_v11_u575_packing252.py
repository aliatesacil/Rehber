#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent complete252 checkpoint/edge/pin-distance and restricted branch audit."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-packing252';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=O/'seed-full-hint.json';model=read(mf);seed=read(hf);options={q['ref']:q['option'] for q in seed['placements']}
assert len(model['entries'])==197 and sum(len(e['options'][0]['members']) for e in model['entries'])+2==252
for f in [O/'seed-fixed193-check.json',O/'seed-dock-free-check.json',hf]:
 q=read(f)
 for rel,h in q['source_sha256'].items():assert sha(R/rel)==h,(f,rel)
assert read(O/'seed-fixed193-check.json')['status']=='INFEASIBLE' and read(O/'seed-dock-free-check.json')['status']=='OPTIMAL'
assert seed['old_origins_preserved_count']==192 and seed['dock_origin_released'] and seed['old193_native_choices_preserved']
s=audit(model,seed['placements']);assert len(s['violations'])==seed['independent_collisions'] and not edge_audit(model,seed['placements'])['violations']
final=O/'fixed-options-check.json';d=read(final)
assert d['solver_run'] and d['total_product_parts']==252 and d['free_origins']==197 and d['frozen_origins']==0 and d['functional_pairs_retained']==71 and d['electrical_gaps_retained']==7 and d['hard_nonoverlap_pairs_retained']==3
assert not d['full_fit_proven'] and not d['applied'];files=sorted(O.glob('checkpoint-*.json'));assert len(files)==d['checkpoint_count']
candidates=[];reports=[]
for path in files+([final,O/'best-checkpoint.json'] if d['status'] in ['FEASIBLE','OPTIMAL'] else [final]):
 q=read(path)
 for rel,h in q['source_sha256'].items():assert sha(R/rel)==h,(path,rel)
 if 'placements' not in q:continue
 assert q['native_options_fixed']==options and len(q['placements'])==197 and {v['ref'] for v in q['placements']}==set(options)
 a=audit(model,q['placements']);e=edge_audit(model,q['placements']);assert not e['violations']
 score=q.get('independent_score',q.get('independent_collision_score'));count=q['independent_collisions']
 assert count==len(a['violations'])<=round(q['objective']) and math.isclose(score,a['score'],abs_tol=1e-7)
 candidates.append((count,score,path.name,q,a,e));reports.append(dict(file=path.name,independent_collisions=count,score=score,solver_objective=q['objective']))
allfiles=[Path(__file__),mf,hf,final,O/'seed-fixed193-check.json',O/'seed-dock-free-check.json',*files]
if candidates:
 count,score,name,q,a,e=min(candidates,key=lambda v:(v[0],v[1],v[2]));matches=[f.name for f in files if f.read_bytes()==(O/'best-checkpoint.json').read_bytes()]
 assert matches and count<=seed['independent_collisions']
 hint=dict(status='MODEL_GEOMETRY_CANDIDATE_NOT_NATIVE_FIT' if count==0 else 'INVALID_OVERLAP_HINT',total_product_parts=252,entries=197,movable_members=250,placements=q['placements'],independent_collision_score=score,independent_collisions=count,full_audit=a,edge_audit=e,selected_checkpoint=matches[0],seed_collisions=seed['independent_collisions'],seed_score=seed['independent_collision_score'],old248_collisions=16,old248_not_comparable_as_full252=True,native_options_fixed=options,selection='Lowest audited collision count then area;fixed options restricted search,not all native variants and not routing/3D proof.',full_fit_proven=False,applied=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in allfiles})
 (O/'best-full-hint.json').write_text(json.dumps(hint,indent=2)+'\n');allfiles+=[O/'best-full-hint.json',O/'best-checkpoint.json']
else:count=score=None;matches=[]
report=dict(status='COMPLETE252_RESTRICTED_SEARCH_CHECKED',solver_status=d['status'],reports=reports,callbacks=len(files),full_parts=252,entries=197,new_parts_omitted=False,all_origins_free=True,native_option_choices_restricted=True,all71_pairs_retained=True,all7_gaps_retained=True,all3_hard_pairs_retained=True,old193fixed_seed_infeasible=True,one_dock_origin_release_seed_feasible=True,selected_checkpoint=matches[0] if matches else None,selected_collisions=count,selected_score=score,seed_collisions=seed['independent_collisions'],complete_model_infeasibility_not_implied=True,hint_applied=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in allfiles})
(O/'checkpoint-audit.json').write_text(json.dumps(report,indent=2)+'\n');print('Complete252 geometry audit:',d['status'],len(files),'callbacks;selected overlaps',count,'score',score,'not applied/not physical fit.')
