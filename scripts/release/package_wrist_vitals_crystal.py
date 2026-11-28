import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package native crystal candidate and preserve immutable parent evidence."""
from pathlib import Path
import json,hashlib,zipfile,csv,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/crystal'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};proof=[]
for parent in [O.parent/'motion-footprint',R/'hardware/v10/research/stm32u575-logic-power']:
 m=json.loads((parent/'review-manifest.json').read_text());count=0;skip=[]
 for name,digest in m['files'].items():
  if name in mutable:skip.append(name);continue
  assert sha(R/name)==digest,name
  count+=1
 proof.append({'stage':str(parent.relative_to(R)),'unchanged_manifest_files':count,'mutable_files_excluded':skip})
comps=E.parse(O/'netlist.xml').getroot().findall('./components/comp');assert len(comps)==354
with (O/'bom.csv').open('w',newline='') as f:
 out=csv.writer(f);out.writerow(['Reference','Value','Manufacturer','MPN','Manufacturer_Specification','Order_Identity','Footprint','Datasheet','Qualification'])
 for c in sorted(comps,key=lambda c:c.get('ref')):
  d={x.get('name'):x.text or '' for x in c.findall('./fields/field')};out.writerow([c.get('ref'),c.findtext('value'),d.get('Manufacturer',''),d.get('MPN',''),d.get('Manufacturer_Specification',''),d.get('Order_Identity',''),c.findtext('footprint'),c.findtext('datasheet') or d.get('Datasheet',''),d.get('Qualification','')])
files=[f for f in O.rglob('*') if f.is_file() and 'sources' not in f.relative_to(O).parts and f.name not in ['review-manifest.json','package-check.json'] and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path(n) for n in ['build_wrist_vitals_crystal.py','check_wrist_vitals_crystal.py','package_wrist_vitals_crystal.py']]
report=json.loads((O/'native-check.json').read_text());manifest={**report,'frozen_parents_verified':proof,'files':{str(f.relative_to(R)):sha(f) for f in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(manifest,indent=2)+'\n');files.append(m)
archive=R/'release/rehber-saglik-kristali-inceleme.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==len(files)
 for f in files:assert hashlib.sha256(z.read(str(f.relative_to(R)))).hexdigest()==sha(f)
(O/'package-check.json').write_text(json.dumps({'status':'SOURCE_NATIVE_BOM_AND_ZIP_HASHES_VERIFIED','archive':str(archive.relative_to(R)),'sha256':sha(archive),'ZIP_files':len(files),'ZIP_bytes':archive.stat().st_size,'frozen_parents_verified':proof,'production_ready':False,'goal_complete':False},indent=2)+'\n')
print(archive,len(files),sha(archive))
