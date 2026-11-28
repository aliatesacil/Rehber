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
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/resistor-footprints';O=S.parent/'capacitor-footprints';old='rehber-v17-health-resistors';name='rehber-v18-health-caps';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
parts={r:('C0603X5R1A104K030BC',100e-9)for r in ['C1501','C1503','C1514','C1515','C1516','C1517','C1518','C1519','C1523']}
foot='TDK_C0603_0201_REVIEW';lib='RehberCompact';L=O/'project-libraries/RehberCompact.pretty'
found=set()
for file in O.glob('*.kicad_sch'):
 d=parse(file.read_text());changed=False
 for obj in children(d,'symbol'):
  props={v[1]:v for v in children(obj,'property')};ref=props['Reference'][2]
  if ref not in parts:continue
  found.add(ref);changed=True;props['Footprint'][2]=lib+':'+foot
  for key,val in [('Manufacturer','TDK'),('MPN',parts[ref][0]),('Tolerance','10%'),('RatedVoltage','10VDC'),('Dielectric','X5R'),('Qualification','candidate;effective capacitance and assembly unqualified')]:
   obj.append(['property',key,val,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
 if changed:file.write_text(emit(d)+'\n')
assert found==set(parts)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in root.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==322
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,ref in enumerate(parts):
 f=plugin.FootprintLoad(str(L),foot);f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(274),p.FromMM(150+2*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():pad.SetNet(b.FindNet(nets[ref,pad.GetNumber()]))
t=p.PCB_TEXT(b);t.SetText('100nF CAP REVIEW:331PCB/341schematic\n10health footprints missing;parts outside body\nNo complete body fit/routing/physical qualification');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(280),p.FromMM(169)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
(O/'parts.json').write_text(json.dumps({'parts':{ref:{'MPN':mpn,'nominal_F':cap,'tolerance':.1,'rated_voltage_V':10,'dielectric':'X5R','body_max_mm':[.63,.33,.33],'part_status_primary_page':'Production'}for ref,(mpn,cap)in parts.items()},'source_url':'https://product.tdk.com/de/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC','primary_page_text_reviewed':True,'recommended_land_PA_PB_PC_ranges_mm':[[.25,.35],[.2,.3],[.25,.35]],'footprint_reused_from_prior_mainboard_candidate':True,'source_PDF_download_HTTP403':True,'new_source_drawing_visual_review_pending':True,'effective_capacitance_guaranteed':False,'assembly_and_fullfit_qualified':False},indent=2)+'\n')
print('Added9candidate100nF0201capacitors;331PCB/341refs;10missing. EffectiveC/assembly/insidebody placement unqualified.')
