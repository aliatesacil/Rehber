#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned planar cuts of the air-component labels, not a product render."""
from pathlib import Path
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'mechanical/v11/acoustic-study'
r=json.loads((OUT/'space.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1040" viewBox="0 0 1280 1040">','<rect width="1280" height="1040" fill="#f6f9fb"/>','<g font-family="DejaVu Sans,sans-serif" fill="#203e51">']
def txt(x,y,v,size=18):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{v}</text>')
def rect(x,y,w,h,color):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
txt(35,42,'REHBER • Ses haznesi için bağlı boşluk incelemesi',27)
txt(35,76,'Kaba CAD + küçük hoparlör hacmi. Tam PCB ile eşleşmez; kapalı hazne tasarımı değildir.',18)
for ci,c in enumerate((250,500)):
 data=np.load(OUT/f'cells-{c}.npz');axes=[data[k]/1000 for k in ('x','y','z')];labels=data['labels'];port=int(data['port_label'])
 result=next(v for v in r['cases'] if v['clearance_each_side_mm']==c/1000)
 ox=55+ci*620;scale=8.6
 txt(ox,117,f'Her sınırda {c/1000:.2f} mm pay',21)
 for row,z in enumerate((5.0,8.0)):
  oy=160+row*382;txt(ox,oy-12,f'z = {z:.1f} mm yatay kesit',17)
  rect(ox,oy,47*scale,41*scale,'#c3cdd4')
  zi=int(np.searchsorted(axes[2],z,side='right')-1)
  if 0<=zi<labels.shape[2]:
   for i in range(labels.shape[0]):
    for j in range(labels.shape[1]):
     label=int(labels[i,j,zi])
     if label<0:continue
     rect(ox+axes[0][i]*scale,oy+axes[1][j]*scale,(axes[0][i+1]-axes[0][i])*scale,(axes[1][j+1]-axes[1][j])*scale,'#2199b5' if label==port else '#deb451')
  s.append(f'<rect x="{ox}" y="{oy}" width="{47*scale}" height="{41*scale}" fill="none" stroke="#203e51" stroke-width="1.5"/>')
  if row==0:
   s.append(f'<circle cx="{ox+19*scale}" cy="{oy+34*scale}" r="5" fill="#fff" stroke="#133c54" stroke-width="2"/>')
 txt(ox,918,f'Yan noktaya bağlı hacim: {result["lateral_probe_component_cm3"]:.3f} cm³',18)
txt(35,954,'Mavi: yan noktaya bağlı hava. Sarı: ayrı boşluk. Gri: engel veya dış sınır.',17)
txt(35,982,'Beyaz nokta gerçek hoparlör arka menfezi değildir; ona bağlantı henüz tanımlanmadı.',17)
txt(35,1010,'Köşe yuvarlatmaları, eksik elektronikler, conta/tutucu ve gerçek duvar geometrisi dahil değil.',17)
s.append('</g></svg>');(OUT/'sections.svg').write_text('\n'.join(s))
print(OUT/'sections.svg')
