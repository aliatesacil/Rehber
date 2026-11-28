#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze real ARM baseline, preserving all historical hardware/software evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-route-persistence';F=R/'firmware/stm32u575/RehberU575Persistent';D=R/'release/firmware/stm32u575-route-persistence'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-navigation/validation.json');names=p['prior_manifest_names']+['stm32u575-navigation'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'persistence-native-check.json');sdk=read(B/'stm32u575-firmware-baseline/sdk-source-check.json');build=read(O/'target-build-check.json');pins=read(B/'stm32u575-navigation/pin-binding-check.json')
assert n['machine']=='EM_ARM' and n['hard_float'] and n['flash_binary_bytes']==78296 and n['ELF_HEX_BIN_flash_bytes_equal']
assert n['initialized_data_bytes']==1816 and n['zeroed_BSS_bytes']==4848 and n['linker_heap_stack_reserve_bytes']==4096
assert n['transport_source_scenarios']==56 and n['navigation_integration_scenarios']==25 and n['motor_source_scenarios']==35 and n['SDK_motor_constants_matched']==23 and n['heap_boundary_checks']==38 and n['bounded_heap_bytes']==1024 and n['functional_pin_nets_matched']==39 and n['ordinary_GPIO_bindings']==38
assert build['regulator']=='internal LDO/VOS1' and build['requested_clock_Hz']==160000000
assert len(pins['pins'])==39 and pins['hardware_NRST_not_GPIO'] and sdk['restore_script_refs_pinned']
assert {q['label']:q['commit'] for q in sdk['sources']}=={'device':'624374fa1e21ca195d6f2102ac0caaa50d0ea4c8','hal':'5d0d8923382e4df0a5b593ecbbc19d2c08b29fb9','cube':'ed6c4b1e964bc617e96c98c78c1040ecb700604f'}
assert n['journal_source_scenarios']==8672 and n['flash_hardware_source_scenarios']==36 and n['SDK_flash_constants_matched']==13
assert n['route_persistence'] and n['reserved_flash_pages']==[126,127] and not n['USB_route_upload']
assert not n['flashed'] and not n['complete_firmware'] and not n['physical_test'] and not n['full_fit_proven']
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 d=read(f)
 for rel,h in d.get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
 for rel,h in d.get('artifacts',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
files=inputs|{f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={f for f in F.rglob('*') if f.is_file()}|{f for f in D.rglob('*') if f.is_file()}
files|={Path(__file__),R/'scripts/common/package_v11_u575_persistence.py',R/'scripts/firmware/check_v11_u575_persistence_package.py'}|{B/n/'validation.json' for n in names}
v=dict(status='NATIVE_STM32U575_PERSISTENT_ROUTE_AND_SOURCE_TESTS_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 full_parts=248,full_pin_nets=799,full_ERC=0,full_DRC=262,full_unconnected=499,hardware_unchanged=True,ARM_startup_baseline=True,ARM_modem_GNSS_host=True,ARM_route_haptics=True,complete_STM32_application=False,default_route_loaded=False,USB_route_upload=False,route_persistence=True,reserved_flash_pages=[126,127],reserved_flash_bank=2,reserved_flash_bytes=16384,physical_flash_power_failure_test=False,physical_pulse_test=False,
 flash_binary_bytes=78296,initialized_data_bytes=1816,zeroed_BSS_bytes=4848,linker_heap_stack_reserve_bytes=4096,functional_pin_nets_matched=39,transport_source_scenarios=56,navigation_integration_scenarios=25,journal_source_scenarios=8672,flash_hardware_source_scenarios=36,SDK_flash_constants_matched=13,motor_source_scenarios=35,SDK_motor_constants_matched=23,heap_boundary_checks=38,bounded_heap_bytes=1024,minimum_stack_reserve_bytes=3072,
 ELF_HEX_BIN_flash_bytes_equal=True,internal_LDO=True,requested_clock_Hz=160000000,clock_physically_measured=False,option_bytes_read_or_changed=False,flashed=False,
 full_fit_proven=False,manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(v,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'files frozen;genuine ARM persistent route target; USB/full app/fit incomplete.')
