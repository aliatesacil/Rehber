#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary subgroup placement diagnosis under immutable88checkedposes."""
from pathlib import Path
import hashlib,json
from capacity_placement_solver import solve_subset
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity';(O/'clusters').mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'nrf9151-compact-complete/ground-group-problem.json';sf=B/'nrf9151-compact-complete/reports/micro-six-part-extension.json';hf=B/'nrf9151-edge-placement/fixture2mm/initial-hint.json'
m=read(mf);held={x['ref']:x for x in read(sf)['solution']};hint={x['ref']:x for x in read(hf)['placements']};hint.update(held)
left={e['ref'] for e in m['entries'] if e['mandatory'] and e['ref'] not in held}
radio={r for r in left if r.startswith('U9') or r.startswith('C9') or r=='Q901'}
adjacency={r:set() for r in radio}
for pair in m['functional_pairs']:
 a=m['functional_points'][pair['from']].get('entry');b=m['functional_points'][pair['to']].get('entry')
 if a in radio and b in radio:adjacency[a].add(b);adjacency[b].add(a)
groups={};pending=set(radio)
while pending:
 connected=set();todo=[min(pending)]
 while todo:
  r=todo.pop()
  if r in connected:continue
  connected.add(r);todo.extend(adjacency[r]-connected)
 pending-=connected;groups['radio-'+min(connected)]=connected
left=radio
assert set.union(*groups.values())==left
inputs=[Path(__file__),mf,sf,hf]+[R/'scripts'/_script_path(n) for n in ['capacity_placement_solver.py','placement_area_constraints.py','placement_fixed_union.py','placement_geometry_symmetry.py','placement_symmetry.py','placement_intervals.py','placement_origins.py','edge_placement_constraints.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py','audit_whole_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in inputs};summary=[]
for label,free in groups.items():
 refs=set(held)|free;q=project(m,refs);poses={r:hint[r] for r in refs}
 sol,d=solve_subset(q,poses,free,seconds=15,workers=2,symmetry=True,compact=True,fixed_intervals=True)
 d.update(problem=q,subset=True,all238product_parts_required=True,full_fit_proven=False,physical_test=False,source_sha256=hashes,
  scope='Necessary diagnostic subgroup plus all88checkedposes only. Missing other product parts are not a final alternative. ConditionalINFEASIBLE excludes extension ofthese exact88poses; FEASIBLE does not prove full238fit.')
 if sol:
  d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
 (O/'clusters'/(label+'.json')).write_text(json.dumps(d,indent=2)+'\n')
 summary.append(dict(group=label,status=d['status'],entries=len(free),wall_seconds=d.get('wall_seconds')));print(summary[-1],flush=True)
(O/'cluster-check.json').write_text(json.dumps(dict(status='NECESSARY_GROUP_DIAGNOSIS',groups=summary,full_fit_proven=False,source_sha256=hashes),indent=2)+'\n')
