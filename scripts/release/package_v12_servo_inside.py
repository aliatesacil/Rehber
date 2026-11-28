#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Append new evidence to snapshots; retain historical compressed records verbatim."""
from pathlib import Path
import hashlib,json,shutil,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-inside'
v=json.loads((O/'validation.json').read_text());new={R/n for n in v['source_sha256']}|{O/'validation.json'}
mutable={'README.md','docs/versions/V11.md','release/v10/completion-audit.json'}
for f in new:assert hashlib.sha256(f.read_bytes()).hexdigest()==v['source_sha256'].get(f.relative_to(R).as_posix(),hashlib.sha256(f.read_bytes()).hexdigest())
for version,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
 p=R/'release'/name;temp=Path('/tmp')/(name+'.servo-stage.tmp');shutil.copyfile(p,temp)
 with zipfile.ZipFile(temp,'a',zipfile.ZIP_DEFLATED) as z:
  # Removing only the three mutable central-directory references allows replacing
  # docs without recompressing hundreds of MB of immutable historical records.
  # Old local records are harmless/unreferenced. Central names remain unique.
  assert len(z.namelist())==len(set(z.namelist()))
  z.filelist=[i for i in z.filelist if i.filename not in mutable]
  for name2 in mutable:z.NameToInfo.pop(name2,None)
  for f in sorted(new|{R/n for n in mutable}):
   rel=f.relative_to(R).as_posix()
   assert not any(q in ['.env','.git','ConfigPrivate.h','local.properties'] for q in f.relative_to(R).parts)
   if rel in z.NameToInfo:assert z.read(rel)==f.read_bytes(),rel
   else:z.write(f,rel)
 with zipfile.ZipFile(temp) as z:
  assert len(z.namelist())==len(set(z.namelist()))
  for f in new|{R/n for n in mutable}:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
 shutil.copyfile(temp,p);temp.unlink()
 (R/'release'/(version+'-SHA256SUMS')).write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n')
 print(name,'inside-servo study appended; earlier compressed records preserved',flush=True)
# Small focused package also includes a complete, unchanged electrical review project.
p=R/'release/rehber-servo-govde-ici-inceleme.zip'
with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED)as z:
 for f in sorted(new):
  if f.is_relative_to(O) or f.is_relative_to(R/'mechanical/v12-servo-inside') or f.is_relative_to(R/'firmware/mechanics') or f.name.startswith(('build_v12','test_v12','validate_v12','package_v12','check_v12')) or f.name=='camera_lid_test.cpp':z.write(f,f.relative_to(R).as_posix())
print('Focused servo review package written; product remains incomplete.',flush=True)
