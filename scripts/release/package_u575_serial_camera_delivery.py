import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve first archive; replay native delivery with unordered file-list normalization."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,zipfile,os,copy
R=Path(__file__).resolve().parents[2];rel=Path('hardware/v10/research/stm32u575-serial-camera');O=R/rel;D=R/'release/firmware/stm32u575-serial-camera';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'delivery-manifest.json').exists(),'Frozen delivery'
original=json.loads((O/'review-manifest.json').read_text())
for f,h in original['files'].items():assert sha(R/f)==h,f
first=R/'release/rehber-stm32-seri-kamera-uart-hedefi-inceleme.zip'
with zipfile.ZipFile(first)as z:
 assert z.testzip()is None
 for f in list(original['files'])+[str(rel/'review-manifest.json')]:assert hashlib.sha256(z.read(f)).hexdigest()==sha(R/f),f
files={R/f for f in original['files']}|{O/'review-manifest.json',O/'delivery-notes.md',Path(__file__)}
manifest=O/'delivery-manifest.json';manifest.write_text(json.dumps({'stage':'native_serial_UART_delivery_supplement','original_archive':str(first.relative_to(R)),'original_archive_SHA256':sha(first),'first_replay_BIN_matched_but_unsorted_file_list_report_compare_failed':True,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-stm32-seri-kamera-uart-hedefi-teslim.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-native-serial-delivery-')as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;z.extractall(root)
 local=root/rel
 for f,h in json.loads((local/'delivery-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 (local/'review-manifest.json').unlink();(root/'.tools').mkdir(exist_ok=True);logs=[]
 for script in ['build_u575_serial_camera.py','test_u575_serial_camera.py','check_u575_serial_camera_native.py']:
  p=subprocess.run(['python3',str(root/'scripts'/_script_path(script))],cwd=root,text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});logs.append(p.stdout+p.stderr);assert p.returncode==0,logs[-1]
 assert sha(root/'release/firmware/stm32u575-serial-camera/rehber-u575-serial-camera.bin')==sha(D/'rehber-u575-serial-camera.bin')
 expected=json.loads((O/'test-check.json').read_text());actual=json.loads((local/'test-check.json').read_text());assert expected==actual,'test report differs'
 expected=json.loads((O/'native-check.json').read_text());actual=json.loads((local/'native-check.json').read_text())
 unsorted_order_differed=expected['parent_target_files_changed']!=actual['parent_target_files_changed']
 for d in [expected,actual]:d['parent_target_files_changed']=sorted(d['parent_target_files_changed'])
 assert expected==actual,{k:(expected.get(k),actual.get(k))for k in set(expected)|set(actual)if expected.get(k)!=actual.get(k)}
replay=R/'release/rehber-stm32-seri-kamera-uart-hedefi-teslim-denetimi.json';replay.write_text(json.dumps({'status':'PASS_ISOLATED_NATIVE_DELIVERY_BUILD_HOST_TEST_ELF_AUDIT_AND_IDENTICAL_BIN','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'BIN_identical':True,'native_binary_bytes':expected['native_ARM_binary_bytes'],'test_report_identical':True,'native_report_identical_after_only_changed_file_list_sort':True,'changed_file_list_original_order_differed':unsorted_order_differed,'ELF_MAP_hash_identity_not_claimed':True,'SDK_sources_and_licenses_included':True,'ARM_toolchain_external':True,'first_archive_and_sources_preserved':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_ORIGINAL_SOURCES_AND_FULL_NATIVE_DELIVERY_ISOLATED_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(replay.relative_to(R)),'replay_SHA256':sha(replay),'delivery_manifest':str(manifest.relative_to(R)),'frozen_parents_verified':original['frozen_parents_verified'],'first_archive':str(first.relative_to(R)),'first_archive_SHA256':sha(first),'first_attempt_unsorted_file_list_compare_failed':True,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(json.dumps({'archive':str(zpath.relative_to(R)),'files':len(files),'SHA256':sha(zpath),'file_order_difference_confirmed':unsorted_order_differed}))
