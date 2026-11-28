#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze conditional-placement diagnosis while preserving preceding evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-compact-complete/validation.json');names=old['prior_manifest_names']+['nrf9151-compact-complete'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():
  assert sha(R/rel)==h,(str(f),rel);inputs.add(R/rel)
 if read(f).get('status') in ['OPTIMAL','FEASIBLE'] and 'solution' in read(f):
  d=read(f);assert not d['audit']['violations'] and not d['edge_audit']['violations'],f
  assert not d.get('full_fit_proven',False),f
reports={f.stem:read(f) for f in (O/'reports').glob('*.json')}
for name in ['mandatory-hold88','full-hold88','basic-mandatory-hold88']:
 d=reports[name];assert d['status']=='INFEASIBLE' and len(d['frozen_refs'])==52
 assert not d['full_fit_proven'] and not d['applied']
assert reports['full-hold88']['entries']==183 and reports['full-hold88']['physical_members']==236
basic=reports['basic-mandatory-hold88'];assert basic['solver_parameters']['workers']==1
assert not basic['occupied_area_constraints'] and not basic['symmetry_classes']
assert all(not basic['solver_parameters'][k] for k in ['use_timetabling_in_no_overlap_2d','use_energetic_reasoning_in_no_overlap_2d','use_area_energetic_reasoning_in_no_overlap_2d'])
assert reports['union-full-all183free']['status']=='UNKNOWN'
assert len(reports['union-full-all183free']['free_refs'])==183 and not reports['union-full-all183free']['frozen_refs']
assert reports['fixed-union-mandatory-release26']['status']=='UNKNOWN'
u=read(O/'union-check.json');assert u['status']=='EXACT_UNION_ENCODING_PASS' and u['exhaustive_small_shapes']==512 and u['model_options']==1174
assert all(x['same_covered_area_by_boundary_cell'] for x in u['options'])
f=read(O/'fixed-union-check.json');assert len(f['cases'])==6 and all(x['exact_union_equal'] for x in f['cases'])
g=read(O/'group-check.json');c=read(O/'cluster-check.json');assert len(c['groups'])==8 and all(x['status']=='OPTIMAL' for x in c['groups'])
a=read(O/'area-check.json');assert all(x['status']=='OPTIMAL' for x in a['results'])
t=read(O/'dtq-reference/reference-check.json');assert t['numbered_copper_pads']==6 and t['separate_mask_shapes']==6 and t['separate_paste_shapes']==6
assert t['DRC_violations']==0 and t['unconnected']==1 and not t['selected_in_BOM'] and not t['full_board_changed'] and not t['firmware_changed']
assert not t['exact_blue_copper_reconstruction'] and t['copper_derived_from_mask_minimum_allowance_mm']==.05 and t['internal_copper_pad_clearance_rule_mm']==.1
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_ground_capacity_package.py'}|{B/n/'validation.json' for n in names}
v=dict(status='HELD_88_EXTENSION_INFEASIBLE_AND_EXACT_UNION_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,conditional_held88_infeasibility_replayed=True,
 unrestricted_full_search='UNKNOWN240s',mandatory_release26='UNKNOWN90s',original_model_reservations_unchanged=True,
 exact_union_model_options=1174,exact_union_small_shapes=512,exact_fixed_union_cases=6,
 native_subset_parts=88,native_subset_DRC=0,native_subset_unconnected=220,full_parts=238,full_pin_nets=770,full_ERC=0,full_DRC=286,full_unconnected=499,checked_placed_parts=88,still_staged_parts=150,
 isolated_DTQ_reference_DRC=0,isolated_DTQ_reference_unconnected=1,DTQ_selected_in_BOM=False,firmware_changed=False,
 previous_native_ESP32_firmware_preserved=True,full_fit_proven=False,production_ready=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
print('Conditional diagnosis/union/DTQ reference PASS;',len(prior),'prior hashes preserved;',len(files),'new evidence files; goal incomplete.')
