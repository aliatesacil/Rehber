#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Generate conservative XY courtyards at estimated component heights, not vendor 3D models."""
import json
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parents[2]
b=p.LoadBoard(str(root/'hardware/v05/rehber-v05.kicad_pcb'))
rows=[];lines=['// GENERATED. XY = KiCad courtyard; Z = unverified height allowance.', 'module component_envelopes(){']
for f in sorted(b.GetFootprints(),key=lambda x:x.GetReference()):
    if f.IsDNP():continue
    ref=f.GetReference()
    shapes=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd]
    if not shapes: shapes=[s.GetBoundingBox() for s in f.Pads()]
    xmin=min(p.ToMM(s.GetX()) for s in shapes)-100+13
    ymin=min(p.ToMM(s.GetY()) for s in shapes)-100+13
    xmax=max(p.ToMM(s.GetX()+s.GetWidth()) for s in shapes)-100+13
    ymax=max(p.ToMM(s.GetY()+s.GetHeight()) for s in shapes)-100+13
    height={'U1':12,'U2':16,'U3':2.4,'SW1':6}.get(ref,8.5 if ref.startswith('J') else 3)
    rows.append({'ref':ref,'origin':[xmin,ymin,16.2],'size':[xmax-xmin,ymax-ymin,height],'height_verified':False})
    shade='DarkSlateGray' if ref.startswith('U') else 'SandyBrown' if ref.startswith('C') else 'DimGray'
    lines.append(f'color("{shade}")translate([{xmin:.4f},{ymin:.4f},16.2])cube([{xmax-xmin:.4f},{ymax-ymin:.4f},{height}]); // {ref}')
lines.append('}')
(root/'mechanical/v05/components.scad').write_text('\n'.join(lines)+'\n')
(root/'mechanical/v05/reports/component_envelopes.json').write_text(json.dumps(rows,indent=2)+'\n')
print(f'{len(rows)} populated footprint envelopes; heights need physical or vendor model confirmation.')
