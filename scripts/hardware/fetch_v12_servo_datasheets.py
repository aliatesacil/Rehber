#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,shutil,subprocess,urllib.request
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-circuit/sources';O.mkdir(parents=True,exist_ok=True)
urls={n:'https://www.ti.com/lit/ds/symlink/'+n+'.pdf'for n in ['tps63802','tmag5273','tps22918','ina301','tps3431','sn74lvc1g74','sn74lvc1g11','sn74lvc1g08','sn74lvc1g125','tmux1511']}
records=[]
for name,url in urls.items():
 p=O/(name+'.pdf')
 if not p.exists():
  with urllib.request.urlopen(url,timeout=30)as response:data=response.read()
  assert data.startswith(b'%PDF'),name;p.write_bytes(data)
 data=p.read_bytes();subprocess.run(['pdftotext','-layout',str(p),str(O/(name+'.txt'))],check=True)
 records.append(dict(file=str(p.relative_to(R)),url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 print(name,len(data),flush=True)
src=R/'hardware/v10/research/stm32u575-io-domain/sources/st-ds13737-rev10-mirror.pdf'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='f3de0b5e62ad45ed46bdaf8dbebec358edae1fd3305c558c5835589085454345'
p=O/'stm32u575.pdf';shutil.copyfile(src,p)
subprocess.run(['pdftotext','-layout',str(p),str(O/'stm32u575.txt')],check=True)
records.append(dict(file=str(p.relative_to(R)),url='https://www.st.com/resource/en/datasheet/stm32u575oi.pdf',source_kind='Inherited cached ST Rev10 document from prior mirror; official byte identity NOT verified',bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),provenance='hardware/v10/research/stm32u575-io-domain/sources/provenance.json'))
(O/'download.json').write_text(json.dumps(dict(files=records),indent=2)+'\n')
