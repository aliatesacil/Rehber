#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""One bounded all-required search after a real package substitution."""
from pathlib import Path
import argparse,hashlib,json,time
from placement_neighborhood import solve_subset
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/resistor-array-candidate'
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=float,default=120);args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[O/'problem.json',O/'seed.json',O/'rehber-pico1.kicad_pcb',Path(__file__)]+[R/'scripts'/_script_path(n) for n in ['placement_neighborhood.py','placement_intervals.py','placement_fixed_union.py','placement_origins.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(p.relative_to(R)):sha(p) for p in inputs}
problem=json.loads((O/'problem.json').read_text());seed=json.loads((O/'seed.json').read_text())
assert seed['problem_sha256']==sha(O/'problem.json')
poses={p['ref']:p for p in seed['placements']};assert len(poses)==len(problem['entries'])==173
before=audit(problem,list(poses.values()));start=time.monotonic()
result,record=solve_subset(problem,poses,set(poses),seconds=args.seconds,symmetry=True,compact=True,fixed_intervals=True)
assert all(sha(R/p)==v for p,v in hashes.items())
record.update(scope='All173entries required, including2arrays;231physical packages. No omitted independent RC.',
 elapsed_including_build_seconds=time.monotonic()-start,seed_overlaps=len(before['violations']),
 functional_pairs=len(before['functional_pairs']),hard_pairs=len(problem['hard_nonoverlap_pairs']),
 full_fit_proven=False,applied=False,physical_test=False,source_sha256=hashes)
if result:
    check=audit(problem,list(result.values()));assert not check['violations']
    record['solution']=dict(check,placements=list(result.values()),unplaced=[],essential_only=False)
(O/'all-required.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['status'],record['interval_rectangles'],'rectangles;',record['wall_seconds'],'seconds;173required entries.')
