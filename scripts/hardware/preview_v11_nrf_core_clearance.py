#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Explain the necessary-core conflict and its limited native witness."""
from pathlib import Path
import json,html
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement-refinement'
j=json.loads((O/'reports/seven-minus-J701.json').read_text());p=j['problem']
entries={e['ref']:e for e in p['entries']};poses={a['ref']:a for a in j['solution']}
x0,y0,s=40,175,12
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="930" viewBox="0 0 1500 930">',
'<rect width="1500" height="930" fill="#f5f8fa"/><g font-family="DejaVu Sans,sans-serif" fill="#18354a">']
def text(x,y,t,size=22,color='#18354a'):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
def rect(box,fill,stroke='#526d7c',dash=''):
    a,b,c,d=box;parts.append(f'<rect x="{x0+a/1000*s}" y="{y0+b/1000*s}" width="{(c-a)/1000*s}" height="{(d-b)/1000*s}" fill="{fill}" stroke="{stroke}" stroke-width="1.2" {dash}/>')
text(35,48,'Kamera soketi ile radyo yerleşiminin çatışması',30)
text(35,88,'47 × 41 × 9,85 mm hedefi • Kordon ve toka dahil ≤60 g • Tam cihaz henüz tamamlanmadı',22)
text(40,140,'KiCad karşılaştırması: soketsiz altı parça',23)
parts.append(f'<rect x="{x0}" y="{y0}" width="{47*s}" height="{41*s}" rx="55" fill="#e2e8ec" stroke="#526d7c" stroke-width="2"/>')
rect([2000,2000,45000,39000],'#e4eee9')
for box in p['exclusions']:rect(box,'#efdfa8')
for q in p['fixed']:
    if q['side']=='F':rect(q['rect'],'#bedbea')
colors={'U901':'#eba995','U907':'#e4bc7a','J902':'#c2b0d7','C904':'#a6cbbc','C925':'#a6cbbc','R919':'#a6cbbc'}
for ref,a in poses.items():
    o=entries[ref]['options'][a['option']]
    for m in o['members']:
        l,t,r,b=m['rect'];box=[a['x']+l,a['y']+t,a['x']+r,a['y']+b];rect(box,colors[ref])
for ref,a in poses.items():
    o=entries[ref]['options'][a['option']]
    if ref in {'C904','C925','R919'}:
        cx=x0+(a['x']+o['w']/2)/1000*s;cy=y0+(a['y']+o['h']/2)/1000*s
        lx,ly={'C904':(615,337),'C925':(335,270),'R919':(615,255)}[ref]
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{lx}" y2="{ly-5}" stroke="#526d7c"/>')
        text(lx,ly,ref,14)
    else:text(x0+a['x']/1000*s+3,y0+a['y']/1000*s+15,ref,13)
text(40,688,'Sarı: pil / kart dışı alan • Mavi: sabit montaj rezervleri',15)
text(40,710,'Bu görünüş 232 parçayı içermez; üretim veya tam sığma onayı değildir.',18,'#b44229')
text(690,175,'Yedi girdilik zorunlu grup',25)
for i,t in enumerate(['U901: LTE/GPS modülü','C904: modem besleme kondansatörü','U907 + C925: GPS yükselteci ve çıkış kondansatörü','R919 + J902: LTE anten bağlantısı','J701: mevcut kamera soketi']):text(690,218+i*34,t,21)
text(690,425,'Mevcut alan rezervleri ve beş yakınlık kuralı: yerleşim yok.',20,'#b44229')
text(690,463,'İki farklı dikdörtgen gösterimi: INFEASIBLE',23)
text(690,500,'Yedi ayrı çıkarma denemesinin tamamı: FEASIBLE',21)
text(690,537,'Sonuç bu modele özgüdür; her tasarımın olanaksızlığı değildir.',19)
text(690,606,'Native denetim: 134 bakır ped/ağ + 5 pin yakınlığı',21)
text(690,642,'Ana devrenin 238 parçası ve önceki kasa dosyaları korundu.',19)
text(35,775,'Küçük FH34 soketi: kamera kablosunun temas ve takviye uzunlukları önerilen aralıklarla uyuşmuyor.',21)
text(35,817,'Molex 5034802400 alternatifinin tam çizimi ve kamera eşleşmesi ayrıca doğrulanmalı; parça henüz seçilmedi.',20)
text(35,872,'Sonraki adım: gerçek kamera/kablo/soket arayüzünü seçmek, ardından bütün devrenin yerleşimini çözmek.',21)
parts.append('</g></svg>');(O/'preview').mkdir(exist_ok=True)
(O/'preview/core-conflict.svg').write_text('\n'.join(parts))
cairosvg.svg2png(bytestring='\n'.join(parts).encode(),write_to=str(O/'preview/core-conflict.png'))
print('Core conflict preview written; six-part witness only.')
