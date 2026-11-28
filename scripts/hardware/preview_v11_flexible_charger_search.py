#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Show every required placement entry and the remaining exact overlaps."""
from pathlib import Path
import json,html
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
d=json.loads((O/'problem.json').read_text());h=json.loads((O/'full-hint.json').read_text());es={e['ref']:e for e in d['entries']}
assert len(h['placements'])==len(es)==183 and not h['unplaced']
boxes=[]
for pose in h['placements']:
 o=es[pose['ref']]['options'][pose['option']]
 for v in o['members']+o['shadows']:
  a,b,c,z=v['rect'];boxes.append(dict(entry=pose['ref'],ref=v['ref'],side=v['side'],rect=[(a+pose['x'])/1000,(b+pose['y'])/1000,(c+pose['x'])/1000,(z+pose['y'])/1000]))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="820" viewBox="0 0 1400 820">','<rect width="1400" height="820" fill="#f4f7f9"/>','<g font-family="DejaVu Sans,sans-serif" fill="#1b3346">','<text x="35" y="42" font-size="27">Şarj grubu için farklı yerleşimler — bütün parçalarla arama</text>',f'<text x="35" y="75" font-size="19">183 girdi • 128 bağımsız R/C dahil • {len(h["violations"])} çakışma kaldı • KiCad PCB’ye uygulanmadı</text>']
for side,ox,label in [('F',50,'Ön yüz'),('B',745,'Arka yüz — aynı XY koordinatları')]:
 s.append(f'<text x="{ox}" y="120" font-size="22">{label}</text>');s.append(f'<g transform="translate({ox} 150) scale(12)">')
 s.append('<rect width="47" height="41" rx="5" fill="#e4eaf0" stroke="#526b7d" stroke-width=".12"/>')
 s.append('<polygon points="23,2 43,2 45,4 45,37 43,39 4,39 2,37 2,31 23,31" fill="#f9fcfa" stroke="#487058" stroke-width=".1"/>')
 for v in [*d['fixed'],*boxes]:
  if v['side']!=side:continue
  a,b,c,z=[n/1000 for n in v['rect']] if v in d['fixed'] else v['rect'];fixed=v in d['fixed'];r=v['ref']
  color='#a9b5c0' if fixed else ('#efb068' if v.get('entry') in ['SW201','SW202'] else '#9ebfa6')
  s.append(f'<rect x="{a}" y="{b}" width="{c-a}" height="{z-b}" fill="{color}" fill-opacity=".65" stroke="#456b5b" stroke-width=".04"/>')
  if c-a>3 and z-b>2:s.append(f'<text x="{(a+c)/2}" y="{(b+z)/2}" text-anchor="middle" font-size=".58">{html.escape(r)}</text>')
 for i,a in enumerate(boxes):
  if a['side']!=side:continue
  for b in boxes[:i]:
   if b['side']==side and overlaps(a['rect'],b['rect']):
    x,y=max(a['rect'][0],b['rect'][0]),max(a['rect'][1],b['rect'][1]);r,z=min(a['rect'][2],b['rect'][2]),min(a['rect'][3],b['rect'][3]);s.append(f'<rect x="{x}" y="{y}" width="{r-x}" height="{z-y}" fill="#ca374b" fill-opacity=".85"/>')
 s.append('</g>')
s.extend(['<text x="35" y="700" font-size="19">Kırmızı: kalan çakışmalar. Turuncu: sabit düğme kılavuzu / PCB desteği rezervleri.</text>','<text x="35" y="735" font-size="18">Sekiz elektriksel yakınlık kuralı korunur. Çizim parça gövdelerini değil, model rezervlerini gösterir.</text>','<text x="35" y="770" font-size="18">L2 elektriksel olarak onaylanmadı. Tam sığma, yollar ve fiziksel çalışma doğrulanmadı.</text>','</g></svg>'])
(O/'full-search.svg').write_text('\n'.join(s)+'\n')
print(O/'full-search.svg')
