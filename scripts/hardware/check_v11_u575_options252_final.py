#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently audit all252 parts, count-biased heuristic, and fixed-option refinement."""
from pathlib import Path
import hashlib,json,math,re
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-options252'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';parent=B/'stm32u575-packing252/best-full-hint.json';m=read(mf);refs=[e['ref'] for e in m['entries']]
assert len(refs)==197 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==252
assert len(m['functional_pairs'])==71 and len(m['functional_gaps'])==7 and len(m['hard_nonoverlap_pairs'])==3
candidates=[];reports=[]
def verify(q,name):
 for rel,h in q.get('source_sha256',{}).items():assert sha(R/rel)==h,(name,rel)
 assert len(q['placements'])==197 and {p['ref'] for p in q['placements']}==set(refs)
 a=audit(m,q['placements']);e=edge_audit(m,q['placements']);assert not e['violations']
 count=len(a['violations']);score=a['score'];assert count==q['independent_collisions']
 assert math.isclose(score,q.get('independent_collision_score',q.get('independent_score')),abs_tol=1e-7)
 candidates.append((count,score,name,q,a,e));reports.append(dict(file=name,collisions=count,score=score))
verify(read(parent),str(parent.relative_to(R)))
verify(read(O/'anneal-96-check.json'),'anneal-96-check.json')
f=O/'anneal-count.txt';log=O/'anneal-count.log';rows=f.read_text().splitlines();assert len(rows)==198
cost,it=rows[0].split();poses=[dict(ref=r,option=int(v.split()[0]),x=int(v.split()[1]),y=int(v.split()[2])) for r,v in zip(refs,rows[1:])]
a=audit(m,poses);e=edge_audit(m,poses);assert not e['violations'];count=len(a['violations']);weighted=a['score']+9.75*count
assert math.isclose(float(cost),weighted,abs_tol=1e-7)
raw=log.read_text();c={k:int(re.search(r'\b'+k+r'=(\d+)',raw)[1]) for k in ['all_required_entries','cache_audits','flexible_max_members','flex_attempts','flex_successes','flex_accepted']}
assert c['all_required_entries']==197 and c['flexible_max_members']==96 and c['cache_audits']>0
assert 0<=c['flex_accepted']<=c['flex_successes']<=c['flex_attempts']
inputs=[Path(__file__),mf,parent,f,log,O/'all252-input.txt',O/'input-check.json',R/'scripts/common/anneal_v11_u575_options252_count.cpp']
d=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=poses,total_product_parts=252,entries=197,movable_members=250,independent_collisions=count,independent_collision_score=a['score'],weighted_heuristic_cost=weighted,heuristic_cost_formula='independent_score+9.75*collision_count',random_seed=47041986,runtime_seconds=120,iterations=int(it),instrumentation=c,full_audit=a,edge_audit=e,all_rules_retained=True,applied=False,full_fit_proven=False,production_ready=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'anneal-count-check.json').write_text(json.dumps(d,indent=2)+'\n');verify(d,'anneal-count-check.json')
f=O/'refine/fixed-options-check.json';q=read(f)
assert q['total_product_parts']==252 and q['free_origins']==197 and q['frozen_origins']==0
seed=read(O/'anneal-96-check.json');options={p['ref']:p['option'] for p in seed['placements']}
assert q['native_options_fixed']==options and q['functional_pairs_retained']==71 and q['electrical_gaps_retained']==7 and q['hard_nonoverlap_pairs_retained']==3
callbacks=sorted((O/'refine').glob('checkpoint-*.json'));assert len(callbacks)==q['checkpoint_count']
for p in callbacks+[f]:
 v=read(p)
 for rel,h in v['source_sha256'].items():assert sha(R/rel)==h,(p,rel)
 if 'placements' in v:
  assert {p['ref']:p['option'] for p in v['placements']}==options
  verify(v,str(p.relative_to(O)))
inputs+=[O/'anneal-96-check.json',O/'anneal-count-check.json',O/'refine/best-checkpoint.json',f,*callbacks]
branches=[]
for n,expected,free,frozen in [('neighbor-0-check.json','INFEASIBLE',81,116),('neighbor-500-check.json','UNKNOWN',100,97)]:
 p=O/n;v=read(p)
 for rel,h in v['source_sha256'].items():assert sha(R/rel)==h,(p,rel)
 assert v['status']==expected and len(v['problem']['entries'])==197 and v['total_product_parts']==252
 assert not v.get('solution') and v['subset'] and v['unrestricted_model_infeasibility_not_implied']
 branches.append(dict(file=n,status=expected,free_origins_and_options=free,frozen_entries=frozen,wall_seconds=v['wall_seconds']));inputs.append(p)
count,score,name,q,a,e=min(candidates,key=lambda v:(v[0],v[1],v[2]))
hint=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=q['placements'],total_product_parts=252,entries=197,movable_members=250,independent_collisions=count,independent_collision_score=score,selected_source=name,full_audit=a,edge_audit=e,selection='Lowest independently checked collision count then area score; all252 mandatory. No routing/3D/physical fit claim.',applied=False,full_fit_proven=False,production_ready=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'best-full-hint.json').write_text(json.dumps(hint,indent=2)+'\n');inputs.append(O/'best-full-hint.json')
report=dict(status='ALL252_VARIABLE_OPTIONS_AND_REFINEMENT_AUDITED',reports=reports,exact_subset_branches=branches,refinement_status=q.get('status'),refinement_callbacks=len(callbacks),selected_source=name,selected_collisions=count,selected_score=score,parent_collisions=22,parent_score=82.498717,full_parts=252,entries=197,movable_members=250,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,all_reservations_retained=True,native_options_varied_in_heuristics=True,native_options_fixed_in_refinement=True,full_fit_proven=False,applied=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
# q in the selection tuple is the selected candidate, so read solver status explicitly.
report['refinement_status']=read(f)['status']
(O/'checkpoint-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print('All252 independently audited:',count,'collisions;score',score,'selected',name,'not applied.')
