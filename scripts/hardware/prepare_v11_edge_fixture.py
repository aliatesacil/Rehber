#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Additional2mm-pitch fixture option; all six1mm lands/nets and support retained."""
import copy,hashlib,json
from pathlib import Path
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';O=B/'fixture2mm';O.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'problem.json');old=copy.deepcopy(p);e=next(e for e in p['entries'] if e['ref']=='NRF_DEBUG');assert len(e['options'])==8
for rotation in range(4):
 o=copy.deepcopy(e['options'][rotation+4]);o['w'],o['h']=(11554,1554) if rotation%2==0 else (1554,11554)
 for i,m in enumerate(o['members']):
  a,b,c,d=i*2000,0,i*2000+1554,1554
  rr=[[a,b,c,d],[b,11554-c,d,11554-a],[11554-c,1554-d,11554-a,1554-b],[1554-d,a,1554-b,c]][rotation]
  dx,dy=rr[0]-m['rect'][0],rr[1]-m['rect'][1]
  for v in o['edge_copper_rects']:
   if v['ref']==m['ref']:v['rect']=[x+(dx if j%2==0 else dy) for j,x in enumerate(v['rect'])]
  m['rect']=rr
 o['shadows'][0]['rect']=[0,0,o['w'],o['h']];e['options'].append(o)
assert e['options'][:8]==next(e for e in old['entries'] if e['ref']=='NRF_DEBUG')['options']
assert all(e==next(q for q in old['entries'] if q['ref']==e['ref']) for e in p['entries'] if e['ref']!='NRF_DEBUG')
assert all(p[k]==old[k] for k in p if k!='entries')
p['fixture_revision']=dict(old_pitch_mm=2.5,new_additional_pitch_mm=2,pad_diameter_mm=1,full_opposite_face_support_retained=True,physical_fixture_qualified=False,scope='Layout proposal for a custom six-pin manufacturing fixture. No commercial mating connector or supplier acceptance claimed. Existing2.5mm alternatives preserved.')
(O/'problem.json').write_text(json.dumps(p,indent=2)+'\n');h=read(B/'initial-hint.json');h['problem_sha256']=sha(O/'problem.json');(O/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
oldseed=R/'hardware/v10/research/nrf9151-packing-extension/reports/revised-radio27-constructive.json';s=read(oldseed);poses={v['ref']:dict(v) for v in s['solution']}
for ref in ['U901','C903','C904','FB901','C901','C902','C907','C928']:poses[ref]['x']+=325
for ref in ['C905','C906']:poses[ref]['x']+=325
for ref in ['J901','R918','D901','C926']:poses[ref]['x']-=150
poses['C925']=dict(ref='C925',option=2,x=35178,y=3500)
poses['C907']=dict(ref='C907',option=1,x=36003,y=12879)
poses['SW202']['x']+=200
poses['NRF_DEBUG']=dict(ref='NRF_DEBUG',option=8,x=23225,y=2225)
q=project(p,set(poses));a=audit(q,list(poses.values()));assert not a['violations'],a['violations'];ca=edge_audit(q,list(poses.values()));assert not ca['violations'],ca['violations']
files=[Path(__file__),B/'problem.json',O/'problem.json',B/'initial-hint.json',oldseed,R/'scripts/common/edge_placement_constraints.py',R/'scripts/hardware/refine_v11_nrf9151_placement.py',R/'scripts/common/nrf_placement_audit.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/functional_placement.py']
d=dict(status='FEASIBLE',problem=q,solution=list(poses.values()),audit=a,edge_audit=ca,entries=28,physical_parts=33,omitted_physical_parts=205,method='Constructive placement plus independent whole-subset geometry, functional and native-derived conservative copper-edge envelope audit. Not a CP-SAT result.',native_DRC_pass_claimed=False,full_fit_proven=False,physical_test=False,RF_ESD_validated=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(B/'reports/edge-fixture-33.json').write_text(json.dumps(d,indent=2)+'\n');print('FEASIBLE33parts;',ca['pad_envelopes_checked'],'copper-envelope checks; native DRC still required.')
