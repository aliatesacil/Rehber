#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,html
root=Path(__file__).resolve().parents[2];f=root/'mechanical/v09';d=json.loads((f/'interface.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="960" viewBox="0 0 1400 960">','<rect width="1400" height="960" fill="#f5f8fa"/>','<style>text{font-family:DejaVu Sans,sans-serif;fill:#1e3546}.small{font-size:16px}.normal{font-size:20px}</style>','<text x="60" y="55" font-size="30">REHBER v0.9 / Boyut ve ağırlık hedefi</text>','<text x="60" y="91" class="normal">47 × 41 × 9,85 mm gövde • Kordon ve toka dahil en fazla 60 g HEDEF</text>','<text x="60" y="124" class="small">Yerleşim ve hacim çalışmasıdır; çalışır devre veya doğrulanmış ürün değildir.</text>','<g transform="translate(90 200) scale(8)">','<rect width="47" height="41" rx="5" fill="#d5dee5" stroke="#365468" stroke-width=".2"/>','<rect x="2" y="2" width="43" height="37" rx="2.5" fill="#d9eee3" stroke="#40765b" stroke-width=".15"/>']
for i in d['items']:
 if i['origin'][2]<4.45:continue
 x,y,z=i['origin'];w,h,t=i['size'];uncertain=('UNSOURCED' in i['status'] or 'AREA' in i['status'])
 s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx=".3" fill="{ "#f6cf91" if uncertain else "#82b6d3"}" stroke="#25495e" stroke-width=".12"/>')
 s.append(f'<text x="{x+w/2}" y="{y+h/2+.25}" text-anchor="middle" font-size=".9">{i["ref"]}</text>')
s+=['</g>','<path d="M90 176H466M90 170V185M466 170V185M64 200V528M57 200H74M57 528H74" stroke="#40647a" fill="none"/>','<text x="272" y="168" class="normal" text-anchor="middle">47 mm</text>','<text x="48" y="360" class="normal" transform="rotate(-90 48 360)" text-anchor="middle">41 mm</text>','<text x="90" y="553" class="small">Kart hedefi: 43 × 37 × 0,6 mm / 6 katman</text>','<text x="90" y="580" class="small">Mavi: parça adayı • Turuncu: ayrılan alan</text>','<text x="570" y="198" font-size="24">İşlevler ve açık konular</text>']
lines=['LTE: EG800Q-EU • GPS: MIA-M10Q','İşlemci: doğrudan ESP32-S3FH4R2 çipi','Kamera alanı: 8 × 8 × 3,2 mm — parça bulunmadı','Pil alanı: 37 × 30 × 2,95 mm — kapasite doğrulanmadı','Pasif LTE/GPS/BLE antenleri kordon içinde öngörüldü','Anten tasarımı, RF ve bilek etkisi doğrulanmadı','Tek 24 mm kordon: 55 mm kısa / 145 mm uzun','Şema, bakır yollar ve yeni firmware portu tamamlanmadı']
for j,line in enumerate(lines):s.append(f'<text x="570" y="{242+j*38}" class="normal">{html.escape(line)}</text>')
s+=['<text x="90" y="643" font-size="23">Kalınlık bütçesi</text>','<rect x="90" y="686.5" width="376" height="78.8" fill="#d5dee5" stroke="#40647a"/>']
# Side stack to same nine-pixels-per-mm scale; only indicative.
for a,b,c in [(0,1,'#8295a1'),(1.1,4.05,'#afbed0'),(4.45,5.05,'#568669'),(5.05,8.25,'#efc17c'),(8.65,9.85,'#8295a1')]:s.append(f'<rect x="99" y="{765.3-b*8}" width="358" height="{(b-a)*8}" fill="{c}"/>')
s+=['<text x="480" y="725" class="normal">9,85 mm</text>','<text x="90" y="800" class="small">Pil üstü nominal boşluk 0,4 mm; kamera üstü 0,4 mm.</text>','<rect x="60" y="838" width="1280" height="88" rx="10" fill="#e7edf2"/>','<text x="80" y="872" class="normal">50 g parça bütçesi + 10 g tasarım payı = 60 g sınır. Bu bir tartım sonucu değildir.</text>','<text x="80" y="902" class="small">Taban alanı %34 büyüdü; kalınlık 0,85 mm azaldı. İnce pil, kamera ve anten uygunluğu açık.</text>','</svg>']
(f/'preview/dimensions.svg').write_text('\n'.join(s))
