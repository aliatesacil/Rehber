#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native SVG necessary-screen drawing. Not a PCB placement preview."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/raised-board'
r=json.loads((out/'screen.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850">','<rect width="1200" height="850" fill="#f7f9fc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#203040">']
def txt(x,y,v,n=16):s.append(f'<text x="{x}" y="{y}" font-size="{n}">{v}</text>')
def box(x,y,w,h,c,stroke='#456'):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="{stroke}"/>')
txt(28,38,'İnce pil + yükseltilmiş PCB: gerekli koşullar',26)
txt(28,69,'47 × 41 × 9,85 mm • İki kutu karşılaştırmasıdır; tam devre veya montaj yerleşimi değildir.',17)
for i,(name,w,l,caption) in enumerate([('PD402035H20',21,36,'180 mAh / 3,6 A katalog'),('Liter-4125035',26,36,'250 mAh / 5,0 A katalog'),('Liter-4124042',25,43,'320 mAh / 6,4 A katalog')]):
 x=30+i*390;y=145;scale=6
 txt(x,110,name,20);txt(x,134,caption,15)
 box(x,y,45*scale,39*scale,'#fff')
 box(x,y,w*scale,l*scale,'#f2cd79')
 # Explicit adjacent orientation witness / attempted orientation. This does not hide overflow.
 box(x+(w+.2)*scale,y,22.0*scale,23.9*scale,'#bdcde5')
 txt(x+8,y+25,'Pil zarfı',14);txt(x+8,y+47,f'{w} × {l} mm',14)
 txt(x,430,['Kasa dikdörtgeninde iki kutu geçer.','Montaj kutusu sağ sınırı aşar.','Pil uzunluğu iç sınırı aşar.'][i],15)
 txt(x,455,['43 × 37 PCB kutusunda geçmez.','Yalnız gövde kontrolü geçer.','Tüm 90° seçenekleri elenir.'][i],15)
txt(30,490,'Sarı: nominal hücreye her XY ekseninde toplam +1 mm varsayım. Mavi: azami LTE gövdesi + 3 mm boşluk.',15)
txt(30,515,'Beyaz: iyimser 45 × 39 mm iç dikdörtgen; köşeler, kamera, hoparlör ve bağlantılar dahil değil.',15)
# Z diagram: maximum pack4.75 and top1.9 exactly fill assumed stack; a planning bound.
x=30;bottom=788;sc=23
layers=[(0,1,'Taban 1,00','#aab8c3'),(1,.2,'','#fff'),(1.2,4.75,'Pil paketi en fazla 4,75','#f2cd79'),(5.95,.2,'','#fff'),(6.15,.6,'PCB 0,60','#85bba5'),(6.75,1.9,'Üst parça 1,90','#bdcde5'),(8.65,.2,'','#fff'),(8.85,1,'Kapak 1,00','#aab8c3')]
for z,h,label,color in layers:
 yy=bottom-(z+h)*sc;box(x,yy,360,h*sc,color)
 if label:txt(x+8,yy+h*sc/2+5,label,14)
txt(430,565,'1,90 mm üst parça korunursa:',20)
txt(430,595,'PCB altı ≤ 6,15 mm; tam pil paketi ≤ 4,75 mm.',18)
txt(430,627,'4,10 mm nominal hücre için kalan toplam pay: 0,65 mm.',17)
txt(430,661,'LTE üst yüzde (2,75 mm tahsis) olursa paket sınırı: 3,90 mm.',17)
txt(430,695,'Nominal hücre kalınlığı paket / şişme / yalıtım garantisi değildir.',16)
txt(430,730,'180 / 250 / 320 mAh nominal enerji farkı: −%35 / −%10 / +%15.',16)
txt(430,760,'Enerji oranı pil süresi tahmini değildir. Aktif pil ve PCB değişmedi.',16)
txt(30,825,'Tüm boşluklar tasarım varsayımıdır. Kamera kesiti, RF, ısı, kablolar ve mekanik destek çözülmedi.',16)
s.append('</g></svg>');(out/'comparison.svg').write_text('\n'.join(s))
