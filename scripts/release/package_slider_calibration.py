import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze mathematical calibration support without claiming physical calibration."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-calibration';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for n in ['stm32u575-input-raw','tmag3001-pair-acquisition','input-feedback-fit']:
 p=R/'hardware/v10/research'/n/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
t=json.loads((O/'test-check.json').read_text());assert t['tests']['synthetic_scenarios']==2119
for f,h in t['source_sha256'].items():assert sha(R/f)==h,f
assert sha(O/'slider-calibration.o')==t['ARM_object_SHA256']
files={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']};files|={R/f for f in t['source_sha256']}|{Path(__file__)}
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'absolute_slider_calibration_math_component','synthetic_scenarios':2119,'ARM_object_only':True,'physical_calibration_table_shipped':False,'supplied_error_bound_and_physicalVerified_not_independent_proof':True,'live_temperature_environment_guard_bound':False,'current_firmware_KiCad_and_mechanics_changed':False,'calibrated_moving_provider_bound':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-mutlak-konum-kalibrasyon-katmani-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_SYNTHETIC_REPORT_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
