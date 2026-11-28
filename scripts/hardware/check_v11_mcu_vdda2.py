#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Only two own proximity targets differ; do not silently weaken other rules."""
from pathlib import Path
import json,hashlib,copy
from functional_placement import check_functional_solution
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research/mcu-bypass-placement';OUT=ROOT/'hardware/v10/research/mcu-bypass-vdda2'
a=json.loads((BASE/'whole-board-cp/problem.json').read_text());b=json.loads((OUT/'whole-board-cp/problem.json').read_text())
for key in ['entries','fixed','exclusions','functional_points','functional_gaps']:assert a[key]==b[key],key
expected=copy.deepcopy(a['functional_pairs']);changed=[]
for r in expected:
 if r['to'] in ['C204:1','C205:1']:changed.append(r['to']);r['max_L1_um']=2000
assert len(changed)==2 and b['functional_pairs']==expected
for rel,sha in b['source_sha256'].items():assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==sha,rel
p=BASE/'whole-board-cp/clock-vdda2-problem.json';c=json.loads(p.read_text());r=json.loads((p.parent/'solution-clock-vdda2-fixed.json').read_text());assert r['problem_sha256']==hashlib.sha256(p.read_bytes()).hexdigest();check_functional_solution(c,r)
assert len(c['entries'])==12 and len(r['placements'])==12 and len(c['functional_pairs'])==14
report=dict(scope='Only C204/C205 project limits change1.5->2mm; native geometry retained; no manufacturer approval implied',changed_pair_targets=changed,all_other_pairs_options_fixed_obstacles_and_gaps_unchanged=True,full_problem_mandatory_entries=sum(e['mandatory'] for e in b['entries']),full_problem_pairs=len(b['functional_pairs']),isolated_clock_and_supply_entries=12,isolated_clock_and_supply_pairs=14,source_hashes_match=True,problem_sha256=hashlib.sha256((OUT/'whole-board-cp/problem.json').read_bytes()).hexdigest(),full_fit_proven=False,physical_test=False)
(OUT/'model-check.json').write_text(json.dumps(report,indent=2)+'\n');print('Two target changes only;64mandatory16pairs;12part14paircluster PASS')
