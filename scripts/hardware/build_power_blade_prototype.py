import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Extract the existing eight-part modem switch as a standalone upright-card candidate.
Main host is NOT migrated by this prototype and is never overwritten.
"""
from pathlib import Path
import os,json,shutil,copy,subprocess,re,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/power-blade-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet,box_symbol
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/sim-host-routing/host';O=R/'hardware/v10/research/power-blade-prototype';D=O/'card';assert not(O/'review-manifest.json').exists();D.mkdir(parents=True,exist_ok=True);old='rehber-v42-sim-host';name='rehber-power-blade';selected={'U3','R11','R12','C13','C14','C17','C18','C902'}
for f in S.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,D/f.name,dirs_exist_ok=True)
 elif f.suffix=='.kicad_sym'or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(D/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
xml=E.parse(R/'hardware/v10/research/vertical-esim/host/netlist.xml').getroot();nodes={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in xml.findall('./nets/net')for q in n.findall('node')};symbols={};custom={}
for file in ['power_modem_rail.kicad_sch','nrf_module.kicad_sch']:
 doc=parse((S/file).read_text());custom.update({q[1]:q for q in children(child(doc,'lib_symbols'),'symbol')})
 for q in children(doc,'symbol'):
  ref=next(a[2]for a in children(q,'property')if a[1]=='Reference')
  if ref in selected:symbols[ref]=q
assert symbols.keys()==selected
ports={str(i):n for i,n in enumerate(['PRE_3V8','PRE_3V8','GND','GND','NRF_MAIN_3V8','NRF_MAIN_3V8','GND','GND','NRF_MAIN_REQ','GND','NRF_MAIN_PG','GND'],1)}
lib=box_symbol('PowerBlade:LAP12',[(i,'IN'if i in [1,2]else'OUT'if i in [5,6]else'REQ'if i==9 else'PG'if i==11 else'GND','passive')for i in range(1,13)]);custom['PowerBlade:LAP12']=lib
root=ident(name+'/root');sid=ident(name+'/sheet');parts=[]
for i,ref in enumerate(['U3','C13','C14','C17','C18','C902','R11','R12']):
 q=symbols[ref];props={a[1]:a[2]for a in children(q,'property')};parts.append({'ref':ref,'lib':child(q,'lib_id')[1],'value':props['Value'],'footprint':props['Footprint'],'source':props.get('Datasheet',''),'pins':{n:v[0]for(r,n),v in nodes.items()if r==ref},'xy':([85.09,69.85]if ref=='U3'else[160.02+((i-1)%4)*53.34,66.04+((i-1)//4)*53.34])})
parts.append({'ref':'J2102','lib':'PowerBlade:LAP12','value':'STATIC power lap / UNQUALIFIED','footprint':'PowerBlade:LAP12','pins':ports,'xy':[85.09,175.26]})
custom['power:PWR_FLAG']=next(q for q in custom.values()if q[1]=='power:PWR_FLAG')
for i,net in enumerate(['PRE_3V8','GND']):parts.append({'ref':'#FLGBLADE'+str(i),'lib':'power:PWR_FLAG','value':'PWR_FLAG','footprint':'','pins':{'1':net},'xy':[250.19+i*40.64,175.26]})
write_sheet(D/'switch-card.kicad_sch',name,root,sid,parts,custom,['Standalone power-card prototype: original eight parts copied, host NOT migrated.','Static lap, HDI, current, mounted heights and final enclosure integration NOT qualified.'])
# Preserve all original component field values in the new sheet, including DNP.
f=D/'switch-card.kicad_sch';doc=parse(f.read_text())
for q in children(doc,'symbol'):
 ref=next(a[2]for a in children(q,'property')if a[1]=='Reference')
 if ref not in selected:continue
 props={a[1]:a for a in children(q,'property')}
 for a in children(symbols[ref],'property'):
  if a[1]in props:props[a[1]][2]=a[2]
  else:
   v=copy.deepcopy(a);child(v,'at')[1:3]=child(q,'at')[1:3];q.append(v)
 for flag in ['dnp','in_bom','on_board']:
  if children(symbols[ref],flag):child(q,flag)[1]=child(symbols[ref],flag)[1]
f.write_text(emit(doc)+'\n')
(D/(name+'.kicad_sch')).write_text(f'''(kicad_sch(version 20250114)(generator "eeschema")(uuid {root})(paper "A3")
(sheet(at 30 30)(size 110 28)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sid})
(property "Sheetname" "Power blade prototype"(at 30 29 0)(effects(font(size 1 1))))
(property "Sheetfile" "switch-card.kicad_sch"(at 30 59 0)(effects(font(size 1 1))))
(instances(project "{name}"(path "/{root}"(page "1"))))) (embedded_fonts no))\n''')
local=copy.deepcopy(lib);local[1]='LAP12';(D/'PowerBlade.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'+emit(local)+')\n');(D/'PowerBlade.pretty').mkdir(exist_ok=True)
pads=''.join(f'(pad "{i}" smd rect(at {(i-6.5)*.8} 0)(size .55 1.0)(layers "F.Cu" "F.Mask"))'for i in range(1,13));(D/'PowerBlade.pretty/LAP12.kicad_mod').write_text('(footprint "LAP12"(version 20241229)(generator "pcbnew")(layer "F.Cu")(descr "Bare prototype power solder lap: NOT qualified")(property "Reference" "REF**"(at 0 -1.3)(layer "F.SilkS")(hide yes)(effects(font(size .6 .6))))(property "Value" "LAP12"(at 0 1.3)(layer "F.Fab")(hide yes)(effects(font(size .6 .6))))(attr smd)(fp_rect(start -4.8 -.65)(end 4.8 .65)(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))'+pads+')\n')
for table,ext in [('fp-lib-table','pretty'),('sym-lib-table','kicad_sym')]:
 f=D/table;t=f.read_text();i=t.rfind(')');f.write_text(t[:i]+'\n(lib(name "PowerBlade")(type "KiCad")(uri "${KIPRJMOD}/PowerBlade.'+ext+'")(options "")(descr "Unqualified prototype lap"))\n'+t[i:])
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));by={f.GetReference():f for f in b.GetFootprints()};card=p.BOARD();card.SetCopperLayerCount(4);card.GetDesignSettings().SetBoardThickness(p.FromMM(.4))
for net in sorted(set(v[0]for(r,_),v in nodes.items()if r in selected)|set(ports.values())):card.Add(p.NETINFO_ITEM(card,net))
poses={'U3':[7.7,4.5,0],'C13':[5.0,3.85,0],'C14':[10.0,3.4,0],'C17':[2.3,4.7,0],'C18':[5.0,5.15,0],'C902':[2.7,2.9,0],'R11':[10.0,5.15,0],'R12':[5.4,2.675,0]}
for ref,(x,y,a)in poses.items():
 fp=by[ref];b.Remove(fp);card.Add(fp);assert fp.GetLayer()==p.F_Cu;fp.SetOrientationDegrees(a);fp.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));fp.SetPath(p.KIID_PATH('/'+root+'/'+sid+'/'+ident(ref)))
 for q in fp.Pads():q.SetNet(card.FindNet(nodes[ref,q.GetNumber()][0]))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);fp=plugin.FootprintLoad(str(D/'PowerBlade.pretty'),'LAP12');card.Add(fp);fp.SetReference('J2102');fp.SetValue('STATIC power lap / UNQUALIFIED');fp.SetFPID(p.LIB_ID('PowerBlade','LAP12'));fp.SetPosition(p.VECTOR2I(p.FromMM(106.0),p.FromMM(101.2)));fp.SetPath(p.KIID_PATH('/'+root+'/'+sid+'/'+ident('J2102')));fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
fp.m_Uuid.Clone(p.KIID(ident(name+'/J2102')))
for field in fp.GetFields():field.m_Uuid.Clone(p.KIID(ident(name+'/J2102/field/'+field.GetName())))
for i,g in enumerate(fp.GraphicalItems()):g.m_Uuid.Clone(p.KIID(ident(name+'/J2102/graphic/'+str(i))))
for q in fp.Pads():q.m_Uuid.Clone(p.KIID(ident(name+'/J2102/pad/'+q.GetNumber())))
for q in fp.Pads():q.SetNet(card.FindNet(ports[q.GetNumber()]));q.SetPinFunction('IN'if q.GetNumber()in ['1','2']else'OUT'if q.GetNumber()in ['5','6']else'REQ'if q.GetNumber()=='9'else'PG'if q.GetNumber()=='11'else'GND');q.SetPinType('passive')
for x,y,X,Y in [(0,0,12.0,0),(12.0,0,12.0,6.2),(12.0,6.2,0,6.2),(0,6.2,0,0)]:
 g=p.PCB_SHAPE();g.m_Uuid.Clone(p.KIID(ident(name+'/edge/'+str([x,y,X,Y]))));g.SetShape(p.SHAPE_T_SEGMENT);g.SetLayer(p.Edge_Cuts);g.SetStart(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));g.SetEnd(p.VECTOR2I(p.FromMM(100+X),p.FromMM(100+Y)));card.Add(g)
p.SaveBoard(str(D/'unrouted.kicad_pcb'),card);p.SaveBoard(str(D/(name+'.kicad_pcb')),card)
# Semantic IDs above do not depend on native serialization order or random IDs.
(O/'build-check.json').write_text(json.dumps({'status':'STANDALONE_EIGHT_PART_POWER_CARD_PROTOTYPE_HOST_NOT_MIGRATED','source_project':str((S/(old+'.kicad_pro')).relative_to(R)),'project':str((D/(name+'.kicad_pro')).relative_to(R)),'copied_refs':sorted(selected),'native_poses_mm_deg':poses,'card_mm':[12.0,6.2,.4],'ports_by_pin':ports,'world_transform_native_uvz':'[21.15+z,18.7+u,2.8+v]','all_parts_F_mounted_height_screen_mm':1.35,'world_max_X_screen_mm':22.9,'world_max_Y_screen_mm':30.7,'world_top_Z_mm':9.0,'host_R502_relocation_required':False,'host_components_and_copper_NOT_changed_or_migrated':True,'physical_test':False,'goal_complete':False},indent=2)+'\n');print('Built standalone power blade prototype')
