#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native footprint courts/pad centres for crystal and GNSS proximity review."""
from pathlib import Path
import argparse,html,json
import pcbnew as p
from review_folder import select_review_folder

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/clock-gnss-placement'
ap=argparse.ArgumentParser();ap.add_argument('--gallery',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
OUT=select_review_folder(ROOT,OUT,args.review_folder)
b=p.LoadBoard(str(OUT/('gallery/clock-gnss.kicad_pcb' if args.gallery else 'joint-placement/joint-xy-review.kicad_pcb')))
if args.gallery:OUT=OUT/'gallery'
fps={f.GetReference():f for f in b.GetFootprints()}
d=json.loads((OUT/'functional-check.json').read_text())
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="900" viewBox="0 0 1500 900">',
     '<rect width="1500" height="900" fill="#101c29"/>',
     '<g font-family="sans-serif" fill="#eef5ff">',
     '<text x="40" y="48" font-size="27">Kristal ve GNSS: sekiz parçalık yerleşim incelemesi</text>',
     '<text x="40" y="79" font-size="16">Alt yüz; üstten koordinat görünüşü. Kesikli çizgiler mesafe ölçüsüdür, bakır yol değildir.</text>']
for col,(title,refs,pairs) in enumerate([
    ('ESP32 saat devresi',['U201','Y201','L202','C212','C213'],d['native_pairs'][:5]),
    ('GNSS besleme uçları',['U301','C302','C303'],d['native_pairs'][5:7])]):
    courts={}
    for ref in refs:
        f=fps[ref];layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
        bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
        courts[ref]=[p.ToMM(v) for v in (min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs))]
    x0=min(c[0] for c in courts.values());y0=min(c[1] for c in courts.values())
    x1=max(c[2] for c in courts.values());y1=max(c[3] for c in courts.values())
    scale=min(590/(x1-x0),485/(y1-y0));ox=45+col*750;oy=155
    xy=lambda x,y:(ox+(x-x0)*scale,oy+(y-y0)*scale)
    svg.append(f'<text x="{ox}" y="127" font-size="23">{title}</text>')
    for ref,c in courts.items():
        x,y=xy(c[0],c[1]);w=(c[2]-c[0])*scale;h=(c[3]-c[1])*scale
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#203b4f" stroke="#7ebbd5" stroke-width="2"/>')
        svg.append(f'<text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" font-size="16">{ref}</text>')
        for pad in fps[ref].Pads():
            px,py=xy(p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y))
            svg.append(f'<circle cx="{px}" cy="{py}" r="2" fill="#94a3ad"/>')
    colors=['#ffbb55','#62e0ad','#ef91cb','#9bafff','#e5e579']
    for i,r in enumerate(pairs):
        points=[]
        for name in (r['from'],r['to']):
            ref,pin=name.split(':');pad=next(q for q in fps[ref].Pads() if q.GetNumber()==pin)
            points.append(xy(p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)))
        (a,z),(c,e)=points;color=colors[i]
        svg.append(f'<path d="M {a} {z} L {c} {e}" fill="none" stroke="{color}" stroke-width="3" stroke-dasharray="6 4"/>')
        for x,y in points:svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
        label=f"{r['from']} - {r['to']}: L1 {r['actual_L1_mm']:.3f} mm / sınır {r['max_L1_um']/1000:g}"
        svg.append(f'<text x="{ox}" y="{680+i*27}" font-size="16" fill="{color}">{html.escape(label)}</text>')
gap=d['native_gaps'][0]['actual_courtyard_separation_mm']
svg.append(f'<text x="40" y="855" font-size="17">MCU–kristal montaj sınırı açıklığı: {gap:.3f} mm. Toprak dönüşü, yollar, manyetik yalıtım ve fiziksel test açık.</text>')
svg.append('</g></svg>')
(OUT/'functional-preview.svg').write_text('\n'.join(svg))
print(OUT/'functional-preview.svg')
