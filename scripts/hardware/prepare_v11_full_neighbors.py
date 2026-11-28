#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Broaden an infeasible restricted full-BOM repair to adjacent reservation owners."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/aligned-controls/whole-board-cp'
d=json.loads((O/'problem.json').read_text());h=json.loads((O/'full-repaired.json').read_text());a=json.loads((O/'full-repair-anchors.json').read_text());cp=json.loads((O/'full-repair-cp.json').read_text());assert cp['status']=='INFEASIBLE'
assert cp['problem_sha256']==h['problem_sha256']==a['problem_sha256'];assert cp['anchor_sha256']==hashlib.sha256((O/'full-repair-anchors.json').read_bytes()).hexdigest()
es={e['ref']:e for e in d['entries']};poses={v['ref']:v for v in h['placements']};free=set(a['free_refs'])
def boxes(ref):
 v=poses[ref];o=es[ref]['options'][v['option']]
 return [(r['side'],[r['rect'][0]+v['x'],r['rect'][1]+v['y'],r['rect'][2]+v['x'],r['rect'][3]+v['y']]) for r in o['members']+o['shadows']]
more={ref for ref in poses if ref not in free and any(s1==s2 and max(b[0]-c[2],c[0]-b[2],b[1]-c[3],c[1]-b[3])<=100 for s1,b in boxes(ref) for other in free for s2,c in boxes(other))}
free|=more
while True:
 before=set(free)
 for rule in d['functional_pairs']:
  refs={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
  if free&refs:free|=refs
 if free==before:break
out={'scope':'Second restricted repair after first INFEASIBLE; release all neighbours within100um of a conflicting reservation plus functional peers. No geometry margin reduced.','problem_sha256':h['problem_sha256'],'placements':[v for v in h['placements'] if v['ref'] not in free],'free_refs':sorted(free),'required_entries':183,'required_independent_RCs':128,'neighbor_threshold_um':100,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'problem.json',O/'full-repaired.json',O/'full-repair-anchors.json',O/'full-repair-cp.json',Path(__file__)]}}
(O/'full-neighbor-anchors.json').write_text(json.dumps(out,indent=2)+'\n');print(len(free),'free;',len(out['placements']),'anchored; geometry unchanged')
