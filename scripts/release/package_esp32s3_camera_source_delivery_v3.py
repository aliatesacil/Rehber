import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve frozen archive; add corrected provenance and executable-segment replay."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile,zipfile,struct,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esp32s3-camera-source';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();p=json.loads((O/'package-check.json').read_text());original=R/p['archive'];assert sha(original)==p['ZIP_SHA256'];binrel='release/firmware/esp32s3-camera-source/RehberCameraBridge.ino.bin'
# ESP-IDF esp_app_desc_t starts the DROM segment. Keep every byte except Arduino diagnostic build time and its
# ELF SHA field (offset144,len32). No instruction or DRAM bytes are normalized; only those explicit DROM metadata fields.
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
expected=segments((R/binrel).read_bytes());extra=[Path(__file__),O/'delivery/NOTICE.txt'];dest=R/'release/rehber-esp32s3-kamera-yakalama-kaynagi-v3-teslim.zip';assert not dest.exists()
manifest={'original_archive':p['archive'],'original_archive_SHA256':p['ZIP_SHA256'],'changes':'Append current provenance NOTICE and this delivery script/manifest; preserve every original ZIP entry byte-for-byte. Old core3.3.2 notice is historical only.','new_files':{str(f.relative_to(R)):sha(f)for f in extra},'physical_test':False,'goal_complete':False}
manifestPath=O/'delivery/v3-manifest.json';manifestPath.write_text(json.dumps(manifest,indent=2)+'\n');extra.append(manifestPath)
with zipfile.ZipFile(original)as src,zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as out:
 for name in src.namelist():out.writestr(name,src.read(name))
 for f in extra:out.write(f,str(f.relative_to(R)))
logs=[];cli=Path(os.environ.get('REHBER_ARDUINO_CLI',str(R/'.tools/arduino-cli'))).resolve()
with tempfile.TemporaryDirectory(prefix='rehber-esp-delivery-replay-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(original)as old,zipfile.ZipFile(dest)as new:
  assert new.testzip()is None
  for name in old.namelist():assert old.read(name)==new.read(name),name
  new.extractall(root);count=len(new.namelist())
 local=root/'hardware/v10/research/esp32s3-camera-source'
 m=json.loads((local/'review-manifest.json').read_text())
 for f,h in m['files'].items():assert sha(root/f)==h,f
 for f,h in manifest['new_files'].items():assert sha(root/f)==h,f
 (local/'review-manifest.json').unlink()
 for name in ['build','test','check']:
  q=subprocess.run(['python3',str(root/'scripts'/_script_path((name+'_esp32s3_camera_source.py')))],cwd=root,text=True,capture_output=True,env={**os.environ,'REHBER_ARDUINO_CLI':str(cli),'ASAN_OPTIONS':'detect_leaks=0'});logs.append(q.stdout+q.stderr);assert not q.returncode,logs[-1]
 for name in ['test-check.json','native-check.json']:assert json.loads((local/name).read_text())==json.loads((O/name).read_text())
 actual=segments((root/binrel).read_bytes());assert actual==expected,'Load data differs beyond precisely declared ELF hash and Arduino diagnostic build time; do not claim equivalent machine image'
 reproduced=sha(root/binrel)
proof={'status':'PASS_EXACT_DELIVERY_ZIP_NATIVE_BUILD_TEST_IMAGE_AND_LOAD_SEGMENT_REPLAY','archive':str(dest.relative_to(R)),'ZIP_files':count,'ZIP_SHA256':sha(dest),'preserved_all_original_entries':True,'current_provenance_notice':str((O/'delivery/NOTICE.txt').relative_to(R)),'native_application_BIN_bytes':(R/binrel).stat().st_size,'original_BIN_SHA256':sha(R/binrel),'replayed_BIN_SHA256':reproduced,'BIN_identical':sha(R/binrel)==reproduced,'load_segments_identical_except_ELF_hash_and_Arduino_debug_build_time':True,'image_header_identical':True,'ELF_debug_and_ESP_checksum_validation_footer_not_compared_as_code':True,'app_descriptor_ELF_hash_offset144_length32_normalized':True,'Arduino_Software_Info_HH_MM_SS_only_eight_bytes_normalized':True,'test_and_native_audit_reports_identical':True,'SDK_toolchain_external':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-esp32s3-kamera-yakalama-kaynagi-v3-teslim-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'delivery/v3-check.json').write_text(json.dumps({k:v for k,v in proof.items()if k!='replay_stdout'},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','ZIP_files','BIN_identical','load_segments_identical_except_ELF_hash_and_Arduino_debug_build_time']}))
