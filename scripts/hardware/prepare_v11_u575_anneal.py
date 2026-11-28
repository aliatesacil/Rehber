#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Complete248 geometry seed/export, with every old/new hard rule retained."""
from pathlib import Path
import copy,hashlib,json,math
from ortools.sat.python import cp_model
from edge_placement_constraints import allowed_origins,limits,edge_audit
from ground_fixed_union_solver import solve_subset
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from placement_neighborhood import face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-full-seed';O.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-placement/full248-power-pattern-problem.json';hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json'
d=read(mf);es={e['ref']:e for e in d['entries']};refs=list(es);ids={r:i for i,r in enumerate(refs)};assert len(refs)==176
poses={q['ref']:q for q in read(hf)['placements'] if q['ref'] in es};poses.update({q['ref']:q for q in read(sf)['solution'] if q['ref'] in es})
for i,ref in enumerate(sorted(set(es)-set(poses))):poses[ref]=dict(ref=ref,option=0,x=27000+2500*(i%4),y=3000+2500*(i//4))
domains={r:[allowed_origins(d,e,o) for o in e['options']] for r,e in es.items()}
def fixed_project(ref,pose):
 e=es[ref];m=cp_model.CpModel();x=m.new_int_var(2000,45000,'x');y=m.new_int_var(2000,39000,'y');op=m.new_int_var(0,len(e['options'])-1,'o')
 lv=[m.new_int_var(2000,45000,'l'),m.new_int_var(2000,39000,'t'),m.new_int_var(2000,45000,'r'),m.new_int_var(2000,39000,'b')]
 rows=[(i,*v) for i,cs in enumerate(domains[ref]) for v in cs];assert rows,ref
 m.add_allowed_assignments([op,*lv],rows);m.add(x>=lv[0]);m.add(y>=lv[1]);m.add(x<=lv[2]);m.add(y<=lv[3])
 for i,opt in enumerate(e['options']):
  sel=m.new_bool_var('sel'+str(i));m.add(op==i).only_enforce_if(sel);m.add(op!=i).only_enforce_if(sel.Not());a,b,c=limits(d,opt)['diagonals'];m.add(x-y<=a).only_enforce_if(sel);m.add(x+y<=b).only_enforce_if(sel);m.add(y-x<=c).only_enforce_if(sel)
 dx=m.new_int_var(0,50000,'dx');dy=m.new_int_var(0,50000,'dy');m.add_abs_equality(dx,x-pose['x']);m.add_abs_equality(dy,y-pose['y']);change=m.new_bool_var('change');m.add(op==pose['option']).only_enforce_if(change.Not());m.add(op!=pose['option']).only_enforce_if(change);m.minimize(dx+dy+100000*change)
 solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=2;solver.parameters.num_search_workers=1;st=solver.solve(m);assert st in [cp_model.OPTIMAL,cp_model.FEASIBLE],(ref,solver.status_name(st))
 return dict(ref=ref,x=solver.value(x),y=solver.value(y),option=solver.value(op))
changes=[]
for ref in refs:
 old=copy.deepcopy(poses[ref]);poses[ref]=fixed_project(ref,old)
 if poses[ref]!=old:changes.append(dict(before=old,after=poses[ref]))
def violations(p):
 def point(key):
  v=d['functional_points'][key]
  if 'fixed_um' in v:return *v['fixed_um'],face_code(v['side'])
  q=p[v['entry']];o=v['options'][q['option']];return q['x']+o['offset_um'][0],q['y']+o['offset_um'][1],face_code(o['side'])
 out=[]
 for rule in d['functional_pairs']:
  a,z=point(rule['from']),point(rule['to']);dist=abs(a[0]-z[0])+abs(a[1]-z[1])
  if dist>rule['max_L1_um']-2 or (rule.get('same_face',True) and a[2]!=z[2]):out.append(dict(kind='pair',refs=[d['functional_points'][rule[k]].get('entry') for k in ['from','to']],rule=rule,distance=dist))
 for rule in d['functional_gaps']:
  a,z=[p[r] for r in rule['entries']];ao,zo=[es[v['ref']]['options'][v['option']] for v in [a,z]];gap=max(z['x']-a['x']-ao['w'],a['x']-z['x']-zo['w'],z['y']-a['y']-ao['h'],a['y']-z['y']-zo['h'])
  if gap<rule['min_um']:out.append(dict(kind='gap',refs=rule['entries'],rule=rule,actual=gap))
 return out
# Only repair invalid connected rule components, leaving other hint positions.
bad=violations(poses);repairs=[]
while bad:
 group=set(x for x in bad[0]['refs'] if x)
 while True:
  before=set(group)
  for rule in d['functional_pairs']:
   rs={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
   if rs&group:group|=rs
  for rule in d['functional_gaps']:
   if set(rule['entries'])&group:group|=set(rule['entries'])
  if before==group:break
 q=project(d,group);old={r:poses[r] for r in group};sol,rec=solve_subset(q,old,group,seconds=30,workers=4,compact=True,fixed_intervals=True)
 assert sol,(sorted(group),rec['status']);poses.update(sol);repairs.append(dict(refs=sorted(group),status=rec['status'],seconds=rec.get('wall_seconds')));newbad=violations(poses);assert len(newbad)<len(bad),(bad,newbad);bad=newbad
assert len(poses)==176 and not violations(poses)
before_greedy=audit(d,list(poses.values()))
# Reinsert every independent entry, including the native18-part MCU pattern.
# Coupled entries stay in the hard-rule-valid seed; collisions remain soft here.
external=set()
for rule in d['functional_pairs']:
 rs={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
 if len(rs)>1:external|=rs
for rule in d['functional_gaps']:external|=set(rule['entries'])
independent=set(es)-external
def boxes(ref,pose):
 return [dict(ref=v['ref'],side=v['side'],rect=[pose['x']+v['rect'][0],pose['y']+v['rect'][1],pose['x']+v['rect'][2],pose['y']+v['rect'][3]]) for v in es[ref]['options'][pose['option']]['members']+es[ref]['options'][pose['option']]['shadows']]
occupied=[v for ref in external for v in boxes(ref,poses[ref])];greedy=[]
def option_valid(ref,i):
 for rule in d['functional_pairs']:
  a,z=[d['functional_points'][rule[k]] for k in ['from','to']]
  if a.get('entry')!=ref or z.get('entry')!=ref:continue
  a,z=a['options'][i],z['options'][i]
  if sum(abs(x-y) for x,y in zip(a['offset_um'],z['offset_um']))>rule['max_L1_um']-2:return False
  if rule.get('same_face',True) and face_code(a['side'])!=face_code(z['side']):return False
 return True
def candidates(ref,local):
 for i,opt in enumerate(es[ref]['options']):
  if not option_valid(ref,i):continue
  z=limits(d,opt);d1,d2,d3=z['diagonals']
  for l,t,r,b in allowed_origins(local,es[ref],opt):
   # Intersect exact diagonal halfplanes with each rectangle at candidate Xs.
   lo=max(l,t-d3);hi=min(r,d1+b,d2-t)
   if lo>hi:continue
   for x in set([lo,hi,(lo+hi)//2, min(hi,max(lo,poses[ref]['x']))]):
    top=max(t,x-d1);bot=min(b,d2-x,d3+x)
    if top>bot:continue
    for y in set([top,bot,min(bot,max(top,poses[ref]['y']))]):yield dict(ref=ref,option=i,x=x,y=y)
def collision_cost(ref,pose):
 cost=0
 for a in boxes(ref,pose):
  for b in occupied:
   if a['side']!=b['side']:continue
   x,z=a['rect'],b['rect'];dx=min(x[2],z[2])-max(x[0],z[0]);dy=min(x[3],z[3])-max(x[1],z[1])
   if dx>0 and dy>0:cost+=.25+dx*dy/1e6+min(dx,dy)/20000
 return cost
for ref in sorted(independent,key=lambda r:-min(sum((z['rect'][2]-z['rect'][0])*(z['rect'][3]-z['rect'][1]) for z in o['members']+o['shadows']) for o in es[r]['options'])):
 local=dict(d,fixed=d['fixed']+occupied);choices=list(candidates(ref,local));fallback=not choices
 if not choices:choices=list(candidates(ref,d))
 assert choices,ref
 def rank(q):return (collision_cost(ref,q),q['y'],q['x'],q['option'])
 pose=min(choices,key=rank);cost=collision_cost(ref,pose);poses[ref]=pose;occupied+=boxes(ref,pose);greedy.append(dict(pose,overlap_fallback=fallback,incremental_collision_score=cost))
assert not violations(poses)
ea=edge_audit(d,list(poses.values()));assert not ea['violations']
ar=audit(d,list(poses.values()))
def rotate_rect(v,w,h,turn):
 a,b,c,z=v
 for _ in range(turn):a,b,c,z,w,h=b,w-c,z,w-a,h,w
 return [a,b,c,z]
def rotmaps(e,i):
 o=e['options'][i];out=[]
 for turn in [1,2,3]:
  w,h=(o['h'],o['w']) if turn%2 else (o['w'],o['h']);target=sorted((v['ref'],v['side'],*rotate_rect(v['rect'],o['w'],o['h'],turn)) for v in o['members']+o['shadows']);match=[]
  for j,z in enumerate(e['options']):
   if (z['w'],z['h'],z['side'])!=(w,h,o['side']):continue
   if target!=sorted((v['ref'],v['side'],*v['rect']) for v in z['members']+z['shadows']):continue
   good=True
   for p in d['functional_points'].values():
    if p.get('entry')!=e['ref']:continue
    a,b=p['options'][i],p['options'][j];x,y=a['offset_um'];ww,hh=o['w'],o['h']
    for _ in range(turn):x,y,ww,hh=y,ww-x,hh,ww
    if [x,y]!=b['offset_um'] or face_code(a['side'])!=face_code(b['side']):good=False
   if good:match.append(j)
  out.append(match[0] if match else -1)
 return out
out=[str(len(refs))]
for ref,e in es.items():
 out.append(str(len(e['options'])))
 for i,o in enumerate(e['options']):
  rs=o['members']+o['shadows'];cs=domains[ref][i];out.append(' '.join(map(str,[len(rs),len(cs),o['w'],o['h'],*rotmaps(e,i),*limits(d,o)['diagonals']])))
  out.extend(' '.join(map(str,[int(v['side']=='B'),*v['rect']])) for v in rs);out.extend(' '.join(map(str,v)) for v in cs)
 q=poses[ref];out.append(f"{q['option']} {q['x']} {q['y']}")
names=list(d['functional_points']);out.append(str(len(names)))
for p in d['functional_points'].values():
 if 'fixed_um' in p:out.extend(['-1 1',' '.join(map(str,[*p['fixed_um'],face_code(p['side'])]))])
 else:
  assert len(p['options'])==len(es[p['entry']]['options']);out.append(f"{ids[p['entry']]} {len(p['options'])}");out.extend(' '.join(map(str,[*v['offset_um'],face_code(v['side'])])) for v in p['options'])
out.append(str(len(d['functional_pairs'])))
for q in d['functional_pairs']:out.append(f"{names.index(q['from'])} {names.index(q['to'])} {q['max_L1_um']-2} {int(q.get('same_face',True))}")
out.append(str(len(d['functional_gaps'])))
for q in d['functional_gaps']:out.append(' '.join(map(str,[*[ids[r] for r in q['entries']],q['min_um']])))
(O/'all248-input.txt').write_text('\n'.join(out)+'\n')
(O/'all248-seed.json').write_text(json.dumps(dict(status='INVALID_OVERLAP_HINT' if ar['violations'] else 'MODEL_GEOMETRY_FEASIBLE',total_product_parts=248,entries=176,placements=list(poses.values()),full_audit=ar,edge_audit=ea,fixed_projection_changes=changes,functional_repairs=repairs,
 all_fixed_edge_proximity_gap_rules_checked=True,before_greedy_collision_count=len(before_greedy['violations']),before_greedy_score=before_greedy['score'],independent_entries_reinserted=len(independent),greedy_reinsertion=greedy,full_fit_proven=False,applied=False,goal_complete=False),indent=2)+'\n')
inputs=[Path(__file__),R/'scripts/common/anneal_v11_u575_full.cpp',R/'scripts/common/anneal_v11_full.cpp',mf,hf,sf,*[R/'scripts'/_script_path(n) for n in ['ground_fixed_union_solver.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py','edge_placement_constraints.py','placement_origins.py']],O/'all248-input.txt']
(O/'input-check.json').write_text(json.dumps(dict(status='ALL248_HARD_RULE_VALID_SEED_EXPORTED',entries=176,total_parts=248,movable_members=246,functional_pairs=len(d['functional_pairs']),electrical_gaps=len(d['functional_gaps']),initial_collision_count=len(ar['violations']),initial_collision_score=ar['score'],all_fixed_edge_proximity_gap_rules_retained=True,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in inputs}),indent=2)+'\n');print('All248 seed:',len(ar['violations']),'overlaps, score',ar['score'],'hard geometry/proximity/gaps valid.')
