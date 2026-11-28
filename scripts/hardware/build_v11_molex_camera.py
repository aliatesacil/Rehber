#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full-circuit compact camera connector candidate with explicit mating contract."""
from pathlib import Path
import copy,csv,hashlib,json,os,re
import pcbnew as p
from kicad_sexpr import parse,children,child,emit
from kicad_sheet_writer import box_symbol,write_sheet
R=Path(__file__).resolve().parents[2]
SRC=R/'hardware/v10/research/nrf9151-mainboard'
CONTROL=R/'hardware/v10/research/nrf9151-placement/relocated-stop'
O=R/'hardware/v10/research/molex-camera-candidate';NAME='rehber-molex-camera'
for path in [O,O/'reports',O/'preview',O/'RehberMolex.pretty']:path.mkdir(exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dump=lambda f,j:f.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
part='Molex_5034802400_REVIEW'
fp=[f'(footprint "{part}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
'(descr "Molex SD-503480-001 revJ pp1-2 reviewed;24signal0.3x0.7mm,2floating mechanical lands0.3x1mm. Pin1 LEFT in mounting view, FPC entry +Y. Project courtyard; camera mating and maximum height not qualified.")',
'(fp_text reference "REF**" (at 0 -1.5) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
'(fp_text value "5034802400 REVIEW" (at 0 4.9) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',
'(fp_rect (start -7.25 -.75) (end 7.25 4.1) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
'(fp_rect (start -6.85 -.35) (end 6.85 3.65) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
'(fp_text user "1" (at -5.75 -.65) (layer "F.Fab") (effects (font (size .45 .45) (thickness .08))))']
# Reference pattern:3.5mm from signal-pad TOP to nail-pad BOTTOM,
# hence centre separation3.5-.35-.5=2.65mm, not3.5mm.
for pin in range(1,25):
    x=-5.75+(pin-1)*.5
    fp.append(f'(pad "{pin}" smd rect (at {x} 0) (size .3 .7) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))')
for x in [-6.54,6.54]:
    fp.append(f'(pad "" smd rect (at {x} 2.65) (size .3 1) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025))')
fp.append(')');(O/'RehberMolex.pretty'/(part+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
for f in SRC.glob('*.kicad_sym'):(O/f.name).write_bytes(f.read_bytes())
for f in SRC.glob('*.kicad_sch'):
    name=NAME+'.kicad_sch' if f.stem=='rehber-nrf9151-mainboard' else f.name
    (O/name).write_text(f.read_text().replace('rehber-nrf9151-mainboard',NAME))
(O/(NAME+'.kicad_pro')).write_bytes((SRC/'rehber-nrf9151-mainboard.kicad_pro').read_bytes())
for table in ['fp-lib-table','sym-lib-table']:
    s=(SRC/table).read_text()
    for uri in re.findall(r'\(uri "([^\"]+)"\)',s):
        target=Path(uri.replace('${KIPRJMOD}',str(SRC))).resolve()
        # Symbols copied locally; footprint directories continue to source tree.
        if target.suffix=='.kicad_sym':target=O/target.name
        s=s.replace(uri,'${KIPRJMOD}/'+os.path.relpath(target,O))
    tree=parse(s)
    tree.append(['lib',['name','RehberMolex'],['type','KiCad'],['uri','${KIPRJMOD}/'+('RehberMolex.pretty' if table=='fp-lib-table' else 'RehberMolex.kicad_sym')],['options',''],['descr','Compact camera connector candidate']])
    (O/table).write_text(emit(tree)+'\n')
design=json.loads((SRC/'design.json').read_text());j=next(q for q in design if q['ref']=='J701')
old=copy.deepcopy(j);camera_pins={str(i):old['pins'][str(i)] for i in range(1,25)}
# Chosen candidate interface contract, not a tested commodity-camera match:
# camera lens up; exposed contacts down; tail inserted toward-Y into +Y mouth.
# The source camera contact-side view is mirrored and turned180degrees; its
# logical1 is then at the right, opposite connector pad1 at the left.
mapping={str(i):str(25-i) for i in range(1,25)}
names=['NC','AGND','SIO_D','AVDD','SIO_C','RESET','VSYNC','PWDN','HREF','DVDD','DOVDD','D7','XCLK','D6','DGND','D5','PCLK','D4','D0','D3','D1','D2','NC','NC']
j.update(value='OV3660 / 5034802400 / MATING REVIEW',lib='RehberMolex:Camera24_ReverseContract',
    footprint='RehberMolex:'+part,pins={mapping[k]:v for k,v in camera_pins.items()},
    mpn='5034802400',source='https://www.molex.com/en-us/products/part-detail/5034802400',
    note='Candidate reverse camera-to-socket numbering contract; commodity module SKU/cable tolerances/mating/FFC path unqualified. Floating unnumbered metal nails; previous MP=GND removed.1mm reference height; F-side only in placement model.')
symbol=box_symbol(j['lib'],[(str(i),'CAM'+str(25-i)+'_'+names[24-i],'passive') for i in range(1,25)])
root=parse((O/(NAME+'.kicad_sch')).read_text());rootid=child(root,'uuid')[1]
sheet=next(t for t in children(root,'sheet') if any(x[1]=='Sheetfile' and x[2]=='camera_connector.kicad_sch' for x in children(t,'property')))
sid=child(sheet,'uuid')[1]
write_sheet(O/'camera_connector.kicad_sch',NAME,rootid,sid,[j],{j['lib']:symbol},[
    'OV3660 candidate:1.8V IO,2.8V analog,1.5V core; sequence IO->analog->core. Physical qualification pending.',
    'Camera logical pin n -> connector pad25-n for documented lens-up/contacts-down insertion contract; commodity mating NOT verified.',
    'Molex5034802400 nominal geometry; nails floating; cable width/fingers/corner/stiffener and full bend/optical path unresolved.'])
lib=copy.deepcopy(symbol);lib[1]=j['lib'].split(':')[1]
(O/'RehberMolex.kicad_sym').write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],lib])+'\n')
b=p.LoadBoard(str(CONTROL/'rehber-nrf-controls-review.kicad_pcb'));oldf=next(f for f in b.GetFootprints() if f.GetReference()=='J701')
f=p.FootprintLoad(str(O/'RehberMolex.pretty'),part);assert f
b.Add(f);f.SetReference('J701');f.SetValue(j['value']);f.SetFPID(p.LIB_ID('RehberMolex',part))
f.SetPath(oldf.GetPath());f.SetPosition(oldf.GetPosition());f.SetOrientation(oldf.GetOrientation())
f.Reference().SetVisible(False);f.Value().SetVisible(False)
for pad in f.Pads():
    if pad.GetNumber() and j['pins'][pad.GetNumber()]:pad.SetNet(b.FindNet(j['pins'][pad.GetNumber()]))
b.DeleteNative(oldf);assert len(list(b.GetFootprints()))==238 and not b.GetTracks()
p.SaveBoard(str(O/(NAME+'.kicad_pcb')),b)
dump(O/'design.json',design)
with (O/'bom.csv').open('w',newline='') as stream:
    keys=['ref','value','mpn','footprint','source','note','dnp'];w=csv.DictWriter(stream,fieldnames=keys);w.writeheader()
    w.writerows({k:q.get(k,'') for k in keys} for q in design)
dump(O/'camera-interface.json',dict(part='5034802400',logical_camera_pins=camera_pins,camera_to_socket=mapping,
    mating_contract='Lens-up, camera exposed fingers down, tail insertion toward-Y into connector+Y mouth; camera logical1 at right -> socket24. Derived nominal drawing orientation, not physical verification.',
    commodity_module_mating_verified=False,orderable_camera_SKU_verified=False,tail_tolerance_qualified=False,
    floating_mechanical_nails=True,removed_old_MP_GND=True,parts=238,unchanged_other_refs=237,
    full_fit_proven=False,firmware_integrated=False,physical_test=False,
    source_sha256={str(q.relative_to(R)):sha(q) for q in [SRC/'design.json',SRC/'camera_connector.kicad_sch',CONTROL/'rehber-nrf-controls-review.kicad_pcb',
        O/'sources/molex-series-mirror.pdf',R/'hardware/v10/research/nrf9151-placement-refinement/sources/ov3660-module.pdf',Path(__file__)]}))
print('Full238-part camera candidate written;237parts unchanged. Real Molex lands, explicit reverse interface contract; mating/fit unqualified.')
