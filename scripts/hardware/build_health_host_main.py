import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Migrate health44 to frozen auxiliary45; add native matching host16pad."""
from pathlib import Path
import os,json,hashlib,copy,shutil,re,subprocess,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-host-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/split-camera-main';A=R/'hardware/v10/research/under-battery-health';O=R/'hardware/v10/research/health-host-main';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage';old='rehber-v27-split-camera-main';name='rehber-v28-health-host-main';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',R/'scripts/common/kicad_sheet_writer.py',S/'netlist.xml',S/(old+'.kicad_pcb'),A/'native-check.json',A/'external-interface.kicad_sch',A/'HealthAux.pretty/LAP16_UNQUALIFIED.kicad_mod'}
original=E.parse(S/'netlist.xml').getroot();removed={c.get('ref') for c in original.findall('./components/comp') if 'health' in c.find('sheetpath').get('names').lower()};assert len(removed)==44
for f in S.iterdir():
 if f.is_dir() and (f.name.endswith('.pretty') or f.name=='project-libraries'):
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={v for v in f.rglob('*') if v.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_sym'] or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:
  if f.name.startswith('health') and f.suffix=='.kicad_sch':continue
  (O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
def blocks(raw):
 depth=0;quoted=False;escaped=False;start=None
 for i,ch in enumerate(raw):
  if quoted:
   if escaped:escaped=False
   elif ch=='\\':escaped=True
   elif ch=='"':quoted=False
   continue
  if ch=='"':quoted=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
 assert depth==0 and not quoted
root=O/(name+'.kicad_sch');raw=root.read_text();cuts=[(a,b) for a,b,t in blocks(raw) if t.startswith('(sheet') and '"health.kicad_sch"' in t];assert len(cuts)==1;a,b=cuts[0];raw=raw[:a]+raw[b:];root.write_text(raw);rootid=child(parse(raw),'uuid')[1]
ports=json.loads((A/'native-check.json').read_text())['port16_nets_by_pin'];assert len(ports)==16
doc=parse((A/'external-interface.kicad_sch').read_text());symbol=next(v for v in children(child(doc,'lib_symbols'),'symbol') if v[1]=='HealthAux:PORT16');sid=ident(name+'/health-host-port')
write_sheet(O/'health-host-port.kicad_sch',name,rootid,sid,[{'ref':'J1901','lib':'HealthAux:PORT16','value':'16pad HEALTH HOST / static flex unqualified','footprint':'HealthAux:LAP16_UNQUALIFIED','pins':ports,'xy':[110.49,80.01]}],{'HealthAux:PORT16':symbol},['Health44 migrated to separate skin-side45ref board;no duplicate health44 remains in this main candidate.','J1901pins1..16 match J1902 same-number nets;repeatedGND/3V3 are bare-contact reservations,not rated connector/flex.','Static flex routing,return paths,voltage drop/ADC accuracy,I2C capacitance,retention and actual assembly not qualified.','Main294retained footprints/pin graph unchanged;hostport selected native B-face XY candidate only,not complete body/component-height fit.'])
local=copy.deepcopy(symbol);local[1]='PORT16';(O/'HealthAux.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+emit(local)+'\n)\n');(O/'HealthAux.pretty').mkdir(exist_ok=True);shutil.copyfile(A/'HealthAux.pretty/LAP16_UNQUALIFIED.kicad_mod',O/'HealthAux.pretty/LAP16_UNQUALIFIED.kicad_mod')
for filename,ext in [('fp-lib-table','pretty'),('sym-lib-table','kicad_sym')]:
 f=O/filename;s=f.read_text();i=s.rfind(')');s=s[:i]+'\n(lib(name "HealthAux")(type "KiCad")(uri "${KIPRJMOD}/HealthAux.'+ext+'")(options "")(descr "Frozen auxiliary interface geometry"))\n'+s[i:];f.write_text(s)
sheet=['sheet',['at','455','255'],['size','100','28'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','Health host interface',['at','455','254','0'],['effects',['font',['size','1','1']]]],['property','Sheetfile','health-host-port.kicad_sch',['at','455','284','0'],['effects',['font',['size','1','1']]]],['instances',['project',name,['path','/'+rootid,['page','61']]]]]
raw=root.read_text();i=raw.rfind(')');root.write_text(raw[:i]+emit(sheet).replace('(page 61)','(page "61")')+'\n'+raw[i:])
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(label,args):
 proc=subprocess.run([cli,*args],capture_output=True,text=True);(O/(label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,(label,proc.stdout,proc.stderr)
run('netlist',['sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(root)])
x=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in x.findall('./components/comp')};nodes={(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')};assert len(cs)==295
raw=(S/(old+'.kicad_pcb')).read_text();cuts=[(a,b) for a,b,t in blocks(raw) if t.startswith('(footprint ') and any('(property "Reference" "'+ref+'"' in t for ref in removed)];assert len(cuts)==44
for a,b in reversed(cuts):raw=raw[:a]+raw[b:]
oldnets={v[2]:v[1] for v in children(parse(raw),'net')};assert set(ports.values())<=set(oldnets)
temp=p.BOARD()
for net in sorted(set(ports.values())):temp.Add(p.NETINFO_ITEM(temp,net))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);fp=plugin.FootprintLoad(str(O/'HealthAux.pretty'),'LAP16_UNQUALIFIED');fp.SetReference('J1901');fp.SetValue(cs['J1901'].findtext('value'));fp.SetFPID(p.LIB_ID('HealthAux','LAP16_UNQUALIFIED'));temp.Add(fp);fp.Reference().SetVisible(False);fp.Value().SetVisible(False);fp.Flip(fp.GetPosition(),False)
path=p.KIID_PATH()
for uid in [rootid,sid,ident('J1901')]:path.push_back(p.KIID(uid))
fp.SetPath(path)
for pad in fp.Pads():
 net,func,typ=nodes['J1901',pad.GetNumber()];pad.SetNet(temp.FindNet(net));pad.SetPinFunction(func or '');pad.SetPinType(typ or '')
# Native XY candidates found against unchanged main outline minus0.20mm
# moving-window reserve, B courtyards+0.10mm and0.60mm edge inset. DRC rejects
# candidate if ANY new J1901 violation occurs, including actual rule areas.
candidates=[(34.9,3.1,0),(41.8,3.5,90)];trials=[]
for bx,by,rotation in candidates:
 fp.SetOrientationDegrees(rotation);bb=[g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer()==p.B_CrtYd];fp.Move(p.VECTOR2I(p.FromMM(100+bx)-min(v.GetLeft() for v in bb),p.FromMM(100+by)-min(v.GetTop() for v in bb)))
 tmp=O/'port-native.kicad_pcb';p.SaveBoard(str(tmp),temp);t=tmp.read_text();code_to_name={v[1]:v[2] for v in children(parse(t),'net')};newfp=next(block for a,b,block in blocks(t) if block.startswith('(footprint '));newfp=re.sub(r'\(net\s+(\d+)(?=[\s)])',lambda m:'(net '+('0' if m[1]=='0' else oldnets[code_to_name[m[1]]]),newfp)
 i=raw.rfind(')');(O/(name+'.kicad_pcb')).write_text(raw[:i]+'\n'+newfp+'\n'+raw[i:]);run('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'drc.json'),str(O/(name+'.kicad_pcb'))]);dr=json.loads((O/'drc.json').read_text());hits=[v for v in dr['violations'] if any('J1901' in item['description'] for item in v['items'])];trials.append({'lower_left_body_XY_mm':[bx,by],'rotation_deg':rotation,'new_port_DRC_violations':hits})
 if not hits:break
else:raise AssertionError(trials)
tmp.unlink();run('erc',['sch','erc','--format','json','-o',str(O/'erc.json'),str(root)])
report={'status':'NATIVE_MAIN295_WITH_HEALTH44_MIGRATED_TO_AUX45','retained_main_refs':294,'main_total_refs':295,'migrated_health_refs':sorted(removed),'auxiliary_refs':45,'moving_camera_refs':65,'system_board_reference_count':405,'two_new_health_interface_refs':['J1901','J1902'],'source_health_port_pins':ports,'host_port_native_B_XY_trials':trials,'accepted_host_port_body_XY_mm':[bx,by],'accepted_rotation_deg':rotation,'native_copper_cleanup_not_done':True,'static_flex_not_yet_designed':True,'full_component_body_fit_not_proven':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','main_total_refs','accepted_host_port_body_XY_mm','accepted_rotation_deg']}))
