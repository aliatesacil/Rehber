import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add health rail divider candidates to a new KiCad stage; preserve prior stages."""
from pathlib import Path
import os,shutil,copy,re,subprocess,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k,v in [('CONFIG','config'),('CACHE','cache'),('DATA','data')]:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-sense-'+v)
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import write_sheet,ident
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/motion-sensor';O=S.parent/'rail-sense';old='rehber-v21-health-motion';name='rehber-v22-health-sense';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
main=parse((O/(name+'.kicad_sch')).read_text());rootid=child(main,'uuid')[1];health=next(s for s in children(main,'sheet')if any(v[1:3]==['Sheetfile','health.kicad_sch']for v in children(s,'property')));hsid=child(health,'uuid')[1];sid=ident(name+'/rail-sense-sheet');custom={}
for path in O.glob('health-*.kicad_sch'):
 for sym in children(child(parse(path.read_text()),'lib_symbols'),'symbol'):
  if sym[1]in['RehberVitalsAFE:CAP','RehberVitalsAFE:RES']:custom[sym[1]]=sym
assert len(custom)==2
parts=[];refs=[]
for i,(ref,kind,value,nets,sku)in enumerate([
 ('R1571','RES','10k / logic upper',('PPG_1V8','VITALS_LOGIC_SENSE'),'CRCW020110K0FKED'),
 ('R1572','RES','10k / logic lower',('VITALS_LOGIC_SENSE','GND'),'CRCW020110K0FKED'),
 ('C1571','CAP','100n / logic ADC filter',('VITALS_LOGIC_SENSE','GND'),'C0603X5R1A104K030BC'),
 ('R1573','RES','10k / LED upper',('PPG_VLED','VITALS_LED_SENSE'),'CRCW020110K0FKED'),
 ('R1574','RES','10k / LED lower',('VITALS_LED_SENSE','GND'),'CRCW020110K0FKED'),
 ('C1572','CAP','100n / LED ADC filter',('VITALS_LED_SENSE','GND'),'C0603X5R1A104K030BC')]):
 fp='RehberVitalsResistor:Vishay_CRCW0201'if kind=='RES'else'RehberCompact:TDK_C0603_0201_REVIEW'
 parts.append(dict(ref=ref,lib='RehberVitalsAFE:'+kind,value=value,xy=(76.2+88.9*(i%3),60.96+76.2*(i//3)),source='https://www.vishay.com/docs/20052/crcw0201e3.pdf'if kind=='RES'else'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no='+sku,footprint=fp,pins=dict(zip(['1','2'],nets))))
 refs.append((ref,sku))
write_sheet(O/'health-rail-sense.kicad_sch',name,rootid+'/'+hsid,sid,parts,custom,[
 'Two divider candidates: 10k+10k,nominal gain2;100n atADC node. PA5/H12 ADC1_IN10 logic;PA7/K14 ADC1_IN12 LED.',
 'DC supervision only. RC hides fast LED/current/brownout transients;not a hardware shutdown or optical safety interlock.',
 'Nominal load90uA at1.8V /190uA at3.8V;draw only while associatedrail is present. Firmware singleexistingADC owner required.',
 '1%/100ppmK resistor errors,ADC/reference/leakage and filter/settling need endtoendbudget and measurements;no railready claim.',
 'Poweroff injection/backfeed and open/short faults not qualified;ADC belowVDDA must hold. No activeLED/power enable added.',
 'Sixparts stagedoutsidebody. Body47x41x9.85mm and60g not proven;U1561+crystalfootprints stillmissing.'
])
d=parse((O/'health-rail-sense.kicad_sch').read_text())
for obj in children(d,'symbol'):
 ref=next(v[2]for v in children(obj,'property')if v[1]=='Reference');sku=dict(refs)[ref]
 for key,value in [('Manufacturer','Vishay'if ref[0]=='R'else'TDK'),('MPN',sku),('Qualification','candidate;noADCerrorbudget/backfeed/physicalmeasurement')]:obj.append(['property',key,value,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
(O/'health-rail-sense.kicad_sch').write_text(emit(d)+'\n')
pth=O/'health.kicad_sch';d=parse(pth.read_text());d.append(['sheet',['at','220','115'],['size','120','32'],['stroke',['width','.15'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','Health rail ADC candidates',['at','220','114','0'],['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],['property','Sheetfile','health-rail-sense.kicad_sch',['at','220','148','0'],['effects',['font',['size','1.27','1.27']],['justify','left','top']]]]);pth.write_text(emit(d)+'\n')
# Replace exactly two formerlyNC MCU pins with rail sense global nets.
pth=O/'mcu_core.kicad_sch';m=parse(pth.read_text());u=next(s for s in children(m,'symbol')if any(v[1:3]==['Reference','U201']for v in children(s,'property')));lib=next(s for s in children(child(m,'lib_symbols'),'symbol')if s[1]==child(u,'lib_id')[1]);at=child(u,'at');assert at[3]=='0';ux,uy=map(float,at[1:3]);bindings={'H12':('PA5','VITALS_LOGIC_SENSE'),'K14':('PA7','VITALS_LED_SENSE')};seen=[]
for unit in children(lib,'symbol'):
 for pin in children(unit,'pin'):
  num=child(pin,'number')[1]
  if num not in bindings:continue
  assert child(pin,'name')[1]==bindings[num][0];pos=child(pin,'at');x,y=round(ux+float(pos[1]),5),round(uy-float(pos[2]),5);angle=int(pos[3]);ex=round(x+(-3.81 if angle==0 else 3.81),5)
  nc=[n for n in children(m,'no_connect')if [round(float(v),5)for v in child(n,'at')[1:3]]==[x,y]];assert len(nc)==1;m.remove(nc[0]);net=bindings[num][1]
  m.append(['wire',['pts',['xy',str(x),str(y)],['xy',str(ex),str(y)]],['stroke',['width','0'],['type','default']],['uuid',ident(name+num+'wire')]])
  m.append(['global_label',net,['shape','input'],['at',str(ex),str(y),'180'if angle==0 else'0'],['effects',['font',['size','.9','.9']],['justify','right'if angle==0 else'left']],['uuid',ident(name+num+'label')]]);seen.append(num)
assert set(seen)==set(bindings);pth.write_text(emit(m)+'\n')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
r=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in r.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in r.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==346
for net in ['VITALS_LOGIC_SENSE','VITALS_LED_SENSE']:
 assert not b.FindNet(net);b.Add(p.NETINFO_ITEM(b,net))
u=next(f for f in b.GetFootprints()if f.GetReference()=='U201')
for pad in u.Pads():
 if pad.GetNumber()in bindings:pad.SetNet(b.FindNet(bindings[pad.GetNumber()][1]));pad.SetPinType('bidirectional')
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);table=parse((O/'fp-lib-table').read_text());libs={child(v,'name')[1]:child(v,'uri')[1].replace('${KIPRJMOD}',str(O))for v in children(table,'lib')}
for i,(ref,_)in enumerate(refs):
 fp=cs[ref].findtext('footprint');lib,foot=fp.split(':');f=plugin.FootprintLoad(libs[lib],foot);assert f is not None;f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(302),p.FromMM(140+4*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[rootid]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for q in f.Pads():q.SetNet(b.FindNet(nets[ref,q.GetNumber()]))
t=p.PCB_TEXT(b);t.SetText('HEALTH RAIL ADC CANDIDATE:352PCB/354refs\nTwoMCUpins rebound;6passivesoutsidebody\nNoADCdriver/measurement/powersequence/fullfit');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(310),p.FromMM(195)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
# KiCad canonical saving renumbers nets after removing two NCs. Restore stable
# old IDs by net name in raw valid PCB text, including pad/track/zone references.
# No footprint is emitted through the generic S-expression writer.
pth=O/(name+'.kicad_pcb');text=pth.read_text();prior=parse((S/(old+'.kicad_pcb')).read_text());now=parse(text)
oldids={v[2]:int(v[1])for v in children(prior,'net')};nextid=max(oldids.values())+1
newnames=sorted(v[2]for v in children(now,'net')if v[2]not in oldids)
ids={**oldids,**{n:nextid+i for i,n in enumerate(newnames)}}
remap={int(v[1]):ids[v[2]]for v in children(now,'net')};remap.setdefault(0,0)
text=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+str(remap[int(m[1])]),text);pth.write_text(text)
print('354refs/352PCB;logic+LEDdividercandidates and2MCUpins;nofirmware/physicalqualification.')
