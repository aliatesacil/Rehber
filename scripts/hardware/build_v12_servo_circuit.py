#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add complete servo support nets to an independent native KiCad candidate."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil,subprocess
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
from kicad_sheet_writer import ident,box_symbol,write_sheet
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-camera-circuit';F=O/'full-candidate';F.mkdir(parents=True,exist_ok=True)
S=B/'stm32u575-usb-vbus/full-candidate';old='rehber-v11-u575-usb-vbus';name='rehber-v12-servo'
for f in S.iterdir():
 if f.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru'] or f.name in ['fp-lib-table','sym-lib-table']:
  (F/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
shutil.copytree(S/'RehberUSB.pretty',F/'RehberUSB.pretty',dirs_exist_ok=True)
shutil.copyfile(S/'RehberUSB.kicad_sym',F/'RehberUSB.kicad_sym')
custom={}
for f in F.glob('*.kicad_sch'):
 for sym in children(child(parse(f.read_text()),'lib_symbols'),'symbol'):custom.setdefault(sym[1],sym)
rootfile=F/(name+'.kicad_sch');root=parse(rootfile.read_text());rootid=child(root,'uuid')[1]
LIB=F/'RehberLid.pretty';LIB.mkdir(exist_ok=True)
assets=Path('/tmp/rehber-servo-cad-assets/usr/share/kicad/footprints');asset_records=[]
def footprint(src):
 q=assets/(src+'.kicad_mod');assert q.is_file(),q
 dest=LIB/q.name;shutil.copyfile(q,dest);asset_records.append(dict(file=str(dest.relative_to(R)),source_package='kicad-footprints9.0.2-1 Debian SHA256:d1429685d0f9675e8e5739311d7b479844c305d3925732cff2513d2850555bb4',upstream_path=src+'.kicad_mod',sha256=hashlib.sha256(q.read_bytes()).hexdigest()))
 return 'RehberLid:'+q.stem
FP={k:footprint(v)for k,v in {
 'dbv':'Package_TO_SOT_SMD.pretty/SOT-23-6','dck5':'Package_TO_SOT_SMD.pretty/SOT-353_SC-70-5','dck6':'Package_TO_SOT_SMD.pretty/SOT-363_SC-70-6',
 'dcu':'Package_SO.pretty/VSSOP-8_2.3x2mm_P0.5mm','dgk':'Package_SO.pretty/VSSOP-8_3x3mm_P0.65mm',
 'drb':'Package_SON.pretty/VSON-8-1EP_3x3mm_P0.65mm_EP1.65x2.4mm','rsv':'Package_DFN_QFN.pretty/UQFN-16_1.8x2.6mm_P0.4mm',
 'r0201':'Resistor_SMD.pretty/R_0201_0603Metric','r0805':'Resistor_SMD.pretty/R_0805_2012Metric','c0402':'Capacitor_SMD.pretty/C_0402_1005Metric','c0603':'Capacitor_SMD.pretty/C_0603_1608Metric',
 'l2016':'Inductor_SMD.pretty/L_Murata_DFE201610P'}.items()}
# TI DLA0010A has no separate EP: pin8 is the enlarged ground land, not generic DFN.
foot=['(footprint "TPS63802_DLA0010A_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "TPS63802_DLA0010A_REVIEW" (at 0 2.2 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_rect (start -1 -1.5) (end 1 1.5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -1.45 -1.8) (end 1.45 1.8) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
lands={}
for i in range(1,11):
 x=-.9 if i<=5 else .55 if i==8 else .75;y=(i-3)*.5 if i<=5 else (8-i)*.5;w=.6 if i<=5 else 1.3 if i==8 else .9
 foot.append(f'(pad "{i}" smd roundrect (at {x} {y}) (size {w} .25) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .2) (solder_mask_margin .05))');lands[str(i)]=dict(center_mm=[x,y],size_mm=[w,.25],corner_radius_mm=.05)
foot.append(')');(LIB/'TPS63802_DLA0010A_REVIEW.kicad_mod').write_text('\n'.join(foot)+'\n');FP['dla']='RehberLid:TPS63802_DLA0010A_REVIEW'
# DRB0008A differs from the generic 3x3mm VSON EP selected above: retain the
# source's 1.5x1.75mm ground land and 0.6x0.31mm lead lands, with 0.65mm pitch.
wf=['(footprint "TPS3431_DRB0008A_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "TPS3431_DRB0008A_REVIEW" (at 0 2.2 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_rect (start -1.5 -1.5) (end 1.5 1.5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -1.95 -1.8) (end 1.95 1.8) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
for i in range(1,9):
 x=-1.4 if i<=4 else 1.4;y=(i-2.5)*.65 if i<=4 else (6.5-i)*.65
 wf.append(f'(pad "{i}" smd roundrect (at {x} {y}) (size .6 .31) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .16129032258))')
wf.append('(pad "9" smd rect (at 0 0) (size 1.5 1.75) (layers "F.Cu" "F.Mask"))')
for x in [-.375,.375]:
 for y in [-.4375,.4375]:wf.append(f'(pad "" smd rect (at {x} {y}) (size .65 .725) (layers "F.Paste"))')
wf.append(')');(LIB/'TPS3431_DRB0008A_REVIEW.kicad_mod').write_text('\n'.join(wf)+'\n');FP['drb']='RehberLid:TPS3431_DRB0008A_REVIEW'
for n in [2,3]:
 s=[f'(footprint "SolderWire_1x{n}_P1.5_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',f'(property "Value" "SOLDERED_LEAD_REVIEW" (at 0 2 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))']
 for i in range(n):s.append(f'(pad "{i+1}" smd rect (at {(i-(n-1)/2)*1.5} 0) (size 1 1) (layers "F.Cu" "F.Mask"))')
 x=n*.75;s.append(f'(fp_rect (start {-x} -.8) (end {x} .8) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd")))');(LIB/f'SolderWire_1x{n}_P1.5_REVIEW.kicad_mod').write_text('\n'.join(s)+'\n');FP['j'+str(n)]=f'RehberLid:SolderWire_1x{n}_P1.5_REVIEW'
defs={
 'TPS63802_DLA':[('1','EN','input'),('2','MODE','input'),('3','AGND','power_in'),('4','FB','input'),('5','PG','open_collector'),('6','VOUT','power_out'),('7','L2','passive'),('8','GND','power_in'),('9','L1','passive'),('10','VIN','power_in')],
 'TPS22918_DBV':[('1','VIN','power_in'),('2','GND','power_in'),('3','ON','input'),('4','CT','passive'),('5','QOD','passive'),('6','VOUT','power_out')],
 'TPS3431_DRB':[('1','VDD','power_in'),('2','CWD','passive'),('3','EN','input'),('4','GND','power_in'),('5','SET1','input'),('6','WDI','input'),('7','WDO_N','open_collector'),('8','ENOUT','open_collector'),('9','EP_GND','power_in')],
 'SN74LVC1G11_DCK':[('1','A','input'),('2','GND','power_in'),('3','B','input'),('4','Y','output'),('5','VCC','power_in'),('6','C','input')],
 'SN74LVC1G08_DCK':[('1','A','input'),('2','B','input'),('3','GND','power_in'),('4','Y','output'),('5','VCC','power_in')],
 'SN74LVC1G74_DCU':[('1','CLK','input'),('2','D','input'),('3','Q_N','output'),('4','GND','power_in'),('5','Q','output'),('6','CLR_N','input'),('7','PRE_N','input'),('8','VCC','power_in')],
 'SN74LVC1G125_DCK':[('1','OE_N','input'),('2','A','input'),('3','GND','power_in'),('4','Y','tri_state'),('5','VCC','power_in')],
 'INA301A1_DGK':[('1','VS','power_in'),('2','OUT','output'),('3','LIMIT','passive'),('4','GND','power_in'),('5','RESET','input'),('6','ALERT_N','open_collector'),('7','IN_MINUS','input'),('8','IN_PLUS','input')],
 'TMAG5273A1_DBV':[('1','SCL','input'),('2','GND','power_in'),('3','TEST_GND','power_in'),('4','VCC','power_in'),('5','INT','bidirectional'),('6','SDA','bidirectional')],
 'TMUX1511_RSV':[('1','SEL1','input'),('2','S1','passive'),('3','D1','passive'),('4','SEL2','input'),('5','S2','passive'),('6','D2','passive'),('7','NC','passive'),('8','GND','power_in'),('9','D3','passive'),('10','S3','passive'),('11','SEL3','input'),('12','NC','passive'),('13','D4','passive'),('14','S4','passive'),('15','SEL4','input'),('16','VDD','power_in')],
 'Lead3':[('1','VCC','passive'),('2','GND','passive'),('3','PWM','passive')],
 'EdgeLoop2':[('1','NC_LOOP_FEED','passive'),('2','NC_LOOP_RETURN','passive')]}
for k,v in defs.items():custom['RehberLid:'+k]=box_symbol('RehberLid:'+k,v)
groups={n:[]for n in ['lid_supply','lid_interlock','lid_sense','lid_adc_isolation']}
def add(group,ref,lib,value,fp,nets,source='',height=None):
 a=groups[group];i=len(a);a.append(dict(ref=ref,lib=lib,value=value,footprint=fp,pins={str(k):v for k,v in nets.items()},xy=[round(50.8+(i%4)*88.9,5),round(38.1+(i//4)*38.1,5)],source=source,height_max_mm=height))
def ic(group,ref,typ,fp,nets,datasheet,height):add(group,ref,'RehberLid:'+typ,typ+' / CONDITIONAL',FP[fp],nets,'https://www.ti.com/lit/ds/symlink/'+datasheet+'.pdf',height)
def resistor(group,n,val,a,b,large=False):add(group,'R'+str(n),'Device:R',val,FP['r0805'if large else 'r0201'],{1:a,2:b},height=.6 if large else .26)
def cap(group,n,val,a,b,large=False):add(group,'C'+str(n),'Device:C',val,FP['c0603'if large else 'c0402'],{1:a,2:b},height=.9 if large else .6)
ic('lid_supply','U1401','TPS63802_DLA','dla',{1:'LID_REG_REQ',2:'GND',3:'GND',4:'LID_FB',5:'LID_HEALTH_N',6:'LID_REG_4V2',7:'LID_LX2',8:'GND',9:'LID_LX1',10:'SYS'},'tps63802',1)
add('lid_supply','L1401','Device:L','0.47uH DFE201612E / LAND NOT QUALIFIED',FP['l2016'],{1:'LID_LX1',2:'LID_LX2'},'https://www.ti.com/lit/ds/symlink/tps63802.pdf',1.2)
cap('lid_supply',1401,'10uF 10V / DC bias pending','SYS','GND',True)
for n in [1402,1403]:cap('lid_supply',n,'22uF 10V / DC bias pending','LID_REG_4V2','GND',True)
cap('lid_supply',1404,'100nF','SYS','GND')
resistor('lid_supply',1401,'665k 0.1%','LID_REG_4V2','LID_FB_TOP');resistor('lid_supply',1402,'8.45k 0.1%','LID_FB_TOP','LID_FB');resistor('lid_supply',1403,'91k 0.1%','LID_FB','GND');resistor('lid_supply',1404,'100k','LID_REG_REQ','GND')
ic('lid_supply','U1402','TPS22918_DBV','dbv',{1:'LID_SWITCH_IN',2:'GND',3:'LID_LATCH_Q',4:'LID_CT',5:'LID_QOD',6:'LID_SERVO_VCC'},'tps22918',1.45)
cap('lid_supply',1405,'4.7nF / inrush tune pending','LID_CT','GND');cap('lid_supply',1406,'1uF 10V','LID_SWITCH_IN','GND');cap('lid_supply',1407,'1uF 10V / servo internal cap unknown','LID_SERVO_VCC','GND')
resistor('lid_supply',1405,'100R QOD','LID_SERVO_VCC','LID_QOD');resistor('lid_supply',1406,'50mR 1% >=0.25W / Kelvin','LID_REG_4V2','LID_SWITCH_IN',True);resistor('lid_supply',1407,'100k','LID_LATCH_Q','GND')
ic('lid_interlock','U1403','TPS3431_DRB','drb',{1:'MCU_3V3',2:'LID_WD_CAP',3:'LID_RUN_REQ',4:'GND',5:'MCU_3V3',6:'LID_WDI',7:'LID_HEALTH_N',8:'LID_HEALTH_N',9:'GND'},'tps3431',1)
ic('lid_interlock','U1404','SN74LVC1G11_DCK','dck6',{1:'LID_RUN_REQ',2:'GND',3:'LID_EDGE_OK',4:'LID_COMMAND_OK',5:'MCU_3V3',6:'BUTTON_STOP'},'sn74lvc1g11',1.1)
ic('lid_interlock','U1405','SN74LVC1G08_DCK','dck5',{1:'LID_COMMAND_OK',2:'LID_HEALTH_N',3:'GND',4:'LID_CLEAR_N',5:'MCU_3V3'},'sn74lvc1g08',1.1)
ic('lid_interlock','U1406','SN74LVC1G74_DCU','dcu',{1:'LID_ARM_CLK',2:'MCU_3V3',3:'LID_LATCH_N',4:'GND',5:'LID_LATCH_Q',6:'LID_CLEAR_N',7:'MCU_3V3',8:'MCU_3V3'},'sn74lvc1g74',.96)
ic('lid_interlock','U1407','SN74LVC1G125_DCK','dck5',{1:'LID_LATCH_N',2:'LID_PWM_RAW',3:'GND',4:'LID_PWM_BUF',5:'MCU_3V3'},'sn74lvc1g125',1.1)
cap('lid_interlock',1408,'100pF C0G 5%','LID_WD_CAP','GND')
for n in range(1409,1414):cap('lid_interlock',n,'100nF','MCU_3V3','GND')
for n,a,b,val in [(1408,'MCU_3V3','LID_HEALTH_N','100k'),(1409,'LID_RUN_REQ','GND','100k'),(1410,'LID_ARM_CLK','GND','100k'),(1411,'LID_WDI','GND','100k'),(1412,'LID_EDGE_OK','GND','100k'),(1413,'LID_PWM_BUF','LID_PWM','100R'),(1414,'LID_PWM','GND','10k'),(1415,'LID_PWM_RAW','GND','100k')]:resistor('lid_interlock',n,val,a,b)
ic('lid_sense','U1408','INA301A1_DGK','dgk',{1:'LID_REG_4V2',2:'LID_I_OUT',3:'LID_ILIMIT',4:'GND',5:'GND',6:'LID_HEALTH_N',7:'LID_SWITCH_IN',8:'LID_REG_4V2'},'ina301',1.1)
ic('lid_sense','U1409','TMAG5273A1_DBV','dbv',{1:'PWR_SCL',2:'GND',3:'GND',4:'MCU_3V3',5:None,6:'PWR_SDA'},'tmag5273',1.45)
cap('lid_sense',1414,'100nF','LID_REG_4V2','GND');cap('lid_sense',1415,'100nF','MCU_3V3','GND')
resistor('lid_sense',1416,'4.99k 0.1% / provisional 0.3992A','LID_ILIMIT','GND')
for a,b,n in [('LID_I_OUT','LID_CURRENT_DIV',1417),('LID_REG_4V2','LID_REG_DIV',1419),('LID_SERVO_VCC','LID_POST_DIV',1421)]:
 resistor('lid_sense',n,'10k 0.1%'if n==1417 else '100k 0.1%',a,b);resistor('lid_sense',n+1,'10k 0.1%'if n==1417 else '100k 0.1%',b,'GND')
for n,net in [(1416,'LID_CURRENT_DIV'),(1417,'LID_REG_DIV'),(1418,'LID_POST_DIV')]:cap('lid_sense',n,'10nF',net,'GND')
ic('lid_adc_isolation','U1410','TMUX1511_RSV','rsv',{1:'LID_ADC_EN',2:'LID_CURRENT_DIV',3:'ADC_LID_CURRENT',4:'LID_ADC_EN',5:'LID_REG_DIV',6:'ADC_LID_REG',7:None,8:'GND',9:'ADC_LID_POST',10:'LID_POST_DIV',11:'LID_ADC_EN',12:None,13:'GND',14:'GND',15:'GND',16:'MCU_3V3'},'tmux1511',.55)
cap('lid_adc_isolation',1419,'100nF','MCU_3V3','GND');resistor('lid_adc_isolation',1423,'100k','LID_ADC_EN','GND')
for ref,typ,fp,nets in [('J1401','Lead3','j3',{1:'LID_SERVO_VCC',2:'GND',3:'LID_PWM'}),('J1402','EdgeLoop2','j2',{1:'MCU_3V3',2:'LID_EDGE_OK'})]:add('lid_adc_isolation',ref,'RehberLid:'+typ,typ+' / lead height and strain relief pending',FP[fp],nets,height=None)
# Discharge MCU-side isolated ADC nodes so disabled measurements cannot masquerade as valid.
for n,net in [(1424,'ADC_LID_CURRENT'),(1425,'ADC_LID_REG'),(1426,'ADC_LID_POST')]:resistor('lid_adc_isolation',n,'1M / no valid sample when isolation off',net,'GND')
custom['RehberLid:PowerThroughShunt']=box_symbol('RehberLid:PowerThroughShunt',[('1','PowerThroughShunt','power_out')])
add('lid_supply','#FLG1401','RehberLid:PowerThroughShunt','Power via R1406 / supplied by U1401','',{1:'LID_SWITCH_IN'})
allocation={'C11':('PB4','LID_PWM_RAW','TIM3_CH1 AF2'),'D10':('PB3','LID_REG_REQ','GPIO'),'D12':('PB5','LID_RUN_REQ','GPIO'),'E7':('PC10','LID_ARM_CLK','GPIO'),'A3':('PC11','LID_WDI','GPIO'),'B4':('PC12','LID_HEALTH_N','GPIO input'),'A5':('PD2','LID_LATCH_Q','GPIO input'),'G13':('PC3','LID_EDGE_OK','GPIO input'),'F14':('PC0','ADC_LID_CURRENT','ADC1_IN1'),'G15':('PC1','ADC_LID_REG','ADC1_IN2'),'F12':('PC2','ADC_LID_POST','ADC1_IN3'),'G9':('PC5','LID_ADC_EN','GPIO')}
t=parse((F/'mcu_core.kicad_sch').read_text())
for ball,(gpio,net,fn) in allocation.items():
 nc=[a for a in children(t,'no_connect')if child(a,'uuid')[1]==ident('U201'+ball+'nc')];assert len(nc)==1,ball;x,y=map(float,child(nc[0],'at')[1:3]);t.remove(nc[0]);ex=x-3.81
 t += [['wire',['pts',['xy',str(x),str(y)],['xy',str(ex),str(y)]],['stroke',['width','0'],['type','default']],['uuid',ident('U201'+ball+'w')]],['global_label',net,['shape','input'],['at',str(ex),str(y),'180'],['effects',['font',['size','.9','.9']],['justify','right']],['uuid',ident('U201'+ball+'l')]]]
(F/'mcu_core.kicad_sch').write_text(emit(t)+'\n')
notes={g:['SERVO SUPPORT CANDIDATE - not qualified or physically tested; full placement/routing pending.']for g in groups}
notes['lid_supply']+=['SYS input; regulated nominal4.2003V. All effective capacitance/current/thermal conditions pending.','DFE201612E recommended body2x1.6x1.2mm; DFE201610P land used for review only: manufacturer mating validation missing.']
notes['lid_interlock']+=['CLR_N = RUN_REQ & EDGE_OK & BUTTON_STOP & HEALTH_N. Q only re-arms on explicit ARM_CLK rising edge.','HEALTH_N wired open-drain: converter PG, watchdog WDO/ENOUT, INA301 ALERT. No auto-restart after fault.','Watchdog ENOUT keeps clear asserted for170..230ms after RUN rises; nonblocking readiness required before ARM.']
notes['lid_sense']+=['INA301 transparent mode; external flip-flop latches faults. 0.3992A is provisional electrical trip, NOT pinch force.','Hall I2C address0x35; INT unused/NC; mask interrupts in firmware. Magnet, angle calibration and initialization missing.']
notes['lid_adc_isolation']+=['TMUX1511 blocks supply-off backfeed up to3.6V; divided source inputs max2.75V for5.5V rail.','NC contact loop opening/wire break drives EDGE_OK low. Actual contact edge design/force/coverage pending.','ADC after1M pulldown: voltage gain nominal1/(2+Rtop/1M); calibration and settling time must account for load.']
sheetids={}
for i,(g,parts)in enumerate(groups.items()):
 sid=ident('servo-'+g+'-sheet');sheetids[g]=sid
 root.append(['sheet',['at','309',str(196+i*26)],['size','91','20'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname',g,['at','309',str(194+i*26),'0'],['effects',['font',['size','1','1']],['justify','left','bottom']]],['property','Sheetfile',g+'.kicad_sch',['at','309',str(218+i*26),'0'],['effects',['font',['size','1','1']],['justify','left','top']]],['instances',['project',name,['path','/'+rootid,['page',str(29+i)]]]]])
 write_sheet(F/(g+'.kicad_sch'),name,rootid,sid,parts,custom,notes[g])
rootfile.write_text(re.sub(r'\(page (\d+)\)',r'(page "\1")',emit(root))+'\n')
table=parse((F/'fp-lib-table').read_text());table.append(['lib',['name','RehberLid'],['type','KiCad'],['uri','${KIPRJMOD}/RehberLid.pretty'],['options',''],['descr','Servo support conditional footprints']]);(F/'fp-lib-table').write_text(emit(table)+'\n')
symbols=[]
for libid,sym in custom.items():
 if libid.startswith('RehberLid:'):
  copy_sym=copy.deepcopy(sym);copy_sym[1]=libid.split(':')[1];symbols.append(copy_sym)
(F/'RehberLid.kicad_sym').write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],*symbols])+'\n')
table=parse((F/'sym-lib-table').read_text());table.append(['lib',['name','RehberLid'],['type','KiCad'],['uri','${KIPRJMOD}/RehberLid.kicad_sym'],['options',''],['descr','Source pin maps for servo support']]);(F/'sym-lib-table').write_text(emit(table)+'\n')
b=p.LoadBoard(str(B/'servo-camera-inside/kicad-review'/(old+'.kicad_pcb')));existing={f.GetReference():f for f in b.GetFootprints()};parts=[c for group in groups.values()for c in group if not c['ref'].startswith('#')]
assert len(existing)==252 and not set(existing)&{c['ref']for c in parts}
def physical(f):return (f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),sorted((q.GetNumber(),q.GetPosition().x,q.GetPosition().y,q.GetSize().x,q.GetSize().y)for q in f.Pads()))
oldphysics={ref:physical(f)for ref,f in existing.items()};oldnets={(ref,q.GetNumber()):q.GetNetname()for ref,f in existing.items()for q in f.Pads()}
for net in {v for c in parts for v in c['pins'].values()if v is not None}|{v[1]for v in allocation.values()}:
 if b.FindNet(net)is None:b.Add(p.NETINFO_ITEM(b,net))
for pad in existing['U201'].Pads():
 if pad.GetNumber()in allocation:pad.SetNet(b.FindNet(allocation[pad.GetNumber()][1]))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,c in enumerate(parts):
 f=plugin.FootprintLoad(str(LIB),c['footprint'].split(':')[1]);assert f is not None,c
 f.SetReference(c['ref']);f.SetValue(c['value']);f.SetFPID(p.LIB_ID(*c['footprint'].split(':')));f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetPosition(p.VECTOR2I(p.FromMM(165+(i%8)*9),p.FromMM(145+(i//8)*9)));b.Add(f)
 path=p.KIID_PATH();g=next(k for k,v in groups.items()if c in v)
 for u in [rootid,sheetids[g],ident(c['ref'])]:path.push_back(p.KIID(u))
 f.SetPath(path);numbers={q.GetNumber()for q in f.Pads()if q.GetNumber()};assert numbers==set(c['pins']), (c['ref'],numbers,set(c['pins']))
 for pad in f.Pads():
  if not pad.GetNumber():continue # Preserve unnumbered mask/paste apertures, never give them a net.
  net=c['pins'][pad.GetNumber()]
  if net is not None:pad.SetNet(b.FindNet(net))
assert all(physical(existing[ref])==v for ref,v in oldphysics.items())
for (ref,pad),net in oldnets.items():
 if ref=='U201'and pad in allocation:continue
 assert next(q for q in existing[ref].Pads()if q.GetNumber()==pad).GetNetname()==net,(ref,pad)
# True footprint rule area on F.Cu; tracks/vias/pours remain allowed under mechanical bay.
z=p.ZONE(b);z.SetLayer(p.F_Cu);z.SetIsRuleArea(True);z.SetDoNotAllowFootprints(True);z.SetDoNotAllowTracks(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowCopperPour(False);z.SetDoNotAllowPads(False);poly=z.Outline();poly.NewOutline()
for x,y in [(102.3,101.9),(124.5,101.9),(124.5,117.9),(102.3,117.9)]:poly.Append(p.FromMM(x),p.FromMM(y))
b.Add(z);p.SaveBoard(str(F/(name+'.kicad_pcb')),b)
spec=dict(stage='servo-camera-circuit',new_parts=parts,added_parts=len(parts),total_native_parts=252+len(parts),MCU_allocation={k:dict(GPIO=v[0],net=v[1],function=v[2])for k,v in allocation.items()},previous_252_physical_parts_preserved=True,previous_assigned_pin_nets_preserved=True,new_front_footprint_rule_area_mm=[2.3,1.9,24.5,17.9],regulator_output_nominal_V=.5*(1+(665000+8450)/91000),provisional_current_trip_A=80e-6*4990/(20*.05),watchdog_nominal_ms=77.4*.1+55,watchdog_max_ms_with_cap_5pct=(77.4*.105+55)*1.095,watchdog_enable_ready_delay_ms=[170,230],ADC_power_off_isolation=True,ADC_divider_load_calibration_required=True,physical_test=False,firmware_bound=False,full_fit_proven=False,manufacturing_qualified=False,goal_complete=False)
(O/'circuit-spec.json').write_text(json.dumps(spec,indent=2)+'\n');(O/'footprint-sources.json').write_text(json.dumps(dict(official_KiCad_package_assets=asset_records,TPS63802_DLA_land_source='TI datasheetSLVSEU9D page36 DLA0010A example; visually inspected; pin8 enlarged and NO separate thermal pad',TPS63802_lands=lands,stencil_assembly_qualified=False,inductor_land_qualified=False),indent=2)+'\n')
print('New native candidate:',252+len(parts),'parts;',len(parts),'added;',len(allocation),'previously NC MCU pins assigned. Source/support circuits integrated;full placement/firmware/physical qualification pending.')
