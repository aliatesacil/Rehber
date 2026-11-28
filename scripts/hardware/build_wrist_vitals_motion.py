import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,shutil,copy,subprocess,json,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-motion-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-motion-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-motion-data')
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import box_symbol,write_sheet,ident
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/optical-parts';O=S.parent/'motion-sensor';old='rehber-v20-health-optics';name='rehber-v21-health-motion';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
main=parse((O/(name+'.kicad_sch')).read_text());rootid=child(main,'uuid')[1];health=next(s for s in children(main,'sheet')if any(v[1:3]==['Sheetfile','health.kicad_sch']for v in children(s,'property')));hsid=child(health,'uuid')[1];sid=ident(name+'/motion-sheet');lib='RehberVitalsMotion';custom={};parts=[]
rows=[('1','SCL_SPC','input','HUB_SCL_1V8'),('2','CS','input','PPG_1V8'),('3','SDO_SA0','input','PPG_1V8'),('4','SDA_SDI_SDO','bidirectional','HUB_SDA_1V8'),('5','NC','passive',None),('6','GND','power_in','GND'),('7','RES','passive','GND'),('8','GND','power_in','GND'),('9','VDD','power_in','PPG_1V8'),('10','VDD_IO','power_in','PPG_1V8'),('11','INT2','output',None),('12','INT1','output',None)]
caprows=[('1','1','passive','PPG_1V8'),('2','2','passive','GND')]
for ref,kind,value,xy,pins,fp,url in [('U1561','LIS2DW12_I2C','LIS2DW12TR / host-fed motion',(76.2,60.96),rows,'','https://www.st.com/resource/en/datasheet/lis2dw12.pdf'),('C1561','CAP','100n / VDD pin9',(76.2,137.16),caprows,'RehberCompact:TDK_C0603_0201_REVIEW','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC'),('C1562','CAP','100n / VDD_IO pin10',(215.9,137.16),caprows,'RehberCompact:TDK_C0603_0201_REVIEW','https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC'),('C1563','CAP','10u / VDD local bulk',(215.9,60.96),caprows,'Capacitor_SMD:C_0402_1005Metric','https://www.murata.com/en-us/products/productdetail?partno=GRM155R60J106ME47%23')]:
 lid=lib+':'+kind;custom.setdefault(lid,box_symbol(lid,[(a,b,c)for a,b,c,d in pins]));parts.append(dict(ref=ref,lib=lid,value=value,xy=xy,source=url,footprint=fp,pins={a:d for a,b,c,d in pins}))
write_sheet(O/'health-motion.kicad_sch',name,rootid+'/'+hsid,sid,parts,custom,['LIS2DW12 hostI2C: CS=VDDIO,SA0=VDDIO selects7bit0x19. Not connected to hubSensorSPI;host-feed driver required.','VDD/VDDIO sharePPG_1V8 behindexistingTCA9406;disableOE before railoff. No directMCU3V3 signal connection. Offstate backfeed/ramp not measured.','INT1/INT2 NC: hostpollsFIFO;nohardware wake interrupt. NC5unconnected;RES7 and GND6/8 grounded.','Use existingTCA9406 buspullups;rise time/capacitance/sinkbudget/addresscollision audit and physical measurements pending.','100n close to each supply pin plus10u localbulk;effectiveC/ESR/startup/fullboardfit unqualified.','U1561 LGA pad orientation/sourcevisualreview pending;noU1561PCBfootprint added. CurrentMCUhealthdriver/hubfeed unavailable.'])
# Add manufacturer fields to actual schematic instances.
d=parse((O/'health-motion.kicad_sch').read_text());mpns={'U1561':('STMicroelectronics','LIS2DW12TR'),'C1561':('TDK','C0603X5R1A104K030BC'),'C1562':('TDK','C0603X5R1A104K030BC'),'C1563':('Murata','GRM155R60J106ME47D')}
for obj in children(d,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference')
 for key,value in [('Manufacturer',mpns[ref][0]),('MPN',mpns[ref][1]),('Qualification','candidate;pin table text checked;physical/driver/feed unqualified')]:obj.append(['property',key,value,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
(O/'health-motion.kicad_sch').write_text(emit(d)+'\n')
defs=[]
for cached in custom.values():s=copy.deepcopy(cached);s[1]=s[1].split(':')[1];defs.append(s)
(O/(lib+'.kicad_sym')).write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],*defs])+'\n');d=parse((O/'sym-lib-table').read_text());d.append(['lib',['name',lib],['type','KiCad'],['uri','${KIPRJMOD}/'+lib+'.kicad_sym'],['options',''],['descr','Host-fed motion candidate']]);(O/'sym-lib-table').write_text(emit(d)+'\n')
d=parse((O/'health.kicad_sch').read_text());d.append(['sheet',['at','220','65'],['size','120','32'],['stroke',['width','.15'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','Host-fed motion sensor',['at','220','64','0'],['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],['property','Sheetfile','health-motion.kicad_sch',['at','220','98','0'],['effects',['font',['size','1.27','1.27']],['justify','left','top']]]]);(O/'health.kicad_sch').write_text(emit(d)+'\n')
file=O/'health-optics.kicad_sch';s=file.read_text().replace('LIS2DW12 host-feed candidate not yet bound;no directhub compatibility claim.','LIS2DW12 hostbus connected on health-motion sheet;driver/hubfeed pending;no directhub SPI compatibility.');file.write_text(s)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
r=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in r.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in r.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==343
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);table=parse((O/'fp-lib-table').read_text());libs={child(v,'name')[1]:child(v,'uri')[1].replace('${KIPRJMOD}',str(O))for v in children(table,'lib')}
for i,ref in enumerate(['C1561','C1562','C1563']):
 fp=cs[ref].findtext('footprint');lib,foot=fp.split(':');f=plugin.FootprintLoad(libs[lib],foot);assert f is not None;f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(294),p.FromMM(145+4*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[rootid]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for q in f.Pads():q.SetNet(b.FindNet(nets[ref,q.GetNumber()]))
t=p.PCB_TEXT(b);t.SetText('MOTION SCHEMATIC REVIEW:346PCB/348refs\nU1561+crystalfootprints missing;capsoutsidebody\nNoFIFOdriver/hubfeed/physicalmeasurement/fullfit');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(310),p.FromMM(186)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
print('HostLIS2DW12I2Cpin circuit+3physicalcaps added:348refs/346PCB;U1561+crystal footprints missing;driver/feed unimplemented.')
