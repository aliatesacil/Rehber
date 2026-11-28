#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze new native host firmware evidence while retaining earlier CAD evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-host-firmware'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
prior={}
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate']:
    m=read(B/name/'validation.json')['source_sha256']
    for rel,h in m.items():assert sha(R/rel)==h,rel
    prior[name]=len(m)
check=read(O/'reports/check.json');build=read(O/'reports/target-build.json')
for j in [check,build]:
    assert j['status']=='PASS'
    for rel,h in j['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in build['old_firmware_files_preserved'].items():assert sha(R/rel)==h,rel
for rel,h in read(O/'sources.json')['inherited_local_source_sha256'].items():assert sha(R/rel)==h,rel
assert len(check['GPIO_native_symbol_net_checks'])==11 and check['extra_GPIO_net_checks']==3
assert check['IOX_bit_checks']==5
assert '602 nRF board/probe scenarios PASS' in check['tests'][0]['output']
assert '29 ESP32 nRF HAL scenarios PASS' in check['tests'][1]['output']
assert 'historical policy rejects a fresh sample' in check['tests'][2]['output']
assert build['old_Quectel_and_UBX_adapters_not_linked'] and not build['complete_firmware']
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json']
files += [f for f in (R/'firmware/esp32/RehberV11').iterdir() if f.is_file()]
files += [f for f in (R/'release/firmware/nrf9151-host-bringup').iterdir() if f.is_file()]
files += [f for f in (R/'tests/stubs/nrf_esp32_stubs').rglob('*') if f.is_file()]
files += [R/'tests/nrf'/n for n in ['nrf_board_controller_test.cpp','nrf_sample_clock_regression.cpp']]+[R/'tests/esp32/esp32_nrf_board_test.cpp']
files += [R/'scripts'/_script_path(n) for n in ['build_v11_nrf_host.py','check_v11_nrf_host.py','validate_v11_nrf_host.py','check_v11_nrf_host_package.py']]
j=dict(status='PASS',scope='New native ESP32 host power/UART/probe and programming power mode; not the full assistive application',
    native_target_build=build,controller_probe_scenarios=602,HAL_scenarios=29,old_clock_regression_reproduced=True,
    native_GPIO_bindings=11,extra_GPIO_checks=3,IOX_bit_checks=5,prior_manifest_entries_verified=prior,
    Nordic_application_built=False,full_application_integrated=False,SWD_power_mode_implemented=True,
    physical_SWD_or_UART_test=False,network_GNSS_OCR_test=False,full_fit_proven=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(j,indent=2)+'\n')
print('PASS:',sum(prior.values()),'prior evidence entries unchanged;602controller/probe+29HAL cases;native target built;application/physical qualification incomplete.')
