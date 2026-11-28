import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native standalone fixed-side power/UART circuit proposal; never merge full board silently."""
from pathlib import Path
import os,json,shutil,subprocess,copy,xml.etree.ElementTree as E,hashlib,csv
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-bridge-power-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import write_sheet,ident,box_symbol
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/slider-feedback-circuit';O=R/'hardware/v10/research/camera-window-interlock';O.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists(),'Frozen: new revision required'
name='rehber-camera-window-interlock';rootid=ident(name+'/root');sid=ident(name+'/sheet');lib=O/'BridgePower.pretty';lib.mkdir(exist_ok=True)
borrow={
'TXU0202':S/'project-libraries/RehberGNSS.pretty/TI_DTT0008A_TXU0202.kicad_mod',
'R0201':S/'RehberVitalsResistor.pretty/Vishay_CRCW0201.kicad_mod',
'C100n':S/'project-libraries/RehberCompact.pretty/TDK_C0603_0201_REVIEW.kicad_mod',
'C4u7':S/'project-libraries/RehberLdoCaps.pretty/TDK_C1005_4u7_10V_REVIEW.kicad_mod'}
fps={}
for key,path in borrow.items():
 assert path.is_file(),path
 
 shutil.copyfile(path,lib/path.name);fps[key]='BridgePower:'+path.stem
# TI YBH0006-C02, drawing4226594/A03/2021; visually checked pp4,21-23.
# A1 upper left is the TOP/land view; package bottom view is mirrored in PDF.
stem='TI_YBH0006C02_TPS22950_REVIEW'
lines=[f'(footprint "{stem}" (version 20241229) (generator "rehber") (layer "F.Cu") (attr smd)',
'(descr "TI TPS22950 RevB pp21-23:Cu.20 circles,paste.21roundsquareR.05,pitch.4;maskradial.025 project;unqualified assembly")',
'(property "Reference" "REF**" (at 0 -1.2) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',
'(fp_rect (start -.363 -.563) (end .363 .563) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
'(fp_rect (start -.65 -.85) (end .65 .85) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
'(fp_circle (center -.48 -.62) (end -.43 -.62) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))']
for row,y in zip('ABC',[-.4,0,.4]):
 for col,x in [('1',-.2),('2',.2)]:
  lines.append(f'(pad "{row+col}" smd circle (at {x} {y}) (size .2 .2) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
  lines.append(f'(pad "" smd roundrect (at {x} {y}) (size .21 .21) (layers "F.Paste") (roundrect_rratio .2380952381))')
(lib/(stem+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n');fps['TPS22950']='BridgePower:'+stem

# TPS3703 DSE0006A4220552/B01/2024, localPDFpp37-39 visually reviewed.
# SIX pads, NO central exposed pad. Pad1 extended inward, other five.7x.25.
stem='TI_DSE0006A_TPS3703_SOURCE_REVIEW'
lines=[f'(footprint "{stem}" (version 20241229) (generator "rehber") (layer "F.Cu") (attr smd)',
'(descr "TI TPS3703 RevB DSE0006A4220552/B01/2024 pp37-39:6pads,noEP;Cu pin1=.8x.25 others.7x.25,R.05;maskleftSMD-.025,rightNSMD+.025 project allowances;assemblypending")',
'(property "Reference" "REF**" (at 0 -1.4) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',
'(fp_rect (start -.775 -.775) (end .775 .775) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
'(fp_rect (start -1.2 -1.05) (end 1.2 1.05) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
for number,x,y,w in [('1',-.55,-.5,.8),('2',-.6,0,.7),('3',-.6,.5,.7),('4',.6,.5,.7),('5',.6,0,.7),('6',.6,-.5,.7)]:
 margin=-.025 if number in ['1','2','3']else.025
 lines.append(f'(pad "{number}" smd roundrect (at {x} {y}) (size {w} .25) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio .2) (solder_mask_margin {margin}) (solder_paste_margin 0))')
(lib/(stem+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n');fps['MONITOR']='BridgePower:'+stem

# Interface contact groups are project reservations, NOT selected connectors.
for count in [4,8]:
 stem=f'INTERFACE_{count}PAD_UNQUALIFIED';lines=[f'(footprint "{stem}" (version 20241229) (generator "rehber") (layer "F.Cu") (attr smd)',f'(descr "Unqualified project interface pads;not a connector selection;not final flex contacts")',f'(property "Reference" "REF**" (at 0 -2) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))',f'(fp_rect (start -1 -1) (end 1 {1.5*(count-1)+1}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
 for i in range(count):lines.append(f'(pad "{i+1}" smd roundrect (at 0 {1.5*i}) (size .8 .8) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio .2))')
 (lib/(stem+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n');fps['J'+str(count)]='BridgePower:'+stem
custom={}
for key,defs in {
'SWITCH':[('A1','ON','input'),('A2','FLT_N','open_collector'),('B1','VIN','power_in'),('B2','VOUT','power_out'),('C1','GND','power_in'),('C2','ILIM','passive')],
'MONITOR':[('1','SENSE','input'),('2','VDD','power_in'),('3','CT','passive'),('4','RESET_N','open_collector'),('5','GND','power_in'),('6','MR_N','input')],
'UART_ISO':[('1','B2','input'),('2','GND','power_in'),('3','VCCA','power_in'),('4','A2Y','tri_state'),('5','A1','input'),('6','OE','input'),('7','VCCB','power_in'),('8','B1Y','tri_state')],
'R':[('1','1','passive'),('2','2','passive')], 'C':[('1','1','passive'),('2','2','passive')],
'PORT8':[(str(i),s,'passive')for i,s in enumerate(['MCU_3V3','GND','HOST_TX','HOST_RX','POWER_EN','IO_REQ','FAULT_N','IO_READY'],1)],
'PORT4':[(str(i),s,'passive')for i,s in enumerate(['BRIDGE_3V3','GND','BRIDGE_RX','BRIDGE_TX'],1)],
'FLAG':[('1','EXTERNAL_POWER_ASSUMPTION','power_out')]
}.items():custom['BridgePower:'+key]=box_symbol('BridgePower:'+key,defs)
parts=[]
def add(ref,key,value,fp,pins,mpn='',source=''):
 idx=len(parts);parts.append(dict(ref=ref,lib='BridgePower:'+key,value=value,footprint=fps.get(fp,''),pins=pins,xy=[round(round((55+85*(idx%6))/1.27)*1.27,2),round(round((40+45*(idx//6))/1.27)*1.27,2)],source=source,MPN=mpn))
add('U1701','SWITCH','TPS22950YBHR','TPS22950',{'A1':'BRIDGE_POWER_EN','A2':'BRIDGE_FAULT_N','B1':'MCU_3V3','B2':'BRIDGE_3V3','C1':'GND','C2':'BRIDGE_ILIM'},'TPS22950YBHR','https://www.ti.com/lit/ds/symlink/tps22950.pdf')
add('U1702','UART_ISO','TXU0202DTTR','TXU0202',{'1':'BRIDGE_UART_TX','2':'GND','3':'MCU_3V3','4':'UART_RX_RAW','5':'HOST_UART_TX','6':'BRIDGE_IO_READY','7':'BRIDGE_3V3','8':'UART_TX_RAW'},'TXU0202DTTR','https://www.ti.com/lit/ds/symlink/txu0202.pdf')
res=[('100k','BRIDGE_POWER_EN','GND'),('100k','BRIDGE_IO_EN','GND'),('33R','UART_TX_RAW','BRIDGE_UART_RX'),('33R','UART_RX_RAW','HOST_UART_RX'),('100k','HOST_UART_RX','MCU_3V3'),('100k','BRIDGE_UART_TX','BRIDGE_3V3'),('100k','BRIDGE_3V3','GND'),('100k','BRIDGE_UART_RX','BRIDGE_3V3')]
for i,(value,a,b)in enumerate(res,1):add('R'+str(1700+i),'R',value,'R0201',{'1':a,'2':b},'CRCW0201100KFKED'if value=='100k'else'CRCW020133R0FKED')
for i,(value,net,fp,mpn)in enumerate([('4.7u','MCU_3V3','C4u7','C1005X5R1A475K050BC'),('4.7u','BRIDGE_3V3','C4u7','C1005X5R1A475K050BC'),('100n','MCU_3V3','C100n','C0603X5R1A104K030BC'),('100n','BRIDGE_3V3','C100n','C0603X5R1A104K030BC')],1):add('C'+str(1700+i),'C',value,fp,{'1':net,'2':'GND'},mpn)
add('J1701','PORT8','HOST interface reservation','J8',dict(zip(map(str,range(1,9)),['MCU_3V3','GND','HOST_UART_TX','HOST_UART_RX','BRIDGE_POWER_EN','BRIDGE_IO_REQUEST','BRIDGE_FAULT_N','BRIDGE_IO_READY'])))
add('J1702','PORT4','MOVING interface reservation','J4',dict(zip(map(str,range(1,5)),['BRIDGE_3V3','GND','BRIDGE_UART_RX','BRIDGE_UART_TX'])))
add('R1709','R','2.21k 1% / provisional ILIM','R0201',{'1':'BRIDGE_ILIM','2':'GND'},'CRCW02012K21FKED')
add('R1710','R','100k / fault pullup','R0201',{'1':'BRIDGE_FAULT_N','2':'MCU_3V3'},'CRCW0201100KFKED')
add('U1703','MONITOR','TPS3703A5330DSER','MONITOR',{'1':'BRIDGE_3V3','2':'MCU_3V3','3':None,'4':'BRIDGE_IO_READY','5':'GND','6':'BRIDGE_IO_REQUEST'},'TPS3703A5330DSER','https://www.ti.com/lit/ds/symlink/tps3703.pdf')
add('R1711','R','100k / READY pullup','R0201',{'1':'BRIDGE_IO_READY','2':'MCU_3V3'},'CRCW0201100KFKED')
add('R1712','R','1k / provisional MR pulldown','R0201',{'1':'BRIDGE_IO_REQUEST','2':'GND'},'CRCW02011K00FKED')
add('C1705','C','100n / monitor','C100n',{'1':'MCU_3V3','2':'GND'},'C0603X5R1A104K030BC')
parts=[p for p in parts if p['ref']not in ['U1704','R1702','C1706']]
for i,net in enumerate(['MCU_3V3','GND'],1):add('#FLG'+str(i),'FLAG','External supply assumption','',{'1':net})
for idx,part in enumerate(parts):
 part['xy']=[round(round((55+85*(idx%6))/1.27)*1.27,2),round(round((40+45*(idx//6))/1.27)*1.27,2)]
# Compact passives on the drawing while leaving vendor-numbered ICs explicit.
for key in ['R','C']:
 obj=custom['BridgePower:'+key];body=children(obj,'symbol')[0];body[2:]=[['rectangle',['start','-2.54','1.27'],['end','2.54','-1.27'],['stroke',['width','.254'],['type','default']],['fill',['type','background']]]]
 for i,pin in enumerate(children(children(obj,'symbol')[1],'pin')):child(pin,'at')[1]='-7.62'if i==0 else'7.62'
notes=['FIXED-SIDE CAMERA BRIDGE POWER/UART PROPOSAL: no ESP32/camera circuit, no GPIO/ADC binding, no manufacturing release.',
'J1701/J1702 are project contact reservations, not qualified physical connectors. Four moving functional nets only; actual cable/returns unselected.',
'OE LOW before switch OFF. Both controls default LOW via100k. HOST_RX pullup usesMCU3V3; bridge-side pullups useONLY switched3V3.',
'TPS22950 auto-retry,current limit:2.21k gives500mAtyp(380..620mAat datasheet test conditions),NOT500mA guaranteed source capacity. FLT is not PG.',
'50x55mm staging fixture,NOTwearablePCB;TPS3703A5330:UV+OV,CTopen7..13ms;MRLOW blocksOE. No permanentpowercut latch implemented.']
notes.append('WINDOW+MR interlock: RESET_N directly drives OE and hostREADY;NO separateAND,NO OE pulldown;MR internalpullup100kTYP,1kdefaultPDnotqualified.')
write_sheet(O/'power-uart.kicad_sch',name,rootid,sid,parts,custom,notes)
f=O/'power-uart.kicad_sch';f.write_text(f.read_text().replace('(paper \"A3\")','(paper \"A2\")'))
# Add procurement metadata after schematic writer, before native export.
f=O/'power-uart.kicad_sch';doc=parse(f.read_text())
for obj in children(doc,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference');part=next(p for p in parts if p['ref']==ref)
 for key,value in [('MPN',part['MPN']),('Qualification','proposal;unrouted;interface and whole-body fit unqualified')]:obj.append(['property',key,value,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
f.write_text(emit(doc)+'\n')
root=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{rootid}") (paper "A4")
(title_block (title "REHBER camera bridge power/UART - STANDALONE DRAFT") (rev "0.1"))
(lib_symbols)
(sheet (at 35 40) (size 110 35) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid "{sid}")
(property "Sheetname" "Fixed power and UART proposal" (at 35 39 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
(property "Sheetfile" "power-uart.kicad_sch" (at 35 76 0) (effects (font (size 1.27 1.27)) (justify left top)))
(instances (project "{name}" (path "/{rootid}" (page "2")))))
(text "Standalone partial interface. Main358-part board unchanged. No full-fit/physical proof." (at 35 95 0) (effects (font (size 1 1)) (justify left)) (uuid "{ident(name+'/note')}"))
(embedded_fonts no))'''
(O/(name+'.kicad_sch')).write_text(root)
symlib=['kicad_symbol_lib',['version','20241209'],['generator','rehber']]
for key,obj in custom.items():obj=copy.deepcopy(obj);obj[1]=key.split(':')[1];symlib.append(obj)
(O/'BridgePower.kicad_sym').write_text(emit(symlib)+'\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "BridgePower") (type "KiCad") (uri "${KIPRJMOD}/BridgePower.kicad_sym") (options "") (descr "Standalone proposal symbols")))\n')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "BridgePower") (type "KiCad") (uri "${KIPRJMOD}/BridgePower.pretty") (options "") (descr "Source-reused lands and unqualified interface pads")))\n')
pro=json.loads((S/'rehber-v25-slider-feedback.kicad_pro').read_text());pro.setdefault('erc',{})['erc_exclusions']=[]
(O/(name+'.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')
(O/(name+'.kicad_dru')).write_text('(version 1)\n# No local copper-clearance exception;YBH lands have0.2mm gap.\n')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(args,log):
 p=subprocess.run([cli,*args],capture_output=True,text=True);(O/log).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
run(['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],'netlist.log')
x=E.parse(O/'netlist.xml').getroot();comps={c.get('ref'):c for c in x.findall('./components/comp')};nodes={(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype'))for n in x.findall('./nets/net')for p in n.findall('node')}
assert len(comps)==21,len(comps)
b=pcb.BOARD();b.GetDesignSettings().SetCopperLayerCount(2)
for net in sorted(set(n[0]for n in nodes.values())):b.Add(pcb.NETINFO_ITEM(b,net))
plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
physical_index=0
for i,(ref,c)in enumerate(sorted(comps.items())):
 fpname=c.findtext('footprint').split(':')[1];f=plugin.FootprintLoad(str(lib),fpname);assert f is not None
 f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(pcb.LIB_ID('BridgePower',fpname));
 if ref.startswith('J'):xy=(4,4 if ref=='J1701' else 25)
 else:xy=(14+8*(physical_index%4),5+8*(physical_index//4));physical_index+=1
 f.SetPosition(pcb.VECTOR2I(pcb.FromMM(xy[0]),pcb.FromMM(xy[1])));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[rootid]+[u for u in c.find('sheetpath').get('tstamps').split('/')if u]+c.findtext('tstamps').split();path=pcb.KIID_PATH()
 for u in ids:path.push_back(pcb.KIID(u))
 f.SetPath(path)
 for pad in f.Pads():
  if not pad.GetNumber():continue
  net,func,typ=nodes[ref,pad.GetNumber()];pad.SetNet(b.FindNet(net));pad.SetPinFunction(func);pad.SetPinType(typ)
for a,z in [((0,0),(50,0)),((50,0),(50,55)),((50,55),(0,55)),((0,55),(0,0))]:
 e=pcb.PCB_SHAPE(b);e.SetShape(pcb.SHAPE_T_SEGMENT);e.SetStart(pcb.VECTOR2I(pcb.FromMM(a[0]),pcb.FromMM(a[1])));e.SetEnd(pcb.VECTOR2I(pcb.FromMM(z[0]),pcb.FromMM(z[1])));e.SetLayer(pcb.Edge_Cuts);e.SetWidth(pcb.FromMM(.05));b.Add(e)
label=pcb.PCB_TEXT(b);label.SetText('UNRELEASED / WINDOW + MR INTERLOCK\nNo routing or physical qualification\nNo whole-body fit or power-cut latch proof');label.SetLayer(pcb.Dwgs_User);label.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.6),pcb.FromMM(.6)));label.SetPosition(pcb.VECTOR2I(pcb.FromMM(25),pcb.FromMM(51)));b.Add(label)
b.SetFileName(str(O/(name+'.kicad_pcb')));pcb.SaveBoard(str(O/(name+'.kicad_pcb')),b)
run(['sch','export','svg','-o',str(O/'preview'),str(O/(name+'.kicad_sch'))],'svg.log')
run(['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))],'erc.log')
run(['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))],'drc.log')
with (O/'bom.csv').open('w',newline='')as out:
 w=csv.writer(out);w.writerow(['Reference','Value','MPN','Footprint','Qualification'])
 for part in parts:
  if part['ref'].startswith('#'):continue
  w.writerow([part['ref'],part['value'],part['MPN'],part['footprint'],'UNQUALIFIED proposal; interfaces not selected'if part['ref'].startswith('J')else'candidate;not whole-body placed or routed'])
(O/'build-check.json').write_text(json.dumps({'status':'NATIVE_STANDALONE_21REF_WINDOW_MR_INTERLOCK_PROPOSAL_BUILT','parts':21,'main_358_board_unchanged':True,'board_staging_outline_mm':[50,55],'not_wearable_board_outline':True,'interface_contact_reservations_not_selected_connectors':True,'native_route_tracks':len(list(b.GetTracks())),'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py',S/'rehber-v25-slider-feedback.kicad_pro',R/'hardware/v10/research/camera-protected-power/sources/tps22950.pdf',R/'hardware/v10/research/camera-protected-power/sources/tps62840.pdf',O/'sources/tps3703.pdf',*borrow.values()]},'physical_test':False,'goal_complete':False},indent=2)+'\n')
print('BUILT:21ref standalone power/UART proposal,staging PCB,no main-board modification')
