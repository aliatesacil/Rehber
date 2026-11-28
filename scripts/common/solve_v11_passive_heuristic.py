#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Reproduce the six deterministic passive packing modes on exported geometry."""
from pathlib import Path
import argparse, hashlib, json, time
from passive_packing import cut, pack_pool

ap = argparse.ArgumentParser()
ap.add_argument('problem', type=Path)
ap.add_argument('--output', default='heuristic-result.json')
args = ap.parse_args()
assert Path(args.output).name == args.output
d = json.loads(args.problem.read_text())
base = [(2000, 2000, 45000, 39000)]
for rect in [(2000,2000,23000,31000), (43000,2000,45000,4000),
             (43000,37000,45000,39000), (2000,37000,4000,39000)]:
    base = cut(base, rect)
items = [dict(a, kind='native courtyard') for a in d['items']]
started = time.monotonic()
best = None
for seed in range(6):
    placed, missing = pack_pool(items, base, d['obstacles'], [], seed)
    if best is None or len(placed) > len(best[1]):
        best = seed, placed, missing
seed, placed, missing = best
result = dict(solver='passive_packing.pack_pool six modes', status='FEASIBLE',
    problem_sha256=hashlib.sha256(args.problem.read_bytes()).hexdigest(),
    baseline_count=sum(a.get('baseline') is not None for a in items),
    total_items=len(items), optimality_proven=False, physical_fit_proven=False,
    placed_count=len(placed), applied=False, seed=seed,
    elapsed_seconds=time.monotonic()-started, placements=placed, unplaced=missing)
(args.problem.parent/args.output).write_text(json.dumps(result, indent=2)+'\n')
print(f'{len(placed)} placed; {len(missing)} outside; seed {seed}')
