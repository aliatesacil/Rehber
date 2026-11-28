#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent primary-pin and package audit of GNSS in exported combined design."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
import pcbnew
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/electrical'
xml=ET.parse(OUT/'reports/electrical.net.xml').getroot();nodes={}
for net in xml.findall('./nets/net'):
 for n in net.findall('node'):nodes[n.attrib['ref'],n.attrib['pin']]=net.attrib['name']
required={'A4':'GNSS_RTC_I','A5':'GNSS_RTC_O','B1':'GNSS_3V3','B9':'GNSS_RF_IN',
 'D2':'GNSS_D2_E2','E2':'GNSS_D2_E2','F9':'GNSS_RESERVED_F9','G7':'GNSS_RESERVED_G7',
 'G1':'GNSS_TX_3V3','H1':'GNSS_RX_3V3','J4':'GNSS_3V3','J5':'GNSS_BACKUP'}
for p,n in required.items():assert nodes['U301',p]==n
for p in 'A1 A2 A3 A8 A9 B2 B8 C3 C9 E3 E4 E9 F1 F3 F4 G3 G4 G5 G6 H8 J8 J9'.split():assert nodes['U301',p]=='GND'
for p in 'A6 A7 C1 C4 C5 C6 C7 D1 D9 E1 E7 F7 G9 H9 J1 J2 J3 J6 J7'.split():assert nodes.get(('U301',p),'unconnected-').startswith('unconnected-')
for pin,net in {1:'GNSS_TX_3V3',2:'GND',3:'MCU_3V3',4:'GNSS_RX',5:'GNSS_TX',6:'GNSS_IO_EN',7:'GNSS_3V3',8:'GNSS_RX_3V3'}.items():assert nodes['U303',str(pin)]==net
for pin,net in {1:'MCU_3V3',2:'MCU_3V3',3:'GNSS_PG',4:'GND',5:'GNSS_QOD',6:'GNSS_3V3',7:'GNSS_CT',8:'GNSS_EN'}.items():assert nodes['U302',str(pin)]==net
# MCU RX/TX names are from MCU perspective, not module perspective.
assert nodes['U201','41']==nodes['U303','4']=='GNSS_RX'
assert nodes['U201','42']==nodes['U303','5']=='GNSS_TX'
assert nodes['U101','13']==nodes['U303','6']=='GNSS_IO_EN'
assert nodes['U101','17']==nodes['U302','3']=='GNSS_PG'
assert nodes['R113','1']=='GNSS_PG' and nodes['R113','2']=='GNSS_EN'
assert nodes['R301','1']=='MCU_3V3' and nodes['R301','2']=='GNSS_BACKUP'
assert nodes['Y301','1']=='GNSS_RTC_I' and nodes['Y301','2']=='GNSS_RTC_O'
parts={p['ref']:p for p in json.loads((OUT/'design.json').read_text())}
assert '50V' in parts['C307']['value'] and '50V' in parts['C14']['value']
fp=pcbnew.FootprintLoad(str(OUT/'footprints/RehberGNSS.pretty'),'MIA_M10Q_SLGA53')
pads={p.GetNumber():p for p in fp.Pads()}
rows={'A':'123456789','B':'1289','C':'1345679','D':'129','E':'123479','F':'13479','G':'1345679','H':'189','J':'123456789'}
assert set(pads)=={r+c for r,cols in rows.items() for c in cols}
mm=lambda v:round(pcbnew.ToMM(v),5)
for ri,(row,cols) in enumerate(rows.items()):
 for col in cols:
  p=pads[row+col];assert (mm(p.GetPosition().x),mm(p.GetPosition().y))==((int(col)-5)*.5,(ri-4)*.5)
  assert mm(p.GetSize().x)==mm(p.GetSize().y)==.27
  assert mm(p.GetLocalSolderMaskMargin())==.05
fp=pcbnew.FootprintLoad(str(OUT/'footprints/RehberGNSS.pretty'),'TI_DTT0008A_TXU0202')
pads={p.GetNumber():p for p in fp.Pads()};assert len(pads)==8
assert mm(pads['1'].GetPosition().x)==-.275 and mm(pads['1'].GetSize().x)==.35
assert mm(pads['8'].GetPosition().x)==.3 and mm(pads['8'].GetPosition().y)==-.75
assert mm(pads['4'].GetPosition().y)==.75 and mm(pads['5'].GetPosition().y)==.75
fp=pcbnew.FootprintLoad(str(OUT/'footprints/RehberGNSS.pretty'),'Epson_FC135')
for p in fp.Pads():assert mm(p.GetSize().x)==1 and mm(p.GetSize().y)==1.8 and abs(mm(p.GetPosition().x))==1.25
# Keepouts survive board import without shrinking the protected physical area.
from kicad_sexpr import parse,children,child
f=parse((OUT/'footprints/RehberGNSS.pretty/Hirose_UFL_R_SMT1_6Cu.kicad_mod').read_text())
z=children(f,'zone')[0];assert set(child(z,'layers')[1:])=={'F.Cu','B.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu'}
f=parse((OUT/'footprints/RehberGNSS.pretty/Epson_FC135.kicad_mod').read_text())
z=children(f,'zone')[0];assert child(z,'layers')[1:]==['F.Cu']
assert child(child(z,'polygon'),'pts')[1:]==[['xy','-.75','-.9'],['xy','.75','-.9'],['xy','.75','.9'],['xy','-.75','.9']]
result={'status':'PASS: schematic pins, UART direction, backup separation and primary-source footprints checked',
 'gnss_components':len([p for p in parts.values() if p.get('group','').startswith('gnss')]),'receiver_pads':53,'transceiver_pads':8,
 'backup_typical_uA_at_3p3V':28,'backup_measured':False,'startup_supply_requirement_mA':100,
 'required_VIO_ramp_us_per_V':[25,35000],'ramp_verified_in_hardware':False,
 'PG_meaning':'TPS22992 pass-FET gate ready, not a voltage monitor',
 'antenna_selected':False,'RF_coexistence_verified':False,'target_firmware_compiled':False}
(OUT/'reports/gnss-connectivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
