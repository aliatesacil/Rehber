import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze this qualified-as-software/nominal-as-CAD stage; preserve prior evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-spec-correction';M=R/'mechanical/v16-servo-spec';F=B/'stm32u575-servo333';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-nrf-pocket/validation.json');names=parent['prior_manifest_names']+['servo-nrf-pocket'];prior={}
for name in names:
 for n,h in read(B/name/'validation.json')['source_sha256'].items():assert n not in prior or prior[n]==h,n;prior[n]=h
for n,h in prior.items():assert sha(R/n)==h,n
proofs=[O/'independent-check.json',M/'reports/servo-height-geometry.json',M/'preview/check.json',F/'target-build-check.json',F/'read-test-check.json',F/'native-check.json']
for proof in proofs:
 p=read(proof)
 for n,h in {**p['source_sha256'],**p.get('artifacts',{})}.items():assert sha(R/n)==h,n
assert not read(M/'preview/check.json')['visual_review_pending']
n=read(F/'native-check.json');t=read(F/'read-test-check.json');g=read(M/'reports/servo-height-geometry.json')
assert n['flash_binary_bytes']==117404 and sum(q['scenarios']for q in t['tests'])==2374 and g['empty_check_count']==67
assert read(O/'review-status.json')['all_current_handles_terminal']
scripts=['build_v16_u575_servo333.py','test_v16_u575_servo333.py','check_v16_u575_servo333_native.py','build_v16_servo_height_geometry.py','check_v16_servo_height.py','render_v16_servo_height.py','validate_v16_servo_spec.py','package_v16_servo_spec.py','check_v16_servo_spec_package.py']
files={f for folder in [O,M,F,R/'firmware/stm32u575/RehberU575Servo333',R/'release/firmware/stm32u575-servo333']for f in folder.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
files|={R/'scripts'/_script_path(s) for s in scripts}|{B/name/'validation.json' for name in names}|{f for f in (R/'tests/stm32u575').glob('u575_servo333*')}
d=dict(status='SERVO333_SOFTWARE_AND_NOMINAL_6P5MM_SERVO_HEIGHT_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_mm=[47,41,9.85],battery_servo_camera_inside_closed_body=True,battery_catalog_capacity_mAh=270,conservative_servo_screen_height_mm=6.5,manufacturer_guaranteed_max_height_unknown=True,macro_empty_checks=67,retained_macro_envelopes=12,one_connected_polymer_case=True,nominal_gap_mm=.18,conditional_unqualified_tolerance_gap_mm=.061,development_mass_budget_g=57.2,actual_total_mass_g=None,flash_binary_bytes=117404,test_scenarios=2374,ASan_UBSan=True,hardware_effects_mocked=True,real_lid_hardware_cpp_host_executed_with_mock_HAL=True,carrier_333Hz_profile_supported=True,default_motion_or_capture_enabled=False,pulse_endpoints_not_inferred_from_manufacturer_picture=True,sole_READ_haptic_consumer_cancellation_semantics_preserved=True,full310_native_electrical_candidate_unchanged=True,full310_placement_routing_height_and_upperFPC_incomplete=True,lowerboard_necessary_area_deficit_mm2=161.32844,constant_friction_only_passive_hold_rejected_under_project_6g_case=True,servo_drive_passive_hold_actual_linkage_guard_clutch_FPC_bond_RF_durability_or_pinch_force_qualified=False,Android_Nordic_OCR_audio_consumer_bound=False,physical_test=False,manufacturing_ready=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
assert not (O/'validation.json').exists();(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n')
print(len(prior),'prior hashes preserved;',len(files),'files frozen. CADnominal/softwaremocked;goal incomplete.',flush=True)
