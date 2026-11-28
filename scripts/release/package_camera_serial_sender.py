import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze new component, preserve parents, replay host/interop/ARM from standalone zip."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-serial-sender'
assert not(O/'review-manifest.json').exists(),'Frozen: use another stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
parents=[]
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
for stage in ['camera-serial-transfer','stm32u575-input-raw','camera-flex-leads']:
 p=R/'hardware/v10/research'/stage/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count,'SHA256':sha(p)})
t=json.loads((O/'test-check.json').read_text());assert t['tests']['sender']['synthetic_cases']==1420 and t['tests']['receiver']['synthetic_cases']==7076 and t['frozen_receiver_independent_wire_vectors']==81
for f,h in t['source_sha256'].items():assert sha(R/f)==h,f
assert sha(O/'camera-joint-transfer.o')==t['ARM_object_SHA256']
files={p for p in O.rglob('*') if p.is_file() and p.name not in ['review-manifest.json','package-check.json']}
files|={R/f for f in t['source_sha256']}|{Path(__file__)}
previous=R/'hardware/v10/research/camera-serial-transfer/review-manifest.json'
files|={R/f for f in json.loads(previous.read_text())['files']}|{previous}
manifest=O/'review-manifest.json'
manifest.write_text(json.dumps({'stage':'camera_serial_sender_joint_transfer_component_v1','current_native_firmware_KiCad_or_mechanics_changed':False,'sender_receiver_components_not_bound_to_capture_UART_storage_or_OCR':True,'full_JPEG_decode_or_new_capture_verified':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n')
files.add(manifest);zpath=R/'release/rehber-kamera-seri-gonderici-alici-inceleme.zip'
assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
# Runtime/toolchain are external prerequisites; source+vectors+object are in ZIP.
with tempfile.TemporaryDirectory(prefix='rehber-camera-sender-replay-') as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:z.extractall(root)
 local=root/'hardware/v10/research/camera-serial-sender'
 for f,h in json.loads((local/'review-manifest.json').read_text())['files'].items():assert sha(root/f)==h
 (local/'review-manifest.json').unlink() # isolated generated evidence may now rebuild
 p=subprocess.run(['python3',str(root/'scripts/test_camera_serial_sender.py')],text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
 replay_log=p.stdout+p.stderr
 assert p.returncode==0,replay_log
 rebuilt=json.loads((local/'test-check.json').read_text())
 for d,path in [(t,R),(rebuilt,root)]:d['ARM_size_output']=d['ARM_size_output'].replace(str(path),'<ROOT>')
 assert t==rebuilt,'Replayed report differs'
 assert sha(root/'hardware/v10/research/camera-serial-transfer/interop-vectors.json')==sha(R/'hardware/v10/research/camera-serial-transfer/interop-vectors.json')
 assert sha(local/'camera-joint-transfer.o')==sha(O/'camera-joint-transfer.o')
replay=R/'release/rehber-kamera-seri-gonderici-alici-paket-denetimi.json'
replay.write_text(json.dumps({'status':'PASS_ISOLATED_JOINT_CAMERA_SENDER_RECEIVER_HOST_INTEROP_ARM_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'manifest_files_verified':len(files)-1,'new_sender_joint_synthetic_cases':1420,'receiver_regression_synthetic_cases':7076,'independent_wire_vectors':81,'report_matches_after_root_path_normalization':True,'ARM_object_identical':True,'toolchain_external_prerequisite':'/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++','physical_test':False,'goal_complete':False,'replay_stdout':replay_log},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENTS_ARCHIVE_AND_ISOLATED_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(replay.relative_to(R)),'replay_SHA256':sha(replay),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n')
print(json.dumps({'archive':str(zpath.relative_to(R)),'files':len(files),'SHA256':sha(zpath),'replay':str(replay.relative_to(R))}))
