import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/led-power-pin-draft';c=json.loads((O/'pin-contract.json').read_text());root=E.parse(O/'netlist.xml').getroot();nodes={}
for n in root.findall('./nets/net'):
 for p in n.findall('node'):nodes[p.get('ref'),p.get('pin')]=n.get('name')
for ref,key in [('U1502','hub_pins'),('U1503','translator_pins'),('U1504','control_translator_pins'),('U1505','reset_buffer_pins')]:
 for pin,d in c[key].items():
  name=nodes.get((ref,pin),'')
  if d['net']is None:assert 'unconnected-'in name,(ref,pin,name)
  else:assert name==d['net'],(ref,pin,name,d['net'])
afe={'A1':'PPG_VLED','A2':'AFE_SPI_SCLK','A3':'AFE_SPI_MISO','A4':'AFE_SPI_MOSI','A5':'AFE_SPI_CS_N','B1':'LED3_K','B2':'AFE_INT_N','B3':None,'B4':None,'B5':'PPG_VREF','C1':'LED2_K','C2':'PPG_1V8','C3':'GND','C4':'GND','C5':'GND','D1':'LED1_K','D2':'PPG_1V8','D3':'GND','D4':'PD2_K','D5':'PD1_K'}
for pin,net in afe.items():
 actual=nodes.get(('U1501',pin),'')
 assert (net==actual if net is not None else 'unconnected-' in actual),(pin,actual,net)
for ref,count in {'U1501':20,'U1502':25,'U1503':8,'U1504':8,'U1505':5,'U1506':5,'U1507':4}.items():
 assert len([pin for r,pin in nodes if r==ref])==count,(ref,count)
for hp,ap in [('18','A5'),('19','A2'),('20','A4'),('21','A3'),('14','B2')]:assert nodes['U1502',hp]==nodes['U1501',ap]
assert nodes['U1502','24']==nodes['U1503','5']!=nodes['U1503','8']
assert nodes['U1502','23']==nodes['U1503','4']!=nodes['U1503','1']
assert nodes['U1503','3']=='PPG_1V8'and nodes['U1503','7']=='MCU_3V3'
assert nodes['U1502','12']=='HUB_VCORE_BYPASS'
core=[(ref,pin)for(ref,pin),net in nodes.items()if net=='HUB_VCORE_BYPASS'];assert set(core)=={('U1502','12'),('C1513','1')},core
for pin in ['4','5','16','17','3','15']:assert 'unconnected-'in nodes['U1502',pin]
assert nodes['U1502','EP']=='GND'
assert nodes['U1503','6']==nodes['R1513','1']and nodes['R1513','2']=='GND'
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
proposed={'H8':'PE7','J9':'PE8','K8':'PE9','J7':'PE10','C15':'PE3'}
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
assert nodes['R1514','1']==nodes['U1505','2'] and nodes['R1514','2']=='GND'
assert 'unconnected-'in nodes['U1504','5']and'unconnected-'in nodes['U1504','8']
# Hard-coded vendor DQN pin mapping, independent of generated pin contract.
for pin,net in {'1':'PPG_1V8','2':'GND','3':'VITALS_LOGIC_EN_3V3','4':'MCU_3V3','5':'GND'}.items():assert nodes['U1506',pin]==net
assert nodes['C1520','1']=='MCU_3V3' and nodes['C1521','1']=='PPG_1V8'
assert nodes['C1520','2']==nodes['C1521','2']=='GND'
assert set((ref,pin)for(ref,pin),net in nodes.items()if net=='VITALS_LOGIC_EN_3V3')=={('U1506','3')}
assert not any(net in ['GND_VITALS','CAM_DOVDD','LNA_1V8','SIM_1V8'] for net in nodes.values())
ppg_sources=[(ref,pin)for(ref,pin),net in nodes.items()if net=='PPG_1V8'and ref=='U1506'];assert ppg_sources==[('U1506','1')]
assert nodes['U1501','A1']=='PPG_VLED'
# Candidate LED source is the switch; upstream rail owner remains unimplemented.
led_nodes=[p for n in root.findall('./nets/net') if n.get('name')=='PPG_VLED' for p in n.findall('node')]
assert [(p.get('ref'),p.get('pin'))for p in led_nodes if p.get('pintype')=='power_out']==[('U1507','A1')]
assert len(components)==31
for pin,net in {'A1':'PPG_VLED','A2':'PRE_3V8','B1':'GND','B2':'VITALS_LED_EN_3V3'}.items():assert nodes['U1507',pin]==net
assert nodes['C1522','1']=='PRE_3V8' and nodes['C1523','1']=='PPG_VLED'
assert nodes['C1522','2']==nodes['C1523','2']=='GND'
assert set((ref,pin)for(ref,pin),net in nodes.items()if net=='VITALS_LED_EN_3V3')=={('U1507','B2')}
assert any(n.get('name')=='PRE_3V8' and any(p.get('ref')=='U2' and p.get('pin')=='E2' for p in n.findall('node')) for n in base.findall('./nets/net'))
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_led.py',R/'firmware/stm32u575/RehberU575PassiveHold/BoardPins.h',O/'pin-contract.json',O/'netlist.xml',*O.glob('*.kicad_sch'),R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml']
out=dict(status='PASS_NATIVE_LED_SOURCE_CANDIDATE',LED_switch_terminals=4,LED_source_candidate_not_qualified=True,shared_PRE_rail_ownership_unimplemented=True,logic_LDO_terminals=5,logic_LDO_enable_proposal='PE10/J7',logic_LDO_regulator_added_but_unqualified=True,LED_supply_unpowered=False,physical_noise_thermal_current_and_sequencing_test=False,hub_terminals=25,translator_terminals=8,control_translator_terminals=8,reset_buffer_terminals=5,proposed_GPIO_balls=proposed,GPIOs_still_NC_in_mainboard_and_absent_in_firmware=True,mainboard_or_GPIO_hardware_not_modified=True,AFE_terminals=20,interchip_SPI_and_INT_paths_checked=5,VCORE_only_bypass=True,DNC_and_NC_unconnected=True,host_sensor_I2C_nets_separated_by_translator=True,existing_host_pullups_3V3_verified=True,new_physical_symbol_count=len(components),new_references_do_not_collide=True,MFIO_reset_controls_not_directly_bound_to3V3=True,clock_part_and_load_parasitics_pending=True,regulators_optics_IMU_firmware_footprints_physical_measurement_and_fullPCB_not_complete=True,source_PDF_visual_review_pending=True,medical_accuracy_verified=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS:75ICterminals,5interchipnets,voltageboundary,VCORE,DNC,refuniqueness;',len(components),'partialphysicalsymbols.')
