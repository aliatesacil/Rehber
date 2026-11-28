#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Manufacturer-dimensioned MHF4 candidate, with explicit plug space reservation."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/compact-interfaces'
lib=out/'RehberCompactRF.pretty';lib.mkdir(parents=True,exist_ok=True)
left=[(-1.25,-.79),(-.67,-.79),(-.67,-.27),(-.75,-.19),(-.75,.19),(-.67,.27),(-.67,.79),(-1.25,.79)]
right=[(-x,y) for x,y in reversed(left)]
clear=[(-.67,-.79),(-.25,-.79),(-.25,-.5),(.25,-.5),(.25,-.79),(.67,-.79),(.67,-.27),(.75,-.19),(.75,.19),(.67,.27),(.67,.79),(.3,.79),(.3,.55),(-.3,.55),(-.3,.79),(-.67,.79),(-.67,.27),(-.75,.19),(-.75,-.19),(-.67,-.27)]
xy=lambda pts:' '.join(f'(xy {x:.6f} {y:.6f})' for x,y in pts)
fp=['''(footprint "IPEX_20449_MHF4_Mated_REVIEW" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "I-PEX 20449 rev22 p4 land and paste; 20611-001R plug candidate exits +Y. 3.2x5 courtyard is OUR provisional plug reservation, not manufacturer jig access. No final RF/assembly qualification.") (attr smd)
 (property "Reference" "REF**" (at 0 -2) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .1))))
 (property "Value" "20449-001E-03" (at 0 3.8) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))
 (fp_rect (start -1.575 -1.575) (end 1.575 3.375) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (fp_rect (start -1 -.84) (end 1 .84) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_circle (center 0 0) (end .75 0) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_rect (start -.5 .84) (end .5 3) (stroke (width .05) (type solid)) (fill none) (layer "Dwgs.User"))
 (pad "1" smd rect (at 0 .9) (size .6 .7) (layers "F.Cu" "F.Mask") (solder_mask_margin 0))
 (pad "2" smd rect (at 0 -.875) (size .5 .75) (layers "F.Cu" "F.Mask") (solder_mask_margin 0))''']
for pts,anchor in [(left,-1),(right,1)]:
    local=[(x-anchor,y) for x,y in pts]
    fp.append(f'''(pad "2" smd custom (at {anchor} 0) (size .1 .1) (layers "F.Cu" "F.Mask") (solder_mask_margin 0)
 (options (clearance outline) (anchor rect))
 (primitives (gr_poly (pts {xy(local)}) (width 0) (fill yes))))''')
for x,y,w,h in [(-1,0,.5,.9),(1,0,.5,.9),(0,-1.01,.38,.38),(0,1.02,.36,.36)]:
    fp.append(f'(pad "" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Paste"))')
# The shaded area must not have resist. F.Mask graphic opens the same contour.
fp.append(f'(fp_poly (pts {xy(clear)}) (stroke (width 0) (type solid)) (fill solid) (layer "F.Mask"))')
# Conservatively reserve all copper layers until stack-up/RF transition review.
fp.append(f'''(zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "In3.Cu" "In4.Cu" "B.Cu")
 (hatch edge .5) (connect_pads (clearance 0)) (min_thickness .01) (filled_areas_thickness no)
 (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
 (fill (thermal_gap .5) (thermal_bridge_width .5)) (polygon (pts {xy(clear)})))''')
fp.append(')')
(lib/'IPEX_20449_MHF4_Mated_REVIEW.kicad_mod').write_text('\n'.join(fp)+'\n')
previous=json.loads((out/'manifest.json').read_text()) if (out/'manifest.json').exists() else {}
previous_sources={s['url']:s for s in previous.get('sources',[])}
sources=[]
for name,url,pages in [
    ('receptacle','https://www.i-pex.com/sites/default/files/downloads/pdf/2D_MHF_4_RECEPTACLE_20449_1C22.pdf',[1,2,4]),
    ('plug','https://www.i-pex.com/sites/default/files/downloads/pdf/2D_MHF_4_PLUG_ASSEMBLY_20611C3.pdf',[1]),
    ('manual','https://www.i-pex.com/sites/default/files/downloads/pdf/MANUAL_MHF_4_HIM-10003-08EN.pdf',[2,3,4])]:
    f=Path('/tmp/rehber-mhf4'+('' if name=='receptacle' else '-'+name)+'.pdf')
    if f.exists():digest=hashlib.sha256(f.read_bytes()).hexdigest()
    else:
        assert url in previous_sources, f'Download primary source to {f} for first generation'
        digest=previous_sources[url]['sha256']
    sources.append(dict(name=name,url=url,pages_reviewed=pages,sha256=digest))
design={a['ref']:a for a in json.loads((root/'hardware/v10/electrical/design.json').read_text())}
m=dict(scope='MHF4 candidate for two existing RF ports and the missing WiFi port; active PCB unchanged',
       receptacle_mpn='20449-001E-03',plug_mpn='20611-001R',coax_OD_mm=.81,
       mated_height_max_mm=1.2,nominal_impedance_ohm=50,rated_frequency_GHz=[0,9],mating_durability_cycles=30,
       sources=sources,reference_pin_convention={'1':'RF signal','2':'GND (three lands)'},
       copper_land=dict(signal_center_mm=[0,.9],signal_size_mm=[.6,.7],top_ground_center_mm=[0,-.875],top_ground_size_mm=[.5,.75],left_ground_polygon_mm=left,right_ground_polygon_mm=right),
       no_copper_no_resist_polygon_mm=clear,keepout_layers=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'],
       stencil_thickness_mm=.12,courtyard_bbox_mm=[3.2,5.0],
       courtyard_scope='Provisional mated plug/cable-root allocation, NOT jig access or full cable route. Includes own .30mm allowance beyond2.70mm plug-axis-to-crimp dimension and surrounding margin. Must validate against actual harness.',
       added_interface='J202',replaced_interfaces=['J301','J601'],
       interfaces=[dict(ref=r,pins=design[r]['pins'],original_footprint=design[r]['footprint'],footprint='RehberCompactRF:IPEX_20449_MHF4_Mated_REVIEW',mpn='20449-001E-03') for r in ['J202','J301','J601']],
       electrical_qualified=False,assembly_qualified=False,active_board_changed=False,
       limitations=['Not mechanically compatible with existing U.FL plugs; new harness/antenna termination required.',
                   'Keepout applied to all six copper layers conservatively; joint XY packing reserves its bounding rectangle on the opposite face. Final copper launch remains unqualified.',
                   'No final50ohm launch, controlled stack-up, ground return or RF measurements.',
                   'Assembly tool approaches from cable direction then vertically; no assembled-case service access claimed.',
                   'Cable restraint, wrist strain, loss, routing, enclosure collision and height tolerance remain unqualified.',
                   '1.2mm mating height excludes our separate solder/board/case tolerance budget.'])
(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(out/'joint-placement').mkdir(exist_ok=True)
(out/'joint-placement/fp-lib-table').write_text('''(fp_lib_table (version 7)
 (lib (name "RehberCompactRF") (type "KiCad") (uri "${KIPRJMOD}/../RehberCompactRF.pretty") (options "") (descr "MHF4 review candidate"))
 (lib (name "RehberCompact") (type "KiCad") (uri "${KIPRJMOD}/../../compact-passives/RehberCompact.pretty") (options "") (descr "Panasonic ERJ1RH candidate")))
''')
print('MHF4 candidate land/paste/keepout created; 3 interfaces; no active PCB change')
