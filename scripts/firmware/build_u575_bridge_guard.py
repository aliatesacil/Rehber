#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compile genuine Cortex-M33 modem power/identity/GNSS host with pinned ST HAL."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-bridge-guard';O.mkdir(parents=True,exist_ok=True);F=R/'firmware/stm32u575/RehberU575BridgeGuard';P=R/'hardware/v10/research/stm32u575-firmware-baseline';S=P/'sources';D=R/'release/firmware/stm32u575-bridge-guard';D.mkdir(parents=True,exist_ok=True);W=R/'.tools/build-stm32u575-bridge-guard';W.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
T=Path('/tmp/rehber-stm32-arm/bin');gcc=T/'arm-none-eabi-gcc';gxx=T/'arm-none-eabi-g++';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for rel,h in json.loads((P/'sdk-source-check.json').read_text())['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in json.loads((R/'hardware/v10/research/stm32u575-usb-cdc/sdk-source-check.json').read_text())['source_sha256'].items():assert sha(R/rel)==h,rel
src=[F/'VitalsHardware.cpp',F/'LidSdkAudit.cpp',F/'lid_hardware.cpp',F/'camera_control_hardware.cpp',F/'camera_dma_hardware.cpp',F/'serial_uart_hardware.cpp',F/'bridge_hardware.cpp',F/'main.cpp',F/'usb_hardware.cpp',F/'usb_abort.c',F/'usbd_conf.c',F/'usbd_desc.c',F/'syscalls.cpp',F/'motor_hardware.cpp',F/'flash_hardware.cpp',F/'transport_hardware.cpp',F/'clock_setup.c',F/'board_init.c',S/'device/Source/Templates/system_stm32u5xx.c',S/'device/Source/Templates/gcc/startup_stm32u575xx.s']+[S/'hal/Src'/('stm32u5xx_hal'+q+'.c') for q in ['', '_cortex','_gpio','_rcc','_rcc_ex','_pwr','_pwr_ex','_flash','_flash_ex','_dma','_dma_ex','_i2c','_i2c_ex','_uart','_uart_ex','_adc','_adc_ex','_tim','_tim_ex','_pcd','_pcd_ex']]+[S/'hal/Src/stm32u5xx_ll_usb.c']+[R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Core/Src'/q for q in ['usbd_core.c','usbd_ctlreq.c','usbd_ioreq.c']]+[R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Class/CDC/Src/usbd_cdc.c']
flags=['-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-DSTM32U575xx','-DUSE_HAL_DRIVER','-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-Os','-g3','-ffunction-sections','-fdata-sections','-fstack-usage','-Wall','-Wextra','-Werror','-std=c11']
flags += ['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include',R/'firmware/protocol',R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Core/Inc',R/'hardware/v10/research/stm32u575-usb-cdc/sources/usb/Class/CDC/Inc']]
inputs=set((R/'firmware/protocol').glob('*.h'))|{R/'firmware/sensors/Tmag3001Pair.h',R/'firmware/health/VitalReadingGate.h',R/'firmware/health/MotionBusAccess.h',R/'firmware/health/Lis2dw12Fifo.h',R/'firmware/health/HealthRailMonitor.h',R/'firmware/health/SingleHealthAdc.h',R/'firmware/health/LogicPowerSequence.h'}|{p for p in src}|{p for p in F.iterdir()if p.is_file()}|{Path(__file__)}
initial_hashes={str(p):sha(p)for p in inputs}
logs=[]
def run(cmd):
 p=subprocess.run([str(q) for q in cmd],capture_output=True,text=True);logs.append(' '.join(str(q) for q in cmd)+'\n'+p.stderr+(p.stdout if not any(str(cmd[0]).endswith(q) for q in ['objdump','nm','readelf']) else '') )
 (O/'build.log').write_text(''.join(logs));assert p.returncode==0,(cmd,p.stderr[-2500:]);return p.stdout
objects=[]
for i,p in enumerate(src):
 obj=W/(str(i)+'-'+p.stem+'.o');language=[q for q in flags if q!='-std=c11']+['-std=c++17','-fno-exceptions','-fno-rtti','-fno-use-cxa-atexit','-fno-threadsafe-statics'] if p.suffix=='.cpp' else flags
 run([gxx if p.suffix=='.cpp' else gcc,*language,'-c',p,'-o',obj]);objects.append(obj)
elf=D/'rehber-u575-bridge-guard.elf';run([gxx,*[q for q in flags if q!='-std=c11'],'-nostartfiles','--specs=nosys.specs','-T',F/'STM32U575.ld','-Wl,--gc-sections','-Wl,--undefined=Rehber_InputRawRequest','-Wl,--undefined=Rehber_InputRawCancel','-Wl,--undefined=Rehber_InputRawTake','-Wl,-Map='+str(D/'rehber-u575-bridge-guard.map'),*objects,'-Wl,--start-group','-lstdc++','-lc','-lm','-lnosys','-Wl,--end-group','-o',elf])
run([T/'arm-none-eabi-objcopy','-O','binary',elf,D/'rehber-u575-bridge-guard.bin']);run([T/'arm-none-eabi-objcopy','-O','ihex',elf,D/'rehber-u575-bridge-guard.hex'])
size=run([T/'arm-none-eabi-size',elf]);nm=run([T/'arm-none-eabi-nm','-n',elf]);readelf=run([T/'arm-none-eabi-readelf','-h','-S',elf]);dis=run([T/'arm-none-eabi-objdump','-d',elf]);(O/'size.txt').write_text(size);(O/'symbols.txt').write_text(nm);(O/'elf.txt').write_text(readelf);(O/'disassembly.txt').write_text(dis)
stack=O/'stack-usage';stack.mkdir(exist_ok=True)
for f in W.glob('*.su'):(stack/f.name).write_bytes(f.read_bytes())
assert all(sha(Path(p))==h for p,h in initial_hashes.items()),'Source changed during build; this artifact cannot be accepted'
d={'status':'NATIVE_ARM_BRIDGE_GPIO_SHARED_ADC_AND_POWER_GUARD_TARGET_BUILT','target':'STM32U575xx/Cortex-M33/hardfloat','binary_bytes':(D/'rehber-u575-bridge-guard.bin').stat().st_size,'size_output':size,'RAM_bank_budget_bytes':192*1024,'camera_RAM_bytes':512*1024,'camera_RAM_origin':'0x20040000','native_UART1_PB6_TX_PB7_RX_AF7':True,'baud':2000000,'UART1_ISR_and_main_poll_linked':True,'DCMI_capture_and_XCLK_disabled_in_target':True,'old_DVP_power_acquire_and_outputs_denied':True,'serial_UART_default_off_and_callbacks_unregistered':True,'all_four_UART_qualifications_default_false':True,'HostFrameStore_and_Receiver_own_only_camera_SRAM':True,'BridgePowerGuard_GPIO_ADC_backend_bound':True,'new_v26_PC6_PC9_PA4_PA6_native_bindings':True,'single_ADC_snapshot_eight_conversions_max_elapsed_ms':2,'UART_allow_requires_guard_Online_and_fresh_time_check':True,'HostCaptureSession_bound':False,'no_default_bridge_calibration_or_power_profile':True,'ADC1_single_owner_and_poison_latch_shared':True,'native_PCB_rewired':False,'TZEN_DCACHE_runtime_denied':True,'UART_DMA_used':False,'TX_ISR_stage_bytes':256,'max_RX_TX_iterations_each_per_ISR':16,'foreground_gap_limit_ms':2,'RX_timestamp_conservative_bias_ms':2,'timestamp_latency_bias_physically_qualified':False,'default_calibrated_slider_motion_provider':False,'default_health_profile_verified':False,'flash_option_bytes_changed':False,'complete_firmware':False,'flashed':False,'physical_test':False,'full_fit_proven':False,'goal_complete':False,'source_sha256':{str(Path(p).relative_to(R)):h for p,h in initial_hashes.items()},'artifacts':{str(p.relative_to(R)):sha(p)for p in sorted(D.iterdir())}}
(O/'target-build-check.json').write_text(json.dumps(d,indent=2)+'\n');print(d['status'],size,flush=True)
