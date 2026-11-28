#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Show unchanged LDO/input pads and candidate output pads from saved KiCad files."""
from pathlib import Path
import json,html
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/camera-ldo-caps'
old=p.LoadBoard(str(root/'hardware/v10/research/modem-tolerance/joint-placement/joint-xy-review.kicad_pcb'))
new=p.LoadBoard(str(out/'joint-placement/joint-xy-review.kicad_pcb'))
bs=[{f.GetReference():f for f in b.GetFootprints()} for b in [old,new]]
report=json.loads((out/'check.json').read_text())
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="940" viewBox="0 0 1120 940">',
 '<rect width="1120" height="940" fill="#f5f8fa"/><g font-family="DejaVu Sans,sans-serif" fill="#203648">',
 '<text x="32" y="40" font-size="25">Kamera çıkış kondansatörleri: koşullu 0402 adayı</text>',
 '<text x="32" y="72" font-size="16">TDK C1005X5R1C225K050BC • 2,2 µF / 16 V • elektriksel üretim onayı yok</text>',
 '<text x="230" y="110" font-size="20">Önceki 0603</text><text x="770" y="110" font-size="20">0402 incelemesi</text>']
for i,row in enumerate(report['applications']):
 top=130+i*240
 refs=[row['regulator'],f'C{701+i*3}',row['ref']]
 for j,fps in enumerate(bs):
  x0=25+j*550
  svg.append(f'<rect x="{x0}" y="{top}" width="520" height="220" rx="12" fill="white" stroke="#d4dee5"/>')
  allpads=[q for r in refs for q in bs[0][r].Pads()]
  xs=[p.ToMM(q.GetPosition().x) for q in allpads];ys=[p.ToMM(q.GetPosition().y) for q in allpads]
  cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2;scale=30
  xy=lambda x,y:(x0+170+(x-cx)*scale,top+116+(y-cy)*scale)
  for ref in refs:
   f=fps[ref];color='#345d84' if ref.startswith('U') else ('#c56e29' if ref==row['ref'] else '#308373')
   layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
   boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
   left=min(z.GetLeft() for z in boxes);right=max(z.GetRight() for z in boxes);upper=min(z.GetTop() for z in boxes);lower=max(z.GetBottom() for z in boxes)
   x,y=xy(p.ToMM(left),p.ToMM(upper))
   svg.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{p.ToMM(right-left)*scale:.3f}" height="{p.ToMM(lower-upper)*scale:.3f}" fill="none" stroke="{color}" stroke-dasharray="4 3"/>')
   for q in f.Pads():
    z=q.GetBoundingBox();x,y=xy(p.ToMM(z.GetLeft()),p.ToMM(z.GetTop()))
    svg.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{p.ToMM(z.GetWidth())*scale:.3f}" height="{p.ToMM(z.GetHeight())*scale:.3f}" fill="{color}"/>')
  svg.append(f'<text x="{x0+300}" y="{top+53}" font-size="18">{refs[0]} · {row["nominal_rail_V"]} V</text>')
  svg.append(f'<text x="{x0+300}" y="{top+88}" font-size="16" fill="#308373">{refs[1]} giriş: korunur</text>')
  svg.append(f'<text x="{x0+300}" y="{top+121}" font-size="16" fill="#c56e29">{refs[2]} çıkış</text>')
  svg.append(f'<text x="{x0+300}" y="{top+155}" font-size="15">Besleme padine</text><text x="{x0+300}" y="{top+176}" font-size="15">uzaklık: 1,271 mm</text>')
svg+=['<text x="32" y="875" font-size="18">Koşullu montaj kutusu farkı: 7,8603 mm² • Parça sayısı: hâlâ 226 içeride / 28 dışarıda</text>',
 '<text x="32" y="905" font-size="15">Gerçek KiCad konumlarından çizildi; pad çevre dikdörtgenleri gösterilir. Yol, ESR ve tam sığma doğrulanmadı.</text>',
 '</g></svg>']
(out/'comparison.svg').write_text('\n'.join(svg))
print(out/'comparison.svg')
