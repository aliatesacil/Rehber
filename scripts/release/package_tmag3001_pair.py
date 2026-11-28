import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze raw acquisition component while proving production target unchanged."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/tmag3001-pair-acquisition';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};proof=[]
for n in ['stm32u575-input-park','slider-feedback-circuit','input-feedback-fit']:
 p=R/'hardware/v10/research'/n/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 proof.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
tests=json.loads((O/'test-check.json').read_text());assert tests['tests']['scenarios']==163
for f,h in tests['source_sha256'].items():assert sha(R/f)==h,f
assert sha(O/'tmag3001-pair.o')==tests['ARM_object_SHA256']
p=R/'firmware/stm32u575/RehberU575InputPark';assert 'Rehber_LidSliderRead(float*,uint32_t*){return false;}'in(p/'lid_hardware.cpp').read_text();s=(p/'LidMotion.h').read_text();assert 'bool guardVerified=false,clutchVerified=false,adcVerified=false;'in s and 'bool passiveHoldVerified=false;'in s
files={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'firmware/sensors/Tmag3001Pair.h',R/'tests/media/tmag3001_pair_test.cpp',R/'scripts/test_tmag3001_pair.py',Path(__file__)}
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'TMAG3001A1_dual_XZ_raw_one_shot_acquisition_component','ASan_UBSan_scenarios':163,'ARM_component_object_only':True,'current_STM32_target_unchanged':True,'physical_calibrated_position_provider_bound':False,'HAL_scheduler_bound':False,'all_motion_qualification_defaults_false':True,'physical_test':False,'goal_complete':False,'frozen_parents_verified':proof,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-cift-konum-sensoru-ham-olcum-surucusu-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_DRIVER_TEST_OBJECT_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':proof,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
