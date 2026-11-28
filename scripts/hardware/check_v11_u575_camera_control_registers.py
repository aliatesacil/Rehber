#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare camera fixture tokens against independently compiled pinned SDK."""
from pathlib import Path
import subprocess,json,struct,re,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-control';F=R/'firmware/stm32u575/RehberU575CameraControl';S=R/'hardware/v10/research/stm32u575-firmware-baseline/sources';T=Path('/tmp/rehber-stm32-arm/bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=json.loads((O/'contract-names.json').read_text());assert len(names)==26
c=O/'control-register-contract.c';assert c.read_text()=='#include "stm32u5xx_hal.h"\nconst uint32_t control_contract[] __attribute__((section(".control_contract"),used))={'+','.join(names)+'};\n'
obj=R/'.tools/build-stm32u575-camera-control/control-contract.o';raw=O/'control-register-contract.bin'
subprocess.run([str(T/'arm-none-eabi-gcc'),'-mcpu=cortex-m33','-mthumb','-DSTM32U575xx','-DUSE_HAL_DRIVER',*['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']],'-c',str(c),'-o',str(obj)],check=True)
subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary','--only-section=.control_contract',str(obj),str(raw)],check=True)
values=dict(zip(names,struct.unpack('<'+'I'*len(names),raw.read_bytes())));stub=R/'tests/stubs/u575_camera_control_stubs/stm32u5xx_hal.h';text=stub.read_text()
for name,v in values.items():
 m=re.search(r'^#define '+name+r' (0x[0-9a-fA-F]+|\d+)U?$',text,re.M);assert m and int(m[1],0)==v,(name,v)
assert values['I2C_MEMADD_SIZE_16BIT']==2 and values['TIM_CHANNEL_1']==0 and values['TIM_OCMODE_PWM1']==0x60
old=R/'hardware/v10/research/stm32u575-camera-dma/camera-register-check.json';pins=json.loads(old.read_text())['camera_pins'];xclk=[p for p in pins if p['net']=='CAM_XCLK'];assert len(xclk)==1 and xclk[0]['GPIO']=='PA8' and xclk[0]['AF']=='1' and xclk[0]['peripheral']=='TIM1_CH1'
assert (F/'BoardPins.h').read_bytes()==(R/'firmware/stm32u575/RehberU575CameraDma/BoardPins.h').read_bytes()
datasheet=R/'hardware/v10/research/stm32u575-io-domain/sources/ov3660.txt';doc=datasheet.read_text();assert re.search(r'0x300A\s+SENSOR CHIP ID HIGH BYTE\s+0x36',doc) and re.search(r'0x300B\s+SENSOR CHIP ID LOW BYTE\s+0x60',doc)
files=[Path(__file__),O/'contract-names.json',c,raw,stub,F/'BoardPins.h',F/'camera_control_hardware.cpp',F/'transport_hardware.cpp',old,datasheet,S/'device/Include/stm32u575xx.h',S/'hal/Inc/stm32u5xx_hal_tim.h',S/'hal/Inc/stm32u5xx_hal_i2c.h',S/'hal/Src/stm32u5xx_hal_i2c.c']
(O/'control-register-check.json').write_text(json.dumps(dict(status='PASS',SDK_constants=values,fixture_structure_layout_mocked=True,native_12_camera_pin_proof_retained=True,xclk_pin=xclk[0],sensor_address_7bit=0x3c,sensor_ID_registers=[0x300a,0x300b],expected_sensor_ID=0x3660,sensor_datasheet_basis='Preserved OV3660 preliminary1.3,May2011; exact module unqualified',source_sha256={str(p.relative_to(R)):sha(p) for p in files},physical_test=False,goal_complete=False),indent=2)+'\n');print('26 camera control SDK constants + retained12pin proof + OV3660 identity registers PASS; no measured waveform.')
