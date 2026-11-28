#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""One bounded CP solve with every required entry movable; no frozen anchors."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from placement_neighborhood import solve_subset
from audit_whole_placement import audit

R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/neighborhood-repair'
P=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/problem.json'
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=float,default=50);args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads(P.read_text());h=json.loads((O/'seed.json').read_text())
assert h['problem_sha256']==sha(P)
original=audit(d,h['placements'])
assert original['entries']==183 and len(original['violations'])==65
assert sum(not e['mandatory'] for e in d['entries'])==128
start=time.monotonic()
result,record=solve_subset(d,{v['ref']:v for v in h['placements']},set(e['ref'] for e in d['entries']),args.seconds)
record.update(scope='All183requiredentries freely movable;128independentRCs retained;original options/fixed geometry/8functionalrules/3hardpairs unchanged',
              elapsed_including_model_build_seconds=time.monotonic()-start,
              problem_sha256=sha(P),full_fit_proven=False,applied=False,
              source_sha256={str(p.relative_to(R)):sha(p) for p in [P,O/'seed.json',Path(__file__),R/'scripts/common/placement_neighborhood.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/placement_origins.py']})
if result:
    placements=list(result.values());checked=audit(d,placements)
    assert not checked['violations'], 'Do not publish a solver result that fails original-model audit'
    record['solution']=dict(checked,placements=placements,unplaced=[],essential_only=False)
(O/'all-required-cp.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['source_sha256','domain_cells','free_refs','frozen_refs','solution','model_stats']},indent=2))
