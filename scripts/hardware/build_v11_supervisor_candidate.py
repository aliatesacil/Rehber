#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full service-pad circuit with correctly remapped TPS3808 WSON supervisor."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil,uuid
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/service-pad-candidate';O=R/'hardware/v10/research/supervisor-drv-candidate'
for name in ['RehberSupervisor.pretty','reports','preview']:(O/name).mkdir(parents=True,exist_ok=True)
lib='RehberSupervisor';name='TI_DRV0006_TPS3808_REVIEW';symbol='TPS3808G33DRV';remap={'1':'6','2':'5','3':'4','4':'3','5':'2','6':'1'}
# Manufacturer example: 0.45x0.30 peripheral lands at +/-0.975, 0.65 pitch.
fp=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "TI TPS3808 DRV0006A/D example land pattern. EP grounded. Two EP paste windows. No vias; assembly and routing unqualified.")',
 '(fp_rect (start -1.425 -1.275) (end 1.425 1.275) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_rect (start -1 -1) (end 1 1) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_line (start -1 -.5) (end -.5 -1) (stroke (width .1) (type default)) (layer "F.Fab"))',
 '(fp_text reference "REF**" (at 0 -1.8) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))',
 '(fp_text value "TPS3808G33DRVR" (at 0 1.8) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))']
positions={'1':[-.975,-.65],'2':[-.975,0],'3':[-.975,.65],'4':[.975,.65],'5':[.975,0],'6':[.975,-.65]}
for pin,(x,y) in positions.items():fp.append(f'(pad "{pin}" smd roundrect (at {x} {y}) (size .45 .3) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .166666667) (solder_mask_margin .05))')
fp.append('(pad "7" smd roundrect (at 0 0) (size 1 1.6) (layers "F.Cu" "F.Mask") (roundrect_rratio .05) (solder_mask_margin .05))')
for y in [-.45,.45]:fp.append(f'(pad "" smd roundrect (at 0 {y}) (size 1 .7) (layers "F.Paste") (roundrect_rratio .071428571))')
fp.append(')');(O/'RehberSupervisor.pretty'/(name+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
rows=json.loads((S/'design.json').read_text());u=next(v for v in rows if v['ref']=='U202');oldpins=u['pins'];u.update(value='TPS3808G33DRVR',lib=lib+':'+symbol,footprint=lib+':'+name,pins={**{remap[k]:v for k,v in oldpins.items()},'7':'GND'},note='DRV WSON pin map differs from DBV. EP7 to GND. CT3 remains open, nominal20ms.3.07V threshold. Max0.8mm + assumed0.15mm solder. B-side candidate with C210 bypass; no full fit or assembly qualification.')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
for file in S.glob('*.kicad_sch'):
 data=parse(file.read_text()) if file.name=='reset_and_clock.kicad_sch' else None
 if data:
  cached=next(v for v in children(child(data,'lib_symbols'),'symbol') if v[1]=='RehberMCU:TPS3808G33DBV');cached[1]=lib+':'+symbol
  for prop in children(cached,'property'):
   if prop[1]=='Value':prop[2]=symbol
  for sub in children(cached,'symbol'):
   sub[1]=sub[1].replace('TPS3808G33DBV',symbol)
   for pin in children(sub,'pin'):child(pin,'number')[1]=remap[child(pin,'number')[1]]
  pinunit=next(v for v in children(cached,'symbol') if v[1].endswith('_1_1'))
  # Visible separate EP pin on bottom; explicit ground wire, no hidden stacking.
  pinunit.append(parse('(pin passive line (at 0 -10.16 90) (length 5.08) (name "EP_GND" (effects (font (size .9 .9)))) (number "7" (effects (font (size 1 1)))))'))
  library=copy.deepcopy(cached);library[1]=symbol
  (O/'RehberSupervisor.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(library)+')\n')
  for obj in children(data,'symbol'):
   props={v[1]:v for v in children(obj,'property')}
   if props.get('Reference',[None,None,None])[2]=='U202':child(obj,'lib_id')[1]=u['lib'];props['Value'][2]=u['value'];props['Footprint'][2]=u['footprint']
  uid=lambda key:str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-supervisor-drv:'+key))
  data.append(parse(f'(wire (pts (xy 68.58 99.06) (xy 68.58 102.87)) (stroke (width 0) (type default)) (uuid {uid("ep-wire")}))'))
  data.append(parse(f'(global_label "GND" (shape input) (at 68.58 102.87 0) (effects (font (size .9 .9)) (justify left)) (uuid {uid("ep-label")}))'))
  (O/file.name).write_text(emit(data)+'\n')
 else:shutil.copyfile(file,O/file.name)
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 text=(S/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',text):
  if '${KIPRJMOD}' in uri:text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(Path(uri.replace('${KIPRJMOD}',str(S))).resolve(),O))
 typ='KiCad' if table=='fp-lib-table' else 'KiCad';suffix='RehberSupervisor.pretty' if table=='fp-lib-table' else 'RehberSupervisor.kicad_sym'
 i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "{typ}") (uri "${{KIPRJMOD}}/{suffix}") (options "") (descr "TPS3808 WSON review"))'+text[i:];(O/table).write_text(text)
bp=S/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));old=next(f for f in b.GetFootprints() if f.GetReference()=='U202');f=p.FootprintLoad(str(O/'RehberSupervisor.pretty'),name);b.Add(f)
f.SetReference('U202');f.SetValue(u['value']);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(p.FromMM(215),p.FromMM(160)))
for pad in f.Pads():
 if pad.GetNumber() and u['pins'][pad.GetNumber()] is not None:pad.SetNet(b.FindNet(u['pins'][pad.GetNumber()]))
b.DeleteNative(old)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText('242-PART PICO1 / WSON SUPERVISOR CANDIDATE\nU202 PINS REMAPPED; EP7 GND; C210 BYPASS REQUIRED\nPLACEMENT INCOMPLETE; NOT FOR MANUFACTURE');t.SetPosition(p.VECTOR2I(p.FromMM(102),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
files=[bp,S/'design.json',S/'reset_and_clock.kicad_sch',O/'sources/tps3808.pdf',Path(__file__)]
manifest=dict(scope='Full242-part circuit with remapped WSON U202; no complete placement/routing',changed_native_refs=['U202'],unchanged_native_refs=241,DBV_to_DRV=remap,extra_pin={'7':'GND'},source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in files},source_url=u['source'],source_visual_pages=[4,31,32],peripheral_pad_xy_mm=positions,pad7_size_mm=[1,1.6],full_fit_proven=False,physical_test=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('242-part WSON candidate built; DBV pins remapped and EP grounded')
