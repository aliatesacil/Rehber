#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact area/face necessary relaxation of unchanged complete ground-microvia model."""
from pathlib import Path
import hashlib,json
from ortools.sat.python import cp_model
from placement_area_constraints import option_area,area
from placement_fixed_union import disjoint_union
from edge_placement_constraints import allowed_origins,BOUNDS
from whole_placement_solver import rectangles,face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity';O.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'nrf9151-compact-complete/ground-group-problem.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json'
q=read(mf);seed={x['ref']:x for x in read(sf)['solution']};results=[]
for held,label in [({},'all183free'),(seed,'hold88')]:
 problem=dict(q);problem['fixed']=q['fixed']+rectangles(q,held)
 entries=[e for e in q['entries'] if e['ref'] not in held];model=cp_model.CpModel();opts={};terms={'F':[],'B':[]};capacity={};empty=[];domains={}
 for side in ['F','B']:
  rs=q['exclusions']+[x['rect'] for x in problem['fixed'] if x['side']==side]
  capacity[side]=(BOUNDS[2]-BOUNDS[0])*(BOUNDS[3]-BOUNDS[1])-area(disjoint_union(rs,BOUNDS))
 for e in entries:
  valid=[i for i,o in enumerate(e['options']) if allowed_origins(problem,e,o)]
  domains[e['ref']]=valid
  if not valid:empty.append(e['ref']);continue
  opt=model.new_int_var_from_domain(cp_model.Domain.from_values(valid),e['ref']+'_opt');opts[e['ref']]=opt
  for side in ['F','B']:
   values=[option_area(o,side) for o in e['options']]
   v=model.new_int_var(min(values),max(values),e['ref']+'_'+side+'_area');model.add_element(opt,values,v);terms[side].append(v)
 points={};constraints=0
 for name,point in q.get('functional_points',{}).items():
  if 'fixed_um' in point:points[name]=face_code(point['side'])
  elif point['entry'] in held:points[name]=face_code(point['options'][held[point['entry']]['option']]['side'])
  elif point['entry'] in opts:
   s=model.new_int_var(0,1,name+'_side');model.add_element(opts[point['entry']],[face_code(x['side']) for x in point['options']],s);points[name]=s
 for pair in q.get('functional_pairs',[]):
  if pair.get('same_face',True) and pair['from'] in points and pair['to'] in points:model.add(points[pair['from']]==points[pair['to']]);constraints+=1
 peak=model.new_int_var(0,3000000,'peak_ppm')
 for side in ['F','B']:model.add(sum(terms[side])*1000000<=capacity[side]*peak)
 model.minimize(peak);solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=30;solver.parameters.num_search_workers=4
 if empty:record=dict(status='EMPTY_DOMAIN',empty_refs=empty)
 else:
  status=solver.solve(model);record=dict(status=solver.status_name(status),wall_seconds=solver.wall_time,best_bound_ppm=solver.best_objective_bound)
  if status in (cp_model.FEASIBLE,cp_model.OPTIMAL):record.update(peak_fraction=solver.value(peak)/1000000,
    chosen_area_mm2={s:solver.value(sum(terms[s]))/1e6 for s in terms},choices={r:solver.value(o) for r,o in opts.items()})
 record.update(mode=label,free_entries=len(entries),held_entries=len(held),capacity_mm2={s:v/1e6 for s,v in capacity.items()},valid_options=domains,same_face_constraints=constraints,
  all183entries_retained=True,positions_not_solved=True,full_fit_proven=False,
  scope='Fixed/excluded areas and each option use exact rectangle union; allowed native origin domains prune impossible options; same-face electrical constraints retained. No variable-variable overlap, proximity distances, gaps or complete routing imposed. Passing this relaxation does not prove placement; peak>1 withOPTIMAL would exclude this exact conditional model.')
 results.append(record);print(label,record['status'],record.get('peak_fraction'),record['capacity_mm2'],flush=True)
files=[Path(__file__),mf,sf]+[R/'scripts'/_script_path(n) for n in ['placement_area_constraints.py','placement_fixed_union.py','edge_placement_constraints.py','whole_placement_solver.py','placement_origins.py']]
(O/'area-check.json').write_text(json.dumps(dict(status='CAPACITY_RELAXATION_RECORDED',results=results,body_target_mm=[47,41,9.85],full_fit_proven=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n')
