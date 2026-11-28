#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze all248 fixed-option soft-packing evidence; reject every nonzero layout."""
from pathlib import Path
import hashlib,json,math
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-soft-packing'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-radio-flex/validation.json');names=p['prior_manifest_names']+['stm32u575-radio-flex'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
m=read(B/'stm32u575-neighbor-release/full248-vdd11-problem.json');d=read(O/'fixed-options-check.json');h=read(O/'best-full-hint.json')
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
assert d['free_origins']==193 and d['frozen_origins']==0 and d['total_product_parts']==248
parent=read(B/'stm32u575-radio-flex/best-full-hint.json');assert d['native_options_fixed']=={q['ref']:q['option'] for q in parent['placements']}
a=audit(m,h['placements']);e=edge_audit(m,h['placements']);assert not e['violations']
assert len(a['functional_pairs'])==66 and a['minimum_separations_checked']==7 and a['hard_pairs_pass']
assert len(a['violations'])==h['independent_collisions'] and math.isclose(a['score'],h['independent_collision_score'],abs_tol=1e-7)
assert not h['applied'] and not h['full_fit_proven'] and read(O/'preview-check.json')['overlaps_rendered']==h['independent_collisions']
assert d['initial_collision_objective']==25 and d['unrestricted_model_infeasibility_not_implied']
if 'placements' in d:
 assert d['placements']==h['placements'] and d['objective']==len(a['violations']) and d['objective_bound']<=d['objective']
 assert all(q['option']==d['native_options_fixed'][q['ref']] for q in h['placements'])
 last=26;previous_time=0
 for row in d['progress']:
  assert row['objective']<last and row['wall_seconds']>=previous_time and row['bound']<=row['objective'];last=row['objective'];previous_time=row['wall_seconds']
 assert last==d['objective']
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,hsh in read(f).get('source_sha256',{}).items():assert sha(R/rel)==hsh,(f,rel);inputs.add(R/rel)
files=inputs|{f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/check_v11_u575_soft_packing_package.py'}|{B/n/'validation.json' for n in names}
v=dict(status='FULL248_FIXED_NATIVE_OPTIONS_COLLISION_MINIMIZATION_INDEPENDENTLY_AUDITED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,
 entries=193,movable_members=246,fixed_product_parts=2,free_origins=193,native_options_fixed=True,functional_pairs_checked=66,electrical_gaps_checked=7,hard_nonoverlap_pairs_checked=3,
 solver_status=d['status'],solver_seconds=d['wall_seconds'],objective_count=d.get('objective'),objective_bound=d.get('objective_bound'),parent_collisions=25,parent_score=parent['independent_collision_score'],
 best_hint_collisions=h['independent_collisions'],best_hint_score=h['independent_collision_score'],
 optimization_scope='All193 origin variables free, all248 parts compulsory; same native options fixed to parent. Collision count optimized with nonzero overlap allowed only for rejected research hints; original zero-overlap acceptance retained. Not a complete manufacturing/3D feasibility model or unrestricted infeasibility proof.',
 all248_parts_preserved=True,component_footprints_and_connections_unchanged=True,applied_to_KiCad=False,full_fit_proven=False,new_ARM_firmware=False,
 manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;best',v['best_hint_collisions'],v['best_hint_score'],'goal incomplete.')
