import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Join two preserved source circuits into the placement pilot's native project."""
from pathlib import Path
import os,json,copy,subprocess,hashlib
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/merged-sch-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-placement';D=O/'card';assert not(O/'review-manifest.json').exists();name='rehber-merged-sim-power-placement';root=ident(name+'/root');S=R/'hardware/v10/research/vertical-esim/card';P=R/'hardware/v10/research/power-blade-prototype/card';sheetrows=[]
for folder,old,files in [(S,'rehber-vertical-esim',['nrf_esim.kicad_sch','static-sim-port.kicad_sch']),(P,'rehber-power-blade',['switch-card.kicad_sch'])]:
 src=parse((folder/(old+'.kicad_sch')).read_text());oldroot=child(src,'uuid')[1];sids={next(q[2]for q in children(s,'property')if q[1]=='Sheetfile'):child(s,'uuid')[1]for s in children(src,'sheet')}
 for filename in files:
  doc=parse((folder/filename).read_text())
  if filename=='switch-card.kicad_sch':
   ids={ident('#FLGBLADE1'),ident('#FLGBLADE11w'),ident('#FLGBLADE11l')};doc=[q for q in doc if not(isinstance(q,list)and children(q,'uuid')and child(q,'uuid')[1]in ids)]
  for sym in children(doc,'symbol'):
   for project in children(child(sym,'instances'),'project'):
    project[1]=name
    for path in children(project,'path'):path[1]=path[1].replace(oldroot,root)
  (D/filename).write_text(emit(doc)+'\n');sheetrows.append((filename,sids[filename]))
raw=f'(kicad_sch(version 20250114)(generator "eeschema")(uuid {root})(paper "A3")\n'
for i,(filename,sid)in enumerate(sheetrows,1):
 y=30+i*40;raw+=f'''(sheet(at 30 {y})(size 110 28)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sid})
(property "Sheetname" "{filename.removesuffix('.kicad_sch')}"(at 30 {y-1} 0)(effects(font(size 1 1))))
(property "Sheetfile" "{filename}"(at 30 {y+29} 0)(effects(font(size 1 1))))
(instances(project "{name}"(path "/{root}"(page "{i}")))))\n'''
(D/(name+'.kicad_sch')).write_text(raw+'(embedded_fonts no))\n')
b=p.LoadBoard(str(D/(name+'.kicad_pcb')))
for f in b.GetFootprints():
 parts=f.GetPath().AsString().split('/');assert len(parts)==4,parts;parts[1]=root;f.SetPath(p.KIID_PATH('/'.join(parts)))
p.SaveBoard(str(D/(name+'.kicad_pcb')),b);p.SaveBoard(str(D/'unrouted.kicad_pcb'),b)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(D/'netlist.xml'),str(D/(name+'.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(D/'erc.json'),str(D/(name+'.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(O/'unrouted-drc.json'),str(D/(name+'.kicad_pcb'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=120);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
(O/'schematic-build.json').write_text(json.dumps({'status':'THREE_SHEETS_JOINED_SAME15_ORIGINAL_PARTS_TWO_PORTS_HOST_NOT_MIGRATED','project':str((D/(name+'.kicad_pro')).relative_to(R)),'sheets':sheetrows,'single_GND_power_flag_retained':True,'duplicate_power_GND_flag_removed':True,'source_components_and_pin_functions_not_rewritten':True,'routing_NOT_done':True,'physical_test':False,'goal_complete':False},indent=2)+'\n');print('Combined schematic built')
