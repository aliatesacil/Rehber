#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Import combined real netlist into KiCad. Staged parts are NOT a fit proof."""
from pathlib import Path
import json,sys,xml.etree.ElementTree as ET
import pcbnew
from kicad_sheet_writer import ident
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/electrical'
xml=ET.parse(OUT/'reports/electrical.net.xml').getroot()
board=pcbnew.BOARD();board.SetCopperLayerCount(6);board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(.6))
pt=lambda x,y:pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
poly=[(23,2),(43,2),(45,4),(45,37),(43,39),(4,39),(2,37),(2,31),(23,31)]
for a,b in zip(poly,poly[1:]+poly[:1]):
 e=pcbnew.PCB_SHAPE(board);e.SetShape(pcbnew.SHAPE_T_SEGMENT);e.SetLayer(pcbnew.Edge_Cuts);e.SetWidth(pcbnew.FromMM(.05));e.SetStart(pt(100+a[0],100+a[1]));e.SetEnd(pt(100+b[0],100+b[1]));board.Add(e)
netmap={};nodes={}
for net in xml.findall('./nets/net'):
 name=net.attrib['name'];item=pcbnew.NETINFO_ITEM(board,name);board.Add(item);netmap[name]=item
 for n in net.findall('node'):nodes[(n.attrib['ref'],n.attrib['pin'])]=name
parts=json.loads((OUT/'design.json').read_text());missing=[];placed=[]
components={c.attrib['ref']:c for c in xml.findall('./components/comp')}
# Explicit reviewed candidates; other parts remain staged outside the outline.
inside=json.loads((OUT/'placement.json').read_text())['placements']
for i,p in enumerate(parts):
 if not p['footprint']:missing.append(p['ref']);continue
 lib,name=p['footprint'].split(':');libpath=OUT/('RehberMCU.pretty' if lib=='RehberMCU' else 'footprints/'+lib+'.pretty')
 f=pcbnew.FootprintLoad(str(libpath),name);assert f,p['ref'];f.SetReference(p['ref']);f.SetValue(p['value'])
 f.SetFPID(pcbnew.LIB_ID(lib,name))
 c=components[p['ref']];sp=c.find('sheetpath').attrib['tstamps'];stamp=c.findtext('tstamps')
 f.SetPath(pcbnew.KIID_PATH('/'+ident('root')+sp+stamp))
 board.Add(f)
 x,y,side,angle=inside.get(p['ref'],(160+(i%10)*10,100+(i//10)*10,'F',0))
 if p['ref']=='LS401': x,y=270,240
 if p['ref']=='J701': x,y=290,340
 f.SetPosition(pt(x,y))
 if side=='B':f.Flip(f.GetPosition(),False)
 f.SetOrientationDegrees(angle)
 if p.get('dnp'):f.SetAttributes(f.GetAttributes() | pcbnew.FP_DNP)
 if p.get('exclude_from_bom'):f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
 for pad in f.Pads():
  key=(p['ref'],pad.GetNumber())
  if key in nodes:pad.SetNet(netmap[nodes[key]])
 f.Reference().SetTextSize(pt(1,1));f.Value().SetVisible(False)
 if p['ref'] in inside:
  f.Reference().SetVisible(False)  # crowded draft labels are in the placement view
 if p['ref'] in ('U202','U501','Q501','Q502','Q601','Q602'):f.Reference().SetPosition(pt(x,y-3.3))
 if p['ref']=='U604':
  f.Reference().SetPosition(pt(127.5,134));f.Reference().SetTextAngle(pcbnew.EDA_ANGLE(0,pcbnew.DEGREES_T))
 placed.append(p['ref'])
for t,x,y in [('Shared electrical draft / v11 body 47 x 41 x 9.85 mm / PCB 43 x 37 mm',100,94),
 ('PARTIAL ROUTES / DRAFT: most parts STAGED OUTSIDE outline',155,90),
 ('Camera/LTE drafts; antennas and full assembly unqualified',155,94)]:
 text=pcbnew.PCB_TEXT(board);text.SetText(t);text.SetPosition(pt(x,y));text.SetTextSize(pt(1,1));text.SetLayer(pcbnew.Dwgs_User);board.Add(text)
# Short local B.Cu routes. The remaining circuit and RF/thermal qualification
# are unfinished; local connections do not establish a working product.
fps={f.GetReference():f for f in board.GetFootprints()}
def endpoint(ref,pin):
 pad=next(p for p in fps[ref].Pads() if p.GetNumber()==str(pin))
 return (pcbnew.ToMM(pad.GetPosition().x),pcbnew.ToMM(pad.GetPosition().y)),pad.GetNetname()
def route(a,b,waypoints=(),width=.15,layer=pcbnew.B_Cu):
 start,net=endpoint(*a);end,other=endpoint(*b);assert net==other,(a,b,net,other)
 points=[start,*waypoints,end]
 for u,v in zip(points,points[1:]):
  if u==v:continue
  track=pcbnew.PCB_TRACK(board);track.SetStart(pt(*u));track.SetEnd(pt(*v))
  track.SetWidth(pcbnew.FromMM(width));track.SetLayer(layer);track.SetNet(netmap[net]);board.Add(track)
route(('R19',2),('R20',1),[(132.1,122.61),(132.1,123.3)],width=.15,layer=pcbnew.F_Cu)
route(('C23',1),('R20',1),[(131,124.3),(131.7,124.1)],width=.15,layer=pcbnew.F_Cu)
route(('U201',54),('L202',1),[(131.3,108.6),(131.7,108.2)])
route(('L202',2),('Y201',1),[(131.7,106.2),(131.6,106.1)])
route(('Y201',1),('C212',1))
route(('U201',53),('Y201',3),[(130.9,108.0),(129.7,106.8),(127.7,106.8),(127.7,103.85)])
route(('Y201',3),('C213',1))
route(('U201',20),('C202',1),width=.2)
route(('U201',46),('C203',1),[(128.1,109.0)],width=.2)
route(('U201',55),('U201',56),width=.2)
route(('U201',56),('C204',1),[(132.1,109.1),(132.5,108.7),(133.0,108.7)],width=.2)
route(('C204',1),('C205',1),[(133.0,108.7),(134.0,108.7)],width=.2)
route(('U201',29),('C208',1),width=.2)
route(('C208',1),('C209',1),[(125.0,115.6),(125.0,117.0)],width=.2)
route(('U201',2),('U201',3),width=.2)
route(('U201',3),('C207',1),[(133.5,111.2),(133.7,111.0)],width=.2)
# Local supervisor, RC enable, boot pull-up and RF-supply filter connections.
route(('U201',4),('R201',2),[(134.8,111.6),(135.3,112.1),(135.3,113.5)])
route(('R201',2),('C211',1))
# Boot pullup now uses In1.Cu to release the I2C breakout corridor.
route(('U202',5),('U202',6),width=.254,layer=pcbnew.F_Cu)
route(('U202',6),('C210',1),width=.254,layer=pcbnew.F_Cu)
route(('U202',3),('R202',2),[(125.6625,125.0),(125.31,125.3525)],layer=pcbnew.F_Cu)
route(('C207',1),('L201',2),[(134.02,109.8),(137.485,109.8)],width=.508)
route(('L201',2),('C206',1),[(137.8,111.015),(137.8,112.3),(136.5,113.6),(135.9,113.6)],width=.508)
route(('C202',1),('C201',1),[(131.7,117.62),(132.48,118.4)],width=.635)
# TPS62840 local switching loop, with separate VOS sense pickup at C20.
route(('U4',7),('L3',1),width=.254)
route(('L3',2),('C20',1),width=.635)
route(('C20',1),('C21',1),[(135.275,123.105)],width=.635)
route(('U4',8),('C20',1),[(139.7,121.25),(139.1,120.65),(139.1,120.05),(135.275,120.05)],width=.15)
route(('U4',5),('R14',1),[(139.5,122.75),(139.01,123.24)],width=.15)
route(('U4',2),('C19',1),[(142.1,121.75),(142.33,121.98)],width=.254)
route(('U4',4),('C19',1),[(142.7,122.75),(142.7,121.98)],width=.2)
# BQ25628 local capacitors and default charge-disable bias. Bootstrap C1 is
# opposite the IC; SW uses a paired-via inner route per TI layout guidance.
route(('U1',2),('C2',1),[(121.607,132.55),(121.22,132.163)],width=.2)
route(('U1',18),('C3',1),[(120.1,134.175),(120.1,133.7),(119.5,132.81)],width=.2)
route(('U1',17),('C25',1),width=.2)
route(('C25',1),('C4',1),width=.4)
route(('U1',15),('C25',2),[(119.7,135.375)],width=.2)
route(('C25',2),('C4',2),[(119.7,136.4),(116.925,136.4)],width=.4)
route(('U1',8),('C7',1),[(124,134.975)],width=.2)
route(('U1',4),('R1',1),[(122.49,133.0)],width=.15)
# CE now leaves west to free the two I2C breakouts below U1.
# Local NTC divider; pack thermistor/connector route is still unfinished.
route(('U1',5),('R2',1),[(123.75,133.775),(124.24,133.285)],width=.15)
route(('U1',6),('R2',2),[(124.55,134.175),(125.26,133.465)],width=.15)
route(('R2',2),('R3',1),width=.15)
# R3 has a dedicated local ground via, rather than sharing the C7 return trace.

# Expander bypass and address/ground returns. Peripheral branches remain open.
route(('U101',21),('C101',1),[(133.45,125.3),(133.92,124.83)],width=.2)
route(('U101',23),('C101',2),[(134.45,125.15)],width=.2)
route(('R15',2),('R16',2),width=.2)
# Charge control: the R5 assembly link stays DNP until pack qualification.
route(('Q1',3),('R5',1),[(106.0625,136.2),(107,137.15),(108.4,137.15)],width=.15)
route(('R6',2),('Q1',1),[(105.51,133.0)],width=.15)
route(('Q1',1),('R7',1),[(109.36,133.85)],width=.15)
route(('R6',1),('R206',1),[(104.49,131.65),(107.49,131.65)],width=.15)

# TPS63811 source and bulk copper connected; physical regulation/load transients unqualified.
route(('U2','A2'),('U2','A3'),width=.2)
route(('U2','A3'),('C8',1),[(138.1,118.0),(138.375,118.5)],width=.2)
route(('U2','B2'),('U2','B3'),width=.2)
route(('U2','D2'),('U2','D3'),width=.2)
route(('U2','E2'),('U2','E3'),width=.2)
route(('U2','E3'),('C12',1),[(138.15,115.95),(138.15,115.12)],width=.2)
route(('U2','C1'),('U2','C2'),width=.2)
route(('U2','C2'),('U2','C3'),width=.2)
route(('U2','B1'),('U2','C1'),width=.2)

# TPS22992 local bypass, slew, discharge and default-disable network.
route(('U3',1),('C13',1),width=.2)
route(('U3',2),('C13',1),[(127.1,122.3)],width=.2)
route(('U3',3),('R13',1),[(127.3,120.9)],width=.15)
route(('U3',5),('R11',1),[(128.7,120.8),(130.49,120.8)],width=.15)
route(('U3',7),('C14',1),[(129.7,123.1)],width=.15)
route(('U3',8),('R12',1),width=.15)
# Named layer changes retain their intended nets; fill/reload is audited below.
net_vias={
 'ADC_LTE_MCU':('ADC_LTE',(134.22,112.08)),
 'ADC_LTE_FILTER':('ADC_LTE',(136.25,124.25)),
 'LTE_OUT_A':('LTE_3V8',(131.2,120.8)),
 'LTE_MODEM_A':('LTE_3V8',(124.8,113.65)), 'LTE_MODEM_B':('LTE_3V8',(124.8,114.35)),
 'LTE_BULK':('LTE_3V8',(128.0,119.95)),
 'LS_EN_MCU':('LTE_CONNECT',(129.6,108.8)), 'LS_EN_R':('LTE_CONNECT',(126.8,123.4)),
 'LS_PG_MCU':('LTE_PG',(124.3,108.15)), 'LS_PG_R':('LTE_PG',(126.6,119.5)),
 'LS_PRE':('PRE_3V8',(126.8,121.75)), 'LS_PG_VDD':('MCU_3V3',(125.4,120.15)),
 'BB_OUT_B':('PRE_3V8',(138,114.2)), 'BB_OUT_F':('PRE_3V8',(142.4,124.3)),
 'BB_SYS_A':('SYS',(139.65,118.25)), 'BB_SYS_B':('SYS',(140.3,118.25)),
 'EN_BB_MCU':('BB_EN',(128.9,107.8)),
 'EN_CONV':('BB_EN',(136.95,118.25)), 'EN_R10':('BB_EN',(133.2,119.95)), 'SCL_CONV':('PWR_SCL',(135.6,118.45)),
 'RST_MCU':('IOX_RESET_N',(124.85,112.8)), 'RST_IOX':('IOX_RESET_N',(135.5,125.65)), 'RST_R':('IOX_RESET_N',(136.5,132.9)),
 'BOOT_MCU':('MCU_BOOT_N',(133.57,112.08)), 'BOOT_R':('MCU_BOOT_N',(134.5,118.3)),
 'SDA_MCU':('PWR_SDA',(134.3,116.15)), 'SCL_MCU':('PWR_SCL',(133.5,116.1)),
 'CE_U1':('CHG_CE_N',(119,137.4)), 'SCL_CHG':('PWR_SCL',(121.5,137.05)), 'SDA_CHG':('PWR_SDA',(122.55,137.0)),
 'IOX_VDD':('MCU_3V3',(133.75,124.6)), 'IOX_BULK':('MCU_3V3',(136.9,126.8)),
 'BUS_PULLUP':('MCU_3V3',(132.4,130.85)),
 'SCL_IOX':('PWR_SCL',(131.9,125.1)), 'SDA_IOX':('PWR_SDA',(132.7,124.5)),
 'SCL_R':('PWR_SCL',(132.4,131.75)), 'SDA_R':('PWR_SDA',(134.2,132.65)),
 'CE_R5':('CHG_CE_N',(110.6,138)), 'CE_R4':('CHG_CE_N',(123.35,137.45)),
 'ALLOW_MCU':('CHARGE_ALLOW',(130.1,108.0)), 'ALLOW_GATE':('CHARGE_ALLOW',(104,132.8)),
 'EN_MCU':('MCU_EN',(135.15,114.18)), 'EN_SUP':('MCU_EN',(124.8,122.45)),
 'VDD_BULK':('MCU_3V3',(133.2,119.2)), 'VDD_SUP':('MCU_3V3',(129.5,121.6)),
 'VDD_MR':('MCU_3V3',(123.85,125.3)), 'VDD_EN':('MCU_3V3',(134.8,112.4)),
 'VDD_BOOT':('MCU_3V3',(136,116.15)), 'VDD_46':('MCU_3V3',(126.8,108.8)),
 'VDD_55_56':('MCU_3V3',(136.8,108.45)), 'VDD_RF':('MCU_3V3',(136.85,111.35)),
 'BUCK_OUT_A':('MCU_3V3',(135.75,123.4)), 'BUCK_OUT_B':('MCU_3V3',(136.35,123.4)),
 'BUCK_IN_A':('SYS',(143.8,126.2)), 'BUCK_IN_B':('SYS',(143.8,126.85)),
 'CHG_BTST':('CHG_BTST',(120.05,132.7)),
 'CHG_SW_A':('CHG_SW',(121.95,134.7)), 'CHG_SW_B':('CHG_SW',(121.95,135.2)),
 'L1_SW_A':('CHG_SW',(115.1,136.7)), 'L1_SW_B':('CHG_SW',(115.7,136.7)),
 'CHG_SYS_A':('SYS',(124.1,136.8)), 'CHG_SYS_B':('SYS',(124.7,136.8)),
 'L1_SYS_A':('SYS',(112.9,132.2)), 'L1_SYS_B':('SYS',(113.5,132.2)),
 'C6_SYS_A':('SYS',(128.2,138.0)), 'C6_SYS_B':('SYS',(128.8,138.0)),
 'CE_BIAS':('SYS',(120.5,138.0))}
def path(net,points,layer,width=.15):
 for a,b in zip(points,points[1:]):
  t=pcbnew.PCB_TRACK(board);t.SetStart(pt(*a));t.SetEnd(pt(*b));t.SetLayer(layer)
  t.SetWidth(pcbnew.FromMM(width));t.SetNet(netmap[net]);board.Add(t)
def pad_via(ref,pin,key,layer=pcbnew.B_Cu,width=.254,waypoints=()):
 start,net=endpoint(ref,pin);other,xy=net_vias[key];assert net==other
 path(net,[start,*waypoints,xy],layer,width)
path('GND',[(137.1,117),(136.8,117)],pcbnew.B_Cu,width=.15)
path('BB_LX1',[(137.9,117.4),(138.4,117.4)],pcbnew.B_Cu,width=.2)
path('BB_LX2',[(137.9,116.6),(138.4,116.6)],pcbnew.B_Cu,width=.2)
path('BB_LX1',[(138.4,117.4),(139.8,117.4),(140.8,116.4),(141.5,115.685)],pcbnew.B_Cu,width=.635)
path('BB_LX2',[(138.4,116.6),(139,116.6),(139,113.315),(141.5,113.315)],pcbnew.B_Cu,width=.635)
# Four local plated through-vias use0.4/0.2mm; NOT blind microvias.
# Candidate process only: resin fill/cap and drill/registration remain unapproved.
small_vias={(121.95,134.7),(121.95,135.2),(122.1,134.1),(121.525,134.1)}
for net,xy in net_vias.values():
 v=pcbnew.PCB_VIA(board);v.SetPosition(pt(*xy));v.SetWidth(pcbnew.F_Cu,pcbnew.FromMM(.4 if xy in small_vias else .5))
 v.SetDrill(pcbnew.FromMM(.2 if xy in small_vias else .3));v.SetViaType(pcbnew.VIATYPE_THROUGH)
 v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu);v.SetNet(netmap[net]);board.Add(v)
# MCU control/status routes; physical default-off and PG timing remain untested.
pad_via('U201',48,'LS_EN_MCU',width=.15,waypoints=[(128.9,109.0),(129.1,108.8)])
pad_via('R12',1,'LS_EN_R',width=.15)
path('LTE_CONNECT',[net_vias['LS_EN_MCU'][1],(129.6,117.9),(128.7,118.75),(128.7,123.4),net_vias['LS_EN_R'][1]],pcbnew.In1_Cu)
pad_via('U201',37,'LS_PG_MCU',width=.15,waypoints=[(125.55,112.4),(125.55,108.5),(125.15,108.15)])
pad_via('R13',1,'LS_PG_R',width=.15)
path('LTE_PG',[net_vias['LS_PG_MCU'][1],(124.3,118.9),(124.9,119.5),net_vias['LS_PG_R'][1]],pcbnew.In3_Cu)
path('LTE_3V8',[endpoint('U3',6)[0],(129.4,122.4)],pcbnew.B_Cu,.254)
path('LTE_3V8',[(129.4,122.4),(129.8,122.4),(130.0,122.2),(131.51,122.2),endpoint('R11',2)[0]],pcbnew.B_Cu,.635)
# Switched rail storage: bulk bodies remain candidates; biased capacitance unqualified.
route(('U601',40),('U601',41),width=.635,layer=pcbnew.F_Cu)
path('GND',[endpoint('U601',41)[0],(127,111.2),(127,112.1)],pcbnew.F_Cu,.635)
path('GND',[(127,111.2),(127,110.65)],pcbnew.F_Cu,.635)
route(('U601',42),('U601',43),width=.635,layer=pcbnew.F_Cu)
pad_via('U201',7,'ADC_LTE_MCU',width=.15,waypoints=[(133.3,112.8),(134.22,112.55)])
pad_via('R19',2,'ADC_LTE_FILTER',width=.15,layer=pcbnew.F_Cu,waypoints=[(132.1,122.61),(132.3,121.6),(134.61,121.6),(135.05,122.7),(135.05,123.9),(135.8,124.0)])
pad_via('R19',1,'LTE_OUT_A',layer=pcbnew.F_Cu,width=.15)
pad_via('U601',43,'LTE_MODEM_A',layer=pcbnew.F_Cu,width=.635)
path('LTE_3V8',[net_vias['LTE_MODEM_A'][1],net_vias['LTE_MODEM_B'][1]],pcbnew.F_Cu,.635)
pad_via('C18',1,'LTE_MODEM_A',width=.254,waypoints=[(124.3,113.3),(124.5,113.55)])
route(('C18',1),('C603',1),width=.254)
route(('C603',1),('C602',1),width=.254)
route(('C602',1),('C601',1),width=.254)
path('LTE_3V8',[(131.2,120.0),(131.2,116.3),(125.5,116.3),(125.5,114.1)],pcbnew.In2_Cu,2.0)
pad_via('R11',2,'LTE_OUT_A',width=.508)
path('LTE_3V8',[net_vias['LTE_OUT_A'][1],(132.2,119.85),(132.2,118.4),(128,118.4),net_vias['LTE_BULK'][1]],pcbnew.In3_Cu,.635)
pad_via('C17',1,'LTE_BULK',width=.635)
route(('C15',1),('C16',1),[(125.925,118.78)],width=.635)
route(('C15',1),('C17',1),[(125.925,118.78),(127.4,118.78),(127.925,119.305)],width=.635)
pad_via('C13',1,'LS_PRE',width=.508)
pad_via('R13',2,'LS_PG_VDD',width=.2)
path('PRE_3V8',[net_vias['LS_PRE'][1],(126.8,122.4),(130.45,122.4),(130.45,121.7),(134.5,121.7),(136.9,119.5),(138.3,118.1),(138.3,114.5),net_vias['BB_OUT_B'][1]],pcbnew.In2_Cu,.635)
path('MCU_3V3',[net_vias['LS_PG_VDD'][1],(126.2,120.7),(129.5,120.7),net_vias['VDD_SUP'][1]],pcbnew.In3_Cu,.254)
pad_via('C12',1,'BB_OUT_B',width=.2)
pad_via('C10',1,'BB_OUT_F',layer=pcbnew.F_Cu,width=.635)
path('PRE_3V8',[net_vias['BB_OUT_B'][1],(138.2,114.4)],pcbnew.In1_Cu,.2)
path('PRE_3V8',[(138.2,114.4),(138.2,122),(140.1,123.9),(142,123.9),net_vias['BB_OUT_F'][1]],pcbnew.In1_Cu,.635)
route(('C9',1),('C10',1),width=.635,layer=pcbnew.F_Cu)
route(('C10',1),('C11',1),width=.635,layer=pcbnew.F_Cu)
route(('C9',2),('C10',2),width=.635,layer=pcbnew.F_Cu)
route(('C10',2),('C11',2),width=.635,layer=pcbnew.F_Cu)
path('GND',[endpoint('C9',2)[0],(144.025,121.2),(143.2,120.3),(141.8,120.6)],pcbnew.F_Cu,.635)
pad_via('C8',1,'BB_SYS_A',width=.635,waypoints=[(139.3,118.25)])
path('SYS',[net_vias['BB_SYS_A'][1],net_vias['BB_SYS_B'][1]],pcbnew.B_Cu,.635)
path('SYS',[net_vias['BB_SYS_A'][1],net_vias['BB_SYS_B'][1],(143.85,118.25),(144.05,118.45),(144.05,125.95),net_vias['BUCK_IN_A'][1]],pcbnew.In1_Cu,.8)
pad_via('U2','E1','SDA_MCU',width=.15,waypoints=[(136.6,115.7),(136.3,115.55),(135.4,115.55)])
pad_via('U2','D1','SCL_CONV',width=.15,waypoints=[(136.55,116.6),(136.4,116.75),(136.4,117.75)])
path('PWR_SCL',[net_vias['SCL_CONV'][1],(135.0,117.85),(134.85,117.85),(134.85,115.5),(133.9,115.5),net_vias['SCL_MCU'][1]],pcbnew.In1_Cu)
pad_via('U2','A1','EN_CONV',width=.15)
pad_via('R10',1,'EN_R10',width=.15)
path('BB_EN',[net_vias['EN_CONV'][1],(136.3,118.9),(134.9,120.3),(134.0,120.3),net_vias['EN_R10'][1]],pcbnew.F_Cu)
pad_via('U201',47,'EN_BB_MCU',width=.15,waypoints=[(128.5,108.9),(128.5,108.35)])
pad_via('U201',36,'RST_MCU',width=.15)
pad_via('U101',24,'RST_IOX',width=.15)
pad_via('R111',1,'RST_R',width=.15)
path('IOX_RESET_N',[net_vias['RST_MCU'][1],(126,113.7),(126,129.8),(134.9,129.8),(135.5,129.2),net_vias['RST_IOX'][1]],pcbnew.In1_Cu)
path('IOX_RESET_N',[net_vias['RST_IOX'][1],(135.5,131.9),net_vias['RST_R'][1]],pcbnew.In2_Cu)
path('PWR_SDA',[net_vias['SDA_MCU'][1],(134,116.45),(134,120.8),(132.7,122.1),net_vias['SDA_IOX'][1]],pcbnew.In1_Cu)
path('PWR_SCL',[net_vias['SCL_MCU'][1],(133.5,117.7),(132.4,118.8),(132.4,120.8),(131.9,121.3),net_vias['SCL_IOX'][1]],pcbnew.In1_Cu)
pad_via('U201',5,'BOOT_MCU',width=.15,waypoints=[(133.4,112)])
pad_via('R203',2,'BOOT_R',width=.15)
path('MCU_BOOT_N',[net_vias['BOOT_MCU'][1],(133.6,110.0),(137.5,110.0),(137.5,119),(134.5,119),net_vias['BOOT_R'][1]],pcbnew.In1_Cu)
pad_via('U201',10,'SDA_MCU',width=.15,waypoints=[(133.2,114.05),(133.78,114.05),(133.78,114.98)])
pad_via('U201',11,'SCL_MCU',width=.15,waypoints=[(133.45,114.4),(133.45,115.9)])
pad_via('U1',14,'CE_U1',width=.15,waypoints=[(120.8,136.45),(120.8,137.3),(119,137.3)])
path('CHG_CE_N',[net_vias['CE_U1'][1],(119,137.3)],pcbnew.In2_Cu)
pad_via('U1',13,'SCL_CHG',width=.15)
pad_via('U1',12,'SDA_CHG',width=.15,waypoints=[(122.007,136.8)])
path('PWR_SCL',[net_vias['SCL_CHG'][1],(122.7,135.95),(123.35,135.3),(129.2,135.3),(132.4,132.1),net_vias['SCL_R'][1]],pcbnew.In3_Cu)
path('PWR_SDA',[net_vias['SDA_CHG'][1],(123.3,135.75),(129.45,135.75),(133.8,131.75),net_vias['SDA_R'][1]],pcbnew.In2_Cu)
pad_via('C101',1,'IOX_VDD',width=.2)
pad_via('C102',1,'IOX_BULK',width=.2)
pad_via('R15',2,'BUS_PULLUP',width=.2)
path('MCU_3V3',[net_vias['IOX_VDD'][1],(134.55,124.6),net_vias['BUCK_OUT_A'][1]],pcbnew.In3_Cu,.254)
path('MCU_3V3',[net_vias['BUCK_OUT_B'][1],(136.9,123.95),net_vias['IOX_BULK'][1]],pcbnew.In3_Cu,.254)
path('MCU_3V3',[net_vias['IOX_VDD'][1],(131.1,127.25),(131.1,130),net_vias['BUS_PULLUP'][1]],pcbnew.In3_Cu,.254)
pad_via('U101',19,'SCL_IOX',width=.15,waypoints=[(132.45,125.65)])
pad_via('U101',20,'SDA_IOX',width=.15,waypoints=[(132.95,125.2),(132.7,124.95)])
pad_via('R15',1,'SCL_R',width=.15)
pad_via('R16',1,'SDA_R',width=.15)
path('PWR_SCL',[net_vias['SCL_IOX'][1],(130.3,125.1),(130.3,131.9),(131.05,132.65),net_vias['SCL_R'][1]],pcbnew.In2_Cu)
path('PWR_SDA',[net_vias['SDA_IOX'][1],(129.9,124.5),(129.9,132.2),(130.95,133.25),(134.2,133.25),net_vias['SDA_R'][1]],pcbnew.In2_Cu)
pad_via('R5',2,'CE_R5',width=.15)
pad_via('R4',2,'CE_R4',width=.15)
path('CHG_CE_N',[net_vias['CE_R5'][1],(111.3,137.3),(121,137.3),(121.6,137.9),(122.9,137.9),net_vias['CE_R4'][1]],pcbnew.In2_Cu)
pad_via('U201',51,'ALLOW_MCU',width=.15)
pad_via('R6',1,'ALLOW_GATE',width=.15,waypoints=[(104,132.49)])
pad_via('C211',1,'EN_MCU',width=.15)
pad_via('U202',1,'EN_SUP',pcbnew.F_Cu,width=.15)
pad_via('C201',1,'VDD_BULK',width=.635)
pad_via('C210',1,'VDD_SUP',pcbnew.F_Cu)
pad_via('R202',1,'VDD_MR',pcbnew.F_Cu)
pad_via('R201',1,'VDD_EN')
pad_via('R203',1,'VDD_BOOT')
pad_via('C203',1,'VDD_46')
pad_via('C205',1,'VDD_55_56')
# 25mil main branch, 10mil local branches after fine-pitch pin breakouts.
path('MCU_3V3',[(138.9,108.45),(138.9,121.6),(129.5,121.6)],pcbnew.In3_Cu,.635)
for key in ['VDD_BULK','VDD_BOOT','VDD_55_56','VDD_RF']:
 xy=net_vias[key][1];path('MCU_3V3',[xy,(138.9,xy[1])],pcbnew.In3_Cu,.635)
path('MCU_3V3',[net_vias['VDD_SUP'][1],(129.5,125.3),net_vias['VDD_MR'][1]],pcbnew.In3_Cu,.635)
path('MCU_3V3',[net_vias['VDD_46'][1],(127.6,108.8),(127.6,106.9),(132.0,106.9),(133.9,108.8),(138.9,108.8)],pcbnew.In3_Cu,.635)
path('MCU_3V3',[net_vias['VDD_EN'][1],(135.2,112.9)],pcbnew.In3_Cu,.254)
path('MCU_3V3',[(135.2,112.9),(138.9,112.9)],pcbnew.In3_Cu,.635)
# L201 input joins the same rail through the existing VDD55/56 branch.
pad_via('L201',1,'VDD_RF')
pad_via('C21',1,'BUCK_OUT_A',width=.635)
path('MCU_3V3',[net_vias['BUCK_OUT_A'][1],net_vias['BUCK_OUT_B'][1]],pcbnew.B_Cu,.635)
path('MCU_3V3',[net_vias['BUCK_OUT_A'][1],net_vias['BUCK_OUT_B'][1]],pcbnew.In3_Cu,.635)
path('MCU_3V3',[net_vias['BUCK_OUT_B'][1],(138.15,121.6),(138.9,121.6)],pcbnew.In3_Cu,.635)
pad_via('C19',1,'BUCK_IN_A',width=.635,waypoints=[(143.8,122.58)])
path('SYS',[net_vias['BUCK_IN_A'][1],net_vias['BUCK_IN_B'][1]],pcbnew.B_Cu,.635)
path('SYS',[net_vias['BUCK_IN_A'][1],net_vias['BUCK_IN_B'][1]],pcbnew.In1_Cu,.635)
# Charger power links are candidate geometry, not a current/thermal rating.
pad_via('U1',1,'CHG_BTST',width=.15,waypoints=[(121.15,132.9),(120.45,132.9)])
pad_via('C1',1,'CHG_BTST',pcbnew.F_Cu,width=.15,waypoints=[(120.05,133.38)])
pad_via('U1',16,'CHG_SW_B',width=.2,waypoints=[(121.7,134.975)])
path('CHG_SW',[net_vias['CHG_SW_A'][1],net_vias['CHG_SW_B'][1]],pcbnew.B_Cu,.2)
pad_via('C1',2,'CHG_SW_A',pcbnew.F_Cu,width=.15,waypoints=[(122.6,132.42),(122.6,134.7)])
pad_via('L1',1,'L1_SW_A',width=.635,waypoints=[(114.7,136.3)])
path('CHG_SW',[net_vias['L1_SW_A'][1],net_vias['L1_SW_B'][1]],pcbnew.B_Cu,.635)
path('CHG_SW',[net_vias['CHG_SW_A'][1],net_vias['CHG_SW_B'][1]],pcbnew.In3_Cu,.2)
path('CHG_SW',[net_vias['CHG_SW_B'][1],(120.75,136.4),net_vias['L1_SW_B'][1],net_vias['L1_SW_A'][1]],pcbnew.In3_Cu,.8)
pad_via('U1',9,'CHG_SYS_A',width=.2,waypoints=[(123.7,135.375),(124.1,135.775)])
pad_via('C5',1,'CHG_SYS_B',width=.635)
pad_via('C6',1,'C6_SYS_A',width=.635)
pad_via('L1',2,'L1_SYS_A',width=.635)
pad_via('R4',1,'CE_BIAS',width=.2)
for a,c in [('CHG_SYS_A','CHG_SYS_B'),('L1_SYS_A','L1_SYS_B'),('C6_SYS_A','C6_SYS_B')]:
 path('SYS',[net_vias[a][1],net_vias[c][1]],pcbnew.B_Cu,.635)
 path('SYS',[net_vias[a][1],net_vias[c][1]],pcbnew.In1_Cu,.8)
path('SYS',[net_vias['L1_SYS_A'][1],(114,132.95),(118.9,132.95),(118.9,133.6),(120.95,133.6),(120.95,132.95),(124.1,132.95),net_vias['CHG_SYS_A'][1]],pcbnew.In1_Cu,.8)
path('SYS',[net_vias['C6_SYS_B'][1],(124.7,138.0),net_vias['CHG_SYS_B'][1]],pcbnew.In1_Cu,.8)
path('SYS',[net_vias['CE_BIAS'][1],(124.7,138.0)],pcbnew.In1_Cu,.2)
path('SYS',[net_vias['CHG_SYS_B'][1],(124.7,135.3),(129.5,135.3),(140.5,126.2),(143.8,126.2),net_vias['BUCK_IN_B'][1]],pcbnew.In1_Cu,.8)
path('GND',[endpoint('R111',2)[0],(137,131)],pcbnew.B_Cu,.2)
path('GND',[endpoint('U101',18)[0],(131.1,126.45)],pcbnew.B_Cu,.2)
path('GND',[endpoint('U101',9)[0],(134,130.3)],pcbnew.B_Cu,.2)
path('GND',[endpoint('C101',2)[0],(135.6,124.6)],pcbnew.B_Cu,.2)
path('GND',[endpoint('C102',2)[0],(136.1,125.2)],pcbnew.B_Cu,.2)
path('GND',[endpoint('Q1',2)[0],(109,135.75)],pcbnew.B_Cu,.2)
path('GND',[endpoint('R7',2)[0],(109,135.75)],pcbnew.B_Cu,.2)
path('GND',[endpoint('R206',2)[0],(109.3,132.3)],pcbnew.B_Cu,.2)
path('GND',[endpoint('R3',2)[0],(128.0,132.95)],pcbnew.B_Cu,.2)
# Candidate ground network. Through vias under the MCU require resin filling
# and copper capping: the existing paste windows overlap several via holes.
# Tenting alone is NOT an acceptable substitute for this via-in-pad process.
thermal_vias=[(x,y) for x in (127.0,129.05,130.95) for y in (110.65,112.1,114.3)]
return_vias=[(134.45,114.21),(129.7,119.4),(126.8,107.9),
             (134.7,107.9),(135.4,107.9),(136.5,112),(135.5,110.6),
             (123.8,114.95),(123.8,117.7),(135.65,104.2),
             (126.77,104.65),(128.9,106.1),(132.35,103.95)]
buck_ground_vias=[(140.8,122.3),(141.8,120.6),(143.2,120.3),(133.5,122.5),(133.4,123.4),(137.7,124.95)]
charger_ground_vias=[(109,135.75),(109.3,132.3),(128.0,132.95),(121.525,134.1),(122.1,134.1),(117.45,134.4),(117.7,135.3),(117.9,132.1),(117.3,132.1),(120.3,131.85),(119.7,131.85),(126.9,134.2),(127.5,134.2),(126.7,136.3),(127.35,136.3),(130.5,137.2),(131.1,137.2),(124.7,131.6)]
converter_ground_vias=[(127.25,117.95),(124.8,111.1),(128.1,121.3),(136.9,117.2),(136.9,114.2),(139.9,119.25)]
iox_ground_vias=[(137,131),(133.2,127.2),(134.2,127.2),(133.2,128.2),(134.2,128.2),(131.1,126.45),(134,130.3),(135.6,124.6),(136.1,125.2)]
supervisor_ground_vias=[(124.8,123.4)]
stitch_vias=[(125,105.5),(124.85,107.5),(124.8,109),(136.3,103.9),(136.25,107.8),(128.6,102.8)]
for x,y in thermal_vias+return_vias+stitch_vias+supervisor_ground_vias+buck_ground_vias+charger_ground_vias+iox_ground_vias+converter_ground_vias:
 via=pcbnew.PCB_VIA(board);via.SetPosition(pt(x,y));via.SetWidth(pcbnew.F_Cu,pcbnew.FromMM(.4 if (x,y) in small_vias else .5))
 via.SetDrill(pcbnew.FromMM(.2 if (x,y) in small_vias else .3));via.SetViaType(pcbnew.VIATYPE_THROUGH)
 via.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu);via.SetNet(netmap['GND']);board.Add(via)
def ground_zone(layer,name,outline):
 zone=pcbnew.ZONE(board);zone.SetLayer(layer);zone.SetNet(netmap['GND'])
 zone.SetZoneName(name);zone.SetLocalClearance(pcbnew.FromMM(.15))
 zone.SetMinThickness(pcbnew.FromMM(.1));zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
 zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
 shape=zone.Outline();shape.NewOutline()
 for x,y in outline:shape.Append(pcbnew.FromMM(x),pcbnew.FromMM(y))
 board.Add(zone)
# L5 is adjacent to the B.Cu MCU/clock layer. Antenna keepouts and final stackup
# remain to be designed; this is a digital return plane, not an RF sign-off.
ground_zone(pcbnew.In4_Cu,'L5_GND_REFERENCE_DRAFT',[(100+x,100+y) for x,y in poly])
# Local module return copper; RF feeds/antenna keepouts remain unqualified.
ground_zone(pcbnew.F_Cu,'MODEM_LOCAL_GND_DRAFT',[(125,102.2),(142.7,102.2),(142.7,118),(125,118)])
ground_zone(pcbnew.F_Cu,'ADC_LOCAL_GND_DRAFT',[(129.7,121.3),(132.4,121.3),(132.4,125.6),(129.7,125.6)])
ground_zone(pcbnew.B_Cu,'LOAD_SWITCH_GND_DRAFT',[(124.3,120),(132,120),(132,125.5),(124.3,125.5)])
ground_zone(pcbnew.B_Cu,'CONVERTER_LOCAL_GND_DRAFT',[(136.2,112.1),(144.5,112.1),(144.5,120),(136.2,120)])
ground_zone(pcbnew.B_Cu,'MCU_LOCAL_GND_DRAFT',[(123,102),(139,102),(139,120),(123,120)])
ground_zone(pcbnew.F_Cu,'SUPERVISOR_LOCAL_GND_DRAFT',[(123.4,121.1),(131.8,121.1),(131.8,126.45),(123.4,126.45)])
ground_zone(pcbnew.B_Cu,'BUCK_LOCAL_GND_DRAFT',[(132.5,120.0),(144.5,120.0),(144.5,125.45),(132.5,125.45)])
ground_zone(pcbnew.B_Cu,'IOX_LOCAL_GND_DRAFT',[(130.7,124.1),(137.25,124.1),(137.25,131.3),(130.7,131.3)])
ground_zone(pcbnew.B_Cu,'CHARGER_LOCAL_GND_DRAFT',[(103.4,131.1),(131.8,131.1),(131.8,138.9),(103.4,138.9)])
# Explicit reviewed signal detours, generated against the wide modem corridor.
route_file=OUT/'signal-detours.json'
detours=json.loads(route_file.read_text())['nets'] if route_file.exists() and '--skip-detours' not in sys.argv else {}
if '--skip-adc' not in sys.argv and (OUT/'adc-routes.json').exists():
 detours.update(json.loads((OUT/'adc-routes.json').read_text())['nets'])
for net,data in detours.items():
  for line in data['paths']:path(net,line['points'],board.GetLayerID(line['layer']),.15)
  for xy in data['vias']:
   v=pcbnew.PCB_VIA(board);v.SetPosition(pt(*xy));v.SetWidth(pcbnew.F_Cu,pcbnew.FromMM(.5));v.SetDrill(pcbnew.FromMM(.3))
   v.SetViaType(pcbnew.VIATYPE_THROUGH);v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu);v.SetNet(netmap[net]);board.Add(v)
board.BuildListOfNets();pcbnew.SaveBoard(str(OUT/'rehber-v10-electrical.kicad_pcb'),board)
# SaveBoard writes project defaults; apply the declared candidate process rules afterwards.
propath=OUT/'rehber-v10-electrical.kicad_pro';pro=json.loads(propath.read_text())
for cls in pro['net_settings']['classes']:
 if cls['name']=='Default':cls.update(clearance=.15,track_width=.2,via_diameter=.5,via_drill=.3)
pro['board']['design_settings']['rules'].update(min_through_hole_diameter=.2,min_via_diameter=.4)
propath.write_text(json.dumps(pro,indent=2)+'\n')
# Tag-Connect RevB note2: other tracks/signals stay0.020in from contacts.
# Its specified adjacent contact grid itself has0.4826mm gap, so preserve
# that exact six-pad geometry while applying0.508mm to surrounding copper.
(OUT/'rehber-v10-electrical.kicad_dru').write_text('''(version 1)
(rule "TC2030 surrounding copper clearance"
 (condition "A.Type == 'Pad' && A.memberOfFootprint('J201') && !(B.Type == 'Pad' && B.memberOfFootprint('J201'))")
 (constraint clearance (min 0.508mm)))
''')
board=pcbnew.LoadBoard(str(OUT/'rehber-v10-electrical.kicad_pcb'))
settings=board.GetDesignSettings()
settings.m_NetSettings.GetDefaultNetclass().SetClearance(pcbnew.FromMM(.15))
settings.m_NetSettings.GetDefaultNetclass().SetViaDiameter(pcbnew.FromMM(.5))
settings.m_NetSettings.GetDefaultNetclass().SetViaDrill(pcbnew.FromMM(.3))
board.BuildConnectivity()
filler=pcbnew.ZONE_FILLER(board)
assert filler.Fill(board.Zones()), 'ground-zone fill failed'
expected_vias={(round(x,4),round(y,4)):'GND' for x,y in thermal_vias+return_vias+stitch_vias+supervisor_ground_vias+buck_ground_vias+charger_ground_vias+iox_ground_vias+converter_ground_vias}
expected_vias.update({(round(x,4),round(y,4)):net for net,(x,y) in net_vias.values()})
for net,data in detours.items():
 expected_vias.update({(round(x,4),round(y,4)):net for x,y in data['vias']})
for v in board.GetTracks():
 if isinstance(v,pcbnew.PCB_VIA):
  xy=(round(pcbnew.ToMM(v.GetPosition().x),4),round(pcbnew.ToMM(v.GetPosition().y),4))
  assert v.GetNetname()==expected_vias[xy], ('foreign pad reassigned via',xy,v.GetNetname())
pcbnew.SaveBoard(str(OUT/'rehber-v10-electrical.kicad_pcb'),board)
# SaveBoard may overwrite project net defaults; restore the explicit candidate rules.
for cls in pro['net_settings']['classes']:
 if cls['name']=='Default':cls.update(clearance=.15,track_width=.2,via_diameter=.5,via_drill=.3)
pro['board']['design_settings']['rules'].update(min_through_hole_diameter=.2,min_via_diameter=.4)
propath.write_text(json.dumps(pro,indent=2)+'\n')
report={'status':'partial MCU placement/routes; remaining parts staged, NOT a complete fit/manufacturing release','footprints':len(placed),'nets':len(netmap),'missing_footprints':missing,'inside_outline_candidates':list(inside),'outside_outline_staging':len(placed)-len(inside),'track_count':sum(not isinstance(t,pcbnew.PCB_VIA) for t in board.GetTracks()),'via_count':len(expected_vias),'named_signal_power_vias':net_vias,'supervisor_ground_vias_mm':supervisor_ground_vias,'buck_ground_vias_mm':buck_ground_vias,'charger_ground_vias_mm':charger_ground_vias,'converter_ground_vias_mm':converter_ground_vias,'iox_ground_vias_mm':iox_ground_vias,'thermal_vias_mm':thermal_vias,'return_vias_mm':return_vias,'stitch_vias_mm':stitch_vias,'zone_count':len(board.Zones()),'small_through_vias_mm':sorted(small_vias),'small_via_diameter_mm':.4,'small_via_drill_mm':.2,'via_in_pad_process':'resin filled and copper capped REQUIRED; supplier approval pending','layer_count':6,'target_thickness_mm':.6,'complete_component_fit_proven':False}
(OUT/'reports/board-import.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
