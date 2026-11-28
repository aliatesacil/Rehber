#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""All197 origin variables; fixed native options; collisions optimized, never accepted as fit."""
from pathlib import Path
import argparse,hashlib,json,time
from ortools.sat.python import cp_model
from edge_placement_constraints import allowed_origins,limits,edge_audit,BOUNDS
from nrf_placement_audit import audit
from placement_neighborhood import face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-options252/refine-count';O.mkdir(parents=True,exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--seconds',type=int,default=120);args=a.parse_args()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-options252/anneal-count-check.json';p=read(mf);hint=read(hf)
es={e['ref']:e for e in p['entries']};poses={q['ref']:q for q in hint['placements']};assert len(es)==197 and set(es)==set(poses)
assert sum(len(e['options'][0]['members']) for e in es.values())+2==252
base=audit(p,hint['placements']);assert not edge_audit(p,hint['placements'])['violations']
model=cp_model.CpModel();xs={};ys={};boxes=[];domains={}
for ref,e in es.items():
 q=poses[ref];opt=e['options'][q['option']];cs=allowed_origins(p,e,opt);assert cs,ref;domains[ref]=cs
 x=model.new_int_var(min(c[0] for c in cs),max(c[2] for c in cs),ref+'_x');y=model.new_int_var(min(c[1] for c in cs),max(c[3] for c in cs),ref+'_y');xs[ref]=x;ys[ref]=y
 flags=[];hinted=False
 for i,(l,t,r,b) in enumerate(cs):
  select=model.new_bool_var(ref+'_cell'+str(i));flags.append(select)
  for expr in [x>=l,x<=r,y>=t,y<=b]:model.add(expr).only_enforce_if(select)
  choose=not hinted and l<=q['x']<=r and t<=q['y']<=b;hinted|=choose;model.add_hint(select,int(choose))
 assert hinted,ref;model.add_bool_or(flags)
 d1,d2,d3=limits(p,opt)['diagonals'];model.add(x-y<=d1);model.add(x+y<=d2);model.add(y-x<=d3)
 model.add_hint(x,q['x']);model.add_hint(y,q['y'])
 hull=[min(c[0] for c in cs),min(c[1] for c in cs),max(c[2] for c in cs),max(c[3] for c in cs)]
 for member in opt['members']+opt['shadows']:
  l,t,r,b=member['rect'];boxes.append(dict(entry=ref,ref=member['ref'],side=member['side'],rect=[l,t,r,b],hull=[hull[0]+l,hull[1]+t,hull[2]+r,hull[3]+b]))
points={}
for name,v in p['functional_points'].items():
 if 'fixed_um' in v:points[name]=[*v['fixed_um'],face_code(v['side'])]
 else:
  r=v['entry'];z=v['options'][poses[r]['option']];points[name]=[xs[r]+z['offset_um'][0],ys[r]+z['offset_um'][1],face_code(z['side'])]
for rule in p['functional_pairs']:
 ax,ay,sa=points[rule['from']];bx,by,sb=points[rule['to']]
 assert not rule.get('same_face',True) or sa==sb
 for u,v in [(1,1),(1,-1),(-1,1),(-1,-1)]:model.add(u*(ax-bx)+v*(ay-by)<=rule['max_L1_um']-2)
for i,rule in enumerate(p['functional_gaps']):
 a,b=rule['entries'];ao=es[a]['options'][poses[a]['option']];bo=es[b]['options'][poses[b]['option']];gap=rule['min_um']
 flags=[];chosen=False
 vals=[poses[b]['x']-poses[a]['x']-ao['w'],poses[a]['x']-poses[b]['x']-bo['w'],poses[b]['y']-poses[a]['y']-ao['h'],poses[a]['y']-poses[b]['y']-bo['h']]
 for k,expr in enumerate([xs[b]-xs[a]-ao['w'],xs[a]-xs[b]-bo['w'],ys[b]-ys[a]-ao['h'],ys[a]-ys[b]-bo['h']]):
  f=model.new_bool_var(f'gap{i}_{k}');model.add(expr>=gap).only_enforce_if(f);flags.append(f);choose=not chosen and vals[k]>=gap;chosen|=choose;model.add_hint(f,int(choose))
 assert chosen;model.add_bool_or(flags)
hard={frozenset(q) for q in p['hard_nonoverlap_pairs']};collision_vars=[];initial_collisions=0;pair_count=0;eliminated=0
for i,a in enumerate(boxes):
 for b in boxes[:i]:
  if a['side']!=b['side'] or a['entry']==b['entry']:continue
  ah,bh=a['hull'],b['hull']
  if ah[2]<=bh[0] or bh[2]<=ah[0] or ah[3]<=bh[1] or bh[3]<=ah[1]:eliminated+=1;continue
  ar,br=a['rect'],b['rect'];ax,ay=xs[a['entry']],ys[a['entry']];bx,by=xs[b['entry']],ys[b['entry']]
  qa,qb=poses[a['entry']],poses[b['entry']]
  vals=[qa['x']+ar[2]<=qb['x']+br[0],qb['x']+br[2]<=qa['x']+ar[0],qa['y']+ar[3]<=qb['y']+br[1],qb['y']+br[3]<=qa['y']+ar[1]]
  flags=[];chosen=False
  for k,expr in enumerate([ax+ar[2]<=bx+br[0],bx+br[2]<=ax+ar[0],ay+ar[3]<=by+br[1],by+br[3]<=ay+ar[1]]):
   f=model.new_bool_var(f'pair{pair_count}_{k}');model.add(expr).only_enforce_if(f);flags.append(f);choose=not chosen and vals[k];chosen|=choose;model.add_hint(f,int(choose))
  if frozenset([a['entry'],b['entry']]) in hard:assert chosen
  else:
   coll=model.new_bool_var('collision'+str(pair_count));collision_vars.append(coll);flags.append(coll);model.add_hint(coll,int(not chosen));initial_collisions+=not chosen
  model.add_bool_or(flags);pair_count+=1
assert initial_collisions==len(base['violations'])==len(base['violations'])
model.minimize(sum(collision_vars));assert not model.validate()
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['edge_placement_constraints.py','placement_origins.py','nrf_placement_audit.py','audit_whole_placement.py','placement_neighborhood.py']]]
input_hashes={str(f.relative_to(R)):sha(f) for f in inputs}
class Progress(cp_model.CpSolverSolutionCallback):
 def __init__(self):super().__init__();self.rows=[];self.best=None
 def on_solution_callback(self):
  sol=[dict(ref=r,option=poses[r]['option'],x=self.value(xs[r]),y=self.value(ys[r])) for r in es]
  check=audit(p,sol);edge=edge_audit(p,sol)
  assert not edge['violations'] and len(check['violations'])<=round(self.objective_value)
  assert set(q['ref'] for q in sol)==set(es)
  row=dict(wall_seconds=self.wall_time,objective=self.objective_value,bound=self.best_objective_bound,independent_collisions=len(check['violations']),independent_score=check['score'])
  self.rows.append(row)
  d=dict(status='INDEPENDENTLY_AUDITED_INTERIM_SOLUTION',**row,placements=sol,full_audit=check,edge_audit=edge,entries=197,movable_members=250,fixed_product_parts=2,total_product_parts=252,
   all_origins_free=True,native_options_fixed={r:q['option'] for r,q in poses.items()},functional_pairs_retained=71,electrical_gaps_retained=7,hard_nonoverlap_pairs_retained=3,
   source_sha256=input_hashes,body_target_mm=[47,41,9.85],applied=False,full_fit_proven=False,physical_test=False,goal_complete=False)
  path=O/('checkpoint-%03d.json'%len(self.rows));tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(path)
  if self.best is None or (row['independent_collisions'],row['independent_score'])<(self.best['independent_collisions'],self.best['independent_score']):
   self.best=d;tmp=O/'best-checkpoint.tmp';tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(O/'best-checkpoint.json')
  print('Audited checkpoint',path.name,row,flush=True)
progress=Progress();solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=args.seconds;solver.parameters.num_search_workers=2;solver.parameters.random_seed=47041985
# Independent refinement seeded from the verified variable-option annealing candidate.
solver.parameters.repair_hint=False;solver.parameters.hint_conflict_limit=100
start=time.monotonic();status=solver.solve(model,progress)
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['edge_placement_constraints.py','placement_origins.py','nrf_placement_audit.py','audit_whole_placement.py','placement_neighborhood.py']]]
d=dict(status=solver.status_name(status),solver_run=True,max_seconds=args.seconds,wall_seconds=solver.wall_time,elapsed_including_solve_seconds=time.monotonic()-start,
 entries=197,movable_members=250,fixed_product_parts=2,total_product_parts=252,free_origins=197,frozen_origins=0,
 branch='All197 origins free; all native options fixed to annealed252-native-options. Pairwise collisions soft solely as optimization, not fit acceptance. No parts omitted.',
 native_options_fixed={r:q['option'] for r,q in poses.items()},origin_resolution_um=1,
 pair_disjunctions=pair_count,pairs_analytically_disjoint_by_origin_hulls=eliminated,collision_objective_terms=len(collision_vars),initial_collision_objective=initial_collisions,
 hard_nonoverlap_pairs_retained=3,functional_pairs_retained=71,electrical_gaps_retained=7,
 model_stats=model.model_stats(),progress=progress.rows,conflicts=solver.num_conflicts,branches=solver.num_branches,
 unrestricted_model_infeasibility_not_implied=True,body_target_mm=[47,41,9.85],applied=False,full_fit_proven=False,production_ready=False,physical_test=False,new_ARM_firmware=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
d.update(search_workers=2,repair_hint=False,hint_conflict_limit=100,checkpoint_count=len(progress.rows),best_checkpoint='best-checkpoint.json' if progress.best else None)
if status in [cp_model.FEASIBLE,cp_model.OPTIMAL]:
 sol=[dict(ref=r,option=poses[r]['option'],x=solver.value(xs[r]),y=solver.value(ys[r])) for r in es]
 a=audit(p,sol);e=edge_audit(p,sol);assert not e['violations'];assert len(a['violations'])<=round(solver.objective_value)
 d.update(placements=sol,independent_collision_score=a['score'],independent_collisions=len(a['violations']),objective=solver.objective_value,objective_bound=solver.best_objective_bound,full_audit=a,edge_audit=e,
  acceptance='MODEL_GEOMETRY_FEASIBLE' if not a['violations'] else 'INVALID_OVERLAP_HINT')
for rel,h in d['source_sha256'].items():assert sha(R/rel)==h,rel
(O/'fixed-options-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Full252 fixed-options soft packing',d['status'],d.get('independent_collisions'),d.get('independent_collision_score'),flush=True)
