#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scaled engineering preview of the native-checked33-part diagnostic."""
from pathlib import Path
import html,json
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-packing-extension'
read=lambda f:json.loads(f.read_text())
check=read(O/'reports/native-inline-check.json');r=read(O/'reports'/check['selected_search_report'])
p=r['problem'];poses={q['ref']:q for q in r['solution']};entries={q['ref']:q for q in p['entries']}
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="1010" viewBox="0 0 1420 1010">',
 '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 7L7 0" stroke="#91a9ad" stroke-width="1"/></pattern></defs>',
 '<rect width="1420" height="1010" fill="#f7f9fb"/><g font-family="DejaVu Sans,sans-serif" fill="#183447">']
def text(x,y,t,size=20,color='#183447'):
 parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
text(35,46,'Radyo ve programlama: 33 parçalık yerleşim',30)
text(35,84,'47 × 41 × 9,85 mm gövde hedefi • Kordon ve toka dahil ≤60 g hedefi',22)
text(35,119,'Bu ayrı tanı kartında 205 parça yoktur; tam devrenin sığdığı anlamına gelmez.',21,'#ad402b')
s=12;y0=184
for side,x0,title in [('F',35,'Ön yüz'),('B',745,'Arka yüz — üstten izdüşüm')]:
 text(x0,161,title,22)
 def box(rect,fill,stroke='#8396a2',dash=False):
  a,b,c,d=rect
  parts.append(f'<rect x="{x0+a*s/1000}" y="{y0+b*s/1000}" width="{(c-a)*s/1000}" height="{(d-b)*s/1000}" fill="{fill}" stroke="{stroke}"'+(' stroke-dasharray="4 3"' if dash else '')+'/>')
 parts.append(f'<rect x="{x0}" y="{y0}" width="{47*s}" height="{41*s}" rx="48" fill="#e4e9ed" stroke="#506a7d"/>')
 box([2000,2000,45000,39000],'#fff')
 for q in p['exclusions']:box(q,'#f0e0ad')
 for q in p['fixed']:
  if q['side']==side:box(q['rect'],'#c9dbe8')
 for ref,pose in poses.items():
  o=entries[ref]['options'][pose['option']]
  for m in o['members']+o['shadows']:
   if m['side']!=side:continue
   a,b,c,d=m['rect'];rect=[a+pose['x'],b+pose['y'],c+pose['x'],d+pose['y']]
   shadow=m in o['shadows'];fill='url(#hatch)' if shadow else ('#edb0a3' if ref=='U901' else '#a7d2bb')
   box(rect,fill,'#537875',shadow)
   if not shadow and ref in ['U901','J701','M502','SW202']:
    cx=x0+(rect[0]+rect[2])*s/2000;cy=y0+(rect[1]+rect[3])*s/2000
    text(cx-(40 if ref=='U901' else 20),cy+5,'nRF9151' if ref=='U901' else ref,16 if ref=='U901' else 12)
 if side=='F':
  text(x0+67,y0+165,'Pil alanı',22)
  text(x0+52,y0+422,'Hoparlör rezervi',17)
  text(x0+300,y0+442,'Kamera / FPC rezervi',15)
  for ref,lx,ly in [('C903',x0+130,y0+205),('C904',x0+130,y0+236),('C905',x0+130,y0+76)]:
   pose=poses[ref];o=entries[ref]['options'][pose['option']]
   cx=x0+(pose['x']+o['w']/2)*s/1000;cy=y0+(pose['y']+o['h']/2)*s/1000
   parts.append(f'<path d="M{cx} {cy} L{lx+50} {ly-5}" fill="none" stroke="#456476"/>')
   text(lx,ly,ref,14)
 else:
  text(x0+100,y0+164,'Pil alanı',22)
  text(x0+290,y0+251,'Taralı: karşı yüz boşluğu',15)
  text(x0+290,y0+277,'ve soket erişim alanları',15)
  text(x0+280,y0-6,'6 test teması →',15)
  parts.append(f'<path d="M{x0+353} {y0} L{x0+353} {y0+24}" stroke="#456476"/>')
 text(x0,708,'Sarı: kart dışı/pil • Mavi: sabit rezerv • Yeşil: parça',16)
text(35,767,'KiCad geri okuması: 210 numaralı bakır ped/ağ + 23 gerçek pin yakınlığı kontrolü geçti.',21)
text(35,808,'Altı programlama teması üst kenarda; 2,5 mm aralık ve karşı yüz desteği korundu.',22)
text(35,846,'Üç soket yakınlık bütçesi açıkça 3 mm yapıldı; bu, RF/ESD doğrulaması değildir.',21)
text(35,889,'Tam 238 parçalı kartın yerleşimi, yolları, antenler ve kamera kablosu hâlâ açık.',21,'#ad402b')
text(35,929,'PCB: 0,6 mm / 6 katman hedefi. Tam katman yapısı ve test fikstürü henüz onaysız.',20)
text(35,975,'33 parçada DRC: 13 kenar açıklığı ihlali / 91 açık bağlantı. Fiziksel numune yok.',20,'#ad402b')
parts.append('</g></svg>');raw='\n'.join(parts)
(O/'preview').mkdir(exist_ok=True);(O/'preview/inline-radio.svg').write_text(raw)
cairosvg.svg2png(bytestring=raw.encode(),write_to=str(O/'preview/inline-radio.png'))
print('Native-checked subset preview written.')
