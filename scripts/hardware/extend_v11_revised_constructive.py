#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Constructive revised RF27 placement, checked against the complete subset."""
from pathlib import Path
import hashlib,json
from refine_v11_nrf9151_placement import project,rf_closure
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json')
raw=[
('U901',1,23974,4694),('U907',1,36672,3500),('J701',1,37596,13946),
('M502',0,40000,16000),('SW201',1,18398,34373),('SW202',0,23123,17398),
('C903',2,27904,17398),('C904',0,31358,17398),('FB901',2,34372,17428),
('C901',0,35678,16474),('C902',0,35678,18882),
('C905',3,23000,7560),('C906',3,23000,9054),('C907',0,35678,13809),
('C925',3,35678,3975),('L901',2,37667,2506),
('C923',3,37390,6904),('C924',3,38344,6904),('C927',3,39298,6904),
('R918',2,40302,5591),('J901',0,41796,4000),('D901',3,40492,6545),
('C926',2,42366,9004),('J902',0,37596,8398),('R919',0,36102,9989),
('C928',0,35678,9035),('C929',0,40800,10423)]
placements=[dict(ref=r,option=o,x=x,y=y) for r,o,x,y in raw]
refs={v['ref'] for v in placements}
assert refs==rf_closure(full)|{'J701','SW201','SW202','M502'} and len(refs)==27
p=project(full,refs)
result=audit(p,placements)
assert not result['violations'],result['violations']
files=[Path(__file__),B/'problem.json',B/'spacing-revision.json']+[
    R/'scripts'/_script_path(n) for n in ['refine_v11_nrf9151_placement.py','nrf_placement_audit.py',
    'audit_whole_placement.py','functional_placement.py']]
out=dict(status='FEASIBLE',entries=27,physical_parts=27,omitted_physical_parts=211,
    problem=p,solution=placements,audit=result,source_sha256={str(f.relative_to(R)):sha(f) for f in files},
    method='Constructive placement followed by independent whole-subset geometry and functional-rule audit; no CP-SAT feasibility claim.',
    scope='Explicitly revised spacing candidate RF27 only. Original motor region and all revised-model rules retained. Remaining211 physical parts omitted; no complete-board or physical-fit claim.',
    model_revision='Only documented spacing-candidate revision; no additional geometry or electrical rule changes.',
    full_fit_proven=False,applied=False,physical_test=False,RF_ESD_validated=False)
(O/'revised-radio27-constructive.json').write_text(json.dumps(out,indent=2)+'\n')
print('FEASIBLE revised RF27, independent audit zero overlaps/all functional pairs pass',flush=True)
