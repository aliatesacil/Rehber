#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Four native component galleries, explicitly not a full PCB or production board."""
from pathlib import Path
import json,shutil
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/power-groups-compact/gallery' if args.compact_charger else 'hardware/v10/research/power-groups/gallery');out.mkdir(exist_ok=True)
d=json.loads((out.parent/'cells.json').read_text());b=p.LoadBoard(str(root/d['source_board']))
refs={m['ref'] for c in d['cells'] for m in c['variants']['F:0']['members']}
for f in list(b.GetFootprints()):
 if f.GetReference() not in refs:b.DeleteNative(f)
for drawing in list(b.GetDrawings()):b.DeleteNative(drawing)
for track in list(b.GetTracks()):b.DeleteNative(track)
for zone in list(b.Zones()):b.DeleteNative(zone)
fps={f.GetReference():f for f in b.GetFootprints()};rows=[]
for i,c in enumerate(d['cells']):
 x0=100+(i%2)*20;y0=100+(i//2)*20;v=c['variants']['F:0']
 for m in v['members']:
  f=fps[m['ref']]
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T))
  layer=p.B_CrtYd if m['side']=='B' else p.F_CrtYd
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  x=min(g.GetLeft() for g in bs);y=min(g.GetTop() for g in bs)
  f.Move(p.VECTOR2I(p.FromMM(x0)+(m['rect'][0]+2)*1000-x,p.FromMM(y0)+(m['rect'][1]+2)*1000-y))
  rows.append(dict(ref=m['ref'],cell_parent=c['ref'],side=m['side']))
 label=p.PCB_TEXT(b);label.SetText(c['ref']+' POWER GROUP - UNROUTED');label.SetPosition(p.VECTOR2I(p.FromMM(x0+5),p.FromMM(y0-1.8)));label.SetTextSize(p.VECTOR2I(p.FromMM(.6),p.FromMM(.6)));label.SetLayer(p.Dwgs_User);b.Add(label)
label=p.PCB_TEXT(b);label.SetText('POWER GROUP GALLERY - 29 PARTS ONLY\nNOT A COMPLETE CIRCUIT / NOT A 47x41mm PCB\nC1 ON OPPOSITE FACE; NO ROUTES / NO MANUFACTURING APPROVAL');label.SetPosition(p.VECTOR2I(p.FromMM(119),p.FromMM(93)));label.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));label.SetLayer(p.Dwgs_User);b.Add(label)
p.SaveBoard(str(out/'power-groups-review.kicad_pcb'),b)
(out/'layout.json').write_text(json.dumps(dict(scope='Native gallery, not complete PCB',placements=rows,power_cells=d),indent=2)+'\n')
src=root/'hardware/v10/research/lte-bypass-packing/joint-placement'
shutil.copyfile(src/'fp-lib-table',out/'fp-lib-table');shutil.copyfile(src/'joint-xy-review.kicad_pro',out/'power-groups-review.kicad_pro')
print(out/'power-groups-review.kicad_pcb')
