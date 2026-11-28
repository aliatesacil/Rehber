import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,shutil,copy,json,subprocess,xml.etree.ElementTree as E,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-optics-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-optics-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-optics-data')
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import box_symbol,write_sheet,ident
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/supply-capacitors';O=S.parent/'optical-parts';old='rehber-v19-health-supply-caps';name='rehber-v20-health-optics';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir()and f.name not in ['sources','preview']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
main=parse((O/(name+'.kicad_sch')).read_text());rootid=child(main,'uuid')[1];health=next(s for s in children(main,'sheet')if any(v[1:3]==['Sheetfile','health.kicad_sch']for v in children(s,'property')));hsid=child(health,'uuid')[1];sid=ident(name+'/optics-sheet');lib='RehberVitalsOptics';custom={};parts=[]
led=[('1','K_IR_940','passive','LED2_K'),('2','A_COMMON','passive','PPG_VLED'),('3','K_GREEN_530','passive','LED1_K'),('4','K_RED_655','passive','LED3_K'),('5','A_COMMON','passive','PPG_VLED'),('6','NC','passive',None)]
for ref,kind,value,xy,rows,foot,url in [('D1551','SFH7016','SFH7016 / Q65112A7849',(76.2,60.96),led,'OSRAM_SFH7016','https://look.ams-osram.com/m/1a73f8d425cfcc40/original/SFH-7016.pdf'),*[(ref,'VEMD8080','VEMD8080',(215.9,y),[(str(i),'A'if i==5 else'K','passive','GND'if i==5 else net)for i in range(1,9)],'Vishay_VEMD8080','https://www.vishay.com/docs/84565/vemd8080.pdf')for ref,y,net in [('D1552',60.96,'PD1_K'),('D1553',139.7,'PD2_K')]]]:
 lid=lib+':'+kind;custom.setdefault(lid,box_symbol(lid,[(a,b,c)for a,b,c,d in rows]));parts.append(dict(ref=ref,lib=lid,value=value,xy=xy,source=url,footprint=lib+':'+foot,pins={a:d for a,b,c,d in rows}))
write_sheet(O/'health-optics.kicad_sch',name,rootid+'/'+hsid,sid,parts,custom,['REAL OPTICAL CANDIDATES: LED1=green,LED2=IR,LED3=red;twoPD. SFH pin2 and5 anodes;pin6NC.','SFH7016 green/red/IR continuous absolute limits30/40/60mA;AFE can exceed these. NoLED_ON until qualified current/AEC/thermal/exposure profile.','VEMD8080 pin5 anode to AFE PD ground node(GND here);allother7pads cathode. Guard/return geometry not implemented.','Host-fed accelerometer required;referenceKX122 isLastTimeBuy. LIS2DW12 host-feed candidate not yet bound;no directhub compatibility claim.','No skin window/baffle/optical separation/AFEbias/SNR/calibration/algorithm validation. Parts outsidebody;not workinghealthsensor.'])
# Register symbols so cache matches local library for ERC.
defs=[]
for cached in custom.values():
 s=copy.deepcopy(cached);s[1]=s[1].split(':')[1];defs.append(s)
(O/(lib+'.kicad_sym')).write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],*defs])+'\n')
for filename,kind,uri in [('sym-lib-table','KiCad','${KIPRJMOD}/'+lib+'.kicad_sym'),('fp-lib-table','KiCad','${KIPRJMOD}/'+lib+'.pretty')]:
 d=parse((O/filename).read_text());d.append(['lib',['name',lib],['type',kind],['uri',uri],['options',''],['descr','Real optical candidate source geometry']]);(O/filename).write_text(emit(d)+'\n')
d=parse((O/'health.kicad_sch').read_text());d.append(['sheet',['at','220','20'],['size','120','32'],['stroke',['width','.15'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','LED and two photodiodes',['at','220','19','0'],['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],['property','Sheetfile','health-optics.kicad_sch',['at','220','53','0'],['effects',['font',['size','1.27','1.27']],['justify','left','top']]]]);(O/'health.kicad_sch').write_text(emit(d)+'\n')
L=O/(lib+'.pretty');L.mkdir(exist_ok=True)
def head(name,body,court,descr):
 x,y=body;cx,cy=court
 return[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(descr {json.dumps(descr)})',f'(property "Reference" "REF**" (at 0 {-cy-.5}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .07))))',f'(property "Value" "{name}" (at 0 {cy+.5}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .07))))',f'(fp_rect (start {-x/2} {-y/2}) (end {x/2} {y/2}) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',f'(fp_rect (start {-cx} {-cy}) (end {cx} {cy}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
namefp='Vishay_VEMD8080';s=head(namefp,[4.9,2.6],[2.7,1.715],'Vishay84565Rev1.1p4;8Cu0.54x0.55,topviewpin5anode,allotherpinscathode. Mask+.025 project choice,1:1paste provisional. Optics/assembly unqualified.')
for pin,x,y in [('1',-2,1.19),('2',-.69,1.19),('3',.69,1.19),('4',2,1.19),('5',2,-1.19),('6',.69,-1.19),('7',-.69,-1.19),('8',-2,-1.19)]:s.append(f'(pad "{pin}" smd rect (at {x} {y}) (size .54 .55) (layers "F.Cu" "F.Mask" "F.Paste") (solder_mask_margin .025) (solder_paste_margin 0))')
s.append(')');(L/(namefp+'.kicad_mod')).write_text('\n'.join(s)+'\n')
namefp='OSRAM_SFH7016';s=head(namefp,[1.95,1.75],[1.225,1.125],'OSRAMV1.5p13-14;topview5,3,1/6,4,2. Project6individualmask0.4 insteadofsourcecommon1.7x1.55window;exposedCuunchanged.Paste6x0.3atcomponentcenters. Cu rectangles envelope componentpad0.4 andoutward0.1Cuarea;projectinterpretation requiresassembly review.')
for pin,x,y in [('5',-.65,-.575),('3',0,-.575),('1',.65,-.575),('6',-.65,.575),('4',0,.575),('2',.65,.575)]:
 cx=x+(-.05 if x<0 else .05 if x>0 else 0);cy=y+(-.05 if y<0 else .05);sx=.5 if x else .4
 s.append(f'(pad "{pin}" smd rect (at {cx:.3f} {cy:.3f}) (size {sx} .5) (layers "F.Cu"))')
 s.append(f'(pad "" smd rect (at {x} {y}) (size .3 .3) (layers "F.Paste"))')
 s.append(f'(pad "" smd rect (at {x} {y}) (size .4 .4) (layers "F.Mask"))')
s.append(')');(L/(namefp+'.kicad_mod')).write_text('\n'.join(s)+'\n')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
r=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in r.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in r.findall('./nets/net')for n in net.findall('node')};b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==340
for n in set(nets.values()):
 n=n.replace('/','{slash}')if n.startswith('unconnected-')else n
 if b.FindNet(n)is None:b.Add(p.NETINFO_ITEM(b,n))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,(ref,foot)in enumerate([('D1551','OSRAM_SFH7016'),('D1552','Vishay_VEMD8080'),('D1553','Vishay_VEMD8080')]):
 f=plugin.FootprintLoad(str(L),foot);assert f is not None;f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID(lib,foot));f.SetPosition(p.VECTOR2I(p.FromMM(286),p.FromMM(145+8*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[rootid]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  if not pad.GetNumber():continue
  n=nets[ref,pad.GetNumber()];n=n.replace('/','{slash}')if n.startswith('unconnected-')else n;pad.SetNet(b.FindNet(n))
t=p.PCB_TEXT(b);t.SetText('OPTICS REVIEW:343PCB/344schematic\nReal3colorLED+twoPD;crystal footprint missing\nIMU/optics/current limits/fullfit notqualified');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(300),p.FromMM(179)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
print('Added realSFH7016+2VEMD8080;343PCB/344refs. Onlycrystalfootprintmissing;IMU stillunbound.')
