#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare test register constants to an object compiled with the actual ST SDK."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-route-persistence';F=R/'firmware/stm32u575/RehberU575Persistent';S=B/'stm32u575-firmware-baseline/sources';T=Path('/tmp/rehber-stm32-arm/bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
stub=R/'tests/stubs/u575_flash_stubs/stm32u5xx_hal.h';text=stub.read_text();names=[m[1] for m in re.finditer(r'^#define (FLASH_\w+|ICACHE_CR_EN|DCACHE_CR_EN) (0x[0-9a-fA-F]+|\d+)U$',text,re.M)];assert len(names)==13
source=O/'flash-register-contract.c';source.write_text('#include "stm32u5xx_hal.h"\nconst uint32_t flash_register_constants[] __attribute__((section(".flash_contract"),used))={'+','.join(names)+'};\n')
obj=R/'.tools/build-stm32u575-route-persistence/flash-register-contract.o';raw=O/'flash-register-contract.bin'
subprocess.run([str(T/'arm-none-eabi-gcc'),'-mcpu=cortex-m33','-mthumb','-DSTM32U575xx','-DUSE_HAL_DRIVER',*['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']],'-c',str(source),'-o',str(obj)],check=True)
subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary','--only-section=.flash_contract',str(obj),str(raw)],check=True)
values=struct.unpack('<'+'I'*len(names),raw.read_bytes());actual=dict(zip(names,values))
for name,value in actual.items():match=re.search(r'^#define '+name+r' (0x[0-9a-fA-F]+|\d+)U$',text,re.M);assert value==int(match[1],0),(name,value,match[1])
files=[Path(__file__),stub,source,raw,S/'device/Include/stm32u575xx.h',S/'hal/Inc/stm32u5xx_hal_flash.h',S/'hal/Src/stm32u5xx_hal_flash.c',S/'hal/Src/stm32u5xx_hal_flash_ex.c',F/'flash_hardware.cpp']
d=dict(status='FLASH_TEST_CONSTANTS_MATCH_REAL_ST_SDK',constants=actual,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'flash-register-check.json').write_text(json.dumps(d,indent=2)+'\n');print(len(names),'flash test constants match pinned ST SDK.')
