#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check all frozen sources and reports in both public snapshots."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(B/'nrf9151-compact-io-firmware/validation.json');files=set()
for name in v['prior_manifest_names']+['nrf9151-compact-io-firmware']:
    manifest=B/name/'validation.json';files.add(manifest)
    for rel,h in read(manifest)['source_sha256'].items():
        f=R/rel;assert sha(f)==h,rel;files.add(f)
files.update(R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
archives=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
    a=R/'release'/name
    with zipfile.ZipFile(a) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
        assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
        assert not any(n.startswith('release/firmware/nrf9151-compact-io-firmware/') for n in z.namelist())
    archives.append(dict(archive=name,bytes=a.stat().st_size,sha256=sha(a),byte_identical_evidence_files=len(files)))
(R/'release/v11-compact-io-firmware-package-check.json').write_text(json.dumps(dict(status='PASS',
    archives=archives,body_target_mm=[47,41,9.85],source_contract_adapted=True,
    native_ESP32_app_built=False,new_target_binary=False,physical_test=False,full_fit_proven=False,goal_complete=False),indent=2)+'\n')
print('Both packages PASS:',len(files),'byte-identical evidence files; source port only, no new ESP32 binary.')
