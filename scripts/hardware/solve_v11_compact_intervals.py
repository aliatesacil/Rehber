#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full mandatory PCB search with exact per-body option-selected intervals."""
from pathlib import Path
import argparse,hashlib,json,time
from placement_neighborhood import solve_subset
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];BASE=R/'hardware/v10/research/bias-consolidation'
O=R/'hardware/v10/research/compact-interval-placement';O.mkdir(exist_ok=True)
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=float,default=180);ap.add_argument('--fixed-intervals',action='store_true');args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[BASE/'problem.json',BASE/'seed.json',BASE/'rehber-pico1.kicad_pcb',Path(__file__)]+[R/'scripts'/_script_path(n) for n in ['placement_neighborhood.py','placement_intervals.py','placement_fixed_union.py','placement_origins.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(p.relative_to(R)):sha(p) for p in inputs}
d=json.loads((BASE/'problem.json').read_text());h=json.loads((BASE/'seed.json').read_text())
assert h['problem_sha256']==sha(BASE/'problem.json')
poses={p['ref']:p for p in h['placements']};assert len(poses)==len(d['entries'])==179
assert sum(not e['mandatory'] for e in d['entries'])==124
seed=audit(d,list(poses.values()));start=time.monotonic()
result,record=solve_subset(d,poses,set(poses),seconds=args.seconds,symmetry=True,compact=True,fixed_intervals=args.fixed_intervals)
assert all(sha(R/p)==v for p,v in hashes.items()),'Source changed during search'
record.update(scope='All179required entries,124independent RC. Exact variable rectangle slots preserve every member and opposite-face shadow; no board mutation.',
 elapsed_including_build_seconds=time.monotonic()-start,seed_overlaps=len(seed['violations']),functional_pairs=len(seed['functional_pairs']),hard_pairs=len(d['hard_nonoverlap_pairs']),
 full_fit_proven=False,applied=False,physical_test=False,source_sha256=hashes)
if result:
 check=audit(d,list(result.values()));assert not check['violations']
 record['solution']=dict(check,placements=list(result.values()),unplaced=[],essential_only=False)
(O/('with-fixed-union.json' if args.fixed_intervals else 'all-required.json')).write_text(json.dumps(record,indent=2)+'\n')
print(record['status'],record['interval_rectangles'],'interval rectangles (including fixed reservations);',record['wall_seconds'],'seconds; all179entries retained.')
