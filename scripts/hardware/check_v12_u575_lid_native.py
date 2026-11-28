#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent ELF/HEX/BIN, actual native pin-net and source ownership checks."""
from pathlib import Path
import hashlib,json,re,struct,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-lid-control';F=R/'firmware/stm32u575/RehberU575LidControl';D=R/'release/firmware/stm32u575-lid-control';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'target-build-check.json');t=read(O/'lid-test-check.json')
for proof in [b,t]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
el=(D/'rehber-u575-lid-control.elf').read_bytes();raw=(D/'rehber-u575-lid-control.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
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
for symbol in ['main','Reset_Handler','__libc_init_array','Rehber_LidConfigure','Rehber_LidMove','Rehber_LidStop','Rehber_LidImageAllowed','Rehber_LidHardwareBegin','Rehber_LidHardwareCut','Rehber_LidHardwareQuiet','Rehber_LidPwmBegin','Rehber_LidPwmPulse','Rehber_LidRegisterRead','Rehber_LidRegisterWrite','Rehber_LidElectricalRead','Rehber_CameraConfigProbeBegin','Rehber_CameraPowerProbeBegin','Rehber_CameraRequest','Rehber_SaveRoute','Rehber_USBBegin','OTG_FS_IRQHandler','DCMI_PSSI_IRQHandler','GPDMA1_Channel0_IRQHandler','rehber_lid_status']:assert symbol in syms,symbol
assert syms['_camera_buffer_start']==0x20040000 and syms['_camera_buffer_end']==0x200c0000 and syms['_camera_nodes_end']-syms['_camera_nodes_start']==576
assert syms['_route_flash_start']==0x081fc000 and syms['_route_flash_end']==0x08200000 and syms['_ebss']+4096<=syms['_estack']
hexbytes={};upper=0
for row in (D/'rehber-u575-lid-control.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row[0]==':' and sum(z)%256==0 and len(z)==z[0]+5
 addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,byte in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=byte
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
spec=read(R/'hardware/v10/research/servo-camera-circuit/circuit-spec.json');xml=E.parse(R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml').getroot();nets={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):nets[node.get('ref'),node.get('pin')]=(net.get('name'),node.get('pinfunction'))
source=(F/'BoardPins.h').read_text();bindings=re.findall(r'static const RehberPin (\w+) = \{GPIO([A-Z]),GPIO_PIN_(\d+),(\d+)\}; /\* ([A-Z]\d+)',source)
assert len(bindings)==51 and len({('P'+p+bit)for role,p,bit,af,ball in bindings})==51
for role,port,bit,af,ball in bindings:
 net,gpio=nets['U201',ball];assert gpio=='P'+port+bit,(role,ball,gpio)
 if ball in spec['MCU_allocation']:assert net==spec['MCU_allocation'][ball]['net']
assert nets['U201','G17'][0]=='MCU_EN' and not any(ball=='G17'for *_,ball in bindings)
transport=(F/'transport_hardware.cpp').read_text();assert transport.count('static I2C_HandleTypeDef ')==1 and transport.count('static ADC_HandleTypeDef ')==1
assert 'static ADC_HandleTypeDef ' not in (F/'lid_hardware.cpp').read_text()
main=(F/'main.cpp').read_text();systick=main[main.index('void SysTick_Handler'):main.index('static void latched_fault')];assert 'Lid' not in systick and 'heartbeat' not in systick
assert 'static rehber::lid::LidMotion lid(lidIo)' in main and 'lid.poll(stop||cable)' in main and 'if(!Rehber_LidHardwareBegin())' in main
assert 'MotionProfile' in main and 'Rehber_LidConfigure' in main and 'pwm.verified' in (F/'LidMotion.h').read_text()
parent=R/'firmware/stm32u575/RehberU575CameraConfig';changed=[];same=[]
for old in parent.iterdir():
 if not old.is_file():continue
 if sha(old)==sha(F/old.name):same.append(old.name)
 else:changed.append(old.name)
assert set(changed)=={'BoardPins.h','board_init.c','transport_hardware.cpp','NrfHostApplication.h','main.cpp','STM32U575.ld'}
getter='bool cameraLeaseActive()const{return power_.cameraLeaseActive();}\n '
assert (F/'NrfHostApplication.h').read_text().replace(getter,'')==(parent/'NrfHostApplication.h').read_text()
rows={q['test']:q for q in t['tests']};assert rows['u575_lid_motion_test']['scenarios']==810 and rows['u575_lid_motion_test']['operation_failpoints']==766 and rows['u575_lid_hall_test']['scenarios']==73 and rows['u575_lid_hardware_test']['scenarios']==34 and rows['u575_lid_transport_test']['scenarios']==95 and rows['u575_lid_native_session_test']['native_sessions']==2
d=dict(status='NATIVE_ARM_LID_CONTROL_COMPONENT_PASS',flash_binary_bytes=len(raw),initialized_data_bytes=syms['_edata']-syms['_sdata'],constructor_table_bytes=syms['__init_array_end']-syms['__init_array_start'],zeroed_BSS_bytes=syms['_ebss']-syms['_sbss'],camera_NOLOAD_bytes=524288,DMA_descriptor_bytes=576,GPIO_pin_net_bindings=51,hardware_NRST_not_GPIO=True,ELF_HEX_BIN_equal=True,shared_single_I2C1_ADC1=True,heartbeat_not_in_interrupt=True,motion_disabled_without_explicit_profile=True,manual_lid_services_linked=True,new_native_Hall_ADC_TIM3_driver=True,inherited_target_files_byte_preserved=same,changed_target_files=changed,tests=t['tests'],hardware_effects_mocked=True,native_camera_owner_effects_mocked=True,actual_pin_PWM_ADC_Hall_motor_measurements=False,physical_test=False,flashed=False,Android_lid_controls_bound=False,actual_camera_capture_gate_bound=False,mechanical_guard_clutch_qualified=False,full_fit=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'target-build-check.json',O/'lid-test-check.json',*F.iterdir()]if p.is_file()})
(O/'native-check.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:d[k]for k in ['flash_binary_bytes','initialized_data_bytes','constructor_table_bytes','zeroed_BSS_bytes','GPIO_pin_net_bindings','shared_single_I2C1_ADC1']}),flush=True)
