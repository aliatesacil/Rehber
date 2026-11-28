import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prove complete old pin-net preservation and the five selected health bindings."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/servo-camera-circuit/full-candidate';H=R/'hardware/v10/research/wrist-vitals/led-power-pin-draft';O=R/'hardware/v10/research/wrist-vitals/main-schematic'
def read(p):
 root=E.parse(p).getroot();nodes={};types={}
 for net in root.findall('./nets/net'):
  for node in net.findall('node'):
   k=(node.get('ref'),node.get('pin'));assert k not in nodes,k;nodes[k]=net.get('name');types[k]=node.get('pinfunction')
 cs={c.get('ref'):dict(value=c.findtext('value'),footprint=c.findtext('footprint'))for c in root.findall('./components/comp')}
 return root,nodes,types,cs
base,bn,bt,bc=read(B/'netlist.xml');health,hn,ht,hc=read(H/'netlist.xml');root,nodes,types,cs=read(O/'netlist.xml')
assert len(bc)==310 and len(hc)==31 and len(cs)==341 and not set(bc)&set(hc)
assert cs=={**bc,**hc},'Unexpected value or footprint changes'
bindings=json.loads((O/'GPIO-binding.json').read_text())['bindings'];assert len(bindings)==5
changed={}
for pin,net in bn.items():
 if pin[0]=='U201' and pin[1]in bindings:
  d=bindings[pin[1]];assert 'unconnected-'in net and bt[pin]==d['GPIO'];assert nodes[pin]==d['net'];changed[pin[1]]=d
 else:assert nodes[pin]==net,(pin,net,nodes.get(pin))
assert len(changed)==5
for pin,net in hn.items():assert nodes[pin]==net,(pin,net,nodes.get(pin))
assert nodes['U1503','1']==nodes['R16','1']=='PWR_SDA'
assert nodes['U1503','8']==nodes['R15','1']=='PWR_SCL'
assert nodes['U1507','A2']==nodes['U2','E2']=='PRE_3V8'
assert nodes['U1506','4']==nodes['U4','8']=='MCU_3V3'
assert nodes['U1506','2']==nodes['U1','15']=='GND'
for pin,ref,pad in [('H8','U1505','2'),('J9','U1504','1'),('K8','U1504','6'),('J7','U1506','3'),('C15','U1507','B2')]:assert nodes['U201',pin]==nodes[ref,pad]
assert nodes['U1504','6']==nodes['U1503','6']
assert not list(O.glob('*.kicad_pcb'))
connected=sum(not net.startswith('unconnected-')for net in bn.values())
files=[Path(__file__),R/'scripts/hardware/integrate_wrist_vitals_main.py',B/'netlist.xml',H/'netlist.xml',O/'netlist.xml',O/'GPIO-binding.json',*O.glob('*.kicad_sch')]
report=dict(status='PASS_MAIN_SCHEMATIC_BINDING_AND_PRESERVATION',baseline_components=310,health_partial_components=31,total_components=341,sheets=len(root.findall('./design/sheet')),old_pin_net_pairs_checked=len(bn),old_connected_pin_net_pairs=connected,previously_unconnected_MCU_pins_bound=changed,all_other_base_pin_nets_preserved=True,all_health_pin_nets_preserved=True,component_values_and_footprints_preserved=True,host_I2C_3V3_LED_PRE3V8_logic_MCU3V3_and_GND_joined=True,health_firmware_HAL_and_GPIO_binding_pending=True,PCB_updated=False,new_health_footprints_assigned=False,optical_LED_PD_and_IMU_integration_incomplete=True,current_thermal_inrush_totalmass_runtime_and_fullfit_not_qualified=True,physical_test=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS:',len(cs),'components;',len(bn),'old pin/net pairs checked;5 formerly-NC GPIOs now connected;PCB not updated.')
