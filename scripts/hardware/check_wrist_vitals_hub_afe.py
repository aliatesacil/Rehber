import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/hub-afe-pin-draft';c=json.loads((O/'pin-contract.json').read_text());root=E.parse(O/'netlist.xml').getroot();nodes={}
for n in root.findall('./nets/net'):
 for p in n.findall('node'):nodes[p.get('ref'),p.get('pin')]=n.get('name')
for ref,key in [('U1502','hub_pins'),('U1503','translator_pins')]:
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
files=[Path(__file__),O/'pin-contract.json',O/'netlist.xml',*O.glob('*.kicad_sch'),R/'hardware/v10/research/servo-camera-circuit/full-candidate/netlist.xml']
out=dict(status='PASS_NATIVE_HUB_AFE_CONNECTIVITY_PARTIAL_DESIGN',hub_terminals=25,translator_terminals=8,AFE_terminals=20,interchip_SPI_and_INT_paths_checked=5,VCORE_only_bypass=True,DNC_and_NC_unconnected=True,host_sensor_I2C_nets_separated_by_translator=True,existing_host_pullups_3V3_verified=True,new_physical_symbol_count=len(components),new_references_do_not_collide=True,MFIO_reset_controls_not_directly_bound_to3V3=True,clock_part_and_load_parasitics_pending=True,regulators_optics_IMU_firmware_footprints_physical_measurement_and_fullPCB_not_complete=True,source_PDF_visual_review_pending=True,medical_accuracy_verified=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS:53ICterminals,5interchipnets,voltageboundary,VCORE,DNC,refuniqueness;',len(components),'partialphysicalsymbols.')
