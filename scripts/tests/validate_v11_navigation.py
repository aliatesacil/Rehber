#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze paired navigation application evidence; never rewrite earlier manifests."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-navigation'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=read(O/'reports/check.json');n=read(O/'reports/target-build.json');e=read(O/'reports/esp32/target-build.json')
for report in [n,e]:
 assert report['status']=='PASS'
 for rel,h in report['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in c['prior_sha256'].items():assert sha(R/rel)==h,rel
files=set()
for folder in [O,R/'firmware/esp32/RehberV11Navigation',R/'firmware/nrf91/RehberNrf91Nav',R/'firmware/protocol',R/'release/firmware/nrf9151-navigation',R/'tests/stubs/navigation_sketch_stubs',R/'tests/stubs/nrf91_nav_stubs']:
 files|={p for p in folder.rglob('*') if p.is_file() and p.name!='validation.json' and '__pycache__' not in p.parts}
for rel in ['scripts/firmware/build_v11_navigation_esp32.py','scripts/firmware/build_v11_nordic_navigation.py','scripts/firmware/check_v11_navigation.py',
 'scripts/tests/validate_v11_navigation.py','tests/nrf/nrf_position_client_test.cpp','tests/nrf/nrf91_nav_application_test.c','tests/nrf/nrf_navigation_sketch_test.cpp',
 'apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java']:
 files.add(R/rel)
# Track every reused local source dependency from both real build manifests too.
for report in [n,e]:files|={R/f for f in report['source_sha256']}
result=dict(status='PASS',scope='Paired nRF9151/TF-M and ESP32 GNSS/route/haptic/USB/NVS navigation profile; no physical or OCR completion claim',
 Nordic_native_build=n,ESP32_native_build=e,tests=c['tests'],GPIO_bindings=c['native_GPIO_net_bindings'],
 prior_unique_hashed_files_preserved=c['prior_unique_hashed_files_preserved'],Android_protocol_markers_match=c['Android_markers_match'],
 physical_test=False,complete_firmware=False,full_fit_proven=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(files),'paired navigation evidence files frozen; no physical claim.')
