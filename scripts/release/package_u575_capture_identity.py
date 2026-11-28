import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze and replay complete native target + pinned SDK sources, no toolchain."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,zipfile,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-capture-identity';D=R/'release/firmware/stm32u575-capture-identity';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage'
parents=[]
for name,manifest_name in [('stm32u575-serial-capture','review-manifest.json'),('serial-bridge-host-circuit','review-manifest.json'),('camera-capture-session','review-manifest.json')]:
 p=R/'hardware/v10/research'/name/manifest_name;d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in {'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'SHA256':sha(p),'unchanged_files':count})
reports={k:json.loads((O/k).read_text())for k in ['target-build-check.json','test-check.json','native-check.json']};files=set()
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
for f in ['hardware/v10/research/stm32u575-firmware-baseline/sdk-source-check.json','hardware/v10/research/stm32u575-usb-cdc/sdk-source-check.json']:
 p=R/f;files.add(p)
 for rel,h in json.loads(p.read_text())['source_sha256'].items():assert sha(R/rel)==h,rel;files.add(R/rel)
# Native checker explicitly compares all parent target bytes.
files|=set((R/'firmware/stm32u575/RehberU575SerialCapture').iterdir())
files|={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}|{Path(__file__)}
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'};logs=[]
def run_replay(root):
 local=root/'hardware/v10/research/stm32u575-capture-identity'
 if(local/'review-manifest.json').exists():(local/'review-manifest.json').unlink()
 (root/'.tools').mkdir(exist_ok=True)
 for script in ['build_u575_capture_identity.py','test_u575_capture_identity.py','check_u575_capture_identity_native.py']:
  p=subprocess.run(['python3',str(root/'scripts'/_script_path(script))],cwd=root,text=True,capture_output=True,env=env);logs.append(p.stdout+p.stderr);assert p.returncode==0,logs[-1]
 assert sha(root/'release/firmware/stm32u575-capture-identity/rehber-u575-capture-identity.bin')==sha(D/'rehber-u575-capture-identity.bin')
 for name in ['test-check.json','native-check.json']:assert json.loads((local/name).read_text())==reports[name],name
# Preflight all source replay comparisons before any frozen manifest exists.
import shutil
with tempfile.TemporaryDirectory(prefix='rehber-native-bridge-preflight-')as temp:
 root=Path(temp)
 for p in sorted(files):dst=root/p.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
 run_replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'native_STM32_append_only_retained_capture_identity','default_calibration_empty_and_power_qualification_false':True,'actual_measured_calibration_supplied':False,'HostCaptureSession_bound':True,'real_camera_source_or_cloud_OCR_bound':False,'persistent_epoch_provider_bound':True,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-stm32-kalici-cekim-kimligi-inceleme.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-native-bridge-zip-replay-')as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;z.extractall(root)
 local=root/'hardware/v10/research/stm32u575-capture-identity'
 for f,h in json.loads((local/'review-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 run_replay(root)
replay=R/'release/rehber-stm32-kalici-cekim-kimligi-paket-denetimi.json';replay.write_text(json.dumps({'status':'PASS_PREFLIGHT_AND_EXACT_ZIP_NATIVE_CAPTURE_IDENTITY_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'native_binary_bytes':reports['native-check.json']['native_ARM_binary_bytes'],'BIN_identical':True,'ELF_and_MAP_hash_identity_not_claimed':True,'host_and_native_reports_identical':True,'preflight_before_freeze':True,'exact_ZIP_replayed_after_freeze':True,'SDK_sources_included':True,'ARM_toolchain_external':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_ARCHIVE_AND_FULL_NATIVE_ISOLATED_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(replay.relative_to(R)),'replay_SHA256':sha(replay),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(json.dumps({'archive':str(zpath.relative_to(R)),'files':len(files),'SHA256':sha(zpath)}))
