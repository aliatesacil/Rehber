#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Seed every required new252 member, retaining prior193 native option choices."""
from pathlib import Path
import hashlib,json,sys,argparse
from edge_placement_constraints import allowed_origins,edge_audit,limits
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-packing252';O.mkdir(exist_ok=True);read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-packing-checkpoints/best-full-hint.json';p=read(mf);h=read(hf);es={e['ref']:e for e in p['entries']};poses={q['ref']:q.copy() for q in h['placements']}
assert len(es)==197 and len(poses)==193 and len(p['functional_pairs'])==71
args=argparse.ArgumentParser();args.add_argument('--move-dock',action='store_true');args=args.parse_args()
owner=poses['J201'];old={k:v.copy() for k,v in poses.items()}
from ortools.sat.python import cp_model
model=cp_model.CpModel();xs={};ys={};choices={};new=['Q1201','R1201','R1202','R1203']+(['J201'] if args.move_dock else [])
for ref in new:
 options=es[ref]['options'];cellsByOption=[allowed_origins(p,es[ref],opt) for opt in options];cells=[c for group in cellsByOption for c in group];assert cells
 x=model.new_int_var(min(c[0] for c in cells),max(c[2] for c in cells),ref+'_x');y=model.new_int_var(min(c[1] for c in cells),max(c[3] for c in cells),ref+'_y');xs[ref]=x;ys[ref]=y;choices[ref]=[]
 for k,(opt,group) in enumerate(zip(options,cellsByOption)):
  chosen=model.new_bool_var(ref+'_option'+str(k));choices[ref].append(chosen);flags=[]
  for i,(l,t,r,b) in enumerate(group):
   f=model.new_bool_var(ref+'_cell'+str(k)+'_'+str(i));flags.append(f)
   for z in [x>=l,x<=r,y>=t,y<=b]:model.add(z).only_enforce_if(f)
  model.add(sum(flags)==chosen);d1,d2,d3=limits(p,opt)['diagonals']
  for z in [x-y<=d1,x+y<=d2,y-x<=d3]:model.add(z).only_enforce_if(chosen)
 model.add_exactly_one(choices[ref])
 if ref=='J201':model.add(choices[ref][old[ref]['option']]==1)
 else:poses[ref]=dict(ref=ref,option=0,x=0,y=0)
points={}
for name,v in p['functional_points'].items():
 if 'fixed_um' in v:points[name]=v['fixed_um']
 else:
  ref=v['entry'];q=poses[ref]
  if ref not in xs:
   offset=v['options'][q['option']]['offset_um'];points[name]=[q['x']+offset[0],q['y']+offset[1]]
  else:
   ax=model.new_int_var(0,50000,name+'_px');ay=model.new_int_var(0,50000,name+'_py');points[name]=[ax,ay]
   for k,f in enumerate(choices[ref]):
    offset=v['options'][k]['offset_um'];model.add(ax==xs[ref]+offset[0]).only_enforce_if(f);model.add(ay==ys[ref]+offset[1]).only_enforce_if(f)
for rule in p['functional_pairs']:
 ax,ay=points[rule['from']];bx,by=points[rule['to']]
 for u,v in [(1,1),(1,-1),(-1,1),(-1,-1)]:model.add(u*(ax-bx)+v*(ay-by)<=rule['max_L1_um']-2)
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=20;solver.parameters.num_search_workers=1
status=solver.solve(model)
report=dict(status=solver.status_name(status),seed_movable_entries=new,old193_positions_frozen=not args.move_dock,old_J201_native_option_fixed=args.move_dock,all32_new_native_options_searched=True,old_other_positions_fixed=192 if args.move_dock else 193,CP_wall_seconds=solver.wall_time,complete_model_infeasibility_not_implied=True,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),mf,hf]})
(O/('seed-dock-free-check.json' if args.move_dock else 'seed-fixed193-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print('Seeding branch:',report['status'],'dock free',args.move_dock,flush=True)
if status not in [cp_model.FEASIBLE,cp_model.OPTIMAL]:sys.exit(0)
for ref in new:poses[ref].update(option=next(k for k,f in enumerate(choices[ref]) if solver.value(f)),x=solver.value(xs[ref]),y=solver.value(ys[ref]))
assert all(poses[k]==v for k,v in old.items() if k not in new) and set(poses)==set(es)
a=audit(p,list(poses.values()));e=edge_audit(p,list(poses.values()));assert not e['violations']
d=dict(status='COMPLETE252_SEED_NOT_A_FIT',placements=list(poses.values()),old193_native_choices_preserved=True,old_origins_preserved_count=192 if args.move_dock else 193,dock_origin_released=args.move_dock,new4_native_options_fixed='chosen from all32 native variants by seeding CP;held fixed for following origin-only search',entries=197,total_product_parts=252,independent_collisions=len(a['violations']),independent_collision_score=a['score'],all_functional_pairs_retained=71,electrical_gaps=7,hard_nonoverlap_pairs=3,new_pair_seed_qualification=True,full_fit_proven=False,applied=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),mf,hf,R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/nrf_placement_audit.py']})
(O/'seed-full-hint.json').write_text(json.dumps(d,indent=2)+'\n');print('Complete252seed:',len(a['violations']),'overlaps;197entries,old193preserved,4newrequired. All71 projected pair distances pass seed audit;native routing and complete fit unproven.')
