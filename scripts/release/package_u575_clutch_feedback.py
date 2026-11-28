import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the new firmware branch and its host test/reproduction inputs."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-clutch-feedback';F=R/'firmware/stm32u575/RehberU575ClutchFeedback';D=R/'release/firmware/stm32u575-clutch-feedback'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
assert not(O/'review-manifest.json').exists(),'Frozen review stage: create a new revision'
proof=[]
for name in ['stm32u575-logic-power','wrist-vitals/crystal','slip-clutch']:
 p=R/'hardware/v10/research'/name/'review-manifest.json';d=json.loads(p.read_text());n=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;n+=1
 proof.append({'manifest':str(p.relative_to(R)),'unchanged_files':n})
files=set()
for name in ['target-build-check.json','read-test-check.json','native-check.json','source-review.json']:
 d=json.loads((O/name).read_text())
 for f,h in {**d.get('source_sha256',{}),**d.get('artifacts',{})}.items():assert sha(R/f)==h,f
 # Host tests are self-contained. The native SDK/toolchain is intentionally
 # not copied: it remains pinned to the repository's SDK manifests.
 if name=='read-test-check.json':files|={R/f for f in d['source_sha256']}
files|={p for folder in [F,D,O,R/'firmware/protocol']for p in folder.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'firmware/health'/n for n in ['VitalReadingGate.h','MotionBusAccess.h','Lis2dw12Fifo.h','HealthRailMonitor.h','SingleHealthAdc.h','LogicPowerSequence.h']}
files|={R/'scripts'/_script_path(n) for n in ['build_u575_clutch_feedback.py','test_u575_clutch_feedback.py','check_u575_clutch_feedback_native.py','package_u575_clutch_feedback.py']}
t=json.loads((O/'read-test-check.json').read_text());b=json.loads((O/'target-build-check.json').read_text())
manifest={'stage':'STM32-independent-input-position-feedback-for-sliding-camera-clutch','binary_bytes':b['binary_bytes'],'controller_regression_scenarios':824,'new_offset_feedback_scenarios':199,'lowlevel_GPIO_scenarios':48,'adapter_scenario_groups':8,'old_start_position_counterexample_mocked':True,'default_motion_enabled':False,'independent_physical_input_sensor_selected_or_bound':False,'physical_startup_or_clutch_force_qualified':False,'automatic_homing_or_retry':False,'frozen_parents_verified':proof,'host_tests_self_contained':True,'native_SDK_and_toolchain_included':False,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(manifest,indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-servo-bagimsiz-konum-geri-bildirimi-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and set(z.namelist())=={str(p.relative_to(R))for p in files}
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENT_BUILD_TEST_NATIVE_AND_ZIP_HASHES','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':proof,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
