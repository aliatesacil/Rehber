#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""New full candidate; preserve every prior component, add guarded VBUS detector."""
from pathlib import Path
import re,copy,hashlib,json,shutil,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
from kicad_sheet_writer import ident,box_symbol,write_sheet
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';S=B/'stm32u575-neighbor-release/full-candidate';O=B/'stm32u575-usb-vbus';F=O/'full-candidate';F.mkdir(parents=True,exist_ok=True)
old='rehber-v11-u575-3v3';name='rehber-v11-u575-usb-vbus'
for f in S.iterdir():
 if f.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru'] or f.name in ['fp-lib-table','sym-lib-table']:
  dest=F/(f.name.replace(old,name));dest.write_text(f.read_text().replace(old,name))
custom={}
for f in F.glob('*.kicad_sch'):
 for s in children(child(parse(f.read_text()),'lib_symbols'),'symbol'):custom.setdefault(s[1],s)
rootfile=F/(name+'.kicad_sch');root=parse(rootfile.read_text());rootid=child(root,'uuid')[1];sid=ident('usb_vbus_detect-sheet')
root.append(['sheet',['at','309','163'],['size','91','20'],['fields_autoplaced','yes'],['stroke',['width','0.1524'],['type','default']],['fill',['color','0','0','0','0']],['uuid',sid],['property','Sheetname','USB VBUS detect',['at','309','162','0'],['effects',['font',['size','1.27','1.27']],['justify','left','bottom']]],['property','Sheetfile','usb_vbus_detect.kicad_sch',['at','309','184','0'],['effects',['font',['size','1.27','1.27']],['justify','left','top']]],['instances',['project',name,['path','/'+rootid,['page','28']]]]])
rootfile.write_text(re.sub(r'\(page (\d+)\)',r'(page "\1")',emit(root))+'\n')
# Pin2 is intentionally repurposed. Old 3.3V fixtures are incompatible.
t=parse((F/'service_and_rf.kicad_sch').read_text());n=0
for a in children(t,'global_label'):
 if child(a,'uuid')[1]==ident('J2012l'):a[1]='USB_DOCK_VBUS';n+=1
assert n==1
(F/'service_and_rf.kicad_sch').write_text(emit(t)+'\n')
t=parse((F/'mcu_core.kicad_sch').read_text());nc=[a for a in children(t,'no_connect') if child(a,'uuid')[1]==ident('U201E11nc')];assert len(nc)==1
x,y=map(float,child(nc[0],'at')[1:3]);t.remove(nc[0]);ex=x-3.81
t += [['wire',['pts',['xy',str(x),str(y)],['xy',str(ex),str(y)]],['stroke',['width','0'],['type','default']],['uuid',ident('U201E11w')]],['global_label','USB_VBUS_N',['shape','input'],['at',str(ex),str(y),'180'],['effects',['font',['size','.9','.9']],['justify','right']],['uuid',ident('U201E11l')]]]
(F/'mcu_core.kicad_sch').write_text(emit(t)+'\n')
libid='RehberUSB:SSM3K15AMFV_GSD';custom[libid]=box_symbol(libid,[('1','Gate','input'),('2','Source','passive'),('3','Drain','passive')])
url='https://toshiba.semicon-storage.com/info/SSM3K15AMFV_datasheet_en_20140301.pdf?did=2565&prodName=SSM3K15AMFV'
parts=[dict(ref='Q1201',lib=libid,value='SSM3K15AMFV / CONDITIONAL',footprint='RehberUSB:VESM_SSM3K15AMFV_REVIEW',source=url,pins={'1':'USB_VBUS_GATE','2':'GND','3':'USB_VBUS_N'},xy=[127,101.6])]
for ref,value,nets,xy in [('R1201','33k 1% / VBUS gate series',{'1':'USB_DOCK_VBUS','2':'USB_VBUS_GATE'},[50.8,63.5]),('R1202','100k 1% / gate pulldown',{'1':'USB_VBUS_GATE','2':'GND'},[50.8,101.6]),('R1203','47k 1% / sense pullup',{'1':'MCU_3V3','2':'USB_VBUS_N'},[215.9,101.6])]:parts.append(dict(ref=ref,lib='Device:R',value=value,footprint='Resistor_SMD:R_0402_1005Metric',source='',pins=nets,xy=xy))
write_sheet(F/'usb_vbus_detect.kicad_sch',name,rootid,sid,parts,custom,[
 'NEW FIXTURE CONTRACT: J201 pin2 is USB HOST VBUS (nominal5V), not MCU3V3. Old3V3 fixtures MUST NOT be reused.',
 'VBUS source is only host/dock; no battery-charge connection and no MCU supply injection. Source off: gate pulldown.',
 'PA9/E11 is GPIO INPUT, active LOW VBUS presence; embedded OTG VBUS detector stays disabled. Firmware not yet ported.',
 '4 compulsory parts are staged outside board. Complete252 layout, escape/trace paths, dock mating, ESD and thermal corners unqualified.',
 'MOSFET datasheet recommendations checked; threshold is not a guaranteed logic switch level. Bench transfer/temperature/supply-off proof required.'
])
sym=copy.deepcopy(custom[libid]);sym[1]=sym[1].split(':')[1];(F/'RehberUSB.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(sym)+')\n')
for fn,typ,uri in [('sym-lib-table','KiCad','${KIPRJMOD}/RehberUSB.kicad_sym'),('fp-lib-table','KiCad','${KIPRJMOD}/RehberUSB.pretty')]:
 t=parse((F/fn).read_text());t.append(['lib',['name','RehberUSB'],['type',typ],['uri',uri],['options',''],['descr','VBUS detector candidate']]);(F/fn).write_text(emit(t)+'\n')
lib=F/'RehberUSB.pretty';lib.mkdir(exist_ok=True)
foot='''(footprint "VESM_SSM3K15AMFV_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)
(property "Reference" "Q" (at 0 -1.8 0) (layer "F.SilkS") (effects (font (size 0.7 0.7)) (hide yes)))
(property "Value" "SSM3K15AMFV" (at 0 1.8 0) (layer "F.Fab") (effects (font (size 0.7 0.7)) (hide yes)))
(fp_rect (start -0.625 -0.425) (end 0.625 0.425) (stroke (width 0.05) (type default)) (fill none) (layer "F.Fab"))
(fp_rect (start -0.85 -0.925) (end 0.85 0.925) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
(pad "1" smd rect (at -0.4 0.5) (size 0.4 0.45) (layers "F.Cu" "F.Paste" "F.Mask"))
(pad "2" smd rect (at 0.4 0.5) (size 0.4 0.45) (layers "F.Cu" "F.Paste" "F.Mask"))
(pad "3" smd rect (at 0 -0.5) (size 0.5 0.45) (layers "F.Cu" "F.Paste" "F.Mask")))'''
(lib/'VESM_SSM3K15AMFV_REVIEW.kicad_mod').write_text(foot+'\n')
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()}
for net in ['USB_DOCK_VBUS','USB_VBUS_GATE','USB_VBUS_N']:
 if b.FindNet(net) is None:b.Add(p.NETINFO_ITEM(b,net))
for pad in fps['J201'].Pads():
 if pad.GetNumber()=='2':pad.SetNet(b.FindNet('USB_DOCK_VBUS'))
for pad in fps['U201'].Pads():
 if pad.GetNumber()=='E11':pad.SetNet(b.FindNet('USB_VBUS_N'))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
for i,c in enumerate(parts):
 if c['ref']=='Q1201':f=plugin.FootprintLoad(str(lib),'VESM_SSM3K15AMFV_REVIEW')
 else:f=fps['R211'].Duplicate()
 f.SetReference(c['ref']);f.SetValue(c['value']);f.SetFPID(p.LIB_ID(*c['footprint'].split(':')));f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetPosition(p.VECTOR2I(p.FromMM(180+i*3),p.FromMM(126)));b.Add(f)
 path=p.KIID_PATH()
 for u in [rootid,sid,ident(c['ref'])]:path.push_back(p.KIID(u))
 f.SetPath(path)
 for pad in f.Pads():pad.SetNet(b.FindNet(c['pins'][pad.GetNumber()]))
p.SaveBoard(str(F/(name+'.kicad_pcb')),b)
for args in [['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(rootfile)],['sch','erc','--format','json','-o',str(F/'erc.json'),str(rootfile)],['pcb','drc','--format','json','-o',str(F/'drc.json'),str(F/(name+'.kicad_pcb'))]]:
 result=subprocess.run(['bwrap','--ro-bind','/','/','--bind',str(R),str(R),'--bind','/tmp','/tmp','--tmpfs','/usr/share','--ro-bind','/tmp/rehber-build-tools/kicad/usr/share/kicad','/usr/share/kicad','--bind',str(R/'.tools/share'),'/home/garipadam/.local/share','kicad-cli',*args],capture_output=True,text=True);assert result.returncode==0,(result.stdout,result.stderr)
(O/'circuit-spec.json').write_text(json.dumps(dict(body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,added_parts=parts,J201_pin2='USB_DOCK_VBUS',MCU_pin='E11/PA9',MCU_net='USB_VBUS_N',active_low=True,embedded_OTG_VBUS_detector=False,existing_parts_removed=0,new_part_height_max_mm=.55,physical_test=False,ESD_qualified=False,fixture_qualified=False,USB_firmware_integrated=False,full_fit_proven=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),S/'netlist.xml',S/(old+'.kicad_pcb'),O/'sources/ssm3k15.pdf']}),indent=2)+'\n')
print('New252part native candidate;VBUS isolated from MCU supply,PA9 sense,4 new compulsory parts staged;qualification/full fit incomplete.')
