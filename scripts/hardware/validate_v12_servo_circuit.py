#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-camera-circuit'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
parent=read(B/'servo-camera-inside/validation.json');names=parent['prior_manifest_names']+['servo-camera-inside'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'candidate-check.json');t=read(O/'guard-test.json');s=read(O/'circuit-spec.json');review=read(O/'review-status.json')
assert c['parts']==310 and c['added_parts']==58 and c['MCU_new_pins']==12 and c['pin_nets_checked']==1006
assert c['ERC']==0 and c['DRC']==307 and c['connectivity_graph_unrouted_edges']==783
assert c['previous_252_physical_pads_assigned_nets_tracks_edges_checked_after_reload'] and c['front_servo_footprint_keepout_enforced']
assert c['TPS63802_all_ten_lands_checked'] and c['TPS3431_ground_land_checked']
assert not c['physical_test'] and not c['firmware_bound'] and not c['placement_valid']
assert t['logical_guard_cases']==46 and t['assertions']==1727 and t['actual_exported_netlist_used'] and t['chip_behavior_modeled']
assert t['ARM_pin_contract_object_compiled'] and not t['physical_behavior_measured'] and not t['CPU_hardware_driver_integrated']
assert review['mass_budget_g']==56 and not review['goal_achieved'] and review['blocker_streak']==0
for proof in [t,read(O/'sources/download.json')]:
 for rel,h in proof.get('source_sha256',{}).items():assert sha(R/rel)==h,rel
 for entry in proof.get('files',[]):assert sha(R/entry['file'])==entry['sha256'],entry['file']
files={f for f in O.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']and f.suffix!='.kicad_prl'}
files|={R/n for n in t['source_sha256']}
files|={R/'scripts'/_script_path(n) for n in ['fetch_v12_servo_datasheets.py','build_v12_servo_circuit.py','check_v12_servo_circuit.py','localize_v12_servo_libraries.py','test_v12_servo_guard.py','validate_v12_servo_circuit.py','package_v12_servo_circuit.py','check_v12_servo_circuit_package.py']}
files|={B/name/'validation.json'for name in names}
d=dict(status='NATIVE_310_PART_SERVO_SUPPORT_AND_GUARD_MODEL_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),closed_body_target_mm=[47,41,9.85],servo_inside_main_body_nominal_study_preserved=True,parts=310,added_parts=58,MCU_new_pins=12,pin_nets_checked=1006,ERC=0,DRC=307,DRC_report_unconnected_items=499,connectivity_graph_unrouted_edges=783,previous_252_parts_pads_assigned_nets_tracks_edges_preserved=True,front_servo_footprint_keepout_enforced=True,guard_model_scenarios=46,guard_model_assertions=1727,chip_effects_modeled=True,ARM_pin_object_compiled=True,STM32_servo_hardware_driver_integrated=False,servo_PWM_calibrated=False,full_310_placement_valid=False,inductor_lead_stencil_qualified=False,physical_pinch_durability_test=False,actual_mass_g=None,mass_budget_g=56,prior_portable_motion_scenarios_source_preserved_not_retested=132,prior_camera_firmware_flash_bytes=103228,guard_camera_application_bound=False,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new servo circuit evidence files frozen.',flush=True)
