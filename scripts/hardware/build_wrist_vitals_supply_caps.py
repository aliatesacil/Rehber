import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,shutil,subprocess,json,xml.etree.ElementTree as E,copy
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-supplycaps-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-supplycaps-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-supplycaps-data');os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/capacitor-footprints';O=S.parent/'supply-capacitors';old='rehber-v18-health-caps';name='rehber-v19-health-supply-caps';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
base='TDK_C1005_2u2_16V_REVIEW';L=O/'project-libraries/RehberLdoCaps.pretty'
for foot,sku in [('TDK_C1005_1u_25V_REVIEW','C1005X5R1E105K050BC'),('TDK_C1005_4u7_10V_REVIEW','C1005X5R1A475K050BC')]:
 s=(L/(base+'.kicad_mod')).read_text().replace(base,foot).replace('C1005X5R1C225K050BC',sku).replace('2.2uF 16V X5R REVIEW',sku+' REVIEW')
 if '4u7'in foot:s=s.replace('start -.525 -.275','start -.575 -.325').replace('end .525 .275','end .575 .325').replace('start -.85 -.525','start -.85 -.575').replace('end .85 .525','end .85 .575')
 (L/(foot+'.kicad_mod')).write_text(s)
# part: SKU,nominal_uF,voltage,tolerance,manufacturer,FPID,height_maxmm.
one=('C1005X5R1E105K050BC',1,25,.1,'TDK','RehberLdoCaps:TDK_C1005_1u_25V_REVIEW',.55)
parts={r:one for r in ['C1505','C1511','C1512','C1513','C1522']}
parts.update({'C1520':('C1005X5R1A475K050BC',4.7,10,.1,'TDK','RehberLdoCaps:TDK_C1005_4u7_10V_REVIEW',.65),'C1521':('C1005X5R1C225K050BC',2.2,16,.1,'TDK','RehberLdoCaps:'+base,.55)})
for r in ['C1502','C1504']:parts[r]=('GRM155R60J106ME47D',10,6.3,.2,'Murata','Capacitor_SMD:C_0402_1005Metric',.5)
value_changes={'C1520':'4.7u nominal / input; effective >=0.47u UNQUALIFIED','C1511':'1u / WLP VDD A3 bypass','C1512':'1u / extra PPG_1V8 bypass'}
found=set()
for file in O.glob('*.kicad_sch'):
 d=parse(file.read_text());changed=False
 for obj in children(d,'symbol'):
  props={v[1]:v for v in children(obj,'property')};ref=props['Reference'][2]
  if ref not in parts:continue
  found.add(ref);changed=True;sku,cap,v,t,m,fp,h=parts[ref];props['Footprint'][2]=fp
  if ref in value_changes:props['Value'][2]=value_changes[ref]
  for key,val in [('Manufacturer',m),('MPN',sku),('Tolerance',str(int(t*100))+'%'),('RatedVoltage',str(v)+'VDC'),('Dielectric','X5R'),('Qualification','candidate;effective C/ESR/inrush/assembly/fullfit unqualified')]:obj.append(['property',key,val,['at',*child(obj,'at')[1:]],['effects',['font',['size','1','1']],['hide','yes']]])
 if changed:file.write_text(emit(d)+'\n')
assert found==set(parts)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in root.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==331
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);table=parse((O/'fp-lib-table').read_text());libs={child(v,'name')[1]:child(v,'uri')[1].replace('${KIPRJMOD}',str(O))for v in children(table,'lib')}
for i,(ref,part)in enumerate(parts.items()):
 sku,cap,v,t,m,fp,h=part;lib,foot=fp.split(':');f=plugin.FootprintLoad(libs[lib],foot);f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(280),p.FromMM(140+3*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():pad.SetNet(b.FindNet(nets[ref,pad.GetNumber()]))
t=p.PCB_TEXT(b);t.SetText('SUPPLY CAPS REVIEW:340PCB/341schematic\nCrystal footprint missing;optical parts not yet in BOM\nNewparts outside body;no complete fit/routing/qualification');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(295),p.FromMM(170)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
(O/'parts.json').write_text(json.dumps({'parts':{r:{'MPN':a[0],'nominal_uF':a[1],'rated_V':a[2],'tolerance':a[3],'manufacturer':a[4],'FPID':a[5],'height_max_mm':a[6]}for r,a in parts.items()},'intentional_value_changes':value_changes,'all_effective_C_ESR_inrush_assembly_and_fullfit_qualified':False,'physical_test':False,'goal_complete':False},indent=2)+'\n')
print('Built340PCB/341refs;9supplycaps added;C1520nominal4.7u;crystal missing. No physical qualification.')
