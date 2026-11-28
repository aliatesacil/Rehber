#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify placement diagnosis and isolated DTQ reference and every frozen source in both release archives."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-joint-layout'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(O/'validation.json');files=set()
for name in v['prior_manifest_names']+['nrf9151-joint-layout']:
 manifest=B/name/'validation.json';files.add(manifest)
 for rel,h in read(manifest)['source_sha256'].items():
  f=R/rel;assert sha(f)==h,rel;files.add(f)
files.update(R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
archives=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 path=R/'release'/name
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
  assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
  assert 'release/firmware/nrf9151-compact-io-target/esp32/RehberV11CompactTarget.ino.merged.bin' in z.namelist()
  assert 'hardware/v10/research/nrf9151-compact-complete/full-candidate/rehber-v11-ground-microvia.kicad_sch' in z.namelist()
  assert 'hardware/v10/research/nrf9151-ground-capacity/dtq-reference/dtq-coex-reference.kicad_pcb' in z.namelist()
  assert 'hardware/v10/research/nrf9151-joint-layout/dtq-full-candidate/rehber-v11-dtq-candidate.kicad_sch' in z.namelist()
  assert 'hardware/v10/research/nrf9151-joint-layout/dtq-bypass/native-check.json' in z.namelist()
 archives.append(dict(archive=name,bytes=path.stat().st_size,sha256=sha(path),byte_identical_evidence_files=len(files)))
(R/'release/v11-joint-layout-package-check.json').write_text(json.dumps(dict(status='PASS',archives=archives,
 body_target_mm=[47,41,9.85],native_ESP32_app_preserved=True,native_subset_parts=88,
 full238_candidate_retained=True,full_fit_proven=False,physical_test=False,goal_complete=False),indent=2)+'\n')
print('Both packages PASS:',len(files),'byte-identical evidence files; native88, original238 and conditional DTQ238/769 candidate and previous firmware included; goal incomplete.')
