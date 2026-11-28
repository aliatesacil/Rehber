#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent checks against ADI pin table/90-0031 and Same Sky p2."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
import pcbnew
r=Path(__file__).resolve().parents[2];out=r/'hardware/v10/electrical'
x=ET.parse(out/'reports/electrical.net.xml').getroot();nets={}
for net in x.findall('./nets/net'):
 for n in net.findall('node'):nets[n.attrib['ref'],n.attrib['pin']]=net.attrib['name']
expected={1:'AUDIO_DIN',2:'AUDIO_GAIN',3:'GND',4:'AUDIO_SD',7:'SYS',8:'SYS',9:'SPK_P',10:'SPK_N',11:'GND',14:'AUDIO_LRCLK',15:'GND',16:'AUDIO_BCLK',17:'GND'}
for pin,net in expected.items():assert nets['U401',str(pin)]==net
for pin in (5,6,12,13):assert nets['U401',str(pin)].startswith('unconnected-')
for ref,a,b in [('R401','AMP_EN','AUDIO_SD'),('R402','SYS','AUDIO_GAIN'),('R403','I2S_BCLK','AUDIO_BCLK'),('R404','I2S_LRCLK','AUDIO_LRCLK'),('R405','I2S_DOUT','AUDIO_DIN'),('LS401','SPK_P','SPK_N'),('R107','AMP_EN','GND')]:
 assert nets[ref,'1']==a and nets[ref,'2']==b
for pin,net in ((43,'I2S_BCLK'),(44,'I2S_LRCLK'),(45,'I2S_DOUT')):
 assert nets['U201',str(pin)]==net
# Espressif IO MUX: GPIO38/39/40 are package43/44/45.
parts={p['ref']:p for p in json.loads((out/'design.json').read_text())}
assert parts['R401']['value']=='2k' and parts['R402']['value']=='100k 1%'
mm=lambda n:round(pcbnew.ToMM(n),4)
fp=pcbnew.FootprintLoad(str(out/'footprints/RehberAudio.pretty'),'MAX98357_T1633_4_EP1p23')
pads={p.GetNumber():p for p in fp.Pads() if p.GetNumber()};assert set(pads)=={str(n) for n in range(1,18)}
for n in range(1,17):
 side,k=divmod(n-1,4)
 xy=[(-1.425,-.75+k*.5),(-.75+k*.5,1.425),(1.425,.75-k*.5),(.75-k*.5,-1.425)][side]
 p=pads[str(n)];assert (mm(p.GetPosition().x),mm(p.GetPosition().y))==xy
 assert sorted([mm(p.GetSize().x),mm(p.GetSize().y)])==[.3,.8]
assert (mm(pads['17'].GetSize().x),mm(pads['17'].GetSize().y))==(1.23,1.23)
assert not pads['17'].IsOnLayer(pcbnew.F_Paste)
sp=pcbnew.FootprintLoad(str(out/'footprints/RehberAudio.pretty'),'SameSky_CMS150803_088S_X8_CONTACTS')
ps={p.GetNumber():p for p in sp.Pads()};assert set(ps)=={'1','2'}
for n,xpos in (('1',-6.95),('2',6.95)):
 p=ps[n];assert (mm(p.GetPosition().x),mm(p.GetPosition().y))==(xpos,3.09)
 assert (mm(p.GetSize().x),mm(p.GetSize().y))==(2,2)
 assert not p.IsOnLayer(pcbnew.F_Paste)
board=pcbnew.LoadBoard(str(out/'rehber-v10-electrical.kicad_pcb'))
amp=next(f for f in board.GetFootprints() if f.GetReference()=='U401')
assert amp.GetLayer()==pcbnew.B_Cu
assert (mm(amp.GetPosition().x)-100,mm(amp.GetPosition().y)-100)==(37.5,35.5)
# Check actual copper lands against the declared audio XY allocation, not all
# component fit. Support parts and thermal vias are still unplaced/unrouted.
for pad in amp.Pads():
 box=pad.GetBoundingBox()
 assert mm(box.GetLeft())>=132 and mm(box.GetRight())<=143
 assert mm(box.GetTop())>=133 and mm(box.GetBottom())<=138
report=dict(status='PASS pin/net and land-pattern checks ONLY',components=9,amplifier='MAX98357AETE+T',land_pattern='90-0031 Rev C',analog_gain_dB=3,source_PCM='16kHz signed PCM16 mono, duplicated stereo',digital_gain_ceiling=.5,standby_policy='SD_MODE low; clocks alone stopped is not shutdown',amplifier_inside_nominal_reservation=True,speaker_contacts_placed=False,acoustic_thermal_RF_qualified=False,target_I2S_verified=False)
(out/'reports/audio-connectivity.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
