import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Static technical drawing: envelope conflicts and an unselected 2D study."""
from pathlib import Path
import json,html
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-full310'
p=json.loads((O/'full310-problem.json').read_text())
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="590" viewBox="0 0 1020 590"><rect width="1020" height="590" fill="#f5f7fa"/>',
 '<style>text{font-family:DejaVu Sans,sans-serif;fill:#172d45}.title{font-size:19px;font-weight:bold}.note{font-size:13px}.label{font-size:11px}</style>',
 '<text class="title" x="30" y="30">Gövde içi servo: batarya ve PCB alanı incelemesi</text>',
 '<text class="note" x="30" y="53">47 × 41 × 9,85 mm hedef • Tüm 310 parça korunur • Tam montaj doğrulanmadı</text>']
scale=8
for idx,title in enumerate(['Mevcut CAD: batarya–servo çakışması','Seçilmemiş alternatif: batarya kordonda']):
 x0=30+idx*500;y0=108
 parts.append(f'<text class="title" x="{x0}" y="88">{title}</text>')
 def rect(r,fill,stroke,alpha=1,dash=''):
  a,b,c,d=r
  parts.append(f'<rect x="{x0+a*scale}" y="{y0+b*scale}" width="{(c-a)*scale}" height="{(d-b)*scale}" fill="{fill}" stroke="{stroke}" fill-opacity="{alpha}" stroke-dasharray="{dash}"/>')
 def label(x,y,t):parts.append(f'<text class="label" x="{x0+x*scale}" y="{y0+y*scale}">{html.escape(t)}</text>')
 rect([0,0,47,41],'#fff','#425e76')
 for xx in [10,20,30,40]:
  parts.append(f'<path d="M{x0+xx*scale},{y0}v328" stroke="#e4e9ef"/>')
 for yy in [10,20,30,40]:
  parts.append(f'<path d="M{x0},{y0+yy*scale}h376" stroke="#e4e9ef"/>')
 pts=([(23,2),(43,2),(45,4),(45,37),(43,39),(4,39),(2,37),(2,31),(23,31)] if idx==0 else [(24.5,2),(43,2),(45,4),(45,37),(43,39),(4,39),(2,37),(2,17.3),(24.5,17.3)])
 points=' '.join(f'{x0+x*scale},{y0+y*scale}' for x,y in pts)
 parts.append(f'<polygon points="{points}" fill="#d7e9df" fill-opacity=".5" stroke="#36765a" stroke-width="2"/>')
 for r in p['fixed'][:-1]:
  if r['side']=='F':rect([v/1000 for v in r['rect']],'#e3deef','#837898',.65)
 rect([23.323,17.398,27.077,20.602],'#f5b854','#ae741d');label(24,19.8,'STOP')
 if idx==0:
  rect([3.2,2,22.2,30],'#aacdee','#276d9d',.75)
  rect([2.8,2.4,24,17.4],'#edb19f','#c55135',.8)
  rect([3.2,2.4,22.2,17.4],'#c33a45','#942130',.5)
  label(4,10,'SERVO + BATARYA');label(4,24,'BAT: 19 × 28 × 7,1 mm')
  label(25,9,'PCB');label(29,34,'KAMERA / FPC')
 else:
  rect([2.8,1.8,24,16.8],'#edb19f','#c55135',.8)
  label(4,9,'SERVO: 21,2 × 15 × 6 mm');label(4,13,'Batarya gövdede yok')
  label(3,24,'Yeni PCB çalışma alanı');label(29,34,'KAMERA / FPC')
  label(27,9,'PCB')
 text=([('Batarya / servo hacim kesişimi: 1.510,5 mm³',462),('İyimser PCB alan açığı: 58,27 mm²',484),('Eski BAT zarfı; güncel tam montaj modeli değil.',506)] if idx==0 else [('İyimser PCB alan payı: +459,49 mm²',462),('Servo −0,6 mm Y; STOP rezervi korunur.',484),('Kordon kutusu, kablo, yükseklik ve kütle açık.',506)])
 for t,y in text:parts.append(f'<text class="note" x="{x0}" y="{y}">{html.escape(t)}</text>')
parts += ['<text class="note" x="30" y="547">Yeşil: PCB sınırı • Mor: korunmuş F yüzü rezervleri • Turuncu: STOP alanı • Kırmızı: servo</text>',
 '<text class="note" x="30" y="570">Alan hesabı yerleşim kanıtı değildir. Sağ çizim bir tercih önerisidir; KiCad kartına uygulanmadı.</text>','</svg>']
(O/'fit-review.svg').write_text('\n'.join(parts)+'\n')
import cairosvg
cairosvg.svg2png(url=str(O/'fit-review.svg'),write_to=str(O/'fit-review.png'))
print('Technical envelope diagram written;unselected alternative,not assembled fit.',flush=True)
