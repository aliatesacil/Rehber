import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add a delivery supplement; preserve the frozen failed first packaging attempt."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-byte-link'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'delivery-manifest.json').exists(),'Frozen delivery: use another supplement'
original=json.loads((O/'review-manifest.json').read_text())
for f,h in original['files'].items():assert sha(R/f)==h,f
for parent in original['frozen_parents_verified']:
 p=R/parent['manifest'];assert sha(p)==parent['SHA256']
 for f,h in json.loads(p.read_text())['files'].items():
  if f not in {'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}:assert sha(R/f)==h,f
first=R/'release/rehber-kamera-sinirli-bayt-baglantisi-inceleme.zip'
with zipfile.ZipFile(first)as z:
 assert z.testzip()is None
 for f in list(original['files'])+[str((O/'review-manifest.json').relative_to(R))]:assert hashlib.sha256(z.read(f)).hexdigest()==sha(R/f),f
files={R/f for f in original['files']}|{O/'review-manifest.json',O/'delivery-notes.md',Path(__file__)}
manifest=O/'delivery-manifest.json';manifest.write_text(json.dumps({'status':'FROZEN_DELIVERY_INPUTS_REPLAY_FOLLOWS','first_archive_preserved':str(first.relative_to(R)),'first_archive_SHA256':sha(first),'first_packaging_replay_failed_due_to_old_stage_path':True,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-kamera-sinirli-bayt-baglantisi-teslim.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
t=json.loads((O/'test-check.json').read_text())
with tempfile.TemporaryDirectory(prefix='rehber-byte-link-delivery-replay-')as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:
  assert z.testzip()is None;z.extractall(root)
 local=root/'hardware/v10/research/camera-byte-link'
 for f,h in json.loads((local/'delivery-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 (local/'review-manifest.json').unlink()
 p=subprocess.run(['python3',str(root/'scripts/test_camera_byte_link.py')],text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});log=p.stdout+p.stderr;assert p.returncode==0,log
 rebuilt=json.loads((local/'test-check.json').read_text())
 for d,path in [(t,R),(rebuilt,root)]:d['ARM_size_output']=d['ARM_size_output'].replace(str(path),'<ROOT>')
 assert t==rebuilt,'Replayed report differs'
 assert sha(local/'camera-byte-link.o')==sha(O/'camera-byte-link.o')
replay=R/'release/rehber-kamera-sinirli-bayt-baglantisi-teslim-denetimi.json'
replay.write_text(json.dumps({'status':'PASS_ISOLATED_CAMERA_BYTE_LINK_DELIVERY_SPSC_SERIALIZED_SESSION_AND_ARM_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'manifest_files_verified':len(files)-1,'byte_link_synthetic_cases':719,'SPSC_concurrent_events':1000000,'regressions':{k:v for k,v in t['tests'].items()if k!='byte-link'},'full_512KiB_joint_serialized_transfer_readback':True,'report_matches_after_root_path_normalization':True,'ARM_object_identical':True,'original_archive_script_and_manifest_preserved':True,'first_attempt_replay_failed_old_path':True,'physical_test':False,'goal_complete':False,'replay_stdout':log},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_AND_DELIVERY_ISOLATED_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(replay.relative_to(R)),'replay_SHA256':sha(replay),'delivery_manifest':str(manifest.relative_to(R)),'frozen_parents_verified':original['frozen_parents_verified'],'first_archive_preserved':str(first.relative_to(R)),'first_archive_SHA256':sha(first),'first_attempt_replay_failed_old_path':True,'physical_test':False,'goal_complete':False},indent=2)+'\n')
print(json.dumps({'archive':str(zpath.relative_to(R)),'files':len(files),'SHA256':sha(zpath),'replay':str(replay.relative_to(R))}))
