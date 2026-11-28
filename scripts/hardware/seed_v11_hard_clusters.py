#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Repair functional clusters with exact internal non-overlap and original pin limits."""
from pathlib import Path
import copy,hashlib,itertools,json,time
from ortools.sat.python import cp_model
from placement_origins import allowed_origins
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/lte-flexible-power/whole-board-cp';O=R/'hardware/v10/research/hard-functional-clusters';C=O/'whole-board-cp';C.mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
d=json.loads((S/'problem.json').read_text());h=json.loads((S/'initial-hint.json').read_text());poses={v['ref']:v for v in h['placements']};es={e['ref']:e for e in d['entries']}
groups=[]
for rule in d['functional_pairs']:
 a=d['functional_points'][rule['from']].get('entry');b=d['functional_points'][rule['to']].get('entry')
 if a is None or b is None or a==b:continue
 touch=[g for g in groups if a in g or b in g];g={a,b}
 for old in touch:g.update(old);groups.remove(old)
 groups.append(g)
groups=sorted([sorted(g) for g in groups]);hard=[list(v) for g in groups for v in itertools.combinations(g,2)];reports=[]
for group in groups:
 m=cp_model.CpModel();variables={};intervals={side:([],[]) for side in ['F','B']};costs=[]
 for ref in group:
  e=es[ref];old=poses[ref];x=m.new_int_var(2000,45000,ref+'x');y=m.new_int_var(2000,39000,ref+'y');index=m.new_int_var(0,len(e['options'])-1,ref+'o');variables[ref]=(x,y,index)
  rows=[]
  for i,o in enumerate(e['options']):
   rows.extend((i,l,t,r,b) for l,t,r,b in allowed_origins(d,e,o))
   selected=m.new_bool_var(ref+'sel'+str(i));m.add(index==i).only_enforce_if(selected);m.add(index!=i).only_enforce_if(selected.Not())
   for j,v in enumerate(o['members']+o['shadows']):
    a,b,c,z=v['rect'];xx,yy=intervals[v['side']];xx.append(m.new_optional_fixed_size_interval_var(x+a,c-a,selected,ref+str(i)+'x'+str(j)));yy.append(m.new_optional_fixed_size_interval_var(y+b,z-b,selected,ref+str(i)+'y'+str(j)))
  lo=m.new_int_var(2000,45000,ref+'l');top=m.new_int_var(2000,39000,ref+'t');right=m.new_int_var(2000,45000,ref+'r');bottom=m.new_int_var(2000,39000,ref+'b');m.add_allowed_assignments([index,lo,top,right,bottom],rows);m.add(x>=lo);m.add(x<=right);m.add(y>=top);m.add(y<=bottom)
  dx=m.new_int_var(0,50000,ref+'dx');dy=m.new_int_var(0,50000,ref+'dy');m.add_abs_equality(dx,x-old['x']);m.add_abs_equality(dy,y-old['y']);change=m.new_bool_var(ref+'changed');m.add(index!=old['option']).only_enforce_if(change);m.add(index==old['option']).only_enforce_if(change.Not());costs.extend([dx,dy,100000*change]);m.add_hint(x,old['x']);m.add_hint(y,old['y']);m.add_hint(index,old['option'])
 for xx,yy in intervals.values():m.add_no_overlap_2d(xx,yy)
 points={}
 for name,point in d['functional_points'].items():
  if point.get('entry') not in group:continue
  x,y,index=variables[point['entry']];offsets=[]
  for axis in [0,1]:
   values=[o['offset_um'][axis] for o in point['options']];v=m.new_int_var(min(values),max(values),name+str(axis));m.add_element(index,values,v);offsets.append(v)
  face=m.new_int_var(0,1,name+'face');m.add_element(index,[o['side'] for o in point['options']],face);points[name]=(x+offsets[0],y+offsets[1],face)
 for i,rule in enumerate(d['functional_pairs']):
  if rule['from'] not in points:continue
  ax,ay,sa=points[rule['from']];bx,by,sb=points[rule['to']];dx=m.new_int_var(0,50000,str(i)+'dx');dy=m.new_int_var(0,50000,str(i)+'dy');m.add_abs_equality(dx,ax-bx);m.add_abs_equality(dy,ay-by);m.add(dx+dy<=rule['max_L1_um']-2);m.add(sa==sb)
 m.minimize(sum(costs));solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=5;solver.parameters.num_search_workers=4;solver.parameters.random_seed=47;start=time.monotonic();status=solver.solve(m);assert status in [cp_model.OPTIMAL,cp_model.FEASIBLE],(group,solver.status_name(status))
 changes=[]
 for ref,(x,y,index) in variables.items():
  new=dict(ref=ref,x=solver.value(x),y=solver.value(y),option=solver.value(index));changes.append(dict(before=copy.deepcopy(poses[ref]),after=new));poses[ref].update(new)
 reports.append(dict(group=group,status=solver.status_name(status),objective=solver.objective_value,elapsed_seconds=time.monotonic()-start,changes=changes))
d['hard_nonoverlap_pairs']=hard;d['functional_clusters']=groups;d['source_sha256'].update({str(p.relative_to(R)):sha(p) for p in [S/'problem.json',S/'initial-hint.json',Path(__file__)]});(C/'problem.json').write_text(json.dumps(d,indent=2)+'\n')
h.update(problem_sha256=sha(C/'problem.json'),status='UNVALIDATED_FULL_HINT',applied=False,source_sha256={str(S.relative_to(R))+'/initial-hint.json':sha(S/'initial-hint.json')});check_functional_solution(d,h);(C/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
(O/'seed-repair.json').write_text(json.dumps(dict(scope='Internal functional cluster repair only; other movable entries may overlap',groups=reports,hard_pairs=hard,full_fit_proven=False,source_sha256={str(p.relative_to(R)):sha(p) for p in [S/'problem.json',S/'initial-hint.json',Path(__file__)]}),indent=2)+'\n');print(len(groups),'clusters;',len(hard),'hard pairs; all183entries retained')
