#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,html
r=Path(__file__).resolve().parents[2];d=json.loads((r/'mechanical/v11/interface.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="990" viewBox="0 0 1420 990">','<rect width="1420" height="990" fill="#f5f8fa"/>','<style>text{font-family:DejaVu Sans,sans-serif;fill:#20384a}.sm{font-size:16px}.body{font-size:21px}.title{font-size:30px}</style>']
def text(x,y,t,cls='body'):s.append(f'<text x="{x}" y="{y}" class="{cls}">{html.escape(t)}</text>')
text(50,55,'REHBER v11 • 47 × 41 × 9,85 mm ince kasa çalışması','title')
text(50,92,'47 × 41 × 9,85 mm gövde • Kordon ve toka dahil en fazla 60 g HEDEF')
text(50,122,'Katalog parçaları + açıkça belirtilmiş montaj payları; üretim tasarımı değildir.','sm')
x0,y0,k=80,205,9
s.append(f'<rect x="{x0}" y="{y0}" width="{47*k}" height="{41*k}" rx="45" fill="#dbe6ec" stroke="#405b70" stroke-width="2"/>')
poly=' '.join(f'{x0+x*k},{y0+y*k}' for x,y in d['board']['outline_xy'])
s.append(f'<polygon points="{poly}" fill="#87bda2" stroke="#28684a" stroke-width="2"/>')
for a in d['items']:
 if a['ref'] not in ['BAT','LTE','CAM','SPK']:continue
 x,y,z=a['origin'];w,h,t=a['size'];color={'BAT':'#e5c274','LTE':'#89bad4','CAM':'#465c68','SPK':'#b5bdc4'}[a['ref']]
 s.append(f'<rect x="{x0+x*k}" y="{y0+y*k}" width="{w*k}" height="{h*k}" rx="3" fill="{color}" stroke="#526372"/>')
 s.append(f'<text x="{x0+(x+w/2)*k}" y="{y0+(y+h/2)*k}" text-anchor="middle" style="font-size:15px;fill:{"white" if a["ref"]=="CAM" else "#193140"}">{a["ref"]}</text>')
text(252,185,'47 mm');text(40,408,'41','sm');text(50,429,'mm','sm')
text(80,605,'Yeşil: pil boşluklu L biçimli PCB','sm')
text(80,631,'43 × 37 × 0,6 mm dış sınır; 6 katman hedefi','sm')
text(570,203,'Yerleşimde korunan parçalar','title')
for y,t in [(246,'Kamera: Arducam M0031 / OV2640'),(277,'21 × 12,5 × 5,85 mm; modelde +0,30 mm yükseklik payı'),(323,'Pil adayı: Grepow GRP6418027'),(354,'270 mAh / 15C; katalogda 18 × 27 × 6,4 mm'),(400,'Titreşim: 2 × Precision Microdrives 307-105'),(431,'Ø7 mm motorlar tek kordonun iki kök bölümünde'),(477,'Hoparlör: Same Sky CMS-150803-088S-X8'),(508,'15 × 8 × 3 mm; yaylı temaslar ayrıca hesaba katıldı'),(554,'LTE / GPS / BLE / eSIM işlevleri korunuyor'),(585,'Modem: 17,9 × 16,0 × 2,6 mm + 0,15 mm montaj payı')]:text(570,y,t,'sm' if y in [277,354,431,508,585] else 'body')
text(50,700,'Kalınlık düzeni','title')
for y,t in [(739,'Pil PCB ile yan yana. PCB Z: 2,6–3,2 mm; kamera üstü: 9,45 mm.'),(773,'Kapak altı: 8,85 mm. Kamera açıklıkta yükselir; pencere: 9,55–9,85 mm.'),(807,'Kordon: 24 mm genişlik, 55/145 mm yarılar. Motor kökleri: 3,6 mm kalınlık.')]:text(50,y,t)
s.append('<rect x="35" y="850" width="1350" height="110" rx="12" fill="#f3e4c9"/>')
text(55,882,'Kritik koşul: 0,30 mm optik pencere seçilmedi; kamera ile aradaki pay yalnız 0,10 mm.','body')
text(55,916,'Gerçek toleranslar, montaj, tam devre, pil süresi ve 60 g toplam ağırlık doğrulanmadı.','body')
s.append('</svg>');(r/'mechanical/v11/preview/dimensions.svg').write_text('\n'.join(s))
