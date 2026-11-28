#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native KiCad pad/courtyard close-up, both faces projected from above."""
from pathlib import Path
from review_folder import select_review_folder
import json,html
import pcbnew as p
root=Path(__file__).resolve().parents[2]
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
if args.compact_charger:args.power_groups=True
folder=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing')
folder=select_review_folder(root,folder,args.review_folder)
b=p.LoadBoard(str(folder/'joint-placement/joint-xy-review.kicad_pcb'))
fs={f.GetReference():f for f in b.GetFootprints()}
report=json.loads((folder/'lte-bypass-check.json').read_text())
scale=51
def xy(x,y): return (65+(x-23)*scale,140+(y-8.5)*scale)
def rect(bounds,fill,stroke,extra=''):
 x,y,x2,y2=bounds;xx,yy=xy(x,y)
 return f'<rect x="{xx:.3f}" y="{yy:.3f}" width="{(x2-x)*scale:.3f}" height="{(y2-y)*scale:.3f}" fill="{fill}" stroke="{stroke}" {extra}/>'
def bounds(box):return [p.ToMM(v)-100 for v in (box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom())]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="690" viewBox="0 0 1120 690">',
 '<rect width="1120" height="690" fill="#f8fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#17374b">',
 '<text x="32" y="42" font-size="25">LTE beslemesi • Gerçek pedlerle yakınlık kontrolü</text>',
 '<text x="32" y="77" font-size="16">47 × 41 × 9,85 mm çalışması • İki yüzün üstten izdüşümü; yollar çizilmedi.</text>']
refs=['C15','C16','C17','C601','C602','C603']
for ref in refs:
 f=fs[ref]
 for g in f.GraphicalItems():
  if g.GetLayer()==p.B_CrtYd:svg.append(rect(bounds(g.GetBoundingBox()),'#e1eedb','#68845d'))
 for q in f.Pads():svg.append(rect(bounds(q.GetBoundingBox()),'#e49b39' if q.GetNetname()=='LTE_3V8' else '#688a9c','#455b6a'))
 x,y=xy(p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100)
 svg.append(f'<text x="{x:.3f}" y="{y+4:.3f}" text-anchor="middle" font-size="11">{ref}</text>')
for q in fs['U601'].Pads():
 x,y=p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100
 if not (23<=x<=30 and 8.5<=y<=16.5):continue
 svg.append(rect(bounds(q.GetBoundingBox()),'none','#a13765','stroke-width="2" stroke-dasharray="4 2"'))
 xx,yy=xy(x,y);svg.append(f'<text x="{xx:.3f}" y="{yy-8:.3f}" font-size="10" fill="#a13765">{html.escape(q.GetNumber())}</text>')
for c in report['checks']:
 q=next(q for q in fs['U601'].Pads() if q.GetNumber()==c['nearest_VBAT_pin'])
 x,y=xy(*c['positive_pad_XY_mm']);xx,yy=xy(p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100)
 svg.append(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="#bc7221" stroke-width="1" stroke-dasharray="3 3"/>')
svg.append('<text x="520" y="143" font-size="20">VBAT pedine XY mesafesi</text>')
for i,c in enumerate(report['checks']):
 svg.append(f'<text x="520" y="{182+i*35}" font-size="17">{c["ref"]} → pin {c["nearest_VBAT_pin"]}: {c["pad_XY_distance_mm"]:.3f} mm (hedef ≤ {c["design_limit_mm"]:.1f})</text>')
for i,t in enumerate(['Yeşil kutular: alt yüzdeki kondansatör alanları.', 'Turuncu: LTE_3V8; mavi: GND pedleri.', 'Mor kesik çizgiler: üst yüzdeki modem pedleri.', 'İnce kesik çizgiler bağlantı yolu değildir.']):
 svg.append(f'<text x="520" y="{433+i*29}" font-size="15">{t}</text>')
for y,t in [(592,'Via, toprak dönüşü ve 2 A akım yolu henüz çözülmedi; yakınlık elektriksel yeterlilik kanıtı değildir.'),(625,'47 µF değerleri nominaldir; gerilim altındaki etkin kapasite ve yük geçişleri doğrulanmadı.'),(658,'İşlemci konumu değişti. Kasa içindeki eski işlemci hacmi yeni yerleşimle güncellenmeli.')]:
 svg.append(f'<text x="32" y="{y}" font-size="16">{t}</text>')
svg.append('</g></svg>');(folder/('lte-closeup.svg' if args.power_groups else 'closeup.svg')).write_text('\n'.join(svg))
print(folder/('lte-closeup.svg' if args.power_groups else 'closeup.svg'))
