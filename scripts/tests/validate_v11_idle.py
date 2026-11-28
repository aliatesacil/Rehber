#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the integrated READ profile and paired Nordic application evidence."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-idle'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'reports/target-build.json');c=read(O/'reports/check.json')
assert b['status']==c['status']=='PASS'
files=set()
for report,key in [(b,'source_sha256'),(c,'prior_sha256')]:
 for rel,h in report[key].items():
  assert sha(R/rel)==h,rel
  if key=='source_sha256':files.add(R/rel)
for p in [O,R/'firmware/esp32/RehberV11Idle',R/'release/firmware/nrf9151-idle',R/'tests/stubs/idle_sketch_stubs',R/'tests/stubs/read_sketch_stubs',R/'tests/stubs/assistive_sketch_stubs',R/'tests/stubs/peripheral_stubs',R/'tests/stubs/nrf_esp32_stubs',R/'tests/stubs/esp32_stubs',R/'tests/stubs/cell_stubs',R/'release/firmware/nrf9151-cellular/nordic']:
 files|={f for f in p.rglob('*') if f.is_file() and f.name!='validation.json' and '__pycache__' not in f.parts}
for rel in ['scripts/firmware/check_v11_idle.py','scripts/tests/validate_v11_idle.py','scripts/release/check_v11_idle_package.py','tests/nrf/nrf_idle_sketch_test.cpp','tests/nrf/nrf_idle_scenarios.h','tests/nrf/nrf_idle_policy_test.cpp','tests/nrf/nrf_read_settings_test.cpp','tests/nrf/nrf_read_clock_ids_test.cpp','tests/nrf/nrf_read_settings_interop_test.cpp','tests/nrf/nrf_cell_backend_test.c','tests/app/modem_ca_fixture.h','tests/app/SettingsInterop.java','apps/android/app/src/main/java/org/rehber/bileklik/CellularSettingsBinary.java','apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java','release/rehber-debug.apk','hardware/v10/research/nrf9151-cellular/validation.json']:
 files.add(R/rel)
result=dict(status='PASS',scope='Real ESP32 idle80/active240 CPU scaling and two-press READ/GNSS/camera/cellular transfer/radio-off/speech application, route and Android settings; mocked SDK end-to-end test, not a physical service run',native_ESP32_build=b,paired_Nordic_validation='hardware/v10/research/nrf9151-cellular/validation.json',tests=c['tests'],prior_unique_hashed_files_preserved=c['prior_unique_hashed_files_preserved'],READ_application_integrated=True,physical_test=False,live_TLS_OCR_test=False,idle_CPU_scaling_implemented=True,low_power_sleep_implemented=False,measured_runtime=False,full_fit_proven=False,complete_firmware=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(files),'idle CPU scaling evidence files frozen; physical validation and light sleep remain open.')
