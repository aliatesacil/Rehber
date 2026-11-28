#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scaled native pad/courtyard comparison, not a fabricated device rendering."""
from pathlib import Path
import hashlib,json,html
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/resistor-array-candidate'
board=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));fs={f.GetReference():f for f in board.GetFootprints()}
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="740" viewBox="0 0 1280 740">',
 '<rect width="1280" height="740" fill="#f4f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#152c3d">']
def text(x,y,s,size=20,color='#152c3d'):
 out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
text(45,52,'Sekiz direnç → iki bağımsız direnç dizisi',30)
text(45,88,'47 × 41 × 9,85 mm hedefindeki PCB için paket karşılaştırması',21)
text(45,124,'Aşağıda tek dörtlü grup gösterilir. İki görünüşün ölçeği aynıdır.',18)
for x in [35,660]:out.append(f'<rect x="{x}" y="160" width="580" height="445" rx="14" fill="white" stroke="#cedae3"/>')
text(60,197,'Önce: 4 × ayrı 100 kΩ',24);text(685,197,'Aday: 1 × EXB18V104JX',24)
SCALE=145
def footprint(ref,cx,cy,rename):
 f=fs[ref].Duplicate();board.Add(f)
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));origin=f.GetPosition()
 c=next(s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd)
 x=p.ToMM(c.GetLeft()-origin.x);y=p.ToMM(c.GetTop()-origin.y);w=p.ToMM(c.GetWidth());h=p.ToMM(c.GetHeight())
 out.append(f'<rect x="{cx+(x-.002)*SCALE}" y="{cy+(y-.002)*SCALE}" width="{(w+.004)*SCALE}" height="{(h+.004)*SCALE}" fill="#edf5fb" stroke="#3279a5" stroke-dasharray="5,4"/>')
 for q in f.Pads():
  pos=q.GetPosition()-origin;size=q.GetSize();x=p.ToMM(pos.x-size.x/2);y=p.ToMM(pos.y-size.y/2)
  out.append(f'<rect x="{cx+x*SCALE}" y="{cy+y*SCALE}" width="{p.ToMM(size.x)*SCALE}" height="{p.ToMM(size.y)*SCALE}" fill="#c96242"/>')
  out.append(f'<text x="{cx+p.ToMM(pos.x)*SCALE}" y="{cy+p.ToMM(pos.y)*SCALE+5}" text-anchor="middle" font-size="14" fill="white">{q.GetNumber()}</text>')
 text(cx-45,cy-h*SCALE/2-13,rename,15)
 board.DeleteNative(f)
for cx,cy,label in [(190,310,'R102'),(450,310,'R103'),(190,490,'R104'),(450,490,'R105')]:footprint('R107',cx,cy,label)
footprint('RN101',948,395,'RN101')
text(710,535,'1–8, 2–7, 3–6, 4–5: ayrı dirençler',18)
text(60,580,'4 × 1,404 × 0,904 = 5,076864 mm²',18)
text(685,580,'2,004 × 1,404 = 2,813616 mm²',18)
text(45,643,'İki grupta toplam rezerv azalması: 4,526496 mm²',24)
text(45,678,'Mavi: yerleşim rezervi • Bakır pedler gerçek KiCad dosyasından okunur.',18)
text(45,711,'Tam kart henüz yerleşmedi ve yollar çizilmedi; ağırlık ve pil süresi doğrulanmadı.',18,'#8d392b')
out.append('</g></svg>');(O/'preview/comparison.svg').write_text('\n'.join(out)+'\n')
files=[Path(__file__),O/'rehber-pico1.kicad_pcb',O/'manifest.json',O/'preview/comparison.svg']
(O/'preview/source.json').write_text(json.dumps(dict(scale_px_per_mm=SCALE,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}),indent=2)+'\n')
