#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check public archives against frozen hardware/firmware and open-issue evidence."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-packing-extension'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
files=set()
for name in read(O/'validation.json')['prior_manifest_names']+['nrf9151-packing-extension']:
 m=B/name/'validation.json';files.add(m)
 for rel,h in read(m)['source_sha256'].items():
  f=R/rel;assert sha(f)==h,rel;files.add(f)
files.update(R/f for f in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
result=dict(status='PASS',archives=[],subset_components=33,subset_omitted_components=205,subset_DRC_violations=13,subset_unconnected=91,full_board_components=238,full_board_thickness_mm=.6,local_coupon_DRC=0,local_coupon_unconnected=0,full_fit_proven=False,physical_test=False,goal_complete=False)
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 path=R/'release'/name
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
  assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
 result['archives'].append(dict(archive=str(path.relative_to(R)),bytes=path.stat().st_size,sha256=sha(path),byte_identical_evidence_files=len(files)))
(R/'release/v11-packing-extension-package-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Both archives PASS:',len(files),'byte-identical evidence files;33part diagnostic and5part coupon remain partial.')
