#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent datasheet anchor, domain and package checks; not a radio test."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
import pcbnew as p
r=Path(__file__).resolve().parents[2];o=r/'hardware/v10/electrical'
xml=ET.parse(o/'reports/electrical.net.xml').getroot()
nodes={(x.attrib['ref'],x.attrib['pin']):n.attrib['name'] for n in xml.findall('./nets/net') for x in n.findall('node')}
def pin(ref,n,net):assert nodes.get((ref,str(n)))==net,(ref,n,net,nodes.get((ref,str(n))))
# Quectel V1.1 Table9 and Fig2, ST DB4082 Rev5 Fig12; independent of generator.
for n in [1,10,27,34,36,37,40,41,45,46,47,48,70,71,72,73,88,89,90,91,92,93,94,95]:pin('U601',n,'GND')
for n,net in {7:'LTE_PWRKEY_N',11:'LTE_SIM_IO',12:'LTE_SIM_RST',13:'LTE_SIM_CLK',14:'LTE_SIM_VDD',15:'LTE_RESET_N',17:'LTE_RX_1V8',18:'LTE_TX_1V8',20:'LTE_RI_1V8',24:'LTE_VDD_EXT_1V8',25:'LTE_STATUS_1V8',35:'LTE_RF',38:'LTE_DEBUG_RX_1V8',39:'LTE_DEBUG_TX_1V8',42:'LTE_3V8',43:'LTE_3V8',59:'LTE_USB_DP',60:'LTE_USB_DM',61:'LTE_USB_VBUS',82:'LTE_USB_BOOT_N'}.items():pin('U601',n,net)
for n in [2,3,4,5,6,8,26,44,49,50,51,52,53,54,55,56,57,58,62,63,64,65,68,69,74,75,76,77,78,80,81,84,85,86,97,98,99,100,101,102,103,106,107,108,109]:assert nodes['U601',str(n)].startswith('unconnected-')
for n,net in {1:'GND',3:'ESIM_IO',6:'ESIM_CLK',7:'ESIM_RST',8:'LTE_SIM_VDD'}.items():pin('U604',n,net)
for n in [2,4,5]:assert nodes['U604',str(n)].startswith('unconnected-')
for n,net in {1:'LTE_TX_1V8',2:'GND',3:'MCU_3V3',4:'LTE_RX',5:'LTE_TX',6:'MODEM_IO_EN',7:'LTE_VDD_EXT_1V8',8:'LTE_RX_1V8'}.items():pin('U602',n,net)
for n,net in {1:'LTE_RI_3V3',2:'GND',3:'LTE_VDD_EXT_1V8',4:'LTE_RI_1V8',5:'LTE_STATUS_1V8',6:'MODEM_IO_EN',7:'MCU_3V3',8:'MODEM_STATUS_3V3'}.items():pin('U603',n,net)
for n,net in {1:'LTE_KEY_GATE',2:'GND',3:'LTE_PWRKEY_N'}.items():pin('Q601',n,net)
for n,net in {1:'LTE_RESET_GATE',2:'GND',3:'LTE_RESET_N'}.items():pin('Q602',n,net)
mm=lambda x:round(p.ToMM(x),4)
fp=p.FootprintLoad(str(o/'footprints/RehberLTE.pretty'),'EG800Q_LGA109_15p8x17p7')
pads={x.GetNumber():x for x in fp.Pads()};assert len(pads)==109 and set(pads)=={str(n) for n in range(1,110)}
# Fig36/37 dimensions. Side-row centres use geometric symmetry, documented
# as an inference requiring supplier-CAD comparison before production.
anchors={1:(-7.1,-6.6),13:(-7.1,6.6),23:(7.1,6.6),35:(7.1,-6.6),42:(-2.2,-8.05),43:(-3.3,-8.05),14:(-4.4,8.05),98:(-5.5,-8.05),97:(5.5,-8.05),95:(-5.5,8.05),96:(5.5,8.05),99:(-5,-6),100:(-5,6),104:(5,-6),103:(5,6),106:(-3.6,-5.95),105:(3.6,-5.95),101:(-3.6,5.95),102:(3.6,5.95),73:(-3.2,-4.2),80:(-3.2,4.2),88:(3.2,-4.2),81:(3.2,4.2),89:(-.9,-1.8),94:(.9,1.8),107:(-1.2,4.15),109:(1.2,4.15)}
for n,xy in anchors.items():assert tuple(mm(v) for v in pads[str(n)].GetPosition())==xy,(n,xy)
for n,size in {1:(1,.6),42:(.6,1),99:(1,.7),106:(.7,1),73:(1,.7),89:(1.3,1.3),107:(.7,1)}.items():assert tuple(mm(v) for v in pads[str(n)].GetSize())==size
court=[s for s in fp.GraphicalItems() if s.GetLayer()==p.F_CrtYd];assert len(court)==1
assert tuple(mm(v) for v in court[0].GetStart())==(-10.9,-11.85)
assert tuple(mm(v) for v in court[0].GetEnd())==(10.9,11.85)
esim=p.FootprintLoad(str(o/'footprints/RehberLTE.pretty'),'ST_MFF2_6x5_ENGINEERING');epads={x.GetNumber():x for x in esim.Pads()}
assert set(epads)==set('12345678')
for n,xy in {1:(-2.75,-1.905),3:(-2.75,.635),6:(2.75,.635),7:(2.75,-.635),8:(2.75,-1.905)}.items():assert tuple(mm(v) for v in epads[str(n)].GetPosition())==xy
assert len(list(esim.Zones()))==1
board=p.LoadBoard(str(o/'rehber-v10-electrical.kicad_pcb'));fps={x.GetReference():x for x in board.GetFootprints()}
assert fps['U601'].GetLayer()==p.F_Cu and fps['U604'].GetLayer()==p.B_Cu
assert all(fps[n].GetOrientationDegrees()==90 for n in ['U601','U604'])
# Strict point-in-polygon for every land corner of these two placed packages.
poly=json.loads((r/'mechanical/v10/interface.json').read_text())['board']['outline_xy']
def inside(x,y):
    cross=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:cross=not cross
    return cross
for ref in ['U601','U604']:
    for pad in fps[ref].Pads():
        bb=pad.GetBoundingBox()
        for corner in [bb.GetOrigin(),bb.GetEnd(),p.VECTOR2I(bb.GetX(),bb.GetBottom()),p.VECTOR2I(bb.GetRight(),bb.GetY())]:
            assert inside(mm(corner.x)-100,mm(corner.y)-100),(ref,pad.GetNumber())
parts=json.loads((o/'lte-design.json').read_text());assert len(parts)==47
# No digital-domain shortcuts through pullups. SIM power comes solely from modem.
for net in ['LTE_SIM_VDD','LTE_RX_1V8','LTE_TX_1V8','LTE_VDD_EXT_1V8']:
    assert not any(ref=='U201' and actual==net for (ref,pin_number),actual in nodes.items()),net
sim_caps=[c for c in parts if c['ref'].startswith('C') and c['pins']['1']=='LTE_SIM_VDD']
assert sorted(c['value'] for c in sim_caps)==['100nF 10V 10%','680nF 10V 10%']
assert (100+680)*1.1<1000
for net in ['LTE_USB_DP_TP','LTE_USB_DM_TP']:
    links=[c for c in parts if c['ref'].startswith('R') and c['pins'].get('2')==net];assert len(links)==1 and links[0]['dnp']
result=dict(scope='Exported pin/domain connections, land anchors and candidate pad containment only',passed=True,added_schematic_elements=len(parts),modem_lands=109,modem_land_anchors_checked=len(anchors),candidate_placed=['U601','U604'],courtyard_extra_mm=3,land_symmetry_inference_requires_vendor_confirmation=True,esim_land_manufacturer_approved=False,esim_capacitance_deviation_qualified=False,operator_profile_accepted=False,IMEI_acceptance_verified=False,complete_placement=False,radio_tested=False)
(o/'reports/lte-connectivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
