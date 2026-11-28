#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Pin public official ST CMSIS/HAL sources; download only to this workspace."""
from pathlib import Path
import hashlib,io,json,re,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-firmware-baseline';S=O/'sources';S.mkdir(exist_ok=True)
PINNED={'cmsis-device-u5':'624374fa1e21ca195d6f2102ac0caaa50d0ea4c8','stm32u5xx-hal-driver':'5d0d8923382e4df0a5b593ecbbc19d2c08b29fb9','STM32CubeU5':'ed6c4b1e964bc617e96c98c78c1040ecb700604f'}
headers={'User-Agent':'Rehber-hardware-development'}
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=60) as r:return r.read()
sha=lambda b:hashlib.sha256(b).hexdigest();records=[]
for label,repo in [('device','cmsis-device-u5'),('hal','stm32u5xx-hal-driver')]:
 data=fetch('https://api.github.com/repos/STMicroelectronics/'+repo+'/commits/'+PINNED[repo]);meta=json.loads(data);commit=meta['sha'];assert re.fullmatch('[a-f0-9]{40}',commit) and commit==PINNED[repo]
 (S/(label+'-commit.json')).write_bytes(data)
 url='https://codeload.github.com/STMicroelectronics/'+repo+'/zip/'+commit;raw=fetch(url)
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  for n in z.namelist():
   rel=Path(*Path(n).parts[1:]);assert not rel.is_absolute() and '..' not in rel.parts
   if n.endswith('/') or not rel.parts:continue
   target=S/label/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(n))
 records.append(dict(label=label,repo='https://github.com/STMicroelectronics/'+repo,commit=commit,archive_url=url,archive_sha256=sha(raw)))
 print(label,commit,'downloaded',flush=True)
repo='STM32CubeU5';data=fetch('https://api.github.com/repos/STMicroelectronics/'+repo+'/commits/'+PINNED[repo]);commit=json.loads(data)['sha'];assert re.fullmatch('[a-f0-9]{40}',commit) and commit==PINNED[repo];(S/'cube-commit.json').write_bytes(data)
paths=['Drivers/CMSIS/Include/core_cm33.h','Drivers/CMSIS/Include/cmsis_compiler.h','Drivers/CMSIS/Include/cmsis_gcc.h','Drivers/CMSIS/Include/cmsis_version.h','Drivers/CMSIS/Include/mpu_armv8.h','Drivers/CMSIS/Include/tz_context.h','Drivers/CMSIS/LICENSE.txt','LICENSE.md','Projects/NUCLEO-U575ZI-Q/Examples/GPIO/GPIO_IOToggle/Src/main.c']
core=[]
for rel in paths:
 url='https://raw.githubusercontent.com/STMicroelectronics/'+repo+'/'+commit+'/'+rel
 raw=fetch(url);target=S/'cube'/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);core.append(dict(path=rel,url=url,sha256=sha(raw)));print(rel,flush=True)
records.append(dict(label='cube',repo='https://github.com/STMicroelectronics/STM32CubeU5',commit=commit,files=core))
d=dict(status='OFFICIAL_PINNED_ST_SOURCES_DOWNLOADED',retrieved_date='2026-10-10',sources=records,physical_test=False,full_firmware=False,source_sha256={str(f.relative_to(R)):sha(f.read_bytes()) for f in [Path(__file__),*sorted(S.rglob('*'))] if f.is_file()})
(O/'sdk-source-check.json').write_text(json.dumps(d,indent=2)+'\n')
