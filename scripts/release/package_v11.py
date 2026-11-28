#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Snapshot of v0.11 catalog candidate layout, mechanical KiCad study and reports. Never includes secrets or SDKs."""
from pathlib import Path
import hashlib
import zipfile
root=Path(__file__).resolve().parents[2]
from public_pico1_firmware import verify_public_pico1
verify_public_pico1(root)
# Public release packages must not include a firmware built with private config.
import json
build_report=root/'hardware/v10/electrical/reports/target-build.json'
assert build_report.exists(), 'Run target build before packaging'
assert not json.loads(build_report.read_text()).get('private_config_present',True), 'Private-config firmware is not a public release'
assert not (root/'firmware/esp32/RehberV10/ConfigPrivate.h').exists(), 'Exclude private-config builds from public packages'

archive=root/'release/rehber-v0.11-47x41x9p85-yerlesim.zip'
folders=['hardware','firmware/nrf52/RehberBileklik','firmware/nrf52/RehberBileklikV03','firmware/esp32/RehberKamera','firmware/esp32/RehberV10','archive/android-esp32-0.4','docs','mechanical','scripts','tests','release/v03','release/v04','release/v05','release/v06','release/v07','release/v08','release/v09','release/v10','release/licenses','release/firmware']
folders.extend(['firmware/esp32/RehberV11','firmware/nrf91','firmware/esp32/RehberV11Navigation','firmware/esp32/RehberV11Assistive','firmware/esp32/RehberV11Cellular','firmware/esp32/RehberV11Read','firmware/esp32/RehberV11Idle','firmware/protocol'])
files=[root/'README.md',root/'release/rehber-debug.apk']
for folder in folders:files.extend((root/folder).rglob('*'))
# Server files are explicitly allowed: .env and uploaded images must never enter the archive.
files.extend(root/'service'/n for n in ['app.py','requirements.txt','Dockerfile','compose.yaml','Caddyfile','.env.example','.dockerignore'])
def include(p):
 return p.is_file() and not any(s in ('__pycache__','.gradle','build','.git') for s in p.relative_to(root).parts) and p.name not in ('ConfigPrivate.h','local.properties','.env') and p.suffix not in ('.pyc','.kicad_prl','.lck') and not p.name.endswith('~')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for path in sorted(set(files)):
  if include(path):z.write(path,path.relative_to(root))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 assert 'hardware/v05/rehber-v05.kicad_pcb' in z.namelist()
 assert 'services/ocr/app.py' in z.namelist()
 assert 'firmware/esp32/RehberV11/NrfPowerSequence.h' in z.namelist()
 assert 'hardware/v11/rehber-v11-fit.kicad_pcb' in z.namelist()
 assert 'mechanical/v11/reports/feasibility.json' in z.namelist()
 assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
(root/'release/v11-SHA256SUMS').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
print(archive, archive.stat().st_size, 'bytes; ZIP integrity and secret exclusions PASS')
