import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate native SiP+46camera transition assembly; never mutate main PCB."""
from pathlib import Path
import os,sys,copy,json,hashlib,shutil,subprocess,csv,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('KICAD_STOCK_DATA_HOME','/tmp/rehber-build-tools/kicad/usr/share/kicad')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-moving-camera-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet,box_symbol,q
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/serial-bridge-host-circuit';P=R/'hardware/v10/research/pico1-candidate';O=R/'hardware/v10/research/moving-camera-circuit';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
name='rehber-moving-camera';lib=O/'MovingBridge.pretty';lib.mkdir(exist_ok=True);(O/'symbols').mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();inputs={Path(__file__),R/'scripts/common/kicad_sexpr.py',R/'scripts/common/kicad_sheet_writer.py'}
read=lambda p:(inputs.add(p),p.read_text())[1]
rootid=ident(name+'/root');sourceRoot=child(parse(read(S/'rehber-v26-serial-bridge-host.kicad_sch')),'uuid')[1]
xml=E.fromstring(read(S/'netlist.xml'));comps={c.get('ref'):c for c in xml.findall('./components/comp')};nodes={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net')for p in n.findall('node')}
selected={ref for ref,c in comps.items()if c.find('sheetpath').get('names').startswith('/camera_')};assert len(selected)==46
fpTables={}
for base in [S,P]:
 table=parse(read(base/'fp-lib-table'));fpTables[base]={child(v,'name')[1]:Path(child(v,'uri')[1].replace('${KIPRJMOD}',str(base))).resolve() for v in children(table,'lib')}
fpSources={};fpMap={};allSymbols={};parts=[]
def borrow(base,old):
 key=(str(base),old)
 if key in fpMap:return fpMap[key]
 ln,short=old.split(':');src=fpTables[base][ln]/(short+'.kicad_mod');text=read(src);new=ln+'__'+short;dest=lib/(new+'.kicad_mod')
 # Only the footprint name token changes. Native geometry is preserved verbatim.
 import re
 text,count=re.subn(r'^(\(footprint\s+)("(?:\\.|[^"\\])*"|[^\s()]+)',lambda m:m[1]+q(new),text,count=1);assert count==1
 dest.write_text(text);fpSources[new]={'source':str(src.relative_to(R)),'source_SHA256':sha(src),'copied_SHA256':sha(dest)};fpMap[key]='MovingBridge:'+new;return fpMap[key]
rename={'MCU_3V3':'BRIDGE_3V3','PWR_SDA':'BRIDGE_CAM_SDA','PWR_SCL':'BRIDGE_CAM_SCL'}
for ref in sorted(selected):
 c=comps[ref];pins={pin:(None if net.startswith('unconnected-')else rename.get(net,net))for (r,pin),net in nodes.items()if r==ref};fields={f.get('name'):f.text for f in c.findall('./fields/field')}
 parts.append({'ref':ref,'value':c.findtext('value'),'footprint':borrow(S,c.findtext('footprint')),'pins':pins,'MPN':fields.get('MPN',''),'source':c.findtext('datasheet')or'','group':c.find('sheetpath').get('names').strip('/'),'origin':'retained_camera46'})
sheets=[]
for group in sorted({p['group']for p in parts}):
 path=S/(group+'.kicad_sch');doc=parse(read(path));sid=comps[next(p['ref']for p in parts if p['group']==group)].find('sheetpath').get('tstamps').strip('/')
 for obj in children(doc,'symbol'):
  ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference');part=next(p for p in parts if p['ref']==ref)
  next(v for v in children(obj,'property')if v[1]=='Footprint')[2]=part['footprint']
  for project in children(child(obj,'instances'),'project'):
   project[1]=name
   for pa in children(project,'path'):pa[1]=pa[1].replace(sourceRoot,rootid)
 for label in children(doc,'global_label'):label[1]=rename.get(label[1],label[1])
 for symbol in children(child(doc,'lib_symbols'),'symbol'):
  if symbol[1]in allSymbols:assert emit(symbol)==emit(allSymbols[symbol[1]])
  allSymbols[symbol[1]]=copy.deepcopy(symbol)
 (O/path.name).write_text(emit(doc)+'\n');sheets.append((group,path.name,sid))
# Reuse reviewed pin-numbered SiP symbol, including NC/in-package flash terminals.
pico=parse(read(P/'mcu_core.kicad_sch'));sip=next(v for v in children(child(pico,'lib_symbols'),'symbol')if v[1]=='RehberPico:ESP32_S3_PICO_1_N8R2');allSymbols[sip[1]]=copy.deepcopy(sip)
for key,count in [('MOVING_PORT4',4),('SERVICE_PORT8',8)]:allSymbols['MovingBridge:'+key]=box_symbol('MovingBridge:'+key,[(str(i),'CONTACT'+str(i),'passive')for i in range(1,count+1)])
allSymbols['MovingBridge:FLAG']=box_symbol('MovingBridge:FLAG',[('1','SUPPLY_ASSUMED','power_out')])
# Explicit GPIO-to-package transposition from Espressif Table2-1; N8R2 only.
gpio={0:5,1:6,2:7,3:8,4:9,5:10,6:11,7:12,8:13,9:14,10:15,11:16,12:17,13:18,14:19,15:21,16:22,17:23,18:24,19:25,20:26,21:27,33:38,34:39,35:40,36:41,37:42,38:43,39:44,40:45,41:47,42:48,43:49,44:50,45:51,46:52,47:37,48:36}
pins={str(n):None for n in range(1,58)}
for n in [2,3,20,46,55,56]:pins[str(n)]='BRIDGE_3V3'
pins['4']='BRIDGE_CHIP_PU';pins['57']='GND'
signals={**{4+i:'CAM_D'+str(i)for i in range(8)},12:'CAM_XCLK',13:'CAM_PCLK',14:'CAM_VSYNC',15:'CAM_HREF',16:'BRIDGE_CAM_SDA',17:'BRIDGE_CAM_SCL',18:'CAM_RESET_N_CMD',21:'CAM_PWDN_CMD',38:'BRIDGE_UART_TX',39:'BRIDGE_UART_RX',40:'CAM_CORE_EN',41:'CAM_ANALOG_EN',42:'CAM_IO_EN',0:'BRIDGE_BOOT_N',3:'BRIDGE_STRAP3',19:'BRIDGE_USB_DM',20:'BRIDGE_USB_DP',43:'BRIDGE_ROM_TX',44:'BRIDGE_ROM_RX',45:'BRIDGE_STRAP45',46:'BRIDGE_STRAP46'}
for g,net in signals.items():pins[str(gpio[g])]=net
core=[]
def add(ref,libid,value,fp,pins,mpn='',source='',origin='new_bridge'):
 core.append({'ref':ref,'lib':libid,'value':value,'footprint':fp,'pins':pins,'MPN':mpn,'source':source,'group':'bridge_core','origin':origin})
add('U1801',sip[1],'ESP32-S3-PICO-1-N8R2',borrow(P,'RehberPico:ESP32_S3_PICO_1_N8R2_LGA57_REVIEW'),pins,'ESP32-S3-PICO-1-N8R2','https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf')
add('C1801','Device:C','22uF 10V X5R / Ceff and surge unqualified',borrow(P,'RehberPico:TDK_C1608_22uF_REVIEW'),{'1':'BRIDGE_3V3','2':'GND'},'C1608X5R1A226M080AC','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X5R1A226M080AC')
for ref,sourceRef,value,net in [('C1802','C1703','100nF 10V X5R','BRIDGE_3V3'),('C1803','C1505','1uF 25V X5R / RC candidate','BRIDGE_CHIP_PU')]:
 c=comps[sourceRef];fields={f.get('name'):f.text for f in c.findall('./fields/field')};add(ref,'Device:C',value,borrow(S,c.findtext('footprint')),{'1':net,'2':'GND'},fields.get('MPN',''),c.findtext('datasheet')or'')
res=[('10k','BRIDGE_3V3','BRIDGE_CHIP_PU'),('10k','BRIDGE_3V3','BRIDGE_BOOT_N'),('10k','BRIDGE_STRAP3','GND'),('10k','BRIDGE_STRAP45','GND'),('10k','BRIDGE_STRAP46','GND'),('100k','CAM_CORE_EN','GND'),('100k','CAM_ANALOG_EN','GND'),('100k','CAM_IO_EN','GND'),('100k','CAM_RESET_N_CMD','GND'),('100k','BRIDGE_3V3','CAM_PWDN_CMD'),('100k','CAM_XCLK','GND'),('2.2k','BRIDGE_3V3','BRIDGE_CAM_SDA'),('2.2k','BRIDGE_3V3','BRIDGE_CAM_SCL')]
for i,(value,a,b)in enumerate(res,1):add('R'+str(1800+i),'Device:R',value,borrow(S,'BridgePower:Vishay_CRCW0201'),{'1':a,'2':b},{'10k':'CRCW020110K0FKED','100k':'CRCW0201100KFKED','2.2k':'CRCW02012K20FKED'}[value],'https://www.vishay.com/docs/20052/crcw0201e3.pdf')
add('J1801','MovingBridge:MOVING_PORT4','4pad MOVING reservation / no selected flex',borrow(S,'BridgePower:INTERFACE_4PAD_UNQUALIFIED'),dict(zip(map(str,range(1,5)),['BRIDGE_3V3','GND','BRIDGE_UART_RX','BRIDGE_UART_TX'])))
# Deliberately an unqualified service contact reservation; not a selected socket.
stem='SERVICE_8PAD_UNQUALIFIED';fp=['(footprint "'+stem+'" (version 20241229) (generator "rehber") (layer "F.Cu") (attr smd)', '(descr "Unqualified bench service pads;no selected fixture/connector")','(property "Reference" "REF**" (at 0 -2) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))','(fp_rect (start -1 -1) (end 1 8) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
for i in range(8):fp.append(f'(pad "{i+1}" smd roundrect (at 0 {i}) (size .6 .6) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio .2))')
(lib/(stem+'.kicad_mod')).write_text('\n'.join(fp)+'\n)\n')
add('J1802','MovingBridge:SERVICE_PORT8','8pad SERVICE reservation / fixture unselected','MovingBridge:'+stem,dict(zip(map(str,range(1,9)),['BRIDGE_3V3','GND','BRIDGE_CHIP_PU','BRIDGE_BOOT_N','BRIDGE_ROM_TX','BRIDGE_ROM_RX','BRIDGE_USB_DM','BRIDGE_USB_DP'])))
assert len(core)==19
for i,p in enumerate(core):p['xy']=[110.49,100.33]if i==0 else [round((220+80*((i-1)%3))/1.27)*1.27,round((40+35*((i-1)//3))/1.27)*1.27]
core[-2]['xy']=[110.49,165.10];core[-1]['xy']=[110.49,190.50]
for i,net in enumerate(['BRIDGE_3V3','GND'],1):core.append({'ref':'#FLG'+str(i),'lib':'MovingBridge:FLAG','value':'SUPPLY ASSUMED','footprint':'','pins':{'1':net},'xy':[60.96 if i==1 else 160.02,224.79]})
sid=ident(name+'/core');write_sheet(O/'bridge_core.kicad_sch',name,rootid,sid,core,allSymbols,[
 'N8R2 only; UART1 GPIO38TX/39RX; core/analog/io EN candidates GPIO40/41/42. Empty native firmware profiles remain disabled.',
 '47x41x9.85mm closed body and<=60g still required;this is a separate unrouted staging board,not complete body fit.',
 '46oldcamera refs retained;only3V3/SDA/SCL boundary nets renamed. Connector/module mating and flex/returns unqualified.',
 'GPIO0/3/45/46 boot resistors,10k/1uEN RC,localI2C2k2 and safeCAM reset/PWDN/XCLK/railEN defaults are candidates only.',
 'No radio antenna:RF pinNC assumes radio not initialized;EMC/termination,bulkCeff,inrush,rail/reset/READY sequencing still unqualified.',
 'External3V3+GND flags are assumptions;currentTPS22950 minimum380mA/source headroom not qualified for this camera+SiP load.'
]);
coreDoc=parse((O/'bridge_core.kicad_sch').read_text())
for obj in children(coreDoc,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference')
 if ref.startswith('#'):continue
 part=next(p for p in core if p['ref']==ref)
 for key,value in [('MPN',part['MPN']),('Qualification','REVIEW candidate;unrouted;not body-fit or physically verified')]:obj.append(['property',key,value,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
(O/'bridge_core.kicad_sch').write_text(emit(coreDoc)+'\n')
sheets.insert(0,('Bridge core / service / local pulls','bridge_core.kicad_sch',sid));parts+= [p for p in core if not p['ref'].startswith('#')];assert len(parts)==65
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{rootid}") (paper "A4") (title_block (title "REHBER MOVING CAMERA - SEPARATE TRANSITION CANDIDATE") (rev "0.1")) (lib_symbols)']
for i,(title,file,sid)in enumerate(sheets):
 x=20+90*(i%2);y=35+45*(i//2);root.append(f'(sheet (at {x} {y}) (size 80 25) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid "{sid}") (property "Sheetname" {q(title)} (at {x} {y-1} 0) (effects (font (size 1 1)) (justify left bottom))) (property "Sheetfile" {q(file)} (at {x} {y+26} 0) (effects (font (size 1 1)) (justify left top))) (instances (project "{name}" (path "/{rootid}" (page "{i+2}")))))')
root.append(f'(text "65refs;legacy camera46 plus19 bridge parts. No route/fit/weight/physical proof. Main v26 unchanged." (at 20 235 0) (effects (font (size 1 1)) (justify left)) (uuid "{ident(name+"note")}")) (embedded_fonts no))');(O/(name+'.kicad_sch')).write_text('\n'.join(root)+'\n')
# All used symbols/footprints are local; no system library resolution required.
libs={}
for key,obj in allSymbols.items():
 ln,short=key.split(':');v=copy.deepcopy(obj);v[1]=short;libs.setdefault(ln,[]).append(v)
for ln,objects in libs.items():(O/'symbols'/(ln+'.kicad_sym')).write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','eeschema'],*objects])+'\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) '+''.join(f'(lib (name "{ln}") (type "KiCad") (uri "${{KIPRJMOD}}/symbols/{ln}.kicad_sym") (options "") (descr "Source-reused review symbols"))'for ln in sorted(libs))+')\n')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MovingBridge") (type "KiCad") (uri "${KIPRJMOD}/MovingBridge.pretty") (options "") (descr "Review lands and unqualified interfaces")))\n')
pro=json.loads(read(S/'rehber-v26-serial-bridge-host.kicad_pro'));pro.setdefault('erc',{})['erc_exclusions']=[];(O/(name+'.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')
(O/(name+'.kicad_dru')).write_text('''(version 1)
# Only the source-derived SiP internal pad pairs; conditional process, not fab acceptance.
(rule "U1801 internal SiP pads conditional0.15mm"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U1801') && B.memberOfFootprint('U1801')")
 (constraint clearance (min 0.15mm)))
''')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(args,log):
 result=subprocess.run([cli,*args],capture_output=True,text=True);(O/log).write_text(result.stdout+result.stderr);assert not result.returncode,result.stderr
run(['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],'netlist.log')
x=E.parse(O/'netlist.xml').getroot();cc={c.get('ref'):c for c in x.findall('./components/comp')};nn={(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype'))for n in x.findall('./nets/net')for p in n.findall('node')};assert len(cc)==65
board=pcb.BOARD();board.GetDesignSettings().SetCopperLayerCount(2)
for net in sorted({n[0]for n in nn.values()}):board.Add(pcb.NETINFO_ITEM(board,net))
plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
for i,(ref,c)in enumerate(sorted(cc.items())):
 short=c.findtext('footprint').split(':')[1];f=plugin.FootprintLoad(str(lib),short);assert f is not None
 f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(pcb.LIB_ID('MovingBridge',short));f.SetPosition(pcb.VECTOR2I(pcb.FromMM(15+30*(i%4)),pcb.FromMM(12+12*(i//4))));f.Reference().SetVisible(True);f.Reference().SetLayer(pcb.F_Fab);f.Reference().SetTextSize(pcb.VECTOR2I(pcb.FromMM(.7),pcb.FromMM(.7)));f.Value().SetVisible(False);board.Add(f)
 path=pcb.KIID_PATH()
 for u in [rootid]+[u for u in c.find('sheetpath').get('tstamps').split('/')if u]+c.findtext('tstamps').split():path.push_back(pcb.KIID(u))
 f.SetPath(path)
 for pad in f.Pads():
  if not pad.GetNumber():continue
  net,func,typ=nn[ref,pad.GetNumber()];pad.SetNet(board.FindNet(net));pad.SetPinFunction(func or'');pad.SetPinType(typ or'')
for a,z in [((0,0),(125,0)),((125,0),(125,220)),((125,220),(0,220)),((0,220),(0,0))]:
 e=pcb.PCB_SHAPE(board);e.SetShape(pcb.SHAPE_T_SEGMENT);e.SetStart(pcb.VECTOR2I(pcb.FromMM(a[0]),pcb.FromMM(a[1])));e.SetEnd(pcb.VECTOR2I(pcb.FromMM(z[0]),pcb.FromMM(z[1])));e.SetLayer(pcb.Edge_Cuts);e.SetWidth(pcb.FromMM(.05));board.Add(e)
caption=pcb.PCB_TEXT(board);caption.SetText('65REF / UNROUTED STAGING / MAIN BOARD UNCHANGED\n125x220mm review fixture;NOT wearable outline');caption.SetPosition(pcb.VECTOR2I(pcb.FromMM(60),pcb.FromMM(4)));caption.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.8),pcb.FromMM(.8)));caption.SetLayer(pcb.Dwgs_User);board.Add(caption)
board.SetFileName(str(O/(name+'.kicad_pcb')));pcb.SaveBoard(str(O/(name+'.kicad_pcb')),board)
run(['sch','export','svg','-o',str(O/'preview'),str(O/(name+'.kicad_sch'))],'svg.log');run(['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))],'erc.log');run(['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))],'drc.log')
(O/'parts.json').write_text(json.dumps(parts,indent=2)+'\n');(O/'pin-plan.json').write_text(json.dumps({'part':'ESP32-S3-PICO-1-N8R2','UART_fixed_native_GPIO_TX_RX':[38,39],'camera_GPIO':{str(g):{'package_pad':gpio[g],'net':net}for g,net in signals.items()},'camera_pins_in_native_firmware_still_empty':True,'power_GPIO_not_yet_driven_by_native_firmware':[40,41,42],'physical_test':False,'goal_complete':False},indent=2)+'\n')
(O/'footprint-provenance.json').write_text(json.dumps(fpSources,indent=2)+'\n')
with (O/'bom.csv').open('w',newline='')as out:
 w=csv.writer(out);w.writerow(['Reference','Value','MPN','Footprint','Origin','Qualification'])
 for p in sorted(parts,key=lambda p:p['ref']):w.writerow([p['ref'],p['value'],p['MPN'],p['footprint'],p['origin'],'REVIEW candidate;not routed,placed in body or physically verified'])
(O/'build-check.json').write_text(json.dumps({'status':'NATIVE_65REF_SEPARATE_MOVING_CAMERA_CIRCUIT_BUILT','source_camera_refs_retained':46,'new_bridge_refs':19,'source_boundary_net_renames':rename,'refs':65,'staging_board_outline_mm':[125,220],'staging_not_wearable_outline':True,'native_tracks':len(list(board.GetTracks())),'main_v26_changed':False,'firmware_changed':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in sorted(inputs)},'physical_test':False,'goal_complete':False},indent=2)+'\n');print('BUILT:65refs;46camera retained+19bridge;standalone staging board,not fit/routed')
