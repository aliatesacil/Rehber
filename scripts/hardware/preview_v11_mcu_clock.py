#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw native MCU supply pad positions and measured, unrouted distances."""
from pathlib import Path
import json,html,argparse
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/mcu-bypass-vdda2'
ap=argparse.ArgumentParser();ap.add_argument('--gallery',action='store_true');args=ap.parse_args()
bp=OUT/('gallery/mcu-clock.kicad_pcb' if args.gallery else 'joint-placement/joint-xy-review.kicad_pcb')
if args.gallery:OUT=OUT/'gallery'
b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()}
r=json.loads((OUT/'functional-check.json').read_text());pairs=[v for v in r['native_pairs'] if not v['from'].startswith('U301:')]
refs={'U201','C202','C203','C204','C205','C206','C207','C208','Y201','L202','C212','C213'};courts={}
for ref in sorted(refs):
 f=fps[ref];layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 courts[ref]=[p.ToMM(v) for v in (min(q.GetLeft() for q in bs),min(q.GetTop() for q in bs),max(q.GetRight() for q in bs),max(q.GetBottom() for q in bs))]
x0=min(c[0] for c in courts.values());y0=min(c[1] for c in courts.values());x1=max(c[2] for c in courts.values());y1=max(c[3] for c in courts.values());scale=min(750/(x1-x0),690/(y1-y0))
def xy(x,y):return 50+(x-x0)*scale,155+(y-y0)*scale
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1020" viewBox="0 0 1500 1020">','<rect width="1500" height="1020" fill="#101c29"/>','<g font-family="sans-serif" fill="#eef5ff">','<text x="40" y="48" font-size="27">ESP32 saat ve besleme: 12 parçalık KiCad incelemesi</text>','<text x="40" y="82" font-size="17">Saat ve besleme parçalarının yakın görünüşü. Kesikli çizgiler pad mesafesidir; bakır yol değildir.</text>']
for ref,c in courts.items():
 x,y=xy(*c[:2]);w=(c[2]-c[0])*scale;h=(c[3]-c[1])*scale
 svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#203b4f" stroke="#7ebbd5" stroke-width="2"/>')
 svg.append(f'<text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" font-size="17">{ref}</text>')
 for pad in fps[ref].Pads():
  px,py=xy(p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y));svg.append(f'<circle cx="{px}" cy="{py}" r="2" fill="#9aabb6"/>')
colors=['#ffbb55','#62e0ad','#ef91cb','#9bafff','#e5e579','#ff9f8c','#88deed','#c3a0ea','#d5e2eb','#a8dda0','#f4b9b2','#c5a7e8','#a5cde1','#f5dcaa']
for i,row in enumerate(pairs):
 points=[]
 for name in (row['from'],row['to']):
  ref,pin=name.split(':');pad=next(q for q in fps[ref].Pads() if q.GetNumber()==pin);points.append(xy(p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)))
 (a,b),(c,d)=points;color=colors[i]
 svg.append(f'<path d="M {a} {b} L {c} {d}" fill="none" stroke="{color}" stroke-width="2" stroke-dasharray="6 4"/>')
 for x,y in points:svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
 label=f"{row['from']} - {row['to']}: {row['actual_L1_mm']:.3f} / {row['max_L1_um']/1000:g} mm"
 svg.append(f'<text x="845" y="{190+47*i}" font-size="19" fill="{color}">{html.escape(label)}</text>')
svg.extend(['<text x="845" y="870" font-size="17">L1 = |Δx| + |Δy|; aynı yüz koşulu.</text>','<text x="845" y="900" font-size="17">Sayısal sınırlar proje varsayımıdır.</text>','<text x="40" y="980" font-size="18">Toprak dönüşü, etkin kapasite, RF, tüm yollar ve fiziksel çalışma henüz doğrulanmadı.</text>','</g></svg>'])
(OUT/'mcu-clock-preview.svg').write_text('\n'.join(svg));print(OUT/'mcu-clock-preview.svg')
