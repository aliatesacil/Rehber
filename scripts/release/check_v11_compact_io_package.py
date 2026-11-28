#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify archived review evidence and current status texts byte for byte."""
from pathlib import Path
import hashlib,json,zipfile

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(BASE/'nrf9151-compact-io/validation.json'); files=set()
for name in v['prior_manifest_names']+['nrf9151-compact-io']:
 m=BASE/name/'validation.json';files.add(m)
 for rel,h in read(m)['source_sha256'].items():
  f=ROOT/rel;assert sha(f)==h,rel;files.add(f)
files.update(ROOT/f for f in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
results=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 archive=ROOT/'release'/name
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  for f in files: assert z.read(f.relative_to(ROOT).as_posix())==f.read_bytes(),f
  assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
 results.append(dict(archive=name,bytes=archive.stat().st_size,sha256=sha(archive),byte_identical_evidence_files=len(files)))
report=dict(status='PASS',archives=results,latest_body_mm=[47,41,9.85],mass_limit_g=60,
 exterior_mesh_bounds_pass=True,compact_io_candidate_only=True,active_board_changed=False,firmware_changed=False,
 full_fit_proven=False,complete_circuit_routed=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False)
(ROOT/'release/v11-compact-io-package-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Both public archives PASS:',len(files),'byte-identical evidence files; physical/full electronic fit unresolved.')
