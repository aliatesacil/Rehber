#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw native copper-pad boxes and courtyards for this isolated review."""
from pathlib import Path
import html,json
import pcbnew as p
import cairosvg

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/nrf9151-compact-io'
b=p.LoadBoard(str(OUT/'compact-io-review.kicad_pcb'))
r=json.loads((OUT/'review.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="480" viewBox="0 0 1080 480">',
 '<rect width="1080" height="480" fill="#101923"/>',
 '<g font-family="DejaVu Sans,sans-serif" fill="#e8eef5">',
 '<text x="40" y="42" font-size="23">47 × 41 × 9,85 mm hedefi — kontrol entegresi incelemesi</text>',
 '<text x="40" y="73" font-size="15">KiCad bakır pad kutuları; iki ayrı karşılaştırma devresi. Ana PCB değiştirilmedi.</text>']
for ref,cx,title,body in [('U102',280,'TCA9539RTWR — mevcut',4),('U101',800,'PCAL6416AEX1Z — aday',2)]:
 f=next(f for f in b.GetFootprints() if f.GetReference()==ref); pos=f.GetPosition(); cy=255; scale=55
 s.append(f'<text x="{cx}" y="103" text-anchor="middle" font-size="19">{title}</text>')
 s.append(f'<rect x="{cx-body*scale/2}" y="{cy-body*scale/2}" width="{body*scale}" height="{body*scale}" fill="#203747"/>')
 for g in f.GraphicalItems():
  if g.GetLayer()!=p.F_CrtYd:continue
  box=g.GetBoundingBox();x=cx+(box.GetLeft()-pos.x)/1e6*scale;y=cy+(box.GetTop()-pos.y)/1e6*scale
  s.append(f'<rect x="{x}" y="{y}" width="{box.GetWidth()/1e6*scale}" height="{box.GetHeight()/1e6*scale}" fill="none" stroke="#58c8cd" stroke-dasharray="5 4"/>')
 for a in f.Pads():
  if not a.GetNumber():continue
  box=a.GetBoundingBox();x=cx+(box.GetLeft()-pos.x)/1e6*scale;y=cy+(box.GetTop()-pos.y)/1e6*scale
  s.append(f'<rect x="{x}" y="{y}" width="{box.GetWidth()/1e6*scale}" height="{box.GetHeight()/1e6*scale}" fill="#e5ad57"/>')
  s.append(f'<text x="{cx+(a.GetPosition().x-pos.x)/1e6*scale}" y="{cy+(a.GetPosition().y-pos.y)/1e6*scale+2.5}" text-anchor="middle" font-size="7" fill="#172330">{html.escape(a.GetNumber())}</text>')
 dims=r['original_courtyard_bounds_mm' if ref=='U102' else 'candidate_courtyard_bounds_mm']
 s.append(f'<text x="{cx}" y="413" text-anchor="middle" font-size="15">Montaj sınırı: {dims[0]:.3f} × {dims[1]:.3f} mm</text>')
s.extend([f'<text x="40" y="450" font-size="15">Yaklaşık {r["courtyard_bbox_area_saved_mm2"]:.1f} mm² kutu alanı farkı; via, yollar ve bypass alanı bu hesaba dahil değil.</text>',
 '</g></svg>'])
(OUT/'preview.svg').write_text('\n'.join(s)+'\n')
cairosvg.svg2png(url=str(OUT/'preview.svg'),write_to=str(OUT/'preview.png'))
print('Native comparison preview written.')
