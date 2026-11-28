#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bind original39 functional allocations to current native U201 nets."""
from pathlib import Path
import csv,hashlib,json,re,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2];F=R/'firmware/stm32u575/RehberU575Baseline';O=R/'hardware/v10/research/stm32u575-firmware-baseline';src=R/'hardware/v10/research/stm32u575-3v3-candidate/pin-allocation.csv';nf=R/'hardware/v10/research/stm32u575-neighbor-release/full-candidate/netlist.xml'
rows=list(csv.DictReader(src.open()));nt=ET.parse(nf).getroot();nets={q.get('pin'):net.get('name') for net in nt.findall('nets/net') for q in net.findall('node') if q.get('ref')=='U201'}
assert len(rows)==39 and all(nets[q['ball']]==q['net'] for q in rows)
lines=['#ifndef REHBER_U575_BOARD_PINS_H','#define REHBER_U575_BOARD_PINS_H','#include "stm32u5xx_hal.h"','typedef struct {GPIO_TypeDef *port; uint16_t mask; uint8_t af;} RehberPin;']
for q in rows:
 if q['GPIO']=='NRST':continue
 m=re.fullmatch(r'P([A-H])(\d+)',q['GPIO']);assert m
 af=q['AF'] if q['AF'] else '255';lines.append('static const RehberPin REHBER_'+q['net']+' = {GPIO'+m[1]+',GPIO_PIN_'+m[2]+','+af+'}; /* '+q['ball']+' / '+q['GPIO']+' / '+q['peripheral']+' */')
lines+=['/* MCU_EN is hardware NRST G17, never a writable GPIO. */','#endif'];(F/'BoardPins.h').write_text('\n'.join(lines)+'\n')
t=(O/'sources/hal/Inc/stm32u5xx_hal_conf_template.h').read_text();modules={'HAL_MODULE_ENABLED','HAL_CORTEX_MODULE_ENABLED','HAL_FLASH_MODULE_ENABLED','HAL_GPIO_MODULE_ENABLED','HAL_PWR_MODULE_ENABLED','HAL_RCC_MODULE_ENABLED'}
for match in re.finditer(r'^#define (HAL_[A-Z0-9]+_MODULE_ENABLED)$',t,re.M):
 if match[1] not in modules:t=t.replace(match[0],'/* '+match[0]+' */')
(F/'stm32u5xx_hal_conf.h').write_text(t)
files=[Path(__file__),src,nf,F/'BoardPins.h',F/'stm32u5xx_hal_conf.h',O/'sources/hal/Inc/stm32u5xx_hal_conf_template.h']
d=dict(status='39_FUNCTIONAL_PINS_MATCH_NATIVE_U201_NETLIST',pins=rows,normal_GPIO_bindings=38,hardware_NRST_not_GPIO=True,full_firmware=False,physical_test=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(O/'pin-binding-check.json').write_text(json.dumps(d,indent=2)+'\n');print('39 native pin-nets/38 GPIO bindings verified;NRST not GPIO.')
