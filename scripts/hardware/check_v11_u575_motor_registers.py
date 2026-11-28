#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare test register constants to an object compiled with the actual ST SDK."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-navigation';F=R/'firmware/stm32u575/RehberU575Navigation';S=B/'stm32u575-firmware-baseline/sources';T=Path('/tmp/rehber-stm32-arm/bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
stub=R/'tests/stubs/u575_motor_stubs/stm32u5xx_hal.h';text=stub.read_text();names=[m[1] for m in re.finditer(r'^#define (TIM_\w+|GPIO_MODE_AF_PP|RCC_APB1SMENR1_TIM4SMEN) (0x[0-9a-fA-F]+|\d+)U$',text,re.M)];assert len(names)==23
source=O/'motor-register-contract.c';source.write_text('#include "stm32u5xx_hal.h"\nconst uint32_t motor_register_constants[] __attribute__((section(".motor_contract"),used))={'+','.join(names)+'};\n')
obj=R/'.tools/build-stm32u575-navigation/motor-register-contract.o';raw=O/'motor-register-contract.bin'
subprocess.run([str(T/'arm-none-eabi-gcc'),'-mcpu=cortex-m33','-mthumb','-DSTM32U575xx','-DUSE_HAL_DRIVER',*['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']],'-c',str(source),'-o',str(obj)],check=True)
subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary','--only-section=.motor_contract',str(obj),str(raw)],check=True)
values=struct.unpack('<'+'I'*len(names),raw.read_bytes());actual=dict(zip(names,values))
for name,value in actual.items():match=re.search(r'^#define '+name+r' (0x[0-9a-fA-F]+|\d+)U$',text,re.M);assert value==int(match[1],0),(name,value,match[1])
ll=S/'hal/Inc/stm32u5xx_ll_tim.h';llt=ll.read_text();assert 'Counter stops counting at the next update event' in llt and 'TIMx_CNT<TIMx_CCRy else active' in llt
tim=S/'hal/Src/stm32u5xx_hal_tim.c';tt=tim.read_text();start=tt[tt.index('HAL_StatusTypeDef HAL_TIM_PWM_Start('):tt.index('HAL_StatusTypeDef HAL_TIM_PWM_Stop(')];assert 'TIM_CCxChannelCmd' in start and '__HAL_TIM_ENABLE' in start
files=[Path(__file__),stub,source,raw,ll,tim,S/'device/Include/stm32u575xx.h',F/'BoardPins.h',F/'motor_hardware.cpp',F/'Stm32NavHaptic.h']
d=dict(status='23_MOTOR_TEST_REGISTER_CONSTANTS_MATCH_REAL_ST_SDK',constants=actual,nominal_counter_Hz=160000000/16000,delay_counter_ticks=1,high_counter_ticks=2200,nominal_high_ms=220,
 timing_basis='PWM2 upcount inactive while CNT<CCR; OPM clears CEN at update. UDIS must remain zero; software readback guard verifies configuration before/after start. Timer clock must keep running.',
 manufacturer_application_note='https://www.st.com/resource/en/application_note/dm00236305-pwm-generation-using-stm32-general-purpose-timers-stmicroelectronics.pdf',manufacturer_note_section='AN4776 section3.1, PDF page35; official search-index excerpt retrieved, full PDF download timed out.',
 full_RM0456_download=False,full_AN4776_download=False,physical_pulse_test=False,physical_GPIO_test=False,full_firmware=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'motor-register-check.json').write_text(json.dumps(d,indent=2)+'\n');print('23 timer test constants match real pinned ST SDK;PWM2/OPM contract inspected,physical pulse not proven.')
