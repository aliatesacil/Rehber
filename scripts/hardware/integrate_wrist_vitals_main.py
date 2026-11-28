import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Merge health candidate into a copy of full main schematic. PCB is not updated."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,sys,re
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/servo-camera-circuit/full-candidate';H=R/'hardware/v10/research/wrist-vitals/led-power-pin-draft';O=R/'hardware/v10/research/wrist-vitals/main-schematic';O.mkdir(exist_ok=True)
old='rehber-v12-servo';name='rehber-v13-health';baseRoot=parse((B/(old+'.kicad_sch')).read_text());rootid=child(baseRoot,'uuid')[1];hsid=ident(name+'/health-sheet')
for p in B.iterdir():
 if p.suffix in ['.kicad_sch','.kicad_pro','.kicad_sym']or p.name in ['fp-lib-table','sym-lib-table']:
  (O/p.name.replace(old,name)).write_text(p.read_text().replace(old,name))
for folder in ['project-libraries','RehberUSB.pretty','RehberLid.pretty']:shutil.copytree(B/folder,O/folder,dirs_exist_ok=True)
# No .kicad_pcb is copied: old PCB has no five health nets or new footprints.
hname='wrist-vitals-led-integrated';hroot=parse((H/(hname+'.kicad_sch')).read_text());hid=child(hroot,'uuid')[1]
for p in H.glob('health-*.kicad_sch'):
 s=p.read_text().replace('(project "'+hname+'"','(project "'+name+'"').replace('/'+hid+'/', '/'+rootid+'/'+hsid+'/')
 # Remove stale proposal notes in this new integrated schematic only.
 s=s.replace('Proposed PE7 PE8 PE9 - NOT APPLIED','PE7 PE8 PE9 - MAIN SCHEMATIC BINDING').replace('Proposed PE10 J7 - NOT APPLIED','PE10 J7 - MAIN SCHEMATIC BINDING').replace('Proposed PE3 C15 - NOT APPLIED','PE3 C15 - MAIN SCHEMATIC BINDING')
 s=s.replace('PE7/H8,PE8/J9,PE9/K8 are PROPOSED NC pins,not applied to main PCB or firmware. Verify pullup/rail states and all bus owners.','PE7/H8,PE8/J9,PE9/K8 connected in main schematic. PCB/firmware GPIO binding NOT applied; verify pullup/rail states.')
 s=s.replace('EN internal smart500k pulldown defaults OFF. PE10/J7 is a proposed unused pin; NOT applied to main MCU or firmware.','EN internal smart500k pulldown defaults OFF. PE10/J7 bound in main schematic; PCB/firmware GPIO binding NOT applied.')
 s=s.replace('PE3/C15 is proposed NC GPIO, NOT applied. Internal smart pulldown defaults OFF; initialize GPIO LOW before rail start.','PE3/C15 bound in main schematic; PCB/firmware GPIO binding NOT applied. Internal pulldown defaults OFF; initialize LOW.')
 s=s.replace('Main U2 and shared firmware NOT modified.','Main U2 preserved; shared source-owner firmware available separately, health HAL unbound.')
 s=s.replace('shared ownership still unimplemented.','shared owner prototype exists separately; real health HAL unbound.')
 s=s.replace('actual MCU pin allocation remains proposed.','MCU schematic pins assigned; PCB/firmware GPIO bindings pending.')
 s=s.replace('MCU binding and main PCB merge incomplete.','MCU schematic binding applied; footprints, PCB and firmware GPIO merge incomplete.')
 # Move each generated symbol and its attached wires/labels together onto1.27mm grid.
 doc=parse(s);dx=dy=0.0
 def move_at(obj):
  a=child(obj,'at');a[1]=str(round(float(a[1])+dx,5));a[2]=str(round(float(a[2])+dy,5))
 for obj in doc:
  if not isinstance(obj,list):continue
  if obj[0]=='symbol':
   a=child(obj,'at');x,y=map(float,a[1:3]);dx=round(x/1.27)*1.27-x;dy=round(y/1.27)*1.27-y
   move_at(obj)
   for prop in children(obj,'property'):move_at(prop)
  elif obj[0] in ['global_label','no_connect']:move_at(obj)
  elif obj[0]=='wire':
   for xy in children(child(obj,'pts'),'xy'):xy[1]=str(round(float(xy[1])+dx,5));xy[2]=str(round(float(xy[2])+dy,5))
 (O/p.name).write_text(emit(doc)+'\n')
# Install custom embedded health symbols as project-local libraries too.
healthlibs={}
for sheet in O.glob('health-*.kicad_sch'):
 for sym in children(child(parse(sheet.read_text()),'lib_symbols'),'symbol'):
  lib,short=sym[1].split(':',1);healthlibs.setdefault(lib,{})[short]=sym
for lib,syms in healthlibs.items():
 definitions=[]
 for short,sym in syms.items():
  import copy
  item=copy.deepcopy(sym);item[1]=short;definitions.append(item)
 (O/(lib+'.kicad_sym')).write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],*definitions])+'\n')
table=parse((O/'sym-lib-table').read_text())
for lib in healthlibs:table.append(['lib',['name',lib],['type','KiCad'],['uri','${KIPRJMOD}/'+lib+'.kicad_sym'],['options',''],['descr','Local health candidate symbols']])
(O/'sym-lib-table').write_text(emit(table)+'\n')
# The extra hierarchy is a new root child; logical global labels cross all sheets.
(O/'health.kicad_sch').write_text((H/(hname+'.kicad_sch')).read_text().replace('no footprints, shared rail owner, optical SKUs, applied MCU GPIOs or physical test','no footprints, health HAL, optical SKUs, PCB update or physical test'))
p=O/(name+'.kicad_sch');root=parse(p.read_text());child(root,'paper')[1]='A2'
for text in children(root,'text'):
 if 'complete circuit candidate' in text[1]:text[1]='REHBER / main + partial health schematic / PCB NOT UPDATED'
root.append(['sheet',['at','435','50'],['size','120','40'],['stroke',['width','.15'],['type','default']],['fill',['color','0','0','0','0']],['uuid',hsid],['property','Sheetname','Health candidate - PCB not updated',['at','435','49','0'],['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],['property','Sheetfile','health.kicad_sch',['at','435','91','0'],['effects',['font',['size','1.27','1.27']],['justify','left','top']]]])
root.append(['text','341 partial physical symbols. Five health GPIOs bound in SCHEMATIC ONLY. No updated PCB/health optical parts/physical qualification.',['at','15','355','0'],['effects',['font',['size','1','1']],['justify','left']],['uuid',ident(name+'/warning')]])
# Reflow all root blocks on A2 so old bottom-row sheet captions no longer overlap.
for i,sheet in enumerate(children(root,'sheet')):
 x=15+(i//7)*110;y=35+(i%7)*45
 a=child(sheet,'at');a[1:3]=[str(x),str(y)];child(sheet,'size')[1:3]=['100','28']
 for prop in children(sheet,'property'):
  at=child(prop,'at');at[1:3]=[str(x),str(y-1 if prop[1]=='Sheetname'else y+29)]
p.write_text(re.sub(r'\(page (\d+)\)',r'(page "\1")',emit(root))+'\n')
p=O/'mcu_core.kicad_sch';m=parse(p.read_text());u=next(s for s in children(m,'symbol')if any(p[1]=='Reference'and p[2]=='U201'for p in children(s,'property')));lib=next(s for s in children(child(m,'lib_symbols'),'symbol')if s[1]==child(u,'lib_id')[1]);at=child(u,'at');assert at[3]=='0';ux,uy=map(float,at[1:3])
bindings={'H8':('PE7','VITALS_RESET_RELEASE_3V3'),'J9':('PE8','VITALS_MFIO_3V3'),'K8':('PE9','VITALS_IO_ENABLE_3V3'),'J7':('PE10','VITALS_LOGIC_EN_3V3'),'C15':('PE3','VITALS_LED_EN_3V3')}
coords={}
for unit in children(lib,'symbol'):
 for pin in children(unit,'pin'):
  num=child(pin,'number')[1]
  if num not in bindings:continue
  assert child(pin,'name')[1]==bindings[num][0];pos=child(pin,'at');x,y=round(ux+float(pos[1]),5),round(uy-float(pos[2]),5);angle=int(pos[3]);dx=-3.81 if angle==0 else 3.81;ex=round(x+dx,5)
  nc=[n for n in children(m,'no_connect')if [round(float(v),5)for v in child(n,'at')[1:3]]==[x,y]];assert len(nc)==1,(num,nc)
  m.remove(nc[0]);net=bindings[num][1]
  m.append(['wire',['pts',['xy',str(x),str(y)],['xy',str(ex),str(y)]],['stroke',['width','0'],['type','default']],['uuid',ident(name+num+'wire')]])
  m.append(['global_label',net,['shape','bidirectional'if num=='J9'else'output'],['at',str(ex),str(y),'180'if angle==0 else'0'],['effects',['font',['size','.9','.9']],['justify','right'if angle==0 else'left']],['uuid',ident(name+num+'label')]])
  coords[num]=dict(GPIO=bindings[num][0],net=net,pin_xy=[x,y])
assert len(coords)==5;p.write_text(emit(m)+'\n')
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-health-main-config','XDG_CACHE_HOME':'/tmp/rehber-health-main-cache','XDG_DATA_HOME':'/tmp/rehber-health-main-data'}
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for mode,args in [('netlist',['--format','kicadxml','-o',str(O/'netlist.xml')]),('svg',['-o',str(O/'preview')])]:
 result=subprocess.run([cli,'sch','export',mode,*args,str(O/(name+'.kicad_sch'))],env=env,capture_output=True,text=True);(O/(mode+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
(O/'GPIO-binding.json').write_text(json.dumps(dict(bindings=coords,scope='MAIN_SCHEMATIC_ONLY',PCB_updated=False,firmware_GPIOs_bound=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),B/'netlist.xml',H/'netlist.xml',O/'mcu_core.kicad_sch']}),indent=2)+'\n')
print('Main health schematic merged; PCB not updated.')
