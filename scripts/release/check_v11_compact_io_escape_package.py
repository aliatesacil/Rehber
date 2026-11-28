#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify the complete public packages contain exact current and prior evidence."""
from pathlib import Path
import hashlib,json,zipfile

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(BASE/'nrf9151-compact-io-escape/validation.json');files=set()
for name in v['prior_manifest_names']+['nrf9151-compact-io-escape']:
 manifest=BASE/name/'validation.json';files.add(manifest)
 for rel,h in read(manifest)['source_sha256'].items():
  f=ROOT/rel;assert sha(f)==h,rel;files.add(f)
files.update(ROOT/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
results=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 archive=ROOT/'release'/name
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  for f in files:assert z.read(f.relative_to(ROOT).as_posix())==f.read_bytes(),f
  assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
 results.append(dict(archive=name,bytes=archive.stat().st_size,sha256=sha(archive),byte_identical_evidence_files=len(files)))
report=dict(status='PASS',archives=results,body_target_mm=[47,41,9.85],native_subset_parts=82,full_parts=238,full_pin_nets=770,full_ERC=0,full_DRC=287,full_unconnected=499,
 conditional_IOX_candidate=True,firmware_compatible=False,fabricator_accepted=False,full_fit_proven=False,physical_test=False,goal_complete=False)
(ROOT/'release/v11-compact-io-escape-package-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Both packages PASS:',len(files),'byte-identical evidence files; fullfit/software/process/physical qualification remains open.')
