#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Render model reservations and collisions; this is not a KiCad placement."""
from pathlib import Path
import hashlib, html, json
import cairosvg
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit

R = Path(__file__).resolve().parents[2]
B = R / 'hardware/v10/research'
O = B / 'stm32u575-progressive252'
read = lambda f: json.loads(f.read_text())
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
mf = B / 'stm32u575-usb-vbus/full252-problem.json'
hf = O / 'selected-full-hint.json'
m, h = read(mf), read(hf)
a = audit(m, h['placements'])
assert len(a['violations']) == h['independent_collisions']
assert not edge_audit(m, h['placements'])['violations']
entries = {e['ref']: e for e in m['entries']}
boxes = []
for pose in h['placements']:
    opt = entries[pose['ref']]['options'][pose['option']]
    for shadow, members in [(False, opt['members']), (True, opt['shadows'])]:
        for v in members:
            x, y = pose['x'], pose['y']
            boxes.append(dict(ref=v['ref'], entry=pose['ref'], side=v['side'], shadow=shadow,
                              rect=[v['rect'][0]+x, v['rect'][1]+y, v['rect'][2]+x, v['rect'][3]+y]))
assert sum(not b['shadow'] for b in boxes) == 250
overlaps = []
for i, b in enumerate(boxes):
    for c in boxes[:i]:
        if b['side'] != c['side'] or b['entry'] == c['entry']:
            continue
        r, s = b['rect'], c['rect']
        q = [max(r[0], s[0]), max(r[1], s[1]), min(r[2], s[2]), min(r[3], s[3])]
        if q[0] < q[2] and q[1] < q[3]:
            overlaps.append(dict(side=b['side'], rect=q, members=[b['ref'], c['ref']]))
assert len(overlaps) == len(a['violations']) == h['independent_collisions']
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="760" viewBox="0 0 1300 760">',
       '<rect width="1300" height="760" fill="#f7f8fc"/>',
       '<g font-family="sans-serif" fill="#172235">',
       '<text x="35" y="36" font-size="24" font-weight="bold">REHBER · 252 parçalı yerleşim araması</text>',
       f'<text x="35" y="64" font-size="17" fill="#b42318">MODEL TASLAĞI: {len(overlaps)} çakışma · PCB’ye uygulanmadı · tam sığma doğrulanmadı</text>',
       '<text x="35" y="91" font-size="15">Hedef gövde 47 × 41 × 9,85 mm · kordon/toka dahil &lt;=60 g henüz doğrulanmadı</text>']
S = 12
def rect(q, ox, oy, fill, stroke, opacity=1, dash=False):
    x, y, z, t = [v/1000 for v in q]
    return (f'<rect x="{ox+x*S:.3f}" y="{oy+y*S:.3f}" width="{(z-x)*S:.3f}" height="{(t-y)*S:.3f}" '
            f'fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="1"'
            + (' stroke-dasharray="4 3"' if dash else '') + '/>')
polygon = [(23,2),(43,2),(45,4),(45,37),(43,39),(4,39),(2,37),(2,31),(23,31)]
for side, ox in [('F',35),('B',680)]:
    oy = 165
    out.append(f'<text x="{ox}" y="140" font-size="20" font-weight="bold">{"Ön yüz" if side=="F" else "Arka yüz"} · ortak XY ekseni, aynalanmadı</text>')
    out.append('<polygon points="'+' '.join(f'{ox+x*S},{oy+y*S}' for x,y in polygon)+'" fill="#e6edf3" stroke="#23374a" stroke-width="2"/>')
    for x in range(0,48,5):
        out.append(f'<text x="{ox+x*S}" y="{oy-9}" font-size="11" text-anchor="middle">{x}</text>')
    for y in range(0,42,5):
        out.append(f'<text x="{ox-8}" y="{oy+y*S}" font-size="11" text-anchor="end">{y}</text>')
    for b in m['fixed']:
        if b['side'] == side:
            out.append(rect(b['rect'],ox,oy,'#bac4cf','#637285',.6))
            x,y,z,t=[v/1000 for v in b['rect']]
            out.append(f'<text x="{ox+(x+z)/2*S}" y="{oy+(y+t)/2*S}" font-size="10" text-anchor="middle">{html.escape(b["ref"])}</text>')
    for b in boxes:
        if b['side'] != side:
            continue
        out.append(rect(b['rect'],ox,oy,'#a58ac7' if b['shadow'] else '#99c9d4','#705796' if b['shadow'] else '#247789',.45 if b['shadow'] else .75,b['shadow']))
        x,y,z,t=[v/1000 for v in b['rect']]
        # Small passives retain their exact rectangles; label only larger shapes.
        if (z-x)*(t-y)>5:
            out.append(f'<text x="{ox+(x+z)/2*S}" y="{oy+(y+t)/2*S}" font-size="9" text-anchor="middle">{html.escape(b["ref"])}</text>')
    for b in overlaps:
        if b['side'] == side:
            out.append(rect(b['rect'],ox,oy,'#ed4c43','#b42318',.65))
out += ['<text x="35" y="680" font-size="16">Mavi: parça avlusu · mor kesik: karşı yüz rezervi · gri: sabit rezerv · kırmızı: çakışma</text>',
        '<text x="35" y="710" font-size="15">71 pin yakınlığı, 7 elektriksel aralık ve bakır–kenar kuralları geçti. Bu kontroller tam sığma kanıtı değildir.</text>',
        '<text x="35" y="738" font-size="14">197 girdi bağımsız hareket edebilir; 304 parça/rezerv şekli tam tutuldu. Tam sığma henüz doğrulanmadı.</text>',
        '</g></svg>']
P = O / 'preview'
P.mkdir(exist_ok=True)
(P/'full252-hint.svg').write_text('\n'.join(out)+'\n')
cairosvg.svg2png(url=str(P/'full252-hint.svg'),write_to=str(P/'full252-hint.png'))
sources=[Path(__file__),mf,hf,R/'scripts/common/nrf_placement_audit.py',R/'scripts/common/audit_whole_placement.py',R/'scripts/common/edge_placement_constraints.py',P/'full252-hint.svg',P/'full252-hint.png']
(O/'preview-check.json').write_text(json.dumps(dict(status='OVERLAP_HINT_RENDERED' if overlaps else 'MODEL_CANDIDATE_RENDERED',physical_members=250,fixed_product_parts=2,
    total_product_parts=252,overlaps_rendered=len(overlaps),coordinate_view='common XY; back not mirrored',
    KiCad_placement=False,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sources}),indent=2)+'\n')
print('All250 movable members +2 fixed product parts;',len(overlaps),'overlaps rendered; not KiCad placement.')
