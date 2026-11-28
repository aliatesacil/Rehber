#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compile genuine Cortex-M33 startup/clock/off-state baseline with pinned ST HAL."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-firmware-baseline';F=R/'firmware/stm32u575/RehberU575Baseline';S=O/'sources';D=R/'release/firmware/stm32u575-baseline';D.mkdir(parents=True,exist_ok=True);W=R/'.tools/build-stm32u575-baseline';W.mkdir(exist_ok=True)
T=Path('/tmp/rehber-stm32-arm/bin');gcc=T/'arm-none-eabi-gcc';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for rel,h in json.loads((O/'sdk-source-check.json').read_text())['source_sha256'].items():assert sha(R/rel)==h,rel
src=[F/'main.c',F/'clock_setup.c',F/'board_init.c',S/'device/Source/Templates/system_stm32u5xx.c',S/'device/Source/Templates/gcc/startup_stm32u575xx.s']+[S/'hal/Src'/('stm32u5xx_hal'+q+'.c') for q in ['', '_cortex','_gpio','_rcc','_rcc_ex','_pwr','_pwr_ex','_flash','_flash_ex']]
flags=['-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-DSTM32U575xx','-DUSE_HAL_DRIVER','-Os','-g3','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-std=c11']
flags += ['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']]
logs=[]
def run(cmd):
 p=subprocess.run([str(q) for q in cmd],capture_output=True,text=True);logs.append(p.stdout+p.stderr)
 (O/'build.log').write_text(''.join(logs));assert p.returncode==0,(cmd,p.stderr[-2500:]);return p.stdout
objects=[]
for i,p in enumerate(src):
 obj=W/(str(i)+'-'+p.stem+'.o');run([gcc,*flags,'-c',p,'-o',obj]);objects.append(obj)
elf=D/'rehber-u575-baseline.elf';run([gcc,*flags,'-nostartfiles','--specs=nosys.specs','-T',F/'STM32U575.ld','-Wl,--gc-sections','-Wl,-Map='+str(D/'rehber-u575-baseline.map'),*objects,'-Wl,--start-group','-lc','-lm','-lnosys','-Wl,--end-group','-o',elf])
run([T/'arm-none-eabi-objcopy','-O','binary',elf,D/'rehber-u575-baseline.bin']);run([T/'arm-none-eabi-objcopy','-O','ihex',elf,D/'rehber-u575-baseline.hex'])
size=run([T/'arm-none-eabi-size',elf]);nm=run([T/'arm-none-eabi-nm','-n',elf]);readelf=run([T/'arm-none-eabi-readelf','-h','-S',elf]);dis=run([T/'arm-none-eabi-objdump','-d',elf]);(O/'size.txt').write_text(size);(O/'symbols.txt').write_text(nm);(O/'elf.txt').write_text(readelf);(O/'disassembly.txt').write_text(dis)
d=dict(status='NATIVE_ARM_STARTUP_CLOCK_AND_OFF_STATE_BASELINE_BUILT',compiler=run([gcc,'--version']).splitlines()[0],target='STM32U575xx/Cortex-M33/hardfloat',flash_origin='0x08000000',RAM_origin='0x20000000',RAM_bank_budget_bytes=192*1024,
 clock_source='MSI4MHz/PLL M1 N80 R2',requested_clock_Hz=160000000,regulator='internal LDO/VOS1',clock_measured=False,trustzone_contract='TZEN=0/no bootloader required; option bytes neither read nor changed',
 binary_bytes=(D/'rehber-u575-baseline.bin').stat().st_size,size_output=size,
 application_scope='Startup GPIO off/clock/SysTick/debugger status only. No OCR/navigation/modem/camera/USB/audio drivers integrated.',complete_firmware=False,flashed=False,physical_test=False,full_fit_proven=False,goal_complete=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),O/'sdk-source-check.json',O/'pin-binding-check.json',*sorted(F.iterdir()),*src] if p.is_file()},
 toolchain_archive_sha256=sha(R/'.tools/stm32-downloads/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi.tar.xz'),artifacts={str(p.relative_to(R)):sha(p) for p in sorted(D.iterdir())})
(O/'target-build-check.json').write_text(json.dumps(d,indent=2)+'\n');print(d['status'],size,flush=True)
