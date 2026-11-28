#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze separate DTQ candidate and native power cells without full-fit claims."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-joint-layout'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-ground-capacity/validation.json');names=old['prior_manifest_names']+['nrf9151-ground-capacity'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(str(f),rel);inputs.add(R/rel)
n=read(O/'dtq-integration-check.json');assert (n['parts'],n['connected_pin_nets'],n['ERC'],n['DRC'],n['unconnected'])==(238,769,0,286,499)
assert n['preserved_other_parts']==237 and n['preserved_checked_poses']==88 and n['still_staged_parts']==150
m=read(O/'dtq-model-check.json');assert m['other_model_data_equivalent'] and len(m['options'])==8
assert math.isclose(m['conditional_local_reserve_difference_mm2'],2.3175)
p=read(O/'dtq-bypass/native-check.json');assert p['status']=='TWO_NATIVE_DTQ_POWER_GRAPHS_AND_NEGATIVE_RULE_PROBES_PASS'
assert len(p['boards'])==2 and all(x['DRC']==0 and x['unconnected']==0 and sum(v['actual_pad_paths'] for v in x['power_pad_paths'])==8 for x in p['boards'])
assert all(len(x['native_supply_proximity'])==2 and all(v['native_L1_mm']<=1.498 for v in x['native_supply_proximity']) for x in p['boards'])
assert len(p['probes'])==3 and all(x['rejected'] for x in p['probes'])
assert p['internal_lead_clearance_mm']==.1 and p['all_other_track_clearance_mm']==.2 and p['hole_clearance_mm']==.25
r={f.stem:read(f) for f in (O/'reports').glob('*.json')}
assert r['mandatory-all-free']['status']=='UNKNOWN' and len(r['mandatory-all-free']['free_refs'])==88 and not r['mandatory-all-free']['frozen_refs']
assert r['mandatory-local-patterns']['status']=='UNKNOWN' and len(r['mandatory-local-patterns']['translation_only_local_patterns'])==12
assert r['dtq-mandatory-hold88']['status']=='INFEASIBLE' and len(r['dtq-mandatory-hold88']['frozen_refs'])==52
assert r['dtq-full-all-free']['status']=='UNKNOWN' and len(r['dtq-full-all-free']['free_refs'])==183 and r['dtq-full-all-free']['physical_members']==236
assert all(not x['full_fit_proven'] and not x['applied'] for x in r.values())
g=read(O/'dtq-electrical-gates.json');assert not g['output_load_condition_qualified'] and not g['selected_for_production']
assert math.isclose(g['R917_worst_pull_current_ua'],18.88888888888889) and math.isclose(g['remaining_load_budget_ua'],81.11111111111111)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_joint_layout_package.py'}|{B/n/'validation.json' for n in names}
v=dict(status='CONDITIONAL_DTQ238_769_AND_TWO_NATIVE_POWER_CELLS_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,full_parts=238,full_pin_nets=769,full_ERC=0,full_DRC=286,full_unconnected=499,checked_placed_parts=88,still_staged_parts=150,
 preserved_other_parts=237,preserved_original_238_770_candidate=True,DTQ_native_options_checked=8,conditional_local_courtyard_difference_mm2=2.3175,
 local_three_part_power_boards=2,local_DRC=0,local_unconnected=0,native_power_pad_paths_per_cell=8,local_microvias_per_cell=5,negative_probes_rejected=3,
 two_internal_lead_clearance_mm=.1,other_track_clearance_mm=.2,hole_clearance_mm=.25,full_model_escape_reservations_applied=False,
 complete238search='UNKNOWN180s',held88_extension='INFEASIBLE',mandatory88allfree='UNKNOWN180s',localpattern_branch='UNKNOWN120s',
 previous_native_ESP32_firmware_preserved=True,firmware_changed=False,full_fit_proven=False,selected_for_production=False,fabricator_accepted=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print('DTQ238/769, two native power cells/negative probes PASS;',len(prior),'prior hashes preserved;',len(files),'new evidence files; fullfit/goal incomplete.')
