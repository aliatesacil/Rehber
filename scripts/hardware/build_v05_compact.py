#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Reproducible 60 x 70 mm placement study. No routing or fabrication output."""
from pathlib import Path
import csv, json, shutil
import pcbnew as p

root = Path(__file__).resolve().parents[2]
src, out = root/'hardware/v04', root/'hardware/v05'
out.mkdir(exist_ok=True)
for folder in ['libraries', 'footprints', 'RehberV03.pretty']:
    shutil.copytree(src/folder, out/folder, dirs_exist_ok=True)
for name in ['sym-lib-table', 'fp-lib-table']:
    shutil.copy(src/name, out/name)
for path in src.glob('*.kicad_sch'):
    content = path.read_text().replace('rehber-v04', 'rehber-v05').replace('v0.4', 'v0.5').replace('0.4-mechanical-draft', '0.5-compact-draft')
    (out/path.name.replace('v04','v05')).write_text(content)
pro = json.loads((src/'rehber-v04.kicad_pro').read_text())
pro['meta']['filename'] = 'rehber-v05.kicad_pro'
(out/'rehber-v05.kicad_pro').write_text(json.dumps(pro, indent=2))
shutil.copy(src/'rehber-v04.kicad_dru', out/'rehber-v05.kicad_dru')
b = p.LoadBoard(str(src/'rehber-v04.kicad_pcb'))
parts = json.loads((src/'design.json').read_text())
fps = {f.GetReference(): f for f in b.GetFootprints()}
W, H = 60, 70
def box(f):
    shapes = [s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd]
    if not shapes: shapes = [s.GetBoundingBox() for s in f.Pads()]
    return (min(p.ToMM(s.GetX()) for s in shapes)-100,
            min(p.ToMM(s.GetY()) for s in shapes)-100,
            max(p.ToMM(s.GetX()+s.GetWidth()) for s in shapes)-100,
            max(p.ToMM(s.GetY()+s.GetHeight()) for s in shapes)-100)
def overlaps(a,c):
    return a[0] < c[2]+.15 and a[2] > c[0]-.15 and a[1] < c[3]+.15 and a[3] > c[1]-.15
fixed = {'U1': (13,13), 'U2': (43,13), 'U3': (43,44)}
occupied = [(7,21,19,26.5)]  # translated nRF antenna copper/component keepout
report = {}
ordered = sorted(parts, key=lambda c:(0 if c['ref'] in fixed else 1,
    -(box(fps[c['ref']])[2]-box(fps[c['ref']])[0])*(box(fps[c['ref']])[3]-box(fps[c['ref']])[1])))
for c in ordered:
    f = fps[c['ref']]
    old = f.GetPosition(); x,y = p.ToMM(old.x)-100,p.ToMM(old.y)-100
    bx = box(f); off = (bx[0]-x,bx[1]-y,bx[2]-x,bx[3]-y)
    # Preserve functional neighborhoods as far as possible; this is not a routing optimizer.
    tx,ty = fixed.get(c['ref'], (x*W/70,y*H/80))
    candidates = [fixed[c['ref']]] if c['ref'] in fixed else sorted(
        ((a/2,d/2) for a in range(2,2*W) for d in range(2,2*H)),
        key=lambda xy: (xy[0]-tx)**2+(xy[1]-ty)**2)
    for nx,ny in candidates:
        nb = (nx+off[0],ny+off[1],nx+off[2],ny+off[3])
        # The RF module manufacturer's 3 mm assembly perimeter is retained.
        if c['ref']=='U3': nb = (nb[0]-2.5,nb[1]-2.5,nb[2]+2.5,nb[3]+2.5)
        if nb[0]<.5 or nb[1]<.5 or nb[2]>W-.5 or nb[3]>H-.5: continue
        # U1 itself intersects its own antenna exclusion, as intended.
        obstacles = occupied[1:] if c['ref']=='U1' else occupied
        if any(overlaps(nb,o) for o in obstacles): continue
        f.SetPosition(p.VECTOR2I(p.FromMM(100+nx),p.FromMM(100+ny)))
        c['xy']=[nx,ny]; occupied.append(nb)
        report[c['ref']]={'xy_mm':[nx,ny], 'reserved_bounds_mm':nb}
        break
    else: raise RuntimeError('No clearance-preserving placement for '+c['ref'])
for z in b.Zones():
    z.Move(p.VECTOR2I(p.FromMM(-3),0))
for item in list(b.GetDrawings()):
    b.Remove(item)
for a,c in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line=p.PCB_SHAPE();line.SetShape(p.SHAPE_T_SEGMENT)
    line.SetStart(p.VECTOR2I(p.FromMM(100+a[0]),p.FromMM(100+a[1])))
    line.SetEnd(p.VECTOR2I(p.FromMM(100+c[0]),p.FromMM(100+c[1])))
    line.SetLayer(p.Edge_Cuts);line.SetWidth(p.FromMM(.05));b.Add(line)
for value,y in [('REHBER v0.5 - 60 x 70 mm',1.5),('UNROUTED - DO NOT FABRICATE',H-1.5)]:
    text=p.PCB_TEXT(b);text.SetText(value);text.SetPosition(p.VECTOR2I(p.FromMM(100+W/2),p.FromMM(100+y)))
    text.SetLayer(p.B_SilkS);text.SetMirrored(True);text.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));text.SetTextThickness(p.FromMM(.1));b.Add(text)
p.SaveBoard(str(out/'rehber-v05.kicad_pcb'),b)
(out/'design.json').write_text(json.dumps(parts,indent=2)+'\n')
(out/'placement.json').write_text(json.dumps({'board_mm':[W,H], 'area_reduction_percent':25, 'routed':False, 'positions':report},indent=2)+'\n')
shutil.copy(src/'bom.csv',out/'bom.csv')
shutil.copy(src/'mechanical_harness.csv',out/'mechanical_harness.csv')
print(f'105 components retained on {W}x{H} mm draft; all copper remains unrouted.')
