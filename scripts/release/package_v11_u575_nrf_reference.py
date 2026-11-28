#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve historical snapshots and append the new camera component evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-nrf-ground-reference'
subprocess.run([sys.executable,str(R/'scripts/package_v11_u575_baseline.py')],check=True)
v=json.loads((O/'validation.json').read_text());files={O/'validation.json'}
for stage in v['prior_manifest_names']+['stm32u575-nrf-ground-reference']:
 m=R/'hardware/v10/research'/stage/'validation.json';files.add(m);files.update(R/n for n in json.loads(m.read_text())['source_sha256'])
for version,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
 p=R/'release'/name
 with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED) as z:
  names=set(z.namelist())
  for f in sorted(files):
   rel=f.relative_to(R).as_posix()
   assert not any(q in ['.gradle','.git','local.properties','.env','ConfigPrivate.h'] for q in f.relative_to(R).parts)
   if rel in names:assert z.read(rel)==f.read_bytes(),rel
   else:z.write(f,rel);names.add(rel)
 (R/'release'/(version+'-SHA256SUMS')).write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n')
 print(name,'official nRF9151 reference and113 full copper-land evidence and historical evidence included;full product incomplete')
