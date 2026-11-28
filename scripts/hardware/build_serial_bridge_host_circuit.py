import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full KiCad derivative: eight MCU pad reassignment + bridge host power/ADC.
Legacy camera46 retained as migration reference, not a working active bridge.
"""
from pathlib import Path
import os,sys,shutil,copy,json,subprocess,xml.etree.ElementTree as E,csv
os.environ.setdefault('KICAD_STOCK_DATA_HOME','/tmp/rehber-build-tools/kicad/usr/share/kicad')
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-serial-host-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/slider-feedback-circuit';P=R/'hardware/v10/research/camera-window-interlock';O=R/'hardware/v10/research/serial-bridge-host-circuit';O.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists(),'Frozen stage'
old='rehber-v25-slider-feedback';name='rehber-v26-serial-bridge-host'
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
shutil.copytree(P/'BridgePower.pretty',O/'BridgePower.pretty',dirs_exist_ok=True);shutil.copyfile(P/'BridgePower.kicad_sym',O/'BridgePower.kicad_sym')
for table,kind,ext in [('fp-lib-table','footprint','pretty'),('sym-lib-table','symbol','kicad_sym')]:
 p=O/table;raw=p.read_text();i=raw.rfind(')');raw=raw[:i]+f'\n(lib (name "BridgePower") (type "KiCad") (uri "${{KIPRJMOD}}/BridgePower.{ext}") (options "") (descr "Source-reused camera bridge host candidates"))\n'+raw[i:];p.write_text(raw)
# Only MCU-side labels change. Legacy camera series resistor labels stay on
# old CAM nets and cannot silently merge into the new control/UART/ADC nets.
map_={
 'CAM_D5':('A13','PB6','HOST_UART_TX','USART1_TX_AF7'),
 'CAM_VSYNC':('B12','PB7','HOST_UART_RX','USART1_RX_AF7'),
 'CAM_D0':('G7','PC6','BRIDGE_POWER_EN','GPIO_OUTPUT_DEFAULT_LOW'),
 'CAM_D1':('F4','PC7','BRIDGE_IO_REQUEST','GPIO_OUTPUT_DEFAULT_LOW'),
 'CAM_D2':('F2','PC8','BRIDGE_FAULT_N','GPIO_INPUT'),
 'CAM_D3':('F6','PC9','BRIDGE_IO_READY','GPIO_INPUT'),
 'CAM_HREF':('H14','PA4','BRIDGE_VOLTAGE_SENSE','ADC1_IN9'),
 'CAM_PCLK':('F10','PA6','HOST_VOLTAGE_SENSE','ADC1_IN11')}
p=O/'mcu_core.kicad_sch';doc=parse(p.read_text());seen=set()
for label in children(doc,'global_label'):
 if label[1]in map_:oldnet=label[1];label[1]=map_[oldnet][2];seen.add(oldnet)
assert seen==set(map_);p.write_text(emit(doc)+'\n')
root=parse((O/(name+'.kicad_sch')).read_text());rootid=child(root,'uuid')[1];sid=ident(name+'/bridge-host-sheet')
source=parse((P/'power-uart.kicad_sch').read_text());custom={o[1]:o for o in children(child(source,'lib_symbols'),'symbol')}
xml=E.parse(P/'netlist.xml').getroot();nets={(p.get('ref'),p.get('pin')):n.get('name')for n in xml.findall('./nets/net')for p in n.findall('node')};parts=[]
for c in xml.findall('./components/comp'):
 ref=c.get('ref')
 if ref=='J1701':continue # direct MCU binding replaces host8pin reservation
 fields={f.get('name'):f.text for f in c.findall('./fields/field')};lib='BridgePower:'+c.find('libsource').get('part');pins={pin:net for (r,pin),net in nets.items()if r==ref}
 if ref=='U1703':pins['3']=None # actual no-connect CT => fixed7..13ms suffix behavior
 i=len(parts);parts.append({'ref':ref,'lib':lib,'value':c.findtext('value'),'footprint':c.findtext('footprint'),'pins':pins,'xy':(round((55+(i%6)*85)/1.27)*1.27,round((40+(i//6)*45)/1.27)*1.27),'MPN':fields.get('MPN',''),'source':c.findtext('datasheet')or''})
assert len(parts)==20
# Qualified accuracy is NOT inferred from these 1% ratio candidates.
for i,(ref,top,bottom)in enumerate([('R1721','BRIDGE_3V3','BRIDGE_VOLTAGE_SENSE'),('R1722','BRIDGE_VOLTAGE_SENSE','GND'),('R1723','MCU_3V3','HOST_VOLTAGE_SENSE'),('R1724','HOST_VOLTAGE_SENSE','GND')]):
 parts.append({'ref':ref,'lib':'BridgePower:R','value':'10k 1% / ADC ratio calibration required','footprint':'BridgePower:Vishay_CRCW0201','pins':{'1':top,'2':bottom},'xy':(round((55+i*85)/1.27)*1.27,round(220/1.27)*1.27),'MPN':'CRCW020110K0FKED','source':'https://www.vishay.com/docs/20052/crcw0201e3.pdf'})
for i,(ref,net)in enumerate([('C1721','BRIDGE_VOLTAGE_SENSE'),('C1722','HOST_VOLTAGE_SENSE')]):
 parts.append({'ref':ref,'lib':'BridgePower:C','value':'10nF X7R 10V / ADC filter candidate','footprint':'BridgePower:TDK_C0603_0201_REVIEW','pins':{'1':net,'2':'GND'},'xy':(round((395+i*85)/1.27)*1.27,round(220/1.27)*1.27),'MPN':'C0603X7R1A103K030BA','source':'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7R1A103K030BA'})
assert len(parts)==26
write_sheet(O/'serial-bridge-host.kicad_sch',name,rootid,sid,parts,custom,[
 'MCU direct pin binding:PB6/PB7 UART1 AF7;PC6 ON,PC7 MR;PC8 FLT_N,PC9 READY;PA4 ADC1_IN9,PA6 ADC1_IN11.',
 'Existing camera46 retained as electrically separate migration reference;ESP32/camera capture/movingPCB not connected by this sheet.',
 'ADC candidates:2x10k1% and10nF perchannel;nominal gain.5,tau50us. Uncalibrated ratio alone can cause33mV error at3.3V.',
 'ADC<=10mV error,VDDA/reference/muxsettling/leakage/RCtransients/profile not qualified;no new ADC peripheral owner added to firmware.',
 'Inherited 750mA source is not measured capacity;TPS22950 min380mA current limit cannot guarantee ESP32>=500mA source requirement.',
 'MR default1k vs internal100kTYP not guaranteed; no independent hardware cut/latch or all-overcurrent fault indication.',
 'New26parts stagedoutsidebody;J1702 is unqualified4pad interface,not a selected moving connector;no fit/mass/runtime proof.',
 'Legacy358footprintgeometry and all non-MCU pin nets retained. Only8 MCU pads reassigned. Fullrouting/powerprofile/bridge remain incomplete.'
])
p=O/'serial-bridge-host.kicad_sch';doc=parse(p.read_text());child(doc,'paper')[1]='A2'
for obj in children(doc,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference');part=next(v for v in parts if v['ref']==ref)
 for k,v in [('MPN',part['MPN']),('Qualification','new host connectivity candidate;not routed;outside body;ADC and supply unqualified')]:obj.append(['property',k,v,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
p.write_text(emit(doc)+'\n')
root.append(['sheet',['at','455','215'],['size','100','28'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','Serial camera bridge host candidate',['at','455','214','0'],['effects',['font',['size','1','1']],['justify','left','bottom']]],['property','Sheetfile','serial-bridge-host.kicad_sch',['at','455','244','0'],['effects',['font',['size','1','1']],['justify','left','top']]],['instances',['project',name,['path','/'+rootid,['page','52']]]]])
# Preserve root page strings from old source; add only one sheet block.
p=O/(name+'.kicad_sch');raw=p.read_text();i=raw.rfind(')');raw=raw[:i]+'\n'+emit(children(root,'sheet')[-1]).replace('(page 52)','(page "52")')+'\n'+raw[i:];p.write_text(raw)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(args,log):
 p=subprocess.run([cli,*args],capture_output=True,text=True);(O/log).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
run(['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],'netlist.log')
x=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in x.findall('./components/comp')};nodes={(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype'))for n in x.findall('./nets/net')for p in n.findall('node')};assert len(cs)==384,len(cs)
# Generate only new footprints with native pin IDs/paths. Merge into parsed old
# board; all parent objects are retained structurally except eight U201 net IDs.
b=pcb.BOARD();b.GetDesignSettings().SetCopperLayerCount(2)
for net in sorted({v[0]for v in nodes.values()}):b.Add(pcb.NETINFO_ITEM(b,net))
plugin=pcb.PCB_IO_MGR.PluginFind(pcb.PCB_IO_MGR.KICAD_SEXP)
for i,part in enumerate(parts):
 ref=part['ref'];c=cs[ref];stem=part['footprint'].split(':')[1];f=plugin.FootprintLoad(str(O/'BridgePower.pretty'),stem);assert f
 f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(pcb.LIB_ID('BridgePower',stem));f.SetPosition(pcb.VECTOR2I(pcb.FromMM(400+8*(i%5)),pcb.FromMM(20+14*(i//5))));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[rootid]+[v for v in c.find('sheetpath').get('tstamps').split('/')if v]+c.findtext('tstamps').split();path=pcb.KIID_PATH()
 for uid in ids:path.push_back(pcb.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  number=pad.GetNumber()
  if not number:continue
  net,func,typ=nodes[ref,number];pad.SetNet(b.FindNet(net));pad.SetPinFunction(func);pad.SetPinType(typ)
tmp=O/'native-new-parts.kicad_pcb';pcb.SaveBoard(str(tmp),b);native_raw=tmp.read_text();native=parse(native_raw);oldraw=(S/(old+'.kicad_pcb')).read_text();parent=parse(oldraw)
netids={v[2]:v[1]for v in children(parent,'net')};code_to_name={v[1]:v[2]for v in children(native,'net')};last=max(map(int,netids.values()));addnets=[]
for net in sorted({v[0]for v in nodes.values()}-set(netids)):
 last+=1;netids[net]=str(last);addnets.append(emit(['net',str(last),net]))
# Keep pcbnew grammar/keywords byte-for-byte; schematic emitter does not
# serialize the PCB keyword vocabulary. Balanced extraction preserves it.
import re
def blocks(raw):
 for match in re.finditer(r'\(footprint\s+"',raw):
  start=match.start();depth=0;quoted=False;escaped=False
  for end in range(start,len(raw)):
   c=raw[end]
   if quoted:
    if escaped:escaped=False
    elif c=='\\':escaped=True
    elif c=='"':quoted=False
   elif c=='"':quoted=True
   elif c=='(':depth+=1
   elif c==')':
    depth-=1
    if not depth:break
  yield start,end+1,raw[start:end+1]
mcu=[v for v in blocks(oldraw)if '(property "Reference" "U201"'in v[2]];assert len(mcu)==1
start,end,block=mcu[0]
for oldnet,(ball,gpio,newnet,function)in map_.items():
 old_token=f'(net {netids[oldnet]} "{oldnet}")';new_token=f'(net {netids[newnet]} "{newnet}")';assert block.count(old_token)==1,oldnet;block=block.replace(old_token,new_token)
oldraw=oldraw[:start]+block+oldraw[end:];newblocks=[]
for start,end,block in blocks(native_raw):
 block=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+('0'if m[1]=='0'else netids[code_to_name[m[1]]]),block);newblocks.append(block)
assert len(newblocks)==26
first=next(blocks(oldraw))[0];oldraw=oldraw[:first]+'\n'+'\n'.join(addnets)+'\n'+oldraw[first:]
i=oldraw.rfind(')');(O/(name+'.kicad_pcb')).write_text(oldraw[:i]+'\n'+'\n'.join(newblocks)+'\n'+oldraw[i:]);tmp.unlink()
with(O/'bom.csv').open('w',newline='')as out:
 w=csv.writer(out);w.writerow(['Reference','Value','MPN','Footprint','Datasheet','Qualification'])
 for ref,c in sorted(cs.items()):
  fields={f.get('name'):f.text for f in c.findall('./fields/field')};w.writerow([ref,c.findtext('value'),fields.get('MPN',''),c.findtext('footprint'),c.findtext('datasheet'),fields.get('Qualification','')])
plan={'status':'EIGHT_PIN_HOST_REASSIGNMENT_CANDIDATE_NOT_ROUTED_OR_FULL_FIT','MCU':'U201','pins':[{'old_net':oldnet,'ball':ball,'GPIO':gpio,'net':newnet,'function':function}for oldnet,(ball,gpio,newnet,function)in map_.items()],'new_refs':sorted(p['ref']for p in parts),'legacy_camera46_retained':True,'physical_test':False,'goal_complete':False};(O/'pin-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
run(['sch','erc','--format','json','-o',str(O/'erc.json'),str(O/(name+'.kicad_sch'))],'erc.log')
run(['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))],'drc.log')
run(['sch','export','svg','-o',str(O/'preview'),str(O/(name+'.kicad_sch'))],'svg.log')
print('Native384ref derivative built;8 MCU pins reassigned;26 outside-body additions;validation pending.')
