#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Twelve real footprints for reviewing new rules; explicitly not a full PCB."""
from pathlib import Path
import json,shutil
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'hardware/v10/research/functional-neighborhood/joint-placement'
OUT=ROOT/'hardware/v10/research/mcu-bypass-vdda2/gallery';OUT.mkdir(parents=True,exist_ok=True)
anchor=json.loads((ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp/solution-clock-vdda2-fixed.json').read_text())
problem=json.loads((ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp/clock-vdda2-problem.json').read_text());es={a['ref']:a for a in problem['entries']}
b=p.LoadBoard(str(BASE/'joint-xy-review.kicad_pcb'));keep={a['ref'] for a in anchor['placements']}
for f in list(b.GetFootprints()):
 if f.GetReference() not in keep:b.DeleteNative(f)
for t in list(b.GetTracks()):b.DeleteNative(t)
for z in list(b.Zones()):b.DeleteNative(z)
for drawing in list(b.GetDrawings()):
 if drawing.GetLayer()!=p.Edge_Cuts:b.DeleteNative(drawing)
fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==12
for c in anchor['placements']:
 f=fps[c['ref']];o=es[c['ref']]['options'][c['option']];m=o['members'][0]
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T))
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bb=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 left=min(q.GetLeft() for q in bb)//1000;top=min(q.GetTop() for q in bb)//1000
 f.Move(p.VECTOR2I((c['x']+100000+2-left)*1000,(c['y']+100000+2-top)*1000))
label=p.PCB_TEXT(b);label.SetText('12-PART MCU CLOCK / SUPPLY PROXIMITY GALLERY\nNOT A COMPLETE CIRCUIT OR MANUFACTURING PCB');label.SetPosition(p.VECTOR2I(p.FromMM(102),p.FromMM(96)));label.SetTextSize(p.VECTOR2I(p.FromMM(.9),p.FromMM(.9)));label.SetLayer(p.Dwgs_User);b.Add(label)
p.SaveBoard(str(OUT/'mcu-clock.kicad_pcb'),b)
shutil.copyfile(BASE/'joint-xy-review.kicad_pro',OUT/'mcu-clock.kicad_pro')
shutil.copyfile(BASE/'fp-lib-table',OUT/'fp-lib-table')
(OUT/'layout.json').write_text(json.dumps(dict(placements=[dict(ref=r) for r in sorted(keep)],scope='Twelve-part isolated gallery; 242 full-board parts are intentionally absent here, not removed from the design',full_fit_proven=False),indent=2)+'\n')
print('Saved12partgallery; full-board baseline untouched')
