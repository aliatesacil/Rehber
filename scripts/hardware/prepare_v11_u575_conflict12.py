#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export complete197-entry best hint, retaining all252parts and hard rules."""
from pathlib import Path
import hashlib,json,math
from edge_placement_constraints import allowed_origins,limits,edge_audit
from nrf_placement_audit import audit
from placement_neighborhood import face_code
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-conflict12';O.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-usb-vbus/full252-problem.json';hf=B/'stm32u575-resume252/selected-full-hint.json'
d=read(mf);h=read(hf);es={e['ref']:e for e in d['entries']};refs=list(es);ids={r:i for i,r in enumerate(refs)}
poses={q['ref']:q for q in h['placements']};assert set(poses)==set(es) and len(es)==197
ar=audit(d,list(poses.values()));ea=edge_audit(d,list(poses.values()));assert not ea['violations']
assert math.isclose(ar['score'],h['independent_collision_score'],abs_tol=1e-7) and len(ar['violations'])==h['independent_collisions']==12
assert sum(len(e['options'][0]['members']) for e in d['entries'])+2==252
domains={r:[allowed_origins(d,e,o) for o in e['options']] for r,e in es.items()}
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

(O/'all252-input.txt').write_text('\n'.join(out)+'\n')
inputs=[Path(__file__),R/'scripts/common/anneal_v11_u575_conflict12.cpp',mf,hf,R/'scripts/common/nrf_placement_audit.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/placement_origins.py',O/'all252-input.txt']
(O/'input-check.json').write_text(json.dumps(dict(status='ALL252_HARD_RULE_VALID_SEED_EXPORTED',entries=197,total_parts=252,movable_members=250,functional_pairs=len(d['functional_pairs']),electrical_gaps=len(d['functional_gaps']),hard_nonoverlap_pairs=len(d['hard_nonoverlap_pairs']),initial_collision_count=len(ar['violations']),initial_collision_score=ar['score'],all_fixed_edge_proximity_gap_rules_retained=True,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in inputs}),indent=2)+'\n')
print('All252 seed:',len(ar['violations']),'overlaps,score',ar['score'],'all hard rules retained.')
