#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit every retained full model candidate; never equate soft fit with PCB fit."""
from pathlib import Path
import hashlib,json,math,re
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit,allowed_origins,limits
from placement_neighborhood import face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-resume252'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-progressive252/selected-full-hint.json';m=read(mf);es={e['ref']:e for e in m['entries']};refs=list(es);reports=[];candidates=[];inputs=[Path(__file__),mf,hf]
assert len(es)==197 and sum(len(e['options'][0]['members']) for e in es.values())==250
assert sum(len(e['options'][0]['members'])+len(e['options'][0]['shadows']) for e in es.values())==304
assert len(m['functional_pairs'])==71 and len(m['functional_gaps'])==7 and len(m['hard_nonoverlap_pairs'])==3
def hashes(d,p):
 for rel,h in d.get('source_sha256',{}).items():assert sha(R/rel)==h,(p,rel)
def check(d,p,eligible):
 hashes(d,p);ps=d['placements'];assert len(ps)==197 and {q['ref'] for q in ps}==set(es)
 assert all(type(q['x'])==type(q['y'])==type(q['option'])==int for q in ps)
 assert sum(len(es[q['ref']]['options'][q['option']]['members']) for q in ps)==250
 assert sum(len(es[q['ref']]['options'][q['option']]['members'])+len(es[q['ref']]['options'][q['option']]['shadows']) for q in ps)==304
 a=audit(m,ps);e=edge_audit(m,ps);assert not e['violations'];count=len(a['violations']);score=a['score']
 assert count==d['independent_collisions'] and math.isclose(score,d.get('independent_score',d.get('independent_collision_score')),abs_tol=1e-7)
 if 'objective' in d:assert count<=round(d['objective'])
 assert not d.get('applied') and not d.get('full_fit_proven') and not d.get('goal_complete')
 name=str(p.relative_to(R));reports.append(dict(file=name,collisions=count,score=score,eligible=eligible));inputs.append(p)
 if eligible:candidates.append((count,score,name,d,a,e))
check(read(hf),hf,True);branches=[]
for name,probe,initial in [('seed13-probe',True,13),('lns13',False,13),('seed12-probe',True,12),('lns12',False,12)]:
 s=O/name;p=s/'solver-check.json';d=read(p);hashes(d,p)
 assert d['entries']==d['mandatory_entries']==197 and d['optional_entries']==0 and d['total_product_parts']==252 and d['member_shadow_boxes']==304
 assert d['initial_collisions']==d['verified_incumbent_upper_bound']==initial
 assert d['all_origins_free']==d['all_native_options_free']==(not probe) and d['fixed_hint_branch']==probe and d['hints_do_not_fix_variables']==(not probe)
 assert d['functional_pairs']==71 and d['electrical_gaps']==7 and d['hard_nonoverlap_pairs']==3 and d['all_reservations_retained']
 if probe:assert d['status']=='OPTIMAL' and d['independent_collisions']==initial
 else:assert d['use_lns_only'] and d['complete_hint_used'] and d['workers']==4 and d['status'] in ['FEASIBLE','OPTIMAL','UNKNOWN']
 files=sorted(s.glob('checkpoint-*.json'));assert len(files)==d['checkpoint_count']
 for f in files:check(read(f),f,not probe)
 if 'placements' in d:check(d,p,not probe)
 else:inputs.append(p)
 nhf=s/'complete-named-hint.json'
 if nhf.exists():
  nh=read(nhf);hashes(nh,nhf);assert nh['member_shadow_boxes']==304 and nh['named_variable_count']==len(nh['values']) and nh['total_model_variables']>=nh['named_variable_count'];inputs.append(nhf)
 branches.append(dict(folder=name,status=d['status'],wall_seconds=d['wall_seconds'],callbacks=len(files),fixed_hint_only=probe,all_origins_and_native_options_free=not probe,upper_bound=initial,objective_bound=d.get('objective_bound'),independent_collisions=d.get('independent_collisions'),independent_score=d.get('independent_collision_score')))
# Check the complete C++ data stream against native geometry, not just an exporter assertion.
ip=O/'input-check.json';hashes(read(ip),ip);inputs.append(ip);raw=O/'all252-input.txt';tokens=iter(map(int,raw.read_text().split()));get=lambda n:[next(tokens) for _ in range(n)]
assert next(tokens)==197
source_poses={q['ref']:q for q in read(O/'lns13/solver-check.json')['placements']};encoded_shapes=0
for ref,e in es.items():
 assert next(tokens)==len(e['options'])
 for i,o in enumerate(e['options']):
  nr,nc,w,h,*rest=get(10);rotations,diagonals=rest[:3],rest[3:]
  shapes=o['members']+o['shadows'];cells=allowed_origins(m,e,o)
  assert (nr,nc,w,h)==(len(shapes),len(cells),o['w'],o['h']) and diagonals==limits(m,o)['diagonals']
  assert [get(5) for _ in range(nr)]==[[int(v['side']=='B'),*v['rect']] for v in shapes]
  assert [get(4) for _ in range(nc)]==[list(c) for c in cells]
  # Every proposed rigid rotation must preserve full geometry and all physical pin offsets.
  for turn,target in enumerate(rotations,1):
   if target<0:continue
   to=e['options'][target];rects=[]
   assert (to['w'],to['h'],to['side'])==((o['h'],o['w'],o['side']) if turn%2 else (o['w'],o['h'],o['side']))
   for v in shapes:
    a,b,c,z=v['rect'];ww,hh=o['w'],o['h']
    for _ in range(turn):a,b,c,z,ww,hh=b,ww-c,z,ww-a,hh,ww
    rects.append((v['ref'],v['side'],a,b,c,z))
   assert sorted(rects)==sorted((v['ref'],v['side'],*v['rect']) for v in to['members']+to['shadows'])
   for point in m['functional_points'].values():
    if point.get('entry')!=ref:continue
    a,b=point['options'][i],point['options'][target];x,y=a['offset_um'];ww,hh=o['w'],o['h']
    for _ in range(turn):x,y,ww,hh=y,ww-x,hh,ww
    assert [x,y]==b['offset_um'] and face_code(a['side'])==face_code(b['side'])
 q=source_poses[ref];assert get(3)==[q['option'],q['x'],q['y']];encoded_shapes+=len(e['options'][q['option']]['members'])+len(e['options'][q['option']]['shadows'])
assert encoded_shapes==304
names=list(m['functional_points']);assert next(tokens)==len(names)
for point in m['functional_points'].values():
 index,count=get(2)
 if 'fixed_um' in point:assert index==-1 and count==1 and get(3)==[*point['fixed_um'],face_code(point['side'])]
 else:assert index==refs.index(point['entry']) and count==len(point['options']) and [get(3) for _ in range(count)]==[[*v['offset_um'],face_code(v['side'])] for v in point['options']]
assert next(tokens)==71
for q in m['functional_pairs']:assert get(4)==[names.index(q['from']),names.index(q['to']),q['max_L1_um']-2,int(q.get('same_face',True))]
assert next(tokens)==7
for q in m['functional_gaps']:assert get(3)==[*[refs.index(r) for r in q['entries']],q['min_um']]
assert next(tokens)==3
for pair in m['hard_nonoverlap_pairs']:assert get(2)==[refs.index(r) for r in pair]
assert next(tokens,None) is None;inputs.append(raw)
log=O/'anneal/run.log';text=log.read_text();metrics={k:int(re.search(r'\b'+k+r'=(\d+)',text)[1]) for k in ['checkpoints','all_required_entries','cache_audits','flexible_max_members','flex_attempts','flex_successes','flex_accepted']}
assert metrics['all_required_entries']==197 and metrics['flexible_max_members']==96 and 0<=metrics['flex_accepted']<=metrics['flex_successes']<=metrics['flex_attempts']
files=sorted((O/'anneal').glob('checkpoint-*.txt'));assert len(files)==metrics['checkpoints']
for f in files+[O/'anneal/final.txt']:
 rows=f.read_text().splitlines();assert len(rows)==198;cost,iterations=rows[0].split();ps=[dict(ref=r,option=int(v.split()[0]),x=int(v.split()[1]),y=int(v.split()[2])) for r,v in zip(refs,rows[1:])]
 a=audit(m,ps);e=edge_audit(m,ps);assert not e['violations'];count=len(a['violations']);assert math.isclose(float(cost),a['score']+999.75*count,abs_tol=1e-7)
 output=f.with_suffix('.json');d=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=ps,independent_collisions=count,independent_collision_score=a['score'],weighted_heuristic_cost=float(cost),iterations=int(iterations),cost_formula='native score+999.75*collision count;heuristic only',random_seed=47041988,seconds=120,heat_scale=1000,flexible_max_members=96,full_audit=a,edge_audit=e,total_product_parts=252,entries=197,movable_members=250,member_shadow_shapes=304,all_reservations_retained=True,applied=False,full_fit_proven=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),mf,raw,ip,f,log,R/'scripts/common/anneal_v11_u575_resume252.cpp']})
 output.write_text(json.dumps(d,indent=2)+'\n');check(d,output,True)
 inputs.append(f)
inputs.append(log)
subsets=[]
for radius,expected_free in [(500,88),(2000,105)]:
 f=O/f'strict12-neighbor-{radius}-check.json';d=read(f);hashes(d,f);assert len(d['problem']['entries'])==197 and d['total_product_parts']==252 and set(d['free_refs'])|set(d['frozen_refs'])==set(es) and not set(d['free_refs'])&set(d['frozen_refs'])
 assert len(d['free_refs'])==expected_free and len(d['frozen_refs'])==197-expected_free and d['subset'] and d['unrestricted_model_infeasibility_not_implied'];inputs.append(f)
 if 'solution' in d:
  a=audit(m,d['solution']);e=edge_audit(m,d['solution']);assert not a['violations'] and not e['violations']
  q=dict(d,placements=d['solution'],independent_collisions=0,independent_collision_score=a['score']);check(q,f,True)
 else:assert d['status'] in ['UNKNOWN','INFEASIBLE','INFEASIBLE_EMPTY_DOMAIN']
 subsets.append(dict(file=str(f.relative_to(R)),status=d['status'],free_entries=expected_free,frozen_entries=197-expected_free,wall_seconds=d.get('wall_seconds'),local_branch_only=True))
count,score,name,q,a,e=min(candidates,key=lambda v:(v[0],v[1],v[2]));base={v['ref']:v for v in read(hf)['placements']};now={v['ref']:v for v in q['placements']}
selected=dict(status='INVALID_OVERLAP_HINT' if count else 'MODEL_GEOMETRY_CANDIDATE',placements=q['placements'],independent_collisions=count,independent_collision_score=score,selected_source=name,full_audit=a,edge_audit=e,total_product_parts=252,entries=197,movable_members=250,member_shadow_shapes=304,all_reservations_retained=True,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,body_target_mm=[47,41,9.85],full_fit_proven=False,applied=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
out=O/'selected-full-hint.json';out.write_text(json.dumps(selected,indent=2)+'\n');inputs.append(out)
d=dict(status='COMPLETE252_RESUMED_NATIVE_SEARCH_AND_HEURISTIC_AUDITED',reports=reports,branches=branches,anneal_instrumentation=metrics,export_all304_native_shapes_checked=True,full_parts=252,entries=197,movable_members=250,member_shadow_shapes=304,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,all_reservations_retained=True,strict_subsets=subsets,selected_source=name,selected_collisions=count,selected_score=score,parent_collisions=13,parent_score=64.217027,changed_native_options=sum(base[r]['option']!=now[r]['option'] for r in base),changed_origins=sum((base[r]['x'],base[r]['y'])!=(now[r]['x'],now[r]['y']) for r in base),probe_optimum_is_fixed_seed_only=True,hint_applied=False,full_fit_proven=False,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in inputs})
(O/'checkpoint-audit.json').write_text(json.dumps(d,indent=2)+'\n');print('Complete252 resumed audit:',count,score,name,'not applied.')
