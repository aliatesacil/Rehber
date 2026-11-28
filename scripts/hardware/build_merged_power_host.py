import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Partition eight original switch parts into accepted local v44 card; host links remain open."""
from pathlib import Path
import os,json,re,copy,shutil,hashlib,tempfile,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/sim-host-routing/host';C=R/'hardware/v10/research/merged-sim-power-routing/card';O=R/'hardware/v10/research/merged-power-host';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True);old='rehber-v42-sim-host';name='rehber-v45-power-host';selected={'U3','R11','R12','C13','C14','C17','C18','C902'};sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
manifest=R/'hardware/v10/research/merged-sim-power-routing/review-manifest.json';m=json.loads(manifest.read_text());assert all(sha(R/f)==h for f,h in m['files'].items());sources={Path(__file__),manifest,S/(old+'.kicad_pcb'),R/'hardware/v10/research/vertical-esim/host/netlist.xml',R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py'}
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True);sources.update(q for q in f.rglob('*')if q.is_file())
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
root=child(parse((H/(name+'.kicad_sch')).read_text()),'uuid')[1];xml=E.parse(R/'hardware/v10/research/vertical-esim/host/netlist.xml').getroot();nodes={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in xml.findall('./nets/net')for q in n.findall('node')};ids={ident(ref)for ref in selected}
for ref,n in nodes:
 if ref in selected:ids.update(ident(ref+n+s)for s in ['w','l','nc'])
removed=set()
for filename in ['power_modem_rail.kicad_sch','nrf_module.kicad_sch']:
 f=H/filename;doc=parse(f.read_text());keep=[]
 for q in doc:
  if isinstance(q,list)and children(q,'uuid')and child(q,'uuid')[1]in ids:
   if q[0]=='symbol':removed.add(next(v[2]for v in children(q,'property')if v[1]=='Reference'))
  else:keep.append(q)
 f.write_text(emit(keep)+'\n')
assert removed==selected,removed
shutil.copyfile(C/'PowerBlade.kicad_sym',H/'PowerBlade.kicad_sym');sources.add(C/'PowerBlade.kicad_sym');(H/'PowerBlade.pretty').mkdir(exist_ok=True)
for table,ext in [('fp-lib-table','pretty'),('sym-lib-table','kicad_sym')]:
 f=H/table;t=f.read_text();i=t.rfind(')');f.write_text(t[:i]+'\n(lib(name "PowerBlade")(type "KiCad")(uri "${KIPRJMOD}/PowerBlade.'+ext+'")(options "")(descr "Unqualified static power lap"))\n'+t[i:])
pads=''.join(f'(pad "{i}" smd rect(at 0 {(i-6.5)*.8})(size 1.0 .55)(layers "F.Cu" "F.Mask"))'for i in range(1,13));(H/'PowerBlade.pretty/HOST_LAP12.kicad_mod').write_text('(footprint "HOST_LAP12"(version 20241229)(generator "pcbnew")(layer "F.Cu")(descr "Bare host power lap; custom flex and solder process NOT qualified")(property "Reference" "REF**"(at 0 -5.3)(layer "F.SilkS")(hide yes)(effects(font(size .6 .6))))(property "Value" "STATIC power lap / UNQUALIFIED"(at 0 5.3)(layer "F.Fab")(hide yes)(effects(font(size .6 .6))))(attr smd)(fp_rect(start -.65 -4.8)(end .65 4.8)(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))'+pads+')\n')
lib=next(q for q in children(parse((H/'PowerBlade.kicad_sym').read_text()),'symbol')if q[1]=='LAP12');lib=copy.deepcopy(lib);lib[1]='PowerBlade:LAP12';flag=next(q for q in children(child(parse((H/'nrf_module.kicad_sch').read_text()),'lib_symbols'),'symbol')if q[1]=='power:PWR_FLAG');ports={str(i):n for i,n in enumerate(['PRE_3V8','PRE_3V8','GND','GND','NRF_MAIN_3V8','NRF_MAIN_3V8','GND','GND','NRF_MAIN_REQ','GND','NRF_MAIN_PG','GND'],1)};sid=ident(name+'/power-port-sheet')
write_sheet(H/'static-power-port.kicad_sch',name,root,sid,[{'ref':'J2101','lib':'PowerBlade:LAP12','value':'STATIC power lap / UNQUALIFIED','footprint':'PowerBlade:HOST_LAP12','pins':ports,'xy':[100.33,100.33]},{'ref':'#FLGHOST2101','lib':'power:PWR_FLAG','value':'PWR_FLAG','footprint':'','pins':{'1':'NRF_MAIN_3V8'},'xy':[200.66,100.33]}],{'PowerBlade:LAP12':lib,'power:PWR_FLAG':flag},['U3 and seven original passives now live on merged SIM/power card v44.','NRF_MAIN_3V8 PWR_FLAG models delivered daughter output, not an independent supply.','Pins1..12 correspond electrically to J2102; physical flex and current NOT qualified.'])
f=H/(name+'.kicad_sch');raw=f.read_text();i=raw.rfind(')');raw=raw[:i]+f'''(sheet(at 455 335)(size 110 28)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sid})(property "Sheetname" "static-power-port"(at 455 334 0)(effects(font(size 1 1))))(property "Sheetfile" "static-power-port.kicad_sch"(at 455 364 0)(effects(font(size 1 1))))(instances(project "{name}"(path "/{root}"(page "63")))))\n'''+raw[i:];f.write_text(raw)
def blocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
raw=(S/(old+'.kicad_pcb')).read_text();codes={v[1]:v[2]for v in children(parse(raw),'net')};byname={v:k for k,v in codes.items()};cuts=[];removed_cu=[];removed_pads=[]
for a,z,t in blocks(raw):
 if t.startswith('(footprint')and any('(property "Reference" "'+ref+'"'in t for ref in selected):
  cuts.append((a,z));node=parse(t);removed_pads.extend(child(q,'uuid')[1]for q in children(node,'pad'))
 elif t.startswith('(segment')or t.startswith('(via'):
  nc=re.search(r'\(net (\d+)\)',t)
  if nc and codes[nc[1]]in ['NRF_MAIN_CT','NRF_MAIN_QOD']:cuts.append((a,z));removed_cu.append({'uuid':re.search(r'\(uuid "([^"\n]+)"\)',t)[1],'net':codes[nc[1]]})
assert len(removed_pads)==22 and len(removed_cu)==90
for a,z in reversed(cuts):raw=raw[:a]+raw[z:]
# Build one new port in a temporary native board, then insert its net-correct block.
b=p.BOARD()
for net in sorted(set(ports.values())):b.Add(p.NETINFO_ITEM(b,net))
fp=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP).FootprintLoad(str(H/'PowerBlade.pretty'),'HOST_LAP12');b.Add(fp);fp.SetReference('J2101');fp.SetValue('STATIC power lap / UNQUALIFIED');fp.SetFPID(p.LIB_ID('PowerBlade','HOST_LAP12'));fp.SetPosition(p.VECTOR2I(p.FromMM(125.8),p.FromMM(112.1)));fp.SetPath(p.KIID_PATH('/'+root+'/'+sid+'/'+ident('J2101')));fp.Reference().SetVisible(False);fp.Value().SetVisible(False);fp.m_Uuid.Clone(p.KIID(ident(name+'/J2101')))
for field in fp.GetFields():field.m_Uuid.Clone(p.KIID(ident(name+'/J2101/field/'+field.GetName())))
for i,q in enumerate(fp.GraphicalItems()):q.m_Uuid.Clone(p.KIID(ident(name+'/J2101/graphic/'+str(i))))
for q in fp.Pads():q.m_Uuid.Clone(p.KIID(ident(name+'/J2101/pad/'+q.GetNumber())));q.SetNet(b.FindNet(ports[q.GetNumber()]));q.SetPinFunction('IN'if q.GetNumber()in ['1','2']else'OUT'if q.GetNumber()in ['5','6']else'REQ'if q.GetNumber()=='9'else'PG'if q.GetNumber()=='11'else'GND');q.SetPinType('passive')
with tempfile.TemporaryDirectory(prefix='host-power-port-')as td:
 f=Path(td)/'port.kicad_pcb';p.SaveBoard(str(f),b);nc={v[1]:v[2]for v in children(parse(f.read_text()),'net')};block=next(t for _,_,t in blocks(f.read_text())if t.startswith('(footprint'));block=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+byname[nc[m[1]]],block);i=raw.rfind(')');raw=raw[:i]+block+'\n'+raw[i:]
target=H/(name+'.kicad_pcb');target.write_text(raw);board=p.LoadBoard(str(target));assert len(board.GetFootprints())==284 and len(board.GetTracks())==704;p.ZONE_FILLER(board).Fill(board.Zones());p.SaveBoard(str(target),board)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(H/'drc.json'),str(target)])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(H/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
report={'status':'EIGHT_POWER_PARTS_PARTITIONED_ONCE_HOST_ROUTES_AND_PHYSICAL_LINK_OPEN','host_project':str(target.with_suffix('.kicad_pro').relative_to(R)),'card_project':str((C/'rehber-merged-sim-power-routing.kicad_pro').relative_to(R)),'migrated_original_refs':sorted(selected),'migrated_pad_UUIDs':sorted(removed_pads),'host_refs':284,'card_refs':17,'host_original_copper_retained':704,'internal_CT_QOD_copper_removed':removed_cu,'internal_CT_QOD_host_XML_nodes_must_be_zero':True,'initial_host_port_anchor_body_mm':[25.8,12.1],'host_port_pin_map':ports,'host_port_to_network_NOT_routed':True,'card_and_source_host_NOT_modified':True,'static_combined_or_separate_flex_NOT_designed':True,'original_main_and_camera_collisions_NOT_resolved':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}};(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
