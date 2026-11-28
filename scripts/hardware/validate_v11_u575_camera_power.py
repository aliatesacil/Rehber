#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the linked camera power port, preserving every earlier stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-camera-power';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'stm32u575-nrf-ground-reference/validation.json');names=p['prior_manifest_names']+['stm32u575-nrf-ground-reference'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'power-native-check.json');t=read(O/'power-test-check.json');b=read(O/'target-build-check.json')
assert n['flash_binary_bytes']==b['binary_bytes']==99980 and n['camera_NOLOAD_SRAM3_bytes']==524288
assert n['initialized_data_bytes']==2064 and n['zeroed_SRAM1_BSS_bytes']==10184 and n['CXX_constructors_before_main'] and n['ELF_HEX_BIN_equal']
assert n['single_IOX_latch_owner'] and n['camera_lease_blocks_radio_and_service'] and n['camera_power_ported'] and n['manual_bounded_power_identity_probe_integrated']
assert len(n['camera_IOX_pin_nets'])==5 and n['GPIO_pin_nets_checked']==40
assert t['power_probe_scenarios']==1483 and t['power_probe_assertions']==19659 and t['IO_failure_positions']==1465 and t['application_scenarios']==27 and t['application_assertions']==17267
assert t['ASan'] and t['UBSan'] and t['hardware_effects_mocked']
assert not n['camera_clock_active_by_default'] and not n['capture_armed_by_default'] and not n['camera_application_integrated'] and not n['sensor_configuration_ported'] and not n['physical_test']
assert read(O/'pre-release-observations.json')['status']=='ALL_SUCCESSFUL_BUILD_TEST_CHECK_HANDLES_TERMINAL'
files={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json'}
for f in O.glob('*.json'):
 if f.name=='validation.json':continue
 proof=read(f)
 for rel,h in proof.get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
 for rel,h in proof.get('artifacts',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={Path(__file__),R/'scripts/release/package_v11_u575_camera_power.py',R/'scripts/release/check_v11_u575_camera_power_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='ARM_SINGLE_OWNER_CAMERA_POWER_PROBE_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,flash_binary_bytes=99980,initialized_data_bytes=2064,constructor_table_bytes=8,zeroed_SRAM1_BSS_bytes=10184,camera_NOLOAD_SRAM3_bytes=524288,DMA_nodes=16,DMA_node_bytes=36,heap_stack_reserved_bytes=4096,power_scenarios=1483,power_assertions=19659,IO_failure_positions=1465,application_scenarios=27,application_assertions=17267,prior_control_scenarios=88,prior_control_assertions=1331,prior_core_checks=666,SDK_control_constants=26,MCU_pin_net_bindings=40,camera_IOX_pin_net_bindings=5,single_IOX_latch_owner=True,camera_lease_blocks_radio_and_service=True,manual_bounded_power_identity_probe_integrated=True,camera_power_ported=True,camera_clock_active_by_default=False,capture_armed_by_default=False,sensor_configuration_ported=False,camera_application_integrated=False,hardware_effects_mocked=True,rail_voltage_measured=False,physical_test=False,flashed=False,USB_private_test_VID_PID='1209:0001',product_distributable=False,hardware_parts=252,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,hardware_changed=False,selected_collisions=12,selected_score=60.812507,hint_applied=False,complete_STM32_application=False,full_fit_proven=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new power/probe files frozen;native99980bytes;fullproduct incomplete.')
