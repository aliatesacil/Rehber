#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exported motor circuit audit. Does not certify physical haptics or thermal limits."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew
r=Path(__file__).resolve().parents[2];out=r/'hardware/v10/electrical';x=ET.parse(out/'reports/electrical.net.xml').getroot();nets={}
for net in x.findall('./nets/net'):
 for n in net.findall('node'):nets[n.attrib['ref'],n.attrib['pin']]=net.attrib['name']
# TI DBV pin table, Nexperia G/S/D and K/A pin tables; source checked separately.
for pin,net in {1:'SYS',2:'GND',3:'SYS',5:'MOTOR_3V0'}.items():assert nets['U501',str(pin)]==net
assert nets['U501','4'].startswith('unconnected-')
for idx,side in enumerate(('L','R')):
 num=str(501+idx);gate='MOTOR_'+side+'_GATE';ret='MOTOR_'+side+'_RETURN'
 for pin,net in {1:gate,2:'GND',3:ret}.items():assert nets['Q'+num,str(pin)]==net
 assert nets['D'+num,'1']==nets['M'+num,'1']=='MOTOR_3V0'
 assert nets['D'+num,'2']==nets['M'+num,'2']==ret
 assert nets['R'+str(501+2*idx),'1']=='MOTOR_'+side+'_PWM'
 assert nets['R'+str(501+2*idx),'2']==gate
 assert nets['R'+str(502+2*idx),'1']==gate and nets['R'+str(502+2*idx),'2']=='GND'
 assert nets['U201',str(12+idx)]=='MOTOR_'+side+'_PWM'
parts={p['ref']:p for p in json.loads((out/'design.json').read_text())}
assert parts['U501']['value']=='TPS7A0230PDBVR'
for ref in ('R502','R504'):assert parts[ref]['value']=='47k'
for ref in ('Q501','Q502'):assert parts[ref]['value']=='PMV20XNER'
for ref in ('D501','D502'):assert parts[ref]['value']=='BAT54H,115'
board=pcbnew.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()}
for ref in ('M501','M502'):
 pads={p.GetNumber():p for p in fps[ref].Pads()};assert set(pads)=={'1','2'}
 for pad in pads.values():
  assert not pad.IsOnLayer(pcbnew.F_Paste)
  assert round(pcbnew.ToMM(pad.GetSize().x),3)==1.5 and round(pcbnew.ToMM(pad.GetSize().y),3)==2
assert fps['U501'].GetLayer()==pcbnew.F_Cu # DBV too tall for lower1.4mm allocation.
# Rating comparison only: not load testing, fault-current protection or thermal proof.
assert 2*.085<.2
# TI table: +/-1.5% temperature accuracy,5mV line,50mV load; only with regulation headroom.
assert 3*1.015+.005+.050<3.6
result=dict(status='PASS exported pins/pads and nominal rating comparison ONLY',components=15,motor_rail_V=3,regulator_rated_mA=200,motor_catalog_start_max_mA=85,motors_simultaneously_requested=1,motor_bodies_on_main_PCB=False,wire_terminations_in_PCB=True,full_placement=False,hardware_watchdog_gpio_reset_verified=False,thermal_EMI_runtime_perception_qualified=False,motor_source_status='Prototype sampling specification R000-V009; production qualification not established')
(out/'reports/haptic-connectivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
