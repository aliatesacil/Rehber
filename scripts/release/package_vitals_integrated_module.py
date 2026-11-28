import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze native-area evidence for a design decision, without modifying circuits."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vitals-integrated-module';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for n in ['slider-feedback-circuit','body-full354','stm32u575-input-raw','input-feedback-fit']:
 p=R/'hardware/v10/research'/n/('manifest.json'if n=='body-full354'else'review-manifest.json');d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
d=json.loads((O/'screen.json').read_text());assert d['zero_health_and_free100_still_short_mm2']>0
for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
files={R/f for f in d['source_sha256']}|{Path(__file__)}|{p for p in O.iterdir()if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'integrated-vitals-module-native358-area-counterfactual','health_courtyards_recomputed':44,'all_health_zero_and_free100_still_short_mm2':d['zero_health_and_free100_still_short_mm2'],'scope':'Inherited projection model only;not all possible3Darchitectures','production_module_selected':False,'circuit_firmware_mechanics_changed':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-entegre-saglik-modulu-alan-karsilastirmasi.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_NATIVE_AREA_INPUTS_PARENT_HASHES_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
