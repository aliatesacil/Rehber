#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze checked Nordic application evidence without rewriting earlier manifests."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-application'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
build=read(O/'reports/target-build.json');check=read(O/'reports/check.json')
assert build['status']==check['status']=='PASS'
for m in [build['source_sha256'],check['prior_sha256']]:
 for f,h in m.items():assert sha(R/f)==h,f
files=set(O.rglob('*'))|set((R/'firmware/nrf91').rglob('*'))|set((R/'release/firmware/nrf9151-application').rglob('*'))|set((R/'release/licenses/nrf9151-application').rglob('*'))|set((R/'tests/stubs/nrf91_stubs').rglob('*'))
files|={R/'tests/nrf/nrf91_protocol_test.c',R/'tests/nrf/nrf91_application_test.c',R/'scripts/firmware/build_v11_nordic.py',R/'scripts/hardware/check_v11_nordic.py',Path(__file__)}
files={f for f in files if f.is_file() and f.name!='validation.json' and '__pycache__' not in f.parts}
result=dict(status='PASS',scope='Actual custom nRF9151 ARM + TF-M application; standalone GNSS commands; no physical or ESP32 GNSS integration claim',
 target_build=build,tests=check['tests'],native_KiCad_pin_bindings=check['UART_native_KiCad_bindings'],
 prior_unique_hashed_files_preserved=check['prior_unique_hashed_files_preserved'],physical_test=False,
 full_fit_proven=False,complete_firmware=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(files),'new evidence files frozen; prior circuit and ESP32 firmware preserved.')
