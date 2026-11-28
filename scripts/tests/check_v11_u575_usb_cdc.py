#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native ARM ELF/HEX/BIN and real-source host test checks."""
from pathlib import Path
import hashlib,json,struct,subprocess,os,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-usb-cdc';F=R/'firmware/stm32u575/RehberU575UsbCdc';D=R/'release/firmware/stm32u575-usb-cdc';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
b=read(O/'target-build-check.json');pins=read(O/'usb-register-check.json')
for rel,h in {**b['source_sha256'],**b['artifacts'],**pins['source_sha256']}.items():assert sha(R/rel)==h,rel
assert pins['ordinary_GPIO_bindings']==39 and len(pins['pins'])==40 and pins['hardware_NRST_not_GPIO']
el=(D/'rehber-u575-usb-cdc.elf').read_bytes();raw=(D/'rehber-u575-usb-cdc.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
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
assert syms['rehber_nrf_host_status']>=0x20000000 and syms['__init_array_end']-syms['__init_array_start']==4
hexbytes={};upper=0
for row in (D/'rehber-u575-usb-cdc.hex').read_text().splitlines():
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
ctor=struct.unpack_from('<I',raw,syms['__init_array_start']-0x08000000)[0];constructors=[syms[k] for k in syms if k.startswith('_GLOBAL__sub_I_')];assert len(constructors)==1 and ctor==(constructors[0]|1)
assert struct.unpack_from('<I',raw,(16+73)*4)[0]==syms['OTG_FS_IRQHandler']|1
assert 'USB' in b['application_scope'] and b'READY-V10-FLASH1\n' in raw
address=syms['USBD_CDC_DeviceDesc']
start=(syms['_sidata']+address-syms['_sdata'] if 0x20000000<=address<0x20030000 else address)-0x08000000
assert raw[start]==18 and struct.unpack_from('<HH',raw,start+8)==(0x1209,1)
results={};env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')
U=O/'sources/usb'
for label,test,includes in [('application','u575_usb_application_test.cpp',[R/'firmware/protocol']),('usb-abort','u575_usb_abort_test.cpp',[R/'tests/stubs/u575_usb_stubs',F,U/'Core/Inc',U/'Class/CDC/Inc']),('usb-hardware','u575_usb_hardware_test.cpp',[R/'tests/stubs/u575_usb_stubs',F,U/'Core/Inc',U/'Class/CDC/Inc'])]:
 executable='/tmp/rehber-u575-usb-'+label+'-checked'
 subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined',*['-I'+str(p) for p in includes],str(R/'tests/stm32u575'/test),'-o',executable],check=True)
 r=subprocess.run([executable],env=env,capture_output=True,text=True);assert r.returncode==0 and not r.stderr,(r.stdout,r.stderr)
 assert 'PASS:' in r.stdout;results[label]=r.stdout.strip();(O/(label+'-host-tests.log')).write_text(r.stdout)
assert '54 USB/persistent-app scenarios' in results['application'] and '25 persistent navigation integration scenarios' in results['application']
assert '20 actual USB hardware source scenarios' in results['usb-hardware']
assert '3 actual USB abort source scenarios' in results['usb-abort']
# Unchanged motor/transport/flash sources retain prior proven behavior; no new physical claim.
P=R/'firmware/stm32u575/RehberU575Persistent'
unchanged=['flash_hardware.cpp','motor_hardware.cpp','transport_hardware.cpp','FlashRouteJournal.h','RouteStore.h','RouteGuidance.h','Stm32NrfBoard.h','Stm32NavHaptic.h','ReadSession.h','clock_setup.c','STM32U575.ld','HeapBounds.h','syscalls.cpp']
for name in unchanged:assert (P/name).read_bytes()==(F/name).read_bytes(),name
files=[Path(__file__),O/'target-build-check.json',O/'usb-register-check.json',O/'sdk-source-check.json',R/'tests/stm32u575/u575_usb_application_test.cpp',R/'tests/stm32u575/u575_usb_hardware_test.cpp',R/'tests/stm32u575/u575_usb_abort_test.cpp',R/'tests/stm32u575/u575_flash_fixture.h',R/'tests/stm32u575/u575_nrf_host_fixture.h',*sorted((R/'tests/stubs/u575_usb_stubs').iterdir()),*sorted(F.iterdir()),*sorted(D.iterdir()),O/'application-host-tests.log',O/'usb-hardware-host-tests.log',O/'usb-abort-host-tests.log']
d=dict(status='NATIVE_ARM_USB_CDC_PERSISTENT_ROUTE_SOURCE_CHECKS_PASS',flash_binary_bytes=len(raw),initialized_data_bytes=syms['_edata']-syms['_sdata'],zeroed_BSS_bytes=syms['_ebss']-syms['_sbss'],native_ARM=True,ELF_HEX_BIN_equal=True,USB_IRQ_vector_bound=True,CXX_constructor_before_main=True,static_CDC_allocation=True,GPIO_pin_nets_checked=40,SDK_USB_constants_checked=17,USB_application_scenarios=54,persistent_application_regression_scenarios=25,USB_hardware_source_scenarios=20,USB_abort_source_scenarios=3,unchanged_prior_sources=unchanged,host_test_results=results,USB_private_test_VID_PID='1209:0001',USB_identity_nonunique=True,product_distributable=False,USB_route_upload=True,flash_persistence=True,default_route_loaded=False,route_auto_start=False,HAL_IRQ_USB_and_flash_effects_mocked=True,host_sanitizers='ASan/UBSan;LeakSanitizer disabled under ptrace. Host STL fixture heap is not MCU allocation/stack proof.',physical_USB_test=False,clock_measured=False,flashed=False,complete_firmware=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'usb-native-check.json').write_text(json.dumps(d,indent=2)+'\n');print('ARM USB target PASS:',len(raw),'flash;54 USB/app+25 prior app+20 USB driver scenarios. No physical USB test.')
