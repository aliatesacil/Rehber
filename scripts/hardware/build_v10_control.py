#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Real TCA9539 control sheet; complete MCU/peripheral circuit remains pending."""
import copy
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid
from kicad_sexpr import symbol, children, child, emit
from v10_control_pins import ROOT, IOX, IOX_PAD, generate

OUT = ROOT / 'hardware/v10/control'
for folder in ('libraries', 'footprints', 'RehberControl.pretty', 'preview', 'reports'):
    (OUT / folder).mkdir(parents=True, exist_ok=True)
generate()
uid = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, 'rehber-v10-control/' + s))
q = lambda s: json.dumps(str(s), ensure_ascii=False)
project = 'rehber-v10-control'
rootid = uid('root')
source = 'https://www.ti.com/lit/ds/symlink/tca9539.pdf'
libid = 'RehberControl:TCA9539RTW'

# Symbol pin numbers follow QFN column of SCPS202C pp3-4, not TSSOP.
defs = [(p, f'P{i//8}{i%8}', 'bidirectional') for i, p in enumerate(IOX_PAD)]
defs += [(9, 'GND', 'power_in'), (18, 'A0', 'input'), (19, 'SCL', 'input'),
         (20, 'SDA', 'bidirectional'), (21, 'VCC', 'power_in'),
         (22, 'INT_N', 'open_collector'), (23, 'A1', 'input'),
         (24, 'RESET_N', 'input'), (25, 'EP', 'passive')]
sym = ['symbol', libid, ['pin_names', ['offset', '.5']], ['in_bom', 'yes'], ['on_board', 'yes'],
       ['property', 'Reference', 'U', ['at', '0', '27.94', '0'], ['effects', ['font', ['size', '1', '1']]]],
       ['property', 'Value', 'TCA9539RTW', ['at', '0', '25.4', '0'], ['effects', ['font', ['size', '1', '1']]]],
       ['symbol', 'TCA9539RTW_0_1', ['rectangle', ['start', '-15.24', '22.86'], ['end', '15.24', '-22.86'],
        ['stroke', ['width', '.254'], ['type', 'default']], ['fill', ['type', 'background']]]]]
unit = ['symbol', 'TCA9539RTW_1_1']
for i, (num, name, kind) in enumerate(defs):
    left = i >= 16
    y = (7.5 - i) * 2.54 if not left else (4 - (i-16)) * 2.54
    unit.append(['pin', kind, 'line', ['at', str(-20.32 if left else 20.32), str(y), '0' if left else '180'],
                 ['length', '5.08'], ['name', name, ['effects', ['font', ['size', '1', '1']]]],
                 ['number', str(num), ['effects', ['font', ['size', '1', '1']]]]])
sym.append(unit)

# TI RTW0024B pp39-41: use EP2.45; generic RTW EP2.7 is a different land pattern.
fpname = 'TI_RTW0024B_TCA9539'
fp = [f'(footprint {q(fpname)} (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
      '(descr "TI SCPS202C RTW0024B p40; 0.6x0.24 lands, 3.8 center span, EP2.45; stencil/process review pending")',
      '(fp_rect (start -2 -2) (end 2 2) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
      '(fp_rect (start -2.5 -2.5) (end 2.5 2.5) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
      '(fp_circle (center -2.3 -1.5) (end -2.2 -1.5) (stroke (width .1) (type default)) (fill none) (layer "F.SilkS"))',
      '(fp_text reference "REF**" (at 0 -3) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .12))))',
      f'(fp_text value {q(fpname)} (at 0 3) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))']
for n in range(1, 25):
    side, k = divmod(n-1, 6)
    x, y, w, h = [(-1.9, -1.25+k*.5, .6, .24), (-1.25+k*.5, 1.9, .24, .6),
                  (1.9, 1.25-k*.5, .6, .24), (1.25-k*.5, -1.9, .24, .6)][side]
    fp.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .208333) (solder_mask_margin .025))')
fp.append('(pad "25" smd rect (at 0 0) (size 2.45 2.45) (layers "F.Cu" "F.Mask") (solder_mask_margin .025))')
for x in (-.64, .64):
    for y in (-.64, .64):
        fp.append(f'(pad "" smd roundrect (at {x} {y}) (size 1.08 1.08) (layers "F.Paste") (roundrect_rratio .046296))')
fp.append(')')
(OUT / 'RehberControl.pretty' / (fpname+'.kicad_mod')).write_text('\n'.join(fp)+'\n')

parts = []
def add(ref, value, lib, footprint, pins, xy, note=''):
    parts.append(dict(ref=ref, value=value, lib=lib, footprint=footprint,
                      pins={str(k):v for k,v in pins.items()}, xy=xy, note=note))

pins = dict(zip(IOX_PAD, IOX))
pins.update({9:'GND',18:'GND',19:'PWR_SCL',20:'PWR_SDA',21:'MCU_3V3',
             22:'IOX_INT_N',23:'GND',24:'IOX_RESET_N',25:'GND'})
add('U101', 'TCA9539RTWR', libid, 'RehberControl:'+fpname, pins, (63.5, 83.82),
    'Address 0x74; exact package maximum 4.15x4.15x0.8mm. Local PCB power,ground,MCU/charger I2C and MCU reset routed; peripheral outputs and full fit remain pending.')
for idx, (net, val, dest) in enumerate(
        [(n, '100k', 'MCU_3V3' if i == 3 else 'GND') for i,n in enumerate(IOX[:10])] +
        [('IOX_RESET_N','100k','GND'), ('GNSS_IO_EN','100k','GND'),
         ('GNSS_PG','100k','GNSS_EN'), ('IOX_INT_N','10k','MCU_3V3')]):
    add('R'+str(101+idx), val, 'Device:R', 'Resistor_SMD:R_0402_1005Metric',
        {1:net,2:dest}, (165.1+(idx//7)*96.52, 30.48+(idx%7)*30.48), 'Default bias; downstream domain isolation is required')
next(a for a in parts if a['ref']=='R111')['note']='Reset pulldown; Panasonic ERJ2RKF1003X candidate,0402,1%,0.1W; land/assembly and reset timing unqualified.'
add('C101','100nF 10V','Device:C','Capacitor_SMD:C_0402_1005Metric',
    {1:'MCU_3V3',2:'GND'}, (350.52, 35.56))
add('C102','1uF 10V','Device:C','Capacitor_SMD:C_0402_1005Metric',
    {1:'MCU_3V3',2:'GND'}, (350.52, 66.04))
libs = {p['lib']:copy.deepcopy(sym if p['lib']==libid else symbol(p['lib'])) for p in parts}
libs['power:PWR_FLAG'] = symbol('power:PWR_FLAG')
sch = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A3")',
       '(title_block (title "REHBER / I-O expander subsystem / DRAFT") (rev "0.10-control"))',
       '(lib_symbols '+' '.join(emit(s) for s in libs.values())+')']

def label(net, x, y, angle, name):
    sch.append(f'(global_label {q(net)} (shape input) (at {x} {y} {angle}) (effects (font (size .9 .9)) (justify {"right" if angle==180 else "left"})) (uuid {uid(name)}))')

for p in parts:
    x,y = p['xy']; ref=p['ref']; s=libs[p['lib']]
    sch.append(f'(symbol (lib_id {q(p["lib"])}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)})')
    for key,val,px,py in [('Reference',ref,x if ref[0]=='U' else x-12.7,y-29 if ref[0]=='U' else y-1.27),
                          ('Value',p['value'],x if ref[0]=='U' else x-12.7,y-26.5 if ref[0]=='U' else y+1.27),
                          ('Footprint',p['footprint'],x,y),('Datasheet',source if ref[0]=='U' else '',x,y)]:
        sch.append(f'(property {q(key)} {q(val)} (at {px} {py} 0) (effects (font (size 1 1))'+(' (hide yes)' if key in ('Footprint','Datasheet') else '')+'))')
    sch.append(f'(instances (project {q(project)} (path "/{rootid}" (reference {q(ref)}) (unit 1)))))')
    for u in children(s,'symbol'):
        for pin in children(u,'pin'):
            n=child(pin,'number')[1]; a=child(pin,'at'); ang=int(a[3])
            px=round(x+float(a[1]),5);py=round(y-float(a[2]),5)
            dx,dy={0:(-3.81,0),180:(3.81,0),90:(0,3.81),270:(0,-3.81)}[ang]
            ex=round(px+dx,5);ey=round(py+dy,5)
            sch.append(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {uid(ref+n+"w")}))')
            label(p['pins'][n],ex,ey,180 if ang==0 else 0,ref+n+'l')
for i,net in enumerate(('GND','MCU_3V3')):
    x=30.48+i*35.56;y=190.5;ref='#FLG0'+str(i+1)
    sch.append(f'(symbol (lib_id "power:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid {uid(ref)}) (property "Reference" {q(ref)} (at {x} {y-5} 0) (effects (font (size 1 1)))) (property "Value" "PWR_FLAG" (at {x} {y-3} 0) (effects (font (size 1 1)))) (instances (project {q(project)} (path "/{rootid}" (reference {q(ref)}) (unit 1)))))')
    label(net,x,y,0,ref+'l')
for i,t in enumerate([
    'Subsystem only. MCU_3V3/GND supplied by separate power design; flags document this interface.',
    'PWR_SDA/SCL pullups are on power sheet. A0=A1=GND -> 0x74, distinct from TPS63811 at 0x75.',
    'GPIO48 -> RESET_N with pulldown. Verify all MCU reset/hold modes. Driver faults assert reset.',
    'CAM/MODEM command pins require isolation/translation; they are not direct peripheral connections.',
    'CHG_INT/STAT pullups are on power sheet. Modem status/RI must arrive as isolated 3.3V logic.',
    'MCU, camera rails/FFC, GNSS, RF, sound, motors and PCB routing remain incomplete.']):
    sch.append(f'(text {q(t)} (at 15 {245+i*4} 0) (effects (font (size 1 1)) (justify left)) (uuid {uid("note"+str(i))}))')
sch.append('(embedded_fonts no))')
(OUT/(project+'.kicad_sch')).write_text('\n'.join(sch)+'\n')
(OUT/(project+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':project+'.kicad_pro','version':1}},indent=2)+'\n')
bylib={}
for name,s in libs.items():
    lib,n=name.split(':');s=copy.deepcopy(s);s[1]=n;bylib.setdefault(lib,[]).append(emit(s))
for lib,syms in bylib.items():
    (OUT/'libraries'/(lib+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')\n')
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/libraries/{lib}.kicad_sym") (options "") (descr "Local copy"))' for lib in bylib)+')\n')
fplibs={'RehberControl'}
for p in parts:
    lib,n=p['footprint'].split(':');fplibs.add(lib)
    if lib=='RehberControl':continue
    dest=OUT/'footprints'/(lib+'.pretty');dest.mkdir(exist_ok=True)
    shutil.copyfile(Path(os.environ['KICAD9_FOOTPRINT_DIR'])/(lib+'.pretty')/(n+'.kicad_mod'), dest/(n+'.kicad_mod'))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(f'(lib (name {q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/'+('RehberControl.pretty' if lib=='RehberControl' else 'footprints/'+lib+'.pretty')+'") (options "") (descr "Local footprint"))' for lib in sorted(fplibs))+')\n')
(OUT/'design.json').write_text(json.dumps(parts,indent=2)+'\n')
with (OUT/'bom.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Notes'])
    for p in parts:w.writerow([p[k] for k in ('ref','value','footprint','note')])
pdf=Path('/tmp/rehber-v10-control/tca9539.pdf')
(OUT/'sources.json').write_text(json.dumps({'TCA9539':{'url':source,'document':'SCPS202C; RTW0024B land pattern p40',
    'sha256':hashlib.sha256(pdf.read_bytes()).hexdigest() if pdf.exists() else None}},indent=2)+'\n')
print(f'{len(parts)} actual expander components; pin map and BoardPins.h generated')
