#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Generate v0.3 electrical design and UNROUTED placement; never manufacturing output."""
import os, sys, json, csv, uuid, shutil, math, copy
from pathlib import Path
import pcbnew as p
from kicad_sexpr import parse,emit,children,child,symbol
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'hardware/v03'; OUT.mkdir(exist_ok=True)
FP=Path(os.environ['KICAD9_FOOTPRINT_DIR']); LOCAL=OUT/'RehberV03.pretty'; LOCAL.mkdir(exist_ok=True)
uid=lambda name:str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-v03/'+name))
q=lambda value:json.dumps(str(value),ensure_ascii=False)

def footprint(name, w, h, pads, th=False, note=''):
 lines=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr {"through_hole" if th else "smd"})',
 f'(descr {q(note)})',f'(fp_rect (start {-w/2} {-h/2}) (end {w/2} {h/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 f'(fp_rect (start {-w/2-.5} {-h/2-.5}) (end {w/2+.5} {h/2+.5}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_text reference "REF**" (at 0 -3) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 f'(fp_text value "{name}" (at 0 0) (layer "F.Fab") (effects (font (size .7 .7) (thickness .1))))']
 lines.append('(fp_text user "${REFERENCE}" (at 0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))')
 for n,x,y,sx,sy in pads:
  layers='"*.Cu" "*.Mask"' if th else '"F.Cu" "F.Paste" "F.Mask"'
  lines.append(f'(pad "{n}" {"thru_hole" if th else "smd"} rect (at {x} {y}) (size {sx} {sy}) '+('(drill 1) ' if th else '')+f'(layers {layers}))')
 lines.append(')');(LOCAL/(name+'.kicad_mod')).write_text('\n'.join(lines))

# EG915U standard AT Hardware Design V1.1, figures 2 and 40; top view.
pads=[]
ys=[-9.7+1.1*i for i in range(10)]+[1.9+1.1*i for i in range(8)]
for i,y in enumerate(ys): pads += [(i+1,-9.125,y,1.05,.7),(49-i,9.125,y,1.05,.7)]
xs=[-7.15+1.1*i for i in range(6)]+[.85+1.1*i for i in range(7)]
for i,x in enumerate(xs): pads += [(19+i,x,10.975,.7,1.05),(62-i,x,-10.975,.7,1.05)]
# Base inner pads have the same positions as the published BG95 land pattern.
f=p.FootprintLoad(str(FP/'RF_GSM.pretty'),'Quectel_BG95')
for pad in f.Pads():
 n=int(pad.GetNumber())
 if 63<=n<=102: pos=pad.GetPosition();pads.append((n,p.ToMM(pos.x),p.ToMM(pos.y),1,1))
extra={103:(-5.95,-7.65),104:(-5.95,-5.95),105:(-5.95,5.95),106:(-5.95,7.65),107:(-4.25,7.65),108:(4.25,7.65),109:(5.95,7.65),110:(5.95,5.95),111:(5.95,-5.95),112:(5.95,-7.65),113:(4.25,-7.65),114:(-4.25,-7.65),115:(-4.25,-5.95),116:(-4.25,5.95),117:(4.25,5.95),118:(4.25,-5.95),119:(-.85,-2.55),120:(-.85,-.85),121:(-.85,.85),122:(-.85,2.55),123:(.85,2.55),124:(.85,.85),125:(.85,-.85),126:(.85,-2.55)}
pads += [(n,*xy,1,1) for n,xy in extra.items()]
assert sorted(n for n,*_ in pads)==list(range(1,127))
footprint('EG915U_LGA126',19.9,23.6,pads,note='Quectel standard AT V1.1 Fig 2/40; 3 mm assembly clearance required; draft land pattern review')
footprint('XIAO_2x7',17.8,21,[(n,x,-7.62+2.54*i,1.8,1.8) for i in range(7) for n,x in [(i+1,-7.62),(14-i,7.62)]],True)
# ST MFF2 package: orientation and manufacturing land dimensions are draft pending supplier package verification.
footprint('ST_MFF2_5x6_DRAFT',6,5,[(n,x,-1.905+1.27*i,1.0,.6) for i in range(4) for n,x in [(i+1,-2.75),(8-i,2.75)]],note='ST VFDFPN8 DB4082; DRAFT: confirm land dimensions with actual provisioned SKU; no copper under central exposed metal')
# RNM0015A application land geometry. Paired VIN and VOUT pads must be joined in layout.
pads=[(i+1,-1.15,-.75+.5*i,.6,.25) for i in range(4)]
pads += [(n,x,y,.25,.6) for n,x,y in [(5,-.725,1.4),(6,-.225,1.4),(7,.275,1.4),(8,.775,1.4),(12,.775,-1.4),(13,.275,-1.4),(14,-.225,-1.4),(15,-.725,-1.4)]]
pads += [(9,.775,.5,1.35,.25),(10,.6,0,1.7,.25),(11,.775,-.5,1.35,.25)]
footprint('TI_RNM0015A_DRAFT',3.4,3.4,pads,note='TPS63070 RNM0015A; placement land geometry; paste/mask bridges and thermal layout require review')

custom={}
def ic(name, defs):
 # Pin definitions: number, name, electrical type. All actual package pins included.
 h=max(10,math.ceil(len(defs)/2)*2.54/2+2.54)
 s=['symbol','RehberV03:'+name,['pin_names',['offset','.5']],['in_bom','yes'],['on_board','yes'],
 ['property','Reference','U',['at','0',str(h+5),'0'],['effects',['font',['size','1','1']]]],
 ['property','Value',name,['at','0',str(h+2),'0'],['effects',['font',['size','1','1']]]],
 ['symbol',name+'_0_1',['rectangle',['start','-19.05',str(h)],['end','19.05',str(-h)],['stroke',['width','.254'],['type','default']],['fill',['type','background']]]]]
 pins=['symbol',name+'_1_1'];half=math.ceil(len(defs)/2)
 for idx,(n,label,kind) in enumerate(defs):
  side=idx//half;row=idx%half;y=(half-1)*1.27-row*2.54
  pins.append(['pin',kind,'line',['at',str(-24.13 if side==0 else 24.13),str(y),str(0 if side==0 else 180)],['length','5.08'],['name',label,['effects',['font',['size','1','1']]]],['number',str(n),['effects',['font',['size','1','1']]]]])
 s.append(pins);custom['RehberV03:'+name]=s;return 'RehberV03:'+name

def pins(spec):return [(str(n),name,kind) for n,name,kind in spec]
xnames=['D0','D1','D2','D3','D4_SDA','D5_SCL','D6_TX','D7_RX','D8','D9','D10','3V3','GND','5V']
xiao=ic('XIAO',[(str(i+1),name,'power_out' if i==11 else 'power_in' if i>=12 else 'bidirectional') for i,name in enumerate(xnames)])
modem_names={20:('STATUS','output'),15:('PWRKEY','input'),17:('RESET_N','input'),29:('VDD_EXT','power_out'),32:('VBAT_BB','power_in'),33:('VBAT_BB','passive'),52:('VBAT_RF','power_in'),53:('VBAT_RF','passive'),34:('MAIN_RXD','input'),35:('MAIN_TXD','output'),36:('MAIN_CTS','output'),37:('MAIN_RTS','input'),43:('USIM1_VDD','power_out'),44:('USIM1_RST','output'),45:('USIM1_DATA','bidirectional'),46:('USIM1_CLK','output'),47:('USIM1_GND','power_in'),60:('ANT_MAIN','bidirectional'),8:('USB_VBUS','input'),9:('USB_DP','bidirectional'),10:('USB_DM','bidirectional'),22:('DBG_RXD','input'),23:('DBG_TXD','output'),75:('USB_BOOT','input')}
grounds=[3,31,48,50,54,55,58,59,61,62,*range(67,75),*range(79,83),89,90,91,100,101,102]
for n in grounds:modem_names[n]=('GND','power_in' if n==3 else 'passive')
modem=ic('EG915U_EU_AT',[(str(n),*modem_names.get(n,('UNUSED_'+str(n),'passive'))) for n in range(1,127)])
esim=ic('ST4SIM_200M',pins([(1,'GND','power_in'),(2,'SWIO','input'),(3,'IO','bidirectional'),(4,'NC','no_connect'),(5,'NC','no_connect'),(6,'CLK','input'),(7,'RESET','input'),(8,'VCC','power_in')]))
buck=ic('TPS63070RNM',pins([(1,'PS_SYNC','input'),(2,'PG','open_collector'),(3,'VAUX','passive'),(4,'GND','power_in'),(5,'FB','input'),(6,'FB2','passive'),(7,'VOUT','power_out'),(8,'VOUT','passive'),(9,'L2','passive'),(10,'PGND','passive'),(11,'L1','passive'),(12,'VIN','power_in'),(13,'VIN','passive'),(14,'EN','input'),(15,'VSEL','input')]))
switch=ic('TPS22919DCK',pins([(1,'IN','power_in'),(2,'GND','power_in'),(3,'ON','input'),(4,'NC','no_connect'),(5,'QOD','passive'),(6,'OUT','power_out')]))
level=ic('TXU0202DCU',pins([(1,'B2','input'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'A2Y','output'),(5,'A1','input'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'B1Y','output')]))
bus=ic('TCA9517DGK',pins([(1,'VCCA','power_in'),(2,'SCLA','bidirectional'),(3,'SDAA','bidirectional'),(4,'GND','power_in'),(5,'EN','input'),(6,'SDAB','bidirectional'),(7,'SCLB','bidirectional'),(8,'VCCB','power_in')]))
gauge=ic('MAX17048G',pins([(1,'CTG','passive'),(2,'CELL','passive'),(3,'VDD','power_in'),(4,'GND','power_in'),(5,'ALRT','open_collector'),(6,'QSTRT','input'),(7,'SCL','input'),(8,'SDA','bidirectional'),(9,'EP','passive')]))
B=p.BOARD();B.SetCopperLayerCount(4);B.GetDesignSettings().SetBoardThickness(p.FromMM(1.2));nets={};parts=[]
def net(n):
 if n not in nets:nets[n]=p.NETINFO_ITEM(B,n);B.Add(nets[n])
 return nets[n]
counts={};R='Resistor_SMD:R_0603_1608Metric';C='Capacitor_SMD:C_0603_1608Metric';C10='Capacitor_SMD:C_0805_2012Metric';Q='Package_TO_SOT_SMD:SOT-23'

def add(ref,value,lib,fp,connections,xy,group,rotate=0):
 pinsmap={str(k):v for k,v in connections.items()}
 flib,fn=fp.split(':');src=LOCAL if flib=='RehberV03' else FP/(flib+'.pretty')
 foot=p.FootprintLoad(str(src),fn);assert foot,fp
 foot.SetReference(ref);foot.SetValue(value);foot.SetPosition(p.VECTOR2I(p.FromMM(100+xy[0]),p.FromMM(100+xy[1])));foot.SetOrientationDegrees(rotate)
 foot.SetPath(p.KIID_PATH('/'+uid('root')+'/'+uid('sheet-'+group)+'/'+uid(ref)))
 for pad in foot.Pads():
  n=pinsmap.get(pad.GetNumber())
  if n:pad.SetNet(net(n))
 foot.Reference().SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));foot.Reference().SetTextThickness(p.FromMM(.1));foot.Reference().SetVisible(False);foot.Value().SetVisible(False);B.Add(foot)
 parts.append(dict(ref=ref,value=value,lib=lib,footprint=fp,pins=pinsmap,xy=xy,group=group,rotation=rotate))
 return foot

def passive(kind,value,n1,n2,xy,group,fp=None):
 counts[kind]=counts.get(kind,0)+1;ref=kind+str(counts[kind])
 return add(ref,value,'Device:'+kind,fp or (R if kind=='R' else C),{1:n1,2:n2},xy,group,90)

def cap(value,netname,xy,group,fp=C):return passive('C',value,netname,'GND',xy,group,fp)
def res(value,a,b,xy,group):return passive('R',value,a,b,xy,group)
# MCU modules use ONLY header 5V via blocking diodes. Both underside BAT pads are unconnected.
add('U1','XIAO nRF52840 non-Sense',xiao,'RehberV03:XIAO_2x7',{1:'MOTOR_L',2:'MOTOR_R',3:'BUTTON_READ',4:'USB_SENSE',5:'HOST_SDA',6:'HOST_SCL',7:'GPS_RX',8:'GPS_TX',9:'BUTTON_STOP',10:'CAM_EN',11:'GPS_EN',12:'HOST_3V3',13:'GND',14:'NRF_5V'},(16,13),'control')
add('U2','XIAO ESP32-S3 Sense OV3660',xiao,'RehberV03:XIAO_2x7',{1:'LTE_EN',2:'KEY_DRIVE',3:'MODEM_ON',4:'AMP_ENABLE',5:'CAM_SDA',6:'CAM_SCL',7:'CAM_TX',8:'CAM_RX',9:'I2S_BCLK',10:'I2S_LRCLK',11:'I2S_DATA',12:'CAM_3V3',13:'GND',14:'ESP_5V'},(52,13),'control')
add('D1','SS14 MCU reverse block','Device:D_Schottky','Diode_SMD:D_SMA',{1:'NRF_5V',2:'SYS_5V'},(29,12),'power')
add('D2','SS14 MCU reverse block','Device:D_Schottky','Diode_SMD:D_SMA',{1:'ESP_5V',2:'CAM_5V'},(38,12),'power')
add('U3','EG915U-EU AT firmware',modem,'RehberV03:EG915U_LGA126',{**{n:'GND' for n in grounds},15:'MODEM_KEY',17:'MODEM_RESET',20:'MODEM_STATUS',29:'MODEM_1V8',32:'LTE_3V8',33:'LTE_3V8',52:'LTE_3V8',53:'LTE_3V8',34:'MODEM_RX',35:'MODEM_TX',43:'SIM_VCC',44:'SIM_RST_RAW',45:'SIM_IO_RAW',46:'SIM_CLK_RAW',47:'GND',60:'ANT_RAW',8:'MODEM_USB5V',9:'MODEM_DP',10:'MODEM_DM',22:'MODEM_DBG_RX',23:'MODEM_DBG_TX',75:'MODEM_BOOT'},(49,46),'radio')
add('U4','ST4SIM-200M provisioned MFF2',esim,'RehberV03:ST_MFF2_5x6_DRAFT',{1:'GND',3:'SIM_IO',6:'SIM_CLK',7:'SIM_RST',8:'SIM_VCC'},(65,41),'radio')
for i,(a,b) in enumerate([('SIM_RST_RAW','SIM_RST'),('SIM_CLK_RAW','SIM_CLK'),('SIM_IO_RAW','SIM_IO')]):res('22R',a,b,(65,47+i*2.5),'radio')
res('20k 1%', 'SIM_IO','SIM_VCC',(65,35),'radio');cap('100nF','SIM_VCC',(65,30),'radio');cap('1uF','SIM_VCC',(65,32.5),'radio')
add('U5','TXU0202DCUR',level,'Package_SO:VSSOP-8_2.3x2mm_P0.5mm',{1:'MODEM_TX',2:'GND',3:'CAM_3V3',4:'CAM_RX',5:'CAM_TX',6:'CAM_3V3',7:'MODEM_1V8',8:'MODEM_RX'},(33,37),'radio')
add('U14','TXU0202DCUR status isolation',level,'Package_SO:VSSOP-8_2.3x2mm_P0.5mm',{1:'MODEM_STATUS',2:'GND',3:'CAM_3V3',4:'MODEM_ON',5:'GND',6:'CAM_3V3',7:'MODEM_1V8'},(33,48),'radio')
res('100k','MODEM_ON','GND',(29,52),'radio')
cap('100nF','CAM_3V3',(29,48),'radio');cap('100nF','MODEM_1V8',(29,50),'radio')
cap('100nF','CAM_3V3',(29,37),'radio');cap('100nF','MODEM_1V8',(33,32),'radio');cap('2.2uF','MODEM_1V8',(36,32),'radio')
add('Q1','2N7002 modem PWRKEY','Transistor_FET:2N7002',Q,{1:'KEY_GATE',2:'GND',3:'MODEM_KEY'},(31,44),'radio')
res('100R','KEY_DRIVE','KEY_GATE',(27,43),'radio');res('100k','KEY_GATE','GND',(27,46),'radio')
# 50 ohm feed and antenna match are intentionally not routed until layer stack and antenna are fixed.
res('0R RF series','ANT_RAW','ANT_LTE',(40,29),'radio')
add('J1','LTE antenna U.FL','Connector:Conn_Coaxial','Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',{1:'ANT_LTE',2:'GND'},(40,24),'radio')
# Test access uses 1.27 mm pads; USB is for service only, no application USB cable connected.
add('J2','Modem USB and boot service','Connector_Generic:Conn_01x06','Connector_PinHeader_1.27mm:PinHeader_1x06_P1.27mm_Vertical',{1:'GND',2:'MODEM_USB5V',3:'MODEM_DP',4:'MODEM_DM',5:'MODEM_BOOT',6:'MODEM_1V8'},(65,59),'radio')
add('J3','Debug / reset','Connector_Generic:Conn_01x04','Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical',{1:'GND',2:'MODEM_DBG_TX',3:'MODEM_DBG_RX',4:'MODEM_RESET'},(30,54),'radio')
# Bulk power must be placed close to VBAT pins before routing.
cap('220uF 6.3V low ESR','LTE_3V8',(45,63),'radio','Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B');cap('100nF','LTE_3V8',(52,63),'radio');cap('100pF C0G','LTE_3V8',(55,63),'radio');cap('33pF C0G','LTE_3V8',(58,63),'radio')
cap('100uF 6.3V low ESR','LTE_3V8',(33,64),'radio','Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B')
# I2C power isolation and battery gauge.
add('U6','TCA9517DGKR',bus,'Package_SO:VSSOP-8_3x3mm_P0.65mm',{1:'HOST_3V3',2:'HOST_SCL',3:'HOST_SDA',4:'GND',5:'CAM_EN',6:'CAM_SDA',7:'CAM_SCL',8:'CAM_3V3'},(23,30),'control')
for i,(n,v) in enumerate([('HOST_SDA','HOST_3V3'),('HOST_SCL','HOST_3V3'),('CAM_SDA','CAM_3V3'),('CAM_SCL','CAM_3V3')]):res('4.7k',n,v,(8+i*4,28),'control')
cap('100nF','HOST_3V3',(20,35),'control');cap('100nF','CAM_3V3',(24,35),'control')
add('U7','MAX17048G+T10',gauge,'Package_DFN_QFN:TDFN-8-1EP_2x2mm_P0.5mm_EP0.8x1.2mm',{1:'GND',2:'BAT',3:'BAT',4:'GND',6:'GND',7:'HOST_SCL',8:'HOST_SDA',9:'GND'},(6,35),'control');cap('100nF','BAT',(6,39),'control')
add('U8','MAX98357AETE+', 'Audio:MAX98357A','Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',{1:'I2S_DATA',2:'GND',3:'GND',4:'AMP_SD',7:'CAM_5V',8:'CAM_5V',9:'SPK_P',10:'SPK_N',11:'GND',14:'I2S_LRCLK',15:'GND',16:'I2S_BCLK',17:'GND'},(62,22),'control')
res('2k','AMP_ENABLE','AMP_SD',(66,24),'control');res('100k','AMP_SD','GND',(66,27),'control');cap('100nF','CAM_5V',(58,24),'control');cap('10uF 10V','CAM_5V',(55,24),'control',C10)
add('J4','8 ohm speaker floating output','Connector_Generic:Conn_01x02','Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',{1:'SPK_P',2:'SPK_N'},(67,17),'control')
# Charging input is a dedicated regulated 5 V adapter, not a computer USB port.
add('J5','5V adapter >=1A','Connector_Generic:Conn_01x02','Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',{1:'CHARGE_5V',2:'GND'},(4,70),'power')
add('J6','Protected 1S LiPo +10k NTC','Connector_Generic:Conn_01x03','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',{1:'BAT_RAW',2:'GND',3:'BAT_NTC'},(12,70),'power')
add('F1','3A fuse 0467003.NR','Device:Fuse','Fuse:Fuse_0603_1608Metric',{1:'BAT_RAW',2:'BAT'},(9,65),'power')
add('U9','BQ24074RGTR 250mA', 'Battery_Management:BQ24074RGT','Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm',{1:'BAT_NTC',2:'BAT',3:'BAT',4:'GND',5:'CHARGE_5V',6:'GND',8:'GND',10:'SYS_RAW',11:'SYS_RAW',12:'CHG_ILIM',13:'CHARGE_5V',14:None,15:'CHG_ITERM',16:'CHG_ISET',17:'GND'},(12,59),'power')
res('3.57k 1%','CHG_ISET','GND',(8,55),'power');res('3.09k 1%','CHG_ILIM','GND',(12,55),'power');res('1k 1%','CHG_ITERM','GND',(16,55),'power')
cap('4.7uF 10V','CHARGE_5V',(6,59),'power',C10);cap('4.7uF 10V','BAT',(12,64),'power',C10);cap('10uF 10V','SYS_RAW',(18,59),'power',C10)
# Main power switch controls boost EN only; charging and fuel gauge remain supplied.
add('SW1','JS102011SAQN ON','Switch:SW_SPDT','Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN',{1:'SYS_RAW',2:'SYSTEM_EN',3:'GND'},(4,49),'power')
res('100k','SYSTEM_EN','GND',(8,49),'power')

def supply(ref,rail,enable,x,y,top):
 prefix=ref+'_';add(ref,'TPS63070RNMR '+rail,buck,'RehberV03:TI_RNM0015A_DRAFT',{1:'SYS_RAW',2:None,3:prefix+'AUX',4:'GND',5:prefix+'FB',6:None,7:rail,8:rail,9:prefix+'L2',10:'GND',11:prefix+'L1',12:'SYS_RAW',13:'SYS_RAW',14:enable,15:'GND'},(x,y),'power')
 add('L'+ref[1:],'1.5uH XAL4020-152MEC','Device:L','Inductor_SMD:L_Coilcraft_XAL4020-XXX',{1:prefix+'L1',2:prefix+'L2'},(x+5,y),'power')
 res(top+' 1%',rail,prefix+'FB',(x-3,y+5),'power');res('100k 1%',prefix+'FB','GND',(x+1,y+5),'power');cap('100nF',prefix+'AUX',(x-4,y),'power')
 for i in range(2):cap('10uF 10V X7R','SYS_RAW',(x-3+i*4,y-5),'power',C10)
 for i in range(3):cap('22uF 10V X5R',rail,(x+8,y-5+i*4),'power',C10)
supply('U10','SYS_5V','SYSTEM_EN',22,69,'523k')
supply('U11','LTE_3V8','LTE_EN',48,72,'374k')
res('100k','LTE_EN','GND',(42,73),'power')
add('U12','TPS22919DCKR',switch,'Package_TO_SOT_SMD:SOT-363_SC-70-6',{1:'SYS_5V',2:'GND',3:'CAM_EN',5:'CAM_5V',6:'CAM_5V'},(35,20),'power');res('100k','CAM_EN','GND',(30,20),'power');cap('10uF 10V','CAM_5V',(35,25),'power',C10)
# Navigation circuits preserve firmware pin assignments and existing external GPS daughterboard.
add('U13','MCP1700T-3002E/TT','Regulator_Linear:MCP1700x-300xxTT',Q,{1:'GND',2:'VMOTOR',3:'BAT'},(13,42),'control');cap('1uF','BAT',(10,43),'control');cap('1uF','VMOTOR',(16,43),'control');cap('47uF 10V','VMOTOR',(16,47),'control','Capacitor_SMD:C_1210_3225Metric')
for k,x in [(2,8),(3,23)]:
 side='L' if k==2 else 'R';drain='DRAIN_'+side;gate='GATE_'+side
 add('Q'+str(k),'AO3400A','Transistor_FET:Q_NMOS_GSD',Q,{1:gate,2:'GND',3:drain},(x,51),'control')
 res('100R','MOTOR_'+side,gate,(x,46),'control');res('100k',gate,'GND',(x,54),'control')
 add('D'+str(k+1),'SS14 motor flyback','Device:D_Schottky','Diode_SMD:D_SMA',{1:'VMOTOR',2:drain},(x+4,51),'control')
 add('J'+str(k+5),'Motor '+side,'Connector_Generic:Conn_01x02','Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',{1:'VMOTOR',2:drain},(x+4,38),'control')
 cap('100nF', 'VMOTOR',(x+4,34),'control')
add('J9','GNSS to v0.2 J6','Connector_Generic:Conn_01x05','Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical',{1:'BAT',2:'GND',3:'GPS_EN',4:'GPS_TX',5:'GPS_RX'},(3,8),'control')
add('SW2','READ','Switch:SW_Push','Button_Switch_SMD:SW_SPST_TL3342',{1:'BUTTON_READ',2:'GND'},(33,4),'control')
add('SW3','STOP','Switch:SW_Push','Button_Switch_SMD:SW_SPST_TL3342',{1:'BUTTON_STOP',2:'GND'},(33,76),'control')
res('1M','CHARGE_5V','USB_SENSE',(24,59),'control');res('1M','USB_SENSE','GND',(24,62),'control');cap('10nF','USB_SENSE',(20,62),'control')
# Copper keepout at nRF antenna; external antenna cables need mechanical keepouts later.
z=p.ZONE(B);z.SetIsRuleArea(True);z.SetLayerSet(p.LSET.AllCuMask());z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(True);z.Outline().NewOutline()
for x,y in [(10,21),(22,21),(22,26.5),(10,26.5)]:z.Outline().Append(p.FromMM(100+x),p.FromMM(100+y))
B.Add(z)
for a,b in [((0,0),(70,0)),((70,0),(70,80)),((70,80),(0,80)),((0,80),(0,0))]:
 line=p.PCB_SHAPE();line.SetShape(p.SHAPE_T_SEGMENT);line.SetStart(p.VECTOR2I(p.FromMM(100+a[0]),p.FromMM(100+a[1])));line.SetEnd(p.VECTOR2I(p.FromMM(100+b[0]),p.FromMM(100+b[1])));line.SetLayer(p.Edge_Cuts);line.SetWidth(p.FromMM(.05));B.Add(line)
for value,x,y,size in [('REHBER v0.3 DRAFT',35,1.5,1),('UNROUTED - DO NOT FABRICATE',35,78.5,.9),('CAMERA',52,3,.8),('READ',33,8,.8),('STOP',33,72,.8)]:
 t=p.PCB_TEXT(B);t.SetText(value);t.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));t.SetLayer(p.B_SilkS if value.startswith(("REHBER", "UNROUTED")) else p.F_SilkS);t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetTextThickness(p.FromMM(.1));t.SetMirrored(t.GetLayer()==p.B_SilkS);B.Add(t)
# Resolve component collisions without pretending this is a routed or RF-validated layout.
footprints={f.GetReference():f for f in B.GetFootprints()}
def box(f):
 shapes=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==p.F_CrtYd]
 if not shapes:shapes=[v.GetBoundingBox() for v in f.Pads()]
 return (min(p.ToMM(v.GetX()) for v in shapes)-100,min(p.ToMM(v.GetY()) for v in shapes)-100,
         max(p.ToMM(v.GetX()+v.GetWidth()) for v in shapes)-100,max(p.ToMM(v.GetY()+v.GetHeight()) for v in shapes)-100)
def overlaps(a,b):return a[0]<b[2]+.15 and a[2]>b[0]-.15 and a[1]<b[3]+.15 and a[3]>b[1]-.15
occupied=[(10,21,22,26.5)]
fixed=['U1','U2','U3','SW2','SW3']
ordered=sorted(parts,key=lambda c:(0 if c['ref'] in fixed else 1, -(box(footprints[c['ref']])[2]-box(footprints[c['ref']])[0])*(box(footprints[c['ref']])[3]-box(footprints[c['ref']])[1])))
for c in ordered:
 f=footprints[c['ref']]; bx=box(f);x,y=c['xy'];off=(bx[0]-x,bx[1]-y,bx[2]-x,bx[3]-y)
 candidates=[(x,y)] if c['ref'] in fixed else sorted(((a/2,b/2) for a in range(3,138) for b in range(4,155)),key=lambda pt:(pt[0]-x)**2+(pt[1]-y)**2)
 for nx,ny in candidates:
  nb=(nx+off[0],ny+off[1],nx+off[2],ny+off[3])
  if c['ref'] not in fixed and (nb[0]<.5 or nb[1]<.5 or nb[2]>69.5 or nb[3]>78 or any(overlaps(nb,z) for z in occupied)):continue
  f.SetPosition(p.VECTOR2I(p.FromMM(100+nx),p.FromMM(100+ny)));c['xy']=[nx,ny]
  if c['ref']=='U3':nb=(nb[0]-2.5,nb[1]-2.5,nb[2]+2.5,nb[3]+2.5)
  occupied.append(nb);break
 else:raise RuntimeError('No placement '+c['ref'])
p.SaveBoard(str(OUT/'rehber-v03.kicad_pcb'),B)
# Multi-sheet native schematic with global net labels.
libs={c['lib']:copy.deepcopy(custom.get(c['lib']) or symbol(c['lib'])) for c in parts};libs['power:PWR_FLAG']=symbol('power:PWR_FLAG')
# MAX98357 exposed pad is required GND; assign a passive electrical type.
for libid, sym in libs.items():
 if libid.endswith('MAX98357A'):
  for unit in children(sym,'symbol'):
   for pin in children(unit,'pin'):
    if child(pin,'number')[1]=='17':pin[1]='passive'
rootuid=uid('root');fx='(effects (font (size 1 1)))';global_fx='(effects (font (size 1 1)) (justify left))'
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootuid}) (paper "A4") (lib_symbols)', '(title_block (title "REHBER v0.3 engineering draft") (rev "0.3-draft"))']
for idx,group in enumerate(['power','radio','control']):
 sheet=uid('sheet-'+group); y=40+45*idx
 root.append(f'(sheet (at 40 {y}) (size 80 30) (stroke (width .1524) (type default)) (fill (color 0 0 0 0)) (uuid {sheet}) (property "Sheetname" "{group}" (at 40 {y-1} 0) {fx}) (property "Sheetfile" "{group}.kicad_sch" (at 40 {y+31} 0) {fx}) (instances (project "rehber-v03" (path "/{rootuid}" (page "{idx+2}")))))')
 subset=[c for c in parts if c['group']==group]
 used={c['lib']:libs[c['lib']] for c in subset};used['power:PWR_FLAG']=libs['power:PWR_FLAG']
 sch=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("screen-"+group)}) (paper "A1") (title_block (title "REHBER v0.3 {group} - NOT FOR FABRICATION") (rev "0.3-draft"))', '(lib_symbols '+' '.join(emit(s) for s in used.values())+')']
 slot=0
 for c in subset:
  sym=libs[c['lib']];ref=c['ref']
  if ref=='U3':sx,sy=85.09,139.7
  else:
   col=slot%6;row=slot//6; sx=round((70+col*127)/1.27)*1.27;sy=round((55+row*63.5)/1.27)*1.27
   if group=='radio':sx=round((250+(slot%4)*140)/1.27)*1.27;sy=round((55+(slot//4)*63.5)/1.27)*1.27
   slot+=1
  c['sch']=[sx,sy]
  ps=[pin for u in children(sym,'symbol') for pin in children(u,'pin')]; top=max(float(child(pin,'at')[2]) for pin in ps)+8
  sch.append(f'(symbol (lib_id {q(c["lib"])}) (at {sx} {sy} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)})')
  for name,value,dy in [('Reference',ref,-top),('Value',c['value'],-top+3),('Footprint',c['footprint'],0)]:
   eff='(effects (font (size 1 1))'+(' (hide yes)' if name=='Footprint' else '')+')'
   sch.append(f'(property {q(name)} {q(value)} (at {sx} {sy+dy} 0) {eff})')
  sch.append(f'(instances (project "rehber-v03" (path "/{rootuid}/{sheet}" (reference {q(ref)}) (unit 1)))))')
  for pin in ps:
   n=child(pin,'number')[1]; a=child(pin,'at'); px=round(sx+float(a[1]),5);py=round(sy-float(a[2]),5);angle=int(a[3]);name=c['pins'].get(n)
   if name is None:sch.append(f'(no_connect (at {px} {py}) (uuid {uid(ref+n+"nc")}))');continue
   dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[angle];ex=round(px+dx,5);ey=round(py+dy,5)
   sch.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {uid(ref+n+"w")}))')
   sch.append(f'(global_label "{name}" (shape input) (at {ex} {ey} {180 if angle==0 else 0}) (effects (font (size 1 1)) (justify {"right" if angle==0 else "left"})) (uuid {uid(ref+n+"l")}))')
 if group=='power':
  for i,n in enumerate(['CHARGE_5V','GND','NRF_5V','ESP_5V']):
   x=round((50+100*i)/1.27)*1.27;y=529.59;ref='#FLG'+str(i)
   sch.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)}) (property "Reference" "{ref}" (at {x} {y-8} 0) {fx}) (property "Value" "PWR_FLAG" (at {x} {y-4} 0) {fx}) (instances (project "rehber-v03" (path "/{rootuid}/{sheet}" (reference "{ref}") (unit 1)))))')
   sch.append(f'(global_label "{n}" (shape input) (at {x} {y} 0) {global_fx} (uuid {uid(ref+"l")}))')
 sch.append('(embedded_fonts no))');(OUT/(group+'.kicad_sch')).write_text('\n'.join(sch))
root.append(f'(text "Placement and electrical draft. No Gerbers. 4-layer routing, RF, power and land-pattern review pending." (at 30 190 0) (effects (font (size 1 1)) (justify left)) (uuid {uid("warning")})) (embedded_fonts no))')
(OUT/'rehber-v03.kicad_sch').write_text('\n'.join(root))
(OUT/'rehber-v03.kicad_pro').write_text(json.dumps({'meta':{'filename':'rehber-v03.kicad_pro','version':3},'board':{'design_settings':{'meta':{'version':2},'rules':{'min_clearance':.15,'min_track_width':.15,'min_via_diameter':.5,'min_through_hole_diameter':.25,'min_copper_edge_clearance':.3}}},'net_settings':{'meta':{'version':4},'classes':[{'name':'Default','clearance':.15,'track_width':.2,'via_diameter':.5,'via_drill':.25}]}},indent=2))
(OUT/'design.json').write_text(json.dumps(parts,indent=2))
with (OUT/'bom.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Part','Footprint','Status']);
 for c in parts:w.writerow([c['ref'],c['value'],c['footprint'],'DRAFT - not procurement approval'])
 w.writerow(['BAT1','Protected 1S 1500mAh >=3A discharge; 10k NTC on cell; charge >=250mA','Off-board','Dimensions and vendor TBD'])
 w.writerow(['ANT1','LTE FPC antenna for B1/3/5/7/8/20/28 with U.FL','Off-board strap','RF match and on-body test pending'])
(OUT/'libraries').mkdir(exist_ok=True);bylib={}
for libid,sym in libs.items():
 lib,name=libid.split(':');sym=copy.deepcopy(sym);sym[1]=name;bylib.setdefault(lib,[]).append(emit(sym))
for lib,syms in bylib.items():(OUT/'libraries'/f'{lib}.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Local symbols"))' for lib in bylib)+')')
fplibs=set()
for c in parts:
 lib,name=c['footprint'].split(':');fplibs.add(lib)
 if lib=='RehberV03':continue
 dest=OUT/'footprints'/(lib+'.pretty');dest.mkdir(parents=True,exist_ok=True);shutil.copy(FP/(lib+'.pretty')/(name+'.kicad_mod'),dest)
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/'+('RehberV03.pretty' if lib=='RehberV03' else 'footprints/'+lib+'.pretty')+'") (options "") (descr "Local footprint"))' for lib in sorted(fplibs))+')')
print(f'v0.3 DRAFT: {len(parts)} components, {len(nets)} nets, 4 layers, 70x80mm, UNROUTED')

# Package lead gaps require 0.15 mm; retain all unrouted-connection errors.
(OUT/"rehber-v03.kicad_dru").write_text('(version 1)\n(rule "Prototype 0.15 mm clearance" (constraint clearance (min 0.15mm)))\n')
