#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full mandatory252 native-option/position soft packing, audited at each solution.

All304 member/shadow rectangles are retained, including repeated route labels.
No entry is optional. Every native member/shadow has coordinates and a face.
Only inter-entry overlap is penalized; zero overlap remains acceptance criterion.
"""
from pathlib import Path
import hashlib,json,time,argparse
from ortools.sat.python import cp_model
from edge_placement_constraints import allowed_origins,add_edge_constraints,edge_audit,BOUNDS
from placement_area_constraints import add_area_constraints
from placement_neighborhood import face_code
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';BASE=B/'stm32u575-resume252'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=int,default=180);ap.add_argument('--output',required=True);ap.add_argument('--seed',default='hardware/v10/research/stm32u575-progressive252/selected-full-hint.json');ap.add_argument('--named-hint');ap.add_argument('--probe',action='store_true');ap.add_argument('--lns-only',action='store_true');ap.add_argument('--workers',type=int,default=4);ap.add_argument('--random-seed',type=int,default=47041986);args=ap.parse_args()
assert args.output.replace('-','').isalnum() and args.workers>=2 and args.seconds>0
O=BASE/args.output;O.mkdir(parents=True,exist_ok=False)
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=R/args.seed;m=read(mf);h=read(hf);es={e['ref']:e for e in m['entries']};seed={q['ref']:q for q in h['placements']}
assert len(es)==len(seed)==197 and set(es)==set(seed) and sum(len(e['options'][0]['members']) for e in es.values())+2==252
assert len(m['functional_pairs'])==71 and len(m['functional_gaps'])==7 and len(m['hard_nonoverlap_pairs'])==3
initial=audit(m,h['placements']);assert not edge_audit(m,h['placements'])['violations']
model=cp_model.CpModel();xs={};ys={};opts={};widths={};heights={};boxes=[];domains={}
def elem(opt,values,name):
 if len(set(values))==1:return values[0]
 z=model.new_int_var(min(values),max(values),name);model.add_element(opt,values,z);return z
for ref,e in es.items():
 os=e['options'];q=seed[ref];rows=[[i,*c] for i,o in enumerate(os) for c in allowed_origins(m,e,o)];assert rows,ref;domains[ref]=rows
 x=model.new_int_var(BOUNDS[0],BOUNDS[2],ref+'_x');y=model.new_int_var(BOUNDS[1],BOUNDS[3],ref+'_y');opt=model.new_int_var(0,len(os)-1,ref+'_option')
 cs=[model.new_int_var(min(r[k] for r in rows),max(r[k] for r in rows),ref+'_cell'+str(k)) for k in range(1,5)]
 model.add_allowed_assignments([opt,*cs],rows);model.add(x>=cs[0]);model.add(y>=cs[1]);model.add(x<=cs[2]);model.add(y<=cs[3])
 hinted=next(r for r in rows if r[0]==q['option'] and r[1]<=q['x']<=r[3] and r[2]<=q['y']<=r[4])
 model.add_hint(x,q['x']);model.add_hint(y,q['y']);model.add_hint(opt,q['option'])
 for z,v in zip(cs,hinted[1:]):model.add_hint(z,v)
 xs[ref],ys[ref],opts[ref]=x,y,opt;widths[ref]=elem(opt,[o['w'] for o in os],ref+'_w');heights[ref]=elem(opt,[o['h'] for o in os],ref+'_h')
 def members(o):return {(kind,index,v['ref']):v for kind in ['members','shadows'] for index,v in enumerate(o[kind])}
 maps=[members(o) for o in os];assert all(set(a)==set(maps[0]) for a in maps)
 for j,key in enumerate(maps[0]):
  rs=[v[key]['rect'] for v in maps];sides=[face_code(v[key]['side']) for v in maps];side=elem(opt,sides,ref+'_side'+str(j));offsets=[elem(opt,[r[k] for r in rs],ref+'_r'+str(j)+'_'+str(k)) for k in range(4)]
  coords=[x+offsets[0],y+offsets[1],x+offsets[2],y+offsets[3]]
  hull=[min(r[1] for r in rows)+min(v[0] for v in rs),min(r[2] for r in rows)+min(v[1] for v in rs),max(r[3] for r in rows)+max(v[2] for v in rs),max(r[4] for r in rows)+max(v[3] for v in rs)]
  r=maps[q['option']][key];sr=[r['rect'][0]+q['x'],r['rect'][1]+q['y'],r['rect'][2]+q['x'],r['rect'][3]+q['y']]
  boxes.append(dict(entry=ref,key=key,coords=coords,side=side,sides=set(sides),hull=hull,seed_rect=sr,seed_side=face_code(r['side'])))
assert len(boxes)==sum(len(e['options'][0]['members'])+len(e['options'][0]['shadows']) for e in es.values())==304
edge_terms=add_edge_constraints(model,m,es,set(es),xs,ys,opts)
area_records=add_area_constraints(model,m,es,set(es),opts,m,BOUNDS)
points={}
for name,p in m['functional_points'].items():
 if 'fixed_um' in p:points[name]=[*p['fixed_um'],face_code(p['side'])]
 else:
  ref=p['entry'];o=opts[ref];vals=p['options'];points[name]=[xs[ref]+elem(o,[q['offset_um'][0] for q in vals],name+'_px'),ys[ref]+elem(o,[q['offset_um'][1] for q in vals],name+'_py'),elem(o,[face_code(q['side']) for q in vals],name+'_ps')]
for rule in m['functional_pairs']:
 ax,ay,sa=points[rule['from']];bx,by,sb=points[rule['to']]
 if rule.get('same_face',True):model.add(sa==sb)
 for u,v in [(1,1),(1,-1),(-1,1),(-1,-1)]:model.add(u*(ax-bx)+v*(ay-by)<=rule['max_L1_um']-2)
for i,rule in enumerate(m['functional_gaps']):
 a,b=rule['entries'];gap=rule['min_um'];qa,qb=seed[a],seed[b];ao,bo=es[a]['options'][qa['option']],es[b]['options'][qb['option']]
 vals=[qb['x']-qa['x']-ao['w'],qa['x']-qb['x']-bo['w'],qb['y']-qa['y']-ao['h'],qa['y']-qb['y']-bo['h']]
 fs=[];chosen=False
 for k,expr in enumerate([xs[b]-xs[a]-widths[a],xs[a]-xs[b]-widths[b],ys[b]-ys[a]-heights[a],ys[a]-ys[b]-heights[b]]):
  f=model.new_bool_var(f'gap{i}_{k}');fs.append(f);model.add(expr>=gap).only_enforce_if(f);pick=not chosen and vals[k]>=gap;chosen|=pick;model.add_hint(f,int(pick))
 assert chosen;model.add_bool_or(fs)
hard={frozenset(v) for v in m['hard_nonoverlap_pairs']};collisions=[];pair_count=0;initial_count=0;eliminated=0
for i,a in enumerate(boxes):
 for b in boxes[:i]:
  if a['entry']==b['entry'] or not a['sides']&b['sides']:continue
  ah,bh=a['hull'],b['hull']
  if ah[2]<=bh[0] or bh[2]<=ah[0] or ah[3]<=bh[1] or bh[3]<=ah[1]:eliminated+=1;continue
  ax,ay,ar,ab=a['coords'];bx,by,br,bb=b['coords'];sa,sb=a['seed_rect'],b['seed_rect']
  vals=[sa[2]<=sb[0],sb[2]<=sa[0],sa[3]<=sb[1],sb[3]<=sa[1],a['seed_side']!=b['seed_side']]
  expressions=[ar<=bx,br<=ax,ab<=by,bb<=ay,a['side']!=b['side']];fs=[];chosen=False
  for k,expr in enumerate(expressions):
   f=model.new_bool_var(f'pair{pair_count}_{k}');model.add(expr).only_enforce_if(f);fs.append(f);pick=not chosen and vals[k];chosen|=pick;model.add_hint(f,int(pick))
  if frozenset([a['entry'],b['entry']]) in hard:assert chosen
  else:
   c=model.new_bool_var('collision'+str(pair_count));collisions.append(c);fs.append(c);model.add_hint(c,int(not chosen));initial_count+=not chosen
  model.add_bool_or(fs);pair_count+=1
assert initial_count==len(initial['violations'])==h['independent_collisions']
model.add(sum(collisions)<=initial_count)
model.minimize(sum(collisions));assert not model.validate()
inputs=[Path(__file__),mf,hf,*[R/'scripts'/_script_path(n) for n in ['edge_placement_constraints.py','placement_origins.py','placement_area_constraints.py','placement_fixed_union.py','placement_neighborhood.py','nrf_placement_audit.py','audit_whole_placement.py','functional_placement.py']]]
if args.named_hint:
 nhf=R/args.named_hint;nh=read(nhf)
 for rel,hsh in nh['source_sha256'].items():assert sha(R/rel)==hsh,rel
 assert nh['member_shadow_boxes']==304 and nh['independent_collisions']==initial_count
 named=[(i,v) for i,v in enumerate(model.proto.variables) if v.name]
 assert len(named)==len(nh['values'])==nh['named_variable_count'] and len({v.name for i,v in named})==len(named) and {v.name for i,v in named}==set(nh['values'])
 model.clear_hints()
 for i,v in named:
  z=nh['values'][v.name];assert any(v.domain[k]<=z<=v.domain[k+1] for k in range(0,len(v.domain),2)),v.name
  model.add_hint(model.get_int_var_from_proto_index(i),z)
 assert not model.validate();inputs.append(nhf)
else:assert args.probe,'Full search must use a verified complete named hint'
hashes={str(p.relative_to(R)):sha(p) for p in inputs}
class Progress(cp_model.CpSolverSolutionCallback):
 def __init__(self):super().__init__();self.rows=[];self.best=None
 def on_solution_callback(self):
  sol=[dict(ref=r,option=self.value(opts[r]),x=self.value(xs[r]),y=self.value(ys[r])) for r in es];a=audit(m,sol);e=edge_audit(m,sol)
  ps={p['ref']:p for p in sol}
  for box in boxes:
   q=ps[box['entry']];kind,index,ref=box['key'];v=es[box['entry']]['options'][q['option']][kind][index];assert v['ref']==ref
   expected=[v['rect'][0]+q['x'],v['rect'][1]+q['y'],v['rect'][2]+q['x'],v['rect'][3]+q['y']]
   assert [self.value(z) for z in box['coords']]==expected and self.value(box['side'])==face_code(v['side'])
  if e['violations'] or len(a['violations'])>round(self.objective_value):
   fail=dict(status='REJECTED_BY_INDEPENDENT_AUDIT',placements=sol,objective=self.objective_value,wall_seconds=self.wall_time,full_audit=a,edge_audit=e,source_sha256=hashes,model_boxes=[dict(entry=b['entry'],key=b['key'],rect=[self.value(v) for v in b['coords']],side=self.value(b['side']),hull=b['hull']) for b in boxes],applied=False,full_fit_proven=False,goal_complete=False)
   (O/'failed-candidate.json').write_text(json.dumps(fail,indent=2)+'\n')
   raise AssertionError('Saved rejected candidate: edges='+str(len(e['violations']))+' actual='+str(len(a['violations']))+' objective='+str(self.objective_value))
  row=dict(wall_seconds=self.wall_time,objective=self.objective_value,bound=self.best_objective_bound,independent_collisions=len(a['violations']),independent_score=a['score']);self.rows.append(row)
  d=dict(status='INDEPENDENTLY_AUDITED_FULL_NATIVE_INTERIM',**row,placements=sol,full_audit=a,edge_audit=e,entries=197,movable_members=250,total_product_parts=252,all_origins_free=not args.probe,all_native_options_free=not args.probe,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,applied=False,full_fit_proven=False,physical_test=False,goal_complete=False,source_sha256=hashes)
  p=O/('checkpoint-%03d.json'%len(self.rows));tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(p)
  if self.best is None or (row['independent_collisions'],row['independent_score'])<(self.best['independent_collisions'],self.best['independent_score']):
   self.best=d;tmp=O/'best-checkpoint.tmp';tmp.write_text(json.dumps(d,indent=2)+'\n');tmp.replace(O/'best-checkpoint.json')
  print('All-native checkpoint',p.name,row,flush=True)
progress=Progress();solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=args.seconds;solver.parameters.num_search_workers=args.workers;solver.parameters.random_seed=args.random_seed;solver.parameters.repair_hint=False;solver.parameters.hint_conflict_limit=100000;solver.parameters.fix_variables_to_their_hinted_value=args.probe;solver.parameters.use_lns_only=args.lns_only
print('Complete252 variable-native model',len(boxes),'member/shadow boxes;',pair_count,'pair disjunctions',flush=True)
t=time.monotonic();status=solver.solve(model,progress)
d=dict(status=solver.status_name(status),max_seconds=args.seconds,wall_seconds=solver.wall_time,elapsed_including_solve_seconds=time.monotonic()-t,solver_run=True,entries=197,movable_members=250,total_product_parts=252,all_origins_free=not args.probe,all_native_options_free=not args.probe,mandatory_entries=197,optional_entries=0,member_shadow_boxes=len(boxes),pair_disjunctions=pair_count,hull_disjoint_pairs_eliminated=eliminated,initial_collisions=initial_count,functional_pairs=71,electrical_gaps=7,hard_nonoverlap_pairs=3,native_edge_constraint_terms=edge_terms,occupied_area_constraints=area_records,progress=progress.rows,checkpoint_count=len(progress.rows),model_stats=model.model_stats(),conflicts=solver.num_conflicts,branches=solver.num_branches,workers=args.workers,random_seed=args.random_seed,repair_hint=False,hint_conflict_limit=100000,fixed_hint_branch=args.probe,use_lns_only=args.lns_only,complete_hint_used=bool(args.named_hint),verified_incumbent_upper_bound=initial_count,hints_do_not_fix_variables=not args.probe,source_sha256=hashes,body_target_mm=[47,41,9.85],overlap_soft_for_optimization=True,all_reservations_retained=True,applied=False,full_fit_proven=False,production_ready=False,physical_test=False,goal_complete=False)
if status in [cp_model.FEASIBLE,cp_model.OPTIMAL]:
 sol=[dict(ref=r,option=solver.value(opts[r]),x=solver.value(xs[r]),y=solver.value(ys[r])) for r in es];a=audit(m,sol);e=edge_audit(m,sol);assert not e['violations'] and len(a['violations'])<=round(solver.objective_value)
 d.update(placements=sol,independent_collisions=len(a['violations']),independent_collision_score=a['score'],objective=solver.objective_value,objective_bound=solver.best_objective_bound,full_audit=a,edge_audit=e)
if status in [cp_model.FEASIBLE,cp_model.OPTIMAL]:
 named=[(v.name,int(solver.value(model.get_int_var_from_proto_index(i)))) for i,v in enumerate(model.proto.variables) if v.name]
 assert len(named)==len(set(k for k,v in named))
 (O/'complete-named-hint.json').write_text(json.dumps(dict(status='FULL_NAMED_ASSIGNMENT',fixed_hint_branch=args.probe,values=dict(named),named_variable_count=len(named),total_model_variables=len(model.proto.variables),member_shadow_boxes=304,objective=solver.objective_value,independent_collisions=d['independent_collisions'],source_sha256=hashes,full_fit_proven=False,goal_complete=False),indent=2)+'\n')
for rel,hsh in hashes.items():assert sha(R/rel)==hsh,rel
(O/'solver-check.json').write_text(json.dumps(d,indent=2)+'\n');print('All-native full252 result',d['status'],d.get('independent_collisions'),d.get('independent_collision_score'),flush=True)
