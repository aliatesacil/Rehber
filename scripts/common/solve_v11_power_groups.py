#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""All mandatory groups move together. Optional passives maximize completeness."""
from pathlib import Path
import json,argparse,hashlib,time,math
from ortools.sat.python import cp_model
import ortools
from placement_rectangles import reservations, passive_symmetry_classes
from placement_origins import allowed_origins
from placement_capacity import minimum as strip_minimum
ap=argparse.ArgumentParser();ap.add_argument('problem',type=Path);ap.add_argument('--seconds',type=float,default=180);ap.add_argument('--essential-only',action='store_true');ap.add_argument('--fixed-origin-cells',action='store_true');ap.add_argument('--strip-area-cuts',action='store_true');ap.add_argument('--merge-touching-reserves',action='store_true');ap.add_argument('--symmetry-passives',action='store_true');ap.add_argument('--output',default='solution.json');ap.add_argument('--hint',type=Path);ap.add_argument('--anchor-file',type=Path);ap.add_argument('--log',action='store_true');ap.add_argument('--lock-hint-options',action='store_true');ap.add_argument('--grid-um',type=int,default=1);ap.add_argument('--min-passives',type=int,default=0);args=ap.parse_args();assert 1<=args.grid_um<=1000;assert 0<args.seconds<=600
if args.strip_area_cuts and not args.fixed_origin_cells:ap.error('--strip-area-cuts requires --fixed-origin-cells')
if not args.output or Path(args.output).name!=args.output or args.output in ('.','..'):
 ap.error('--output must be a file name beside the problem, not a directory path')
d=json.loads(args.problem.read_text());m=cp_model.CpModel();intervals={s:([],[]) for s in ['F','B']}
X0,Y0,X1,Y1=2000,2000,45000,39000
def union(rectangles):
 rs=[(max(a,X0),max(b,Y0),min(c,X1),min(e,Y1)) for a,b,c,e in rectangles]
 rs=[r for r in rs if r[0]<r[2] and r[1]<r[3]];xs=sorted({v for r in rs for v in [r[0],r[2]]});out=[]
 for x,x2 in zip(xs,xs[1:]):
  spans=sorted((b,e) for a,b,c,e in rs if a<x2 and c>x);merged=[]
  for y,y2 in spans:
   if merged and y<=merged[-1][1]:merged[-1][1]=max(y2,merged[-1][1])
   else:merged.append([y,y2])
  out.extend((x,y,x2,y2) for y,y2 in merged)
 return out
for side in ([] if args.fixed_origin_cells else intervals):
 for i,(x,y,x2,y2) in enumerate(union(d['exclusions']+[a['rect'] for a in d['fixed'] if a['side']==side])):
  intervals[side][0].append(m.new_fixed_size_interval_var(x,x2-x,f'{side}fixedx{i}'))
  intervals[side][1].append(m.new_fixed_size_interval_var(y,y2-y,f'{side}fixedy{i}'))
variables={};origin_cell_count=0;impossible_fixed_options=[];strip_cuts=[]
if args.strip_area_cuts:
 from placement_capacity import union_area,intersect
 from placement_origins import clipped_obstacles
 for side in ['F','B']:
  for axis,lo,hi in [(1,2000,39000),(1,2000,21125),(1,21125,31000),(1,31000,39000),(0,34508,45000)]:
   window=(lo,2000,hi,39000) if axis==0 else (2000,lo,45000,hi)
   capacity=(window[2]-window[0])*(window[3]-window[1])-union_area([q for v in clipped_obstacles(d,side) if (q:=intersect(v,window))])
   strip_cuts.append(dict(side=side,axis=axis,lo=lo,hi=hi,capacity_um2=capacity))
strip_terms=[[] for _ in strip_cuts]
for a in d['entries']:
 ref=a['ref'];x=m.new_int_var(X0,X1,ref+'x');y=m.new_int_var(Y0,Y1,ref+'y');present=m.new_bool_var(ref+'present')
 if args.grid_um>1:
  gx=m.new_int_var(math.ceil(X0/args.grid_um),X1//args.grid_um,ref+'gx');gy=m.new_int_var(math.ceil(Y0/args.grid_um),Y1//args.grid_um,ref+'gy')
  m.add(x==gx*args.grid_um);m.add(y==gy*args.grid_um)
 if a['mandatory']:m.add(present==1)
 elif args.essential_only:m.add(present==0)
 choices=[];origin_rows=[]
 for i,o in enumerate(a['options']):
  choice=m.new_bool_var(f'{ref}option{i}');choices.append(choice)
  if args.fixed_origin_cells:
   cells=allowed_origins(d,a,o);origin_cell_count+=len(cells)
   if strip_cuts:assert all(0<=c['rect'][0]<c['rect'][2]<=o['w'] and 0<=c['rect'][1]<c['rect'][3]<=o['h'] for c in o['members']+o['shadows'])
   origin_rows.extend((i,l,r,t,b,*[strip_minimum(o,(l,t,r,b),cut) for cut in strip_cuts]) for l,t,r,b in cells)
   if not cells:impossible_fixed_options.append(dict(ref=ref,option=i))
  m.add(x+o['w']<=X1).only_enforce_if(choice);m.add(y+o['h']<=Y1).only_enforce_if(choice)
  if a.get('region'):
   rx,ry,rx2,ry2=a['region'];m.add(x>=rx).only_enforce_if(choice);m.add(y>=ry).only_enforce_if(choice);m.add(x+o['w']<=rx2).only_enforce_if(choice);m.add(y+o['h']<=ry2).only_enforce_if(choice)
  for j,c in enumerate(reservations(o,args.merge_touching_reserves)):
   cx,cy,cx2,cy2=c['rect'];s=c['side'];label=f'{ref}o{i}m{j}'
   intervals[s][0].append(m.new_optional_fixed_size_interval_var(x+cx,cx2-cx,choice,label+'x'))
   intervals[s][1].append(m.new_optional_fixed_size_interval_var(y+cy,cy2-cy,choice,label+'y'))
 m.add(sum(choices)==present);variables[ref]=(x,y,present,choices)
 if args.fixed_origin_cells:
  index=m.new_int_var(-1,len(choices)-1,ref+'origin_option')
  m.add(index==-1).only_enforce_if(present.Not())
  for i,choice in enumerate(choices):m.add(index==i).only_enforce_if(choice)
  lx=m.new_int_var(X0,X1,ref+'origin_xmin');rx=m.new_int_var(X0,X1,ref+'origin_xmax')
  ly=m.new_int_var(Y0,Y1,ref+'origin_ymin');ry=m.new_int_var(Y0,Y1,ref+'origin_ymax')
  area_vars=[]
  for j,cut in enumerate(strip_cuts):
   value=m.new_int_var(0,(X1-X0)*(Y1-Y0),ref+'strip'+str(j));area_vars.append(value);strip_terms[j].append(value)
  m.add_allowed_assignments([index,lx,rx,ly,ry,*area_vars],[(-1,X0,X1,Y0,Y1,*[0 for _ in strip_cuts])]+origin_rows)
  m.add(x>=lx);m.add(x<=rx);m.add(y>=ly);m.add(y<=ry)
for cut,terms in zip(strip_cuts,strip_terms):m.add(sum(terms)<=cut['capacity_um2'])
# Extra functional placement rules are optional for legacy problems. Coordinates
# are native pad centres rounded to micrometres; the exporter reserves 2um in
# each L1 limit for the two endpoints' combined rounding error.
point_variables={}
for name,point in d.get('functional_points',{}).items():
 if 'fixed_um' in point:
  point_variables[name]=(*point['fixed_um'],point['side']);continue
 ref=point['entry'];x,y,present,choices=variables[ref];m.add(present==1)
 px=m.new_int_var(0,50000,name+'px');py=m.new_int_var(0,50000,name+'py');side=m.new_int_var(0,1,name+'side')
 assert len(point['options'])==len(choices)
 for i,o in enumerate(point['options']):
  m.add(px==x+o['offset_um'][0]).only_enforce_if(choices[i]);m.add(py==y+o['offset_um'][1]).only_enforce_if(choices[i]);m.add(side==o['side']).only_enforce_if(choices[i])
 point_variables[name]=(px,py,side)
for i,rule in enumerate(d.get('functional_pairs',[])):
 ax,ay,sa=point_variables[rule['from']];bx,by,sb=point_variables[rule['to']]
 dx=m.new_int_var(0,50000,f'pair{i}dx');dy=m.new_int_var(0,50000,f'pair{i}dy')
 m.add_abs_equality(dx,ax-bx);m.add_abs_equality(dy,ay-by)
 m.add(dx+dy<=rule['max_L1_um']-2);m.add(sa==sb)
for k,rule in enumerate(d.get('functional_gaps',[])):
 ar,br=rule['entries'];ax,ay,_,ac=variables[ar];bx,by,_,bc=variables[br]
 ae=next(a for a in d['entries'] if a['ref']==ar);be=next(a for a in d['entries'] if a['ref']==br)
 for i,ao in enumerate(ae['options']):
  for j,bo in enumerate(be['options']):
   # Disjunctive courtyard separation, deliberately more conservative than
   # a pad-to-crystal 2mm gap. Same face is enforced by the clock pair rules.
   sep=[m.new_bool_var(f'gap{k}_{i}_{j}_{q}') for q in range(4)];g=rule['min_um']
   m.add(ax+ao['w']+g<=bx).only_enforce_if(sep[0]);m.add(bx+bo['w']+g<=ax).only_enforce_if(sep[1]);m.add(ay+ao['h']+g<=by).only_enforce_if(sep[2]);m.add(by+bo['h']+g<=ay).only_enforce_if(sep[3])
   m.add_bool_or(sep).only_enforce_if([ac[i],bc[j]])
if args.anchor_file:
 anchors=json.loads(args.anchor_file.read_text());assert anchors['problem_sha256']==hashlib.sha256(args.problem.read_bytes()).hexdigest()
 for anchor in anchors['placements']:
  x,y,present,choices=variables[anchor['ref']];m.add(x==anchor['x']);m.add(y==anchor['y']);m.add(present==1)
  m.add(choices[anchor['option']]==1)
for xs,ys in intervals.values():m.add_no_overlap_2d(xs,ys)
optional=[a for a in d['entries'] if not a['mandatory']]
# Required groups are hard constraints. Optional here means unplaced in the
# review, never electrically optional or removed from the design.
assert 0<=args.min_passives<=len(optional)
if args.min_passives:m.add(sum(variables[a['ref']][2] for a in optional)>=args.min_passives)
symmetry_classes=[]
if args.symmetry_passives:
 assert args.min_passives==len(optional) and not args.essential_only and not args.lock_hint_options and not args.anchor_file
 symmetry_classes=passive_symmetry_classes(d)
 for refs in symmetry_classes:
  for left,right in zip(refs,refs[1:]):
   lx,ly,_,_=variables[left];rx,ry,_,_=variables[right]
   m.add(lx*(Y1-Y0+1)+ly<=rx*(Y1-Y0+1)+ry)
areas={a['ref']:a['options'][0]['w']*a['options'][0]['h'] for a in optional};weight=sum(areas.values())+1
m.maximize(sum((weight+areas[a['ref']])*variables[a['ref']][2] for a in optional))
if args.hint:
 hint=json.loads(args.hint.read_text());assert hint['problem_sha256']==hashlib.sha256(args.problem.read_bytes()).hexdigest()
 for point in hint['placements']:
  if args.essential_only and not next(a for a in d['entries'] if a['ref']==point['ref'])['mandatory']:continue
  x,y,present,choices=variables[point['ref']]
  m.add_hint(x,round(point['x']/args.grid_um)*args.grid_um);m.add_hint(y,round(point['y']/args.grid_um)*args.grid_um);m.add_hint(present,1)
  for i,choice in enumerate(choices):
   m.add_hint(choice,int(i==point['option']))
   if args.lock_hint_options:m.add(choice==int(i==point['option']))
 if not args.essential_only and args.min_passives<len(optional):
  for ref in hint.get('unplaced',[]):
   # A partial seed can omit newly mandatory parts. Do not hint those absent:
   # absence contradicts their hard presence constraint before search begins.
   if next(a for a in d['entries'] if a['ref']==ref)['mandatory']:continue
   x,y,present,choices=variables[ref];m.add_hint(x,X0);m.add_hint(y,Y0);m.add_hint(present,0)
   for choice in choices:m.add_hint(choice,0)
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=args.seconds;solver.parameters.num_search_workers=4;solver.parameters.random_seed=47
if args.hint:
 solver.parameters.hint_conflict_limit=10000
solver.parameters.log_search_progress=args.log
start=time.monotonic();status=solver.solve(m)
r=dict(minimum_optional_passives=args.min_passives,optimality_scope='Exported geometry with selected grid and any locked hinted options; not physical or unrestricted optimum',placement_grid_um=args.grid_um,hint_options_locked=args.lock_hint_options,hint_sha256=hashlib.sha256(args.hint.read_bytes()).hexdigest() if args.hint else None,conflicts=solver.num_conflicts,branches=solver.num_branches,essential_only=args.essential_only,status=solver.status_name(status),version=ortools.__version__,time_limit_seconds=args.seconds,elapsed_seconds=time.monotonic()-start,problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),placements=[],unplaced=[],optimality_proven=(not args.essential_only and status==cp_model.OPTIMAL),full_fit_proven=False,applied=False)
r['anchor_sha256']=hashlib.sha256(args.anchor_file.read_bytes()).hexdigest() if args.anchor_file else None
r['functional_pairs']=len(d.get('functional_pairs',[]))
r['merge_touching_reserves']=args.merge_touching_reserves
r['fixed_origin_cells']=args.fixed_origin_cells
r['origin_cell_count']=origin_cell_count
r['strip_area_cuts']=strip_cuts
r['impossible_fixed_options']=impossible_fixed_options
r['passive_symmetry_classes']=symmetry_classes
r['presence_hints_respect_required_counts']=True
r['dynamic_rectangle_options_before']=sum(len(o['members']+o['shadows']) for e in d['entries'] for o in e['options'])
r['dynamic_rectangle_options_after']=sum(len(reservations(o,args.merge_touching_reserves)) for e in d['entries'] for o in e['options'])
r['solver_source_sha256']={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in [Path(__file__),Path(__file__).with_name('placement_rectangles.py'),Path(__file__).with_name('placement_origins.py'),Path(__file__).with_name('placement_capacity.py')]}
if status in (cp_model.FEASIBLE,cp_model.OPTIMAL):
 for ref,(x,y,present,choices) in variables.items():
  if solver.value(present):r['placements'].append(dict(ref=ref,x=solver.value(x),y=solver.value(y),option=next(i for i,v in enumerate(choices) if solver.value(v))))
  else:r['unplaced'].append(ref)
 r['placed_entries']=len(r['placements']);r['objective']=solver.objective_value;r['objective_bound']=solver.best_objective_bound
args.problem.with_name(args.output).write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:v for k,v in r.items() if k not in ['placements','unplaced']},indent=2))
