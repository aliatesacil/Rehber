#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate full-circuit SiP candidate; not a completed placement or approved land."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
from kicad_sheet_writer import q,ident,box_symbol,write_sheet
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/electrical';BASE=ROOT/'hardware/v10/research/front-middle-placement/joint-placement';OUT=ROOT/'hardware/v10/research/pico1-candidate';OUT.mkdir(exist_ok=True)
for name in ['RehberPico.pretty','reports','preview']:(OUT/name).mkdir(exist_ok=True)
project='rehber-pico1';libname='ESP32_S3_PICO_1_N8R2_LGA57_REVIEW'
# Package Fig6-1:7.0nom/7.1max body,0.4pitch,4.0nom/4.1max EP,
# perimeter terminal L=.325nom,b=.2nom,body-to-terminal L1=.075nom.
# Board lands below are engineering candidates, NOT a manufacturer land pattern.
fp=[f'(footprint {q(libname)} (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "ESP32-S3-PICO-1 v1.2 Fig6-1; engineering land:0.65x0.25 at3.2625,EP4.1; fabrication/stencil/land approval pending")',
 '(fp_rect (start -3.55 -3.55) (end 3.55 3.55) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -4 -4) (end 4 4) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_circle (center -3.85 -2.8) (end -3.75 -2.8) (stroke (width .1) (type default)) (fill none) (layer "F.SilkS"))',
 '(fp_text reference "REF**" (at 0 -4.5) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .1))))',
 f'(fp_text value {q(libname)} (at 0 4.5) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))']
for num in range(1,57):
 side,k=divmod(num-1,14);x,y,w,h=[(-3.2625,-2.6+.4*k,.65,.25),(-2.6+.4*k,3.2625,.25,.65),(3.2625,2.6-.4*k,.65,.25),(2.6-.4*k,-3.2625,.25,.65)][side]
 fp.append(f'(pad "{num}" smd roundrect (at {x:.5f} {y:.5f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .2) (solder_mask_margin .025))')
fp.append('(pad "57" smd rect (at 0 0) (size 4.1 4.1) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
for x in [-1.25,0,1.25]:
 for y in [-1.25,0,1.25]:fp.append(f'(pad "" smd rect (at {x} {y}) (size 1 1) (layers "F.Paste"))')
fp.append(')');(OUT/'RehberPico.pretty'/(libname+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
bulkname='TDK_C1608_22uF_REVIEW'
(OUT/'RehberPico.pretty'/(bulkname+'.kicad_mod')).write_text('''(footprint "TDK_C1608_22uF_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)
 (descr "C1608X5R1A226M080AC; PA/PB/PC=.7mm within manufacturer reflow ranges .6-.8; effectiveC unqualified")
 (fp_rect (start -.9 -.5) (end .9 .5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start -1.3 -.75) (end 1.3 .75) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_text reference "REF**" (at 0 -1.2) (layer "F.SilkS") (effects (font (size .5 .5) (thickness .08))))
 (fp_text value "22uF 10V X5R" (at 0 1.2) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))
 (pad "1" smd rect (at -.7 0) (size .7 .7) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
 (pad "2" smd rect (at .7 0) (size .7 .7) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))
)\n''')
# Independently transcribed SiP Table2-1 GPIO-to-package mapping.
gpiopins={0:5,1:6,2:7,3:8,4:9,5:10,6:11,7:12,8:13,9:14,10:15,11:16,12:17,13:18,14:19,15:21,16:22,17:23,18:24,19:25,20:26,21:27,33:38,34:39,35:40,36:41,37:42,38:43,39:44,40:45,41:47,42:48,43:49,44:50,45:51,46:52,47:37,48:36}
names={v:('GPIO'+str(k)) for k,v in gpiopins.items()};names.update({1:'LNA_IN',2:'VDD3P3',3:'VDD3P3',4:'CHIP_PU',20:'VDD3P3_RTC',28:'SPICS1_INTERNAL',29:'VDD_SPI_OUT',46:'VDD3P3_CPU',55:'VDDA',56:'VDDA',57:'GND'})
for n in [30,31,32,33,34,35,53,54]:names[n]='NC'
assert set(names)==set(range(1,58))
defs=[(n,names[n],'no_connect' if n in [28,30,31,32,33,34,35,53,54] else 'power_out' if n==29 else 'power_in' if n in [2,3,20,46,55,56,57] else 'input' if n==4 else 'bidirectional') for n in range(1,58)]
symid='RehberPico:ESP32_S3_PICO_1_N8R2';custom={symid:box_symbol(symid,defs)}
lib=copy.deepcopy(custom[symid]);lib[1]=symid.split(':')[1]
(OUT/'RehberPico.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "eeschema") '+emit(lib)+')\n')
b=p.LoadBoard(str(BASE/'joint-xy-review.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
removed={f'C{n}' for n in range(203,210)}|{'L201','Y201','L202','C212','C213'}
rows=copy.deepcopy(json.loads((SRC/'design.json').read_text()));assert len(rows)==254
rows=[r for r in rows if r['ref'] not in removed];parts={r['ref']:r for r in rows}
# Match all inherited compact-review choices in the full candidate schematic.
for ref,r in parts.items():
 f=fps[ref];r['value']=f.GetValue();r['footprint']=str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())
u=parts['U201'];u.update(value='ESP32-S3-PICO-1-N8R2',lib=symid,footprint='RehberPico:'+libname,source='https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf',note='SiP candidate; integrated40MHzcrystal and bypass;57pin engineering land not qualified; N8R2 only')
for n in ['2','3']:u['pins'][n]='MCU_3V3'
for n in ['29','53','54']:u['pins'][n]=None
parts['C201'].update(value='22uF 10V X5R',footprint='RehberPico:'+bulkname,mpn='C1608X5R1A226M080AC',source='https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X5R1A226M080AC',note='Bulk candidate;22uFnominal +/-20%,max1.8x1.0x1.0mm;DCbias/effectiveC and transient load unqualified')
parts['C202']['note']='External0.1uF atSiP supply entry perFig5-1; place and route ground return with bulk'
parts['L203'].update(value='0R / RF tune',lib='Device:R',footprint='Resistor_SMD:R_0402_1005Metric',note='LegacyL203reference retained for net traceability;series0R candidate in antenna tuning pi network, not qualified antenna match')
# Retain every other net and logical GPIO allocation; no N8R8 substitution.
from v10_control_pins import GPIO
pinrows=[]
for signal,gpio in GPIO.items():
 pin=gpiopins[gpio];assert u['pins'][str(pin)]==signal,(signal,pin)
 pinrows.append(dict(signal=signal,gpio=gpio,package_pin=pin))
(OUT/'pin-map.json').write_text(json.dumps(dict(part=u['value'],mapping=pinrows,firmware_GPIO_numbers_unchanged=True,not_compatible_variant='N8R8 reservesGPIO33..37 usedbycamera/GNSS',physical_test=False),indent=2)+'\n')
(OUT/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
# Full hierarchical project: retain all non-MCU pages and regenerate changed pages.
for path in SRC.glob('*.kicad_sch'):
 dst=OUT/(project+'.kicad_sch' if path.stem=='rehber-v10-electrical' else path.name)
 data=parse(path.read_text())
 for obj in children(data,'symbol'):
  properties={v[1]:v for v in children(obj,'property')};ref=properties.get('Reference',[None,None,None])[2]
  if ref in parts:
   properties['Value'][2]=parts[ref]['value'];properties['Footprint'][2]=parts[ref]['footprint']
 # Keep root page numbers as quoted strings; generic library emitter treats
 # numeric-looking strings as numbers and is not a full schematic serializer.
 text=(path.read_text() if path.stem=='rehber-v10-electrical' else emit(data)).replace('"rehber-v10-electrical"',q(project))
 if path.stem=='rehber-v10-electrical':
  text=text.replace('integrated power, control and MCU','PICO1 candidate')
  text=text.replace('(effects (font (size 1 1)))) (', '(effects (font (size 1 1)) (justify left))) (')
 dst.write_text(text+'\n')
rootid=child(parse((OUT/(project+'.kicad_sch')).read_text()),'uuid')[1]
for group in ['mcu_core','reset_and_clock','service_and_rf']:
 oldsheet=parse((SRC/(group+'.kicad_sch')).read_text())
 for symbol in children(child(oldsheet,'lib_symbols'),'symbol'):custom.setdefault(symbol[1],copy.deepcopy(symbol))
 subset=[r for r in rows if r.get('group')==group]
 write_sheet(OUT/(group+'.kicad_sch'),project,rootid,ident('sheet-'+group),subset,custom,[
  'PICO1-N8R2 candidate: GPIO allocation unchanged; NC53/54; VDD_SPI29 left open; no external40MHz network.',
  'External22uF+0.1uF,reset/straps and antenna tuning retained. 12 externalparts removed usingSiP referencecircuit.',
  'Engineering land/stencil,DCbias,RFintegration,power ramps,full placement and physical operation not qualified.'
 ])
# Project-local libraries point back to immutable source libraries.
s=(SRC/'sym-lib-table').read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../../electrical/')
i=s.rfind(')');s=s[:i]+' (lib (name "RehberPico") (type "KiCad") (uri "${KIPRJMOD}/RehberPico.kicad_sym") (options "") (descr "SiP candidate"))'+s[i:];(OUT/'sym-lib-table').write_text(s)
s=(BASE/'fp-lib-table').read_text()
for uri in re.findall(r'\(uri "([^"]+)"\)',s):
 resolved=Path(uri.replace('${KIPRJMOD}',str(BASE))).resolve();rel=os.path.relpath(resolved,OUT);s=s.replace(uri,'${KIPRJMOD}/'+rel)
i=s.rfind(')');s=s[:i]+' (lib (name "RehberPico") (type "KiCad") (uri "${KIPRJMOD}/RehberPico.pretty") (options "") (descr "Engineering land, not approved"))'+s[i:]
table=parse(s);known={child(v,'name')[1] for v in children(table,'lib')}
for item in children(parse((SRC/'fp-lib-table').read_text()),'lib'):
 name=child(item,'name')[1]
 if name in known:continue
 uri=child(item,'uri');uri[1]=uri[1].replace('${KIPRJMOD}/','${KIPRJMOD}/../../electrical/')
 table.append(item)
caplib=OUT/'footprints/Capacitor_SMD.pretty';shutil.copytree(SRC/'footprints/Capacitor_SMD.pretty',caplib,dirs_exist_ok=True)
child(next(v for v in children(table,'lib') if child(v,'name')[1]=='Capacitor_SMD'),'uri')[1]='${KIPRJMOD}/footprints/Capacitor_SMD.pretty'
(OUT/'fp-lib-table').write_text(emit(table)+'\n')
(OUT/(project+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':project+'.kicad_pro','version':1}},indent=2)+'\n')
for ref in removed:b.DeleteNative(fps[ref])
for ref,library,name in [('U201',OUT/'RehberPico.pretty',libname),('C201',OUT/'RehberPico.pretty',bulkname),('L203',Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'Resistor_SMD.pretty','R_0402_1005Metric')]:
 old=fps[ref];f=p.FootprintLoad(str(library),name);assert f;b.Add(f);f.SetReference(ref);f.SetValue(parts[ref]['value']);f.SetFPID(p.LIB_ID(*parts[ref]['footprint'].split(':')));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(old.GetPosition())
 if old.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(old.GetOrientation())
 for pad in f.Pads():
  n=pad.GetNumber()
  if n:
   net=parts[ref]['pins'][n]
   pad.SetNet(b.FindNet(net)) if net else pad.SetNetCode(0)
 b.DeleteNative(old);fps[ref]=f
# Changed supply parts explicitly await placement; do not silently introduce overlaps.
fps['C201'].SetPosition(p.VECTOR2I(p.FromMM(205),p.FromMM(150)))
fps['C202'].SetPosition(p.VECTOR2I(p.FromMM(210),p.FromMM(150)))
label=p.PCB_TEXT(b);label.SetText('PICO1-N8R2 CANDIDATE / 242 PARTS\nC201/C202 AND OTHER STAGED PARTS REQUIRE PLACEMENT\nNO ROUTES; NOT A MANUFACTURING PCB');label.SetPosition(p.VECTOR2I(p.FromMM(103),p.FromMM(92)));label.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));label.SetLayer(p.Dwgs_User);b.Add(label)
p.SaveBoard(str(OUT/(project+'.kicad_pcb')),b)
manifest=dict(scope='Full-circuit SiP substitution candidate; all remaining242parts retained, not solved placement',part=u['value'],removed_refs=sorted(removed),removed_count=len(removed),retained_components=len(rows),modified_native_refs=['U201','C201','L203'],explicitly_staged_refs=['C201','C202'],GPIO_matches=len(pinrows),source_board=str((BASE/'joint-xy-review.kicad_pcb').relative_to(ROOT)),source_board_sha256=hashlib.sha256((BASE/'joint-xy-review.kicad_pcb').read_bytes()).hexdigest(),source_design_sha256=hashlib.sha256((SRC/'design.json').read_bytes()).hexdigest(),inherited_compact_choices=True,engineering_land_only=True,body_max_mm=[7.1,7.1,1.06],bulk_max_body_mm=[1.8,1.0,1.0],full_fit_proven=False,physical_test=False,active_design_changed=False)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PICO1 full242partschematic andPCB candidate;12externalparts removed;',len(pinrows),'GPIOmatches;placementincomplete')
