#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scaled engineering comparison; no assertion of complete wristband fit."""
from pathlib import Path
import json,html,re
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/molex-camera-candidate'
read=lambda f:json.loads(f.read_text())
p=read(O/'problem.json');j=read(O/'reports/search-core.json');all_search=read(O/'reports/search-all.json')
entries={e['ref']:e for e in p['entries']};poses={a['ref']:a for a in j['solution']}
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1540" height="1050" viewBox="0 0 1540 1050">',
 '<rect width="1540" height="1050" fill="#f5f8fa"/><g font-family="DejaVu Sans,sans-serif" fill="#18354a">']
def text(x,y,t,size=22,color='#18354a'):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
def rect(x,y,w,h,fill,stroke='#526d7c',dash=False):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"'+(' stroke-dasharray="5 3"' if dash else '')+'/>')
x0,y0,s=40,178,12
def model_rect(box,fill,dash=False):
    a,b,c,d=box;rect(x0+a/1000*s,y0+b/1000*s,(c-a)/1000*s,(d-b)/1000*s,fill,dash=dash)
text(35,49,'Daha küçük kamera soketi: KiCad inceleme adayı',31)
text(35,88,'Gövde hedefi 47 × 41 × 9,85 mm • Tek geniş asimetrik kordon • Kordon ve toka dahil ≤60 g',22)
text(40,143,'Yedi parçanın geçerli alt küme yerleşimi',23)
parts.append(f'<rect x="{x0}" y="{y0}" width="{47*s}" height="{41*s}" rx="50" fill="#e2e8ec" stroke="#526d7c" stroke-width="2"/>')
model_rect([2000,2000,45000,39000],'#e4eee9')
for box in p['exclusions']:model_rect(box,'#efdfa8')
for q in p['fixed']:
    if q['side']=='F':model_rect(q['rect'],'#bedbea')
colors={'U901':'#eba995','U907':'#e4bc7a','J902':'#c2b0d7','J701':'#9dcebf','C904':'#a6cbbc','C925':'#a6cbbc','R919':'#a6cbbc'}
for ref,a in poses.items():
    o=entries[ref]['options'][a['option']]
    for m in o['members']+o['shadows']:
        if m['side']!='F':continue
        l,t,r,b=m['rect'];model_rect([a['x']+l,a['y']+t,a['x']+r,a['y']+b],colors[ref] if m in o['members'] else '#e0efe9',m not in o['members'])
for ref,a in poses.items():
    o=entries[ref]['options'][a['option']];m=o['members'][0];l,t,r,b=m['rect']
    cx=x0+(a['x']+(l+r)/2)/1000*s;cy=y0+(a['y']+(t+b)/2)/1000*s
    if ref in {'C904','C925','R919','J902','U907'}:
        lx,ly={'C904':(630,359),'C925':(630,416),'R919':(630,509),'J902':(630,477),'U907':(630,445)}[ref]
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{lx-6}" y2="{ly-5}" stroke="#526d7c"/>');text(lx,ly,ref,14)
    else:text(cx-25,cy+5,ref,15)
text(40,700,'Ön yüz • Sarı: pil / yasak alan • Mavi: sabit rezerv',16)
text(40,731,'231 parça bu tanı görünüşünde yoktur.',21,'#b44229')
text(40,761,'Kamera kablosunun bu sokete erişimi çözülmedi.',19,'#b44229')
text(755,144,'Soket rezervleri aynı ölçekte',23)
scale=19
rect(760,170,20.354*scale,8.754*scale,'#efe3df')
rect(760,170,20.354*scale,6.754*scale,'#ddbbb2')
text(760,366,'Önceki Amphenol: 20,354 × 8,754 mm',18)
rect(1190,170,14.554*scale,7.404*scale,'#e0efe9')
rect(1190,170,14.554*scale,4.904*scale,'#9dcebf')
text(1190,338,'Molex 5034802400',18)
text(1190,366,'14,554 × 7,404 mm',18)
text(755,412,'Rezerv kutusunda 70,42 mm² azalma',24)
text(755,445,'Kablo/aktüatör şeritleri dahil; gerçek alan ve sığma kanıtı değil.',17)
text(755,501,'Tam devre: 238 parça • ERC: 0 ihlal',25)
text(755,541,'771 benzersiz bağlı pin–ağ eşleşmesi kontrol edildi.',20)
text(755,581,'Eski yedi parçalık engel: yeni soketle çözüm bulundu.',20)
text(755,621,f'Tüm devre araması: {all_search["status"]} / 120 saniye',22,'#b44229')
text(755,659,'PCB yolları: 0 • Bağlantısız öğe: 499',20,'#b44229')
text(755,711,'Kamera eşleşmesi: henüz doğrulanmadı',24,'#b44229')
text(755,748,'FPC temas genişliği, tolerans, pin yönü ve tam kablo yolu açık.',18)
text(35,836,'Lehim alanları üretici çiziminden: 24 sinyal pedi + 2 elektriksel olarak boş mekanik tutucu.',22)
text(35,882,'Ayrı KiCad tanı kartı: 7 gerçek footprint, 158 numaralı bakır ped/ağ ve 5 pin yakınlığı kontrolü.',21)
text(35,930,'Tam gövde uyumu, ≤60 g, pil ömrü, antenler, Türkiye eSIM kabulü ve yeni yazılım entegrasyonu açık.',21)
text(35,992,'İnceleme çalışmasıdır; üretime hazır veya fiziksel olarak doğrulanmış bileklik değildir.',22,'#b44229')
parts.append('</g></svg>');raw='\n'.join(parts)
(O/'preview/overview.svg').write_text(raw)
cairosvg.svg2png(bytestring=raw.encode(),write_to=str(O/'preview/overview.png'))
# Readable crop of the native KiCad export; original whole-sheet SVG retained.
raw=(O/'preview/rehber-molex-camera-camera_connector.svg').read_text()
raw=re.sub(r'viewBox="[^"]*"','viewBox="25 64 90 46"',raw,count=1)
raw=raw.replace('width="419.9890mm"','width="1440"',1).replace('height="297.0022mm"','height="736"',1)
(O/'preview/camera-connector-detail.svg').write_text(raw)
cairosvg.svg2png(bytestring=raw.encode(),write_to=str(O/'preview/camera-connector-detail.png'))
print('Scaled candidate overview written.')
