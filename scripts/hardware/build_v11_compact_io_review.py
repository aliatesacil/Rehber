#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate PCAL6416AEX1 land/pin-map review; never replace the active board."""
from pathlib import Path
import hashlib, json, subprocess, shutil
import pcbnew as p

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/nrf9151-compact-io'
SOURCE = ROOT / 'hardware/v10/research/nrf9151-whole-placement/full-ground-board/rehber-v11-ground.kicad_pcb'
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
source_hash = sha(SOURCE)
source = p.LoadBoard(str(SOURCE))
old = next(f for f in source.GetFootprints() if f.GetReference() == 'U101')
old_nets = {a.GetNumber(): a.GetNetname() for a in old.Pads() if a.GetNumber()}
# NXP datasheet rev7.1 p5 Fig7 (EX1, NOT the different EV BGA mapping).
signals = {
 'A1': ('RESET', '24'), 'A2': ('VDD_I2C', '21'), 'A3': ('VDD_P', '21'),
 'A4': ('SCL', '19'), 'A5': ('ADDR', '9'), 'B1': ('P0_0', '1'),
 'B3': ('INT', '22'), 'B4': ('SDA', '20'), 'B5': ('P1_7', '17'),
 'C1': ('P0_2', '3'), 'C2': ('P0_3', '4'), 'C3': ('P0_1', '2'),
 'C4': ('P1_6', '16'), 'C5': ('P1_5', '15'), 'D1': ('P0_4', '5'),
 'D2': ('P0_7', '8'), 'D3': ('P1_0', '10'), 'D4': ('P1_4', '14'),
 'D5': ('P1_3', '13'), 'E1': ('P0_5', '6'), 'E2': ('P0_6', '7'),
 'E3': ('GND', '18'), 'E4': ('P1_1', '11'), 'E5': ('P1_2', '12'),
}
assert len(signals) == 24 and 'B2' not in signals
lib = OUT / 'RehberCompactIO.pretty'
lib.mkdir(parents=True, exist_ok=True)
mod = 'NXP_PCAL6416AEX1_SOT1895-1'
fp = [f'(footprint "{mod}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
 '(descr "NXP SOT1895-1 p3: 0.25mm copper/paste, 0.4mm pitch, 0.32mm mask openings; EX1 top-view p5 pinmap. Routing/assembly unqualified.") (attr smd)',
 '(property "Reference" "REF**" (at 0 -1.8) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "PCAL6416AEX1Z" (at 0 1.8) (layer "F.Fab") (effects (font (size .5 .5) (thickness .08))))',
 '(fp_rect (start -1 -1) (end 1 1) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))',
 # 2.21mm occupied area plus project0.25mm assembly allowance each side.
 '(fp_rect (start -1.355 -1.355) (end 1.355 1.355) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))',
 '(fp_line (start -.95 -.65) (end -.65 -.95) (stroke (width .05) (type solid)) (layer "F.Fab"))']
records = []
for number, (signal, previous) in signals.items():
 x = (int(number[1]) - 3) * .4
 y = ('ABCDE'.index(number[0]) - 2) * .4
 fp.append(f'(pad "{number}" smd rect (at {x:.3f} {y:.3f}) (size .25 .25) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .035))')
 records.append(dict(pad=number, signal=signal, xy_mm=[round(x,3),round(y,3)], previous_pad=previous, net=old_nets[previous]))
fp.append(')')
footprint = lib / (mod + '.kicad_mod')
footprint.write_text('\n'.join(fp) + '\n')
b = p.BOARD()
b.SetCopperLayerCount(2)
new = p.FootprintLoad(str(lib), mod)
new.SetReference('U101'); new.SetValue('PCAL6416AEX1Z')
new.SetFPID(p.LIB_ID('RehberCompactIO', mod))
new.SetPosition(p.VECTOR2I(p.FromMM(14), p.FromMM(12)))
b.Add(new)
comparison = old.Duplicate()
comparison.SetReference('U102')
if comparison.GetLayer() == p.B_Cu: comparison.Flip(comparison.GetPosition(),False)
comparison.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
comparison.SetPosition(p.VECTOR2I(p.FromMM(7), p.FromMM(12)))
b.Add(comparison)
net_objects = {}
def assign(a, name):
 if not name:
  a.SetNetCode(0); return
 if name not in net_objects:
  net_objects[name] = p.NETINFO_ITEM(b, name); b.Add(net_objects[name])
 a.SetNet(net_objects[name])
for a in comparison.Pads(): assign(a, 'OLD_' + old_nets[a.GetNumber()] if old_nets.get(a.GetNumber()) else '')
by_number = {r['pad']:r for r in records}
for a in new.Pads():
 name = by_number[a.GetNumber()]['net']
 assign(a, 'NEW_' + name if name else '')
for start, end in [((2,7),(18,7)),((18,7),(18,17)),((18,17),(2,17)),((2,17),(2,7))]:
 edge = p.PCB_SHAPE(b); edge.SetShape(p.SHAPE_T_SEGMENT); edge.SetLayer(p.Edge_Cuts)
 edge.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in start))); edge.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in end)))
 edge.SetWidth(p.FromMM(.05)); b.Add(edge)
board = OUT / 'compact-io-review.kicad_pcb'
p.SaveBoard(str(board), b)
# The full project policy is retained; exception ONLY the new component's two pads.
project = json.loads(SOURCE.with_suffix('.kicad_pro').read_text())
(OUT/'compact-io-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
(OUT/'compact-io-review.kicad_dru').write_text('''(version 1)
# Conditional fabrication only. Does not permit0.15mm tracks or vias.
(rule "PCAL6416AEX1 internal pad spacing - conditional"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U101') && B.memberOfFootprint('U101')")
 (constraint clearance (min 0.15mm)))
''')
# Embed original comparison land too, so this review is independently portable.
oldlib = OUT / 'RehberControl.pretty'; oldlib.mkdir(exist_ok=True)
original_mod = ROOT / 'hardware/v10/research/nrf9151-packing-extension/spacing-candidate/footprints/RehberControl.pretty/TI_RTW0024B_TCA9539.kicad_mod'
shutil.copyfile(original_mod, oldlib / original_mod.name)
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7)\n (lib (name "RehberCompactIO") (type "KiCad") (uri "${KIPRJMOD}/RehberCompactIO.pretty") (options "") (descr "Conditional EX1 candidate"))\n (lib (name "RehberControl") (type "KiCad") (uri "${KIPRJMOD}/RehberControl.pretty") (options "") (descr "Original comparison")))\n')
run = subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(OUT/'drc.json'),str(board)],capture_output=True,text=True)
assert run.returncode == 0, run.stderr
drc = json.loads((OUT/'drc.json').read_text())
assert not drc['violations'], drc['violations']
reloaded = p.LoadBoard(str(board)); actual = next(f for f in reloaded.GetFootprints() if f.GetReference()=='U101')
assert len(list(actual.Pads()))==24
for a in actual.Pads():
 r = by_number[a.GetNumber()]; assert a.GetNetname() == ('NEW_'+r['net'] if r['net'] else '')
 assert list(a.GetSize()) == [p.FromMM(.25)]*2
def bounds(f):
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd]
 return [(max(q.GetRight() for q in boxes)-min(q.GetLeft() for q in boxes))/1e6,
         (max(q.GetBottom() for q in boxes)-min(q.GetTop() for q in boxes))/1e6]
old_box, new_box = bounds(comparison), bounds(new)
report = dict(status='REVIEW_ONLY', active_board_changed=False, source_board_sha256=source_hash,
 package='PCAL6416AEX1Z/SOT1895-1', pin_map=records, body_nominal_mm=[2,2,.35], body_max_mm=[2.1,2.1,.4],
 land_mm=[.25,.25], pitch_mm=.4, mask_opening_mm=[.32,.32], mask_web_mm=.08, paste_mm=[.25,.25],
 original_courtyard_bounds_mm=old_box, candidate_courtyard_bounds_mm=new_box,
 courtyard_bbox_area_saved_mm2=old_box[0]*old_box[1]-new_box[0]*new_box[1],
 address_7bit='0x20 with ADDR=GND;0x21 with ADDR=VDD_P', current_firmware_address='0x74', firmware_compatible_as_is=False,
 DRC_violations=len(drc['violations']), unconnected=len(drc['unconnected_items']),
 physical_test=False, assembly_qualified=False, escape_routing_proven=False, full_fit_proven=False,
 notes=['Comparison nets have OLD_/NEW_ prefixes: two isolated comparison circuits, no tied outputs.',
 'B2 is empty. EX1 pin mapping differs from EV BGA and original TI RTW.',
 'Both supply pads map to MCU_3V3; existing C101/C102 need a local decoupling placement proof.',
 'Current firmware hardcodes0x74 in both NrfExpander and the I2C backend; do not flash it on this candidate.',
 'Added Agile-I/O registers and default masked interrupt must be handled/audited before selection.',
 'Interior pad escape is not routed. Existing0.6/0.3mm through vias are too large for0.4mm grid. HDI or finer routing may be needed.',
 '0.15mm rule applies only to intra-U101 pad pairs; no global track/via clearance relaxation.',
 'Nominal courtyard savings excludes breakout vias, decoupling and routing reservations; not full PCB-fit evidence.'],
 sources=[dict(url='https://www.nxp.com/docs/en/data-sheet/PCAL6416A.pdf',pages=[5,6,7,8,9,17,18]),dict(url='https://www.nxp.com/docs/en/package-information/SOT1895-1.pdf',pages=[2,3])])
assert sha(SOURCE)==source_hash
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print('Candidate24 pad map checked; area saving',round(report['courtyard_bbox_area_saved_mm2'],3),'mm2; DRC',report['DRC_violations'],'open',report['unconnected'],'; active design unchanged.')
