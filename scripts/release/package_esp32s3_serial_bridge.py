import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,zipfile,struct,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esp32s3-serial-bridge';D=R/'release/firmware/esp32s3-serial-bridge';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert not(O/'review-manifest.json').exists(),'Frozen stage'
reports={n:json.loads((O/n).read_text())for n in ['target-build-check.json','test-check.json','native-check.json']};files={Path(__file__)}
parents=[]
for rel in ['hardware/v10/research/stm32u575-capture-identity/review-manifest.json','hardware/v10/research/esp32s3-camera-source/review-manifest.json']:
 p=R/rel;m=json.loads(p.read_text());count=0
 for f,h in m['files'].items():
  if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':rel,'SHA256':sha(p),'verified_files':count})
for report in reports.values():
 for f,h in {**report['source_sha256'],**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
files|={p for p in O.rglob('*')if p.is_file()};logs=[];binaries=[]
def segments(raw):
 assert raw[0]==0xe9;at=24;out=[]
 for i in range(raw[1]):
  address,n=struct.unpack_from('<II',raw,at);at+=8;data=bytearray(raw[at:at+n]);assert len(data)==n;at+=n
  if i==0:assert data[:4]==bytes.fromhex('3254cdab') and n>=256;data[144:176]=bytes(32)
  if i==0:
   marker=b'Software Info:\n\0';locations=list(re.finditer(re.escape(marker)+rb'[0-9]{2}:[0-9]{2}:[0-9]{2}\x00',data));assert len(locations)==1
   start=locations[0].start()+len(marker);data[start:start+8]=bytes(8)
  out.append((address,hashlib.sha256(data).hexdigest()))
 return raw[:24],out

expectedSegments=segments((D/'RehberSerialBridge.ino.bin').read_bytes())
cli=Path(os.environ.get('REHBER_ARDUINO_CLI',str(R/'.tools/arduino-cli'))).resolve();env={**os.environ,'REHBER_ARDUINO_CLI':str(cli),'ASAN_OPTIONS':'detect_leaks=0'}
def replay(root):
 local=root/'hardware/v10/research/esp32s3-serial-bridge';m=local/'review-manifest.json'
 if m.exists():m.unlink()
 for name in ['build','test','check']:
  p=subprocess.run(['python3',str(root/'scripts'/_script_path((name+'_esp32s3_serial_bridge.py')))],cwd=root,text=True,capture_output=True,env=env);logs.append(p.stdout+p.stderr);assert not p.returncode,logs[-1]
 for n in ['test-check.json','native-check.json']:assert json.loads((local/n).read_text())==reports[n],n
 rb=json.loads((local/'target-build-check.json').read_text());assert rb['source_sha256']==reports['target-build-check.json']['source_sha256'];assert rb['external_SDK_tool_SHA256']==reports['target-build-check.json']['external_SDK_tool_SHA256']
 reproduced=root/'release/firmware/esp32s3-serial-bridge/RehberSerialBridge.ino.bin';assert segments(reproduced.read_bytes())==expectedSegments,'Load segments changed beyond ELF hash/Arduino diagnostic time';binaries.append(sha(reproduced))
with tempfile.TemporaryDirectory(prefix='rehber-esp-source-preflight-')as tmp:
 root=Path(tmp)
 for p in sorted(files):dst=root/p.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'native_ESP32S3_UART1_capture_session_worker','native_UART1_and_bridge_session_bound':True,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-esp32s3-seri-kamera-koprusu-inceleme.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-esp-source-zip-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/'hardware/v10/research/esp32s3-serial-bridge/review-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
original=sha(D/'RehberSerialBridge.ino.bin');out=R/'release/rehber-esp32s3-seri-kamera-koprusu-paket-denetimi.json';proof={'status':'PASS_PREFLIGHT_AND_EXACT_ZIP_NATIVE_UART_CAPTURE_AND_LOAD_SEGMENT_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'native_BIN_bytes':reports['native-check.json']['native_application_BIN_bytes'],'original_BIN_SHA256':original,'replayed_BIN_SHA256':binaries,'BIN_identical':all(h==original for h in binaries),'load_segments_identical_except_ELF_hash_and_Arduino_debug_build_time':True,'normalized_app_descriptor_ELF_hash_offset144_length32':True,'normalized_Arduino_Software_Info_HH_MM_SS_only_eight_bytes':True,'test_and_native_audit_reports_identical':True,'source_and_checked_external_dependency_hashes_identical':True,'SDK_toolchain_external_not_archived':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out.write_text(json.dumps(proof,indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items()if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out),'frozen_parents_verified':parents},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','archive','ZIP_files','BIN_identical']}))
