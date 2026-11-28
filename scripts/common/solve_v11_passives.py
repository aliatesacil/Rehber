#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bounded CP-SAT packing of ungrouped R/Cs; keeps every other footprint fixed.

No overlap of declared courtyard rectangles only. Not circuit qualification.
Reads an exported JSON problem and writes coordinates, never edits KiCad itself.
"""
from pathlib import Path
import argparse,json,hashlib,time
from ortools.sat.python import cp_model
import ortools

ap=argparse.ArgumentParser();ap.add_argument('problem',type=Path);ap.add_argument('--seconds',type=float,default=120);args=ap.parse_args()
assert 0<args.seconds<=600
d=json.loads(args.problem.read_text());model=cp_model.CpModel()
X0,Y0,X1,Y1=2000,2000,45000,39000

def disjoint_union(rects):
 """Exact union as non-overlapping vertical slabs, merged across equal Y spans."""
 rects=[(max(X0,a),max(Y0,b),min(X1,c),min(Y1,e)) for a,b,c,e in rects]
 rects=[r for r in rects if r[0]<r[2] and r[1]<r[3]]
 xs=sorted({v for r in rects for v in (r[0],r[2])});slabs=[]
 for x,x2 in zip(xs,xs[1:]):
  intervals=sorted((b,e) for a,b,c,e in rects if a<x2 and c>x);merged=[]
  for y,y2 in intervals:
   if merged and y<=merged[-1][1]:merged[-1][1]=max(y2,merged[-1][1])
   else:merged.append([y,y2])
  for y,y2 in merged:slabs.append((x,y,x2,y2))
 result=[]
 for r in slabs:
  match=next((i for i,q in enumerate(result) if q[2]==r[0] and q[1]==r[1] and q[3]==r[3]),None)
  if match is None:result.append(r)
  else:result[match]=(result[match][0],r[1],r[2],r[3])
 return result

intervals={s:([],[]) for s in ['F','B']};unions={}
exclusions=[(2000,2000,23000,31000),(43000,2000,45000,4000),(43000,37000,45000,39000),(2000,37000,4000,39000)]
for side in intervals:
 unions[side]=disjoint_union(exclusions+[a['rect'] for a in d['obstacles'] if a['side']==side])
 for i,(x,y,x2,y2) in enumerate(unions[side]):
  intervals[side][0].append(model.new_fixed_size_interval_var(x,x2-x,f'{side}obx{i}'))
  intervals[side][1].append(model.new_fixed_size_interval_var(y,y2-y,f'{side}oby{i}'))

variables={}
for item in d['items']:
 ref=item['ref'];w0,h0=item['w'],item['h'];lo,hi=sorted([w0,h0])
 present=model.new_bool_var(ref+'_present');rot=model.new_bool_var(ref+'_rot')
 x=model.new_int_var(X0,X1-lo,ref+'_x');y=model.new_int_var(Y0,Y1-lo,ref+'_y')
 w=model.new_int_var(lo,hi,ref+'_w');h=model.new_int_var(lo,hi,ref+'_h')
 model.add(w==w0+(h0-w0)*rot);model.add(h==h0+(w0-h0)*rot)
 endx=model.new_int_var(X0,X1,ref+'_xe');endy=model.new_int_var(Y0,Y1,ref+'_ye')
 model.add(endx==x+w);model.add(endy==y+h)
 faces={s:model.new_bool_var(ref+'_'+s) for s in intervals}
 model.add(sum(faces.values())==present)
 for side in intervals:
  intervals[side][0].append(model.new_optional_interval_var(x,w,endx,faces[side],ref+side+'x'))
  intervals[side][1].append(model.new_optional_interval_var(y,h,endy,faces[side],ref+side+'y'))
 baseline=item.get('baseline')
 model.add_hint(present,int(baseline is not None));model.add_hint(rot,0)
 model.add_hint(x,baseline['rect'][0] if baseline else X0);model.add_hint(y,baseline['rect'][1] if baseline else Y0)
 for side,var in faces.items():model.add_hint(var,int(baseline is not None and baseline['side']==side))
 variables[ref]=(present,rot,x,y,w,h,faces)
for xs,ys in intervals.values():model.add_no_overlap_2d(xs,ys)
count=sum(v[0] for v in variables.values());baseline_count=sum(a.get('baseline') is not None for a in d['items'])
model.add(count>=baseline_count)
# Count first, then prefer to include greater required area when counts tie.
weight=sum(a['w']*a['h'] for a in d['items'])+1
model.maximize(weight*count+sum(a['w']*a['h']*variables[a['ref']][0] for a in d['items']))
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=args.seconds
solver.parameters.num_search_workers=4;solver.parameters.random_seed=41
started=time.monotonic();status=solver.solve(model);elapsed=time.monotonic()-started
result=dict(solver='OR-Tools CP-SAT',version=ortools.__version__,status=solver.status_name(status),time_limit_seconds=args.seconds,elapsed_seconds=elapsed,
 problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),baseline_count=baseline_count,total_items=len(d['items']),
 fixed_obstacle_union_rectangles={s:len(v) for s,v in unions.items()},optimality_proven=status==cp_model.OPTIMAL,
 physical_fit_proven=False,placements=[],unplaced=[],applied=False)
if status in (cp_model.FEASIBLE,cp_model.OPTIMAL):
 for ref,(present,rot,x,y,w,h,faces) in variables.items():
  if not solver.value(present):result['unplaced'].append(ref);continue
  xx,yy=solver.value(x),solver.value(y)
  result['placements'].append(dict(ref=ref,side=next(s for s,v in faces.items() if solver.value(v)),rect=[xx,yy,xx+solver.value(w),yy+solver.value(h)],rotate_relative=bool(solver.value(rot))))
 result['placed_count']=len(result['placements']);result['objective']=solver.objective_value;result['objective_bound']=solver.best_objective_bound
out=args.problem.with_name('solver-result.json');out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('placements','unplaced')},indent=2),flush=True)
