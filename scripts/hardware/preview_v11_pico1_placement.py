#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw the validated native pad bounding boxes and declared assembly reservations."""
from pathlib import Path
import argparse,hashlib,html,json
from review_folder import select_review_folder
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--review-folder');args=ap.parse_args()
OUT=select_review_folder(ROOT,ROOT/'hardware/v10/research/pico1-candidate',args.review_folder)/'joint-placement'
bp=OUT/'rehber-pico1-placement.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()}
r=json.loads((OUT/'placement.json').read_text());check=json.loads((OUT/'readback-check.json').read_text())
assert check['board_sha256']==hashlib.sha256(bp.read_bytes()).hexdigest()
poly=json.loads((ROOT/'mechanical/v11/interface.json').read_text())['board']['outline_xy']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="800" viewBox="0 0 1280 800">','<rect width="1280" height="800" fill="#f7fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#163547">',
 '<text x="35" y="42" font-size="25">REHBER • PICO-1 devresi / KiCad yerleşim incelemesi</text>',
 '<text x="35" y="77" font-size="18">47 × 41 × 9,85 mm hedefi • 242 parça korunuyor • Üretim PCB’si değildir</text>']
for side,ox in [('F',40),('B',675)]:
 oy=150;s=11
 svg.append(f'<text x="{ox}" y="125" font-size="20">'+('Üst yüz' if side=='F' else 'Alt yüz — üstten izdüşüm')+'</text>')
 svg.append('<polygon points="'+' '.join(f'{ox+x*s},{oy+y*s}' for x,y in poly)+'" fill="#fff" stroke="#30475a" stroke-width="2"/>')
 def rectangle(box,fill,stroke,width=.5,opacity=1):
  x,y,x2,y2=box;return f'<rect x="{ox+x*s:.2f}" y="{oy+y*s:.2f}" width="{(x2-x)*s:.2f}" height="{(y2-y)*s:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"/>'
 for row in r['placements']:
  if row['side']!=side:continue
  ref=row['ref'];box=[v/1000 for v in row['rect']]
  fill='#f5d5a0' if ref in r['candidate_only_refs'] else '#edc6d4' if ref.startswith('CAM_') else '#c3e7dc' if ref in ['U201','C201','C202'] else '#e0e8ed'
  svg.append(rectangle(box,fill,'#536e7a'))
  if ref in r['inside_native_refs']:
   f=fps[ref]
   for q in f.Pads():
    bounds=q.GetBoundingBox();pb=[p.ToMM(v)-100 for v in [bounds.GetLeft(),bounds.GetTop(),bounds.GetRight(),bounds.GetBottom()]]
    svg.append(rectangle(pb,'#b57635','none',0,.8))
  x,y,x2,y2=box
  if x2-x>=3 and y2-y>=2:
   svg.append(f'<text x="{ox+(x+x2)*s/2:.2f}" y="{oy+(y+y2)*s/2+3:.2f}" text-anchor="middle" font-size="9" fill="#082d44">{html.escape(ref)}</text>')
 for sh in r['shadows']:
  if sh['side']==side:svg.append(rectangle([v/1000 for v in sh['rect']],'#e7a1a1','#b62525',.8,.8))
 for pair in check['functional_pairs']:
  ends=[]
  for name in [pair['from'],pair['to']]:
   ref,pin=name.split(':');f=fps[ref]
   if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:break
   q=next(v for v in f.Pads() if v.GetNumber()==pin);ends.append((ox+(p.ToMM(q.GetPosition().x)-100)*s,oy+(p.ToMM(q.GetPosition().y)-100)*s))
  if len(ends)==2:svg.append(f'<line x1="{ends[0][0]:.2f}" y1="{ends[0][1]:.2f}" x2="{ends[1][0]:.2f}" y2="{ends[1][1]:.2f}" stroke="#005f6b" stroke-width="1.5"/>')
lines=[f'{check["inside"]} gerçek footprint içeride; {check["staged"]} dışarıda. Tam devre henüz sığmadı.',
 f'{check["pads_checked"]} pad sınırı; {len(check["functional_pairs"])} pin çifti, 30 güç, 16 kamera ve 6 LTE yakınlık kontrolü geçti.',
 f'Turuncu: {"/".join(r["candidate_only_refs"])} için yalnız rezerv. Kahverengi: gerçek pad çevre kutuları.',
 'Kırmızı: karşı yüz RF/delik rezervi. Çizgiler pin yakınlığını gösterir; bakır yollar değildir.',
 'Tam yükseklik, antenler, bağlantı yolları, kamera/FPC ve 60 g fiziksel olarak doğrulanmadı.']
for i,line in enumerate(lines):svg.append(f'<text x="35" y="{630+i*32}" font-size="17">{html.escape(line)}</text>')
svg.append('</g></svg>');(OUT/'preview.svg').write_text('\n'.join(svg)+'\n');print(OUT/'preview.svg')
