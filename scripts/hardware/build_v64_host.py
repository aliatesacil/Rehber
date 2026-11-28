import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v64 host board: ESP32-S3FH4R2 host with the v63 pin map, nRF9151 LTE-M/GNSS, eSIM, drum stepper driver,
drum Hall sensor, accelerometer, speech amplifier, user ERM driver, camera rails and the links to the power
card, health card and camera FPC.

Board: v57 L-shaped outline (battery cut-out), 4 copper layers, 0.6 mm (JLC standard stack).
Netlist: defined here per pad. Pin maps: nRF9151, MAX98357A, ST4SIM, LIS2DW12, TMAG5273 from the project's
reviewed symbols; ESP32-S3 QFN56 from the datasheet pin overview (pins 5/36/37/49 cross-checked, the rest
REVIEW); TMC2300 pads are left unconnected until its pin table is verified (its nets are listed in the record).
Placement: ICs/connectors at chosen anchors; passives auto-placed beside their parent pad, inside the board,
clear of other courtyards and of the mechanical keep-outs and height limits taken from drive61.scad.
Coordinates: KiCad mm = CAD mm + 100 (no axis flip; checked against the battery cut-out)."""
from pathlib import Path
import json,math,sys
import pcbnew as p
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from shapely import affinity
R=Path(__file__).resolve().parents[2];H=R/'hardware/v10/research/no-wake-button/host';STD=Path('/tmp/rehber-build-tools/kicad/usr/share/kicad/footprints')
O=R/'hardware/v10/research/v64-esp32-host';O.mkdir(exist_ok=True)
PL=H/'project-libraries'
LIB={'std':lambda n:str(STD/f'{n}.pretty'),'pl':lambda n:str(PL/f'{n}.pretty'),'h':lambda n:str(H/f'{n}.pretty')}
MM=p.FromMM
b=p.BOARD();b.SetCopperLayerCount(4);ds=b.GetDesignSettings();ds.SetBoardThickness(MM(.6))
ds.m_TrackMinWidth=MM(.09);ds.m_MinClearance=MM(.09);ds.m_ViasMinSize=MM(.25);ds.m_MinThroughDrill=MM(.15);ds.m_HoleToHoleMin=MM(.2)
# ---------- outline (v57) ----------
OUT=[(123,102),(143,102),(145,104),(145,137),(143,139),(104,139),(102,137),(102,131),(123,131)]
for a,c in zip(OUT,OUT[1:]+OUT[:1]):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(MM(a[0]),MM(a[1])));s.SetEnd(p.VECTOR2I(MM(c[0]),MM(c[1])));s.SetLayer(p.Edge_Cuts);s.SetWidth(MM(.05));b.Add(s)
BOARD=Polygon(OUT);INNER=BOARD.buffer(-.25)
# ---------- mechanical zones (KiCad coords; from drive61.scad / corner59.scad) ----------
def disc(x,y,r):return Point(x,y).buffer(r,16)
KEEP_F={'drum box (sealed to the PCB)':box(130.7,100.6,143.2,111.15),'stepper can (0.25 mm above PCB)':box(133.3,111.0,142.3,117.2),
 'gel pad FL':disc(125.1,109.0,1.5),'gel pad FR':disc(144.3,108.6,1.5),'gel pad RL':disc(125.1,118.5,1.5),'gel pad RR':disc(144.2,118.5,1.5),
 'user ERM body (bonded)':box(123.35,120.2,130.45,130.0),'eSIM/power vertical card':box(121.4,101.5,123.45,118.2)}
CAP_F=[('frame ears/spine/feet (bottom z 3.4)',unary_union([box(123.5,104.2,124.2,118.05),box(144.25,104.2,144.95,118.05),box(123.5,117.35,144.95,118.05),
  box(123.75,107.85,126.45,110.15),box(142.95,107.35,145.65,109.85),box(123.75,117.35,126.45,119.65),box(142.85,117.35,145.55,119.65)]),.5),
 ('cam sleeve (bottom z 5.1)',box(124.2,103.8,131.0,108.0),2.2),('nut/yoke sweep (bottom z 4.4)',box(124.0,108.0,131.2,117.4),1.5),
 ('power card above (bottom z 5.8)',box(122.7,130.6,145.4,139.7),2.8)]
CAP_B=1.0                                   # PCB bottom z 2.15, case floor z 1.0 (0.15 margin)
HEIGHT={'QFN-56-1EP_7x7mm_P0.4mm_EP4x4mm':.9,'QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm':.9,'nRF9151_LGA113_12p1x11p1':1.04,'ST_MFF2':.9,
 'LIS2DW12_LGA12_PROJECT_CANDIDATE':.7,'MAX98357_W91F1_6dB':.64,'SOT-23-6':1.1,'Crystal_SMD_2016-4Pin_2.0x1.6mm':.55,'Johanson_2450AT18x100':.5,
 'Texas_X2SON-4_1x1mm_P0.65mm':.4,'SOT-883':.5,'D_0402_1005Metric':.4,'MHF4':1.4,'Molex_5034802400_REVIEW':1.2,'HOST_LAP12':.1,'HOST_LAP8':.1,
 'Fixture_2x3_P1p27_D0p9_REVIEW':.05,'Rehber_Charge_2Pads_REVIEW':.05,'TestPoint_Pad_1.0x1.0mm':.05,'PUI_AS01208MS_SC12_REVIEW':3.4,
 'C_0201_0603Metric':.33,'R_0201_0603Metric':.33,'L_0201_0603Metric':.33,'C_0402_1005Metric':.55,'R_0402_1005Metric':.4,'C_0603_1608Metric':.9,'R_0603_1608Metric':.5}
# ---------- netlist ----------
pinmap=json.loads((R/'hardware/v10/research/v63-optimal-build/optimal-build.json').read_text())['pins']['map']
sym=json.loads((O/'symbol-pins.json').read_text())
def esp_pin(g):return {**{n:n+5 for n in range(15)},15:21,16:22,17:23,18:24,19:25,20:26,21:27,48:36,47:37,33:38,34:39,35:40,36:41,37:42,38:43,39:44,40:45,41:47,42:48,43:49,44:50,45:51,46:52}[g]
PARTS=[]
def part(ref,lib,fp,value,side,pins,pos=None,rot=0,near=None,group=''):
    PARTS.append(dict(ref=ref,lib=lib,fp=fp,value=value,side=side,pins=pins,pos=pos,rot=rot,near=near,group=group))
def cap(ref,val,a,b_,near,side='B',size='0201'):part(ref,('std','Capacitor_SMD'),f"C_{size}_{ {'0201':'0603','0402':'1005','0603':'1608'}[size]}Metric",val,side,{'1':a,'2':b_},near=near)
def res(ref,val,a,b_,near,side='B',size='0201'):part(ref,('std','Resistor_SMD'),f"R_{size}_{ {'0201':'0603','0402':'1005','0603':'1608'}[size]}Metric",val,side,{'1':a,'2':b_},near=near)
# ESP32-S3FH4R2 (B side, beside the camera connector and under the nRF9151)
esp={str(esp_pin(g)):s for s,g in pinmap.items() if s not in('USB_DM','USB_DP')}|{'25':'USB_DM','26':'USB_DP'}
esp|={'1':'RF_BLE','2':'3V0','3':'3V0','4':'ESP_EN','20':'3V0','46':'3V0','55':'3V0','56':'3V0','29':'ESP_VSPI','53':'XTAL_N','54':'XTAL_P','57':'GND'}
part('U1',('std','Package_DFN_QFN'),'QFN-56-1EP_7x7mm_P0.4mm_EP4x4mm','ESP32-S3FH4R2 / pin map REVIEW','B',esp,pos=(137.6,126.6),group='host')
for i,(v,sz) in enumerate([('10uF','0603'),('1uF','0402'),('100nF','0201'),('100nF','0201'),('100nF','0201'),('100nF','0201')]):cap(f'C1{i:02d}',v,'3V0','GND','U1:2' if i<3 else 'U1:46',size=sz)
cap('C110','1uF','ESP_VSPI','GND','U1:29',size='0402');cap('C111','1uF','ESP_EN','GND','U1:4',size='0402');res('R101','10k','ESP_EN','3V0','U1:4')
part('Y1',('std','Crystal'),'Crystal_SMD_2016-4Pin_2.0x1.6mm','40 MHz 10 ppm','B',{'1':'XTAL_P','2':'GND','3':'XTAL_N','4':'GND'},near='U1:54')
cap('C112','REVIEW pF','XTAL_P','GND','Y1:1');cap('C113','REVIEW pF','XTAL_N','GND','Y1:3')
part('AE1',('std','RF_Antenna'),'Johanson_2450AT18x100','2450AT18A100 BLE/WiFi','F',{'1':'RF_BLE_ANT','2':''},pos=(103.4,134.6),rot=90,group='rf')
cap('C114','match','RF_BLE','GND','U1:1');res('L101','match 0R','RF_BLE','RF_BLE_ANT','AE1:1',side='F');cap('C115','match','RF_BLE_ANT','GND','AE1:1',side='F')
# pull-ups / strap resistors
res('R102','4.7k','I2C_SDA','3V0','U1:'+str(esp_pin(pinmap['I2C_SDA'])));res('R103','4.7k','I2C_SCL','3V0','U1:'+str(esp_pin(pinmap['I2C_SCL'])))
res('R104','10k','IRQ_SHARED','3V0','U1:'+str(esp_pin(pinmap['IRQ_SHARED'])));res('R105','10k','KEY_READ','3V0','U1:5');res('R106','10k','KEY_STOP','3V0','U1:'+str(esp_pin(pinmap['KEY_STOP'])))
res('R107','100k','TMC_EN','GND','U1:'+str(esp_pin(pinmap['TMC_EN'])));res('R108','100k','NRF_EN','GND','U1:'+str(esp_pin(pinmap['NRF_EN'])))
res('R109','4.7k','CAM_SDA','CAM_2V8','U1:'+str(esp_pin(pinmap['CAM_SDA'])));res('R110','4.7k','CAM_SCL','CAM_2V8','U1:'+str(esp_pin(pinmap['CAM_SCL'])))
# nRF9151 (F side, above the ESP32-S3)
nrf={}
for num,name in sym['nRF9151']['pins']:
    nrf[num]={'GND':'GND','VDD':'VSYS','VDD_GPIO':'3V0','ENABLE':'NRF_EN','nRESET':'NRF_RESET','SWDIO':'NRF_SWDIO','SWDCLK':'NRF_SWDCLK','SIM_RST':'SIM_RST','SIM_IO':'SIM_IO',
     'SIM_CLK':'SIM_CLK','SIM_1V8':'SIM_1V8','DEC0':'NRF_DEC0','ANT':'LTE_ANT','GPS':'GNSS_ANT','P0.00':'NRF_TXD','P0.01':'NRF_RXD','P0.02':'NRF_CTS','P0.03':'NRF_RTS'}.get(name,'')
part('U2',('pl','RehberRadio'),'nRF9151_LGA113_12p1x11p1','nRF9151-LACA','F',nrf,pos=(136.875,126.0),group='lte')
cap('C201','10uF','VSYS','GND','U2:14',side='B',size='0603');cap('C202','100nF','VSYS','GND','U2:14',side='B');cap('C203','100nF','3V0','GND','U2:65',side='B');cap('C204','REVIEW','NRF_DEC0','GND','U2:24',side='B')
part('U3',('pl','RehberRadio'),'ST_MFF2','ST4SIM-200M eSIM','B',{'1':'GND','2':'','3':'SIM_IO','4':'','5':'','6':'SIM_CLK','7':'SIM_RST','8':'SIM_1V8'},pos=(128.2,126.0),group='lte')
cap('C205','100nF','SIM_1V8','GND','U3:8')
part('J2',('pl','RehberRadio'),'MHF4','LTE antenna u.FL','F',{'1':'LTE_ANT','2':'GND','':'GND'},pos=(120.6,134.9),group='rf')
part('J3',('pl','RehberRadio'),'MHF4','GNSS antenna u.FL','F',{'1':'GNSS_ANT','2':'GND','':'GND'},pos=(125.0,134.9),group='rf')
# camera FPC connector + rails (load-switched LDOs from VSYS)
cam={'1':'GND','2':'CAM_D0','3':'CAM_D1','4':'CAM_D2','5':'CAM_D3','6':'GND','7':'CAM_D4','8':'CAM_D5','9':'CAM_D6','10':'CAM_D7','11':'GND','12':'CAM_PCLK','13':'GND',
 '14':'CAM_XCLK','15':'CAM_VSYNC','16':'CAM_HREF','17':'CAM_SDA','18':'CAM_SCL','19':'CAM_PWDN','20':'CAM_2V8','21':'CAM_2V8','22':'CAM_1V5','23':'GND','24':'','':'GND'}
part('J4',('pl','RehberMolex'),'Molex_5034802400_REVIEW','Molex 503480-2400 camera FPC','F',cam,pos=(135.3,133.8),group='cam')
for ref,v,net in (('U4','TPS7A0228 2.8 V','CAM_2V8'),('U5','TPS7A0215 1.5 V','CAM_1V5')):
    part(ref,('std','Package_SON'),'Texas_X2SON-4_1x1mm_P0.65mm',v+' / pinout REVIEW','B',{'1':net,'2':'GND','3':'CAM_PWR_EN','4':'VSYS','5':'GND'},near='J4:20')
    cap('C'+ref[1]+'01','1uF','VSYS','GND',ref+':4',size='0402');cap('C'+ref[1]+'02','1uF',net,'GND',ref+':1',size='0402')
# drum stepper driver (pads unassigned until the TMC2300 pin table is verified) + motor lead pads
part('U6',('std','Package_DFN_QFN'),'QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm','TMC2300-LA / pads NOT ASSIGNED (pin table REVIEW)','B',{},pos=(140.3,114.0),group='drum')
cap('C601','4.7uF','VSYS','GND','U6:1',size='0603');cap('C602','100nF','VSYS','GND','U6:1');cap('C603','100nF','3V0','GND','U6:1');cap('C604','22nF','TMC_CPI','TMC_CPO','U6:1');cap('C605','100nF','TMC_VCP','VSYS','U6:1')
res('R601','0.5R sense','TMC_BRA','GND','U6:1',size='0402');res('R602','0.5R sense','TMC_BRB','GND','U6:1',size='0402')
for i,n in enumerate(['TMC_A1','TMC_A2','TMC_B1','TMC_B2']):part(f'TP6{i+1}',('std','TestPoint'),'TestPoint_Pad_1.0x1.0mm',n+' motor lead','F',{'1':n},pos=(132.24,112.25+2.1*i),group='drum')   # between drum box and can; leads run along the can
# drum angle (under the cam-sleeve magnet) and accelerometer
part('U7',('pl','Package_TO_SOT_SMD'),'SOT-23-6','TMAG5273A1','F',{'1':'I2C_SCL','2':'GND','3':'GND','4':'3V0','5':'IRQ_SHARED','6':'I2C_SDA'},pos=(127.2,105.9),group='drum')
cap('C701','100nF','3V0','GND','U7:4',side='F')
lis={'1':'I2C_SCL','2':'3V0','3':'3V0','4':'I2C_SDA','5':'','6':'GND','7':'GND','8':'GND','9':'3V0','10':'3V0','11':'','12':'IRQ_SHARED','':''}
part('U8',('h','RehberVitalsMotion'),'LIS2DW12_LGA12_PROJECT_CANDIDATE','LIS2DW12','B',lis,pos=(128.0,118.8),group='sense')
cap('C801','100nF','3V0','GND','U8:9');cap('C802','100nF','3V0','GND','U8:10')
# speech amplifier + LS401
part('U9',('pl','RehberAudioSmall'),'MAX98357_W91F1_6dB','MAX98357AEWL','B',{'A1':'AMP_SD','A2':'VSYS','A3':'SPK_P','B1':'I2S_DOUT','B2':'GND','B3':'SPK_N','C1':'I2S_BCLK','C2':'GND','C3':'I2S_LRCK'},pos=(121.0,137.0),group='audio')
cap('C901','10uF','VSYS','GND','U9:A2',size='0603');cap('C902','100nF','VSYS','GND','U9:A2');res('R901','1M','AMP_SD','VSYS','U9:A1')
part('LS1',('pl','RehberSpeaker'),'PUI_AS01208MS_SC12_REVIEW','LS401 AS01208MS-SC12-WP','F',{'1':'SPK_P','2':'SPK_N'},pos=(111.6,135.0),group='audio')
# user ERM driver (motor body bonded on F, leads to two pads)
part('Q1',('std','Package_TO_SOT_SMD'),'SOT-883','N-MOSFET 20 V (PMZ-class)','B',{'1':'ERM_G','2':'GND','3':'ERM_D'},pos=(126.0,131.8),group='haptic')
res('R111','100R','ERM_PWM','ERM_G','Q1:1');res('R112','100k','ERM_G','GND','Q1:1')
part('D1',('std','Diode_SMD'),'D_0402_1005Metric','flyback Schottky','B',{'1':'VSYS','2':'ERM_D'},near='Q1:3')
part('TP1',('std','TestPoint'),'TestPoint_Pad_1.0x1.0mm','ERM +','F',{'1':'VSYS'},pos=(124.4,131.6),group='haptic')
part('TP2',('std','TestPoint'),'TestPoint_Pad_1.0x1.0mm','ERM -','F',{'1':'ERM_D'},pos=(126.6,131.6),group='haptic')
# links
part('J5',('h','PowerBlade'),'HOST_LAP12','power card link','F',{'1':'VSYS','2':'VSYS','3':'GND','4':'GND','5':'3V0','6':'1V8','7':'VBUS','8':'I2C_SDA','9':'I2C_SCL','10':'IRQ_SHARED','11':'KEY_READ','12':'KEY_STOP'},pos=(144.0,125.35),group='link')
part('J6',('h','VerticalSIM'),'HOST_LAP8','health card link','B',{'1':'1V8','2':'VSYS','3':'GND','4':'GND','5':'I2C_SDA','6':'I2C_SCL','7':'IRQ_SHARED','8':''},pos=(123.9,122.0),group='link')
part('J1',('pl','RehberCharge'),'Rehber_Charge_2Pads_REVIEW','5 V charging contacts','B',{'1':'VBUS','2':'GND'},pos=(111.0,135.0),group='link')
part('J7',('pl','RehberService'),'Fixture_2x3_P1p27_D0p9_REVIEW','ESP32 USB/boot fixture','B',{'1':'USB_DP','2':'USB_DM','3':'ESP_EN','4':'KEY_READ','5':'GND','6':'3V0'},pos=(104.8,133.0),group='link')
part('J8',('pl','RehberService'),'Fixture_2x3_P1p27_D0p9_REVIEW','nRF9151 SWD fixture','B',{'1':'NRF_SWDIO','2':'NRF_SWDCLK','3':'NRF_RESET','4':'GND','5':'VSYS','6':'3V0'},pos=(117.4,134.6),group='link')
cap('C001','22uF','VSYS','GND','J5:1',side='B',size='0603');cap('C002','22uF','VSYS','GND','J5:2',side='B',size='0603');cap('C003','10uF','3V0','GND','J5:5',side='B',size='0603')
# ---------- build ----------
nets={}
def net(n):
    if n not in nets:ni=p.NETINFO_ITEM(b,n);b.Add(ni);nets[n]=ni
    return nets[n]
fps={}
def courtyard(f):
    f.BuildCourtyardCaches();lay=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd;c=f.GetCourtyard(lay)
    if c.OutlineCount():
        o=c.Outline(0);return Polygon([(p.ToMM(o.CPoint(i).x),p.ToMM(o.CPoint(i).y))for i in range(o.PointCount())])
    ps=[q.GetBoundingBox()for q in f.Pads()]                    # no courtyard: pads + 0.25 mm
    return box(min(p.ToMM(q.GetX())for q in ps),min(p.ToMM(q.GetY())for q in ps),max(p.ToMM(q.GetRight())for q in ps),max(p.ToMM(q.GetBottom())for q in ps)).buffer(.25,join_style=2)
for d in PARTS:
    f=p.FootprintLoad(LIB[d['lib'][0]](d['lib'][1]),d['fp']);assert f,d
    f.SetReference(d['ref']);f.SetValue(d['value']);b.Add(f)
    if d['side']=='B':f.Flip(f.GetPosition(),p.FLIP_DIRECTION_TOP_BOTTOM)
    for pad in f.Pads():
        n=d['pins'].get(pad.GetNumber(),'')
        if n:pad.SetNet(net(n))
    fps[d['ref']]=f
def place(f,x,y,rot):f.SetOrientationDegrees(rot);f.SetPosition(p.VECTOR2I(MM(x),MM(y)))
def legal(d,f,poly,occ):
    side=d['side'];h=HEIGHT.get(d['fp'],1.0)
    if not INNER.contains(poly) and d['ref']!='LS1':return 'outside board'
    if side=='B':
        if h>CAP_B+1e-6:return f'height {h} > {CAP_B} (B)'
    else:
        for k,z in KEEP_F.items():
            if poly.intersects(z) and d['ref']!='LS1':return 'keep-out: '+k
        for k,z,cap_ in CAP_F:
            if poly.intersects(z) and h>cap_+1e-6:return f'height {h} > {cap_} under {k}'
    for o in occ[side]:
        if poly.intersects(o[1]):return 'overlaps '+o[0]
    return None
occ={'F':[],'B':[]};report=[]
for d in [d for d in PARTS if d['pos']]:
    f=fps[d['ref']];place(f,*d['pos'],d['rot']);poly=courtyard(f);why=legal(d,f,poly,occ)
    report.append({'ref':d['ref'],'side':d['side'],'xy':d['pos'],'problem':why});occ[d['side']].append((d['ref'],poly))
def padxy(spec):
    r,n=spec.split(':');pd=[q for q in fps[r].Pads()if q.GetNumber()==n][0];return p.ToMM(pd.GetPosition().x),p.ToMM(pd.GetPosition().y)
for d in [d for d in PARTS if not d['pos']]:
    f=fps[d['ref']];x0,y0=padxy(d['near']);best=None
    for rad in [i*.15 for i in range(1,140)]:
        for k in range(max(8,int(2*math.pi*rad/.15))):
            a=2*math.pi*k/max(8,int(2*math.pi*rad/.15));x,y=x0+rad*math.cos(a),y0+rad*math.sin(a)
            for rot in (0,90):
                place(f,x,y,rot);poly=courtyard(f)
                if legal(d,f,poly,occ) is None:best=(x,y,rot,poly);break
            if best:break
        if best:break
    assert best,('no place for',d['ref'])
    place(f,*best[:3]);occ[d['side']].append((d['ref'],best[3]));report.append({'ref':d['ref'],'side':d['side'],'xy':[round(best[0],2),round(best[1],2)],'problem':None,'auto_near':d['near']})
# ---------- keep-out rule areas on F (visible in KiCad; footprints must stay out) ----------
for k,z in KEEP_F.items():
    if k.startswith('user ERM') or k.startswith('eSIM'):pass
    zn=p.ZONE(b);zn.SetIsRuleArea(True);zn.SetDoNotAllowFootprints(True);zn.SetDoNotAllowTracks(k.startswith('drum')==False and False);zn.SetDoNotAllowVias(False);zn.SetDoNotAllowPads(True)
    zn.SetLayer(p.F_Cu);zn.SetZoneName(k[:40]);ol=zn.Outline();ol.NewOutline()
    for x,y in list(z.intersection(BOARD.buffer(.5)).exterior.coords)[:-1]:ol.Append(MM(x),MM(y))
    b.Add(zn)
# GND planes on the two inner layers
for lay in (p.In1_Cu,p.In2_Cu):
    zn=p.ZONE(b);zn.SetLayer(lay);zn.SetNet(net('GND'));zn.SetMinThickness(MM(.1));ol=zn.Outline();ol.NewOutline()
    for x,y in list(BOARD.buffer(-.3).exterior.coords)[:-1]:ol.Append(MM(x),MM(y))
    b.Add(zn)
# JLC standard 4-layer rules (0.1 mm track/space, 0.3/0.15 mm vias, 0.2 mm copper-to-edge); written to the project
PRO={'meta':{'filename':'rehber-v64-esp32-host.kicad_pro','version':3},
 'board':{'design_settings':{'rules':{'min_clearance':.09,'min_track_width':.09,'min_via_diameter':.25,'min_via_annular_width':.05,'min_through_hole_diameter':.15,
  'min_hole_to_hole':.2,'min_copper_edge_clearance':.2,'min_silk_clearance':0.0,'min_text_height':.5,'min_text_thickness':.08}}},
 'net_settings':{'meta':{'version':4},'classes':[{'name':'Default','clearance':.1,'track_width':.1,'via_diameter':.3,'via_drill':.15,'microvia_diameter':.2,'microvia_drill':.1,
  'diff_pair_width':.1,'diff_pair_gap':.12,'diff_pair_via_gap':.25,'wire_width':6,'bus_width':12,'line_style':0,'pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)','priority':2147483647}]}}
(O/'rehber-v64-esp32-host.kicad_pro').write_text(json.dumps(PRO,indent=1))
ds.m_CopperEdgeClearance=MM(.2)
for f in b.GetFootprints():                       # designators to the assembly (Fab) layer; values hidden
    f.Reference().SetLayer(p.F_Fab if f.GetLayer()==p.F_Cu else p.B_Fab);f.Reference().SetTextSize(p.VECTOR2I(MM(.5),MM(.5)));f.Reference().SetTextThickness(MM(.08))
    f.Value().SetVisible(False)
pcb=O/'rehber-v64-esp32-host.kicad_pcb';p.SaveBoard(str(pcb),b)
b=p.LoadBoard(str(pcb));filler=p.ZONE_FILLER(b);filler.Fill(b.Zones());p.SaveBoard(str(pcb),b)   # fill on a loaded board (a fresh BOARD has no project settings)
pro=O/'rehber-v64-esp32-host.kicad_pro';J=json.loads(pro.read_text())   # SaveBoard rewrites the project: put the JLC rules back into KiCad's own file
J['board']['design_settings'].setdefault('rules',{}).update(PRO['board']['design_settings']['rules'])
for c in J['net_settings']['classes']:
    if c['name']=='Default':c.update({k:v for k,v in PRO['net_settings']['classes'][0].items() if k in c})
pro.write_text(json.dumps(J,indent=2))
bad=[r for r in report if r['problem']]
netlist={d['ref']:{'fp':d['fp'],'value':d['value'],'side':d['side'],'height_mm':HEIGHT.get(d['fp'],1.0),'pins':d['pins']}for d in PARTS}
json.dump({'parts':len(PARTS),'nets':len(nets),'placement':report,'problems':bad,'netlist':netlist},open(O/'build-report.json','w'),indent=1)
print('parts',len(PARTS),'nets',len(nets),'problems',bad)
