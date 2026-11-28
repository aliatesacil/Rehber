#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Camera voltage-domain and land-pattern checks, not a capture or fit test."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pcbnew as p

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/electrical'
xml=ET.parse(out/'reports/electrical.net.xml').getroot()
nodes={(x.attrib['ref'],x.attrib['pin']):n.attrib['name'] for n in xml.findall('./nets/net') for x in n.findall('node')}
def pin(ref,n,net):
    assert nodes.get((ref,str(n)))==net,(ref,n,net,nodes.get((ref,str(n))))
parts={x['ref']:x for x in json.loads((out/'camera-design.json').read_text())}
assert len(parts)==46
for ref,part,rail,en in [('U701','TPS7A2018PDQNR','CAM_DOVDD','CAM_IO_EN'),('U702','TPS7A2028PDQNR','CAM_AVDD','CAM_ANALOG_EN'),('U703','TPS7A2013DQNR','CAM_DVDD','CAM_CORE_EN')]:
    assert parts[ref]['value']==part
    for n,net in {1:rail,2:'GND',3:en,4:'MCU_3V3',5:'GND'}.items():pin(ref,n,net)
    assert any(x['value']=='2.2uF 10V X5R' and x['pins']=={'1':rail,'2':'GND'} for x in parts.values())
assert any(x['value']=='10k' and x['pins']=={'1':'CAM_DVDD','2':'GND'} for x in parts.values())
for ref,signals in [('U704',['D0','D1','D2','D3']),('U705',['D4','D5','D6','D7']),('U706',['PCLK','HREF','VSYNC'])]:
    for n,net in {1:'CAM_DOVDD',6:'GND',11:'MCU_3V3',12:'CAM_IO_EN'}.items():pin(ref,n,net)
    for i,s in enumerate(signals):
        pin(ref,2+i,'CAM_'+s+'_1V8');pin(ref,10-i,'CAM_'+s+'_BUF')
        assert any(x['value']=='22R' and x['pins']=={'1':'CAM_'+s+'_BUF','2':'CAM_'+s} for x in parts.values())
for n,net in {1:'MCU_3V3',2:'CAM_XCLK',3:'CAM_PWDN_CMD',4:'CAM_RESET_N_CMD',5:'GND',6:'GND',8:'CAM_RESET_N_1V8',9:'CAM_PWDN_1V8',10:'CAM_XCLK_BUF',11:'CAM_DOVDD',12:'CAM_IO_EN'}.items():pin('U707',n,net)
for n,net in {1:'PWR_SDA',2:'GND',3:'CAM_DOVDD',4:'CAM_SDA_1V8',5:'CAM_SCL_1V8',6:'CAM_RESET_N_CMD',7:'MCU_3V3',8:'PWR_SCL'}.items():pin('U708',n,net)
for n,net in {2:'GND',3:'CAM_SDA_1V8',4:'CAM_AVDD',5:'CAM_SCL_1V8',6:'CAM_RESET_N_1V8',7:'CAM_VSYNC_1V8',8:'CAM_PWDN_1V8',9:'CAM_HREF_1V8',10:'CAM_DVDD',11:'CAM_DOVDD',12:'CAM_D7_1V8',13:'CAM_XCLK_1V8',14:'CAM_D6_1V8',15:'GND',16:'CAM_D5_1V8',17:'CAM_PCLK_1V8',18:'CAM_D4_1V8',19:'CAM_D0_1V8',20:'CAM_D3_1V8',21:'CAM_D1_1V8',22:'CAM_D2_1V8','MP':'GND'}.items():pin('J701',n,net)
for n in [1,23,24]:assert nodes['J701',str(n)].startswith('unconnected-')
# No 1.8V camera signal connects directly to a MCU pin.
assert not any(ref=='U201' and net.endswith('_1V8') and net.startswith('CAM_') for (ref,n),net in nodes.items())
mm=lambda x:round(p.ToMM(x),4)
fp=p.FootprintLoad(str(out/'footprints/RehberCamera.pretty'),'TI_RUT0012A_TXU0104')
pads={x.GetNumber():x for x in fp.Pads()};assert len(pads)==12
for n,xy,size in [(1,(-.7,-.8),(.7,.2)),(5,(-.7,.8),(.7,.2)),(6,(0,.85),(.2,.7)),(7,(.7,.8),(.7,.2)),(11,(.7,-.8),(.7,.2)),(12,(0,-.85),(.2,.7))]:
    assert tuple(mm(v) for v in pads[str(n)].GetPosition())==xy
    assert tuple(mm(v) for v in pads[str(n)].GetSize())==size
board=p.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'))
fps={f.GetReference():f for f in board.GetFootprints()}
for ref in ['U701','U702','U703']:
    assert mm(fps[ref].GetLocalClearance())==.1
    assert fps[ref].GetFPID().GetLibItemName()=='TI_DQN0004A_TPS7A20'
pro=json.loads((out/'rehber-v10-electrical.kicad_pro').read_text())
assert next(c for c in pro['net_settings']['classes'] if c['name']=='Default')['clearance']==.15
jpads={x.GetNumber():x for x in fps['J701'].Pads()}
assert set(jpads)=={str(i) for i in range(1,25)}|{'MP'}
assert abs(mm(jpads['24'].GetPosition().x-jpads['1'].GetPosition().x))==11.5
result=dict(passed=True,scope='Exported rail, translator, FFC pin assignments and selected land anchors only',added_elements=46,core_voltage_nominal=1.3,local_DQN_clearance_mm=.1,fabrication_process_approved=False,FFC_mating_and_orientation_verified=False,camera_capture_tested=False,camera_power_driver_implemented=True,camera_power_driver_scope='Portable CameraPower model only; see firmware-tests.json; ESP32 async JPEG worker and SCCB bridge build; see target-build.json; physical capture untested',full_enclosure_fit=False)
(out/'reports/camera-connectivity.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
