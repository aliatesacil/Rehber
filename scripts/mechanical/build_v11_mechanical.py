#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""9.85 mm requested envelope using v10 candidates and explicit maximum modem dimensions.

This is a packaging study. A thin optical window is an unsourced requirement,
not an approved part or a claim that the complete hardware fits.
"""
from pathlib import Path
import json, hashlib

root = Path(__file__).resolve().parents[2]
src = root / 'mechanical/v10'
out = root / 'mechanical/v11'
for folder in ['stl', 'preview', 'reports']:
    (out / folder).mkdir(parents=True, exist_ok=True)
data = json.loads((src / 'interface.json').read_text())
data['revision'] = 'v11 / latest requested 47 x 41 x 9.85 mm envelope'
data['body_mm'] = [47, 41, 9.85]
data['warnings'] = [('The v11 fit board is mechanical only; shared v10/electrical contains partial circuitry and unrouted footprints; full enclosure fit pending' if w == 'L-shaped PCB has no electrical netlist, pads or routing yet' else w) for w in data['warnings']]
data['axis_note'] = 'User height 47 mm mapped to the horizontal strap axis in CAD; width 41 mm across wrist.'
data['cover'] = {
    'split_z_mm': 8.85,
    'lid_thickness_mm': 1.0,
    'window_origin_mm': [23.1, 26.1, 9.55],
    'window_size_mm': [21.8, 13.3, 0.30],
    'window_part_selected': False,
    'window_mount_and_seal_complete': False,
    'camera_to_window_nominal_gap_mm': 0.10,
    'note': 'Camera rises through the lid aperture. 0.30 mm optical sheet is an UNSOURCED requirement. No qualified tolerance stack or window retention.'
}
data['warnings'].insert(0, '9.85 mm is a requested outer limit; 0.30 mm window and 0.10 mm camera clearance are not qualified')
data['warnings'].insert(1, 'Do not infer optical window strength, retention or waterproofing from this envelope')
data['motor_wire_passages'] = {
    'status': 'Nominal case-wall openings aligned with existing strap channels only',
    'openings': [
        {'side': 'left', 'origin_mm': [-0.1, 19.5, 1.5], 'size_mm': [1.2, 2, 1]},
        {'side': 'right', 'origin_mm': [45.9, 19.5, 1.5], 'size_mm': [1.2, 2, 1]}
    ],
    'nominal_clear_width_mm': 2,
    'nominal_clear_height_mm': 1,
    'strap_channel_global_y_mm': [19.5, 21.5],
    'strap_channel_global_z_mm': [1.5, 2.5],
    'wire_insulation_diameter_qualified': False,
    'wire_path_to_board_qualified': False,
    'strain_relief_and_seal_qualified': False,
    'note': 'No solder-pad shrink or relocation. Passages do not establish a complete wire route, minimum bend radius or ingress protection.'
}
data['warnings'].append('Two motor-wire passages cut through side walls at the existing strap channels; wire diameter, full lead routing, strain relief, root attachment and seal remain unqualified')
# Preserve modem XY center from the actual active/review PCB; expand its envelope.
modem_source_path=root/'hardware/v10/research/raised-board/sources.json'
modem_source=json.loads(modem_source_path.read_text())['modem']
lte=next(v for v in data['items'] if v['ref']=='LTE')
assert lte['origin']==[25,2.2,3.2] and lte['size']==[17.7,15.8,2.4], 'Review source placement before transforming maximum modem envelope'
maximum=[round(x+y,6) for x,y in zip(modem_source['nominal_LWH_mm'],modem_source['plus_tolerance_LWH_mm'])]
assert maximum==[17.9,16.0,2.6]
center=[round(lte['origin'][i]+lte['size'][i]/2,6) for i in range(2)]
solder=modem_source['assumed_solder_height_mm']
lte['origin']=[round(center[0]-maximum[0]/2,6),round(center[1]-maximum[1]/2,6),3.2]
lte['size']=[maximum[0],maximum[1],round(maximum[2]+solder,6)]
lte['status']='Maximum body17.9x16.0x2.6mm + assumed0.15mm solder envelope; center preserved; not a qualified production stack'
lte['source']=modem_source['source']
lte['maximum_body_origin_mm']=[lte['origin'][0],lte['origin'][1],round(lte['origin'][2]+solder,6)]
lte['maximum_body_size_mm']=maximum
lte['assumed_solder_height_mm']=solder
lte['source_pdf_sha256']=modem_source['pdf_sha256']
data['modem_envelope_revision']={'source_record_sha256':hashlib.sha256(modem_source_path.read_bytes()).hexdigest(),'maximum_body_drawing_printed_page':56,'XY_center_mm':center,'envelope_top_mm':round(lte['origin'][2]+lte['size'][2],6),'previous_nominal_top_mm':5.6,'scope':'Only LTE envelope updated. Other boxes retain older partial electrical placement; this is not modem-tolerance226/28 full-BOM assembly.'}
data['warnings'].append('LTE now uses maximum body17.9x16.0x2.6mm plus assumed0.15mm mounting height. Other items remain older coarse envelopes; latest full-BOM review coordinates are not synchronized.')

(out / 'interface.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
components=(src/'components.scad').read_text()
old_lte='color([0.55, 0.57, 0.6])translate([25, 2.2, 3.2])cube([17.7, 15.8, 2.4]); // LTE'
assert components.count(old_lte)==1
components=components.replace(old_lte,f"color([0.55, 0.57, 0.6])translate({lte['origin']})cube({lte['size']}); // LTE maximum body + assumed solder")
components += f"\nmodule modem_envelope(){{translate({lte['origin']})cube({lte['size']});}}\n"
components += f"module modem_max_body(){{translate({lte['maximum_body_origin_mm']})cube({lte['maximum_body_size_mm']});}}\n"
(out/'components.scad').write_text(components)
(out / 'battery_flex.scad').write_text((src / 'battery_flex.scad').read_text())
scad = (src / 'rehber_mini.scad').read_text()
scad = scad.replace('v10: 47 x 41 x 10.7 mm', 'v11: 47 x 41 x 9.85 mm')
scad = scad.replace('D=10.7;split=9.7;', 'D=9.85;split=8.85;')
old_base = 'module base(){difference(){rr(W,L,split,5);translate([1,1,1])rr(W-2,L-2,split,4);}}'
assert old_base in scad, 'Review changed base geometry before adding wire passages'
scad = scad.replace(old_base,
    '// Nominal wire passages follow existing strap channels; seal/strain relief absent.\n'
    'module motor_wire_passages(){for(x=[-.1,45.9])translate([x,19.5,1.5])cube([1.2,2,1]);}\n'
    'module base(){difference(){rr(W,L,split,5);translate([1,1,1])rr(W-2,L-2,split,4);motor_wire_passages();}}')
scad = scad.replace('module window(){rr(21.8,13.3,.5,.5);}',
                    '// UNSOURCED 0.30 mm optical-sheet envelope; retention and seal absent.\nmodule window(){rr(21.8,13.3,.3,.5);}')
scad = scad.replace('23.1,26.1,10.1+explode', '23.1,26.1,9.55+explode')
scad = scad.replace('12,y,10.1+explode', '12,y,9.25+explode')
scad += '\nif(part=="modem_envelope")modem_envelope();\nif(part=="modem_max_body")modem_max_body();\n'
(out / 'rehber_mini.scad').write_text(scad)
print('v11 envelope generated; maximum modem envelope applied; optical window and complete assembly unqualified')
