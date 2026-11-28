import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,shutil,subprocess,json,xml.etree.ElementTree as E,hashlib
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-resistor-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-resistor-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-resistor-data');os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/sensor-footprints';O=S.parent/'resistor-footprints';old='rehber-v16-health-sensors';name='rehber-v17-health-resistors';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
parts={'R1501':('CRCW020110K0FKED',10000),'R1511':('CRCW0201100RFKED',100),'R1512':('CRCW0201100KFKED',100000),'R1513':('CRCW0201100KFKED',100000),'R1514':('CRCW0201100KFKED',100000)}
foot='Vishay_CRCW0201';lib='RehberVitalsResistor';L=O/(lib+'.pretty');L.mkdir(exist_ok=True)
s=['(footprint "Vishay_CRCW0201" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)', '(descr "Vishay20052 Rev21Sep2022 p2: pads a=.28,b=.43,gap l=.23. Mask radial.025 and 1:1paste are project choices;assembly pending.")','(property "Reference" "REF**" (at 0 -.8) (layer "F.Fab") (effects (font (size .35 .35) (thickness .05))))','(property "Value" "CRCW0201" (at 0 .8) (layer "F.Fab") (effects (font (size .35 .35) (thickness .05))))','(fp_rect (start -.315 -.165) (end .315 .165) (stroke (width .04) (type default)) (fill none) (layer "F.Fab"))','(fp_rect (start -.645 -.465) (end .645 .465) (stroke (width .04) (type default)) (fill none) (layer "F.CrtYd"))']
for pin,x in [('1',-.255),('2',.255)]:s.append(f'(pad "{pin}" smd rect (at {x} 0) (size .28 .43) (layers "F.Cu" "F.Mask" "F.Paste") (solder_mask_margin .025) (solder_paste_margin 0))')
s.append(')');(L/(foot+'.kicad_mod')).write_text('\n'.join(s)+'\n')
t=parse((O/'fp-lib-table').read_text());t.append(['lib',['name',lib],['type','KiCad'],['uri','${KIPRJMOD}/'+lib+'.pretty'],['options',''],['descr','Vishay manufacturer land review']]);(O/'fp-lib-table').write_text(emit(t)+'\n')
found=set()
for file in O.glob('*.kicad_sch'):
 d=parse(file.read_text());changed=False
 for obj in children(d,'symbol'):
  props={v[1]:v for v in children(obj,'property')};ref=props['Reference'][2]
  if ref not in parts:continue
  found.add(ref);changed=True;props['Footprint'][2]=lib+':'+foot
  for key,val in [('Manufacturer','Vishay'),('MPN',parts[ref][0]),('Tolerance','1%'),('TCR','100ppm/K'),('RatedPowerAt70C','0.05W')]:
   obj.append(['property',key,val,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
 if changed:file.write_text(emit(d)+'\n')
assert found==set(parts)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in root.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==317
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,ref in enumerate(parts):
 f=plugin.FootprintLoad(str(L),foot);f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(268),p.FromMM(150+3*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():pad.SetNet(b.FindNet(nets[ref,pad.GetNumber()]))
t=p.PCB_TEXT(b);t.SetText('RESISTOR REVIEW:322PCB/341schematic\n19health footprints missing;ICs/passives outside body\nNo complete body fit/routing/physical qualification');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(280),p.FromMM(169)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
source=O/'sources/crcw0201e3.pdf';assert source.read_bytes().startswith(b'%PDF');(O/'parts.json').write_text(json.dumps({'parts':{ref:{'MPN':mpn,'ohms':ohms,'tolerance':.01,'TCR_ppm_per_K':100,'power_W_at70C':.05,'rated_voltage_V':30,'body_max_mm':[.63,.33,.26],'typical_mass_mg':.17}for ref,(mpn,ohms)in parts.items()},'source_url':'https://www.vishay.com/docs/20052/crcw0201e3.pdf','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_revision':'21-Sep-2022','package_and_ordering_page_visually_reviewed':2,'assembly_and_fullfit_qualified':False},indent=2)+'\n')
print('Added5source-land0201resistors;322PCB/341refs;19missing. No new routing or insidebody placement.')
