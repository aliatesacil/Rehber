#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned original drawing of coupled control candidate, no image synthesis."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v11/aligned-controls';d=json.loads((M/'interface.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="900" viewBox="0 0 1400 900">','<rect width="1400" height="900" fill="#f5f8fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#17334c">','<text x="35" y="40" font-size="27">READ / STOP: kasa ve PCB eksenleri birlikte taşındı</text>','<text x="35" y="74" font-size="18">47 × 41 × 9,85 mm • Ayrı araştırma adayı; çalışan düğme mekanizması henüz tamamlanmadı</text>', '<text x="45" y="115" font-size="21">Üst görünüş — yeşil noktalar anahtar merkezleri</text>','<g transform="translate(45 140) scale(12)">','<rect width="47" height="41" rx="5" fill="#e3e9ed" stroke="#607789" stroke-width=".12"/>','<polygon points="23,2 43,2 45,4 45,37 43,39 4,39 2,37 2,31 23,31" fill="#c5ddc9" stroke="#59836a" stroke-width=".12"/>','<rect x="3.2" y="2" width="19" height="28" fill="#ecd59f"/>','<rect x="23.1" y="26.1" width="21.8" height="13.3" rx=".5" fill="#b8d9ed" stroke="#38769a" stroke-width=".12"/>']
for q in d['controls']:
 x,y=q['xy_mm'];s.extend([f'<circle cx="{x}" cy="{y}" r="2.6" fill="white" stroke="#a75221" stroke-width=".12"/>',f'<circle cx="{x}" cy="{y}" r="2.5" fill="#ee9a57"/>',f'<circle cx="{x}" cy="{y}" r="1.5" fill="none" stroke="#59836a" stroke-width=".15" stroke-dasharray=".3 .15"/>',f'<circle cx="{x}" cy="{y}" r=".28" fill="#1d6846"/>',f'<text x="{x-2.1}" y="{y-3.15}" font-size="1.25">{q["name"]}</text>'])
s.extend(['<text x="5" y="5" font-size="1.2">Pil bölgesi</text>','<text x="28" y="35" font-size="1.2">Mevcut pencere</text>','</g>','<text x="685" y="115" font-size="21">Düğme ekseninden kesit — nominal ölçüler</text>'])
ox,bottom,scale=900,635,46
# Cross-section through two guide support webs. CAD body is cylindrical; show cut.
def rect(x,z,w,h,color,stroke='#425d70'):
 s.append(f'<rect x="{ox+x*scale}" y="{bottom-(z+h)*scale}" width="{w*scale}" height="{h*scale}" fill="{color}" stroke="{stroke}" stroke-width=".8"/>')
rect(-4,0,8,1,'#b5bec5');rect(-1.5,1,3,1.6,'#b5bec5');rect(-4,2.6,8,.6,'#82b594');rect(-1.3,3.2,2.6,.5,'#d8b660')
for x in [-4,2.6]:rect(x,8.85,1.4,1,'#b5bec5')
for x in [-1.5,.7]:rect(x,4.1,.8,4.75,'#9faeb9')
for x in [-3.2,.7]:rect(x,8.55,2.5,.5,'#9faeb9')
rect(-2.5,9.25,5,.6,'#ee9a57')
s.append(f'<rect x="{ox-.5*scale}" y="{bottom-9.25*scale}" width="{scale}" height="{(9.25-3.73)*scale}" fill="none" stroke="#b55742" stroke-width="1.4" stroke-dasharray="5 4"/>')
for z,t in [(9.6,'Ø5 dış yüzey'),(8.3,'Ø3 kılavuz / Ø1,4 delik'),(6.1,'Kesikli çizgi: itici için alan'),(5.5,'İtici ve geri dönüş henüz eksik*'),(3.55,'EVPBB: 0,5 ±0,1 mm'),(2.8,'PCB: 0,6 mm'),(1.5,'Ø3 alt destek')]:
 s.append(f'<text x="1090" y="{bottom-z*scale+5}" font-size="15">{t}</text>')
s.extend(['<text x="45" y="684" font-size="18">READ merkezi: 20 / 36,25 mm • STOP: 43 / 22,90 mm</text>','<text x="45" y="715" font-size="18">Delik–pencere nominal malzeme payı: 0,5 / 0,6 mm</text>','<text x="45" y="753" font-size="18">Kılavuz ve alt destek alanı artık yerleşim modelinde. 11 mevcut parça bu rezervlerle çakışıyor.</text>','<text x="45" y="787" font-size="18">* İtici boyu telafisi, geri dönüş/tutma ve güvenli kuvvet/hareket sınırı henüz tasarlanıp doğrulanmadı.</text>','<text x="45" y="821" font-size="18">Tam devre yerleşimi, conta, darbe/dayanıklılık ve kordon dahil 60 g fiziksel olarak doğrulanmadı.</text>','<text x="45" y="863" font-size="16">Şema yalnız kontrol arayüzünü gösterir; bütün elektronik parçaların kesiti değildir.</text>','</g></svg>'])
(M/'controls.svg').write_text('\n'.join(s)+'\n')
print(M/'controls.svg')
