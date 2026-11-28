#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original dimensioned XZ sections for the case-to-strap openings."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'mechanical/v11/motor-leads'
d=json.loads((ROOT/'mechanical/v11/interface.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="650" viewBox="0 0 1200 650">',
   '<rect width="1200" height="650" fill="#f7fafc"/>',
   '<g font-family="DejaVu Sans,sans-serif" fill="#233b4c">',
   '<text x="35" y="40" font-size="25">Kordon–kasa kablo geçişleri</text>',
   '<text x="35" y="72" font-size="17">47 × 41 × 9,85 mm • Y = 20,5 mm düzleminde XZ kesitleri</text>']
scale=38
for side,ox,xmin in [('left',45,-5),('right',650,41)]:
    bottom=455
    def rectangle(x,z,w,h,color,stroke='#526879'):
        s.append(f'<rect x="{ox+(x-xmin)*scale}" y="{bottom-(z+h)*scale}" width="{w*scale}" height="{h*scale}" fill="{color}" stroke="{stroke}" stroke-width="1"/>')
    def label(x,z,text,size=15):
        s.append(f'<text x="{ox+(x-xmin)*scale}" y="{bottom-z*scale}" font-size="{size}">{text}</text>')
    s.append(f'<text x="{ox}" y="110" font-size="20">{"Sol" if side=="left" else "Sağ"} bağlantı</text>')
    if side=='left':
        rectangle(-5,.6,5,3.6,'#c2c8ce')
        rectangle(0,0,6,1,'#9fc8df')
        rectangle(0,1,1,7.85,'#9fc8df')
        rectangle(3.2,1.2,2.8,7.1,'#f1d390')
        rectangle(-5,1.5,6.1,1,'#fff','#fff')
        label(-4,3.3,'Kordon kökü')
        label(3.5,5,'Pil')
        label(1.25,6.8,'Kasa duvarı')
        label(-4.6,2.8,'Kanal')
    else:
        rectangle(41,0,6,1,'#9fc8df')
        rectangle(46,1,1,7.85,'#9fc8df')
        rectangle(47,.6,5,3.6,'#c2c8ce')
        rectangle(45.9,1.5,6.1,1,'#fff','#fff')
        rectangle(41,2.6,4,.6,'#92bb98')
        label(41.5,3.6,'PCB')
        label(47.4,3.3,'Kordon kökü')
        label(42,6.8,'Kasa duvarı')
    label(xmin, -.7,'Z = 0: dış taban')
    s.append(f'<text x="{ox}" y="511" font-size="16">Açıklık: Y yönünde 2 mm, Z yönünde 1 mm</text>')
    s.append(f'<text x="{ox}" y="539" font-size="16">Z = 1,5–2,5 mm; Y = 19,5–21,5 mm</text>')
s.extend(['<text x="35" y="586" font-size="16">Şema kabloyu, alt yüz parçalarını veya tutucuları göstermez. Tam kablo yolu doğrulanmadı.</text>',
          '<text x="35" y="615" font-size="16">Sol taraftaki pil dönüş alanını sınırlar. Kablo dış çapı, büküm, bağlantı ve sızdırmazlık açık.</text>',
          '</g></svg>'])
(OUT/'sections.svg').write_text('\n'.join(s)+'\n')
print(OUT/'sections.svg')
