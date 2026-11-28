import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve44 health refs; add one16pad unqualified external interface."""
from pathlib import Path
import os,json,hashlib,copy,shutil,re,subprocess,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-aux-'+k.lower())
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident,write_sheet,box_symbol,q
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/split-camera-main';O=R/'hardware/v10/research/under-battery-health';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
old='rehber-v27-split-camera-main';name='rehber-under-battery-health';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',R/'scripts/common/kicad_sheet_writer.py',S/'netlist.xml',S/(old+'.kicad_sch'),S/(old+'.kicad_pcb'),S/(old+'.kicad_pro'),S/(old+'.kicad_dru'),S/'fp-lib-table'}
xml=E.parse(S/'netlist.xml').getroot();comps={c.get('ref'):c for c in xml.findall('./components/comp')};selected={r for r,c in comps.items() if 'health' in c.find('sheetpath').get('names').lower()};assert len(selected)==44
root=parse((S/(old+'.kicad_sch')).read_text());rootid=child(root,'uuid')[1];health=next(v for v in children(root,'sheet') if any(w[1]=='Sheetfile' and w[2]=='health.kicad_sch' for w in children(v,'property')))
assert not children(root,'symbol')
# Only copy the referenced health hierarchy, retaining all original fields.
pending=['health.kicad_sch'];done=set();symbols={}
while pending:
 fname=pending.pop()
 if fname in done:continue
 done.add(fname);src=S/fname;sources.add(src);raw=src.read_text();doc=parse(raw)
 (O/fname).write_text(raw.replace(old,name))
 for v in children(doc,'sheet'):pending.append(next(t[2] for t in children(v,'property') if t[1]=='Sheetfile'))
 lib=child(doc,'lib_symbols')
 if lib:
  for v in children(lib,'symbol'):
   if v[1] in symbols:assert emit(v)==emit(symbols[v[1]])
   symbols[v[1]]=v
tables={child(v,'name')[1]:Path(child(v,'uri')[1].replace('${KIPRJMOD}',str(S))) for v in children(parse((S/'fp-lib-table').read_text()),'lib')};fpnames={comps[r].findtext('footprint') for r in selected};libs=set()
for fp in sorted(fpnames):
 ln,stem=fp.split(':');src=tables[ln]/(stem+'.kicad_mod');dst=O/(ln+'.pretty')/(stem+'.kicad_mod');dst.parent.mkdir(exist_ok=True);shutil.copyfile(src,dst);sources.add(src);libs.add(ln)
lib=O/'HealthAux.pretty';lib.mkdir(exist_ok=True);stem='LAP16_UNQUALIFIED'
lines=['(footprint "'+stem+'" (version 20241229) (generator "rehber") (layer "F.Cu") (attr smd)','(descr "Bare16pad interface reservation;flex/attachment/mating unqualified")','(property "Reference" "REF**" (at 3.75 -1.3) (layer "F.Fab") (effects(font(size .5 .5)(thickness .08))))','(fp_rect (start -.4 -.9) (end 7.9 .9) (stroke(width .05)(type default)) (fill none) (layer "F.CrtYd"))']
for i in range(16):lines.append(f'(pad "{i+1}" smd roundrect (at {i*.5} 0) (size .28 1.2) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio .15))')
(lib/(stem+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n');libs.add('HealthAux')
(O/'fp-lib-table').write_text('(fp_lib_table\n'+'\n'.join('(lib (name '+q(ln)+') (type "KiCad") (uri "${KIPRJMOD}/'+ln+'.pretty") (options "") (descr "Source retained geometry"))' for ln in sorted(libs))+'\n)\n')
portnets=['GND','MCU_3V3','PRE_3V8','GND','PWR_SDA','PWR_SCL','VITALS_IO_ENABLE_3V3','VITALS_LED_EN_3V3','VITALS_LOGIC_EN_3V3','VITALS_MFIO_3V3','VITALS_RESET_RELEASE_3V3','VITALS_LOGIC_SENSE','VITALS_LED_SENSE','GND','GND','MCU_3V3']
libid='HealthAux:PORT16';flagid='HealthAux:FLAG';symbols[libid]=box_symbol(libid,[(str(i+1),net,'passive') for i,net in enumerate(portnets)]);symbols[flagid]=box_symbol(flagid,[('1','EXTERNAL_SUPPLY_ASSUMED','power_out')]);sid=ident(name+'/port')
parts=[{'ref':'J1902','lib':libid,'value':'16pad HEALTH interface / flex unqualified','footprint':'HealthAux:'+stem,'pins':dict(zip(map(str,range(1,17)),portnets)),'xy':[110.49,80.01]}]
for i,net in enumerate(['GND','MCU_3V3','PRE_3V8']):parts.append({'ref':'#FLG190'+str(i),'lib':flagid,'value':'EXTERNAL SUPPLY ASSUMED','footprint':'','pins':{'1':net},'xy':[40.64+i*80.01,180.34]})
write_sheet(O/'external-interface.kicad_sch',name,rootid,sid,parts,symbols,['Health44 unchanged;external12nets cross16barepads;GND/3V3 duplicate contacts are reservations,not current rating.','External supply flags are assumptions;no native host port/flex/strain relief implemented in this candidate.','Allparts on skinface;0.30mm board / raised7.1mm battery / localmetal-floor stack requires manufacturer and physical qualification.'])
healthcopy=copy.deepcopy(health)
for v in children(healthcopy,'instances'):
 for project in children(v,'project'):project[1]=name
sheet=['sheet',['at','25','25'],['size','100','28'],['stroke',['width','0'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','External health interface',['at','25','24','0'],['effects',['font',['size','1','1']]]],['property','Sheetfile','external-interface.kicad_sch',['at','25','54','0'],['effects',['font',['size','1','1']]]],['instances',['project',name,['path','/'+rootid,['page','60']]]]]
(O/(name+'.kicad_sch')).write_text('(kicad_sch (version 20250114) (generator "eeschema") (uuid '+rootid+') (paper "A3") (lib_symbols)\n'+emit(healthcopy)+'\n'+emit(sheet).replace('(page 60)','(page "60")')+'\n(embedded_fonts no))\n')
# Supply local symbol libraries from exact embedded source definitions.
bylib={}
for key,v in symbols.items():
 ln,short=key.split(':');v=copy.deepcopy(v);v[1]=short;bylib.setdefault(ln,[]).append(v)
for ln,defs in bylib.items():(O/(ln+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(emit(v) for v in defs)+'\n)\n')
(O/'sym-lib-table').write_text('(sym_lib_table\n'+'\n'.join('(lib(name '+q(ln)+')(type "KiCad")(uri "${KIPRJMOD}/'+ln+'.kicad_sym")(options "")(descr "Source embedded definitions"))' for ln in sorted(bylib))+'\n)\n')
for suffix in ['.kicad_pro','.kicad_dru']:shutil.copyfile(S/(old+suffix),O/(name+suffix))
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
proc=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(proc.stdout+proc.stderr);assert proc.returncode==0,proc.stderr
x=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in x.findall('./components/comp')};nodes={(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')};assert set(cs)==selected|{'J1902'}
board=p.BOARD();board.GetDesignSettings().SetCopperLayerCount(2);board.GetDesignSettings().SetBoardThickness(p.FromMM(.3))
for net in sorted({v[0] for v in nodes.values()}):board.Add(p.NETINFO_ITEM(board,net))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);entries=[]
for ref,c in sorted(cs.items()):
 ln,stem=c.findtext('footprint').split(':');f=plugin.FootprintLoad(str(O/(ln+'.pretty')),stem);assert f;f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(p.LIB_ID(ln,stem));board.Add(f);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 ids=[rootid]+[v for v in c.find('sheetpath').get('tstamps').split('/') if v]+c.findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  if pad.GetNumber():net,func,typ=nodes[ref,pad.GetNumber()];pad.SetNet(board.FindNet(net));pad.SetPinFunction(func or '');pad.SetPinType(typ or '')
 f.Flip(f.GetPosition(),False);bb=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.B_CrtYd];l=min(v.GetLeft() for v in bb);t=min(v.GetTop() for v in bb);r=max(v.GetRight() for v in bb);b=max(v.GetBottom() for v in bb)
 entries.append({'ref':ref,'width_um':round((r-l)/1000)+4,'height_um':round((b-t)/1000)+4})
p.SaveBoard(str(O/'seed.kicad_pcb'),board)
report={'status':'HEALTH44_RETAINED_PLUS16PAD_INTERFACE_SEED','entries':entries,'port_nets_by_pin':dict(zip(map(str,range(1,17)),portnets)),'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(sources)},'physical_test':False,'goal_complete':False};(O/'geometry.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
