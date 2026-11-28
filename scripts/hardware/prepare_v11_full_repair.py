#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact-repair neighbourhood: free every conflicting entry and its functional peers."""
from pathlib import Path
import json,hashlib
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/aligned-controls/whole-board-cp'
p=O/'problem.json';d=json.loads(p.read_text());s=O/'full-repaired.json';h=json.loads(s.read_text());assert h['problem_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
assert len(h['placements'])==len(d['entries'])==183 and not h['unplaced'];check_functional_solution(d,h)
free={r for v in h['violations'] for r in v['entries']}
while True:
 before=set(free)
 for rule in d['functional_pairs']:
  refs={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
  if free&refs:free|=refs
 if free==before:break
anchors=[v for v in h['placements'] if v['ref'] not in free]
result={'scope':'All required entries remain; nonconflicting entries anchored for this restricted repair only. INFEASIBLE would not prove global infeasibility.','problem_sha256':h['problem_sha256'],'placements':anchors,'free_refs':sorted(free),'required_entries':183,'required_independent_RCs':128,'source_sha256':{str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [p,s,Path(__file__)]}}
(O/'full-repair-anchors.json').write_text(json.dumps(result,indent=2)+'\n')
print(len(free),'free;',len(anchors),'anchored; all183entries still required')
