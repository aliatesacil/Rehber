#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw native power pad shapes in normalized group views from saved KiCad."""
from pathlib import Path
import json,html
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups')
d=json.loads((folder/'cells.json').read_text())
b=p.LoadBoard(str(root/d['source_board']));fps={f.GetReference():f for f in b.GetFootprints()}
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="1100" viewBox="0 0 1220 1100">',
 '<rect width="1220" height="1100" fill="#f7fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#17374b">',
 '<text x="28" y="40" font-size="25">Dört güç devresi • Gerçek ayak izleriyle birlikte yerleşim</text>',
 '<text x="28" y="73" font-size="16">29 parça, 30 geometrik yakınlık koşulu. Gösterilenler normalize grup şablonlarıdır.</text>']
for i,cell in enumerate(d['cells']):
 ox=25+(i%2)*600;oy=100+(i//2)*455;scale=31
 v=cell['variants']['F:0'];parent=cell['ref']
 svg.append(f'<rect x="{ox}" y="{oy}" width="575" height="430" rx="10" fill="#fff" stroke="#c7d4db"/>')
 svg.append(f'<text x="{ox+17}" y="{oy+30}" font-size="20">{parent} · {html.escape(fps[parent].GetValue())}</text>')
 svg.append(f'<text x="{ox+17}" y="{oy+57}" font-size="14">Grup kutusu: {v["w"]/1000:.3f} × {v["h"]/1000:.3f} mm</text>')
 tx=ox+25;ty=oy+80
 def draw(box,fill,stroke,extra=''):
  x,y,x2,y2=box
  return f'<rect x="{tx+x*scale:.3f}" y="{ty+y*scale:.3f}" width="{(x2-x)*scale:.3f}" height="{(y2-y)*scale:.3f}" fill="{fill}" stroke="{stroke}" {extra}/>'
 for member in sorted(v['members'],key=lambda a:a['side']=='B'):
  f=fps[member['ref']].Duplicate();b.Add(f);side=member['side']
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(member['absolute_angle'],p.DEGREES_T))
  layer=p.B_CrtYd if side=='B' else p.F_CrtYd
  boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  x0=min(g.GetLeft() for g in boxes);y0=min(g.GetTop() for g in boxes)
  f.Move(p.VECTOR2I((member['rect'][0]+2)*1000-x0,(member['rect'][1]+2)*1000-y0))
  opposite=side=='B';outline=[n/1000 for n in member['rect']]
  svg.append(draw(outline,'none' if opposite else '#edf3e8','#a13765' if opposite else '#869b80','stroke-width="2" stroke-dasharray="5 3"' if opposite else ''))
  for q in f.Pads():
   if not q.GetNumber():continue
   bb=q.GetBoundingBox();bounds=[p.ToMM(n) for n in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]]
   svg.append(draw(bounds,'none' if opposite else ('#7693a0' if q.GetNetname()=='GND' else '#e5a649'),'#a13765' if opposite else '#52636e','stroke-width="1.5"' if opposite else ''))
  cx=(outline[0]+outline[2])/2;cy=(outline[1]+outline[3])/2
  svg.append(f'<text x="{tx+cx*scale:.3f}" y="{ty+cy*scale+4:.3f}" text-anchor="middle" font-size="10" fill="{"#a13765" if opposite else "#17374b"}">{member["ref"]}</text>')
  b.DeleteNative(f)
 svg.append(f'<text x="{ox+17}" y="{oy+407}" font-size="13">{"C1 mor: karşı yüzde; via ve dönüş yolları henüz çizilmedi." if parent=="U1" else "Ped/net yönleri korunur; çizilmiş bağlantı yolu değildir."}</text>')
for y,t in [(1036,'Kondansatör etkin değerleri, bobin akımı, ısı, tüm yükseklikler ve gerçek akım döngüleri henüz doğrulanmadı.'),(1068,'Şablon kutuları parça gövdelerinin veya bütün devrenin kasaya sığdığını tek başına kanıtlamaz.')]:
 svg.append(f'<text x="28" y="{y}" font-size="16">{t}</text>')
svg.append('</g></svg>');(folder/'power-cells.svg').write_text('\n'.join(svg));print(folder/'power-cells.svg')
