#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Engineering close-up from actual native pad, via and filled-zone geometry."""
from pathlib import Path
import html,json
import pcbnew as p
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-whole-placement';B=O/'ground-network';(O/'preview').mkdir(exist_ok=True)
b=p.LoadBoard(str(B/'rehber-ground-network.kicad_pcb'));f=next(f for f in b.GetFootprints() if f.GetReference()=='U901');pads=list(f.Pads());vias=list(b.GetTracks());box=[min(a.GetBoundingBox().GetLeft() for a in pads)-650000,min(a.GetBoundingBox().GetTop() for a in pads)-650000,max(a.GetBoundingBox().GetRight() for a in pads)+650000,max(a.GetBoundingBox().GetBottom() for a in pads)+650000];scale=36/1e6;y0=166
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="865" viewBox="0 0 1180 865">','<rect width="1180" height="865" fill="#f7f9fb"/><g font-family="DejaVu Sans,sans-serif" fill="#183447">']
def text(x,y,s,n=20,color='#183447'):parts.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{color}">{html.escape(s)}</text>')
text(30,43,'nRF9151: merkez toprak bağlantıları',29);text(30,78,'47 × 41 × 9,85 mm / ≤60 g hedefi • 79 parçalık tanı kartından gerçek bakır görünüşü',20)
for side,x0,title in [('top',35,'Üst katman: pedler ve 36 via'),('inner',625,'İç katman: dolu GND bakırı')]:
 text(x0,135,title,21)
 xy=lambda v:(x0+(v[0]-box[0])*scale,y0+(v[1]-box[1])*scale)
 x,y=xy(box[:2]);w=(box[2]-box[0])*scale;h=(box[3]-box[1])*scale;parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#889da6"/>')
 if side=='inner':
  z=next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer()==p.In1_Cu);poly=z.GetFilledPolysList(z.GetLayer());paths=[]
  for k in range(poly.OutlineCount()):
   chains=[poly.Outline(k)]+[poly.Hole(k,j) for j in range(poly.HoleCount(k))]
   for c in chains:
    pts=[xy(tuple(c.CPoint(j))) for j in range(c.PointCount())];paths.append('M'+' L'.join(f'{x},{y}' for x,y in pts)+' Z')
  parts.append(f'<path d="{" ".join(paths)}" fill="#b5d8c9" stroke="#4b8973" fill-rule="evenodd"/>')
 for a in pads:
  q=a.GetBoundingBox();x,y=xy((q.GetLeft(),q.GetTop()));w=q.GetWidth()*scale;h=q.GetHeight()*scale;central=a.GetNumber().isdigit() and 105<=int(a.GetNumber())<=113
  if side=='top':
   color='#b1d7c5' if a.GetNetname()=='GND' else '#e5adb0' if a.GetNetname() else '#d4dce2'
   parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="#77918d" stroke-width=".6"/>')
  elif central:parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#6e9d8f" stroke-dasharray="3 3"/>')
  if central:text(x+w/2-13,y+h/2+5,a.GetNumber(),12)
 for v in vias:
  x,y=xy(tuple(v.GetPosition()));parts.append(f'<circle cx="{x}" cy="{y}" r="{v.GetWidth(p.F_Cu)*scale/2}" fill="#4d8f79"/><circle cx="{x}" cy="{y}" r="{v.GetDrill()*scale/2}" fill="#f7f9fb"/>')
text(35,653,'Ped 105–113: her pedde dört adet 0,60 / 0,30 mm via.',20)
text(35,692,'İki iç katmanın her birinde tek parça dolu GND alanı; 36 vianın tamamı bağlı.',20)
text(35,731,'79 parçada koşullu DRC: 0 ihlal / 199 açık bağlantı. Diğer bağlantılar henüz açık.',20)
text(35,770,'Ped içi via için doldurma/kapama üreticiyle doğrulanmalı; ısıl ölçüm yapılmadı.',20,'#a94231')
text(35,809,'Tam 238 parçalı proje: ERC 0 / DRC 263 bulgu / 499 açık bağlantı; yerleşim tamamlanmadı.',19,'#a94231')
text(35,846,'Bu görünüş tam PCB yerleşimini, 50 Ω RF performansını veya üretim onayını kanıtlamaz.',18)
parts.append('</g></svg>');raw='\n'.join(parts);(O/'preview/ground-network.svg').write_text(raw);cairosvg.svg2png(bytestring=raw.encode(),write_to=str(O/'preview/ground-network.png'));print('Native ground close-up written.')
