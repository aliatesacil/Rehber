import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Migrate seven unchanged SIM components to a vertical card, with matching native lap ports."""
from pathlib import Path
import os,json,re,hashlib,shutil,copy,tempfile,subprocess,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/vertical-esim-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet,box_symbol
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/main-camera-reservation';O=R/'hardware/v10/research/vertical-esim';H=O/'host';D=O/'card'
for f in [O,H,D]:f.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old='rehber-v39-camera-motion-reservation';host='rehber-v41-esim-host';card='rehber-vertical-esim';selected={'U910','C933','C930','C931','C932','R923','C908'};ports={'1':'SIM_1V8','2':'GND','3':'ESIM_CLK','4':'GND','5':'ESIM_IO','6':'GND','7':'ESIM_RST','8':'GND'};symbols=box_symbol('VerticalSIM:STATIC_LAP8',[(i,'VCC'if i==1 else'GND'if i%2==0 else'CLK'if i==3 else'IO'if i==5 else'RST','passive')for i in range(1,9)])
sources={Path(__file__),R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py',S/(old+'.kicad_pcb'),S/'netlist.xml',S/'nrf_esim.kicad_sch'}
# Standalone local libraries and all existing hierarchy remain usable.
for dest,name in [(H,host),(D,card)]:
 for f in S.iterdir():
  if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):
   shutil.copytree(f,dest/f.name,dirs_exist_ok=True);sources.update(q for q in f.rglob('*')if q.is_file())
  elif f.suffix in ['.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']or(dest==H and f.suffix=='.kicad_sch'):
   (dest/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));sources.add(f)
 for table,ext in [('fp-lib-table','pretty'),('sym-lib-table','kicad_sym')]:
  f=dest/table;t=f.read_text();i=t.rfind(')');f.write_text(t[:i]+'\n(lib(name "VerticalSIM")(type "KiCad")(uri "${KIPRJMOD}/VerticalSIM.'+ext+'")(options "")(descr "Static solder lap prototype; not qualified connector"))\n'+t[i:])
 local=copy.deepcopy(symbols);local[1]='STATIC_LAP8';(dest/'VerticalSIM.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+emit(local)+'\n)\n');(dest/'VerticalSIM.pretty').mkdir(exist_ok=True)
 # Row direction differs on the upright card; pin numbers follow same global Y.
 for short,axis in [('HOST_LAP8','Y'),('CARD_LAP8','X')]:
  pads=[]
  for i in range(1,9):
   t=(i-4.5)*.4;x,y=(0,t)if axis=='Y'else(t,0);w,h=(1.0,.18)if axis=='Y'else(.18,1.0);pads.append(f'(pad "{i}" smd rect(at {x} {y})(size {w} {h})(layers "F.Cu" "F.Mask"))')
  a,b,c,d=(-.65,-1.6,.65,1.6)if axis=='Y'else(-1.6,-.65,1.6,.65)
  text=f'''(footprint "{short}" (version 20241229)(generator "pcbnew")(layer "F.Cu")
(descr "Bare static lap lands; custom flexible interconnect and solder process NOT qualified; no paste assumed")
(property "Reference" "REF**"(at 0 -2 0)(layer "F.SilkS")(hide yes)(effects(font(size .6 .6))))
(property "Value" "STATIC_LAP8_REVIEW"(at 0 2 0)(layer "F.Fab")(hide yes)(effects(font(size .6 .6))))
(attr smd)(fp_rect(start {a} {b})(end {c} {d})(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))
'''+''.join(pads)+'\n)\n';(dest/'VerticalSIM.pretty'/(short+'.kicad_mod')).write_text(text)
# Partition exact symbol/wire/label blocks using their deterministic original IDs.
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
source_doc=parse((S/'nrf_esim.kicad_sch').read_text());xml=E.parse(S/'netlist.xml').getroot();components={c.get('ref'):c for c in xml.findall('./components/comp')};nodes={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in xml.findall('./nets/net')for q in n.findall('node')};ids=set()
for ref in selected:
 ids.add(ident(ref))
 for r,n in nodes:
  if r==ref:ids.update(ident(ref+n+s)for s in ['w','l','nc'])
selected_objects=[];retained_objects=[]
for q in source_doc:
 if isinstance(q,list)and children(q,'uuid')and child(q,'uuid')[1]in ids:selected_objects.append(q)
 else:retained_objects.append(q)
actual={next(a[2]for a in children(q,'property')if a[1]=='Reference')for q in selected_objects if q[0]=='symbol'};assert actual==selected
srcroot=child(parse((S/(old+'.kicad_sch')).read_text()),'uuid')[1];sid=components['U910'].find('sheetpath').get('tstamps').strip('/');droot=ident(card+'/root')
# Host retains three original SIM series resistors on the original sheet.
hdoc=copy.deepcopy(retained_objects)
for q in children(hdoc,'symbol'):
 for v in children(child(q,'instances'),'project'):v[1]=host
(H/'nrf_esim.kicad_sch').write_text(emit(hdoc)+'\n')
ddoc=[q for q in source_doc if not(isinstance(q,list)and q[0]in ['symbol','wire','global_label','no_connect','text'])]+copy.deepcopy(selected_objects)
for q in children(ddoc,'symbol'):
 for v in children(child(q,'instances'),'project'):
  v[1]=card
  for pa in children(v,'path'):pa[1]=pa[1].replace(srcroot,droot)
(D/'nrf_esim.kicad_sch').write_text(emit(ddoc)+'\n')
# Each board gets a local interface sheet. Daughter power flag describes supply
# arriving through this harness, not a locally invented independent source.
for dest,name,root,ref,fp in [(H,host,srcroot,'J2001','HOST_LAP8'),(D,card,droot,'J2002','CARD_LAP8')]:
 psid=ident(name+'/port-sheet');parts=[{'ref':ref,'lib':'VerticalSIM:STATIC_LAP8','value':'STATIC eSIM lap / UNQUALIFIED','footprint':'VerticalSIM:'+fp,'pins':ports,'xy':[110.49,80.01]}];custom={'VerticalSIM:STATIC_LAP8':symbols,'power:PWR_FLAG':next(q for q in children(child(parse((S/'nrf_module.kicad_sch').read_text()),'lib_symbols'),'symbol')if q[1]=='power:PWR_FLAG')};sources.add(S/'nrf_module.kicad_sch')
 if dest==D:parts.append({'ref':'#FLGSIM2001','lib':'power:PWR_FLAG','value':'PWR_FLAG','footprint':'','pins':{'1':'SIM_1V8'},'xy':[170.18,80.01]})
 if dest==D:parts.append({'ref':'#FLGSIM2002','lib':'power:PWR_FLAG','value':'PWR_FLAG','footprint':'','pins':{'1':'GND'},'xy':[195.58,80.01]})
 write_sheet(dest/'static-sim-port.kicad_sch',name,root,psid,parts,custom,['Pins1..8 match across the static harness; repeated GND provides returns.','Custom solder lap, flex material, bend radius, retention and assembly NOT qualified.','Daughter SIM_1V8 power flag models supply delivered from U901 through J2001/J2002; no new supply.'])
 def sheet(filename,subid,page):return ['sheet',['at','455'if page>10 else'30',str(300 if page>10 else 30+page*35)],['size','110','28'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',subid],['property','Sheetname',filename.removesuffix('.kicad_sch'),['at','455'if page>10 else'30',str(299 if page>10 else 29+page*35),'0'],['effects',['font',['size','1','1']]]],['property','Sheetfile',filename,['at','455'if page>10 else'30',str(329 if page>10 else 59+page*35),'0'],['effects',['font',['size','1','1']]]],['instances',['project',name,['path','/'+root,['page',str(page)]]]]]
 rootfile=dest/(name+'.kicad_sch')
 if dest==H:
  raw=rootfile.read_text();i=raw.rfind(')');rootfile.write_text(raw[:i]+emit(sheet('static-sim-port.kicad_sch',psid,62))+'\n'+raw[i:])
 else:rootfile.write_text('(kicad_sch(version 20250114)(generator "eeschema")(uuid '+droot+')(paper "A3")\n'+emit(sheet('nrf_esim.kicad_sch',sid,1))+'\n'+emit(sheet('static-sim-port.kicad_sch',psid,2))+'\n(embedded_fonts no))\n')
for dest,name in [(H,host),(D,card)]:
 f=dest/(name+'.kicad_sch');f.write_text(re.sub(r'\(page (\d+)\)',lambda m:'(page "'+m[1]+'")',f.read_text()))
# Export authoritative netlists first, including the new ports.
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
def run(dest,label,args):
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=300);(dest/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
for dest,name in [(H,host),(D,card)]:run(dest,'netlist',['sch','export','netlist','--format','kicadxml','-o',str(dest/'netlist.xml'),str(dest/(name+'.kicad_sch'))])
# Main native PCB loses only the seven migrated footprints, with no incident tracks.
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));by={f.GetReference():f for f in b.GetFootprints()};b.BuildConnectivity();cn=b.GetConnectivity();assert all(not cn.GetConnectedTracks(pad)for ref in selected for pad in by[ref].Pads())
raw=(S/(old+'.kicad_pcb')).read_text();cuts=[(a,z)for a,z,t in blocks(raw)if t.startswith('(footprint')and any('(property "Reference" "'+ref+'"'in t for ref in selected)];assert len(cuts)==7
for a,z in reversed(cuts):raw=raw[:a]+raw[z:]
oldnets={v[2]:v[1]for v in children(parse(raw),'net')}
# Create the new daughter board, keeping every original component/pad UUID.
cardboard=p.BOARD();cardboard.SetCopperLayerCount(4);cardboard.GetDesignSettings().SetBoardThickness(p.FromMM(.4))
for net in sorted({n for (ref,_),(n,_,_)in nodes.items()if ref in selected}|set(ports.values())):cardboard.Add(p.NETINFO_ITEM(cardboard,net))
poses={'U910':[8.6,3.0,0],'C933':[13.4,1.45,90],'C908':[13.4,3.3,90],'C930':[1.1,3.65,180],'C931':[3.6,3.65,180],'C932':[1.1,5.0,180],'R923':[3.6,5.0,0]}
for ref in sorted(selected):
 fp=by[ref];b.Remove(fp);cardboard.Add(fp)
 if fp.GetLayer()!=p.F_Cu:fp.Flip(fp.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 x,y,a=poses[ref];fp.SetOrientationDegrees(a);fp.SetPosition(p.VECTOR2I(round((100+x)*1000000),round((100+y)*1000000)));path=p.KIID_PATH()
 for v in [droot,sid,ident(ref)]:path.push_back(p.KIID(v))
 fp.SetPath(path)
 for pad in fp.Pads():pad.SetNet(cardboard.FindNet(nodes[ref,pad.GetNumber()][0]))if pad.GetNumber()else None
# Correct 15x6mm outline at board coordinate100mm.
for x,y,X,Y in [(0,0,15,0),(15,0,15,6),(15,6,0,6),(0,6,0,0)]:
 line=p.PCB_SHAPE();line.SetShape(p.SHAPE_T_SEGMENT);line.SetLayer(p.Edge_Cuts);line.SetStart(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));line.SetEnd(p.VECTOR2I(p.FromMM(100+X),p.FromMM(100+Y)));cardboard.Add(line)
# Make ports directly from the embedded local geometry.
for dest,name,board,ref,short,anchor,root in [(H,host,None,'J2001','HOST_LAP8',[24.05,5.175],srcroot),(D,card,cardboard,'J2002','CARD_LAP8',[2.175,1.6],droot)]:
 temp=board if board is not None else p.BOARD()
 if board is None:
  for net in sorted(set(ports.values())):temp.Add(p.NETINFO_ITEM(temp,net))
 plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);fp=plugin.FootprintLoad(str(dest/'VerticalSIM.pretty'),short);fp.SetReference(ref);fp.SetValue('STATIC eSIM lap / UNQUALIFIED');fp.SetFPID(p.LIB_ID('VerticalSIM',short));temp.Add(fp);fp.Reference().SetVisible(False);fp.Value().SetVisible(False);fp.SetPosition(p.VECTOR2I(round((100+anchor[0])*1000000),round((100+anchor[1])*1000000)));path=p.KIID_PATH()
 for v in [root,ident(name+'/port-sheet'),ident(ref)]:path.push_back(p.KIID(v))
 fp.SetPath(path)
 for pad in fp.Pads():pad.SetNet(temp.FindNet(ports[pad.GetNumber()]));pad.SetPinFunction('VCC'if pad.GetNumber()=='1'else'GND'if int(pad.GetNumber())%2==0 else'CLK'if pad.GetNumber()=='3'else'IO'if pad.GetNumber()=='5'else'RST');pad.SetPinType('passive')
 if board is None:
  with tempfile.TemporaryDirectory(prefix='sim-host-port-')as td:
   q=Path(td)/'port.kicad_pcb';p.SaveBoard(str(q),temp);code_to_name={v[1]:v[2]for v in children(parse(q.read_text()),'net')};block=next(t for _,_,t in blocks(q.read_text())if t.startswith('(footprint'));block=re.sub(r'\(net (\d+)(?=[\s)])',lambda m:'(net '+oldnets[code_to_name[m[1]]],block);i=raw.rfind(')');raw=raw[:i]+'\n'+block+'\n'+raw[i:]
(H/(host+'.kicad_pcb')).write_text(raw);p.SaveBoard(str(D/(card+'.kicad_pcb')),cardboard)
# Deterministic IDs for the newly added port/outline geometry only.
for dest,name,portref in [(H,host,'J2001'),(D,card,'J2002')]:
 f=dest/(name+'.kicad_pcb');raw=f.read_text();edits=[];edge_index=0
 for a,z,t in blocks(raw):
  node=parse(t)
  if node[0]=='footprint'and any(v[1:3]==['Reference',portref]for v in children(node,'property')):
   counter=[0]
   def stable(m):
    i=counter[0];counter[0]+=1;return '(uuid "'+ident(name+'/'+portref+'/object/'+str(i))+'")'
   edits.append((a,z,re.sub(r'\(uuid "[^"\n]+"\)',stable,t)))
  elif dest==D and node[0]=='gr_line':
   edits.append((a,z,re.sub(r'\(uuid "[^"\n]+"\)',lambda m:'(uuid "'+ident(name+'/edge/'+str(edge_index))+'")',t)));edge_index+=1
 for a,z,t in reversed(edits):raw=raw[:a]+t+raw[z:]
 f.write_text(raw)

shutil.copyfile(D/(card+'.kicad_pcb'),D/'unrouted.kicad_pcb')
for dest,name in [(H,host),(D,card)]:
 run(dest,'erc',['sch','erc','--format','json','-o',str(dest/'erc.json'),str(dest/(name+'.kicad_sch'))]);run(dest,'drc',['pcb','drc','--format','json','--schematic-parity','-o',str(dest/'drc.json'),str(dest/(name+'.kicad_pcb'))])
report={'status':'SEVEN_UNCHANGED_SIM_PARTS_MIGRATED_TO_NATIVE_VERTICAL_CARD_WITH_EIGHT_MATCHED_STATIC_LAP_PINS','host_project':str((H/(host+'.kicad_pro')).relative_to(R)),'card_project':str((D/(card+'.kicad_pro')).relative_to(R)),'migrated_refs':sorted(selected),'host_refs':291,'card_refs':8,'system_refs_health45_camera65_included':409,'ports_by_pin':ports,'host_port_ref':'J2001','card_port_ref':'J2002','card_size_thickness_mm':[15,6,.4],'card_native_poses_body_mm_deg':poses,'vertical_transform_native_uvz_to_global':'global=[21.65+z,3.0+u,3.0+v]; board thickness0..0.4 normal+X','host_port_anchor_body_mm':[24.05,5.175],'new_static_flex_not_operator_or_assembly_qualified':True,'old_main794_copper_items_NOT_modified':True,'card_routing_NOT_done':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
