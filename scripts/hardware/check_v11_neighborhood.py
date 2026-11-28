#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prove frozen entries stayed fixed and original functional problem was kept."""
from pathlib import Path
import argparse,hashlib,json
from functional_placement import check_functional_solution
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/functional-neighborhood'
BASE=ROOT/'hardware/v10/research/clock-gnss-placement'
ap=argparse.ArgumentParser();ap.add_argument('--name',required=True);args=ap.parse_args();assert args.name.replace('-','').isalnum()
folder=OUT/'whole-board-cp';anchor_path=folder/(args.name+'-anchor.json');result_path=folder/('solution-'+args.name+'.json')
a=json.loads(anchor_path.read_text());r=json.loads(result_path.read_text());d=json.loads((folder/'problem.json').read_text())
digest=hashlib.sha256((folder/'problem.json').read_bytes()).hexdigest()
assert digest==hashlib.sha256((BASE/'whole-board-cp/problem.json').read_bytes()).hexdigest()==a['problem_sha256']==r['problem_sha256']
assert r['anchor_sha256']==hashlib.sha256(anchor_path.read_bytes()).hexdigest()
hint_path=folder/(args.name+'-hint.json');h=json.loads(hint_path.read_text())
assert a['hint_source_sha256']==hashlib.sha256(hint_path.read_bytes()).hexdigest()
assert h['problem_sha256']==digest
assert a['original_native_board_sha256']==hashlib.sha256((BASE/'joint-placement/joint-xy-review.kicad_pcb').read_bytes()).hexdigest()
assert r['status'] in ('FEASIBLE','OPTIMAL')
chosen={c['ref']:c for c in r['placements']};es={e['ref']:e for e in d['entries']}
assert len(chosen)==len(r['placements']) and set(chosen)|set(r['unplaced'])==set(es) and not set(chosen)&set(r['unplaced'])
assert len(r['unplaced'])==len(set(r['unplaced']))
old={c['ref']:c for c in h['placements']}
frozen={c['ref']:c for c in a['placements']}
assert len(old)==len(h['placements']) and len(frozen)==len(a['placements'])
assert set(frozen).isdisjoint(a['released_refs'])
assert set(frozen)|set(a['released_refs'])==set(old)
assert all(old[ref]==c for ref,c in frozen.items())
assert a['existing_optional_count']==sum(not es[ref]['mandatory'] for ref in old)
assert all(e['ref'] in chosen for e in d['entries'] if e['mandatory'])
for c in a['placements']:assert chosen[c['ref']]==c,c['ref']
check_functional_solution(d,r)
count=sum(not es[c['ref']]['mandatory'] for c in r['placements'])
assert count>=a['existing_optional_count']
report=dict(scope='Unchanged full problem and frozen coordinates; native geometry must be checked separately',
            neighborhood=args.name,frozen_entries=len(a['placements']),released_entries=len(a['released_refs']),
            before_optional_RCs=a['existing_optional_count'],after_optional_RCs=count,
            gain=count-a['existing_optional_count'],problem_unchanged=True,all_57_mandatory_present=True,
            frozen_coordinates_and_options_unchanged=True,seven_functional_pairs_pass=True,
            solution_sha256=hashlib.sha256(result_path.read_bytes()).hexdigest(),full_fit_proven=False)
(OUT/('neighborhood-'+args.name+'-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
