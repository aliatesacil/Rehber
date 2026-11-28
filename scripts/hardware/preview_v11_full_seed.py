#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scaled, explicitly invalid full-BOM seed and its audited intersections."""
from pathlib import Path
import hashlib,html,json
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/bias-consolidation';O=R/'hardware/v10/research/compact-interval-placement'
d=json.loads((B/'problem.json').read_text());seed=json.loads((B/'seed.json').read_text());check=audit(d,seed['placements'])
assert len(check['violations'])==62 and len(seed['placements'])==179
es={e['ref']:e for e in d['entries']};boxes=[]
for pose in seed['placements']:
 o=es[pose['ref']]['options'][pose['option']]
 for role in ['members','shadows']:
  for m in o[role]:
   a,b,c,z=m['rect'];boxes.append(dict(entry=pose['ref'],ref=m['ref'],side=m['side'],role=role,rect=[a+pose['x'],b+pose['y'],c+pose['x'],z+pose['y']]))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="830" viewBox="0 0 1280 830">','<rect width="1280" height="830" fill="#f5f7fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#17384a">',
 '<text x="30" y="43" font-size="26">REHBER · Bütün devrenin mevcut yerleşim sorunu</text>',
 '<text x="30" y="79" font-size="18">47 × 41 × 9,85 mm hedefi · 237 parçalı devre / 179 yerleşim girdisi</text>',
 '<rect x="30" y="99" width="1220" height="46" rx="8" fill="#fff0d7"/>',
 '<text x="45" y="129" font-size="18" fill="#813d18">Geçersiz başlangıç: 62 çakışma. Bu sayısal yerleşim ana PCB’ye uygulanmadı.</text>']
scale=11;oy=192
for side,ox in [('F',40),('B',680)]:
 def rect(q,fill,stroke='#8798a4',opacity=1):
  a,b,c,z=q
  return f'<rect x="{ox+a/1000*scale:.3f}" y="{oy+b/1000*scale:.3f}" width="{(c-a)/1000*scale:.3f}" height="{(z-b)/1000*scale:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="0.65" opacity="{opacity}"/>'
 svg.append(f'<text x="{ox}" y="179" font-size="19">'+('Ön yüz' if side=='F' else 'Arka yüz · üstten koordinat görünüşü')+'</text>')
 svg.append(rect([0,0,47000,41000],'#fff','#415c70'))
 svg.append(rect([2000,2000,45000,39000],'#edf6ef','#54876c'))
 for q in d['exclusions']:svg.append(rect(q,'#bec8cf'))
 svg.append(f'<text x="{ox+12.5*scale}" y="{oy+16.5*scale}" font-size="15" text-anchor="middle">Pil boşluğu</text>')
 for q in d['fixed']:
  if q['side']!=side:continue
  svg.append(rect(q['rect'],'#c3ccd4','#798895'))
  a,b,c,z=q['rect']
  if c-a>4000 and z-b>2500:
   label={'J2_ASSEMBLY_SUPPORT':'Destek'}.get(q.get('ref'),q.get('ref','sabit'))
   svg.append(f'<text x="{ox+(a+c)/2000*scale:.2f}" y="{oy+(b+z)/2000*scale:.2f}" font-size="10" text-anchor="middle">{html.escape(label)}</text>')
 current=[q for q in boxes if q['side']==side]
 for q in current:
  svg.append(rect(q['rect'],'#d7b7ea' if q['role']=='shadows' else '#c2e4d8','#517d70',.85))
  a,b,c,z=q['rect']
  if q['role']=='members' and c-a>2500 and z-b>1600:
   svg.append(f'<text x="{ox+(a+c)/2000*scale:.2f}" y="{oy+(b+z)/2000*scale+3:.2f}" font-size="9" text-anchor="middle">{html.escape(q["ref"])}</text>')
 for i,a in enumerate(current):
  for b in current[:i]:
   if a['entry']==b['entry']:continue
   x,y,z,t=max(a['rect'][0],b['rect'][0]),max(a['rect'][1],b['rect'][1]),min(a['rect'][2],b['rect'][2]),min(a['rect'][3],b['rect'][3])
   if x<z and y<t:svg.append(rect([x,y,z,t],'#eb463a','#98291f'))
lines=[('Yeşil: parça avluları · mor: karşı yüz rezervleri · gri: sabit/yasak alanlar · kırmızı: kesişim','#17384a'),
 ('Kutu toplamını azaltmak için parça silinmedi; bakır yollar ve tam yükseklik bu çizimde gösterilmez.','#17384a'),
 (f'Bağımsız denetim: 8 pin yakınlığı / 3 zorunlu çift korunuyor; kesişim toplamı {sum(q["area_um2"] for q in check["violations"])/1e6:.2f} mm².','#17384a'),
 ('Sığma ve ≤60 g henüz doğrulanmadı. Bu görünüş üretim dosyası değildir.','#813d18')]
for i,(line,color) in enumerate(lines):svg.append(f'<text x="30" y="{700+31*i}" font-size="16" fill="{color}">{html.escape(line)}</text>')
svg+=['</g></svg>'];(O/'seed-overlaps.svg').write_text('\n'.join(svg)+'\n')
(O/'preview-source.json').write_text(json.dumps(dict(scope='Invalid mathematical seed only; not applied native PCB',overlaps=62,overlap_area_mm2=sum(q['area_um2'] for q in check['violations'])/1e6,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [B/'problem.json',B/'seed.json',Path(__file__),R/'scripts/common/audit_whole_placement.py',R/'scripts/common/functional_placement.py']}),indent=2)+'\n')
print(O/'seed-overlaps.svg')
