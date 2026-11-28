#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,struct,subprocess,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-camera-dma';F=R/'firmware/stm32u575/RehberU575CameraDma';S=B/'stm32u575-firmware-baseline/sources';T=Path('/tmp/rehber-stm32-arm/bin');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['SRAM3_BASE','SRAM3_SIZE','GPDMA1_REQUEST_DCMI_PSSI','GPDMA1_Channel0_IRQn','DCMI_PSSI_IRQn','DMA_CCR_EN','DCMI_SR_FNE','DCMI_CR_CAPTURE','DCMI_CR_ENABLE','DCMI_CR_CM','DCMI_IER_FRAME_IE','DCMI_ICR_FRAME_ISC','DCMI_MIS_FRAME_MIS','DCMI_RIS_OVR_RIS','DCMI_RIS_ERR_RIS','DMA_SRC_DATAWIDTH_WORD','DMA_DEST_DATAWIDTH_WORD','DMA_BREQ_SINGLE_BURST','DMA_TCEM_LAST_LL_ITEM_TRANSFER','DMA_NODE_MAX_SIZE']
# Node size is taken directly from the ABI, not a guessed wrapper constant.
names=names[:-1];source=O/'camera-register-contract.c';source.write_text('#include <stddef.h>\n#include "stm32u5xx_hal.h"\nconst uint32_t camera_contract[] __attribute__((section(".camera_contract"),used))={'+','.join(names)+',sizeof(DMA_NodeTypeDef),offsetof(DCMI_TypeDef,DR),offsetof(DMA_Channel_TypeDef,CDAR)};\n')
obj=R/'.tools/build-stm32u575-camera-dma/camera-contract.o';raw=O/'camera-register-contract.bin'
subprocess.run([str(T/'arm-none-eabi-gcc'),'-mcpu=cortex-m33','-mthumb','-DSTM32U575xx','-DUSE_HAL_DRIVER',*['-I'+str(p) for p in [F,S/'device/Include',S/'hal/Inc',S/'cube/Drivers/CMSIS/Include']],'-c',str(source),'-o',str(obj)],check=True)
subprocess.run([str(T/'arm-none-eabi-objcopy'),'-O','binary','--only-section=.camera_contract',str(obj),str(raw)],check=True)
v=struct.unpack('<'+'I'*(len(names)+3),raw.read_bytes());values=dict(zip(names,v));assert v[:5]==(0x20040000,512*1024,86,29,119) and v[-3:]==(36,40,80),v
pins=json.loads((B/'stm32u575-usb-cdc/usb-register-check.json').read_text())['pins'];camera=[p for p in pins if p['net'].startswith('CAM_')];assert len(camera)==12
xml=B/'stm32u575-usb-vbus/full-candidate/netlist.xml';root=ET.parse(xml).getroot();nets={(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in root.findall('./nets/net') for n in net.findall('node')};header=(F/'BoardPins.h').read_text()
for p in camera:
 assert nets[('U201',p['ball'])]==p['net'];port,pin=p['GPIO'][1],p['GPIO'][2:];assert re.search(r'REHBER_'+p['net']+r'\s*=\s*\{GPIO'+port+',GPIO_PIN_'+pin+','+p['AF']+r'\}',header),p
files=[Path(__file__),source,raw,xml,F/'BoardPins.h',F/'camera_dma_hardware.cpp',F/'CameraDmaCore.h',F/'STM32U575.ld',S/'device/Include/stm32u575xx.h',S/'hal/Inc/stm32u5xx_hal_dma_ex.h',S/'hal/Src/stm32u5xx_hal_dcmi.c']
(O/'camera-register-check.json').write_text(json.dumps(dict(status='CAMERA_REGISTER_ABI_AND_NATIVE12_PIN_NETS_PASS',SDK_constants=values,descriptor_size=36,DCMI_DR_offset=40,DMA_CDAR_offset=80,camera_pins=camera,pin_AF_package_basis='Preserved DS13737Rev10 pin binding and native full252 XML; waveform/timing not measured.',physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files}),indent=2)+'\n');print('Camera19 SDK constants/3ABI fields,12native pin-nets PASS;no physical timing proof.')
