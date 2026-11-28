#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native ARM ELF/HEX/BIN and real-source host test checks."""
from pathlib import Path
import hashlib,json,struct,subprocess,os,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-route-persistence';F=R/'firmware/stm32u575/RehberU575Persistent';D=R/'release/firmware/stm32u575-route-persistence';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
b=read(O/'target-build-check.json');pins=read(R/'hardware/v10/research/stm32u575-navigation/pin-binding-check.json')
for rel,h in {**b['source_sha256'],**b['artifacts'],**pins['source_sha256']}.items():assert sha(R/rel)==h,rel
assert pins['normal_GPIO_bindings']==38 and len(pins['pins'])==39 and pins['hardware_NRST_not_GPIO']
el=(D/'rehber-u575-persistent.elf').read_bytes();raw=(D/'rehber-u575-persistent.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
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
for name in ['Reset_Handler','SystemInit','Rehber_BoardStartupOff','Rehber_Clock160MHz','SysTick_Handler','HAL_PWREx_ConfigSupply','HAL_PWREx_ControlVoltageScaling','HAL_RCC_OscConfig','HAL_RCC_ClockConfig','Rehber_TransportBegin','Rehber_RailMillivolts','Rehber_UartBegin','Rehber_UartTransmit','Rehber_UartReceive','HAL_I2C_Mem_Read','HAL_I2C_Mem_Write','HAL_ADC_ConfigChannel','HAL_ADCEx_Calibration_Start','HAL_UARTEx_EnableFifoMode','__libc_init_array','Rehber_LoadRouteRam','Rehber_SaveRoute','Rehber_FlashSupported','Rehber_FlashRead','Rehber_FlashErase','Rehber_FlashProgram','NMI_Handler','HAL_FLASH_Program','HAL_FLASHEx_Erase','Rehber_MotorBegin','Rehber_MotorDrive','Rehber_MotorsAllOff','HAL_TIM_PWM_Start','HAL_TIM_PWM_Stop','HAL_TIM_PWM_ConfigChannel']:assert name in syms,name
assert syms['rehber_nrf_host_status']>=0x20000000 and syms['__init_array_end']-syms['__init_array_start']==4
hexbytes={};upper=0
for row in (D/'rehber-u575-persistent.hex').read_text().splitlines():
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
results={};env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')
assert (F/'HeapBounds.h').read_bytes()==(R/'firmware/stm32u575/RehberU575NrfHost/HeapBounds.h').read_bytes()
for label,test,includes in [('navigation','u575_persistent_application_test.cpp',[R/'firmware/protocol']),('motor','u575_persistent_motor_test.cpp',[R/'tests/stubs/u575_motor_stubs']),('transport','u575_persistent_transport_test.cpp',[R/'tests/stubs/u575_transport_stubs']),('heap','u575_heap_test.cpp',[]),('journal','u575_flash_journal_test.cpp',[]),('flash','u575_flash_hardware_test.cpp',[R/'tests/stubs/u575_flash_stubs'])]:
 executable='/tmp/rehber-u575-nav-'+label+'-checked'
 cmd=['g++','-std=c++17','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined',*['-I'+str(p) for p in includes],str(R/'tests/stm32u575'/test),'-o',executable]
 subprocess.run(cmd,check=True);r=subprocess.run([executable],env=env,capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
 assert r.stdout.startswith('PASS:') and not r.stderr,(r.stdout,r.stderr)
 (O/(label+'-host-tests.log')).write_text(r.stdout);results[label]=r.stdout.strip()
assert '25 persistent navigation integration scenarios' in results['navigation'] and '35 real motor source/wrapper scenarios' in results['motor']
assert '56 real transport source scenarios' in results['transport'] and '38 heap bounds/overflow/shrink checks' in results['heap']
registers=read(R/'hardware/v10/research/stm32u575-navigation/motor-register-check.json');assert len(registers['constants'])==23
for rel,h in registers['source_sha256'].items():assert sha(R/rel)==h,rel
files=[Path(__file__),O/'target-build-check.json',R/'hardware/v10/research/stm32u575-navigation/pin-binding-check.json',R/'hardware/v10/research/stm32u575-navigation/motor-register-check.json',O/'flash-register-check.json',O/'navigation-host-tests.log',O/'motor-host-tests.log',O/'transport-host-tests.log',O/'heap-host-tests.log',O/'disassembly.txt',O/'symbols.txt',O/'elf.txt',R/'tests/stm32u575/u575_persistent_application_test.cpp',R/'tests/stm32u575/u575_flash_fixture.h',R/'tests/stm32u575/u575_flash_journal_test.cpp',R/'tests/stm32u575/u575_flash_hardware_test.cpp',O/'journal-host-tests.log',O/'flash-host-tests.log',*sorted((R/'tests/stubs/u575_flash_stubs').iterdir()),R/'tests/stm32u575/u575_nrf_host_fixture.h',R/'tests/stm32u575/u575_persistent_motor_test.cpp',R/'tests/stm32u575/u575_persistent_transport_test.cpp',R/'tests/stm32u575/u575_heap_test.cpp',R/'firmware/stm32u575/RehberU575NrfHost/HeapBounds.h',*sorted((R/'tests/stubs/u575_motor_stubs').iterdir()),*sorted((R/'tests/stubs/u575_transport_stubs').iterdir()),*sorted(F.iterdir()),*sorted(D.iterdir())]
assert '8672 journal/reset/bit-corruption/ECC/I/O scenarios' in results['journal'] and '36 real flash adapter' in results['flash']
flash=read(O/'flash-register-check.json');assert len(flash['constants'])==13
for rel,h in flash['source_sha256'].items():assert sha(R/rel)==h,rel
d=dict(status='NATIVE_ARM_PERSISTENT_ROUTE_AND_REAL_SOURCE_TESTS_PASS',machine='EM_ARM',hard_float=True,entry=hex(entry),initial_stack_pointer=hex(sp),flash_binary_bytes=len(raw),ELF_HEX_BIN_flash_bytes_equal=True,
 initialized_data_bytes=syms['_edata']-syms['_sdata'],zeroed_BSS_bytes=syms['_ebss']-syms['_sbss'],linker_heap_stack_reserve_bytes=4096,SRAM1_budget_bytes=192*1024,CXX_static_constructor_entry_bytes=4,bounded_heap_bytes=1024,minimum_stack_reserve_bytes=3072,heap_boundary_checks=38,
 functional_pin_nets_matched=39,ordinary_GPIO_bindings=38,transport_source_scenarios=56,navigation_integration_scenarios=25,journal_source_scenarios=8672,flash_hardware_source_scenarios=36,SDK_flash_constants_matched=13,motor_source_scenarios=35,SDK_motor_constants_matched=23,host_test_results=results,RAM_route_entry_linked=True,default_route_loaded=False,USB_route_upload=False,route_persistence=True,reserved_flash_pages=[126,127],reserved_flash_bank=2,reserved_flash_bytes=16384,physical_flash_power_failure_test=False,physical_pulse_test=False,
 host_sanitizers='ASan/UBSan;LeakSanitizer disabled because ptrace sandbox. Integration fixture uses host STL heap; MCU allocation/stack behavior not proven.',
 regulator='LDO only',requested_Hz=160000000,clock_physically_measured=False,HAL_and_MMIO_mocked=True,flashed=False,complete_firmware=False,physical_test=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'persistence-native-check.json').write_text(json.dumps(d,indent=2)+'\n');print('ARM ELF/HEX/BIN PASS,',len(raw),'flash,',d['initialized_data_bytes'],'data,',d['zeroed_BSS_bytes'],'BSS;25 persistent navigation+8672 journal+36 flash+35 motor+56 BSP+38 heap checks;full app/physical fit incomplete.')
