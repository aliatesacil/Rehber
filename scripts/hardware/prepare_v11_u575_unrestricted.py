#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Release18 rigid power-cell members, preserve all248 parts and exact rules."""
from pathlib import Path
import copy,hashlib,json,math
from ortools.sat.python import cp_model
from edge_placement_constraints import allowed_origins,limits,edge_audit
from nrf_placement_audit import audit
from placement_neighborhood import face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-unrestricted';O.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-placement/full248-problem.json';rf=B/'stm32u575-placement/full248-power-pattern-problem.json';hf=B/'stm32u575-full-seed/best-full-hint.json'
d=read(mf);rigid=read(rf);h=read(hf);es={e['ref']:e for e in d['entries']};refs=list(es);ids={r:i for i,r in enumerate(refs)};assert len(refs)==193
poses={q['ref']:copy.deepcopy(q) for q in h['placements'] if q['ref']!='U201'}
main=next(q for q in h['placements'] if q['ref']=='U201');ro=next(e for e in rigid['entries'] if e['ref']=='U201')['options'][main['option']]
expansion=[];angle_repairs=[]
for v in ro['members']:
 ref=v['ref'];e=es[ref];match=[]
 for i,o in enumerate(e['options']):
  assert len(o['members'])==1 and not o['shadows'],ref
  z=o['members'][0];angle=abs((v['absolute_angle']-z['absolute_angle']+180)%360-180)
  if z['side']==v['side']:match.append((angle,i))
 _,i=min(match);o=e['options'][i];z=o['members'][0]
 q=dict(ref=ref,option=i,x=main['x']+v['rect'][0],y=main['y']+v['rect'][1]);poses[ref]=q
 if min(match)[0]:angle_repairs.append(ref)
 else:
  assert [v['rect'][2]-v['rect'][0],v['rect'][3]-v['rect'][1]]==[o['w'],o['h']],ref
  for key,p in d['functional_points'].items():
   if p.get('entry')!=ref:continue
   a=p['options'][i];b=rigid['functional_points'][key]['options'][main['option']]
   assert face_code(a['side'])==face_code(b['side'])
   assert [q['x']+a['offset_um'][0],q['y']+a['offset_um'][1]]==[main['x']+b['offset_um'][0],main['y']+b['offset_um'][1]],key
 expansion.append(dict(ref=ref,source_rigid_member=v,initial_pose=copy.deepcopy(q)))
assert angle_repairs==['C211'],angle_repairs
# Rigid native mirrored pose has F-90 NRST cap, absent from the parent's
# deliberately restricted four poses. Re-project only this cap onto an
# existing legal option and exact L1 diamonds; no options or rules are added.
ref='C211';e=es[ref];before=copy.deepcopy(poses[ref]);cm=cp_model.CpModel();x=cm.new_int_var(2000,45000,'x');y=cm.new_int_var(2000,39000,'y');op=cm.new_int_var(0,len(e['options'])-1,'o')
domains={r:[allowed_origins(d,ee,o) for o in ee['options']] for r,ee in es.items()}
vs=[cm.new_int_var(2000,45000,'l'),cm.new_int_var(2000,39000,'t'),cm.new_int_var(2000,45000,'r'),cm.new_int_var(2000,39000,'b')]
cm.add_allowed_assignments([op,*vs],[(i,*c) for i,cs in enumerate(domains[ref]) for c in cs]);cm.add(x>=vs[0]);cm.add(y>=vs[1]);cm.add(x<=vs[2]);cm.add(y<=vs[3])
for i,o in enumerate(e['options']):
 sel=cm.new_bool_var('sel'+str(i));cm.add(op==i).only_enforce_if(sel);cm.add(op!=i).only_enforce_if(sel.Not());aa,bb,cc=limits(d,o)['diagonals'];cm.add(x-y<=aa).only_enforce_if(sel);cm.add(x+y<=bb).only_enforce_if(sel);cm.add(y-x<=cc).only_enforce_if(sel)
 for rule in d['functional_pairs']:
  a,z=[d['functional_points'][rule[k]] for k in ['from','to']]
  if ref not in [a.get('entry'),z.get('entry')]:continue
  own,other=(a,z) if a.get('entry')==ref else (z,a);pp=poses[other['entry']];oo=other['options'][pp['option']];own=own['options'][i]
  if rule.get('same_face',True) and face_code(own['side'])!=face_code(oo['side']):cm.add(sel==0);continue
  tx=pp['x']+oo['offset_um'][0]-own['offset_um'][0];ty=pp['y']+oo['offset_um'][1]-own['offset_um'][1];lim=rule['max_L1_um']-2
  for sx,sy in [(1,1),(1,-1),(-1,1),(-1,-1)]:cm.add(sx*(x-tx)+sy*(y-ty)<=lim).only_enforce_if(sel)
dx=cm.new_int_var(0,50000,'dx');dy=cm.new_int_var(0,50000,'dy');cm.add_abs_equality(dx,x-before['x']);cm.add_abs_equality(dy,y-before['y']);cm.minimize(dx+dy)
sv=cp_model.CpSolver();sv.parameters.max_time_in_seconds=5;sv.parameters.num_search_workers=1;st=sv.solve(cm);assert st in [cp_model.OPTIMAL,cp_model.FEASIBLE],sv.status_name(st)
poses[ref]=dict(ref=ref,option=sv.value(op),x=sv.value(x),y=sv.value(y))
a=audit(d,list(poses.values()));ea=edge_audit(d,list(poses.values()));assert not ea['violations']
assert len(poses)==193 and sum(len(e['options'][0]['members']) for e in d['entries'])+2==248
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

out.append(str(len(d['hard_nonoverlap_pairs'])))
for aa,bb in d['hard_nonoverlap_pairs']:out.append(f'{ids[aa]} {ids[bb]}')
(O/'all248-input.txt').write_text('\n'.join(out)+'\n')
inputs=[Path(__file__),R/'scripts/common/anneal_v11_u575_unrestricted.cpp',mf,rf,hf,*[R/'scripts'/_script_path(n) for n in ['nrf_placement_audit.py','audit_whole_placement.py','functional_placement.py','edge_placement_constraints.py','placement_origins.py']],O/'all248-input.txt']
record=dict(status='INVALID_OVERLAP_HINT',total_product_parts=248,entries=193,movable_members=246,placements=[poses[r] for r in refs],full_audit=a,edge_audit=ea,expanded_members=expansion,reset_angle_repair=dict(before=before,after=poses['C211']),no_added_options_or_relaxed_rules=True,all_fixed_edge_proximity_gap_rules_checked=True,full_fit_proven=False,applied=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
(O/'expanded-seed.json').write_text(json.dumps(record,indent=2)+'\n')
print('Full248 unrestricted seed:',len(a['violations']),'overlaps,score',a['score'],'all193 entries, hard rules retained.')
