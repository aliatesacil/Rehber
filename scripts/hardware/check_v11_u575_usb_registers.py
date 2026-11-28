#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare native ST clock/IRQ constants with the actual-source USB fixture."""
from pathlib import Path
import hashlib,json,re,struct,subprocess,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-cdc';F=R/'firmware/stm32u575/RehberU575UsbCdc';S=B/'stm32u575-firmware-baseline/sources';T=Path('/tmp/rehber-stm32-arm/bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
stub=R/'tests/stubs/u575_usb_stubs/stm32u5xx_hal.h';text=stub.read_text()
names=['RCC_OSCILLATORTYPE_HSI48','RCC_HSI48_ON','RCC_HSI48_OFF','RCC_PLL_NONE','RCC_PERIPHCLK_CLK48','RCC_CLK48CLKSOURCE_HSI48','RCC_CRS_SYNC_DIV1','RCC_CRS_SYNC_SOURCE_USB','RCC_CRS_SYNC_POLARITY_RISING','GPIO_MODE_INPUT','GPIO_NOPULL','OTG_FS_IRQn','USB_OTG_DEVICE_BASE','USB_OTG_IN_ENDPOINT_BASE','USB_OTG_EP_REG_SIZE','USB_OTG_DIEPINT_XFRC','USB_OTG_DIEPINT_EPDISD']
source=O/'usb-register-contract.c';source.write_text('#include <stddef.h>\n#include "stm32u5xx_hal.h"\nconst uint32_t usb_register_constants[] __attribute__((section(".usb_contract"),used))={'+','.join(names)+',offsetof(USB_OTG_DeviceTypeDef,DIEPEMPMSK),offsetof(USB_OTG_INEndpointTypeDef,DIEPINT)};\n')
obj=R/'.tools/build-stm32u575-usb-cdc/usb-register-contract.o';raw=O/'usb-register-contract.bin'
subprocess.run([str(T/'arm-none-eabi-gcc'),'-mcpu=cortex-m33','-mthumb','-DSTM32U575xx','-DUSE_HAL_DRIVER',*['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']],'-c',str(source),'-o',str(obj)],check=True)
subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary','--only-section=.usb_contract',str(obj),str(raw)],check=True)
values=struct.unpack('<'+'I'*(len(names)+2),raw.read_bytes());actual=dict(zip(names,values[:len(names)]));assert values[-2:]==(52,8)
assert 'placeholder[13],DIEPEMPMSK' in text
for name,value in actual.items():m=re.search(r'^#define '+name+r' (0x[0-9a-fA-F]+|\d+)U?$',text,re.M);assert m and value==int(m[1],0),(name,value)
pins=json.loads((B/'stm32u575-navigation/pin-binding-check.json').read_text())['pins'];pins+=[dict(net='USB_VBUS_N',ball='E11',GPIO='PA9',peripheral='GPIO',AF='',domain='MCU_3V3',direction='input')]
xml=B/'stm32u575-usb-vbus/full-candidate/netlist.xml';root=ET.parse(xml).getroot();nets={(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in root.findall('./nets/net') for n in net.findall('node')}
header=(F/'BoardPins.h').read_text()
for p in pins:
 assert nets[('U201',p['ball'])]==p['net'],p
 if p['GPIO']=='NRST':continue
 port,pin=p['GPIO'][1],p['GPIO'][2:];af=p['AF'] or '255'
 assert re.search(r'REHBER_'+p['net']+r'\s*=\s*\{GPIO'+port+',GPIO_PIN_'+pin+','+af+r'\}',header),p
assert nets[('J201','2')]=='USB_DOCK_VBUS' and nets[('J201','3')]=='USB_SERVICE_DM' and nets[('J201','4')]=='USB_SERVICE_DP'
assert 'REHBER_USB_VBUS_N' in (F/'board_init.c').read_text()
assert 'vbus_sensing_enable = DISABLE' in (F/'usbd_conf.c').read_text()
files=[Path(__file__),stub,source,raw,xml,F/'BoardPins.h',F/'board_init.c',F/'usb_hardware.cpp',F/'usbd_conf.c',S/'hal/Inc/stm32u5xx_hal_rcc.h',S/'hal/Inc/stm32u5xx_hal_rcc_ex.h',S/'device/Include/stm32u575xx.h']
d=dict(status='USB_CLOCK_IRQ_CONSTANTS_AND_40_NATIVE_PIN_NETS_MATCH',constants=actual,USB_register_field_offsets=[52,8],pins=pins,ordinary_GPIO_bindings=39,hardware_NRST_not_GPIO=True,USB_DP_DM_dedicated_pins_no_AF10=True,external_VBUS_active_low=True,internal_USB_VBUS_sensing=False,old_3v3_dock_compatible=False,physical_test=False,full_fit_proven=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'usb-register-check.json').write_text(json.dumps(d,indent=2)+'\n');print('17 USB constants match pinned SDK;40 functional pin/nets match full252 KiCad;external PA9 detect,dedicated PA11/12.')
