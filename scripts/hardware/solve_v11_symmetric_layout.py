#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""All-required PCB placement with corrected face encoding and RC symmetry."""
from pathlib import Path
import argparse,hashlib,json,time
from placement_neighborhood import solve_subset
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];BASE=R/'hardware/v10/research/bias-consolidation'
O=R/'hardware/v10/research/face-corrected-placement';O.mkdir(exist_ok=True)
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=float,default=120);args=ap.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((BASE/'problem.json').read_text());h=json.loads((BASE/'seed.json').read_text())
assert h['problem_sha256']==sha(BASE/'problem.json')
poses={p['ref']:p for p in h['placements']}
assert len(d['entries'])==179 and sum(not e['mandatory'] for e in d['entries'])==124
seedcheck=audit(d,list(poses.values()))
start=time.monotonic()
result,record=solve_subset(d,poses,set(poses),seconds=args.seconds,symmetry=True)
record.update(scope='All179entries required,124independentRC retained. Correct numeric/text face handling and exact independent-RC label symmetry. No native board mutation.',
 elapsed_including_build_seconds=time.monotonic()-start,previous_seed_overlaps=len(seedcheck['violations']),
 electrical_pairs=len(seedcheck['functional_pairs']),hard_pairs=len(d['hard_nonoverlap_pairs']),
 full_fit_proven=False,applied=False,physical_test=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in [BASE/'problem.json',BASE/'seed.json',BASE/'rehber-pico1.kicad_pcb',Path(__file__),R/'scripts/common/placement_neighborhood.py',R/'scripts/common/placement_symmetry.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/functional_placement.py']})
if result:
 check=audit(d,list(result.values()));assert not check['violations']
 record['solution']=dict(check,placements=list(result.values()),unplaced=[],essential_only=False)
(O/'all-required.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['status'],len(record['symmetry_classes']),'symmetry classes;',record['wall_seconds'],'seconds; all179entries required.')
