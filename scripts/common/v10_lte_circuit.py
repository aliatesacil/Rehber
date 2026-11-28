import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""EG800Q 109-land modem and ST4SIM candidate; NOT an approved cellular product."""
from kicad_sheet_writer import box_symbol
from v10_gnss_circuit import footprint

MODEM='https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf'
SIM='https://www.st.com/resource/en/data_brief/st4sim-200m.pdf'
GROUNDS=[1,10,27,34,36,37,40,41,*range(45,49),*range(70,74),*range(88,96)]

def modem_lands():
    # Fig37 TOP view, centre origin. Side rows are symmetric about y=8.85.
    # Do not force the horizontal inner rows onto side-row centres: they differ
    # by .05 mm. Fig36 bottom view is mirrored horizontally, not vertically.
    pads=[]
    def put(n,x,y,w,h): pads.append((n,round(x-7.9,4),round(y-8.85,4),w,h))
    for k in range(13):
        put(1+k,.8,2.25+1.1*k,1,.6)
        put(35-k,15,2.25+1.1*k,1,.6)
    for k,n in enumerate([98,44,43,42,41,40,39,38,37,36,97]):put(n,2.4+1.1*k,.8,.6,1)
    for k,n in enumerate([95,14,15,16,17,18,19,20,21,22,96]):put(n,2.4+1.1*k,16.9,.6,1)
    for k,n in enumerate([99,45,46,47,48,49,50,51,52,53,100]):put(n,2.9,2.85+1.2*k,1,.7)
    for k,n in enumerate([104,67,66,65,64,63,62,61,60,59,103]):put(n,12.9,2.85+1.2*k,1,.7)
    for k,n in enumerate([106,72,71,70,69,68,105]):put(n,4.3+1.2*k,2.9,.7,1)
    for k,n in enumerate([101,54,55,56,57,58,102]):put(n,4.3+1.2*k,14.8,.7,1)
    for k,n in enumerate(range(73,81)):put(n,4.7,4.65+1.2*k,1,.7)
    for k,n in enumerate(range(88,80,-1)):put(n,11.1,4.65+1.2*k,1,.7)
    for k,n in enumerate(range(89,95)):put(n,7+(k%2)*1.8,7.05+(k//2)*1.8,1.3,1.3)
    # Fig37 centreline-to-lower reserved-row distance4.15, NOT4.20.
    for k,n in enumerate([107,108,109]):put(n,6.7+1.2*k,13,.7,1)
    assert len(pads)==109 and {p[0] for p in pads}==set(range(1,110))
    return pads

def extend(parts,custom,out):
    fp=out/'footprints/RehberLTE.pretty';fp.mkdir(parents=True,exist_ok=True)
    name='EG800Q_LGA109_15p8x17p7'
    footprint(fp,name,15.8,17.7,modem_lands(),'Quectel EG800Q Series HW V1.1 Fig2/36/37, TOP view. 109lands;3mm same-side component clearance. Nominal body height2.4; stencil/warpage/tolerance/assembly review pending.')
    path=fp/(name+'.kicad_mod');raw=path.read_text()
    raw=raw.replace('(start -8.3 -9.25) (end 8.3 9.25)','(start -10.9 -11.85) (end 10.9 11.85)')
    # Square manufacturer lands; do not silently apply the generic roundrect.
    import re
    raw=re.sub(r'smd roundrect','smd rect',raw)
    raw=re.sub(r'\(roundrect_rratio [^)]+\)','',raw)
    path.write_text(raw)
    name='ST_MFF2_6x5_ENGINEERING'
    pads=[]
    for k in range(4):
        pads.extend([(k+1,-2.75,-1.905+1.27*k,1,.6),(8-k,2.75,-1.905+1.27*k,1,.6)])
    footprint(fp,name,6,5,pads,'ST DB4082 Rev5 Fig7/12, MFF2 pinout. ENGINEERING lands, not manufacturer-approved stencil. Central exposed metal kept electrically isolated; provisioned order code and assembly approval pending.')
    path=fp/(name+'.kicad_mod');raw=path.read_text().rsplit(')',1)[0]
    # Conservative no-copper region around central metal; not a GND pad.
    raw+='''(zone (net 0) (net_name "") (layers "F.Cu") (hatch edge .5)
      (connect_pads (clearance 0)) (min_thickness .25)
      (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
      (polygon (pts (xy -1.85 -2.25) (xy 1.85 -2.25) (xy 1.85 2.25) (xy -1.85 2.25))))
    )\n'''
    path.write_text(raw)
    names={7:'PWRKEY',11:'USIM_DATA',12:'USIM_RST',13:'USIM_CLK',14:'USIM_VDD',15:'RESET_N',
           17:'MAIN_RXD',18:'MAIN_TXD',20:'MAIN_RI',24:'VDD_EXT',25:'STATUS',35:'ANT_MAIN',
           38:'DBG_RXD',39:'DBG_TXD',42:'VBAT',43:'VBAT',59:'USB_DP',60:'USB_DM',61:'USB_VBUS',82:'USB_BOOT'}
    kinds={7:'input',11:'bidirectional',12:'output',13:'output',14:'power_out',15:'input',17:'input',18:'output',20:'output',24:'power_out',25:'output',35:'passive',38:'input',39:'output',42:'power_in',43:'power_in',59:'bidirectional',60:'bidirectional',61:'passive',82:'input'}
    custom['RehberLTE:EG800Q']=box_symbol('RehberLTE:EG800Q',[(n,'GND' if n in GROUNDS else names.get(n,'UNUSED_NC'),'power_in' if n in GROUNDS else kinds.get(n,'passive')) for n in range(1,110)])
    custom['RehberLTE:TXU0102DTT']=box_symbol('RehberLTE:TXU0102DTT',[(1,'B2Y','output'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'A2','input'),(5,'A1','input'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'B1Y','output')])
    custom['RehberLTE:ST4SIM_MFF2']=box_symbol('RehberLTE:ST4SIM_MFF2',[(1,'GND','power_in'),(2,'SWIO_UNUSED','input'),(3,'IO','bidirectional'),(4,'NC','no_connect'),(5,'NC','no_connect'),(6,'CLK','input'),(7,'RESET','input'),(8,'VCC','power_in')])
    def add(ref,value,lib,foot,pins,g,note='',dnp=False,source=''):
        parts.append(dict(ref=ref,value=value,lib=lib,footprint=foot,pins={str(k):v for k,v in pins.items()},group=g,note=note,dnp=dnp,source=source))
    ci=ri=ti=600
    def cap(value,net,g,note='',dnp=False):
        nonlocal ci;ci+=1;add('C'+str(ci),value,'Device:C','Capacitor_SMD:C_0402_1005Metric',{1:net,2:'GND'},g,note,dnp)
    def res(value,a,b,g,note='',dnp=False):
        nonlocal ri;ri+=1;add('R'+str(ri),value,'Device:R','Resistor_SMD:R_0402_1005Metric',{1:a,2:b},g,note,dnp)
    def tp(net,g,note):
        nonlocal ti;ti+=1;add('TP'+str(ti),net,'Connector:TestPoint','TestPoint:TestPoint_Pad_D1.0mm',{1:net},g,note)
        parts[-1]['exclude_from_bom']=True
    g='lte_modem'
    nets={n:None for n in range(1,110)}
    nets.update({n:'GND' for n in GROUNDS})
    nets.update({7:'LTE_PWRKEY_N',11:'LTE_SIM_IO',12:'LTE_SIM_RST',13:'LTE_SIM_CLK',14:'LTE_SIM_VDD',15:'LTE_RESET_N',17:'LTE_RX_1V8',18:'LTE_TX_1V8',20:'LTE_RI_1V8',24:'LTE_VDD_EXT_1V8',25:'LTE_STATUS_1V8',35:'LTE_RF',38:'LTE_DEBUG_RX_1V8',39:'LTE_DEBUG_TX_1V8',42:'LTE_3V8',43:'LTE_3V8',59:'LTE_USB_DP',60:'LTE_USB_DM',61:'LTE_USB_VBUS',82:'LTE_USB_BOOT_N'})
    add('U601','EG800Q-EU','RehberLTE:EG800Q','RehberLTE:EG800Q_LGA109_15p8x17p7',nets,g,'3.3..4.3V,2A supply; NEVER direct4.35V cell. Unused/reserved pins NC. DTR/CTS/RTS NC: no host DTR sleep or hardware flow control in this draft.',source=MODEM)
    for val in ('100nF 10V','33pF C0G','10pF C0G'):cap(val,'LTE_3V8',g,'Close to42/43. Existing3x47uF bulk on power sheet must also be near VBAT; validate biased capacitance and2A droop.')
    cap('DNP RF shunt','LTE_RF',g,'Final antenna matching measurement required',True)
    res('0R RF link','LTE_RF','LTE_ANT',g,'50ohm RF line; tune with final enclosure/wrist')
    cap('DNP RF shunt','LTE_ANT',g,'Antenna-side tuning reserve',True)
    add('J601','U.FL-R-SMT-1(10)','Connector:Conn_Coaxial','RehberGNSS:Hirose_UFL_R_SMT1_6Cu',{1:'LTE_ANT',2:'GND'},g,'Passive LTE antenna feed only. Antenna, coax bend, mated height and wrist performance unqualified.')
    g='lte_level_shift'
    add('U602','TXU0202DTTR','RehberGNSS:TXU0202DTT','RehberGNSS:TI_DTT0008A_TXU0202',{1:'LTE_TX_1V8',2:'GND',3:'MCU_3V3',4:'LTE_RX',5:'LTE_TX',6:'MODEM_IO_EN',7:'LTE_VDD_EXT_1V8',8:'LTE_RX_1V8'},g,'UART: A1->B1Y MCU TX, B2->A2Y modem TX. OE low during MCU ROM output, before ramp and shutdown.',source='https://www.ti.com/lit/ds/symlink/txu0202.pdf')
    add('U603','TXU0102DTTR','RehberLTE:TXU0102DTT','RehberGNSS:TI_DTT0008A_TXU0202',{1:'LTE_RI_3V3',2:'GND',3:'LTE_VDD_EXT_1V8',4:'LTE_RI_1V8',5:'LTE_STATUS_1V8',6:'MODEM_IO_EN',7:'MCU_3V3',8:'MODEM_STATUS_3V3'},g,'Dual A->B, opposite rail orientation to U602. OE may reference either supply per TI; Ioff/rail disconnect supported.',source='https://www.ti.com/lit/ds/symlink/txu0102.pdf')
    for _ in range(2):
        cap('100nF 10V','MCU_3V3',g,'At translator supply')
        cap('100nF 10V','LTE_VDD_EXT_1V8',g,'At translator1.8V supply; modem output max50mA')
    res('100k','LTE_RX','MCU_3V3',g,'MCU RX idle high while isolated')
    res('100k','LTE_RX_1V8','LTE_VDD_EXT_1V8',g,'Modem RX idle high; no always-on3.3V pullup here')
    for net in ('MODEM_STATUS_3V3','LTE_RI_3V3'):res('100k',net,'GND',g,'Known low when translator output disabled; do not interpret as shutdown unless OE remained enabled')
    g='lte_key_reset'
    for suffix,cmd,net in [(1,'MODEM_KEY_CMD','LTE_PWRKEY_N'),(2,'MODEM_RESET_CMD','LTE_RESET_N')]:
        gate='LTE_KEY_GATE' if suffix==1 else 'LTE_RESET_GATE'
        add('Q60'+str(suffix),'PMV20XNER','Transistor_FET:2N7002','Package_TO_SOT_SMD:SOT-23',{1:gate,2:'GND',3:net},g,'Open-drain active-low control; gate=1 pulls modem pin low. G1 S2 D3. No3.3V pullup on module signal.',source='https://assets.nexperia.com/documents/data-sheet/PMV20XNE.pdf')
        res('330R',cmd,gate,g,'Limit gate transient')
        res('47k',gate,'GND',g,'Released by default even if expander unpowered/reset')
        tp(net,g,'Internal1.8V control; do not attach3.3V push-pull debugger')
    cap('10nF 10V','LTE_PWRKEY_N',g,'Quectel Fig10 reference filter. VBATstable>=30ms, on LOW>=500ms; off LOW>=650ms; reset requires coordinated RESET_N/PWRKEY per Fig16; not implemented by lifecycle driver.')
    g='lte_esim'
    add('U604','ST4SIM-200M / provisioned SKU TBD','RehberLTE:ST4SIM_MFF2','RehberLTE:ST_MFF2_6x5_ENGINEERING',{1:'GND',2:None,3:'ESIM_IO',4:None,5:None,6:'ESIM_CLK',7:'ESIM_RST',8:'LTE_SIM_VDD'},g,'MFF2 pin map (NOT ISO card-contact numbering). SGP.02 M2M: bootstrap/SM-SR/profile and Turkey acceptance NOT confirmed. No consumer QR assumption.',source=SIM)
    for signal in ('IO','CLK','RST'):
        res('0R','LTE_SIM_'+signal,'ESIM_'+signal,g,'Short trace; keep CLK away from IO and RF')
        cap('33pF C0G','ESIM_'+signal,g,'Quectel reference RF filtering; verify activation/clock edge and total line capacitance')
    res('20k','ESIM_IO','LTE_SIM_VDD',g,'ST Fig13 recommended I/O pull-up; modem-driven1.8/3.0V domain only')
    cap('100nF 10V 10%','LTE_SIM_VDD',g,'At eUICC VCC; no MCU3V3 connection')
    cap('680nF 10V 10%','LTE_SIM_VDD',g,'PROVISIONAL deviation: nominal total.78uF, tolerance max.858uF before parasitics. Quectel<=1uF vs ST100n+1uF; supplier/activation validation REQUIRED. Not an approved replacement for ST recommendation.')
    g='lte_service'
    for net in ('LTE_DEBUG_RX_1V8','LTE_DEBUG_TX_1V8','LTE_USB_VBUS','GND'):
        tp(net,g,'Internal factory fixture only;1.8V debug UART. USBVBUS3..5.25V input, NEVER strap to4.35V cell. Fixture/ESD not qualified.')
    for suffix in ('DP','DM'):
        res('0R service fit','LTE_USB_'+suffix,'LTE_USB_'+suffix+'_TP',g,'DNP in wearable use; populate only for factory USB service.90ohm pair, short matched stubs.',True)
        tp('LTE_USB_'+suffix+'_TP',g,'USB2 service contact;ESD/filter and high-speed fixture validation pending')
    res('4.7k','LTE_USB_BOOT_N','LTE_USB_BOOT_TP',g,'Quectel Fig18 service pull-low path; do not drive HIGH from fixture')
    tp('LTE_USB_BOOT_TP',g,'Short to adjacentGND before power-on for emergency download only; leave open for normal boot')
    return ['lte_modem','lte_level_shift','lte_key_reset','lte_esim','lte_service']
