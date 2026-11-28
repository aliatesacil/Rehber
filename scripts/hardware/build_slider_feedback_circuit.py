import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add two conditional input-position sensors to a new full KiCad revision."""
from pathlib import Path
import os,shutil,json,re,math,subprocess,xml.etree.ElementTree as E,csv,copy
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-slider-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import write_sheet,ident,box_symbol
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/crystal';O=R/'hardware/v10/research/slider-feedback-circuit';old='rehber-v24-health-crystal';name='rehber-v25-slider-feedback'
O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
source='https://www.ti.com/lit/ds/symlink/tmag3001.pdf';libid='RehberSlider:TMAG3001A1_YBG';fpname='TI_YBG0006_0p4mm_REVIEW'
sym=box_symbol(libid,[('A1','VCC','power_in'),('A2','ADDR','input'),('B1','INT','bidirectional'),('B2','GND','power_in'),('C1','SDA','bidirectional'),('C2','SCL','input')])
custom={libid:sym}
for obj in children(child(parse((O/'health-rail-sense.kicad_sch').read_text()),'lib_symbols'),'symbol'):
 if obj[1]=='RehberVitalsAFE:CAP':custom[obj[1]]=obj
assert len(custom)==2
standalone=copy.deepcopy(sym);standalone[1]='TMAG3001A1_YBG'
(O/'RehberSlider.kicad_sym').write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','rehber_project'],standalone])+'\n')
for table,entry in [('sym-lib-table',' (lib (name "RehberSlider") (type "KiCad") (uri "${KIPRJMOD}/RehberSlider.kicad_sym") (options "") (descr "Conditional slider Hall sensor"))\n'),('fp-lib-table',' (lib (name "RehberSlider") (type "KiCad") (uri "${KIPRJMOD}/RehberSlider.pretty") (options "") (descr "TI YBG0006 reference lands; unqualified assembly"))\n')]:
 f=O/table;s=f.read_text();i=s.rfind(')');f.write_text(s[:i]+entry+s[i:])
lib=O/'RehberSlider.pretty';lib.mkdir(exist_ok=True)
f=['(footprint "'+fpname+'" (version 20241229) (generator "rehber_project") (layer "F.Cu")',
 '(descr "TI SLYS053C YBG0006 p80-82:top view;Cu circle0.23 pitch0.4;reference stencil0.25R0.05;not production qualified")',
 '(attr smd) (solder_mask_margin .025)',
 '(property "Reference" "REF**" (at 0 -1.2) (layer "F.SilkS") (effects (font (size .6 .6) (thickness .1))))',
 '(property "Value" "TMAG3001A1YBGR" (at 0 1.2) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
 '(fp_rect (start -.412 -.658) (end .412 .658) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -.65 -.9) (end .65 .9) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_line (start -.55 -.8) (end -.15 -.8) (stroke (width .1) (type default)) (layer "F.SilkS"))',
 '(fp_line (start -.55 -.8) (end -.55 -.4) (stroke (width .1) (type default)) (layer "F.SilkS"))']
for row,y in zip('ABC',[-.4,0,.4]):
 for col,x in [('1',-.2),('2',.2)]:
  f.append(f'(pad "{row+col}" smd circle (at {x} {y}) (size .23 .23) (layers "F.Cu" "F.Mask"))')
  # Explicit stencil polygons preserve six electrical pad numbers only.
  # 16segments/quarter approximate the vendor example's R0.05 aperture.
  points=[]
  for cx,cy,start in [(x+.075,y+.075,0),(x-.075,y+.075,90),(x-.075,y-.075,180),(x+.075,y-.075,270)]:
   for i in range(17):
    a=math.radians(start+i*90/16);points.append((cx+.05*math.cos(a),cy+.05*math.sin(a)))
  f.append('(fp_poly (pts '+' '.join(f'(xy {a:.9f} {b:.9f})'for a,b in points)+') (stroke (width 0) (type solid)) (fill solid) (layer "F.Paste"))')
f.append(')');(lib/(fpname+'.kicad_mod')).write_text('\n'.join(f)+'\n')
main=parse((O/(name+'.kicad_sch')).read_text());rootid=child(main,'uuid')[1];sid=ident(name+'/slider-feedback-sheet')
plan=json.loads((R/'hardware/v10/research/slider-magnetic-study/candidate-hardware-plan.json').read_text());parts=[]
for i,item in enumerate(plan['parts_to_add']):
 sensor=i<2;ref=item['planned_ref'];parts.append({'ref':ref,'lib':libid if sensor else'RehberVitalsAFE:CAP','value':'TMAG3001A1YBGR / CONDITIONAL'if sensor else'100nF / input Hall decoupling','footprint':'RehberSlider:'+fpname if sensor else'RehberCompact:TDK_C0603_0201_REVIEW','pins':item['pins'],'xy':(88.9+139.7*(i%2),76.2+76.2*(i//2)),'source':source if sensor else'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC'})
write_sheet(O/'slider-feedback.kicad_sch',name,rootid,sid,parts,custom,[
 'Two independent INPUT position sensors;camera Hall U1409 measures OUTPUT. Not a calibrated feedback system.',
 'U1601 ADDR=GND:0x34;U1602 ADDR=SCL:0x37. LatchI2C_Address register before sleep;standby/continuous ADDR sampling only.',
 'INT pins NC for a proposed I2Ctrigger-only/maskedinterrupt profile;mode/reset/fault/timing/CRC implementation not qualified.',
 'MCU_3V3 stays independent of servo rail. Existing sole I2C1 owner;no added GPIO/ADC instance. Bus fanout/backfeed pending.',
 'C1601/C1602 reuse TDK100nF0201candidate. Capacitor derating,decoupling routing,assembly and supply transients unmeasured.',
 'New4parts stagedoutsidebody. Magnet S-02-0.7-N not an electronic ref. Actual active-point alignment/retention/PCB fit pending.',
 'No physical feedback provider bound;real motion remainsOFF. Calibrationless error exceeds startup threshold;no nominal LUT enabled.',
 '358refs/358PCB candidates;fullrouting,47x41x9.85mm/60g,pinchforce,hold,durability and vitals remainincomplete.'
])
doc=parse((O/'slider-feedback.kicad_sch').read_text())
for obj in children(doc,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference');sensor=ref.startswith('U')
 values={'Manufacturer':'Texas Instruments'if sensor else'TDK','MPN':'TMAG3001A1YBGR'if sensor else'C0603X5R1A104K030BC','Qualification':'conditional;uncalibrated;outsidebody;driver/magnet/assembly/current/backfeed/unpoweredread not qualified'}
 if sensor:values['I2C_7bit']='0x34'if ref=='U1601'else'0x37';values['Max_package_height_mm']='0.5'
 for key,value in values.items():obj.append(['property',key,value,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
(O/'slider-feedback.kicad_sch').write_text(emit(doc)+'\n')
for text in children(main,'text'):
 if text[1].startswith('REHBER / main + partial health'):text[1]='REHBER / full358reference candidate / PCB unrouted;new feedback sensors OUTSIDE BODY;not production ready'
main.append(['sheet',['at','455','170'],['size','100','28'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','Independent input Hall sensors',['at','455','169','0'],['effects',['font',['size','1','1']],['justify','left','bottom']]],['property','Sheetfile','slider-feedback.kicad_sch',['at','455','199','0'],['effects',['font',['size','1','1']],['justify','left','top']]],['instances',['project',name,['path','/'+rootid,['page','51']]]]])
rootraw=(O/(name+'.kicad_sch')).read_text()
rootraw=re.sub(r'(\(text ")REHBER / main \+ partial health[^"]*',lambda m:m[1]+'REHBER / full358reference candidate / PCB unrouted;new feedback sensors OUTSIDE BODY;not production ready',rootraw,count=1)
sheetraw=emit(children(main,'sheet')[-1]).replace('(page 51)','(page \"51\")')
i=rootraw.rfind(')');(O/(name+'.kicad_sch')).write_text(rootraw[:i]+'\n'+sheetraw+'\n'+rootraw[i:])
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';r=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
xml=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in xml.findall('./components/comp')};nodes={(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype'))for net in xml.findall('./nets/net')for n in net.findall('node')}
assert len(cs)==358
board=p.LoadBoard(str(S/(old+'.kicad_pcb')));oldnetnames={v.GetNetname()for v in board.GetNetInfo().NetsByNetcode().values()}
for net in sorted({v[0]for v in nodes.values()}-oldnetnames):board.Add(p.NETINFO_ITEM(board,net))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);table=parse((O/'fp-lib-table').read_text());libs={child(v,'name')[1]:child(v,'uri')[1].replace('${KIPRJMOD}',str(O))for v in children(table,'lib')}
for i,part in enumerate(parts):
 ref=part['ref'];ln,fn=part['footprint'].split(':');obj=plugin.FootprintLoad(libs[ln],fn);assert obj is not None
 obj.SetReference(ref);obj.SetValue(cs[ref].findtext('value'));obj.SetFPID(p.LIB_ID(ln,fn));obj.SetPosition(p.VECTOR2I(p.FromMM(325+5*(i%2)),p.FromMM(145+5*(i//2))));obj.Reference().SetVisible(False);obj.Value().SetVisible(False);board.Add(obj)
 ids=[rootid]+[v for v in cs[ref].find('sheetpath').get('tstamps').split('/')if v]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 obj.SetPath(path)
 for q in obj.Pads():
  net,func,typ=nodes[ref,q.GetNumber()];q.SetNet(board.FindNet(net));q.SetPinFunction(func);q.SetPinType(typ)
tmp=O/'native-new-parts.kicad_pcb';p.SaveBoard(str(tmp),board);raw=tmp.read_text()
# Preserve ALL old PCB objects verbatim; append only canonical new footprints
# and new NC net definitions. Map native reordered net codes back to old IDs.
oldraw=(S/(old+'.kicad_pcb')).read_text();oldnets={v[2]:v[1]for v in children(parse(oldraw),'net')};native={v[1]:v[2]for v in children(parse(raw),'net')};nextid=max(map(int,oldnets.values()))+1
for net in sorted(set(native.values())-set(oldnets)):
 if not net:continue
 oldnets[net]=str(nextid);nextid+=1
oldnetkeys={v[2]for v in children(parse(oldraw),'net')};addnets=[emit(['net',code,net])for net,code in oldnets.items()if net not in oldnetkeys];blocks=[]
for match in re.finditer(r'\(footprint\s+"',raw):
 start=match.start();depth=0;quote=False;escape=False
 for j in range(start,len(raw)):
  c=raw[j]
  if quote:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c=='"':quote=False
  elif c=='"':quote=True
  elif c=='(':depth+=1
  elif c==')':
   depth-=1
   if depth==0:break
 block=raw[start:j+1]
 if not any(f'(property "Reference" "{v["ref"]}"'in block for v in parts):continue
 block=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+('0'if m[1]=='0'else oldnets[native[m[1]]]),block);blocks.append(block)
assert len(blocks)==4
annotation='(gr_text '+json.dumps('v25 / 358refs / 358PCB candidates\n4 new INPUT feedback parts outside body\nERC0 / DRC328 / 931unrouted edges\nNo calibration,fullfit,60g or runtime proof')+' (at 325 160) (layer "Dwgs.User") (uuid "'+ident(name+'/board-status')+'") (effects (font (size .6 .6) (thickness .08)) (justify left)))'
i=oldraw.rfind(')');(O/(name+'.kicad_pcb')).write_text(oldraw[:i]+'\n'+'\n'.join(addnets+blocks+[annotation])+'\n'+oldraw[i:]);tmp.unlink()
with (O/'bom.csv').open('w',newline='')as out:
 w=csv.writer(out);w.writerow(['Reference','Value','Manufacturer','MPN','Manufacturer_Specification','Order_Identity','Footprint','Datasheet','Qualification','I2C_7bit'])
 for ref,c in sorted(cs.items()):
  fields={v.get('name'):v.text for v in c.findall('./fields/field')};w.writerow([ref,c.findtext('value'),fields.get('Manufacturer',''),fields.get('MPN',''),fields.get('Manufacturer_Specification',''),fields.get('Order_Identity',''),c.findtext('footprint'),c.findtext('datasheet')or fields.get('Datasheet',''),fields.get('Qualification',''),fields.get('I2C_7bit','')])
print('New358ref full schematic and358candidate footprints built;4new parts staged outside body. Native checks pending.')
