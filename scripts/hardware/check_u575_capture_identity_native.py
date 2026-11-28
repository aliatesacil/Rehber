import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native vector/memory/BIN/HEX and explicit interface incompatibility."""
from pathlib import Path
import hashlib,json,struct,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-capture-identity';F=R/'firmware/stm32u575/RehberU575CaptureIdentity';D=R/'release/firmware/stm32u575-capture-identity';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage'
b=json.loads((O/'target-build-check.json').read_text());t=json.loads((O/'test-check.json').read_text())
for proof in [b,t]:
 for f,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/f)==h,f
elf=(D/'rehber-u575-capture-identity.elf').read_bytes();raw=(D/'rehber-u575-capture-identity.bin').read_bytes();assert elf[:7]==b'\x7fELF\x01\x01\x01'
typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=struct.unpack_from('<HHIIIIIHHHHHH',elf,16);assert typ==2 and machine==40 and flags&0x400 and entry&1 and phsize==32
flash={}
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',elf,phoff+i*phsize)
 if pt!=1:continue
 if 0x20000000<=va<0x20030000:assert va+ms<=0x20030000
 if va==0x20040000:assert ms==524288 and fs==0
 for j,v in enumerate(elf[off:off+fs]):assert 0x08000000<=pa+j<0x081dc000 and pa+j not in flash;flash[pa+j]=v
assert max(flash)+1==0x08000000+len(raw) and len(raw)==b['binary_bytes'];assert all(raw[k-0x08000000]==v for k,v in flash.items())
sym={q.split()[2]:int(q.split()[0],16)for q in (O/'symbols.txt').read_text().splitlines()if len(q.split())==3}
sp,reset=struct.unpack_from('<II',raw);assert sp==0x20030000 and reset==entry
assert struct.unpack_from('<I',raw,(16+61)*4)[0]==sym['USART1_IRQHandler']|1
assert sym['DCMI_PSSI_IRQHandler']==sym['GPDMA1_Channel0_IRQHandler']==sym['Default_Handler']
assert sym['_camera_nodes_start']==sym['_camera_nodes_end']
assert sym['_camera_buffer_start']==sym['rehber_camera_image']==0x20040000 and sym['_camera_buffer_end']==0x200c0000
assert sym['_ebss']+4096<=sym['_estack']
for name in ['Rehber_SerialUartOpen','Rehber_SerialUartClose','Rehber_SerialUartPoll','Rehber_SerialCameraAllow','Rehber_SerialUartRegister','Rehber_SerialUartControl','Rehber_SerialUartImage','_Z23Rehber_SerialImageStorev','_Z26Rehber_SerialImageReceiverv','Rehber_InputRawRequest','Rehber_LidMove','Rehber_HealthRailsBegin','Rehber_LogicPowerBegin','Rehber_MotionBegin','OTG_FS_IRQHandler']:assert name in sym,name
assert not any('HAL_DCMI_'in k for k in sym)
hexbytes={};upper=0
for row in (D/'rehber-u575-capture-identity.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row[0]==':' and sum(z)%256==0 and len(z)==z[0]+5;addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,v in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=v
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
parent=F.with_name('RehberU575SerialCapture');same=[];changed=[]
for p in parent.iterdir():(same if sha(p)==sha(F/p.name)else changed).append(p.name)
assert len(same)==92 and set(changed)=={'STM32U575.ld','main.cpp','flash_hardware.cpp','SerialCaptureApi.h'}
project=R/'hardware/v10/research/serial-bridge-host-circuit'
xml=ET.parse(project/'netlist.xml').getroot();nets={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):nets[node.get('ref'),node.get('pin')]=(net.get('name'),node.get('pinfunction'))
expected={'A13':('HOST_UART_TX','PB6'),'B12':('HOST_UART_RX','PB7'),'G7':('BRIDGE_POWER_EN','PC6'),'F4':('BRIDGE_IO_REQUEST','PC7'),'F2':('BRIDGE_FAULT_N','PC8'),'F6':('BRIDGE_IO_READY','PC9'),'H14':('BRIDGE_VOLTAGE_SENSE','PA4'),'F10':('HOST_VOLTAGE_SENSE','PA6')}
for ball,value in expected.items():assert nets['U201',ball]==value
src=(F/'transport_hardware.cpp').read_text();assert src.count('static ADC_HandleTypeDef ')==1
assert 'adcTransaction=true;return true;'in src and 'ADC_CHANNEL_9:ADC_CHANNEL_11'in src and 'bridgeAdcScan(io,*out)'in src
main=(F/'main.cpp').read_text();assert 'bridgePower.poll(stop||cable||read)'in main and 'bridgeApplicationIdle()&&bridgePower.uartReady()'in main
assert 'boardStartupCompleted=Rehber_BridgePinsBegin()&&'in(F/'board_init.c').read_text()
dis=(O/'disassembly.txt').read_text();main_dis=dis.split('<main>:',1)[1].split('\n\n',1)[0]
assert re.search(r'bl[^\n]*<Rehber_SerialUartPoll>',main_dis)and 'Stm32BridgeGuard4pollEb' in main_dis
startup_dis=dis.split('<Rehber_BoardStartupOff>:',1)[1].split('\n\n',1)[0];assert 'Rehber_BridgePinsBegin' in startup_dis
for name in ['Rehber_SerialCaptureConfigure','Rehber_SerialCaptureRequest','Rehber_SerialCaptureStop','Rehber_SerialCaptureJob','Rehber_SerialCaptureRead','Rehber_SerialCaptureMatches','Rehber_SerialCaptureRelease','Rehber_BridgePinsBegin','Rehber_BridgeOutput','Rehber_BridgeReadPins','Rehber_BridgeAdcSnapshot','Rehber_BridgeConfigure','Rehber_BridgeClearFault','Rehber_BridgeRequestOn','Rehber_BridgeRetryShutdown','Rehber_BridgeCancel','Rehber_SerialUartQuiet']:assert name in sym,name
assert 'serialCapture=new(serialCaptureStorage)Stm32CaptureHost' in main and 'if(!serialCapture->begin())latched_fault(12)' in main and 'serialCapture->poll(stop||cable||read)' in main
assert 'HostCaptureSession' in dis and 'Stm32CaptureHost7control' in dis and 'Stm32CaptureHost5image' in dis
assert sym['_capture_identity_start']==0x081DC000 and sym['_capture_identity_end']==sym['_route_flash_start']==0x081FC000 and sym['_route_flash_end']==0x08200000
for name in ['Rehber_CaptureIdentityRead','Rehber_CaptureIdentityProgram','Rehber_CaptureIdentityWriteAllowed']:assert name in sym,name
assert 'captureIdentity.next(e,t)' in main and 'captureIdentity.reserve()' in main and 'captureIdentity.ready()&&bridgePower.on()' in main
assert 'bool Rehber_SerialCaptureRequest()' in main
report={'status':'PASS_NATIVE_CAPTURE_IDENTITY_FLASH_RESERVATION_AND_SERIAL_CAPTURE_AUDIT','native_ARM_binary_bytes':len(raw),'UART1_IRQ_vector_index':77,'UART1_vector_matches':True,'legacy_DCMI_GPDMA0_Default_Handler':True,'DCMI_nodes_bytes':0,'camera_SRAM_single_buffer_bytes':524288,'RAM_static_end':hex(sym['_ebss']),'RAM_unallocated_above_static_after_minimum_heap_stack_bytes':sym['_estack']-sym['_ebss']-4096,'RAM_reserve_not_worst_case_stack_proof':True,'BIN_HEX_equal_ELF_segments':True,'parent_target_files_unchanged':len(same),'parent_target_files_changed':sorted(changed),'new_target_files':len(list(F.iterdir())),'v26_eight_pin_bindings':expected,'sole_ADC1_handle_in_transport':True,'bridge_scan_shares_transaction_and_poison':True,'GPIO_begin_main_poll_guard_and_UART_allow_calls_linked':True,'main_cpp_host_executed':False,'default_no_calibration_and_no_power_profile':True,'accepted_profile_fields_are_assertions_not_physical_measurement_proof':True,'native_capture_callback_and_OCR_job_API_linked':True,'no_second_image_buffer':True,'physical_READ_request_not_bound':True,'persistent_identity_provider_bound':True,'physical_camera_or_OCR_measured':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),project/'pin-plan.json',project/'netlist.xml']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','native_ARM_binary_bytes','RAM_unallocated_above_static_after_minimum_heap_stack_bytes','new_target_files']}))
