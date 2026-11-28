import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""MIA-M10Q 3.3V GNSS receiver, RTC backup and independently isolated UART."""
from kicad_sheet_writer import box_symbol,q
from kicad_sexpr import parse,children,child,emit
from pathlib import Path
import os,copy,re

# Top-view 53-pad map: UBX-21028173 R05 table1 / UBX-22015849 R08 table10.
PAD_ROWS={'A':'123456789','B':'1289','C':'1345679','D':'129','E':'123479','F':'13479','G':'1345679','H':'189','J':'123456789'}
GROUNDS='A1 A2 A3 A8 A9 B2 B8 C3 C9 E3 E4 E9 F1 F3 F4 G3 G4 G5 G6 H8 J8 J9'.split()

def footprint(path,name,w,h,pads,source,circle=False,mask=.025):
 lines=[f'(footprint {q(name)} (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(descr {q(source)})',
 f'(fp_rect (start {-w/2} {-h/2}) (end {w/2} {h/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 f'(fp_rect (start {-w/2-.4} {-h/2-.4}) (end {w/2+.4} {h/2+.4}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 f'(fp_text reference "REF**" (at 0 {-h/2-1.1}) (layer "F.SilkS") (effects (font (size 1 1) (thickness .12))))',
 f'(fp_text value {q(name)} (at 0 {h/2+1.1}) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
 f'(fp_circle (center {-w/2-.2} {-h/2}) (end {-w/2-.1} {-h/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))']
 for n,x,y,sx,sy in pads:
  shape='circle' if circle else 'roundrect';rr='' if circle else f'(roundrect_rratio {min(.05/min(sx,sy),.5)})'
  lines.append(f'(pad {q(n)} smd {shape} (at {x} {y}) (size {sx} {sy}) (layers "F.Cu" "F.Paste" "F.Mask") {rr} (solder_mask_margin {mask}))')
 lines.append(')');(path/(name+'.kicad_mod')).write_text('\n'.join(lines)+'\n')

def extend(parts,custom,out):
 fp=out/'footprints/RehberGNSS.pretty';fp.mkdir(parents=True,exist_ok=True)
 pads=[(r+c,(int(c)-5)*.5,(ri-4)*.5,.27,.27) for ri,(r,cols) in enumerate(PAD_ROWS.items()) for c in cols]
 assert len(pads)==53
 footprint(fp,'MIA_M10Q_SLGA53',4.5,4.5,pads,'u-blox UBX-21028173 R05 Fig35: top view, pitch.5, copperD.27 maskD.37 pasteD.27. Stencil100um reference; assembly review pending.',True,.05)
 pads=[(n,(-.275 if n==1 else -.3) if n<=4 else .3,(-.75+(n-1)*.5) if n<=4 else (.75-(n-5)*.5),.35 if n==1 else .3,.2) for n in range(1,9)]
 footprint(fp,'TI_DTT0008A_TXU0202',1,1.95,pads,'TI SCES942A DTT0008A land p39: row span.6, pitch.5, pin1 .35x.2 with inner extension, other pads .3x.2. Max body1.05x2.0x.5mm')
 footprint(fp,'Epson_FC135',3.3,1.6,[(1,-1.25,0,1,1.8),(2,1.25,0,1,1.8)],'Epson FC-135_E_Ver2.0 p4: centers2.5, lands1.0x1.8. Do not route patterns in central1.5x1.8 shaded region. Max body3.3x1.6x.9mm')
 # The stock U.FL library contains a 32-layer keepout. pcbnew trims it to six
 # layers on import, which creates a false library-mismatch warning. Preserve
 # identical copper/pads and prohibit routing on ALL six actual copper layers.
 stock=parse((Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'Connector_Coaxial.pretty/U.FL_Hirose_U.FL-R-SMT-1_Vertical.kicad_mod').read_text())
 stock[1]='Hirose_UFL_R_SMT1_6Cu'
 zone=children(stock,'zone')[0]
 child(zone,'layers')[:]=['layers','F.Cu','B.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu']
 child(stock,'descr')[1]+='; local adaptation: keepout covers all six physical copper layers, original pads unchanged'
 raw=(Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'Connector_Coaxial.pretty/U.FL_Hirose_U.FL-R-SMT-1_Vertical.kicad_mod').read_text()
 raw=raw.replace('(footprint "U.FL_Hirose_U.FL-R-SMT-1_Vertical"','(footprint "Hirose_UFL_R_SMT1_6Cu"',1)
 raw=re.sub(r'(\(zone\b[\s\S]*?\(layers)[\s\S]*?\)',r'\1 "F.Cu" "B.Cu" "In1.Cu" "In2.Cu" "In3.Cu" "In4.Cu")',raw,count=1)
 (fp/'Hirose_UFL_R_SMT1_6Cu.kicad_mod').write_text(raw)
 # Epson explicitly forbids circuit patterns between the two lands. Add a
 # component-side copper/track/via keepout rather than relying only on a note.
 crystal_raw=(fp/'Epson_FC135.kicad_mod').read_text()
 keep=copy.deepcopy(zone)
 child(keep,'layers')[:]=['layers','F.Cu']
 keep[:]=[e for e in keep if not (isinstance(e,list) and e and e[0]=='uuid')]
 child(child(keep,'polygon'),'pts')[:]=['pts',['xy','-.75','-.9'],['xy','.75','-.9'],['xy','.75','.9'],['xy','-.75','.9']]
 keep_text=emit(keep)
 for token in ('edge','not_allowed','allowed'):keep_text=keep_text.replace('"'+token+'"',token)
 (fp/'Epson_FC135.kicad_mod').write_text(crystal_raw.rsplit(')',1)[0]+keep_text+')\n')

 nets={p[0]:None for p in [(r+c,) for r,cols in PAD_ROWS.items() for c in cols]}
 for n in GROUNDS:nets[n]='GND'
 nets.update({'A4':'GNSS_RTC_I','A5':'GNSS_RTC_O','B1':'GNSS_3V3','B9':'GNSS_RF_IN','D2':'GNSS_D2_E2','E2':'GNSS_D2_E2','F9':'GNSS_RESERVED_F9','G7':'GNSS_RESERVED_G7','G1':'GNSS_TX_3V3','H1':'GNSS_RX_3V3','J4':'GNSS_3V3','J5':'GNSS_BACKUP'})
 names={'A4':'RTC_I','A5':'RTC_O','A6':'EXTINT','A7':'TIMEPULSE','B1':'VCC','B9':'RF_IN','C4':'RESET_N','C6':'VCC_RF','C7':'SAFEBOOT_N','D1':'SDA','E1':'SCL','F7':'PIO6','G1':'TX','H1':'RX','H9':'LNA_EN','J4':'V_IO','J5':'V_BCKP','J6':'VIO_SEL'}
 kinds={'B1':'power_in','J4':'power_in','J5':'power_in','G1':'output','H1':'input','C6':'power_out','C4':'input','C7':'input','A6':'input','A7':'output','H9':'output','D1':'bidirectional','E1':'input','F7':'bidirectional','J6':'input'}
 custom['RehberGNSS:MIA_M10Q']=box_symbol('RehberGNSS:MIA_M10Q',[(n,'GND' if n in GROUNDS else names.get(n,'Reserved'),kinds.get(n,'passive')) for n in nets])
 custom['RehberGNSS:TXU0202DTT']=box_symbol('RehberGNSS:TXU0202DTT',[(1,'B2','input'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'A2Y','output'),(5,'A1','input'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'B1Y','output')])
 custom['RehberGNSS:TPS22992RXP']=box_symbol('RehberGNSS:TPS22992RXP',[(1,'VBIAS','power_in'),(2,'VIN','power_in'),(3,'PG','open_collector'),(4,'GND','power_in'),(5,'QOD','passive'),(6,'VOUT','power_out'),(7,'CT','passive'),(8,'ON','input')])
 def add(ref,value,lib,foot,pins,group,note='',dnp=False,source=''):
  parts.append(dict(ref=ref,value=value,lib=lib,footprint=foot,pins={str(k):v for k,v in pins.items()},group=group,note=note,dnp=dnp,source=source))
 ci=ri=300
 def cap(value,net,g,note='',dnp=False):
  nonlocal ci;ci+=1;add('C'+str(ci),value,'Device:C','Capacitor_SMD:C_0402_1005Metric',{1:net,2:'GND'},g,note,dnp)
 def res(value,a,b,g,note=''):
  nonlocal ri;ri+=1;add('R'+str(ri),value,'Device:R','Resistor_SMD:R_0402_1005Metric',{1:a,2:b},g,note)
 g='gnss_receiver'
 add('U301','MIA-M10Q-00B','RehberGNSS:MIA_M10Q','RehberGNSS:MIA_M10Q_SLGA53',nets,g,'3.3V VCC/V_IO switched together; VIO_SEL NC. UART only; reset/safeboot unused. Exact orderable suffix must be checked at procurement.',source='https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf')
 res('0R','MCU_3V3','GNSS_BACKUP',g,'Backup retained only while regulated3V3 remains on; never connect4.35V cell here')
 cap('1uF 10V','GNSS_BACKUP',g,'Backup switchover bypass, short trace')
 add('#FLG301','PWR_FLAG','power:PWR_FLAG','',{1:'GNSS_BACKUP'},g,'Physically supplied through R301 from regulated MCU_3V3')
 cap('100nF 10V','GNSS_3V3',g,'At V_IO J4')
 cap('4.7uF 10V','GNSS_3V3',g,'At VCC B1; supply must tolerate100mA startup')
 res('0R','GNSS_RESERVED_F9','GND',g,'Future dual-band compatibility per manual')
 res('0R','GNSS_RESERVED_G7','GND',g,'Crystal-based variant compatibility per manual')
 add('Y301','Q13FC1350000200 32.768kHz','Device:Crystal','RehberGNSS:Epson_FC135',{1:'GNSS_RTC_I',2:'GNSS_RTC_O'},g,'u-blox recommended RTC crystal; 7pF variant, no external load capacitors. Routing keepout under center required.',source='https://download.epsondevice.com/td/pdf/app/FC-135_en.pdf')
 cap('DNP RF shunt','GNSS_RF_IN',g,'RF tuning reserve; placement near input',True)
 res('0R RF link','GNSS_RF_IN','GNSS_ANT',g,'Series matching reserve. Additional SAW may be needed beside LTE; not qualified for co-location')
 cap('DNP RF shunt','GNSS_ANT',g,'Passive antenna matching reserve',True)
 add('J301','U.FL-R-SMT-1(10)','Connector:Conn_Coaxial','RehberGNSS:Hirose_UFL_R_SMT1_6Cu',{1:'GNSS_ANT',2:'GND'},g,'KiCad stock connector candidate. Passive antenna only, no DC bias. Mated height, cable strain and actual antenna remain unqualified.',source='https://www.hirose.com/product/en/products/U.FL/U.FL-R-SMT-1%2810%29/')
 g='gnss_power_uart'
 add('U302','TPS22992RXPR','RehberGNSS:TPS22992RXP','RehberPower:TI_RXP0008A_TPS22992',{1:'MCU_3V3',2:'MCU_3V3',3:'GNSS_PG',4:'GND',5:'GNSS_QOD',6:'GNSS_3V3',7:'GNSS_CT',8:'GNSS_EN'},g,'PG reports pass-FET gate readiness, NOT rail voltage. Standard part has no S-variant short-circuit limit.',source='https://www.ti.com/lit/ds/symlink/tps22992.pdf')
 cap('1uF 10V','MCU_3V3',g,'At load-switch VIN/VBIAS')
 cap('2.2nF 50V C0G','GNSS_CT',g,'CT can reach15V; manufacturer recommends>=30V rating. Validate ramp25..35000us/V at3.3V VBIAS;5V formula is not qualification.')
 res('100R','GNSS_QOD','GNSS_3V3',g,'Quick discharge after IO isolated')
 add('U303','TXU0202DTTR','RehberGNSS:TXU0202DTT','RehberGNSS:TI_DTT0008A_TXU0202',{1:'GNSS_TX_3V3',2:'GND',3:'MCU_3V3',4:'GNSS_RX',5:'GNSS_TX',6:'GNSS_IO_EN',7:'GNSS_3V3',8:'GNSS_RX_3V3'},g,'A1->B1Y MCU TX; B2->A2Y receiver TX. OE low before ramp/off. VCC isolation and Ioff required.',source='https://www.ti.com/lit/ds/symlink/txu0202.pdf')
 cap('100nF 10V','MCU_3V3',g,'At translator VCCA')
 cap('100nF 10V','GNSS_3V3',g,'At translator VCCB')
 res('100k','GNSS_RX','MCU_3V3',g,'MCU RX idle high when isolated')
 res('100k','GNSS_RX_3V3','GNSS_3V3',g,'Receiver RX idle high referenced only to switched supply')
 return ['gnss_receiver','gnss_power_uart']
