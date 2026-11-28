#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual KiCad copper polygons for four camera bypass groups; no mock routes."""
import argparse,html,json,math
from pathlib import Path
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('--power-control',action='store_true');ap.add_argument('--modem-tolerance',action='store_true');ap.add_argument('--ldo-caps',action='store_true');args=ap.parse_args()
if args.ldo_caps:args.modem_tolerance=True
if args.modem_tolerance:args.power_control=True
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/camera-ldo-packing' if args.ldo_caps else 'hardware/v10/research/modem-tolerance' if args.modem_tolerance else ('hardware/v10/research/camera-power-groups' if args.power_control else 'hardware/v10/research/camera-bypass'));d=json.loads((out/'joint-placement/joint-xy.json').read_text());rows={v['ref']:v for v in d['placements']}
b=p.LoadBoard(str(out/'joint-placement/joint-xy-review.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="820" viewBox="0 0 1120 820">','<rect width="1120" height="820" fill="#f7fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#213d4c">','<text x="30" y="40" font-size="25">Kamera seviye çeviricileri ve yakın bypass kondansatörleri</text>','<text x="30" y="73" font-size="17">Gerçek KiCad bakır poligonları • Üstten izdüşüm • Dört grup birlikte taşınır</text>']
configs=[(f'U{704+i}',[f'C{710+2*i}',f'C{711+2*i}'],['1','11']) for i in range(4)]
if args.power_control:
 configs += [(f'U{701+i}',[f'C{701+3*i}',f'C{702+3*i}'],['4','1']) for i in range(3)]+[('U708',['C718','C719'],['3','7'])]
for index,(u,caps,pins) in enumerate(configs):
 refs=[u]+caps;ox=30+(index%2)*550;oy=100+(index//2)*305
 s.append(f'<rect x="{ox}" y="{oy}" width="520" height="285" rx="10" fill="#fff" stroke="#b8c6cf"/>')
 s.append(f'<text x="{ox+15}" y="{oy+26}" font-size="18">{u} + {caps[0]} / {caps[1]} — {"üst" if rows[u]["side"]=="F" else "alt"} yüz</text>')
 rects=[rows[r]['rect_mm'] for r in refs];xmin=min(a[0] for a in rects);ymin=min(a[1] for a in rects);xmax=max(a[2] for a in rects);ymax=max(a[3] for a in rects)
 scale=min(365/(xmax-xmin),200/(ymax-ymin),65);dx=ox+260-(xmax-xmin)*scale/2;dy=oy+47
 def xy(x,y):return dx+(x-xmin)*scale,dy+(y-ymin)*scale
 for ref in refs:
  x,y,x2,y2=rows[ref]['rect_mm'];sx,sy=xy(x,y)
  s.append(f'<rect x="{sx}" y="{sy}" width="{(x2-x)*scale}" height="{(y2-y)*scale}" fill="#edf4f5" stroke="#90a6b0" stroke-dasharray="3 3"/>')
  for pad in fps[ref].Pads():
   if not pad.GetNumber():continue
   net=pad.GetNetname();color={'MCU_3V3':'#bf6b35','CAM_DOVDD':'#247db1','CAM_AVDD':'#3d9368','CAM_DVDD':'#9260a4','GND':'#434e5a'}.get(net,'#b6bdc5')
   poly=pad.GetEffectivePolygon(fps[ref].GetLayer())
   for i in range(poly.OutlineCount()):
    outline=poly.COutline(i);pts=[]
    for j in range(outline.PointCount()):
     q=outline.CPoint(j);px,py=xy(p.ToMM(q.x)-100,p.ToMM(q.y)-100);pts.append(f'{px:.3f},{py:.3f}')
    s.append(f'<polygon points="{" ".join(pts)}" fill="{color}"/>')
  sx,sy=xy((x+x2)/2,(y+y2)/2)
  s.append(f'<text x="{sx}" y="{sy+4}" text-anchor="middle" font-size="11" fill="#143242">{ref}</text>')
 distances=[]
 for cap,pin in zip(caps,pins):
  up=next(q for q in fps[u].Pads() if q.GetNumber()==pin);cp=next(q for q in fps[cap].Pads() if q.GetNumber()=='1')
  distances.append(math.hypot(p.ToMM(up.GetPosition().x-cp.GetPosition().x),p.ToMM(up.GetPosition().y-cp.GetPosition().y)))
  x,y=xy(p.ToMM(up.GetPosition().x)-100,p.ToMM(up.GetPosition().y)-100);x2,y2=xy(p.ToMM(cp.GetPosition().x)-100,p.ToMM(cp.GetPosition().y)-100)
  s.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="#8f3668" stroke-width="1.8" stroke-dasharray="4 3"/>')
 s.append(f'<text x="{ox+15}" y="{oy+269}" font-size="15">Besleme padleri arası: {distances[0]:.3f} mm / {distances[1]:.3f} mm</text>')
s+=['<text x="30" y="744" font-size="16">Mavi: 1,8 V • Turuncu: 3,3 V • Koyu: GND • Kesik çizgi: ölçüm, bakır yol değildir.</text>','<text x="30" y="775" font-size="16">Toprak dönüşü, hat empedansı, diğer bypass elemanları ve tam yerleşim henüz doğrulanmadı.</text>','</g></svg>']
if args.power_control:
 s=[v.replace('height="820" viewBox="0 0 1120 820"','height="1430" viewBox="0 0 1120 1430"').replace('height="820" fill=','height="1430" fill=').replace('Kamera seviye çeviricileri ve yakın bypass kondansatörleri','Kamera beslemeleri: sekiz entegre ve 16 yakın kondansatör').replace('Dört grup birlikte taşınır','Sekiz grup; her grubun parçaları birlikte taşınır').replace('y="744"','y="1354"').replace('y="775"','y="1385"').replace('Mavi: 1,8 V • Turuncu: 3,3 V • Koyu: GND • Kesik çizgi: ölçüm, bakır yol değildir.','Mavi: 1,8 V • Turuncu: 3,3 V • Yeşil: 2,8 V • Mor: 1,3 V • Koyu: GND').replace('Toprak dönüşü, hat empedansı, diğer bypass elemanları ve tam yerleşim henüz doğrulanmadı.','Kesik çizgiler ölçüm, bakır yol değildir. Toprak/ısı yolları, FFC ve tam yerleşim henüz açık.') for v in s]
(out/'closeup.svg').write_text('\n'.join(s)+'\n');print(out/'closeup.svg')
