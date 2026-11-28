#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native ARM ELF/HEX/BIN and real-source host test checks."""
from pathlib import Path
import hashlib,json,struct,subprocess,os,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-config';F=R/'firmware/stm32u575/RehberU575CameraConfig';D=R/'release/firmware/stm32u575-camera-config';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
b=read(O/'target-build-check.json');pins=read(R/'hardware/v10/research/stm32u575-usb-cdc/usb-register-check.json')
for rel,h in {**b['source_sha256'],**b['artifacts'],**pins['source_sha256']}.items():assert sha(R/rel)==h,rel
assert pins['ordinary_GPIO_bindings']==39 and len(pins['pins'])==40 and pins['hardware_NRST_not_GPIO']
el=(D/'rehber-u575-camera-config.elf').read_bytes();raw=(D/'rehber-u575-camera-config.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
v=struct.unpack_from('<HHIIIIIHHHHHH',el,16);typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=v
assert typ==2 and machine==40 and flags&0x400 and entry&1 and phsize==32
flash={};RAM_sizes=[]
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',el,phoff+i*phsize)
 if pt!=1:continue
 if 0x20000000<=va<0x20030000:assert va+ms<=0x20030000;RAM_sizes.append(ms)
 for j,byte in enumerate(el[off:off+fs]):
  assert 0x08000000<=pa+j<0x081FC000;assert pa+j not in flash;flash[pa+j]=byte
assert flash and len(raw)==b['binary_bytes']
assert all(raw[k-0x08000000]==v for k,v in flash.items()) and max(flash)+1==0x08000000+len(raw)
sp,reset=struct.unpack_from('<II',raw);assert sp==0x20030000 and reset==entry
syms={q.split()[2]:int(q.split()[0],16) for q in (O/'symbols.txt').read_text().splitlines() if len(q.split())==3}
for name in ['Reset_Handler','SystemInit','Rehber_BoardStartupOff','Rehber_Clock160MHz','SysTick_Handler','HAL_PWREx_ConfigSupply','HAL_PWREx_ControlVoltageScaling','HAL_RCC_OscConfig','HAL_RCC_ClockConfig','Rehber_TransportBegin','Rehber_RailMillivolts','Rehber_UartBegin','Rehber_UartTransmit','Rehber_UartReceive','HAL_I2C_Mem_Read','HAL_I2C_Mem_Write','HAL_ADC_ConfigChannel','HAL_ADCEx_Calibration_Start','HAL_UARTEx_EnableFifoMode','__libc_init_array','Rehber_LoadRouteRam','Rehber_SaveRoute','Rehber_FlashSupported','Rehber_FlashRead','Rehber_FlashErase','Rehber_FlashProgram','NMI_Handler','HAL_FLASH_Program','HAL_FLASHEx_Erase','Rehber_MotorBegin','Rehber_MotorDrive','Rehber_MotorsAllOff','HAL_TIM_PWM_Start','HAL_TIM_PWM_Stop','HAL_TIM_PWM_ConfigChannel','OTG_FS_IRQHandler','Rehber_USBBegin','Rehber_USBPoll','Rehber_USBRead','Rehber_USBWrite','Rehber_USBReady','Rehber_USBEpoch','USBD_Init','USBD_Start','HAL_PCD_Init','HAL_PCD_IRQHandler','HAL_RCCEx_CRSConfig']:assert name in syms,name
assert syms['rehber_nrf_host_status']>=0x20000000 and syms['__init_array_end']-syms['__init_array_start']==8
hexbytes={};upper=0
for row in (D/'rehber-u575-camera-config.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row.startswith(':') and sum(z)%256==0 and len(z)==z[0]+5
 addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,byte in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=byte
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash

assert syms['_route_flash_start']==0x081FC000 and syms['_route_flash_end']==0x08200000
assert b'AT+CGMM' in raw and b'AT#RPOS2=' in raw
assert 0x20000000<=syms['_sdata']<=syms['_edata']<=syms['_sbss']<=syms['_ebss']<0x20030000-4096
assert syms['_heap_limit']-syms['_heap_start']==1024 and syms['_heap_limit']<=syms['_estack']-3072
assert syms['_sbrk']!=0 and '_sbrk' in (F/'syscalls.cpp').read_text()
dis=(O/'disassembly.txt').read_text();startup=dis[dis.index('<Reset_Handler>:'):dis.index('<LoopForever>:')];assert startup.index('<__libc_init_array>')<startup.index('<main>')
ctors=struct.unpack_from('<II',raw,syms['__init_array_start']-0x08000000);constructors=[syms[k] for k in syms if k.startswith('_GLOBAL__sub_I_')];assert len(constructors)==2 and set(ctors)=={k|1 for k in constructors}
assert struct.unpack_from('<I',raw,(16+73)*4)[0]==syms['OTG_FS_IRQHandler']|1
assert 'USB' in b['application_scope'] and b'READY-V10-FLASH1\n' in raw
address=syms['USBD_CDC_DeviceDesc']
start=(syms['_sidata']+address-syms['_sdata'] if 0x20000000<=address<0x20030000 else address)-0x08000000
assert raw[start]==18 and struct.unpack_from('<HH',raw,start+8)==(0x1209,1)
# All inherited hardware/application sources except main/linker/HAL switch are byte-identical.
old=R/'firmware/stm32u575/RehberU575UsbCdc';changed={'main.cpp','STM32U575.ld','stm32u5xx_hal_conf.h','transport_hardware.cpp','NrfHostApplication.h','NrfBoardController.h'};unchanged=[]
for f in old.iterdir():
 if f.is_file() and f.name not in changed:assert (F/f.name).read_bytes()==f.read_bytes(),f.name;unchanged.append(f.name)
for name,irq in [('GPDMA1_Channel0_IRQHandler',29),('DCMI_PSSI_IRQHandler',119)]:
 assert name in syms and struct.unpack_from('<I',raw,(16+irq)*4)[0]==syms[name]|1
assert syms['_camera_buffer_start']==syms['rehber_camera_image']==0x20040000 and syms['_camera_buffer_end']==0x200C0000
assert 0x20000000<=syms['_camera_nodes_start']<syms['_camera_nodes_end']<=0x20010000 and syms['_camera_nodes_end']-syms['_camera_nodes_start']==16*36
for name in ['Rehber_CameraBegin','Rehber_CameraRequest','Rehber_CameraCancel','Rehber_CameraPoll','Rehber_CameraRelease','Rehber_CameraData','Rehber_CameraStatus','HAL_DMAEx_List_BuildNode','HAL_DMAEx_List_Start_IT','HAL_DMA_Abort','HAL_DCMI_Init']:assert name in syms,name
# Camera SRAM is NOBITS/NOLOAD, not copied into the flash binary or startup BSS.
sram3_segments=[]
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',el,phoff+i*phsize)
 if pt==1 and va==0x20040000:sram3_segments.append((fs,ms));assert fs==0 and ms==512*1024
assert len(sram3_segments)==1
main=(F/'main.cpp').read_text();assert 'Rehber_CameraRequest(' not in main and 'Rehber_CameraPoll(HAL_GetTick())' in main
previous=R/'hardware/v10/research/stm32u575-camera-dma';checks=read(previous/'core-test-check.json');assert checks['status']=='PASS'
for name in ['CameraDmaCore.h','JpegFrame.h','CameraDmaHardware.h','camera_dma_hardware.cpp']:
 assert (F/name).read_bytes()==(R/'firmware/stm32u575/RehberU575CameraDma'/name).read_bytes(),name
control=read(R/'hardware/v10/research/stm32u575-camera-control/control-test-check.json');registers=read(R/'hardware/v10/research/stm32u575-camera-control/control-register-check.json');assert control['status']==registers['status']=='PASS' and control['source_scenarios']==88 and len(registers['SDK_constants'])==26
for proof in [control,registers]:
 for rel,h in proof['source_sha256'].items():assert sha(R/rel)==h,rel
transport=(F/'transport_hardware.cpp').read_text().replace('#include "CameraControlHardware.h"\n','').replace('static bool cameraTransaction=false;\n','')
a=transport.index('extern "C" bool Rehber_CameraRegisterRead16(');z=transport.index('extern "C" bool Rehber_RailMillivolts',a);assert transport[:a]+transport[z:]==(old/'transport_hardware.cpp').read_text()
assert main.count('Rehber_CameraPowerProbeBegin(')==1 and 'cameraPower.poll(stop||cable)' in main and 'app.poll(read,stop,cable||cameraPower.busy()||cameraConfig.busy())' in main and '!cameraPower.busy()&&!cameraConfig.busy()&&app.serviceReady()' in main
assert 'Rehber_CameraRequest(' not in main
for name in ['Rehber_CameraClockStart','Rehber_CameraClockStop','Rehber_CameraClockReady','Rehber_CameraControlArm','Rehber_CameraControlCancel','Rehber_CameraRegisterRead16','Rehber_CameraRegisterWrite16','Rehber_CameraIdentify','Rehber_CameraIdentified','HAL_TIM_PWM_DeInit','HAL_I2C_GetState']:
 assert name in syms,name
for rel,h in checks['source_sha256'].items():assert sha(R/rel)==h,rel
netfile=R/'hardware/v10/research/stm32u575-usb-vbus/full-candidate/netlist.xml'
xml=ET.parse(netfile).getroot();camera_bits=[]
for bit,net,pad in [(0,'CAM_IO_EN','B1'),(1,'CAM_ANALOG_EN','C3'),(2,'CAM_CORE_EN','C1'),(3,'CAM_PWDN_CMD','C2'),(4,'CAM_RESET_N_CMD','D1')]:
 node=next(q for q in xml.findall('nets/net') if q.attrib['name']==net)
 io=[q for q in node.findall('node') if q.attrib.get('ref')=='U101'];assert len(io)==1 and io[0].attrib['pin']==pad and io[0].attrib['pinfunction']=='P0_'+str(bit)
 camera_bits.append(dict(bit=bit,net=net,expander_ref='U101',native_pad=pad,function=io[0].attrib['pinfunction']))
files=[Path(__file__),netfile,O/'target-build-check.json',previous/'core-test-check.json',R/'hardware/v10/research/stm32u575-camera-control/control-test-check.json',R/'hardware/v10/research/stm32u575-camera-control/control-register-check.json',R/'hardware/v10/research/stm32u575-camera-power/power-test-check.json',*sorted(F.iterdir()),*sorted(D.iterdir()),R/'hardware/v10/research/stm32u575-usb-cdc/usb-native-check.json',R/'hardware/v10/research/stm32u575-usb-cdc/usb-register-check.json']
power=read(R/'hardware/v10/research/stm32u575-camera-power/power-test-check.json');assert power['status']=='PASS' and power['power_probe_scenarios']==1483 and power['application_scenarios']==27
for rel,h in power['source_sha256'].items():assert sha(R/rel)==h,rel
for name in ['Rehber_CameraPowerProbeBegin','Rehber_CameraPowerProbeStop','Rehber_CameraConfigProbeBegin','Rehber_CameraConfigProbeStop']:assert name in syms,name
controller=(F/'NrfBoardController.h').read_text();application=(F/'NrfHostApplication.h').read_text();probe=(F/'Stm32CameraPowerProbe.h').read_text()
assert controller.count('NrfExpander iox_')==1 and 'peripheralLatch_' not in controller and 'cameraLease_' in controller and 'cameraLeaseActive()' in application
assert 'Rehber_CameraRequest(' not in probe and 'Rehber_CameraControlArm(power_.interfaceReady())' in probe
base=R/'firmware/stm32u575/RehberU575CameraPower'
for name in ['camera_control_hardware.cpp','camera_dma_hardware.cpp','transport_hardware.cpp','CameraDmaCore.h','JpegFrame.h','CameraDmaHardware.h','STM32U575.ld','BoardPins.h']:
 assert (F/name).read_bytes()==(base/name).read_bytes(),name
rawcore=(R/'firmware/esp32/RehberV10/CameraPower.h').read_text();ported=(F/'CameraPower.h').read_text();assert ported[ported.index('enum class CameraPowerState'):]==rawcore[rawcore.index('enum class CameraPowerState'):]
config=read(O/'config-test-check.json');program=read(O/'program-source-check.json');assert config['status']=='PASS' and config['executor_scenarios']==557 and config['integration_scenarios']==2016 and program['operations']==246
for proof in [config,program]:
 for rel,h in proof['source_sha256'].items():assert sha(R/rel)==h,rel
for name in ['NrfBoardController.h','NrfHostApplication.h','Stm32CameraPowerProbe.h','CameraPower.h','CameraBoardProfile.h']:
 assert (F/name).read_bytes()==(base/name).read_bytes(),name
assert main.count('Rehber_CameraConfigProbeBegin(')==1 and 'cameraConfig.poll(stop||cable)' in main
assert 'Rehber_CameraRequest(' not in (F/'Stm32CameraConfigProbe.h').read_text()
files.extend([O/'config-test-check.json',O/'program-source-check.json'])
d=dict(status='NATIVE_ARM_NONBLOCKING_OV3660_JPEG_CONFIGURATION_PROBE_CHECKS_PASS' ,flash_binary_bytes=len(raw),initialized_data_bytes=syms['_edata']-syms['_sdata'],zeroed_SRAM1_BSS_bytes=syms['_ebss']-syms['_sbss'],SRAM1_budget_bytes=192*1024,camera_NOLOAD_SRAM3_bytes=512*1024,camera_SRAM3_address='0x20040000',finite_DMA_nodes=16,node_bytes=36,node_bank_contained=True,native_ARM=True,ELF_HEX_BIN_equal=True,camera_DMA_IRQ_vectors_bound=True,USB_IRQ_vector_bound=True,CXX_constructors_before_main=True,unchanged_USB_motor_flash_transport_application_sources=unchanged,GPIO_pin_nets_checked=40,camera_pins=12,core_tests=checks['output'],control_tests=control['output'],camera_clock_component=True,camera_SCCB_component=True,camera_identity_component=True,camera_clock_active_by_default=False,SDK_control_constants=26,hardware_effects_mocked=True,structural_JPEG_only=True,entropy_decode=False,sensor_configuration_ported=True,manual_configuration_probe_integrated=True,source_program_operations=246,configuration_readback_registers=20,configuration_test_scenarios=557,configuration_integration_scenarios=2016,nominal_sensor_PCLK_Hz=10000000,nominal_sensor_SYSCLK_Hz=50000000,actual_pixel_clock_measured=False,camera_power_ported=True,camera_application_integrated=False,manual_bounded_power_identity_probe_integrated=True,power_probe_scenarios=power['power_probe_scenarios'],power_probe_assertions=power['power_probe_assertions'],power_IO_failure_positions=1465,new_application_scenarios=27,new_application_assertions=power['application_assertions'],single_IOX_latch_owner=True,camera_IOX_pin_nets=camera_bits,camera_lease_blocks_radio_and_service=True,rail_voltage_measured=False,capture_armed_by_default=False,USB_private_test_VID_PID='1209:0001',product_distributable=False,physical_test=False,flashed=False,complete_firmware=False,full_fit_proven=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files if f.is_file()})
(O/'config-native-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Nonblocking UXGA JPEG configuration probe native ARM proof PASS:',len(raw),'flash;512KiB separate SRAM3; no actual sensor capture.')
