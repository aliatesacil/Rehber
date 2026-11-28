#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned contact drawing from manifest. Not a device render or fit approval."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/charge-contacts'
m=json.loads((out/'manifest.json').read_text());c=json.loads((out/'check.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820">','<rect width="1200" height="820" fill="#f5f8fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#18374a">']
def text(x,y,v,size=18):s.append(f'<text x="{x}" y="{y}" font-size="{size}">{v}</text>')
def rect(x,y,w,h,color):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="#34536a" stroke-width="1"/>')
def line(x,y,x2,y2,color='#34536a'):s.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="1.5" fill="none"/>')
text(36,42,'REHBER • Düz şarj temasları / ayrı inceleme',27)
text(36,75,'47 × 41 × 9,85 mm hedefi • Kasa içi yerleşim ve tutucu henüz çözülmedi.',19)
text(36,120,'Alt yüz pad görünüşü',22)
scale=52;cx=223;cy=250
rect(cx-3.5*scale,cy-2*scale,7*scale,4*scale,'#fff')
for x in (-1.6,1.6):
 s.append(f'<circle cx="{cx+x*scale}" cy="{cy}" r="{1.2*scale}" fill="none" stroke="#5280ae" stroke-width="2" stroke-dasharray="5 4"/>')
 s.append(f'<circle cx="{cx+x*scale}" cy="{cy}" r="{1.1*scale}" fill="#dbb352" stroke="#765c29" stroke-width="1.5"/>')
text(101,cy+6,'1 / 5 V',15);text(284,cy+6,'2 / GND',15)
text(43,388,'Ø2,2 mm pad • 3,2 mm merkez aralığı')
text(43,420,'Mavi kesik: Ø2,4 mm kasa açıklığı')
text(43,452,'Montaj kutusu 7 × 4 mm; pasta yok.')
text(43,498,'7 × 4 mm tüm montaj alanı değildir.',19)
text(43,530,'Üst tutucu, anahtarlama ve sızdırmazlık')
text(43,560,'için gereken alan bu kutuya dahil değil.')
# Enlarged section near the skin/case boundary; lower sleeve broken off explicitly.
text(650,120,'Tek temas kesiti • z, dış tabandan',22)
ox=805;zy=450;scale=66
yy=lambda z:zy-z*scale
rect(650,yy(3.2),470,.6*scale,'#81b599')
rect(ox-1.1*scale,yy(2.6),2.2*scale,4,'#dbb352')
# floor on both sides of the proposed hole
rect(650,yy(1),ox-1.2*scale-650,scale,'#bac8d0')
rect(ox+1.2*scale,yy(1),1120-ox-1.2*scale,scale,'#bac8d0')
mouth=c['nominal_sleeve_mouth_z_mm'];stemtop=2.6-1.5
rect(ox-.655*scale,yy(mouth),1.31*scale,yy(-1.6)-yy(mouth),'#a7aeb6')
rect(ox-.385*scale,yy(stemtop),.77*scale,yy(mouth)-yy(stemtop),'#e1bc5b')
s.append(f'<path d="M{ox} {yy(2.6)} L{ox-.75*scale} {yy(1.85)} L{ox-.75*scale} {yy(stemtop)} L{ox+.75*scale} {yy(stemtop)} L{ox+.75*scale} {yy(1.85)} Z" fill="#e1bc5b" stroke="#765c29"/>')
line(ox-55,yy(-1.3),ox+55,yy(-1.6),'#f5f8fa')
text(922,yy(2.85)+5,'PCB 0,6 mm',16)
text(922,yy(.5)+5,'Kasa tabanı 1 mm',16)
line(ox+45,yy(mouth),905,yy(mouth)+37);text(910,yy(mouth)+43,'Kovan ağzı z=0,253',15)
text(650,166,'↑ PCB üstünden kuvvet alan tutucu gerekir',16)
text(670,590,'Kovan devamı dış yuvada: 17,4 mm',17)
text(670,620,'Kesitte kovanın alt bölümü kısaltılmıştır.',16)
text(36,677,'Nominal çift kuvvet 1,76 N • Metal yüzey/kaplama ve yük taşıma deneyi gerekiyor.',19)
text(36,711,'Dış deney düzeneği adayı: Harwin P19-2221 + S19-501. Son ürün bağlantısı onaylanmadı.',18)
text(36,750,'Bu kesit bir öneridir; mevcut kasa deliksizdir. Aktif elektrik PCB’si değiştirilmedi.',18)
text(36,783,'KiCad kuponu yalnız iki elektrik temasını içerir; bileklik veya şarj devresi değildir.',17)
s.append('</g></svg>');(out/'section.svg').write_text('\n'.join(s));print(out/'section.svg')
