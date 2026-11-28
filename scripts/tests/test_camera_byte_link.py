import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bounded serialized camera link, SPSC stress, joint session and M33 build."""
from pathlib import Path
import json,hashlib,subprocess,os,tempfile,struct,zlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-byte-link'
assert not(O/'review-manifest.json').exists(),'Frozen: use another stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__),O/'arm-wrapper.cpp']+[R/f for f in ['firmware/protocol/CameraByteLink.h','firmware/protocol/CameraCaptureSession.h','firmware/protocol/HostFrameStore.h','firmware/protocol/BridgePowerGuard.h','firmware/protocol/CameraTransfer.h','firmware/protocol/CameraSender.h','tests/media/camera_byte_link_test.cpp','tests/media/camera_capture_session_test.cpp','tests/media/host_frame_store_test.cpp','tests/media/bridge_power_guard_test.cpp','tests/media/camera_transfer_test.cpp','tests/media/camera_sender_test.cpp']]
initial={str(p.relative_to(R)):sha(p)for p in files};env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}
def run(cmd,name):
 p=subprocess.run(cmd,text=True,capture_output=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(cmd,p.returncode,p.stdout[-1000:],p.stderr[-2000:]);return p.stdout
flags=['-std=c++17','-pthread','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'];results={}
with tempfile.TemporaryDirectory(prefix='rehber-camera-session-test-')as temp:
 for name,test in [('byte-link','camera_byte_link_test'),('session','camera_capture_session_test'),('ownership','host_frame_store_test'),('power-guard','bridge_power_guard_test'),('receiver','camera_transfer_test'),('sender','camera_sender_test')]:
  exe=str(Path(temp)/name);run(['g++',*flags,str(R/'tests/media'/(test+'.cpp')),'-o',exe],name+'-compile');results[name]=json.loads(run([exe],name+'-test'))
  if name=='session':
   vectors=json.loads(run([exe,'codec'],'codec-test'))
   for op,actual in enumerate(vectors,1):
    n,c=(524288,0xfedcba98)if op in (2,3,4)else(0,0)
    b=struct.pack('<4sBBHQIII',b'RCTL',1,op,0,0x123456789abcdef0,0x89abcdef,n,c);assert len(b)==28
    b+=struct.pack('<I',zlib.crc32(b));assert b.hex()==actual
assert results['session']['synthetic_cases']==340
assert results['byte-link']['synthetic_cases']==719
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'camera-byte-link.o'
run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/protocol'),'-c',str(O/'arm-wrapper.cpp'),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');undefined=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined');assert not any(n in undefined for n in ['_Zn','malloc','calloc','realloc','free'])
symbols=run([str(arm.with_name('arm-none-eabi-nm')),'-S','--radix=d',str(obj)],'arm-symbols');sizes={}
for line in symbols.splitlines():
 f=line.split()
 if len(f)==4 and f[-1]in['ingress_object_bytes','tx_object_bytes','parser_object_bytes']:sizes[f[-1]]=int(f[1])
assert len(sizes)==3
stack=[]
for line in obj.with_suffix('.su').read_text().splitlines():
 f=line.split('\t');stack.append({'function':f[0].split(':',3)[-1],'bytes':int(f[1]),'type':f[2]})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_BOUNDED_CAMERA_BYTE_LINK_SPSC_AND_SERIALIZED_SESSION_COMPONENT_ONLY','tests':results,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'unsupported ptrace environment','TSan':False,'independent_Python_struct_zlib_control_vectors':len(vectors),'default_RX_capacity_bytes':2048,'default_TX_frame_slots':4,'TX_copy_max_bytes':64,'RX_service_max_bytes_per_call':512,'RX_receive_timestamp_max_age_ms':5,'partial_frame_absolute_deadline_ms':20,'ring_overflow_and_hardware_error_latch':True,'no_noise_resynchronization':True,'concurrent_SPSC_events':1000000,'counter_and_clock_wrap_tested':True,'every_frame_split_point_tested':True,'full_512KiB_serialized_actual_session_classes':True,'joint_wire_rate_model_bytes_per_ms_per_direction':200,'real_UART_ISR_DMA_GPIO_ADC_or_OCR_bound':False,'timestamp_source_or_ISR_latency_qualified':False,'reset_requires_external_IRQ_DMA_quiescence':True,'already_copied_TX_bytes_recalled_by_queue_reset':False,'native_firmware_KiCad_mechanics_changed':False,'complete_native_firmware_link':False,'ARM_component_sizes':sizes,'ARM_size_output':size,'ARM_object_SHA256':sha(obj),'ARM_per_function_stack_not_call_chain':stack,'heap_or_external_atomic_runtime_dependencies':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
assert '__atomic' not in undefined and '__sync' not in undefined
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'tests':results,'ARM_component_sizes':sizes,'ARM_size':size}))
