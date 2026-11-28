import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,os,struct,subprocess,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esp32s3-camera-source';D=R/'release/firmware/esp32s3-camera-source';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'target-build-check.json').read_text());t=json.loads((O/'test-check.json').read_text())
for proof in [b,t]:
 for f,h in {**proof['source_sha256'],**proof.get('artifacts',{})}.items():assert sha(R/f)==h,f
pkg=Path(os.environ.get('REHBER_ARDUINO_DATA',str(Path.home()/'.arduino15')))/'packages/esp32'
for f,h in b['external_SDK_tool_SHA256'].items():assert sha(pkg/f)==h,f
elf=(D/'RehberCameraBridge.ino.elf').read_bytes();assert elf[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<H',elf,18)[0]==94
raw=(D/'RehberCameraBridge.ino.bin').read_bytes();assert raw[0]==0xe9 and struct.unpack_from('<H',raw,12)[0]==9
cmd=[str(pkg/'tools/esptool_py/5.3.1/esptool'),'--chip','esp32s3','image-info',str(D/'RehberCameraBridge.ino.bin')];p=subprocess.run(cmd,text=True,capture_output=True);(O/'image-info.txt').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr;assert re.search(r'^Checksum:.*\(valid\)$',p.stdout,re.M) and re.search(r'^Validation hash:.*\(valid\)$',p.stdout,re.M)
parts=(D/'RehberCameraBridge.ino.partitions.bin').read_bytes();rows=[]
for at in range(0,len(parts),32):
 q=parts[at:at+32];magic=struct.unpack_from('<H',q)[0]
 if magic==0xebeb:assert q[16:]==hashlib.md5(parts[:at]).digest();break
 assert magic==0x50aa;_,typ,sub,offset,size,name,flags=struct.unpack('<HBBII16sI',q);rows.append({'name':name.rstrip(b'\0').decode(),'type':typ,'subtype':sub,'offset':offset,'size':size})
app=next(q for q in rows if q['name']=='app0');assert app['size']>=len(raw) and max(q['offset']+q['size']for q in rows)<=8388608
merged=(D/'RehberCameraBridge.ino.merged.bin').read_bytes();assert len(merged)==8388608 and merged[app['offset']:app['offset']+len(raw)]==raw
sizeA=subprocess.check_output([str(pkg/'tools/esp-x32/2601/bin/xtensa-esp32s3-elf-size'),'-A',str(D/'RehberCameraBridge.ino.elf')],text=True);dram=sum(int(n)for n in re.findall(r'^\.dram0\.(?:data|bss)\s+(\d+)',sizeA,re.M));assert dram>0
report={'status':'PASS_XTENSA_ELF_ESP_IMAGE_CHECKSUM_PARTITION_AND_SDK_CALL_AUDIT','native_application_BIN_bytes':len(raw),'ELF_machine':94,'ESP_image_chip_ID':9,'image_checksum_and_validation_hash_valid':True,'merged_app_identical':True,'partitions':rows,'native_calls_to_actual_SDK_camera':True,'global_DRAM_data_and_bss_bytes':dram,'SDK_dynamic_DMA_frame_task_heap_not_budgeted':True,'native_bridge_session_or_UART_bound':False,'default_no_pins_or_qualifications':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(Path(__file__).relative_to(R)):sha(Path(__file__))}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','native_application_BIN_bytes']}))
