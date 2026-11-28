#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze this additive peripheral profile; retain every prior evidence hash."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-peripherals'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'reports/target-build.json');c=read(O/'reports/check.json')
assert b['status']==c['status']=='PASS'
for report,key in [(b,'source_sha256'),(c,'prior_sha256')]:
 for f,h in report[key].items():assert sha(R/f)==h,f
files={R/f for f in b['source_sha256']}
for path in [O,R/'firmware/esp32/RehberV11Assistive',R/'release/firmware/nrf9151-peripherals',R/'tests/stubs/peripheral_stubs',R/'tests/stubs/assistive_sketch_stubs']:
 files|={f for f in path.rglob('*') if f.is_file() and f.name!='validation.json' and '__pycache__' not in f.parts}
for rel in ['scripts/firmware/build_v11_peripherals.py','scripts/firmware/check_v11_peripherals.py','scripts/tests/validate_v11_peripherals.py','tests/nrf/nrf_board_controller_test.cpp','tests/nrf/nrf_peripheral_session_test.cpp','tests/media/system_camera_capture_test.cpp','tests/media/system_audio_i2s_test.cpp','tests/nrf/nrf_assistive_sketch_test.cpp','apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java','firmware/esp32/RehberV10/read-notices/manifest.json']:
 files.add(R/rel)
# Include reused test stubs in the portable evidence set.
for folder in ['tests/stubs/esp32_stubs','tests/stubs/nrf_esp32_stubs']:
 files|={f for f in (R/folder).rglob('*') if f.is_file() and '__pycache__' not in f.parts}
result=dict(status='PASS',scope='New real ESP32 camera/audio/navigation profile with single IOX owner and deferred physical reset; diagnostic JPEG and offline speech, not cellular OCR',
 native_build=b,tests=c['tests'],native_GPIO_net_bindings=c['native_GPIO_net_bindings'],
 prior_unique_hashed_files_preserved=c['prior_unique_hashed_files_preserved'],
 full_fit_proven=False,complete_firmware=False,cellular_OCR_integrated=False,physical_test=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(files),'camera/audio/shared-controller evidence files frozen; no physical or OCR completion claim.')
