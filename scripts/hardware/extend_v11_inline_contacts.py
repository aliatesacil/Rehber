#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Additional inline fixture-contact layout, retaining six native pads and 2.5mm pitch."""
from pathlib import Path
import copy,hashlib,json
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-packing-extension';O=B/'inline-candidate';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
old=read(B/'spacing-candidate/problem.json');p=copy.deepcopy(old)
e=next(e for e in p['entries'] if e['ref']=='NRF_DEBUG');old_e=copy.deepcopy(e)
assert len(e['options'])==4
for rotation in range(4):
 o=copy.deepcopy(e['options'][0]);o['rotation']=rotation;o['w'],o['h']=(14054,1554) if rotation%2==0 else (1554,14054)
 for i,m in enumerate(o['members']):
  x=i*2500;a,b,c,d=x,0,x+1554,1554
  rects=[[a,b,c,d],[b,14054-c,d,14054-a],[14054-c,1554-d,14054-a,1554-b],[1554-d,a,1554-b,c]]
  m['rect']=rects[rotation];m['absolute_angle']=rotation*90
 assert len(o['shadows'])==1
 o['shadows'][0]['rect']=[0,0,o['w'],o['h']]
 o['shadows'][0]['kind']='Assumed insulating fixture support under the complete inline contact row; no opposite-face component. Physical fixture not qualified.'
 e['options'].append(o)
assert e['options'][:4]==old_e['options']
assert all(e==next(q for q in old['entries'] if q['ref']==e['ref']) for e in p['entries'] if e['ref']!='NRF_DEBUG')
assert all(p[k]==old[k] for k in p if k!='entries')
assert not any(q.get('entry')=='NRF_DEBUG' for q in p['functional_points'].values())
(O/'problem.json').write_text(json.dumps(p,indent=2)+'\n')
h=read(B/'spacing-candidate/initial-hint.json');h['problem_sha256']=sha(O/'problem.json');(O/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
s=read(B/'reports/revised-radio27-constructive.json');poses={v['ref']:dict(v) for v in s['solution']}
# Shift the small antenna matching region down54um to retain the complete
# opposite-face support under a2.5mm-pitch inline row. No footprint or gap shrunk.
shift={'U907','C925','L901','C923','C924','C927','R918','J901','D901','C926','J902','R919','C928','C929'}
for r in shift:poses[r]['y']+=54
poses['NRF_DEBUG']=dict(ref='NRF_DEBUG',option=4,x=23000,y=2000)
q=project(p,set(poses));a=audit(q,list(poses.values()));assert not a['violations'],a['violations']
files=[Path(__file__),B/'spacing-candidate/problem.json',B/'spacing-candidate/initial-hint.json',B/'reports/revised-radio27-constructive.json',O/'problem.json',O/'initial-hint.json']+[R/'scripts'/_script_path(x) for x in ['refine_v11_nrf9151_placement.py','nrf_placement_audit.py','audit_whole_placement.py','functional_placement.py']]
record=dict(status='FEASIBLE',problem=q,solution=list(poses.values()),audit=a,entries=28,physical_parts=33,omitted_physical_parts=205,method='Constructive inline fixture-contact option plus independent geometry/functional audit. Not CP-SAT.',changed_layout='Six existing1mm test lands, original native courtyards and2.5mm pitch retained; additional inline alternatives, complete opposite-face support retained. Requires an inline fixture; existing3x2 option preserved.',new_native_options_checked=False,physical_fixture_qualified=False,full_fit_proven=False,applied=False,physical_test=False,RF_ESD_validated=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(B/'reports/revised-inline-28.json').write_text(json.dumps(record,indent=2)+'\n')
print('FEASIBLE:28entries/33parts; all23 revised subset proximities retained; inline fixture unqualified.')
