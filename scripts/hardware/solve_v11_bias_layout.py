#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bounded placement attempt for the explicitly reduced 237-part circuit."""
from pathlib import Path
import argparse,hashlib,json,time
from placement_neighborhood import solve_subset
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bias-consolidation'
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=float,default=50);args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((O/'problem.json').read_text());h=json.loads((O/'seed.json').read_text())
assert h['problem_sha256']==sha(O/'problem.json')
assert len(d['entries'])==179 and sum(not e['mandatory'] for e in d['entries'])==124
start=time.monotonic()
result,record=solve_subset(d,{p['ref']:p for p in h['placements']},{e['ref'] for e in d['entries']},args.seconds)
record.update(scope='All179remainingentries mandatory;124independentRC retained. Four removed resistors have explicit circuit replacements, not optional solver omissions.',
    elapsed_including_build_seconds=time.monotonic()-start,full_fit_proven=False,applied=False,
    source_sha256={str(p.relative_to(R)):sha(p) for p in [O/'problem.json',O/'seed.json',O/'manifest.json',Path(__file__),R/'scripts/common/placement_neighborhood.py',R/'scripts/common/audit_whole_placement.py']})
if result:
    poses=list(result.values());check=audit(d,poses);assert not check['violations']
    record['solution']=dict(check,placements=poses,unplaced=[],essential_only=False)
(O/'all-required-cp.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['status'], 'All179entries required. No native board placements changed.')
