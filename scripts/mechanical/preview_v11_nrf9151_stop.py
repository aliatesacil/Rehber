#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned case/control comparison and explicitly partial geometry witness."""
from pathlib import Path
import json,html
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement'
M=R/'mechanical/v11/nrf9151-controls';d=json.loads((O/'relocated-stop/problem.json').read_text())
proof=json.loads((O/'reports/stop-conflict-proof.json').read_text());search=json.loads((O/'relocated-stop/all-required.json').read_text())
es={e['ref']:e for e in d['entries']}
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1140" viewBox="0 0 1500 1140">',
   '<rect width="1500" height="1140" fill="#f5f8fa"/><g font-family="DejaVu Sans,sans-serif" fill="#16344b">']
def text(x,y,t,size=20,color='#16344b'):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
text(35,48,'STOP düğmesi: kasa ve PCB konumu birlikte güncellendi',30)
text(35,88,'47 × 41 × 9,85 mm gövde  •  Tek geniş, asimetrik kordon  •  Kordon ve toka dahil hedef: ≤60 g',21)
for x,title,stop,new in [(45,'Önceki STOP: 43 / 22,9 mm',[43,22.9],False),(780,'Yeni STOP: 25 / 19 mm',[25,19],True)]:
    text(x,140,title,24)
    s.append(f'<g transform="translate({x} 170) scale(12)">')
    s.append('<rect width="47" height="41" rx="5" fill="#dce4e9" stroke="#566f81" stroke-width=".15"/>')
    s.append('<polygon points="23,2 43,2 45,4 45,37 43,39 4,39 2,37 2,31 23,31" fill="#d5e5d8" stroke="#568667" stroke-width=".12"/>')
    s.append('<rect x="3.2" y="2" width="19" height="28" fill="#ecd9a2"/><text x="7" y="12" font-size="1.5">Pil bölgesi</text>')
    s.append('<rect x="23.1" y="26.1" width="21.8" height="13.3" rx=".5" fill="#b5d9ed" stroke="#427596" stroke-width=".12"/>')
    s.append('<text x="26" y="34" font-size="1.3">Korunan pencere</text>')
    if new:
        for pose in proof['relocated_stop']['example_placements'][0]:
            if pose['ref']=='SW202':continue
            o=es[pose['ref']]['options'][pose['option']];xx,yy=pose['x']/1000,pose['y']/1000
            color='#eead99' if pose['ref']=='U901' else '#c9b4df'
            s.append(f'<rect x="{xx}" y="{yy}" width="{o["w"]/1000}" height="{o["h"]/1000}" fill="{color}" stroke="#66556f" stroke-width=".1"/>')
            label='nRF9151' if pose['ref']=='U901' else 'J701'
            s.append(f'<text x="{xx+.6}" y="{yy+2}" font-size="1.2">{label}</text>')
    for xy,label in [([20,36.25],'READ'),(stop,'STOP')]:
        xx,yy=xy
        s.append(f'<circle cx="{xx}" cy="{yy}" r="2.6" fill="white" stroke="#9d4d26" stroke-width=".12"/><circle cx="{xx}" cy="{yy}" r="2.5" fill="#ed9753"/><circle cx="{xx}" cy="{yy}" r="1.5" fill="none" stroke="#237247" stroke-width=".15" stroke-dasharray=".25 .15"/><text x="{xx}" y="{yy+.4}" font-size="1" text-anchor="middle">{label}</text>')
    s.append('</g>')
text(45,705,'Eski konumla modem + kamera soketi + STOP',19)
text(45,735,'mevcut rezervlere birlikte yerleşemiyor.',19,'#963f2b')
text(780,705,'Yalnız üç parça için geometrik bir örnek gösterilir.',18)
text(780,735,'Diğer 235 parçanın tam yerleşimi henüz çözülmedi.',18,'#963f2b')
text(35,788,'Düzeltilen model: KiCad’deki gerçek kamera soketi 20,35 × 6,75 mm avlu kullanıyor.',21)
text(35,825,'Önceki 14,8 × 6,8 mm küçük soket varsayımı kaldırıldı. Yeni model soketi yalnız ön yüze koyar.',20)
text(35,876,'Denetim: 238 parça • 1.142 yerleşim seçeneği • 7.760 ped kontrolü • 50 yakınlık + 7 mesafe kuralı',20)
text(35,920,'Kasa: 6 kapalı katı model ve 8 sınırlı çakışma kontrolü geçti. Pencere, gövde ve kordonlar korundu.',20)
text(35,967,f'Tüm devre araması: {search["status"]} / {search["wall_seconds"]:.0f} saniye. Bu görsel tam devre sığma veya üretim onayı değildir.',20,'#963f2b')
text(35,1013,'İtici/geri dönüş, bütün yükseklikler, antenler, kablolar, yollar, ağırlık ve pil ömrü hâlâ doğrulanmalı.',19)
text(35,1064,'Güncel kontrol PCB’si: relocated-stop/rehber-nrf-controls-review.kicad_pcb',18)
text(35,1103,'Kasa kaynağı: mechanical/v11/nrf9151-controls/rehber_controls.scad',18)
s.append('</g></svg>');(O/'preview/controls-comparison.svg').write_text('\n'.join(s)+'\n')
print(O/'preview/controls-comparison.svg')
