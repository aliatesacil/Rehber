#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze additive cellular transport evidence, without claiming a finished app."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-cellular'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'reports/target-build.json');esp=read(O/'reports/esp32-client-compile.json');c=read(O/'reports/check.json')
assert b['status']==esp['status']==c['status']=='PASS'
files=set()
for report,key in [(b,'source_sha256'),(esp,'source_sha256'),(c,'prior_sha256')]:
 for f,h in report[key].items():
  assert sha(R/f)==h,f
  if key=='source_sha256':files.add(R/f)
for path in [O,R/'firmware/esp32/RehberV11Cellular',R/'release/firmware/nrf9151-cellular',R/'tests/stubs/cell_stubs',R/'tests/stubs/cell_app_stubs',R/'tests/stubs/nrf91_stubs',R/'tests/stubs/nrf91_nav_stubs']:
 files|={f for f in path.rglob('*') if f.is_file() and f.name!='validation.json' and '__pycache__' not in f.parts}
for rel in ['scripts/firmware/check_v11_cellular.py','scripts/tests/validate_v11_cellular.py','scripts/release/check_v11_cellular_package.py','tests/nrf/nrf_cell_wire_client_test.cpp','tests/nrf/nrf_cell_backend_test.c','tests/nrf/nrf_cell_application_test.c','tests/nrf/nrf_ocr_transfer_test.cpp']:
 files.add(R/rel)
result=dict(status='PASS',scope='Nordic cellular TLS stream RPC and reusable ESP32 JPEG/HTTP response client; hardware network APIs mocked; not integrated into READ application',Nordic_native_build=b,ESP32_client_compile=esp,tests=c['tests'],prior_unique_hashed_files_preserved=c['prior_unique_hashed_files_preserved'],full_fit_proven=False,complete_firmware=False,ESP32_application_integrated=False,cellular_OCR_hardware_test=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(files),'cellular evidence files frozen; full application and hardware qualification remain open.')
