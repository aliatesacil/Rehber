#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compile genuine Cortex-M33 modem power/identity/GNSS host with pinned ST HAL."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-motion-bus';O.mkdir(parents=True,exist_ok=True);F=R/'firmware/stm32u575/RehberU575MotionBus';P=R/'hardware/v10/research/stm32u575-firmware-baseline';S=P/'sources';D=R/'release/firmware/stm32u575-motion-bus';D.mkdir(parents=True,exist_ok=True);W=R/'.tools/build-stm32u575-motion-bus';W.mkdir(exist_ok=True)
T=Path('/tmp/rehber-stm32-arm/bin');gcc=T/'arm-none-eabi-gcc';gxx=T/'arm-none-eabi-g++';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for rel,h in json.loads((P/'sdk-source-check.json').read_text())['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in json.loads((R/'hardware/v10/research/stm32u575-usb-cdc/sdk-source-check.json').read_text())['source_sha256'].items():assert sha(R/rel)==h,rel
src=[F/'VitalsHardware.cpp',F/'LidSdkAudit.cpp',F/'lid_hardware.cpp',F/'camera_control_hardware.cpp',F/'camera_dma_hardware.cpp',F/'main.cpp',F/'usb_hardware.cpp',F/'usb_abort.c',F/'usbd_conf.c',F/'usbd_desc.c',F/'syscalls.cpp',F/'motor_hardware.cpp',F/'flash_hardware.cpp',F/'transport_hardware.cpp',F/'clock_setup.c',F/'board_init.c',S/'device/Source/Templates/system_stm32u5xx.c',S/'device/Source/Templates/gcc/startup_stm32u575xx.s']+[S/'hal/Src'/('stm32u5xx_hal'+q+'.c') for q in ['', '_cortex','_gpio','_rcc','_rcc_ex','_pwr','_pwr_ex','_flash','_flash_ex','_dma','_dma_ex','_dcmi','_i2c','_i2c_ex','_uart','_uart_ex','_adc','_adc_ex','_tim','_tim_ex','_pcd','_pcd_ex']]+[S/'hal/Src/stm32u5xx_ll_usb.c']+[R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Core/Src'/q for q in ['usbd_core.c','usbd_ctlreq.c','usbd_ioreq.c']]+[R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Class/CDC/Src/usbd_cdc.c']
flags=['-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-DSTM32U575xx','-DUSE_HAL_DRIVER','-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-Os','-g3','-ffunction-sections','-fdata-sections','-fstack-usage','-Wall','-Wextra','-Werror','-std=c11']
flags += ['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include',R/'firmware/protocol',R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Core/Inc',R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Class/CDC/Inc']]
inputs={R/'firmware/health/VitalReadingGate.h',R/'firmware/health/MotionBusAccess.h',R/'firmware/health/Lis2dw12Fifo.h'}|{p for p in src}|{p for p in F.iterdir()if p.is_file()}|{Path(__file__)}
initial_hashes={str(p):sha(p)for p in inputs}
logs=[]
def run(cmd):
 p=subprocess.run([str(q) for q in cmd],capture_output=True,text=True);logs.append(' '.join(str(q) for q in cmd)+'\n'+p.stderr+(p.stdout if not any(str(cmd[0]).endswith(q) for q in ['objdump','nm','readelf']) else '') )
 (O/'build.log').write_text(''.join(logs));assert p.returncode==0,(cmd,p.stderr[-2500:]);return p.stdout
objects=[]
for i,p in enumerate(src):
 obj=W/(str(i)+'-'+p.stem+'.o');language=[q for q in flags if q!='-std=c11']+['-std=c++17','-fno-exceptions','-fno-rtti','-fno-use-cxa-atexit','-fno-threadsafe-statics'] if p.suffix=='.cpp' else flags
 run([gxx if p.suffix=='.cpp' else gcc,*language,'-c',p,'-o',obj]);objects.append(obj)
elf=D/'rehber-u575-motion-bus.elf';run([gxx,*[q for q in flags if q!='-std=c11'],'-nostartfiles','--specs=nosys.specs','-T',F/'STM32U575.ld','-Wl,--gc-sections','-Wl,-Map='+str(D/'rehber-u575-motion-bus.map'),*objects,'-Wl,--start-group','-lstdc++','-lc','-lm','-lnosys','-Wl,--end-group','-o',elf])
run([T/'arm-none-eabi-objcopy','-O','binary',elf,D/'rehber-u575-motion-bus.bin']);run([T/'arm-none-eabi-objcopy','-O','ihex',elf,D/'rehber-u575-motion-bus.hex'])
size=run([T/'arm-none-eabi-size',elf]);nm=run([T/'arm-none-eabi-nm','-n',elf]);readelf=run([T/'arm-none-eabi-readelf','-h','-S',elf]);dis=run([T/'arm-none-eabi-objdump','-d',elf]);(O/'size.txt').write_text(size);(O/'symbols.txt').write_text(nm);(O/'elf.txt').write_text(readelf);(O/'disassembly.txt').write_text(dis)
stack=O/'stack-usage';stack.mkdir(exist_ok=True)
for f in W.glob('*.su'):(stack/f.name).write_bytes(f.read_bytes())
assert all(sha(Path(p))==h for p,h in initial_hashes.items()),'Source changed during build; this artifact cannot be accepted'
d=dict(status='NATIVE_ARM_MOTION_BUS_TARGET_BUILT',compiler=run([gcc,'--version']).splitlines()[0],target='STM32U575xx/Cortex-M33/hardfloat',flash_origin='0x08000000',RAM_origin='0x20000000',RAM_bank_budget_bytes=192*1024,camera_RAM_bytes=512*1024,camera_RAM_origin='0x20040000',camera_capture_enabled_by_default=False,finite_DMA_nodes=16,bytes_per_node=32768,
 clock_source='MSI4MHz/PLL M1 N80 R2',requested_clock_Hz=160000000,regulator='internal LDO/VOS1',clock_measured=False,trustzone_contract='TZEN=0/no bootloader required; option bytes read at runtime by flash guard, never changed;not physically read',
 binary_bytes=(D/'rehber-u575-motion-bus.bin').stat().st_size,size_output=size,
 application_scope='Persistent route via 2 reserved bank2 pages,foreground service API; I2C/ADC/UART power/identity/RPOS2 GNSS linked to route engine and TIM4 CH3/CH4 PWM2 one-pulse motor adapter;3s READ for restored or RAM-loaded route. USB CDC H/F persistent RBR2 upload with held READ and sequenced power-off guard. USB uses private in-house VID/PID 1209:0001, not distributable. No default route; camera finite-DMA component and512KiB separate SRAM3 added; 20MHz XCLK/shared16bit SCCB/OV3660 identity component added; shared single-owner IOX camera power sequencer and bounded manual identity probe added; pinned OV3660 nonblocking UXGA JPEG/PLL configuration and masked readback probe added;Manual lid pose-gated finite-DMA/config/warmup/capture component now bound;PhysicalREADaim/step/capture/STOP and ticketed consumer borrow/finish now bound;NordicOCR/audio and Androidlid integration still missing. Lid GPIO/TIM3 PWM/shared Hall one-shot/ADC snapshot and nonblocking preparation/motion/discharge/passive settling are added behind an explicit verified profile and existing camera-operation lease. Default motion off; manual APIs; Manual capture is gated by current passive lid pose;default unqualifiedcaptureoff;Android/READ/OCR user controls still incomplete. Camera remains unarmed by default.',shared_PRE_owner_in_controller=True,health_GPIO_OFF_adapter_bound=True,health_GPIOs_bound=True,health_auto_start=False,health_sensor_protocol_bound=False,motion_HAL_transport_bound=True,motion_poll_bound=True,motion_autostart=False,motion_logic_power_enable_implemented=False,motion_hubfeed_bound=False,health_LED_enable_API_present=False,complete_firmware=False,flashed=False,physical_test=False,full_fit_proven=False,goal_complete=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),P/'sdk-source-check.json',P/'pin-binding-check.json',R/'hardware/v10/research/stm32u575-usb-cdc/sdk-source-check.json',R/'firmware/health/VitalReadingGate.h',R/'firmware/health/MotionBusAccess.h',R/'firmware/health/Lis2dw12Fifo.h',*sorted(F.iterdir()),*src,R/'firmware/protocol/NrfPositionWire.h'] if p.is_file()},
 toolchain_archive_sha256=sha(R/'.tools/stm32-downloads/arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-eabi.tar.xz'),artifacts={str(p.relative_to(R)):sha(p) for p in sorted(D.iterdir())})
(O/'target-build-check.json').write_text(json.dumps(d,indent=2)+'\n');print(d['status'],size,flush=True)
