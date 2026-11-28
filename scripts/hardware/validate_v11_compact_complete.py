#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze native-ground advancement while verifying every preceding evidence hash."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
old=read(B/'nrf9151-compact-io-target/validation.json');names=old['prior_manifest_names']+['nrf9151-compact-io-target'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(str(f),rel)
n=read(O/'native-check.json');assert n['status']=='NATIVE_GROUND_CONNECTIVITY_AND_238_PIN_EQUALITY_PASS'
assert [x['parts'] for x in n['boards']]==[88,238]
assert all(x['actual_connected_GND_cluster_items']==57 and len(x['native_GND_pad_paths'])==16 for x in n['boards'])
assert n['boards'][1]['ERC']==0 and n['boards'][1]['actual_numbered_copper_pad_nets']==770
i=read(O/'integration-check.json');assert i['boards'][0]['DRC_violations']==0 and i['boards'][0]['unconnected']==220
assert i['boards'][1]['DRC_violations']==286 and i['boards'][1]['unconnected']==499
assert i['boards'][1]['remaining_parts_staged']==150
rules=read(O/'ground-microvias/rules-check.json');assert rules['ten_invalid_probes_rejected']
assert all(x['product_rule_compatibility'] for x in rules['probes'] if x['probe']=='product_rules')
d=read(O/'ground-model-delta.json');assert len(d['changes'])==16 and d['other_model_data_byte_equivalent']
assert all(not x for x in d['domains']['original_through'].values()) and all(d['domains']['conditional_micro'].values())
report=read(O/'reports/micro-six-part-extension.json');assert report['status'] in ['FEASIBLE','OPTIMAL'] and report['subset']
assert not report['audit']['violations'] and not report['edge_audit']['violations']
assert all(read(O/'reports'/f)['status']=='UNKNOWN' for f in ['micro-extend-all.json','micro-all-release-power-radio.json'])
files=[f for f in O.rglob('*') if f.is_file() and f.suffix not in ['.kicad_prl','.pyc'] and f.name!='validation.json']
scripts=['solve_v11_compact_complete.py','diagnose_v11_compact_domains.py','compact_assumption_solver.py',
 'diagnose_v11_compact_hold_core.py','diagnose_v11_compact_geometry_core.py','compact_grid_solver.py','solve_v11_compact_grid.py',
 'build_v11_compact_ground_microvias.py','derive_v11_compact_ground_model.py','solve_v11_compact_ground.py',
 'probe_v11_compact_ground_rules.py','integrate_v11_compact_ground.py','check_v11_compact_ground_native.py',
 'check_v11_compact_complete_package.py']
files+=[R/'scripts'/_script_path(f) for f in scripts]+[Path(__file__)]+[B/name/'validation.json' for name in names]
v=dict(status='NATIVE_88_GROUND_ADVANCEMENT_VALIDATED',prior_manifest_names=names,
 prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 native_subset_parts=88,native_subset_DRC=0,native_subset_unconnected=220,
 full_parts=238,full_pin_nets=770,full_ERC=0,full_DRC=286,full_unconnected=499,
 checked_placed_parts=88,still_staged_parts=150,new_ground_microvias=6,new_surface_tracks=14,new_inner_ground_tracks=4,
 native_shared_ground_pad_paths=16,native_ground_cluster_items=57,
 complete238search='UNKNOWN60s/120s',four_local_cells_DRC=0,negative_probes=10,
 previous_native_ESP32_firmware_preserved=True,full_fit_proven=False,production_ready=False,
 fabricator_accepted=False,stackup_qualified=False,current_thermal_qualified=False,physical_test=False,
 measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n')
print('Native88/238 PASS;',len(prior),'prior hashes preserved;',len(v['source_sha256']),'new evidence files; goal remains incomplete.')
