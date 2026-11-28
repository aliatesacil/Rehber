import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Joint sender/receiver loss tests; immutable receiver regression; M33 component only."""
from pathlib import Path
import hashlib,json,os,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-serial-sender'
assert not(O/'review-manifest.json').exists(),'Frozen stage: use new revision'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=['firmware/protocol/CameraSender.h','firmware/protocol/CameraTransfer.h','tests/media/camera_sender_test.cpp','tests/media/camera_transfer_test.cpp','tests/media/camera_transfer_codec.cpp','hardware/v10/research/camera-serial-transfer/interop-vectors.json','hardware/v10/research/camera-serial-transfer/arm-wrapper.cpp']
initial={str(Path(__file__).relative_to(R)):sha(Path(__file__)),**{f:sha(R/f)for f in inputs}}
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}
def run(cmd,name,input=None):
 p=subprocess.run(cmd,input=input,text=True,capture_output=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(cmd,p.returncode,p.stdout[-1000:],p.stderr[-2000:])
 return p.stdout
flags=['-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie']
tests={}
for name,file in [('sender','camera_sender_test'),('receiver','camera_transfer_test'),('codec','camera_transfer_codec')]:
 exe='/tmp/rehber-camera-joint-'+name
 run(['g++',*flags,str(R/f'tests/media/{file}.cpp'),'-o',exe],name+'-compile')
 if name!='codec':tests[name]=json.loads(run([exe],name+'-test'))
assert tests['sender']['synthetic_cases']==1420 and tests['receiver']['synthetic_cases']==7076
vectors=json.loads((R/inputs[5]).read_text())['vectors'];actual=run(['/tmp/rehber-camera-joint-codec'],'wire-interop','\n'.join(v['hex']for v in vectors)+'\n')
assert [json.loads(line)for line in actual.splitlines()]==[v['expected']for v in vectors]
wrapper=O/'arm-wrapper.cpp'
wrapper.write_text((R/inputs[6]).read_text().replace('#include "CameraTransfer.h"','#include "CameraSender.h"')+'''
struct Frame {
 void* context;
 bool (*pin)(void*,uint64_t,uint32_t,uint32_t&,uint32_t&);
 bool (*copy)(void*,uint32_t,uint8_t*,size_t);
 void (*unpin)(void*);
 bool acquire(uint64_t e,uint32_t t,uint32_t& n,uint32_t& c){return pin(context,e,t,n,c);}
 bool read(uint32_t o,uint8_t* p,size_t n){return copy(context,o,p,n);}
 void release(){unpin(context);}
};
extern "C" {
uint8_t sender_object_bytes[sizeof(Sender<Frame>)];
uint8_t ack_stream_object_bytes[sizeof(AckStream<Frame>)];
bool camera_sender_start(Sender<Frame>& s,uint64_t e,uint32_t t,uint32_t now){return s.start(e,t,now);}
bool camera_sender_next(Sender<Frame>& s,Packet& p,uint32_t now){return s.next(p,now);}
AckResult camera_sender_ack(Sender<Frame>& s,const uint8_t* p,size_t n,uint32_t now){return s.acceptAck(p,n,now);}
void camera_sender_cancel(Sender<Frame>& s){s.cancel();}
void camera_sender_power_lost(Sender<Frame>& s){s.powerLost();}
void camera_sender_destroy(Sender<Frame>& s){s.~Sender();}
void camera_sender_fault(Sender<Frame>& s){s.transportFault();}
bool camera_sender_abort(Sender<Frame>& s,Packet& p){return s.takeAbort(p);}
void camera_sender_tick(Sender<Frame>& s,uint32_t now){s.tick(now);}
bool camera_ack_byte(AckStream<Frame>& s,uint8_t b,uint32_t now){return s.feed(b,now);}
void camera_ack_tick(AckStream<Frame>& s,uint32_t now){s.tick(now);}
void camera_ack_reset(AckStream<Frame>& s){s.reset();}
void camera_ack_fault(AckStream<Frame>& s){s.fault();}
}
''')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'camera-joint-transfer.o'
run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/protocol'),'-c',str(wrapper),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');undef=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined')
assert not any(s in undef for s in ['_Zn','malloc','calloc','realloc','free'])
nm=run([str(arm.with_name('arm-none-eabi-nm')),'-S','--radix=d',str(obj)],'arm-symbols');ram={}
for line in nm.splitlines():
 f=line.split()
 if len(f)==4 and f[-1] in ['receiver_object_bytes','stream_object_bytes','sender_object_bytes','ack_stream_object_bytes']:ram[f[-1]]=int(f[1])
stack=[]
for line in obj.with_suffix('.su').read_text().splitlines():
 f=line.split('\t');stack.append({'function':f[0].split(':',3)[-1],'bytes':int(f[1]),'type':f[2]})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_JOINT_CAMERA_SENDER_RECEIVER_LOSS_REGRESSION_AND_ARM_OBJECT','tests':tests,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'unsupported ptrace environment','frozen_receiver_independent_wire_vectors':len(vectors),'initial_plus_retry_attempts':5,'retry_interval_ms':200,'per_packet_deadline_ms':1000,'frame_deadline_ms':30000,'exact_cached_retry_not_source_reread':True,'complete_END_ACK_loss_and_abort_loss_limit_tested':True,'remote_invalidation_requires_abort_delivery_host_fault_or_receiver_expiry':True,'CRC_not_authentication_or_full_JPEG_validation':True,'immutable_image_source_is_contract_not_physical_proof':True,'ARM_size_output':size,'ARM_object_SHA256':sha(obj),'ARM_RAM_object_sizes':ram,'ARM_per_function_stack_not_call_chain':stack,'no_heap_allocator_dependencies':True,'complete_native_firmware_link':False,'ESP32_S3_Xtensa_target_compile':False,'UART_capture_real_source_storage_OCR_power_isolation_bound':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'tests':tests,'vectors':len(vectors),'ARM_size':size,'ARM_objects':ram}))
