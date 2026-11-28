#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent ELF/HEX/BIN, actual native pin-net and source ownership checks."""
from pathlib import Path
import hashlib,json,re,struct,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-logic-power';F=R/'firmware/stm32u575/RehberU575LogicPower';D=R/'release/firmware/stm32u575-logic-power';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=read(O/'target-build-check.json');t=read(O/'read-test-check.json')
for proof in [b,t]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
el=(D/'rehber-u575-logic-power.elf').read_bytes();raw=(D/'rehber-u575-logic-power.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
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
for row in (D/'rehber-u575-logic-power.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row[0]==':' and sum(z)%256==0 and len(z)==z[0]+5
 addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,byte in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=byte
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
spec=read(R/'hardware/v10/research/servo-camera-circuit/circuit-spec.json');xml=E.parse(R/'hardware/v10/research/wrist-vitals/rail-sense/netlist.xml').getroot();nets={}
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
main=(F/'main.cpp').read_text();systick=main[main.index('void SysTick_Handler'):main.index('static void latched_fault')];assert 'Lid' not in systick and 'heartbeat' not in systick
assert 'static rehber::lid::LidMotion lid(lidIo)' in main and 'lid.poll(stop||cable)' in main and 'if(!Rehber_LidHardwareBegin())' in main
assert 'MotionProfile' in main and 'Rehber_LidConfigure' in main and 'pwmQualified(p.pwm)' in (F/'LidMotion.h').read_text()
parent=R/'firmware/stm32u575/RehberU575HealthIsolate';changed=[];same=[]
for old in parent.iterdir():
 if not old.is_file():continue
 if sha(old)==sha(F/old.name):same.append(old.name)
 else:changed.append(old.name)
assert set(changed)=={'VitalsHardware.cpp','NrfHostApplication.h','main.cpp','STM32U575.ld'}
assert {f.name for f in F.iterdir() if f.is_file()}-{f.name for f in parent.iterdir() if f.is_file()}=={'LogicEnableHardware.h','Stm32LogicPower.h','LogicPowerApi.h'}
assert 'rehber::lid::pulseWithin(profile,requestedPulse)' in (F/'lid_hardware.cpp').read_text()
assert 'period_us>=3000' in (F/'LidPwmBounds.h').read_text()
# Check both native low-level wrappers really call the pose gate in ARM code.
dis=(O/'disassembly.txt').read_text()
def section(symbol):
 match=re.search(r'^[0-9a-f]+ <'+re.escape(symbol)+r'>:\n(.*?)(?=^[0-9a-f]+ <|\Z)',dis,re.M|re.S);assert match,symbol;return match[1]
assert '<Rehber_VitalsPinsBegin>' in section('Rehber_BoardStartupOff')
assert '<Rehber_VitalsLedOff>' in section('_ZN10rehber_v1113Stm32NrfBoard12vitalsLedOffEv')
for sym in ['Rehber_CameraRequest','Rehber_CameraPoll']:assert '<Rehber_LidImageAllowed>' in section(sym),sym
assert main.index('lid.poll(stop||cable)')<main.index('capture.poll((stop||cable)&&!readControl.borrowed())')
assert 'capture.busy()||lid.busy()'in main and '!capture.busy()'in main
assert 'app.poll(read,stop,cable||readControl.busy()||capture.busy()||lid.busy()||cameraPower.busy()||cameraConfig.busy(),true,healthPower.ownsLease())'in main
assert 'readControl.poll(read,stop,cable)'in main
assert not re.search(r'capture\.(begin|configure)\(',main[main.index('extern "C" int main'):])
assert 'Rehber_CameraPoll(Rehber_TransportNow())'in (F/'Stm32CameraPowerProbe.h').read_text()
assert 'ShutdownFirstRail' in (F/'CameraPower.h').read_text() and 'audited_=true;return;' in (F/'CameraPower.h').read_text()
assert 'Rehber_LidCapturePoseCheck' in (F/'Stm32LidCapture.h').read_text()
assert 'lid.poll(pressed(REHBER_BUTTON_STOP)||pressed(REHBER_USB_VBUS_N))' in main
assert 'uint32_t(now-lastSample_.electrical.at)<=20' in (F/'LidMotion.h').read_text()
rows={q['test']:q for q in t['tests']}
assert rows['u575_logic_power_read_test']['scenarios']==48 and rows['u575_logic_power_motion_test']['scenarios']==824 and rows['u575_logic_power_application_test']['scenarios']==33 and rows['u575_logic_power_capture_test']['scenarios']==1426
assert rows['u575_logic_power_hardware_test']['scenarios']==48
assert 'app.status().haptic==rehber_v10::HapticState::Fault' in main
assert '(!Rehber_ReadBusy()&&(lid.busy()||capture.busy()))' in main
assert 'KEEP(*(.text.Rehber_Read*))'in (F/'STM32U575.ld').read_text()
assert 'externalReadOwner||stopPressed' in (F/'NrfHostApplication.h').read_text()
assert (F/'NrfHostApplication.h').read_text().count('rehber_v10::HapticCues haptic_')==1
assert 'haptic_.begin(io_.nowMs())'in (F/'NrfHostApplication.h').read_text()
assert 'phase_!=MotionPhase::Stopping' in (F/'LidMotion.h').read_text()

for sym in ['Rehber_MotionBegin','Rehber_MotionTake','Rehber_MotionStop','Rehber_VitalsMotionPinsReady','Rehber_VitalsMotionEpoch','Rehber_VitalsInvalidateReading','rehber_health_motion_status']:assert sym in syms,sym
assert '<Rehber_MotionBegin>' not in section('main')
assert 'healthMotion.poll(stop||cable||!healthPower.ready())' in main
assert main.index('app.poll(read,stop,')<main.index('healthPower.poll(stop||cable||!motor.healthy())')
assert transport.count('HAL_I2C_Mem_Read(&bus,0x19<<1')==1
assert transport.count('HAL_I2C_Mem_Write(&bus,0x19<<1')==1
for signature in ['Rehber_RegisterRead','Rehber_RegisterWrite','Rehber_CameraRegisterRead16','Rehber_CameraRegisterWrite16','Rehber_LidTransportAuthorize','Rehber_LidElectricalRead']:
 body=transport[transport.index('bool '+signature):].split('\n}')[0]
 assert 'motionTransaction' in body,signature
assert '!motionTransaction&&!lidTransaction&&!cameraTransaction' in transport
assert 'HAL_I2C_Mem_Read(&bus,0x19<<1,reg,I2C_MEMADD_SIZE_8BIT,bytes,uint16_t(count),2)' in transport
assert 'HAL_I2C_Mem_Write(&bus,0x19<<1,reg,I2C_MEMADD_SIZE_8BIT,&value,1,2)' in transport
for sym in ['Rehber_RegisterRead','Rehber_RegisterWrite']:
 body=transport[transport.index('bool '+sym):].split('\n')[0]
 assert '(address==0x20||address==0x75)' in body
assert rows['u575_logic_power_test']['scenarios']>=67000

assert '<HAL_I2C_Mem_Read>' in section('_ZN12_GLOBAL__N_114Stm32MotionBus4readEhPhj')
assert '<HAL_I2C_Mem_Write>' in section('_ZN12_GLOBAL__N_114Stm32MotionBus5writeEhh')
motion_grant=next(k for k in syms if k.startswith('_ZNK')and 'Stm32MotionIo' in k and 'Stm32LogicPower' in k and k.endswith('13motionGrantedEv'))
assert '<Rehber_VitalsMotionEpoch>' in section(motion_grant)
assert '<Rehber_VitalsMotionPinsReady>' in section(motion_grant)

for sym in ['Rehber_HealthRailsBegin','Rehber_HealthRailsTake','Rehber_HealthRailsCancel','Rehber_HealthAdcPinsReady','Rehber_BoardStartupReady','rehber_health_adc_status']:assert sym in syms,sym
assert '<Rehber_BoardStartupReady>' in section('Rehber_TransportBegin')
assert '<Rehber_BoardStartupOff>' not in section('Rehber_TransportBegin')
assert '<Rehber_HealthRailsBegin>' not in section('main')
assert 'if(!healthPower.claimsAdc()){if(stop||cable)healthRails.cancel();else healthRails.poll();}' in main
assert 'transportAttempted=true;' in transport and 'adcTransaction' in transport and 'adcPoisoned' in transport
assert 'ADC_CHANNEL_10:ADC_CHANNEL_12' in transport
assert 'HAL_ADC_PollForConversion(&adc,2)' in transport
assert 'HealthRailMonitor' in (F/'Stm32HealthRailIo.h').read_text() or 'HealthRailMonitor.h' in (F/'Stm32HealthRailIo.h').read_text()
assert nets['U201','H12']==('VITALS_LOGIC_SENSE','PA5')
assert nets['U201','K14']==('VITALS_LED_SENSE','PA7')

# Inspect actual ARM accesses/calls, not merely declarations in source.
health_adc=section('_Z22Rehber_HealthAdcSampleN6rehber6health9RailInputERt')
for symbol in ['HAL_ADC_ConfigChannel','HAL_ADC_Start','HAL_ADC_PollForConversion','HAL_ADC_GetValue','HAL_ADC_Stop']:assert '<'+symbol+'>' in health_adc,symbol
factory_code=section('_Z25Rehber_HealthAdcFactory14v')
assert len(re.findall(r'\bldrb(?:\.w)?\s+\w+, \[\w+, #(?:165|166)\]',factory_code))==2 and not re.search(r'\bldrh',factory_code)
assert section('main').count('<Rehber_BoardStartupOff>')==1
assert '<Rehber_VitalsStartupReady>' in section('Rehber_BoardStartupReady')

assert 'Rehber_VitalsIsolate' in syms
assert '<Rehber_VitalsIsolate>' in section('_ZN10rehber_v1113Stm32NrfBoard13vitalsIsolateEv')
controller=(F/'NrfBoardController.h').read_text()
assert controller.count('if(!io_.vitalsIsolate())return false;')==2
assert 'if(!io_.vitalsLedOff())return false;' not in controller
assert 'virtual bool vitalsIsolate() { return false; }' in controller
assert rows['u575_logic_power_isolation_test']['scenarios']==45

# GPIO ownership matches the actual current hardware netlist, not aliases.
assert nets['U1503','C2']==('VITALS_IO_ENABLE_3V3','OE')
assert nets['U1504','C2']==('VITALS_IO_ENABLE_3V3','OE')
assert nets['U1507','B2']==('VITALS_LED_EN_3V3','ON')
assert nets['U1506','3']==('VITALS_LOGIC_EN_3V3','EN')
assert nets['U1505','2']==('VITALS_RESET_RELEASE_3V3','A')
assert nets['U1504','A1']==('VITALS_MFIO_3V3','B2')
iso_code=section('Rehber_VitalsIsolate')
for symbol in ['Rehber_VitalsInvalidate','HAL_GPIO_WritePin','HAL_GPIO_Init']:assert '<'+symbol+'>' in iso_code,symbol

for sym in ['Rehber_LogicPowerConfigure','Rehber_LogicPowerBegin','Rehber_LogicPowerStop','Rehber_LogicPowerReady','rehber_logic_power_status']:assert sym in syms,sym
assert '<Rehber_LogicPowerBegin>' not in section('main')
assert 'healthPower.ownsLease()' in main
assert 'power_.vitalsLeaseActive()&&!externalVitalsOwner' in (F/'NrfHostApplication.h').read_text()
assert 'Stm32MotionSession<rehber::health::Stm32LogicPower<NrfHostApplication>>' in main
assert main.count('!healthPower.claimsAdc()')>=3
assert 'healthPower.poll(stop||cable||!motor.healthy())' in main

assert '<_ZNK6rehber6health18LogicPowerSequence5readyEv>' in section(motion_grant)
assert main.count('HealthRailMonitor healthRails')==1
for name in ['Rehber_LogicEnable','Rehber_InterfaceEnable']:
 symbol=next(k for k in syms if k.startswith('_Z') and name in k)
 code=section(symbol)
 for called in ['Rehber_VitalsInvalidate','HAL_GPIO_WritePin','Rehber_VitalsIsolate']:assert '<'+called+'>' in code,(name,called)
assert rows['u575_logic_power_binding_test']['scenarios']>=15
assert rows['u575_logic_power_lease_test']['scenarios']==586

d=dict(status='NATIVE_ARM_LOGIC_POWER_PASS',flash_binary_bytes=len(raw),initialized_data_bytes=syms['_edata']-syms['_sdata'],constructor_table_bytes=syms['__init_array_end']-syms['__init_array_start'],zeroed_BSS_bytes=syms['_ebss']-syms['_sbss'],camera_NOLOAD_bytes=524288,DMA_descriptor_bytes=576,GPIO_pin_net_bindings=58,hardware_NRST_not_GPIO=True,ELF_HEX_BIN_equal=True,shared_single_I2C1_ADC1=True,heartbeat_not_in_interrupt=True,motion_disabled_without_explicit_profile=True,manual_lid_services_linked=True,manual_pose_capture_and_ticket_services_linked=True,lowlevel_ARM_pose_gate_calls=True,default_capture_unqualified_off=True,synthetic_JPEG_tests_only=True,new_native_Hall_ADC_TIM3_driver=True,inherited_target_files_byte_preserved=same,changed_target_files=changed,new_target_files=['LogicEnableHardware.h','Stm32LogicPower.h','LogicPowerApi.h'],health_GPIO_OFF_adapter_bound=True,health_GPIOs_bound=True,shared_PRE_controller_implemented=True,health_auto_start=False,health_sensor_protocol_bound=False,motion_FIFO_and_HAL_bound=True,motion_autostart=False,motion_logic_power_enable_implemented=True,logic_power_sequence_bound=True,default_measured_profile_supplied=False,motion_hubfeed_bound=False,health_ADC_monitor_bound=True,health_ADC_autostart=False,health_ADC_thresholds_qualified=False,boot_GPIO_initialization_called_once=True,full_health_GPIO_isolation_in_PRE_owner=True,analog_rail_discharge_verified=False,health_LED_enable_API_present=False,carrier_333Hz_profile_supported=True,default_PWM_profile_enabled=False,tests=t['tests'],hardware_effects_mocked=True,native_camera_owner_effects_mocked=True,actual_pin_PWM_ADC_Hall_motor_measurements=False,physical_test=False,flashed=False,physical_READ_aim_step_capture_bound=True,sole_active_physical_READ_owner=True,single_existing_haptic_engine=True,borrowed_image_retained_across_cancellation=True,Android_lid_controls_bound=False,OCR_audio_bound=False,actual_camera_capture_gate_bound=True,mechanical_guard_clutch_qualified=False,full_fit=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p)for p in [Path(__file__),O/'target-build-check.json',O/'read-test-check.json',R/'firmware/health/VitalReadingGate.h',R/'hardware/v10/research/wrist-vitals/rail-sense/netlist.xml',*F.iterdir()]if p.is_file()})
(O/'native-check.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:d[k]for k in ['flash_binary_bytes','initialized_data_bytes','constructor_table_bytes','zeroed_BSS_bytes','GPIO_pin_net_bindings','shared_single_I2C1_ADC1']}),flush=True)
