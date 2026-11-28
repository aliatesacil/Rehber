#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-lid-control';F=R/'firmware/stm32u575/RehberU575LidControl';D=R/'release/firmware/stm32u575-lid-control';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-camera-circuit/validation.json');names=parent['prior_manifest_names']+['servo-camera-circuit'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'native-check.json');t=read(O/'lid-test-check.json');b=read(O/'target-build-check.json')
for proof in [n,t,b]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
assert n['flash_binary_bytes']==b['binary_bytes']==112108 and n['initialized_data_bytes']==2064 and n['constructor_table_bytes']==8 and n['zeroed_BSS_bytes']==10616
assert n['ELF_HEX_BIN_equal'] and n['GPIO_pin_net_bindings']==51 and n['hardware_NRST_not_GPIO'] and n['shared_single_I2C1_ADC1']
assert n['motion_disabled_without_explicit_profile'] and n['heartbeat_not_in_interrupt'] and not n['actual_camera_capture_gate_bound'] and not n['physical_test'] and not n['flashed']
assert read(O/'review-status.json')['all_current_build_test_check_handles_terminal']
files={p for folder in [O,F,D,R/'tests/stubs/u575_lid_stubs']for p in folder.rglob('*')if p.is_file()and p.name not in ['validation.json','package-check.json']}
files|={R/n for n in t['source_sha256']}
files|={R/'scripts'/_script_path(name) for name in ['build_v12_u575_lid_control.py','test_v12_u575_lid_control.py','check_v12_u575_lid_native.py','validate_v12_u575_lid_control.py','package_v12_u575_lid_control.py','check_v12_u575_lid_control_package.py']}
files|={B/name/'validation.json'for name in names}
d=dict(status='ARM_LID_CONTROL_FOREGROUND_COMPONENT_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),closed_body_target_mm=[47,41,9.85],mass_budget_g=56,flash_binary_bytes=112108,initialized_data_bytes=2064,constructor_table_bytes=8,zeroed_BSS_bytes=10616,camera_NOLOAD_bytes=524288,DMA_descriptor_bytes=576,native_pin_roles=51,hardware_NRST_not_GPIO=True,ELF_HEX_BIN_equal=True,lid_GPIO_TIM3_Hall_ADC_driver_linked=True,single_existing_I2C1_ADC1_owner=True,foreground_heartbeat_only=True,default_motion_off=True,explicit_qualification_profile_required=True,boot_sensor_parking_linked=True,ready_timeout_s=30,tests=t['tests'],ASan=True,UBSan=True,physical_effects_mocked=True,real_camera_owner_effects_mocked=True,Android_lid_controls_bound=False,actual_capture_pose_gate_bound=False,actual_PWM_ADC_Hall_rails_measured=False,physical_guard_clutch_hinge_FPC_durability_proven=False,flashed=False,prior_native_parts=310,prior_native_ERC=0,prior_native_DRC=307,prior_graph_unrouted_edges=783,full_fit=False,mass_measured_g=None,runtime_measured_h=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p)for p in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new STM32 lid-control files frozen.',flush=True)
