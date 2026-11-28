#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify native target evidence plus exact tested sources, retain older snapshots."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-io-target'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-compact-io-firmware/validation.json')
names=old['prior_manifest_names']+['nrf9151-compact-io-firmware'];prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        if rel in prior:assert prior[rel]==h,rel
        prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
b=read(O/'reports/target-build.json')
assert b['status']=='PASS' and b['native_ESP32_app_built']
assert b['core']=='3.3.2' and b['expander_7bit_address']==32
assert b['camera_model']==3660 and b['camera_core_mV']==1500 and b['audio_hardware_gain_dB']==6
for rel,h in b['source_sha256'].items():assert sha(R/rel)==h,rel
for f in read(O/'source-origins.json')['files']:
    original=(R/f['origin']).read_text();variant=(R/f['variant']).read_text()
    if f['guard']:
        g=f['guard'];variant=variant.replace('#ifndef '+g+'\n#define '+g,'#pragma once',1)
        suffix='\n#endif // '+g+'\n';assert variant.endswith(suffix);variant=variant[:-len(suffix)]
    assert variant==original,f['variant']
desktop=read(O/'reports/check.json')
assert desktop['status']=='DESKTOP_PASS' and desktop['application_scenarios']==51
assert desktop['native_ESP32_build']=='PASS' and desktop['previous_unique_hashes_preserved']==len(prior)
toolchain=read(O/'reports/toolchain.json');assert toolchain['status']=='PASS' and len(toolchain['archives'])==11
contract=read(O/'reports/native-contract.json');assert contract['status']=='PASS'
assert contract['writeVerify_address_7bit']==32 and contract['inputs_address_7bit']==32
assert contract['real_HAL_read_write_allowlist']==[32,117]
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json']
files+=list((R/'release/firmware/nrf9151-compact-io-target/esp32').iterdir())
files+=list((R/'firmware/esp32/RehberV11CompactTarget').iterdir())
files+=[R/'tests/nrf'/n for n in ['nrf_compact_target_controller_test.cpp','nrf_compact_target_sketch_test.cpp']]+[R/'tests/esp32/esp32_compact_target_test.cpp']
files+=[R/'scripts'/_script_path(n) for n in ['build_v11_compact_io_target.py','snapshot_v11_compact_io_toolchain.py',
    'check_v11_compact_io_native_contract.py','check_v11_compact_io_target.py','check_v11_compact_io_target_package.py','package_v11_compact_io_target.py']]
files+=[Path(__file__)]+[B/name/'validation.json' for name in names]
report=dict(status='NATIVE_COMPACT_IO_TARGET_VALIDATED',prior_manifest_names=names,
    prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],
    mass_target_g_including_strap_buckle=60,expander='PCAL6416AEX1Z',address_7bit=32,
    native_ESP32_app_built=True,new_target_binary=True,flash_bytes=b['flash_bytes'],
    static_RAM_bytes=b['static_RAM_bytes'],paired_Nordic_profile='nrf9151-cellular',
    actual_native_address_checks=True,desktop_actual_sketch_scenarios=51,
    desktop_controller_probe_scenarios=1228,desktop_actual_HAL_scenarios=30,
    full_PCB_parts=238,full_PCB_ERC=0,full_PCB_DRC=287,full_PCB_unconnected=499,
    old_board_and_firmware_preserved=True,full_fit_proven=False,fabricator_accepted=False,
    physical_test=False,flashed=False,live_TLS_OCR_test=False,light_sleep=False,
    measured_mass=None,measured_runtime=None,complete_firmware=False,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native target PASS;',len(prior),'prior hashes preserved;',len(report['source_sha256']),'new evidence files. Goal incomplete.')
