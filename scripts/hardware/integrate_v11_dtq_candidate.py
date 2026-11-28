#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate full238 conditional DTQ candidate; preserve all other electrical parts."""
from pathlib import Path
import copy,hashlib,json,os,shutil,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
from kicad_sheet_writer import box_symbol,write_sheet,ident
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';S=B/'nrf9151-compact-complete/full-candidate';O=B/'nrf9151-joint-layout';F=O/'dtq-full-candidate';F.mkdir(exist_ok=True)
oldname='rehber-v11-ground-microvia';name='rehber-v11-dtq-candidate';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
T=B/'nrf9151-ground-capacity/dtq-reference';mapping={'1':'NRF_GPIO_3V3','2':'GND','3':'LNA_EN_IN','4':'LNA_EN_1V8','5':'NRF_GPIO_3V3','6':'LNA_1V8'}
sources=[Path(__file__),T/'reference-check.json',T/'RehberDtq.pretty/TI_DTQ0006A_TXU0101_SOURCE_REVIEW.kicad_mod',S/(oldname+'.kicad_pcb'),S/'netlist.xml',S/(oldname+'.kicad_pro'),S/(oldname+'.kicad_dru'),S/'fp-lib-table',S/'sym-lib-table',R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py',B/'nrf9151-compact-complete/ground-group-problem.json']+list(S.glob('*.kicad_sch'))
before={str(f.relative_to(R)):sha(f) for f in sources}
for f in S.glob('*.kicad_sch'):(F/(name+'.kicad_sch' if f.stem==oldname else f.name)).write_text(f.read_text().replace(oldname,name))
for f in S.glob('*.kicad_sym'):shutil.copyfile(f,F/f.name)
for table_name in ['fp-lib-table','sym-lib-table']:
 table=parse((S/table_name).read_text())
 for lib in children(table,'lib'):
  uri=child(lib,'uri');target=Path(uri[1].replace('${KIPRJMOD}',str(S))).resolve();uri[1]='${KIPRJMOD}/'+os.path.relpath(target,F)
 if table_name=='fp-lib-table':table.append(['lib',['name','RehberDtq'],['type','KiCad'],['uri','${KIPRJMOD}/RehberDtq.pretty'],['options',''],['descr','Conditional source-reviewed DTQ candidate']])
 else:table.append(['lib',['name','RehberDtq'],['type','KiCad'],['uri','${KIPRJMOD}/RehberDtq.kicad_sym'],['options',''],['descr','Single A-to-B translator candidate']])
 (F/table_name).write_text(emit(table)+'\n')
libid='RehberDtq:TXU0101_DTQ';defs=[('1','VCCA','power_in'),('2','GND','power_in'),('3','A','input'),('4','BY','output'),('5','OE','input'),('6','VCCB','power_in')];sym=box_symbol(libid,defs)
(F/'RehberDtq.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit([*sym[:1],sym[1].split(':')[1],*sym[2:]])+')\n')
sheet=F/'nrf_gnss_power.kicad_sch';tree=parse(sheet.read_text());instance=next(x for x in children(tree,'symbol') if next(y[2] for y in children(x,'property') if y[1]=='Reference')=='U909');xy=[float(x) for x in child(instance,'at')[1:3]]
path=child(child(child(instance,'instances'),'project'),'path')[1].split('/');assert len(path)==3
part=dict(ref='U909',lib=libid,value='TXU0101DTQR / LOAD AND ASSEMBLY TBD',footprint='RehberDtq:TI_DTQ0006A_TXU0101_SOURCE_REVIEW',pins=mapping,xy=xy,source='https://www.ti.com/lit/ds/symlink/txu0101.pdf')
tmp=O/'dtq-one-part.kicad_sch';write_sheet(tmp,name,path[1],path[2],[part],{libid:sym},[]);replacement=parse(tmp.read_text())
remove={ident('U909')}|{ident('U909'+str(i)+suffix) for i in range(1,9) for suffix in ['nc','w','l']}
kept=[];removed=[]
for x in tree:
 if isinstance(x,list) and children(x,'uuid') and child(x,'uuid')[1] in remove:removed.append(x);continue
 kept.append(x)
assert len(removed)==16,len(removed)
libs=child(kept,'lib_symbols');oldlib=child(instance,'lib_id')[1];libs[:]=[x for x in libs if not isinstance(x,list) or x[0]!='symbol' or x[1]!=oldlib];libs.append(sym)
kept.extend(x for x in replacement if isinstance(x,list) and x[0] in ['symbol','wire','global_label','no_connect'])
for text in children(kept,'text'):
 if 'U909 translates' in text[1]:text[1]='COEX0 is VDD_GPIO-domain; conditional single-channel U909 translates to shared LNA_1V8. Load/power/assembly qualification open.'
sheet.write_text(emit(kept)+'\n')
b=p.LoadBoard(str(S/(oldname+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()};old=fps['U909']
def sig(f):return (f.GetValue(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),(str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize())) for a in f.Pads()))
preserved={ref:sig(f) for ref,f in fps.items() if ref!='U909'}
plug=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);f=plug.FootprintLoad(str(T/'RehberDtq.pretty'),'TI_DTQ0006A_TXU0101_SOURCE_REVIEW')
f.SetReference('U909');f.SetValue(part['value']);f.SetPath(old.GetPath())
assert old.GetLayer()==p.F_Cu and old.GetOrientationDegrees()==0
f.SetPosition(old.GetPosition());b.DeleteNative(old);b.Add(f)
for pad in f.Pads():
 if pad.GetNumber():pad.SetNet(b.FindNet(mapping[pad.GetNumber()]))
lib=F/'RehberDtq.pretty';lib.mkdir(exist_ok=True);plug.FootprintSave(str(lib),plug.FootprintLoad(str(T/'RehberDtq.pretty'),'TI_DTQ0006A_TXU0101_SOURCE_REVIEW'))
assert len(list(b.GetFootprints()))==238 and all(sig(g)==preserved[g.GetReference()] for g in b.GetFootprints() if g.GetReference()!='U909')
for text in b.GetDrawings():
 if isinstance(text,p.PCB_TEXT) and '238-PART CANDIDATE' in text.GetText():text.SetText(text.GetText()+'\nU909 DTQ CONDITIONAL CANDIDATE; FULL RELOCATION/LOAD/ASSEMBLY OPEN')
board=F/(name+'.kicad_pcb');p.SaveBoard(str(board),b);board.with_suffix('.kicad_pro').write_bytes((S/(oldname+'.kicad_pro')).read_bytes())
board.with_suffix('.kicad_dru').write_text((S/(oldname+'.kicad_dru')).read_text()+'\n'+(T/'dtq-coex-reference.kicad_dru').read_text().split('(version 1)',1)[1])
def run(args):
 r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True);assert r.returncode==0,r.stderr
run(['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(F/(name+'.kicad_sch'))]);run(['sch','erc','--format','json','-o',str(F/'erc.json'),str(F/(name+'.kicad_sch'))]);run(['pcb','drc','--format','json','-o',str(F/'drc.json'),str(board)])
def nets(file):return {(n.get('ref'),n.get('pin')):net.get('name') for net in E.parse(file).getroot().findall('nets/net') for n in net.findall('node') if not net.get('name').startswith('unconnected-')}
prior=nets(S/'netlist.xml');new=nets(F/'netlist.xml');assert {k:v for k,v in new.items() if k[0]!='U909'}=={k:v for k,v in prior.items() if k[0]!='U909'}
assert {k[1]:v for k,v in new.items() if k[0]=='U909'}==mapping and len(new)==769
native=p.LoadBoard(str(board));actual={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in native.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname()};assert actual==new
err=json.loads((F/'erc.json').read_text());assert not any(s['violations'] for s in err['sheets']),err
model=json.loads((B/'nrf9151-compact-complete/ground-group-problem.json').read_text());entry=next(e for e in model['entries'] if e['ref']=='U909');oldoptions=copy.deepcopy(entry['options']);entry['options']=[];points={'1':[], '6':[]}
for i,o in enumerate(oldoptions):
 temporary=p.BOARD();g=plug.FootprintLoad(str(T/'RehberDtq.pretty'),'TI_DTQ0006A_TXU0101_SOURCE_REVIEW');temporary.Add(g);g.SetPosition(p.VECTOR2I(0,0));g.SetReference('U909')
 if o['side']=='B':g.Flip(g.GetPosition(),False)
 g.Rotate(g.GetPosition(),p.EDA_ANGLE(o['rotation']*90,p.DEGREES_T))
 boxes=[s.GetBoundingBox() for s in g.GraphicalItems() if s.GetLayer()==(p.F_CrtYd if o['side']=='F' else p.B_CrtYd)]
 l=min(z.GetLeft() for z in boxes)//1000-2;t=min(z.GetTop() for z in boxes)//1000-2;r=-(-max(z.GetRight() for z in boxes)//1000)+2;d=-(-max(z.GetBottom() for z in boxes)//1000)+2
 padrect=[]
 for j,a in enumerate(g.Pads()):
  if not a.GetNumber():continue
  v=a.GetBoundingBox();padrect.append(dict(ref='U909',pad_item=j,number=a.GetNumber(),net=mapping[a.GetNumber()],rect=[v.GetLeft()//1000-l,v.GetTop()//1000-t,-(-v.GetRight()//1000)-l,-(-v.GetBottom()//1000)-t]))
  if a.GetNumber() in points:points[a.GetNumber()].append(dict(offset_um=[a.GetPosition().x//1000-l,a.GetPosition().y//1000-t],side=0 if o['side']=='F' else 1))
 entry['options'].append(dict(side=o['side'],rotation=o['rotation'],w=r-l,h=d-t,members=[dict(ref='U909',side=o['side'],rect=[0,0,r-l,d-t],absolute_angle=o['rotation']*90,rotate_relative=False,kind='Native DTQ courtyard/stroke/2um guard; conditional assembly')],shadows=[],edge_copper_rects=padrect))
for oldpin,newpin in [('3','1'),('7','6')]:
 oldpoint=model['functional_points'].pop('U909:'+oldpin);oldpoint['pin']=newpin;oldpoint['options']=points[newpin];model['functional_points']['U909:'+newpin]=oldpoint
 for pair in model['functional_pairs']:
  for key in ['from','to']:
   if pair[key]=='U909:'+oldpin:pair[key]='U909:'+newpin
(O/'dtq-group-problem.json').write_text(json.dumps(model,indent=2)+'\n')
drc=json.loads((F/'drc.json').read_text());record=dict(status='CONDITIONAL_DTQ_FULL238_NATIVE_PIN_EQUALITY',parts=238,connected_pin_nets=769,ERC=0,DRC=len(drc['violations']),unconnected=len(drc['unconnected_items']),preserved_other_parts=237,preserved_checked_poses=88,still_staged_parts=150,changed_ref='U909',new_pin_map=mapping,old_options=oldoptions,new_options=entry['options'],source_sha256=before,
 scope='Separate full238part candidate, one logical single-channel replacement. All other237parts/pin-nets preserved. No full placement/routing, current-load/power/physical assembly or part production approval. Small footprint has six separate source mask/paste shapes, proposed copper, internal0.1mm pad rule. UART OEs unchanged. Firmware unchanged; no battery benefit claimed.',selected_for_production=False,full_fit_proven=False,physical_test=False,goal_complete=False)
for rel,h in before.items():assert sha(R/rel)==h,rel
(O/'dtq-integration-check.json').write_text(json.dumps(record,indent=2)+'\n');print('DTQ238/769/ERC0, DRC',record['DRC'],'open',record['unconnected'])
