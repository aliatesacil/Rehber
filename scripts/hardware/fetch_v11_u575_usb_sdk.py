#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,re,hashlib,urllib.request,io,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-usb-cdc';S=O/'sources';S.mkdir(exist_ok=True);lock=O/'source-pins.json'
headers={'User-Agent':'Rehber-public-USB-component-review'}
def fetch(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as r:return r.read()
PINNED={'usb':'2df324bd60d4b0bb27404fd70b1c089b467f0e09','example':'0b618a853e87e6904da3ccb1c9450f0d58ceec65'}
pins=json.loads(lock.read_text()) if lock.exists() else {}
for key,repo in [('usb','stm32-mw-usb-device'),('example','stm32u5-classic-coremw-apps')]:
 if key not in pins:pins[key]=dict(repo=repo,commit=PINNED[key])
 commit=pins[key]['commit'];assert commit==PINNED[key] and pins[key]['repo']==repo
 if key=='usb':
  raw=fetch('https://codeload.github.com/STMicroelectronics/'+repo+'/zip/'+commit)
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   for name in z.namelist():
    rel=Path(*Path(name).parts[1:]);assert not rel.is_absolute() and '..' not in rel.parts
    if name.endswith('/') or not rel.parts:continue
    if not (rel.parts[0]=='Core' or rel.parts[:2]==('Class','CDC') or rel.name in ['LICENSE.md','README.md','Release_Notes.html']):continue
    dest=S/'usb'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
  pins[key]['archive_sha256']=hashlib.sha256(raw).hexdigest()
 else:
  tree=json.loads(fetch('https://api.github.com/repos/STMicroelectronics/'+repo+'/git/trees/'+commit+'?recursive=1'))['tree'];paths=[t['path'] for t in tree if t['type']=='blob' and ('NUCLEO-U575ZI-Q/Applications/USB_Device/CDC_Standalone/' in t['path'] or t['path']=='LICENSE.md')];assert paths
  for path in paths:
   if not path.endswith(('.c','.h','.md')):continue
   dest=S/'example'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(fetch('https://raw.githubusercontent.com/STMicroelectronics/'+repo+'/'+commit+'/'+path))
 lock.write_text(json.dumps(pins,indent=2)+'\n');print(key,repo,commit,flush=True)
d=dict(status='PINNED_OFFICIAL_USB_CORE_CDC_AND_U575_REFERENCE',sources=pins,physical_test=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),lock,*sorted(S.rglob('*'))] if f.is_file()})
(O/'sdk-source-check.json').write_text(json.dumps(d,indent=2)+'\n')
