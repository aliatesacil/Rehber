#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Dimensioned reservation detail, derived from the actual solver models."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/bootstrap-shift-candidate'
anchor=json.loads((O/'whole-board-cp/audio-layout-anchor.json').read_text())
pose=next(v for v in anchor['placements'] if v['ref']=='U1')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="550" viewBox="0 0 1000 550">',
     '<rect width="1000" height="550" fill="#f5f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#17374b">',
     '<text x="25" y="36" font-size="24">Kamera koridoru ve şarj kondansatörü C1</text>',
     '<text x="25" y="66" font-size="15">Aynı U1 başlangıç konumunda ön yüz rezervleri · tam PCB yerleşimi değildir</text>']
for i,name in enumerate(['audio-wlp-candidate','bootstrap-shift-candidate']):
    d=json.loads((R/'hardware/v10/research'/name/'whole-board-cp/problem.json').read_text())
    option=next(e for e in d['entries'] if e['ref']=='U1')['options'][pose['option']]
    m=next(m for m in option['members'] if m['ref']=='C1')
    rect=[m['rect'][0]+pose['x'],m['rect'][1]+pose['y'],m['rect'][2]+pose['x'],m['rect'][3]+pose['y']]
    camera=next(v for v in d['fixed'] if v['ref']=='CAM_NECK')['rect']
    ox=25+i*495;oy=130;s=.1
    svg.append(f'<rect x="{ox}" y="95" width="475" height="355" rx="9" fill="white" stroke="#cbd5df"/>')
    svg.append(f'<text x="{ox+16}" y="121" font-size="19">{"Önce" if i==0 else "C1: +0,40 mm"}</text>')
    def box(r,fill,stroke):
        a,b,c,e=r;a=max(a,28000);b=max(b,35500);c=min(c,31700);e=min(e,38300)
        return f'<rect x="{ox+25+(a-28000)*s}" y="{oy+(b-35500)*s}" width="{(c-a)*s}" height="{(e-b)*s}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    svg.append(box(camera,'#d9e4ed','#65899e'))
    svg.append(box(rect,'#e8c8ef' if i else '#f8cecc','#893c98' if i else '#b63d39'))
    svg.append(f'<text x="{ox+50}" y="163" font-size="16">Kamera boyun koridoru</text>')
    svg.append(f'<text x="{ox+155}" y="{oy+(rect[1]-35500)*s+55}" font-size="18">C1</text>')
    gap=rect[1]-camera[3]
    svg.append(f'<text x="{ox+16}" y="435" font-size="17">{"0,30 mm örtüşme" if gap<0 else "0,10 mm nominal rezerv aralığı"}</text>')
svg.extend(['<text x="25" y="484" font-size="15">C1 kutusu montaj alanını gösterir; gerçek parça gövdesi değildir. Kamera ve montaj toleransları doğrulanmadı.</text>',
            '<text x="25" y="512" font-size="15">Karşı yüzdeki U1 bağlantıları, geçiş delikleri ve bakır yolların uygulanabilirliği ayrıca çözülmelidir.</text>',
            '</g></svg>'])
(O/'preview').mkdir(exist_ok=True)
(O/'preview/bootstrap-camera.svg').write_text('\n'.join(svg))
print(O/'preview/bootstrap-camera.svg')
