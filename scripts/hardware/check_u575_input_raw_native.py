#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent ELF/HEX/BIN, actual native pin-net and source ownership checks."""
from pathlib import Path
import hashlib,json,re,struct,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-input-raw';F=R/'firmware/stm32u575/RehberU575InputRaw';D=R/'release/firmware/stm32u575-input-raw';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'target-build-check.json');t=read(O/'test-check.json')
for proof in [b,t]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
el=(D/'rehber-u575-input-raw.elf').read_bytes();raw=(D/'rehber-u575-input-raw.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=struct.unpack_from('<HHIIIIIHHHHHH',el,16)
assert typ==2 and machine==40 and flags&0x400 and entry&1 and phsize==32
flash={}
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',el,phoff+i*phsize)
 if pt!=1:continue
 if 0x20000000<=va<0x20030000:assert va+ms<=0x20030000
 for j,byte in enumerate(el[off:off+fs]):assert 0x08000000<=pa+j<0x081fc000 and pa+j not in flash;flash[pa+j]=byte
assert len(raw)==b['binary_bytes'] and max(flash)+1==0x08000000+len(raw)
assert all(raw[k-0x08000000]==v for k,v in flash.items())
syms={q.split()[2]:int(q.split()[0],16)for q in (O/'symbols.txt').read_text().splitlines()if len(q.split())==3}
sp,reset=struct.unpack_from('<II',raw);assert sp==0x20030000 and reset==entry
for symbol in ['main','Reset_Handler','__libc_init_array','Rehber_LidConfigure','Rehber_LidMove','Rehber_LidStop','Rehber_LidImageAllowed','Rehber_LidCapturePoseCheck','Rehber_ReadBusy','Rehber_ReadBorrowImage','Rehber_ReadImageCancelled','Rehber_ReadFinishImage','rehber_lid_read_status','Rehber_LidCaptureConfigure','Rehber_LidCaptureBegin','Rehber_LidCaptureCancel','Rehber_LidCaptureImage','Rehber_LidCaptureRelease','rehber_lid_capture_status','Rehber_LidHardwareBegin','Rehber_LidHardwareCut','Rehber_LidHardwareQuiet','Rehber_LidPwmBegin','Rehber_LidPwmPulse','Rehber_LidRegisterRead','Rehber_LidRegisterWrite','Rehber_LidElectricalRead','Rehber_CameraConfigProbeBegin','Rehber_CameraPowerProbeBegin','Rehber_CameraRequest','Rehber_SaveRoute','Rehber_USBBegin','OTG_FS_IRQHandler','DCMI_PSSI_IRQHandler','GPDMA1_Channel0_IRQHandler','rehber_lid_status']:assert symbol in syms,symbol
assert syms['_camera_buffer_start']==0x20040000 and syms['_camera_buffer_end']==0x200c0000 and syms['_camera_nodes_end']-syms['_camera_nodes_start']==576
assert syms['_route_flash_start']==0x081fc000 and syms['_route_flash_end']==0x08200000 and syms['_ebss']+4096<=syms['_estack']
hexbytes={};upper=0
for row in (D/'rehber-u575-input-raw.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row[0]==':' and sum(z)%256==0 and len(z)==z[0]+5
 addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,byte in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=byte
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
spec=read(R/'hardware/v10/research/servo-camera-circuit/circuit-spec.json');xml=E.parse(R/'hardware/v10/research/slider-feedback-circuit/netlist.xml').getroot();nets={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):nets[node.get('ref'),node.get('pin')]=(net.get('name'),node.get('pinfunction'))
source=(F/'BoardPins.h').read_text();bindings=re.findall(r'static const RehberPin (\w+) = \{GPIO([A-Z]),GPIO_PIN_(\d+),(\d+)\}; /\* ([A-Z]\d+)',source)
assert len(bindings)==58 and len({('P'+p+bit)for role,p,bit,af,ball in bindings})==58
for role,port,bit,af,ball in bindings:
 net,gpio=nets['U201',ball];assert gpio=='P'+port+bit,(role,ball,gpio)
 if ball in spec['MCU_allocation']:assert net==spec['MCU_allocation'][ball]['net']
health_expected={'C15':('PE3','VITALS_LED_EN_3V3'),'H8':('PE7','VITALS_RESET_RELEASE_3V3'),'J9':('PE8','VITALS_MFIO_3V3'),'K8':('PE9','VITALS_IO_ENABLE_3V3'),'J7':('PE10','VITALS_LOGIC_EN_3V3')}
for ball,(gpio,net)in health_expected.items():assert nets['U201',ball]==(net,gpio)
for symbol in ['Rehber_VitalsPinsBegin','Rehber_VitalsLedOff','Rehber_VitalsInvalidate']:assert symbol in syms
assert nets['U201','G17'][0]=='MCU_EN' and not any(ball=='G17'for *_,ball in bindings)
transport=(F/'transport_hardware.cpp').read_text();assert transport.count('static I2C_HandleTypeDef ')==1 and transport.count('static ADC_HandleTypeDef ')==1
assert 'static ADC_HandleTypeDef ' not in (F/'lid_hardware.cpp').read_text()
main=(F/'main.cpp').read_text();dis=(O/'disassembly.txt').read_text()
def section(symbol):
 m=re.search(r'^[0-9a-f]+ <'+re.escape(symbol)+r'>:\n(.*?)(?=^[0-9a-f]+ <|\Z)',dis,re.M|re.S);assert m,symbol;return m[1]

parent=R/'firmware/stm32u575/RehberU575InputPark';same=[];changed=[]
for f in parent.iterdir():
 if f.is_file():(same if sha(f)==sha(F/f.name)else changed).append(f.name)
assert len(same)==81 and set(changed)=={'main.cpp','TransportHardware.h','transport_hardware.cpp'}
added={p.name for p in F.iterdir()if p.is_file()}-{p.name for p in parent.iterdir()if p.is_file()}
assert added=={'InputRawApi.h','InputRawPolicy.h','Stm32InputRaw.h'}
for n in ['Rehber_InputRawRequest','Rehber_InputRawCancel','Rehber_InputRawTake','Rehber_InputRawAuthorize','Rehber_InputRawRead','Rehber_InputRawWrite','rehber_input_raw_status']:assert n in syms,n
assert 'return inputRaw.begin(allowed);'in main and 'inputRaw.poll(stop||cable||read||!Rehber_CameraQuiescent()||!motor.healthy())'in main
assert 'bool guardVerified=false,clutchVerified=false,adcVerified=false;'in(F/'LidMotion.h').read_text()
assert 'bool passiveHoldVerified=false;'in(F/'LidMotion.h').read_text()
assert 'Rehber_LidSliderRead(float*,uint32_t*){return false;}'in(F/'lid_hardware.cpp').read_text()
assert '<Rehber_InputRawAuthorize>'in section('Rehber_InputRawRequest')
assert any('InputRawSession4poll' in k and '<'+k+'>'in section('main')for k in syms)
for ref,pins in {'U1601':{'A1':'MCU_3V3','A2':'GND','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'},'U1602':{'A1':'MCU_3V3','A2':'PWR_SCL','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'}}.items():
 for pin,net in pins.items():assert nets[ref,pin][0]==net
files=[Path(__file__),F/'main.cpp',F/'transport_hardware.cpp',F/'Stm32InputRaw.h',O/'target-build-check.json',O/'test-check.json',R/'hardware/v10/research/slider-feedback-circuit/netlist.xml']
result={'status':'PASS_NATIVE_ELF_HEX_BIN_GPIO_NETS_AND_RAW_DIAGNOSTIC_BINDING','native_ARM_binary_bytes':len(raw),'GPIO_bindings':len(bindings),'parent_files_preserved':len(same),'changed_parent_files':changed,'added_headers':sorted(added),'one_existing_I2C1_and_ADC1_owner':True,'raw_request_symbols_retained':True,'main_calls_raw_session_poll':True,'raw_diagnostic_HAL_bound':True,'calibrated_slider_provider_bound':False,'default_motion_qualifications_false':True,'main_cpp_host_executed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files}}
(O/'native-check.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(raw),'bytes')
