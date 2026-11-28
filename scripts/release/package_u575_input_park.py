import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the boot sensor-sleep binding and its standalone host tests."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-input-park';F=R/'firmware/stm32u575/RehberU575InputPark';D=R/'release/firmware/stm32u575-input-park';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for name in ['stm32u575-clutch-feedback','slider-feedback-circuit']:
 path=R/'hardware/v10/research'/name/'review-manifest.json';data=json.loads(path.read_text());count=0
 for f,h in data['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(path.relative_to(R)),'unchanged_files':count})
files=set()
for name in ['target-build-check.json','read-test-check.json','native-check.json','source-review.json']:
 d=json.loads((O/name).read_text())
 for f,h in {**d.get('source_sha256',{}),**d.get('artifacts',{})}.items():assert sha(R/f)==h,f
 if name=='read-test-check.json':files|={R/f for f in d['source_sha256']}
files|={p for folder in [F,D,O,R/'firmware/protocol']for p in folder.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'scripts'/_script_path(n) for n in ['build_u575_input_park.py','test_u575_input_park.py','check_u575_input_park_native.py','package_u575_input_park.py']}
report=json.loads((O/'native-check.json').read_text());m=O/'review-manifest.json'
m.write_text(json.dumps({'stage':'STM32-dual-input-Hall-boot-sleep-command-binding','binary_bytes':report['binary_bytes'],'new_target_files':84,'old_target_files_preserved':78,'old_target_files_changed':3,'new_headers':3,'lifecycle_scenarios':69,'shared_transport_groups':18,'combined_boot_groups':6,'permission_boundary_combinations':851968,'permission_oracle_is_explicit_command_table':True,'HAL_and_sensor_effects_mocked':True,'actual_core_adapter_and_shared_transport_executed':True,'main_cpp_host_executed':False,'automatic_boot_park_bound':True,'sleep_command_ACK_not_measured_sleep_current':True,'calibrated_position_provider_bound':False,'default_motion_enabled':False,'native_SDK_and_toolchain_included':False,'host_tests_self_contained':True,'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
archive=R/'release/rehber-servo-giris-sensoru-uyku-yonetimi-inceleme.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENT_NATIVE_BUILD_TEST_SOURCE_AND_ZIP_HASHES','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':archive.stat().st_size,'SHA256':sha(archive),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(archive,len(files),sha(archive))
