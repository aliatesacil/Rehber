#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Fork the complete schematic/PCB, retaining existing isolated peripherals.

This is an unrouted engineering candidate. It is not a production or fit claim.
"""
from pathlib import Path
import copy,csv,hashlib,json,shutil,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
from kicad_sheet_writer import ident,box_symbol,write_sheet

R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research'
S=B/'nrf9151-joint-layout/dtq-full-candidate';O=B/'stm32u575-3v3-candidate';F=O/'full-candidate'
F.mkdir(parents=True,exist_ok=True)
old='rehber-v11-dtq-candidate';name='rehber-v11-u575-3v3'
removed={'J202','C216','C217','L203','R204','R205'}
study=json.loads((B/'stm32u575-io-domain/pin-domain-check.json').read_text())
balls=study['balls'];mapping={k:None for k in balls}
excluded={'CAM_RESET_N_1V8','CAM_PWDN_1V8','CAM_SCL_1V8','CAM_SDA_1V8','HOST_USB_VBUS_SENSE','HOST_OSC_IN','HOST_OSC_OUT'}
rename={'CAM_XCLK_1V8':'CAM_XCLK','HOST_BOOT0':'MCU_BOOT0','HOST_NRST':'MCU_EN'}
for a in study['allocations']:
 n=a['net']
 if n in excluded:continue
 if n.startswith('CAM_') and n.endswith('_1V8'):n=n[:-4]
 if n.startswith('HOST18_'):n=n[7:]
 mapping[a['ball']]=rename.get(a['net'],n)
for k,q in balls.items():
 if q['name'] in {'VDD','VDDIO2','VDDUSB','VDDA','VREF+','VBAT'}:mapping[k]='MCU_3V3'
 if q['name'] in {'VSS','VSSA','VSSSMPS','VDDSMPS','VLXSMPS'}:mapping[k]='GND'
 if q['name']=='VDD11':mapping[k]='MCU_CORE_1V1'
assert sum(mapping[a['ball']] is not None for a in study['allocations'])==39

# Copy and adjust library paths, preserving the historical full candidate.
for f in S.glob('*.kicad_sch'):
 dest=F/(name+'.kicad_sch' if f.name==old+'.kicad_sch' else f.name)
 dest.write_text(f.read_text().replace(old,name).replace('MCU_BOOT_N','MCU_BOOT0'))
for suffix in ['.kicad_pro','.kicad_dru']:
 (F/(name+suffix)).write_bytes((S/(old+suffix)).read_bytes())
for f in ['fp-lib-table','sym-lib-table']:
 text=(S/f).read_text().replace('${KIPRJMOD}/RehberDtq.pretty','${KIPRJMOD}/../../nrf9151-joint-layout/dtq-full-candidate/RehberDtq.pretty')
 # Symbol tables may likewise point to the old candidate's private library.
 text=text.replace('${KIPRJMOD}/RehberDtq.kicad_sym','${KIPRJMOD}/../../nrf9151-joint-layout/dtq-full-candidate/RehberDtq.kicad_sym')
 (F/f).write_text(text)

def prune(path,refs):
 t=parse(path.read_text());ids={ident(r) for r in refs}
 for r in refs:
  for i in range(1,100):
   ids.update(ident(r+str(i)+z) for z in ['w','l','nc'])
 t=[a for a in t if not(isinstance(a,list) and children(a,'uuid') and child(a,'uuid')[1] in ids)]
 path.write_text(emit(t)+'\n')
prune(F/'reset_and_clock.kicad_sch',{'R204','R205'})
prune(F/'service_and_rf.kicad_sch',{'J202','C216','C217','L203'})
t=parse((F/'reset_and_clock.kicad_sch').read_text())
for a in children(t,'global_label'):
 if child(a,'uuid')[1]==ident('R2031l'):a[1]='GND'
for a in children(t,'symbol'):
 if child(a,'uuid')[1]==ident('C211'):
  next(x for x in children(a,'property') if x[1]=='Value')[2]='100nF 10V / NRST'
(F/'reset_and_clock.kicad_sch').write_text(emit(t)+'\n')

libid='RehberU575:STM32U575_WLCSP90_REVIEW';item='ST_WLCSP90_B01C_DS13737_R10_REVIEW'
defs=[(k,q['name'],'power_out' if k=='A17' else 'power_in' if q['name'] in {'VDD','VDDIO2','VDDUSB','VDDA','VREF+','VBAT','VSS','VSSA','VSSSMPS','VDDSMPS','VLXSMPS','VDD11'} else 'bidirectional' if q['name'].startswith('P') or q['name']=='NRST' else 'passive') for k,q in balls.items()]
sym=box_symbol(libid,defs);custom={libid:sym}
for source in S.glob('*.kicad_sch'):
 for a in children(child(parse(source.read_text()),'lib_symbols'),'symbol'):
  custom.setdefault(a[1],a)
custom['RehberU575:SWD_PAD']=box_symbol('RehberU575:SWD_PAD',[('1','SWD','passive')])
libs=['(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")']
for a in [sym,custom['RehberU575:SWD_PAD']]:
 a=copy.deepcopy(a);a[1]=a[1].split(':')[1];libs.append(emit(a))
(F/'RehberU575.kicad_sym').write_text('\n'.join(libs)+')\n')
table=parse((F/'sym-lib-table').read_text());table.append(['lib',['name','RehberU575'],['type','KiCad'],['uri','${KIPRJMOD}/RehberU575.kicad_sym'],['options',''],['descr','Conditional U575 full circuit candidate']]);(F/'sym-lib-table').write_text(emit(table)+'\n')
table=parse((F/'fp-lib-table').read_text());table.append(['lib',['name','RehberU575'],['type','KiCad'],['uri','${KIPRJMOD}/RehberU575.pretty'],['options',''],['descr','Conditional source-reviewed WLCSP90']]);(F/'fp-lib-table').write_text(emit(table)+'\n')
root=parse((F/(name+'.kicad_sch')).read_text());rootid=child(root,'uuid')[1]
coreold=parse((S/'mcu_core.kicad_sch').read_text());instance=next(a for a in children(coreold,'symbol') if child(a,'uuid')[1]==ident('U201'))
sid=child(child(child(instance,'instances'),'project'),'path')[1].split('/')[-1]
# Retain existing bulk and first VDD bypass, including their values and footprints.
nt=E.parse(S/'netlist.xml').getroot()
components={c.get('ref'):c for c in nt.findall('components/comp')}
def comp(ref,xy):
 c=components[ref];pins={n.get('pin'):net.get('name') for net in nt.findall('nets/net') for n in net.findall('node') if n.get('ref')==ref and not net.get('name').startswith('unconnected-')}
 s=next(a for src in S.glob('*.kicad_sch') for a in children(parse(src.read_text()),'symbol') if children(a,'property') and child(a,'uuid')[1]==ident(ref))
 return dict(ref=ref,lib=child(s,'lib_id')[1],value=c.findtext('value'),footprint=c.findtext('footprint'),source=c.findtext('datasheet') or '',pins=pins,xy=xy)
parts=[dict(ref='U201',lib=libid,value='STM32U575OIY6Q / CONDITIONAL',footprint='RehberU575:'+item,source='https://www.st.com/resource/en/datasheet/stm32u575oi.pdf',pins=mapping,xy=[114.3,114.3]),comp('C201',[203.2,45.72]),comp('C202',[203.2,63.5])]
capdefs=[]
for i in range(1,15):
 ref=f'C11{i:02}';net='MCU_CORE_1V1' if i>=11 else 'MCU_3V3'
 value='2.2uF 10V REVIEW' if i in [11,12] else '1uF 10V REVIEW' if i in [8,10] else '100nF 10V REVIEW'
 footprint='Capacitor_SMD:C_0603_1608Metric' if i in [11,12] else 'Capacitor_SMD:C_0402_1005Metric'
 capdefs.append(dict(ref=ref,lib='Device:C',value=value,footprint=footprint,source='https://www.st.com/content/st_com/en/technical-documents/an5373-getting-started-with-stm32u5-mcu-hardware-development-stmicroelectronics_asset/chunk-002-topic-an5611-power-supply-schemes.html',pins={'1':net,'2':'GND'},xy=[203.2+35.56*((i-1)//7),83.82+21.59*((i-1)%7)]))
parts+=capdefs
for i,n in [(1,'HOST_SWDIO'),(2,'HOST_SWCLK')]:parts.append(dict(ref=f'TP110{i}',lib='RehberU575:SWD_PAD',value=n+' / FIXTURE REVIEW',footprint='TestPoint:TestPoint_Pad_D1.0mm',pins={'1':n},xy=[304.8,76.2+i*38.1]))
write_sheet(F/'mcu_core.kicad_sch',name,rootid,sid,parts,custom,[
 'CONDITIONAL FULL CIRCUIT: 3.3V U575, 39 function pins. Existing camera/UART translators and IOX camera control retained.',
 'LDO ONLY. Unused SMPS pins GND. Each VDD11 ball: 2.2uF +/-20%, >=10V, ESR<20mR@3MHz plus optional100nF.',
 'C211 NRST changed to100nF. R203 is BOOT0 pulldown. J201 pin5 changes to active-high BOOT0; fixture/option bytes need ARM procedure.',
 'New caps, SWD pads and MCU are staged outside outline. Placement, HDI escape, capacitor MPN/bias/ESR and firmware remain open.',
 'Internal oscillator clock plan pending implementation/timing. Existing USB has no VBUS sense; Android attach/power/sleep needs port qualification.'
])

# Native board preserves all other geometry/copper. New core is explicitly staged.
b=p.LoadBoard(str(S/(old+'.kicad_pcb')));oldfps={f.GetReference():f for f in b.GetFootprints()}
removed_nets={'MCU_RF','WIFI_RF_50R','MCU_STRAP3','MCU_STRAP46'}
assert not any(t.GetNetname() in removed_nets for t in b.GetTracks()),'RF copper requires separate removal review'
for r in removed|{'U201'}:b.Remove(oldfps[r])
plug=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);lib=F/'RehberU575.pretty';lib.mkdir(exist_ok=True)
ref=B/'stm32u575-io-domain/native-reference/RehberU575.pretty'
chip=plug.FootprintLoad(str(ref),item);chip.SetReference('U201');chip.SetValue(parts[0]['value']);chip.SetFPID(p.LIB_ID('RehberU575',item));b.Add(chip);chip.SetPosition(p.VECTOR2I(p.FromMM(178),p.FromMM(104)))
plug.FootprintSave(str(lib),chip)
for n in set(v for v in mapping.values() if v)|{'MCU_BOOT0'}:
 if b.FindNet(n) is None:b.Add(p.NETINFO_ITEM(b,n))
for a in chip.Pads():
 if a.GetNumber() and mapping[a.GetNumber()]:a.SetNet(b.FindNet(mapping[a.GetNumber()]))
for a in oldfps['R203'].Pads():
 a.SetNet(b.FindNet('GND' if a.GetNumber()=='1' else 'MCU_BOOT0'))
for a in oldfps['J201'].Pads():
 if a.GetNumber()=='5':a.SetNet(b.FindNet('MCU_BOOT0'))
oldfps['C211'].SetValue('100nF 10V / NRST')
basefp=B/'nrf9151-packing-extension/spacing-candidate/footprints'
for i,c in enumerate(parts[3:]):
 library,fpname=c['footprint'].split(':');f=plug.FootprintLoad(str(basefp/(library+'.pretty')),fpname)
 assert f is not None,c
 f.SetReference(c['ref']);f.SetValue(c['value']);f.SetFPID(p.LIB_ID(library,fpname));f.Reference().SetVisible(False);f.Value().SetVisible(False);b.Add(f)
 f.SetPosition(p.VECTOR2I(p.FromMM(170+(i%8)*3),p.FromMM(114+(i//8)*4)))
 for a in f.Pads():a.SetNet(b.FindNet(c['pins'][a.GetNumber()]))
p.SaveBoard(str(F/(name+'.kicad_pcb')),b)
with (F/(name+'.kicad_dru')).open('a') as f:f.write('''\n# Only90ball internal land pairs; nominal175um gap with1um native guard.
(rule "U575 internal land pairs only"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U201') && B.memberOfFootprint('U201')")
 (constraint clearance (min 0.174mm)))
''')
def run(args):
 r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
run(['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(F/(name+'.kicad_sch'))])
run(['sch','erc','--format','json','-o',str(F/'erc.json'),str(F/(name+'.kicad_sch'))])
run(['pcb','drc','--format','json','-o',str(F/'drc.json'),str(F/(name+'.kicad_pcb'))])
new=E.parse(F/'netlist.xml').getroot()
with (F/'BOM-CONDITIONAL.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Datasheet','Qualification'])
 for c in new.findall('components/comp'):
  if c.get('ref').startswith('#'):continue
  w.writerow([c.get('ref'),c.findtext('value'),c.findtext('footprint'),c.findtext('datasheet'),'New core: exact SKU/MPN, bias/ESR, HDI, clocks/USB and ARM port pending' if c.get('ref')=='U201' or c.get('ref') in {x['ref'] for x in parts[3:]} else 'Preserved conditional prior circuitry; not physically qualified'])
allocation=[dict(a,net=mapping[a['ball']],domain='MCU_3V3',note='Retained peripheral circuit, ARM port pending') for a in study['allocations'] if a['net'] not in excluded]
(O/'core-spec.json').write_text(json.dumps(dict(body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,pin_nets=mapping,allocations=allocation,removed_ESP_only_parts=sorted(removed),added_parts=parts[3:],camera_translation_parts_removed=0,camera_regulators_preserved=True,source_sha256={str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [Path(__file__),B/'stm32u575-io-domain/pin-domain-check.json',S/'netlist.xml',S/(old+'.kicad_pcb'),S/(old+'.kicad_pro')]}),indent=2)+'\n')
print('Built full U5753.3V candidate; peripheral translation retained. Run independent graph audit before acceptance.')
