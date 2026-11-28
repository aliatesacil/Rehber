import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exclusive host-frame ownership: sanitized joint tests and M33 component build."""
from pathlib import Path
import json,hashlib,subprocess,os,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-host-frame-store'
assert not(O/'review-manifest.json').exists(),'Frozen: use another stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__)]+[R/f for f in ['firmware/protocol/HostFrameStore.h','firmware/protocol/BridgePowerGuard.h','firmware/protocol/CameraTransfer.h','firmware/protocol/CameraSender.h','tests/media/host_frame_store_test.cpp','tests/media/bridge_power_guard_test.cpp','tests/media/camera_transfer_test.cpp','tests/media/camera_sender_test.cpp']]
initial={str(p.relative_to(R)):sha(p)for p in files}
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}
def run(cmd,name):
 p=subprocess.run(cmd,text=True,capture_output=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(cmd,p.returncode,p.stdout[-1000:],p.stderr[-2000:]);return p.stdout
flags=['-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie']
results={}
with tempfile.TemporaryDirectory(prefix='rehber-host-frame-test-')as temp:
 for name,test in [('ownership','host_frame_store_test'),('power-guard','bridge_power_guard_test'),('receiver','camera_transfer_test'),('sender','camera_sender_test')]:
  exe=str(Path(temp)/name);run(['g++',*flags,str(R/'tests/media'/(test+'.cpp')),'-o',exe],name+'-compile');results[name]=json.loads(run([exe],name+'-test'))
assert results['ownership']['synthetic_cases']==83
wrapper=O/'arm-wrapper.cpp';wrapper.write_text('''#include "HostFrameStore.h"
#include "BridgePowerGuard.h"
#include <new>
using namespace rehber::camera;
struct Backend {
 Receiver<HostFrameStore>* receiver;
 void* context;
 bool(*mr)(void*,bool);bool(*quiet)(void*);bool(*on)(void*,bool);
 bool request(bool b){return mr(context,b);}
 bool quietUart(){return quiet(context);}
 bool power(bool b){return on(context,b);}
 void invalidateAcquisition(){receiver->powerLost();}
};
using Guard=BridgePowerGuard<Backend>;
extern "C" {
uint8_t store_object_bytes[sizeof(HostFrameStore)];
void frame_store_init(void* place,uint8_t* ram,size_t capacity,uint64_t seed){new(place)HostFrameStore(ram,capacity,seed);}
bool frame_begin(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,uint64_t e,uint32_t t,uint32_t now,bool pose){return beginHostCapture(s,r,g,e,t,now,pose);}
Result frame_receive(Receiver<HostFrameStore>& r,const uint8_t* bytes,size_t n,uint32_t now){return r.accept(bytes,n,now);}
bool frame_seal(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g,uint32_t now,bool pose,OcrJobInfo& out){return sealCaptureForOcr(s,r,g,now,pose,out);}
FrameRead frame_read(HostFrameStore& s,const OcrToken& t,uint32_t at,uint8_t* out,size_t capacity,uint32_t now,size_t& n){return s.read(t,at,out,capacity,now,n);}
bool frame_matches(HostFrameStore& s,const OcrToken& t,uint32_t now){return s.matches(t,now);}
bool frame_release(HostFrameStore& s,const OcrToken& t,uint32_t now){return s.release(t,now);}
void frame_stop(HostFrameStore& s,Receiver<HostFrameStore>& r,Guard& g){s.cancelAll();r.cancel();g.cancel();}
void frame_poll(HostFrameStore& s,uint32_t now){s.poll(now);}
}
''')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'host-frame-store.o'
run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/protocol'),'-c',str(wrapper),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');undefined=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined')
assert not any(n in undefined for n in ['_Zn','malloc','calloc','realloc','free'])
symbols=run([str(arm.with_name('arm-none-eabi-nm')),'-S','--radix=d',str(obj)],'arm-symbols');ram=None
for line in symbols.splitlines():
 f=line.split()
 if len(f)==4 and f[-1]=='store_object_bytes':ram=int(f[1])
assert ram is not None
stack=[]
for line in obj.with_suffix('.su').read_text().splitlines():
 f=line.split('\t');stack.append({'function':f[0].split(':',3)[-1],'bytes':int(f[1]),'type':f[2]})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_HOST_FRAME_OWNERSHIP_AND_POWER_RECEIVER_HANDOFF_COMPONENT_ONLY','tests':results,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'unsupported ptrace environment','handoff_copies_image':False,'new_image_allocation_bytes':0,'caller_owned_image_RAM_max_bytes':524288,'ARM_store_object_bytes':ram,'chunk_copy_max_bytes':512,'source_lifetime_ms':30000,'OCR_job_lifetime_from_original_request_ms':60000,'real_Receiver_and_BridgePowerGuard_joint_test':True,'full_512KiB_joint_transfer_readback':True,'normal_power_off_and_source_fault_preserve_sealed_job':True,'user_STOP_invalidates_job_and_token':True,'stale_result_token_rejected':True,'END_ACK_taken_and_dropped_cases':True,'receiver_final_ACK_delivery_not_guaranteed_by_handoff':True,'exclusive_ownership_does_not_stop_external_alias_or_DMA':True,'source_crc_and_JPEG_markers_only_not_full_decode':True,'actual_capture_timestamp_or_optical_freshness_proved':False,'monotonic_persistent_epoch_provider_implemented':False,'full_JPEG_OR_OCR_TLS_TTS_or_GPIO_UART_ADC_DMA_backend_bound':False,'all_power_qualification_flags_default_false':True,'actual_native_firmware_KiCad_or_mechanics_changed':False,'complete_native_firmware_link':False,'ARM_size_output':size,'ARM_object_SHA256':sha(obj),'ARM_per_function_stack_not_call_chain':stack,'heap_allocator_dependencies':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'tests':results,'ARM_store_object_bytes':ram,'ARM_size':size}))
