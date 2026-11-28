import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Host corruption/state tests + independent Python wire vectors + ARM component build."""
from pathlib import Path
import hashlib,json,os,random,struct,subprocess,zlib
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/camera-serial-transfer'
assert not (O/'review-manifest.json').exists(),'Frozen: use another stage'
O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sources=[Path(__file__),R/'firmware/protocol/CameraTransfer.h',R/'tests/media/camera_transfer_test.cpp',R/'tests/media/camera_transfer_codec.cpp']
initial={str(p.relative_to(R)):sha(p) for p in sources}
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}
def run(cmd,name,input=None):
 p=subprocess.run(cmd,input=input,text=True,capture_output=True,env=env)
 (O/(name+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(cmd,p.returncode,p.stdout[-1000:],p.stderr[-2000:])
 return p.stdout
flags=['-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie']
for stem in ['test','codec']:
 run(['g++',*flags,str(R/f'tests/media/camera_transfer_{stem}.cpp'),'-o',f'/tmp/rehber-camera-transfer-{stem}'],stem+'-compile')
host=json.loads(run(['/tmp/rehber-camera-transfer-test'],'host-test'))
assert host['synthetic_cases']==7076
# Independent little-endian layout and zlib CRC, no project codec imported.
rng=random.Random(20261025);vectors=[]
for i in range(37):
 n=[0,1,2,511,512][i%5]
 d=bytes(rng.randrange(256) for _ in range(n));fields=dict(op=1+i%5,epoch=1+rng.getrandbits(63),ticket=1+rng.getrandbits(31),sequence=rng.getrandbits(32),offset=rng.getrandbits(32),total=rng.getrandbits(32),image_crc=rng.getrandbits(32),length=n)
 h=struct.pack('<4sBBHQIIIII',b'RCAM',1,fields['op'],n,fields['epoch'],fields['ticket'],fields['sequence'],fields['offset'],fields['total'],fields['image_crc'])
 assert len(h)==36
 wire=h+struct.pack('<I',zlib.crc32(h+d))+d
 vectors.append({'hex':wire.hex(),'expected':{'valid':True,**fields,'encoded':wire.hex()}})
base=bytes.fromhex(vectors[-1]['hex'])
for i in range(36):
 b=bytearray(base);b[i]^=1;vectors.append({'hex':b.hex(),'expected':{'valid':False}})
for n in [0,1,4,35,36,39,len(base)-1]:vectors.append({'hex':base[:n].hex(),'expected':{'valid':False}})
vectors.append({'hex':(base+b'\x00').hex(),'expected':{'valid':False}})
(O/'interop-vectors.json').write_text(json.dumps({'generator':'Python struct+zlib, independent of C++ codec','vectors':vectors},indent=2)+'\n')
interop=run(['/tmp/rehber-camera-transfer-codec'],'interop-test',input='\n'.join(v['hex'] for v in vectors)+'\n')
results=[json.loads(line)for line in interop.splitlines()]
assert len(results)==len(vectors)
for index,(v,actual) in enumerate(zip(vectors,results)):assert v['expected']==actual,(index,v,actual)
wrapper=O/'arm-wrapper.cpp'
wrapper.write_text('''#include "CameraTransfer.h"
using namespace rehber::camera;
struct Storage {
 void* context;
 void (*clear)(void*);
 bool (*start)(void*,uint32_t);
 bool (*append)(void*,uint32_t,const uint8_t*,size_t);
 bool (*publish)(void*,uint64_t,uint32_t,uint32_t,uint32_t);
 void invalidate(){clear(context);}
 bool begin(uint32_t n){return start(context,n);}
 bool write(uint32_t o,const uint8_t* p,size_t n){return append(context,o,p,n);}
 bool commit(uint64_t e,uint32_t t,uint32_t n,uint32_t c){return publish(context,e,t,n,c);}
};
extern "C" {
uint8_t receiver_object_bytes[sizeof(Receiver<Storage>)];
uint8_t stream_object_bytes[sizeof(Stream<Storage>)];
bool camera_arm(Receiver<Storage>& r,uint64_t e,uint32_t t,uint32_t now){return r.arm(e,t,now);}
void camera_cancel(Receiver<Storage>& r){r.cancel();}
bool camera_ready(Receiver<Storage>& r,uint32_t now){return r.ready(now);}
Result camera_accept(Receiver<Storage>& r,const uint8_t* p,size_t n,uint32_t now){return r.accept(p,n,now);}
Result camera_feed(Stream<Storage>& s,uint8_t b,uint32_t now){return s.feed(b,now);}
void camera_poll(Stream<Storage>& s,uint32_t now){s.tick(now);}
void camera_reset(Stream<Storage>& s){s.reset();}
bool camera_ack(Receiver<Storage>& r,Packet& p){return r.takeAck(p);}
size_t camera_encode(const Packet& p,uint8_t* out,size_t n){return encode(p,out,n);}
}
''')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'camera-transfer.o'
run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/protocol'),'-c',str(wrapper),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size')
undefined=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined')
assert not any(s in undefined for s in ['_Zn','malloc','calloc','realloc','free'])
nm=run([str(arm.with_name('arm-none-eabi-nm')),'-S','--radix=d',str(obj)],'arm-symbols')
ram={}
for line in nm.splitlines():
 fields=line.split()
 if len(fields)==4 and fields[-1] in ['receiver_object_bytes','stream_object_bytes']:ram[fields[-1]]=int(fields[1])
stack=[]
for line in obj.with_suffix('.su').read_text().splitlines():
 fields=line.split('\t');stack.append({'function':fields[0].split(':',3)[-1],'bytes':int(fields[1]),'type':fields[2]})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_CAMERA_TRANSFER_COMPONENT_HOST_INTEROP_AND_ARM_OBJECT','tests':host,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'disabled because ptrace environment is unsupported','stop_and_wait_max_image_wire_bytes':524288+2*40*1026,'ideal_wire_seconds_at_proposed_2Mbaud_8N1':(524288+2*40*1026)*10/2000000,'independent_python_zlib_vectors':len(vectors),'valid_codec_vectors':37,'invalid_codec_vectors':len(vectors)-37,'ARM_size_output':size,'ARM_object_SHA256':sha(obj),'ARM_RAM_object_sizes':ram,'ARM_per_function_stack_not_call_chain':stack,'no_heap_allocator_dependencies':True,'component_only_not_linked_firmware':True,'sender_capture_UART_storage_provider_not_bound':True,'full_JPEG_decoder_validation':False,'epoch_uniqueness_provider_not_implemented':True,'power_isolation_or_safe_hinge_link_proven':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'tests':host,'interop_vectors':len(vectors),'ARM_RAM_object_sizes':ram,'ARM_size':size}))
