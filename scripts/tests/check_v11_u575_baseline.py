#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native ARM ELF/HEX/BIN and real-source host test checks."""
from pathlib import Path
import hashlib,json,struct,subprocess,os,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-firmware-baseline';F=R/'firmware/stm32u575/RehberU575Baseline';D=R/'release/firmware/stm32u575-baseline';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
b=read(O/'target-build-check.json');pins=read(O/'pin-binding-check.json')
for rel,h in {**b['source_sha256'],**b['artifacts'],**pins['source_sha256']}.items():assert sha(R/rel)==h,rel
assert pins['normal_GPIO_bindings']==38 and len(pins['pins'])==39 and pins['hardware_NRST_not_GPIO']
el=(D/'rehber-u575-baseline.elf').read_bytes();raw=(D/'rehber-u575-baseline.bin').read_bytes();assert el[:7]==b'\x7fELF\x01\x01\x01'
v=struct.unpack_from('<HHIIIIIHHHHHH',el,16);typ,machine,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=v
assert typ==2 and machine==40 and flags&0x400 and entry&1 and phsize==32
flash={};RAM_sizes=[]
for i in range(phnum):
 pt,off,va,pa,fs,ms,pflags,align=struct.unpack_from('<IIIIIIII',el,phoff+i*phsize)
 if pt!=1:continue
 if 0x20000000<=va<0x20030000:assert va+ms<=0x20030000;RAM_sizes.append(ms)
 for j,byte in enumerate(el[off:off+fs]):
  assert 0x08000000<=pa+j<0x08200000;assert pa+j not in flash;flash[pa+j]=byte
assert flash and len(raw)==b['binary_bytes']==7620
assert all(raw[k-0x08000000]==v for k,v in flash.items()) and max(flash)+1==0x08000000+len(raw)
sp,reset=struct.unpack_from('<II',raw);assert sp==0x20030000 and reset==entry
syms={q.split()[2]:int(q.split()[0],16) for q in (O/'symbols.txt').read_text().splitlines() if len(q.split())==3}
for name in ['Reset_Handler','SystemInit','Rehber_BoardStartupOff','Rehber_Clock160MHz','SysTick_Handler','HAL_PWREx_ConfigSupply','HAL_PWREx_ControlVoltageScaling','HAL_RCC_OscConfig','HAL_RCC_ClockConfig']:assert name in syms,name
assert syms['rehber_baseline_status']>=0x20000000 and syms['_ebss']-syms['_sbss']==24
hexbytes={};upper=0
for row in (D/'rehber-u575-baseline.hex').read_text().splitlines():
 z=bytes.fromhex(row[1:]);assert row.startswith(':') and sum(z)%256==0 and len(z)==z[0]+5
 addr=int.from_bytes(z[1:3],'big');kind=z[3]
 if kind==4:upper=int.from_bytes(z[4:-1],'big')<<16
 elif kind==0:
  for i,byte in enumerate(z[4:-1]):assert upper+addr+i not in hexbytes;hexbytes[upper+addr+i]=byte
 elif kind==1:assert z[0]==0
 elif kind==5:assert int.from_bytes(z[4:-1],'big')==entry
 else:raise AssertionError(kind)
assert hexbytes==flash
cmd=['cc','-std=c11','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined','-I'+str(R/'tests/stubs/u575_baseline_stubs'),'-I'+str(F),str(R/'tests/stm32u575/u575_baseline_test.c'),str(F/'clock_setup.c'),str(F/'board_init.c'),'-o','/tmp/rehber-u575-baseline-test']
subprocess.run(cmd,check=True);env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0');r=subprocess.run(['/tmp/rehber-u575-baseline-test'],env=env,capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
(O/'host-tests.log').write_text(r.stdout+r.stderr);assert 'PASS:6 clock/fault cases,13 startup/readback cases' in r.stdout
files=[Path(__file__),O/'target-build-check.json',O/'pin-binding-check.json',O/'host-tests.log',O/'symbols.txt',O/'elf.txt',R/'tests/stm32u575/u575_baseline_test.c',R/'tests/stubs/u575_baseline_stubs/stm32u5xx_hal.h',*sorted(F.iterdir()),*sorted(D.iterdir())]
d=dict(status='NATIVE_ARM_BASELINE_AND_REAL_SOURCE_HOST_FAULT_CHECKS_PASS',machine='EM_ARM',hard_float=True,entry=hex(entry),initial_stack_pointer=hex(sp),flash_binary_bytes=len(raw),ELF_HEX_BIN_flash_bytes_equal=True,
 initialized_data_bytes=syms['_edata']-syms['_sdata'],zeroed_BSS_bytes=syms['_ebss']-syms['_sbss'],linker_heap_stack_reserve_bytes=4096,SRAM1_budget_bytes=192*1024,
 functional_pin_nets_matched=39,ordinary_GPIO_bindings=38,clock_fault_scenarios=6,startup_readback_scenarios=13,host_sanitizers='ASan/UBSan;LeakSanitizer disabled because ptrace sandbox, no heap allocations in these tests',
 regulator='LDO only',requested_Hz=160000000,clock_physically_measured=False,board_Hardware_calls_mocked=True,flashed=False,complete_firmware=False,physical_test=False,full_fit_proven=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'baseline-native-check.json').write_text(json.dumps(d,indent=2)+'\n');print('ARM ELF/HEX/BIN PASS,',len(raw),'flash,39 pin-nets,6 clock+13 startup cases;full application incomplete.')
