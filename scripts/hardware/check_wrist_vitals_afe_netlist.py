import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check KiCad-exported connectivity independently of drawing coordinates."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/afe-pin-draft';p=O/'netlist.xml';root=E.parse(p).getroot();contract=json.loads((O/'pin-contract.json').read_text());actual={};byref={}
for net in root.findall('./nets/net'):
 for node in net.findall('node'):
  byref[node.get('ref'),node.get('pin')]=net.get('name')
  if node.get('ref')=='U1501':actual[node.get('pin')]=net.get('name')
assert len(actual)==20
for pin,d in contract['pin_map'].items():
 if d['net']is None:assert 'unconnected-'in actual[pin]
 else:assert actual[pin]==d['net'],pin
assert actual['D4']=='PD2_K'and actual['C5']=='GND_VITALS'
for ref,net in [('C1501','PPG_1V8'),('C1502','PPG_1V8'),('C1503','PPG_1V8'),('C1504','PPG_VLED'),('C1505','PPG_VREF')]:assert {byref[ref,'1'],byref[ref,'2']}=={net,'GND_VITALS'}
assert {byref['R1501','1'],byref['R1501','2']}=={'PPG_1V8','AFE_INT_N'}
physical=[q.get('ref')for q in root.findall('./components/comp')];assert set(physical)==set(contract['physical_parts'])
files=[Path(__file__),p,O/'pin-contract.json',O/'wrist-vitals-afe-pin-draft.kicad_sch']
(O/'native-connectivity-check.json').write_text(json.dumps(dict(status='PASS_AFE_SUBCIRCUIT_NATIVE_NETLIST_ONLY',AFE_balls=20,physical_parts=physical,datasheet_text_reviewed=True,visual_PDF_review_pending=True,schematic_preview_reviewed=True,complete_sensor_hub_optics_power_footprint_or_PCB=False,medical_or_physical_accuracy_measured=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files}),indent=2)+'\n');print('PASS native20ballmap+5bypassnets+INTpullup;7physicalparts;notcompletewearable.')
