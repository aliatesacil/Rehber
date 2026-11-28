#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent mandatory-part, fixed-option, geometry and objective checks."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-soft-packing'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'stm32u575-neighbor-release/full248-vdd11-problem.json';hf=B/'stm32u575-radio-flex/best-full-hint.json';f=O/'fixed-options-check.json'
m=read(mf);parent=read(hf);d=read(f);assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
for rel,h in d['source_sha256'].items():assert sha(R/rel)==h,rel
assert d['entries']==193 and d['free_origins']==193 and d['frozen_origins']==0 and d['total_product_parts']==248
assert d['native_options_fixed']=={q['ref']:q['option'] for q in parent['placements']}
assert d['initial_collision_objective']==25 and d['functional_pairs_retained']==66 and d['electrical_gaps_retained']==7 and d['hard_nonoverlap_pairs_retained']==3
assert not d['applied'] and not d['full_fit_proven'] and d['unrestricted_model_infeasibility_not_implied']
if 'placements' in d:
 a=audit(m,d['placements']);e=edge_audit(m,d['placements']);assert not e['violations']
 assert all(q['option']==d['native_options_fixed'][q['ref']] for q in d['placements'])
 assert len(a['violations'])==d['independent_collisions']==round(d['objective'])
 assert math.isclose(a['score'],d['independent_collision_score'],abs_tol=1e-7)
 assert d['objective_bound']<=d['objective'] and d['independent_collisions']<=25
 assert d['acceptance']==('MODEL_GEOMETRY_FEASIBLE' if not a['violations'] else 'INVALID_OVERLAP_HINT')
 hint=dict(status=d['acceptance'],total_product_parts=248,entries=193,movable_members=246,placements=d['placements'],independent_collision_score=a['score'],independent_collisions=len(a['violations']),full_audit=a,edge_audit=e,
  selection='Lowest collision count within fixed native options, not lowest collision area/score. Retained parent has a separate score.',parent_collisions=25,parent_score=parent['independent_collision_score'],
  full_fit_proven=False,applied=False,physical_test=False,production_ready=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),mf,hf,f]})
else:
 hint=dict(parent);hint['source_sha256']={str(p.relative_to(R)):sha(p) for p in [Path(__file__),mf,hf,f]}
(O/'best-full-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('Independent full248:',hint['independent_collisions'],'overlaps, score',hint['independent_collision_score'],'parent score',parent['independent_collision_score'],'not applied.')
