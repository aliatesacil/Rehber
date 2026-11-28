import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze actual quiet raw diagnostic binding, with portable host fixtures."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-input-raw';F=R/'firmware/stm32u575/RehberU575InputRaw';D=R/'release/firmware/stm32u575-input-raw';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for name in ['stm32u575-input-park','tmag3001-pair-acquisition','input-feedback-fit','slider-feedback-circuit']:
 path=R/'hardware/v10/research'/name/'review-manifest.json';d=json.loads(path.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(path.relative_to(R)),'unchanged_files':count})
files=set()
for n in ['target-build-check.json','test-check.json','native-check.json','source-review.json']:
 d=json.loads((O/n).read_text())
 for f,h in {**d.get('source_sha256',{}),**d.get('artifacts',{})}.items():assert sha(R/f)==h,f
 if n=='test-check.json':files|={R/f for f in d['source_sha256']}
files|={p for folder in [O,F,D,R/'firmware/protocol']for p in folder.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'firmware/health'/n for n in ['VitalReadingGate.h','MotionBusAccess.h','Lis2dw12Fifo.h','HealthRailMonitor.h','SingleHealthAdc.h','LogicPowerSequence.h']}
files|={R/'scripts'/_script_path(n) for n in ['build_u575_input_raw.py','test_u575_input_raw.py','check_u575_input_raw_native.py','package_u575_input_raw.py']}
report=json.loads((O/'native-check.json').read_text());m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'STM32_motor_quiet_dualinput_raw_diagnostic_HAL_main_binding','binary_bytes':report['native_ARM_binary_bytes'],'new_target_files':87,'parent_files_unchanged':81,'parent_files_changed':3,'new_headers':3,'new_transport_and_session_groups':23,'raw_core_scenarios':163,'legacy_transport_groups':18,'write_permission_combinations':8388608,'actual_core_session_adapter_and_shared_transport_executed':True,'main_cpp_host_executed':False,'native_main_poll_call_verified':True,'explicit_request_only':True,'failed_sleep_wake_wait_sleep_repair':True,'calibrated_mm_provider_bound':False,'default_motion_enabled':False,'HAL_and_sensor_effects_mocked':True,'native_SDK_and_toolchain_included':False,'host_tests_self_contained':True,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-stm32-giris-sensoru-ham-olcum-baglantisi-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENTS_NATIVE_BIN_TESTS_SOURCES_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
