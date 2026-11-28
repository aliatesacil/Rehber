import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""New review stage; preserve previous power stage, no claim of body placement."""
from pathlib import Path
import os,shutil,copy,subprocess,json,xml.etree.ElementTree as E
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-sensor-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-sensor-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-sensor-data');os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,child,children
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/power-footprints';O=S.parent/'sensor-footprints';old='rehber-v15-health-power';name='rehber-v16-health-sensors';O.mkdir(exist_ok=True)
for f in S.iterdir():
 if f.is_dir() and f.name in ['project-libraries','RehberUSB.pretty','RehberLid.pretty','RehberVitalsPower.pretty']:shutil.copytree(f,O/f.name,dirs_exist_ok=True)
 elif f.suffix in ['.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru']or f.name in ['fp-lib-table','sym-lib-table']:(O/f.name.replace(old,name)).write_text(f.read_text().replace(old,name))
# Rev4 SPI WLP16 table p14-15. Keep physical schematic positions of retained functions.
remap={'1':'C2','2':'C1','6':'B1','7':'B2','8':'A1','9':'A2','11':'A3','12':'A4','13':'B3','14':'B4','18':'C4','19':'C3','20':'D4','21':'D3','23':'D2','24':'D1'}
pth=O/'health-hub.kicad_sch';d=parse(pth.read_text());obj=next(s for s in children(d,'symbol')if any(v[1:3]==['Reference','U1502']for v in children(s,'property')));libid=child(obj,'lib_id')[1];cached=next(s for s in children(child(d,'lib_symbols'),'symbol')if s[1]==libid);newid=libid.replace('TQFN','WLP16');cached[1]=newid
removed=[]
for sub in children(cached,'symbol'):
 sub[1]=sub[1].replace('TQFN','WLP16')
 for pin in list(children(sub,'pin')):
  n=child(pin,'number')[1]
  if n in remap:child(pin,'number')[1]=remap[n]
  else:
   a=child(pin,'at');origin=child(obj,'at');removed.append((round(float(origin[1])+float(a[1]),5),round(float(origin[2])-float(a[2]),5)));sub.remove(pin)
for prop in children(cached,'property'):
 if prop[1]=='Value':prop[2]='MAX32664C_WLP16_SPI'
child(obj,'lib_id')[1]=newid
for prop in children(obj,'property'):
 if prop[1]=='Value':prop[2]='MAX32664GWEC+'
 if prop[1]=='Footprint':prop[2]='RehberVitalsSensors:ADI_W161K1_WLP16'
# Delete only stubs/labels/NC markers belonging to removed redundant supply or NC pins.
xy=lambda n:tuple(round(float(v),5)for v in n[1:3])
for x in list(children(d,'wire')):
 ends=children(child(x,'pts'),'xy')
 if any(xy(e)in removed for e in ends):
  assert len(ends)==2
  far=[xy(e)for e in ends if xy(e)not in removed]
  for label in list(children(d,'global_label')):
   if xy(child(label,'at'))in far:d.remove(label)
  d.remove(x)
for x in list(children(d,'no_connect')):
 if xy(child(x,'at'))in removed:d.remove(x)
for t in children(d,'text'):
 if 'PIN DRAFT ONLY:'in t[1]:t[1]='WLP16 SPI: MAX32664GWEC+, Rev4 p14-15. No EP or NC terminals; 16 functional pins retained. Algorithm profile and physical measurements unqualified.'
 if 'PCB/firmware GPIO bindings pending'in t[1]:t[1]=t[1].replace('PCB/firmware GPIO bindings pending','56 MCU GPIO/pad bindings checked in preceding stage; sensor protocol pending')
 if 'footprints, optics, firmware, full310PCB merge'in t[1]:t[1]='C1511:1u VDD(A3), C1513:1u VCORE(A4). C1512 retained as extra PPG_1V8 bypass; no second WLP VDD pin. Optics, placement, firmware and runtime incomplete.'
pth.write_text(emit(d)+'\n')
lib=parse((O/'RehberVitalsHub.kicad_sym').read_text());entry=copy.deepcopy(cached);entry[1]=newid.split(':')[1];lib.append(entry);(O/'RehberVitalsHub.kicad_sym').write_text(emit(lib)+'\n')
pth=O/'health-afe.kicad_sch';d=parse(pth.read_text());obj=next(s for s in children(d,'symbol')if any(v[1:3]==['Reference','U1501']for v in children(s,'property')))
for prop in children(obj,'property'):
 if prop[1]=='Footprint':prop[2]='RehberVitalsSensors:ADI_N201A2_WLP20'
 if prop[1]=='Value':prop[2]='MAX86141ENP+'
pth.write_text(emit(d)+'\n')
L=O/'RehberVitalsSensors.pretty';L.mkdir(exist_ok=True)
for foot,cols,pitch,diam,body in [('ADI_W161K1_WLP16',4,.35,.2,[1.597,1.579]),('ADI_N201A2_WLP20',5,.4,.25,[2.073,1.873])]:
 x,y=body;s=[f'(footprint "{foot}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(descr "ADI package outline top-view mapping; NSMD Cu per WLP application table1. Mask radial +.05 project choice; round 1:1 paste provisional. Assembly/escape unqualified.")',f'(property "Reference" "REF**" (at 0 {-y/2-.6}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',f'(property "Value" "{foot}" (at 0 {y/2+.6}) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',f'(fp_rect (start {-x/2} {-y/2}) (end {x/2} {y/2}) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',f'(fp_rect (start {-x/2-.25} {-y/2-.25}) (end {x/2+.25} {y/2+.25}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',f'(fp_circle (center {-x/2+.12} {-y/2+.12}) (end {-x/2+.16} {-y/2+.12}) (stroke (width .04) (type default)) (fill none) (layer "F.Fab"))']
 for row in range(4):
  for col in range(cols):s.append(f'(pad "{chr(65+row)}{col+1}" smd circle (at {(col-(cols-1)/2)*pitch:.6f} {(row-1.5)*pitch:.6f}) (size {diam} {diam}) (layers "F.Cu" "F.Mask" "F.Paste") (solder_mask_margin .05) (solder_paste_margin 0))')
 s.append(')');(L/(foot+'.kicad_mod')).write_text('\n'.join(s)+'\n')
pth=O/'fp-lib-table';d=parse(pth.read_text());d.append(['lib',['name','RehberVitalsSensors'],['type','KiCad'],['uri','${KIPRJMOD}/RehberVitalsSensors.pretty'],['options',''],['descr','ADI sensor WLP review lands']]);pth.write_text(emit(d)+'\n')
pth=O/(name+'.kicad_dru');pth.write_text(pth.read_text()+'''\n(rule "Health sensor WLP internal pads conditional0.15mm"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && ((A.memberOfFootprint('U1501') && B.memberOfFootprint('U1501')) || (A.memberOfFootprint('U1502') && B.memberOfFootprint('U1502')))")
 (constraint clearance (min 0.15mm)))\n''')
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
x=subprocess.run([cli,'sch','export','netlist','--format','kicadxml','-o',str(O/'netlist.xml'),str(O/(name+'.kicad_sch'))],capture_output=True,text=True);(O/'netlist.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
root=E.parse(O/'netlist.xml').getroot();cs={c.get('ref'):c for c in root.findall('./components/comp')};nets={(n.get('ref'),n.get('pin')):net.get('name')for net in root.findall('./nets/net')for n in net.findall('node')}
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));assert len(list(b.GetFootprints()))==315
for n in set(nets.values()):
 n=n.replace('/','{slash}')if n.startswith('unconnected-')else n
 if b.FindNet(n)is None:b.Add(p.NETINFO_ITEM(b,n))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,(ref,foot)in enumerate([('U1501','ADI_N201A2_WLP20'),('U1502','ADI_W161K1_WLP16')]):
 f=plugin.FootprintLoad(str(L),foot);f.SetReference(ref);f.SetValue(cs[ref].findtext('value'));f.SetFPID(p.LIB_ID('RehberVitalsSensors',foot));f.SetPosition(p.VECTOR2I(p.FromMM(262),p.FromMM(150+6*i)));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 ids=[child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]]+[x for x in cs[ref].find('sheetpath').get('tstamps').split('/')if x]+cs[ref].findtext('tstamps').split();path=p.KIID_PATH()
 for uid in ids:path.push_back(p.KIID(uid))
 f.SetPath(path)
 for pad in f.Pads():
  n=nets[ref,pad.GetNumber()];n=n.replace('/','{slash}')if n.startswith('unconnected-')else n;pad.SetNet(b.FindNet(n))
t=p.PCB_TEXT(b);t.SetText('SENSOR WLP REVIEW:317PCB/341schematic\n24health footprints missing;ICs outside body\nNo body fit/routing/health qualification');t.SetLayer(p.Dwgs_User);t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetPosition(p.VECTOR2I(p.FromMM(280),p.FromMM(160)));b.Add(t);p.SaveBoard(str(O/(name+'.kicad_pcb')),b)
(O/'hub-pin-remap.json').write_text(json.dumps({'old_to_new':remap,'removed_old_pins':['3','4','5','10','15','16','17','22','EP'],'old_pin_7_to_B2_GND':True,'old_pin_11_to_A3_VDD':True,'extra_C1512_retained':True,'functional_nets_must_be_verified':True},indent=2)+'\n')
print('Built new review317PCB/341refs. Core footprints staged outside body;24health refs still missing.')
