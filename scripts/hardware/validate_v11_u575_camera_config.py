#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze register-configuration evidence, preserving every prior product stage."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-camera-config';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'stm32u575-camera-power/validation.json');names=p['prior_manifest_names']+['stm32u575-camera-power'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'config-native-check.json');t=read(O/'config-test-check.json');b=read(O/'target-build-check.json');program=read(O/'program-source-check.json');sources=read(O/'source-download.json')
assert n['flash_binary_bytes']==b['binary_bytes']==103228 and n['camera_NOLOAD_SRAM3_bytes']==524288
assert n['initialized_data_bytes']==2064 and n['zeroed_SRAM1_BSS_bytes']==10288 and n['CXX_constructors_before_main'] and n['ELF_HEX_BIN_equal']
assert n['single_IOX_latch_owner'] and n['sensor_configuration_ported'] and n['manual_configuration_probe_integrated']
assert program['operations']==246 and program['delay_ms']==[100,10,100] and program['masked_RMW_operations']==1 and program['width']==1600 and program['height']==1200
assert sources['commit']==program['commit']=='2bba0d1d57219ddacd18d2c5701927e1884a51d1'
for q in sources['files']:assert sha(R/q['file'])==q['sha256'],q['file']
assert t['executor_scenarios']==557 and t['executor_assertions']==221299 and t['integration_scenarios']==2016 and t['integration_assertions']==98878
assert t['configuration_bus_calls']==264 and t['critical_readback_registers']==20 and t['ASan'] and t['UBSan'] and t['hardware_effects_mocked']
assert len(n['camera_IOX_pin_nets'])==5 and n['GPIO_pin_nets_checked']==40
assert not n['camera_clock_active_by_default'] and not n['capture_armed_by_default'] and not n['camera_application_integrated'] and not n['physical_test']
assert read(O/'pre-release-observations.json')['status']=='ALL_SOURCE_GENERATION_BUILD_TEST_CHECK_HANDLES_TERMINAL'
files={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json'}
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 proof=read(f)
 if not isinstance(proof,dict):continue
 for rel,h in proof.get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
 for rel,h in proof.get('artifacts',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={Path(__file__),R/'scripts/release/package_v11_u575_camera_config.py',R/'scripts/release/check_v11_u575_camera_config_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='ARM_NONBLOCKING_OV3660_JPEG_CONFIGURATION_PROBE_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,flash_binary_bytes=103228,initialized_data_bytes=2064,constructor_table_bytes=8,zeroed_SRAM1_BSS_bytes=10288,camera_NOLOAD_SRAM3_bytes=524288,DMA_nodes=16,DMA_node_bytes=36,heap_stack_reserved_bytes=4096,source_commit=sources['commit'],register_program_operations=246,critical_readback_registers=20,config_executor_scenarios=557,config_executor_assertions=221299,config_integration_scenarios=2016,config_integration_assertions=98878,config_bus_fail_and_drop_positions_each=264,inherited_power_scenarios_reexecuted=1483,new_config_integration_scenarios=533,prior_application_scenarios_source_preserved=27,hardware_effects_mocked=True,single_IOX_latch_owner=True,camera_power_ported=True,sensor_configuration_ported=True,manual_configuration_probe_integrated=True,camera_clock_active_by_default=False,capture_armed_by_default=False,camera_application_integrated=False,actual_JPEG_capture_test=False,nominal_PCLK_Hz=10000000,nominal_SYSCLK_Hz=50000000,actual_pixel_clock_measured=False,physical_test=False,flashed=False,hardware_parts=252,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,hardware_changed=False,selected_collisions=12,selected_score=60.812507,hint_applied=False,USB_private_test_VID_PID='1209:0001',product_distributable=False,complete_STM32_application=False,full_fit_proven=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new configuration files frozen;native103228bytes;actualcapture/fullproduct incomplete.')
