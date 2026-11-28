#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze camera component evidence while preserving every previous stage."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-camera-control'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(B/'stm32u575-camera-dma/validation.json');names=p['prior_manifest_names']+['stm32u575-camera-dma'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'control-native-check.json');c=read(B/'stm32u575-camera-dma/core-test-check.json');a=read(O/'control-register-check.json');t=read(O/'control-test-check.json')
assert len(a['SDK_constants'])==26 and a['native_12_camera_pin_proof_retained'] and a['expected_sensor_ID']==0x3660 and t['source_scenarios']==88 and '1331 assertions' in t['output']
assert n['flash_binary_bytes']==98180 and n['camera_NOLOAD_SRAM3_bytes']==524288
assert n['finite_DMA_nodes']==16 and n['node_bytes']==36 and n['ELF_HEX_BIN_equal'] and n['camera_DMA_IRQ_vectors_bound']
assert '666' in c['output'] and '12 capture' in c['output'] and c['ASan'] and c['UBSan']
assert not n['capture_armed_by_default'] and not n['camera_application_integrated'] and not n['physical_test']
files={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json'}
for f in O.glob('*.json'):
 if f.name=='validation.json':continue
 proof=read(f)
 if not isinstance(proof,dict):continue
 for rel,h in proof.get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={Path(__file__),R/'scripts/release/package_v11_u575_camera_control.py',R/'scripts/release/check_v11_u575_camera_control_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='ARM_CAMERA_CONTROL_COMPONENT_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,flash_binary_bytes=98180,initialized_data_bytes=2064,constructor_table_bytes=8,zeroed_SRAM1_BSS_bytes=10104,camera_NOLOAD_SRAM3_bytes=524288,DMA_nodes=16,DMA_node_bytes=36,heap_stack_reserved_bytes=4096,control_scenarios=88,control_assertions=1331,prior_core_checks=666,capture_state_fault_cases=12,SDK_control_constants=26,prior_DMA_SDK_constants=19,prior_DMA_SDK_ABI_fields=3,camera_pin_net_bindings=12,hardware_effects_mocked=True,structural_JPEG_only=True,camera_clock_active_by_default=False,capture_armed_by_default=False,sensor_configuration_ported=False,camera_power_ported=False,camera_application_integrated=False,physical_test=False,flashed=False,USB_private_test_VID_PID='1209:0001',product_distributable=False,hardware_parts=252,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,hardware_changed=False,full252_hint_collisions=13,hint_applied=False,complete_STM32_application=False,full_fit_proven=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'camera component evidence files frozen;full product incomplete.')
