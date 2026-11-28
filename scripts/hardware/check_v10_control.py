#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit exported KiCad pins and manufacturer land pattern, not just input JSON."""
from collections import Counter
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/control'
xml = ET.parse(OUT/'reports/control.net.xml').getroot()
actual = {}
for net in xml.findall('./nets/net'):
    for node in net.findall('node'):
        key = (node.attrib['ref'], node.attrib['pin'])
        assert key not in actual, key
        actual[key] = net.attrib['name']
# Independent QFN pin table from TI SCPS202C (not generated GPIO table).
expected = {1:'CAM_IO_EN',2:'CAM_ANALOG_EN',3:'CAM_CORE_EN',4:'CAM_PWDN_CMD',
            5:'CAM_RESET_N_CMD',6:'GNSS_EN',7:'AMP_EN',8:'MODEM_IO_EN',9:'GND',
            10:'MODEM_KEY_CMD',11:'MODEM_RESET_CMD',12:'MODEM_STATUS_3V3',
            13:'GNSS_IO_EN',14:'CHG_INT',15:'CHG_STAT',16:'LTE_RI_3V3',
            17:'GNSS_PG',18:'GND',19:'PWR_SCL',20:'PWR_SDA',
            21:'MCU_3V3',22:'IOX_INT_N',23:'GND',24:'IOX_RESET_N',25:'GND'}
for pin,net in expected.items():assert actual['U101',str(pin)] == net
parts = json.loads((OUT/'design.json').read_text())
for p in parts:
    for pin,net in p['pins'].items():assert actual[p['ref'],pin] == net
# Default biases at reset: camera command PWDN high, other commands low.
for n in range(101,115):
    target = 'GNSS_EN' if n==113 else 'MCU_3V3' if n in (104,114) else 'GND'
    assert actual[f'R{n}','2'] == target
fp = pcbnew.FootprintLoad(str(OUT/'RehberControl.pretty'), 'TI_RTW0024B_TCA9539')
assert fp
pads = {p.GetNumber():p for p in fp.Pads() if p.GetNumber()}
assert set(pads)=={str(n) for n in range(1,26)}
mm=lambda v:round(pcbnew.ToMM(v),5)
for n in range(1,25):
    p=pads[str(n)]; side=(n-1)//6; k=(n-1)%6
    wanted=[(-1.9,-1.25+k*.5,.6,.24),(-1.25+k*.5,1.9,.24,.6),
            (1.9,1.25-k*.5,.6,.24),(1.25-k*.5,-1.9,.24,.6)][side]
    got=(mm(p.GetPosition().x),mm(p.GetPosition().y),mm(p.GetSize().x),mm(p.GetSize().y))
    assert got==wanted,(n,got,wanted)
assert mm(pads['25'].GetSize().x)==mm(pads['25'].GetSize().y)==2.45
mapping=json.loads((OUT/'pin-map.json').read_text())
gpio={n:v['gpio'] for n,v in mapping['gpio'].items()}
assert len(set(gpio.values()))==len(gpio)
assert not set(gpio.values()) & ({0,3,46}|set(range(22,33)))
assert [gpio[n] for n in ('ADC_PRE','ADC_LTE','ADC_SYS')]==[1,2,4]
assert [mapping['gpio'][n]['package_pin'] for n in ('CHARGE_ALLOW','IOX_RESET_N','BB_EN','LTE_CONNECT')]==[51,36,47,48]
camera=mapping['camera_ffc']
assert [camera[str(p)]['net'] for p in (19,21,22,20,18,16,14,12)]==[f'CAM_D{i}' for i in range(8)]
assert camera['23']['net'] is None and camera['24']['net'] is None
assert len(set(mapping['i2c_addresses_7bit'].values()))==4
violations=[v for s in json.loads((OUT/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
counts=Counter(v['severity'] for v in violations)
assert counts=={'warning':6,'error':1},counts
assert [v['type'] for v in violations if v['severity']=='error']==['pin_not_driven']
report={'status':'PASS for subsystem connectivity; full circuit NOT complete',
        'components':len(parts),'verified_component_pin_connections':sum(len(p['pins']) for p in parts),
        'verified_ic_pins':25,'verified_numbered_footprint_pads':25,
        'gpio_allocations':len(gpio),'erc_counts':dict(counts),
        'erc_open_issue':'SCL has no MCU source in this standalone sheet; six interface labels lack endpoints. No exclusions applied.',
        'mechanical_status':'New expander has not been placed in the nominal fit model; full-component fit and mass budget must be recalculated.',
        'firmware_status':'Portable driver host tested; no compiled ESP32 HAL or full peripheral sequencing yet'}
(OUT/'reports/connectivity.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
