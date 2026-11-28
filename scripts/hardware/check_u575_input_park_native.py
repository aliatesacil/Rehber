#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent ELF/HEX/BIN, actual native pin-net and source ownership checks."""
from pathlib import Path
import hashlib,json,re,struct,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-input-park';F=R/'firmware/stm32u575/RehberU575InputPark';D=R/'release/firmware/stm32u575-input-park';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'target-build-check.json');t=read(O/'read-test-check.json')
for proof in [b,t]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
el=(D/'rehber-u575-input-park.elf').read_bytes();raw=(D/'rehber-u575-input-park.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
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
for row in (D/'rehber-u575-input-park.hex').read_text().splitlines():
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
parent=R/'firmware/stm32u575/RehberU575ClutchFeedback';same=[];changed=[]
for f in parent.iterdir():
 if not f.is_file():continue
 (same if sha(f)==sha(F/f.name)else changed).append(f.name)
assert set(changed)=={'main.cpp','TransportHardware.h','transport_hardware.cpp'}
added={f.name for f in F.iterdir()if f.is_file()}-{f.name for f in parent.iterdir()if f.is_file()}
assert added=={'InputHallPark.h','InputHallParkPolicy.h','Stm32InputHallPark.h'}
assert transport.startswith('#include "InputHallParkPolicy.h"\n'+(parent/'transport_hardware.cpp').read_text())
without=main.replace('#include "Stm32InputHallPark.h"\n','').replace('static rehber::lid::Stm32InputHallParkIo inputParkIo;\nstatic rehber::lid::InputHallPark inputPark(inputParkIo);\n','').replace('&&inputPark.allCommandsAcked()','').replace('||!inputPark.allCommandsAcked()','').replace(' inputPark.begin();\n','').replace('  if(lidPark.ready()||lidPark.state()==LidSensorPark::State::Failed)inputPark.poll();\n','')
without=''.join(line for line in without.splitlines(keepends=True)if 'rehber_input_park_status'not in line)
assert without==(parent/'main.cpp').read_text(),'Unintended change to existing main behavior'
assert main.count('inputPark.allCommandsAcked()')==3
for ref in ['U1601','U1602']:
 component=next(v for v in xml.findall('./components/comp')if v.get('ref')==ref);fields={v.get('name'):v.text for v in component.findall('./fields/field')};assert fields['MPN']=='TMAG3001A1YBGR'
for ref,pins in {'U1601':{'A1':'MCU_3V3','A2':'GND','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'},'U1602':{'A1':'MCU_3V3','A2':'PWR_SCL','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'}}.items():
 for pin,net in pins.items():assert nets[ref,pin][0]==net
for symbol in ['Rehber_InputHallParkBusReady','Rehber_InputHallParkRead','Rehber_InputHallParkWrite','rehber_input_park_status']:assert symbol in syms
core=next(k for k in syms if 'InputHallPark4pollEv' in k);assert '<'+core+'>' in section('main')
for suffix,called in [('9availableEv','Rehber_InputHallParkBusReady'),('4readEhhPhj','Rehber_InputHallParkRead'),('5writeEhhh','Rehber_InputHallParkWrite')]:
 symbol=next(k for k in syms if 'Stm32InputHallParkIo' in k and k.endswith(suffix));assert '<'+called+'>' in section(symbol)
assert '<HAL_I2C_Mem_Read>' in section('Rehber_InputHallParkRead')
assert '<HAL_I2C_Mem_Write>' in section('Rehber_InputHallParkWrite')
ready=section('Rehber_InputHallParkBusReady')
for register in ['PRIMASK','BASEPRI','FAULTMASK']:assert register in ready
assert '<Rehber_LidHardwareQuiet>' in ready
for symbol in ['Rehber_InputHallParkRead','Rehber_InputHallParkWrite','Rehber_InputHallParkBusReady']:
 assert '<HAL_GPIO_WritePin>'not in section(symbol)
offset=syms['Rehber_LidSliderRead']-0x08000000;assert raw[offset:offset+4]==bytes.fromhex('00207047')
assert 'bool guardVerified=false,clutchVerified=false,adcVerified=false;'in(F/'LidMotion.h').read_text()
assert 'bool passiveHoldVerified=false;'in(F/'LidMotion.h').read_text()
rows={v['test']:v for v in t['tests']};assert rows['u575_input_park_test']['lifecycle_scenarios']==69 and rows['u575_input_park_transport_test']['scenarios']==18 and rows['u575_input_park_boot_test']['scenarios']==6
result={'status':'PASS_NATIVE_ARM_BOOT_INPUT_SENSOR_SLEEP_COMMAND_BINDING','binary_bytes':len(raw),'ELF_HEX_BIN_equal':True,'GPIO_pin_net_bindings':58,'same_parent_target_files':same,'changed_parent_target_files':changed,'added_target_files':sorted(added),'all_old_transport_implementation_bytes_preserved':True,'old_main_code_preserved_apart_from_explicit_park_gates_status_and_poll':True,'native_ARM_boot_park_core_adapter_and_HAL_calls_bound':True,'foreground_and_PRIMASK_BASEPRI_FAULTMASK_guards':True,'no_GPIO_write_calls_in_new_native_transport_entrypoints':True,'shared_single_I2C1_ADC1':True,'input_read_and_sleep_command_addresses_match_v25_native_pin_nets':True,'sleep_readback_does_not_wake_sensor_because_not_attempted':True,'sleep_command_ACK_not_physical_current_proof':True,'new_position_provider_still_false':True,'default_motion_disabled':True,'CRC_on_alternate_framing_recovery_unsupported':True,'physical_sleep_current_or_retention_verified':False,'calibrated_input_provider_or_full_firmware_complete':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'target-build-check.json',O/'read-test-check.json',R/'hardware/v10/research/slider-feedback-circuit/netlist.xml',*F.iterdir()]if p.is_file()}}
(O/'native-check.json').write_text(json.dumps(result,indent=2)+'\n');print('Native ARM sleep task and shared HAL binding verified;',len(same),'old files unchanged;',len(raw),'binary bytes. Physical sleep not verified.')
