#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Remove only six opposite-surface through-via boxes backed by native microvia proof."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
from whole_placement_solver import rectangles
from edge_placement_constraints import allowed_origins
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
src=B/'nrf9151-compact-io-escape/group-problem.json';m=read(src);q=copy.deepcopy(m)
check=O/'ground-microvias/native-check.json';n=read(check);assert n['status']=='FOUR_NATIVE_GROUND_CELLS_PASS'
for f,h in n['source_sha256'].items():assert sha(R/f)==h,f
changes=[]
for e in q['entries']:
 if e['ref'] not in ('U501','U708'):continue
 kind='motor' if e['ref']=='U501' else 'sccb';anchor='5' if kind=='motor' else 'B1'
 for i,o in enumerate(e['options']):
  b=p.LoadBoard(str(O/f'ground-microvias/{kind}-front/{kind}-ground-front.kicad_pcb'))
  center=p.VECTOR2I(p.FromMM(20),p.FromMM(20));angle=o['rotation']*90
  for t in [*b.GetFootprints(),*b.GetTracks()]:
   if o['side']=='B':t.Flip(center,False)
   t.Rotate(center,p.EDA_ANGLE(angle,p.DEGREES_T))
  a=next(a for f in b.GetFootprints() if f.GetReference()==e['ref'] for a in f.Pads() if a.GetNumber()==anchor)
  modelpad=next(a for a in o['edge_copper_rects'] if a['ref']==e['ref'] and a['number']==anchor)
  l,t,r,d=modelpad['rect'];dx=(l+r)/2-a.GetPosition().x/1000;dy=(t+d)/2-a.GetPosition().y/1000
  centers=sorted((round(v.GetPosition().x/1000+dx),round(v.GetPosition().y/1000+dy)) for v in b.GetTracks() if isinstance(v,p.PCB_VIA))
  removed=[s for s in o['shadows'] if s['ref'].startswith(e['ref']+'_VIA_')]
  assert len(removed)==3 and all(s['side']!=o['side'] for s in removed)
  assert all(s['rect'][2]-s['rect'][0]==804 and s['rect'][3]-s['rect'][1]==804 for s in removed)
  expected=sorted(((s['rect'][0]+s['rect'][2])//2,(s['rect'][1]+s['rect'][3])//2) for s in removed)
  assert centers==expected,(e['ref'],i,centers,expected)
  o['shadows']=[s for s in o['shadows'] if s not in removed]
  changes.append(dict(ref=e['ref'],option=i,face=o['side'],removed_opposite_face_boxes=removed,
                      native_transformed_centers_um=centers,all_surface_courtyards_routing_corridors_retained=True))
assert len(q['entries'])==183 and sum(len(e['options'][0]['members']) for e in q['entries'])==236
# Prove this is the entire delta, including untouched functional constraints.
restored=copy.deepcopy(q)
for c in changes:
 old=next(e for e in m['entries'] if e['ref']==c['ref'])['options'][c['option']]
 new=next(e for e in restored['entries'] if e['ref']==c['ref'])['options'][c['option']]
 new['shadows']=copy.deepcopy(old['shadows'])
assert restored==m
(O/'ground-group-problem.json').write_text(json.dumps(q,indent=2)+'\n')
seedfile=B/'nrf9151-compact-io-escape/reports/extend.json';seed={x['ref']:x for x in read(seedfile)['solution']}
blocked={}
for model,label in [(m,'original_through'),(q,'conditional_micro')]:
 held=dict(model);held['fixed']=model['fixed']+rectangles(model,seed)
 blocked[label]={}
 for e in model['entries']:
  if e['ref'] in ('U501','U708'):
   blocked[label][e['ref']]=[dict(option=i,cell=list(c)) for i,o in enumerate(e['options']) for c in allowed_origins(held,e,o)]
sources=[Path(__file__),src,check,seedfile,R/'scripts/common/whole_placement_solver.py',R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/placement_origins.py']
sources+=list((O/'ground-microvias').glob('*/*.kicad_pcb'))
report=dict(status='NATIVE_BACKED_MODEL_DELTA',changes=changes,domains=blocked,
 entries=183,physical_members=236,fixed_physical_parts=2,
 only_opposite_surface_ground_via_reservations_removed=True,other_model_data_byte_equivalent=True,
 body_target_mm=[47,41,9.85],full_fit_proven=False,physical_test=False,
 scope='Each of16face/rotation options matches actual transformed GND via centers. Original same-face member/corridor/edge-pad boxes and all other entries/fixed camera/battery/speaker/electrical constraints are identical. Only three through-via opposite-face boxes per U501/U708 replaced by proven adjacent-layer microvias; inner-plane routing remains required in full board.',
 source_sha256={str(f.relative_to(R)):sha(f) for f in sources})
(O/'ground-model-delta.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native-backed16option delta;', {k:{r:len(v) for r,v in d.items()} for k,d in blocked.items()})
