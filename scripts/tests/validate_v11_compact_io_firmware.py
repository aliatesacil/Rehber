#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the tested source port without changing any earlier evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-io-firmware'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-compact-io-escape/validation.json')
names=old['prior_manifest_names']+['nrf9151-compact-io-escape'];prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        if rel in prior:assert prior[rel]==h,rel
        prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'reports/check.json');assert c['status']=='DESKTOP_PASS' and c['application_scenarios']==51
assert c['previous_unique_hashes_preserved']==len(prior)
assert c['native_ESP32_build']=='UNAVAILABLE' and not c['physical_test']
assert c['actual_Nordic_backend_linked'] and c['Android_protocol_unchanged']
for file in read(O/'source-origins.json')['files']:
    assert sha(R/file['origin'])==file['origin_sha256'],file['origin']
    assert sha(R/file['variant'])==file['variant_sha256'],file['variant']
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json']
files+=list((R/'firmware/esp32/RehberV11CompactIO').iterdir())
files+=[R/n for n in ['tests/nrf/nrf_compact_io_controller_test.cpp','tests/esp32/esp32_compact_io_test.cpp',
    'tests/nrf/nrf_compact_io_sketch_test.cpp','tests/app/compact_io_idle_scenarios.h',
    'tests/stubs/compact_io_stubs/NrfFake.h','tests/stubs/compact_io_stubs/Esp32NrfBoard.h',
    'scripts/firmware/build_v11_compact_io_firmware.py','scripts/tests/check_v11_compact_io_firmware.py',
    'scripts/release/package_v11_compact_io_firmware.py','scripts/firmware/check_v11_compact_io_firmware_package.py']]
files+=[Path(__file__)]+[B/name/'validation.json' for name in names]
report=dict(status='DESKTOP_COMPACT_IO_SOURCE_VALIDATED',prior_manifest_names=names,
    prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],
    mass_target_g_including_strap_buckle=60,expander='PCAL6416AEX1Z',address_7bit=32,
    static_Agile_controls=13,controller_probe_scenarios=1228,HAL_fault_positions=827,
    actual_ESP32_HAL_scenarios=30,idle_policy_groups=13,actual_sketch_scenarios=51,
    actual_Nordic_backend_linked=True,hardware_APIs_mocked=True,
    source_contract_adapted=True,native_ESP32_app_built=False,new_target_binary=False,
    native_target_status='UNAVAILABLE: pinned temporary Arduino ESP32 3.3.2 platform missing',
    full_PCB_parts=238,full_PCB_ERC=0,full_PCB_DRC=287,full_PCB_unconnected=499,
    old_board_and_firmware_preserved=True,full_fit_proven=False,fabricator_accepted=False,
    physical_test=False,live_TLS_OCR_test=False,light_sleep=False,
    measured_mass=None,measured_runtime=None,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(len(prior),'previous hashes preserved;',len(report['source_sha256']),'new evidence files; desktop-only port validated.')
