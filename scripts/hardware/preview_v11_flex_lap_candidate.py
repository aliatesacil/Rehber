#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned comparison of fixed envelopes; deliberately excludes free parts."""
from pathlib import Path
import json,html
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/flex-lap-candidate'
old=json.loads((R/'hardware/v10/research/supervisor-drv-candidate/whole-board-cp/problem.json').read_text());new=json.loads((O/'whole-board-cp/problem.json').read_text())
report=json.loads((O/'reports/candidate-check.json').read_text())
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="820" viewBox="0 0 1280 820">', '<rect width="1280" height="820" fill="#f5f7fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#162d40">','<text x="40" y="42" font-size="25">REHBER • Pil yolu ve kamera yerleşimi incelemesi</text>','<text x="40" y="77" font-size="17">47 × 41 × 9,85 mm hedefi • Yalnız sabit alanlar gösterilir; tam yerleşim değildir.</text>']
for ox,title,d in [(45,'Önce: dar geçiş yetersiz',old),(680,'Aday: kamera +0,30 mm',new)]:
 oy=150;sc=11
 svg.append(f'<text x="{ox}" y="121" font-size="21">{title}</text>')
 svg.append(f'<rect x="{ox}" y="{oy}" width="{47*sc}" height="{41*sc}" rx="55" fill="white" stroke="#40566c" stroke-width="2"/>')
 pts=' '.join(f'{ox+x*sc},{oy+y*sc}' for x,y in [[23,2],[43,2],[45,4],[45,37],[43,39],[4,39],[2,37],[2,31],[23,31]])
 svg.append(f'<polygon points="{pts}" fill="#e9f4ed" stroke="#83a591" stroke-dasharray="4 3"/>')
 for ob in d['fixed']:
  if ob['ref'] not in ['U601','CAM_BODY','CAM_NECK','CAM_TAIL','J2','J2_ASSEMBLY_SUPPORT']:continue
  a,b,c,e=[v/1000 for v in ob['rect']];color='#7899bc' if ob['ref']=='U601' else '#b294d3'
  if ob['ref']=='J2':color='#eeaa47'
  if ob['ref']=='J2_ASSEMBLY_SUPPORT':
   svg.append(f'<rect x="{ox+a*sc}" y="{oy+b*sc}" width="{(c-a)*sc}" height="{(e-b)*sc}" fill="none" stroke="#165d86" stroke-width="2" stroke-dasharray="4 2"/>');continue
  svg.append(f'<rect x="{ox+a*sc}" y="{oy+b*sc}" width="{(c-a)*sc}" height="{(e-b)*sc}" fill="{color}" fill-opacity=".65" stroke="{color}"/>')
  label={'U601':'LTE + montaj payı','CAM_BODY':'Kamera','CAM_NECK':'Boyun','CAM_TAIL':'Uç','J2':'J2' if d is old else 'Pil FPC + tolerans'}[ob['ref']]
  svg.append(f'<text x="{ox+(a+c)/2*sc}" y="{oy+(b+e)/2*sc+4}" text-anchor="middle" font-size="12">{html.escape(label)}</text>')
 if d is old:
  svg.append(f'<rect x="{ox+16*sc}" y="{oy+21.05*sc}" width="{18.5078*sc}" height="{5*sc}" fill="none" stroke="#b6263a" stroke-width="2" stroke-dasharray="5 3"/>')
  lines=['4,6 mm FPC, toleranslarla 5,0 mm ister.','Mevcut geçiş: 4,85 mm → 0,15 mm eksik.','Kırmızı: eski kamera konumundaki pil yolu.']
 else:
  lines=['Pil yolu / modem payı: 0,05 mm.','Pil yolu / kamera payı: 0,10 mm.','Mavi kesikli: alt yüzde montaj desteği.']
 for i,line in enumerate(lines):svg.append(f'<text x="{ox}" y="{645+27*i}" font-size="16">{html.escape(line)}</text>')
svg.extend(['<text x="40" y="757" font-size="17">242 parçalı devre korunur; kamera çizimi, korumalı pil ve montaj yöntemi kesinleşmedi.</text>',f'<text x="40" y="789" font-size="17">Tüm parçalar için yalnız alan hesabında {report["area_only_margin_mm2"]:.2f} mm² pay kalır. Yerleşim ve yollar henüz çözülmedi.</text>','</g></svg>'])
(O/'preview/corridor.svg').write_text('\n'.join(svg)+'\n')
print(O/'preview/corridor.svg')
