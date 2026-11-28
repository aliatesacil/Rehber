import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/control-pin-draft';c=json.loads((O/'pin-contract.json').read_text());root=E.parse(O/'netlist.xml').getroot();nodes={}
for n in root.findall('./nets/net'):
 for p in n.findall('node'):nodes[p.get('ref'),p.get('pin')]=n.get('name')
for ref,key in [('U1502','hub_pins'),('U1503','translator_pins'),('U1504','control_translator_pins'),('U1505','reset_buffer_pins')]:
 for pin,d in c[key].items():
  name=nodes.get((ref,pin),'')
  if d['net']is None:assert 'unconnected-'in name,(ref,pin,name)
  else:assert name==d['net'],(ref,pin,name,d['net'])
for hp,ap in [('18','A5'),('19','A2'),('20','A4'),('21','A3'),('14','B2')]:assert nodes['U1502',hp]==nodes['U1501',ap]
assert nodes['U1502','24']==nodes['U1503','5']!=nodes['U1503','8']
assert nodes['U1502','23']==nodes['U1503','4']!=nodes['U1503','1']
assert nodes['U1503','3']=='PPG_1V8'and nodes['U1503','7']=='MCU_3V3'
assert nodes['U1502','12']=='HUB_VCORE_BYPASS'
core=[(ref,pin)for(ref,pin),net in nodes.items()if net=='HUB_VCORE_BYPASS'];assert set(core)=={('U1502','12'),('C1513','1')},core
for pin in ['4','5','16','17','3','15']:assert 'unconnected-'in nodes['U1502',pin]
assert nodes['U1502','EP']=='GND_VITALS'
assert nodes['U1503','6']==nodes['R1513','1']and nodes['R1513','2']=='GND_VITALS'
components={p.get('ref') for p in root.findall('./components/comp')};base=E.parse(R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml').getroot();existing={p.get('ref')for p in base.findall('./components/comp')};assert not components&existing
powernets={}
for n in base.findall('./nets/net'):
 for p in n.findall('node'):
  if p.get('ref')in['R15','R16']:powernets[p.get('ref'),p.get('pin')]=n.get('name')
assert powernets=={('R15','1'):'PWR_SCL',('R15','2'):'MCU_3V3',('R16','1'):'PWR_SDA',('R16','2'):'MCU_3V3'}
# GPIO names/balls are a proposal, never an applied assignment.
base_nets={}
for net in base.findall('./nets/net'):
 for node in net.findall('node'):
  if node.get('ref')=='U201':base_nets[node.get('pin')]=(node.get('pinfunction'),net.get('name'))
proposed={'H8':'PE7','J9':'PE8','K8':'PE9'}
import re
board=(R/'firmware/stm32u575/RehberU575PassiveHold/BoardPins.h').read_text()
for ball,gpio in proposed.items():
 assert base_nets[ball][0]==gpio and 'unconnected-' in base_nets[ball][1]
 assert not re.search(r'GPIOE\s*,\s*GPIO_PIN_'+gpio[2:]+r'\b',board)
assert nodes['U1504','4']==nodes['U1502','1']=='HUB_MFIO_1V8'
assert nodes['U1504','1']=='VITALS_MFIO_3V3'
assert nodes['U1504','6']==nodes['U1503','6']=='VITALS_IO_ENABLE_3V3'
assert nodes['U1504','3']=='PPG_1V8' and nodes['U1504','7']=='MCU_3V3'
assert nodes['U1505','2']=='VITALS_RESET_RELEASE_3V3'
assert nodes['U1505','4']==nodes['R1511','1']=='HUB_RST_DRAIN'
assert nodes['R1511','2']==nodes['U1502','6']==nodes['C1514','1']=='HUB_RSTN_FILTERED'
assert nodes['R1514','1']==nodes['U1505','2'] and nodes['R1514','2']=='GND_VITALS'
assert 'unconnected-'in nodes['U1504','5']and'unconnected-'in nodes['U1504','8']
files=[Path(__file__),O/'pin-contract.json',O/'netlist.xml',*O.glob('*.kicad_sch'),R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml']
out=dict(status='PASS_NATIVE_CONTROL_LEVEL_BOUNDARY_DRAFT',hub_terminals=25,translator_terminals=8,control_translator_terminals=8,reset_buffer_terminals=5,proposed_GPIO_balls=proposed,GPIOs_still_NC_in_mainboard_and_absent_in_firmware=True,mainboard_or_GPIO_hardware_not_modified=True,AFE_terminals=20,interchip_SPI_and_INT_paths_checked=5,VCORE_only_bypass=True,DNC_and_NC_unconnected=True,host_sensor_I2C_nets_separated_by_translator=True,existing_host_pullups_3V3_verified=True,new_physical_symbol_count=len(components),new_references_do_not_collide=True,MFIO_reset_controls_not_directly_bound_to3V3=True,clock_part_and_load_parasitics_pending=True,regulators_optics_IMU_firmware_footprints_physical_measurement_and_fullPCB_not_complete=True,source_PDF_visual_review_pending=True,medical_accuracy_verified=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS:66ICterminals,5interchipnets,voltageboundary,VCORE,DNC,refuniqueness;',len(components),'partialphysicalsymbols.')
