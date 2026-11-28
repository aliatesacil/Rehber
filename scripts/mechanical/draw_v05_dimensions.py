#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned CAD companion, driven by the v0.5 interface specification."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[2];folder=root/'mechanical/v05'
d=json.loads((folder/'interface.json').read_text());W=d['body']['width'];L=d['body']['length'];cx,cy=d['camera_center']
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800" viewBox="0 0 1200 800">',
'<rect width="1200" height="800" fill="#f6f8fa"/><style>text{font-family:DejaVu Sans,sans-serif;fill:#21333f}.note{font-size:17px}.small{font-size:14px}</style>',
'<text x="55" y="55" font-size="29">REHBER / v0.5 — küçültülmüş yerleşim</text>',
'<text x="55" y="89" class="note">Ölçüler mm • Kontrol edilebilir CAD taslağı • Üretime hazır değil</text>',
'<g transform="translate(100 165) scale(3.8)">',
f'<rect width="{W}" height="{L}" rx="9" fill="#36454e"/>',
f'<rect x="7.5" y="7.5" width="{W-15}" height="{L-15}" rx="8" fill="none" stroke="#3cc2ca" stroke-width=".6" stroke-dasharray="2 1"/>',
f'<circle cx="{cx}" cy="{cy}" r="22" fill="#16232b"/><circle cx="{cx}" cy="{cy}" r="16" fill="#25576b"/>']
for i,(x,y) in enumerate(d['buttons']['centers']):
 s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{["#ff6b23","#111c22"][i]}"/>')
 for dx in ([0] if i==0 else [-1.5,1.5]):s.append(f'<circle cx="{x+dx}" cy="{y}" r=".8" fill="#f7d9c4"/>')
s += [f'<rect x="{W-27}" y="{L-29}" width="12" height="4" rx="1.5" fill="#121e24"/>',f'<circle cx="{W-40}" cy="{L-18}" r="1.5" fill="#121e24"/>']
for x,y in [(6,6),(W-6,6),(6,L-6),(W-6,L-6),(3,L/2),(W-3,L/2),(W/2,3),(W/2,L-3)]:s.append(f'<circle cx="{x}" cy="{y}" r="1.15" fill="#9aa9b1"/>')
s+=['</g>',f'<path d="M100 140H{100+3.8*W} M100 133V150 M{100+3.8*W} 133V150 M76 165V{165+3.8*L} M68 165H85 M68 {165+3.8*L}H85" stroke="#6c8190" fill="none"/>',f'<text x="263" y="132" text-anchor="middle" class="note">{W}</text>',f'<text x="64" y="350" transform="rotate(-90 64 350)" text-anchor="middle" class="note">{L}</text>',
'<text x="100" y="567" class="small">Üst görünüş • Kesikli çizgi: ana conta</text>',
'<text x="100" y="593" class="small">Kordon kulakları bu görünüşte gösterilmedi.</text>',
'<text x="535" y="174" font-size="23">Boyut değişimi</text>']
rows=[('Ana PCB','70 × 80 → 60 × 70','%25 daha az alan'),('Gövde','96 × 106 → 86 × 96','%18,9 daha az taban alanı'),('Yükseklik','49','Önceki gövdeyle aynı'),('Kulaklarla genişlik','106','İki adet 24 mm kordon'),('Altlık ve düğmelerle','yaklaşık 54','Toplam yükseklik')]
for i,(a,b,c) in enumerate(rows):
 y=218+i*64
 s += [f'<text x="535" y="{y}" class="note">{a}</text>',f'<text x="785" y="{y}" class="note">{b}</text>',f'<text x="785" y="{y+22}" class="small">{c}</text>']
s+=['<text x="535" y="568" class="note">Bağımsız GPS, kamera ve LTE/eSIM korunuyor.</text>',
'<text x="535" y="596" class="small">Pil, anten, kordon ve gerçek parça uyumu test bekliyor.</text>',
'<rect x="55" y="650" width="1090" height="105" rx="12" fill="#e8edf0"/>',
'<text x="78" y="683" class="note">Bu ölçü günlük bileklik için hâlâ büyük bir entegrasyon prototipidir.</text>',
'<text x="78" y="712" class="small">KiCad: 105 parça, 464 eşleşen pin, 299 çizilmemiş bağlantı. Su/toz/cilt testleri yapılmadı.</text>',
'<text x="78" y="737" class="small">STL ve görünüşler üretim sertifikası, IP67 derecesi veya kullanım güvenilirliği kanıtı değildir.</text>','</svg>']
(folder/'preview/dimensions.svg').write_text('\n'.join(s)+'\n')
print(folder/'preview/dimensions.svg')
