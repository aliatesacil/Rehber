#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conservative 16-facet distance constraints for compact charger alternatives."""
from pathlib import Path
import argparse,json,math,hashlib,time
from ortools.sat.python import cp_model
ap=argparse.ArgumentParser();ap.add_argument('problem',type=Path);ap.add_argument('--seconds',type=float,default=60);ap.add_argument('--width',type=float,required=True);ap.add_argument('--height',type=float,required=True);ap.add_argument('--name',required=True);ap.add_argument('--bootstrap-region',choices=['left','right','upper','lower','free'],default='free');args=ap.parse_args();assert Path(args.name).name==args.name
d=json.loads(args.problem.read_text());unit=d['unit_mm'];m=cp_model.CpModel();variables={};intervals={s:([],[]) for s in ['F','B']};lefts=[];tops=[];rights=[];bottoms=[]
for part in d['parts']:
 ref=part['ref'];gx=m.new_int_var(-600,700,ref+'gx');gy=m.new_int_var(-600,600,ref+'gy');rot=m.new_int_var(0,3,ref+'rot')
 if ref==d.get('parent','U1'):m.add(gx==0);m.add(gy==0);m.add(rot==0)
 if ref=='C1':
  if args.bootstrap_region=='left':m.add(gx<=-100)
  if args.bootstrap_region=='right':m.add(gx>=-20)
  if args.bootstrap_region=='upper':m.add(gy<=-80)
  if args.bootstrap_region=='lower':m.add(gy>=-20)
 # All region coordinates are relative to U1 native origin, not the case.
 offsets=[]
 for j in range(4):
  values=[o['court'][j] for o in part['options']];v=m.new_int_var(min(values),max(values),f'{ref}off{j}');m.add_element(rot,values,v);offsets.append(v)
 x=m.new_int_var(-20000,20000,ref+'x');y=m.new_int_var(-20000,20000,ref+'y');xe=m.new_int_var(-20000,24000,ref+'xe');ye=m.new_int_var(-20000,24000,ref+'ye')
 m.add(x==gx*20+offsets[0]);m.add(y==gy*20+offsets[1]);m.add(xe==gx*20+offsets[2]);m.add(ye==gy*20+offsets[3])
 w=m.new_int_var(1,15000,ref+'w');h=m.new_int_var(1,15000,ref+'h');m.add(w==xe-x);m.add(h==ye-y)
 intervals[part['side']][0].append(m.new_interval_var(x,w,xe,ref+'ix'));intervals[part['side']][1].append(m.new_interval_var(y,h,ye,ref+'iy'))
 lefts.append(x);tops.append(y);rights.append(xe);bottoms.append(ye)
 variables[ref]=(gx,gy,rot,part)
for xs,ys in intervals.values():m.add_no_overlap_2d(xs,ys)
def endpoint(ref,number,pad_index=0):
 gx,gy,rot,part=variables[ref];xy=[]
 for coordinate in ['x','y']:
  values=[[q for q in o['pads'] if q['number']==number][pad_index][coordinate] for o in part['options']]
  v=m.new_int_var(min(values),max(values),ref+number+coordinate+str(pad_index));m.add_element(rot,values,v);xy.append((gx if coordinate=='x' else gy)*20+v)
 return xy
for ri,r in enumerate(d['pairs']):
 cx,cy=endpoint(r['to_ref'],r['to_pin']);alternatives=[]
 part=variables[r['from_ref']][3]
 for pin in r['from_pins']:
  for index in range(sum(q['number']==pin for q in part['options'][0]['pads'])):
   ax,ay=endpoint(r['from_ref'],pin,index);selected=m.new_bool_var(f'pair{ri}_{pin}_{index}');alternatives.append(selected)
   # Halfplanes of an inscribed regular16gon, with extra2um slack removed.
   apothem=(r['XY_limit_mm']*math.cos(math.pi/16)-.002)/unit
   for k in range(16):
    nx=round(10000*math.cos(k*math.pi/8));ny=round(10000*math.sin(k*math.pi/8))
    m.add(nx*(ax-cx)+ny*(ay-cy)<=math.floor(apothem*10000)).only_enforce_if(selected)
 m.add(sum(alternatives)==1)
xmin=m.new_int_var(-20000,0,'xmin');ymin=m.new_int_var(-20000,0,'ymin');xmax=m.new_int_var(0,24000,'xmax');ymax=m.new_int_var(0,24000,'ymax')
m.add_min_equality(xmin,lefts);m.add_min_equality(ymin,tops);m.add_max_equality(xmax,rights);m.add_max_equality(ymax,bottoms)
m.add(ymax-ymin<=round(args.height/unit));m.add(xmax-xmin<=round(args.width/unit)) # <=8.5mm high,11mm wide; aspect search,not relaxed pads
m.minimize((xmax-xmin)+(ymax-ymin))
s=cp_model.CpSolver();s.parameters.max_time_in_seconds=args.seconds;s.parameters.num_search_workers=4;s.parameters.random_seed=47
start=time.monotonic();status=s.solve(m)
r=dict(status=s.status_name(status),elapsed_seconds=time.monotonic()-start,problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),native_source_sha256=d['source_sha256'],bootstrap_region=args.bootstrap_region,requested_max_size_mm=[args.width,args.height],solver_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),positions=[],full_board_fit_proven=False,numeric_pair_limits_unchanged=True,optimality_proven=status==cp_model.OPTIMAL)
if status in [cp_model.FEASIBLE,cp_model.OPTIMAL]:
 r['bounds_mm']=[s.value(v)*unit for v in [xmin,ymin,xmax,ymax]];r['size_mm']=[s.value(xmax-xmin)*unit,s.value(ymax-ymin)*unit]
 for ref,(gx,gy,rot,part) in variables.items():r['positions'].append(dict(ref=ref,x_mm=s.value(gx)*.01,y_mm=s.value(gy)*.01,angle=90*s.value(rot),side=part['side']))
args.problem.with_name(args.name+'.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
