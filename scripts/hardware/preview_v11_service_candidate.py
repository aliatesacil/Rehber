#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native KiCad pad/courtyard comparison including the opposite-side reservations."""
from pathlib import Path
import html,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/service-pad-candidate'
sv=['<svg xmlns="http://www.w3.org/2000/svg" width="1250" height="900" viewBox="0 0 1250 900"><rect width="1250" height="900" fill="#f7fafc"/><g font-family="DejaVu Sans,sans-serif" fill="#15364a">','<text x="35" y="40" font-size="25">REHBER • Altı servis teması / KiCad geometrisi</text>','<text x="35" y="72" font-size="17">47 × 41 × 9,85 mm hedefi • Tam kart yerleşimi ve fikstür henüz doğrulanmadı</text>']
for folder,ox,title in [('pico1-candidate',80,'Önceki: Tag-Connect temasları'),('service-pad-candidate',710,'Yeni: özel fikstür için temaslar')]:
 b=p.LoadBoard(str(ROOT/'hardware/v10/research'/folder/'rehber-pico1.kicad_pcb'));f=next(v for v in b.GetFootprints() if v.GetReference()=='J201').Duplicate()
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0));scale=55;cx=ox+180;cy=260
 sv.append(f'<text x="{ox-25}" y="120" font-size="20">{title}</text>')
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd];box=[p.ToMM(min(g.GetLeft() for g in bs)),p.ToMM(min(g.GetTop() for g in bs)),p.ToMM(max(g.GetRight() for g in bs)),p.ToMM(max(g.GetBottom() for g in bs))]
 def rect(b,fill,stroke):
  x,y,x2,y2=b;return f'<rect x="{cx+x*scale}" y="{cy+y*scale}" width="{(x2-x)*scale}" height="{(y2-y)*scale}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
 sv.append(rect(box,'#e4eef2','#395e76'))
 for q in f.Pads():
  x,y=p.ToMM(q.GetPosition().x),p.ToMM(q.GetPosition().y);w,h=p.ToMM(q.GetSize().x),p.ToMM(q.GetSize().y);drill=q.GetDrillSize().x>0
  fill='#fafafa' if drill else '#d8a34c';stroke='#b94d44' if drill else '#78571e'
  if q.GetShape()==p.PAD_SHAPE_RECT:sv.append(rect([x-w/2,y-h/2,x+w/2,y+h/2],fill,stroke))
  else:sv.append(f'<ellipse cx="{cx+x*scale}" cy="{cy+y*scale}" rx="{w*scale/2}" ry="{h*scale/2}" fill="{fill}" stroke="{stroke}"/>')
  if q.GetNumber():sv.append(f'<text x="{cx+x*scale}" y="{cy+y*scale+5}" text-anchor="middle" font-size="14">{q.GetNumber()}</text>')
 sv.append(f'<text x="{ox-25}" y="415" font-size="17">'+('3 hizalama deliği; 6 bakır pad' if folder=='pico1-candidate' else 'Delik ve lehim pastası yok; 6 bakır pad')+'</text>')
 sv.append(f'<text x="{ox-25}" y="450" font-size="17">'+('Karşı yüzde: üç delik çevresi rezervi' if folder=='pico1-candidate' else 'Karşı yüzde: tüm temas alanına destek rezervi')+'</text>')
 if folder=='service-pad-candidate':
  cy=540;sv.append(rect(box,'#d4eade','#377a60'));sv.append(f'<text x="{cx}" y="546" text-anchor="middle" font-size="14">Yalıtkan arka destek</text>')
sv+=['<text x="45" y="505" font-size="17">1 GND · 2 yalnız 3,3 V algılama</text>','<text x="45" y="536" font-size="17">3 USB D− · 4 USB D+</text>','<text x="45" y="567" font-size="17">5 BOOT · 6 RESET isteği</text>']
a=json.loads((OUT/'whole-board-cp/area-change.json').read_text());lines=[f'İki yüz toplam rezerv: {a["old_service_and_drill_shadow_mm2"]:.3f} → {a["new_service_and_support_shadow_mm2"]:.3f} mm²; fark {a["difference_mm2"]:.3f} mm².',
'Yeni padler: 1,27 mm adım; 0,90 mm bakır; çizgi dahil 4,09 × 2,82 mm çevre kutusu.',
'Fikstür için: yön anahtarı, yalıtkan destek, kontrollü strok ve hizalama gerekir.',
'Altı probun katalog çalışma kuvveti toplam 6 N; problar bileklikte bulunmaz.',
'Temas ömrü, USB sinyal kalitesi, ESD, baskı ve tam PCB uyumu henüz doğrulanmadı.']
for i,line in enumerate(lines):sv.append(f'<text x="35" y="{650+38*i}" font-size="18">{html.escape(line)}</text>')
sv.append('</g></svg>');(OUT/'preview/service-comparison.svg').write_text('\n'.join(sv)+'\n');print(OUT/'preview/service-comparison.svg')
