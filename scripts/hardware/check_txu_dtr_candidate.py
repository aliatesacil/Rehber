#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Inspect KiCad's actual copper/paste polygons, not just generator inputs."""
from pathlib import Path
from itertools import combinations
import hashlib
import json
import math
import pcbnew as p

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'hardware/v10/research/txu-dtr-candidate'
NAME = 'TI_DTR0012A_TXU0104_REFERENCE_ONLY'
fp = p.FootprintLoad(str(OUT/'RehberCandidates.pretty'),NAME)
assert fp
copper = {}; paste = []; pads = list(fp.Pads())
assert len(pads) == 24
def polygon(pad,layer):
    shape = pad.GetEffectivePolygon(layer)
    assert shape.OutlineCount() == 1
    ring = shape.Outline(0)
    points = [(p.ToMM(ring.CPoint(i).x),p.ToMM(ring.CPoint(i).y)) for i in range(ring.PointCount())]
    assert len(points) > 20
    assert abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(points,points[1:]+points[:1])))/2 > .02
    assert ring.PointInside(pad.GetPosition()), 'Custom-pad anchor protrudes outside reference land'
    return points
for pad in pads:
    if pad.GetNumber():
        assert pad.IsOnLayer(p.F_Cu) and pad.IsOnLayer(p.F_Mask) and not pad.IsOnLayer(p.F_Paste)
        assert pad.GetNumber() not in copper
        copper[pad.GetNumber()] = polygon(pad,p.F_Cu)
    else:
        assert pad.IsOnLayer(p.F_Paste) and not pad.IsOnLayer(p.F_Cu) and not pad.IsOnLayer(p.F_Mask)
        paste.append(polygon(pad,p.F_Paste))
assert set(copper) == {str(n) for n in range(1,13)} and len(paste) == 12

def point_distance(q,a,b):
    d = [b[k]-a[k] for k in (0,1)]
    t = max(0,min(1,sum((q[k]-a[k])*d[k] for k in (0,1))/sum(z*z for z in d)))
    return math.dist(q,[a[k]+t*d[k] for k in (0,1)])
def separation(a,b):
    return min(point_distance(q,r,s) for x,y in ((a,b),(b,a))
               for q in x for r,s in zip(y,y[1:]+y[:1]))
gaps = sorted((separation(a,b),n,m) for (n,a),(m,b) in combinations(copper.items(),2))
assert gaps[0][0] > .15
paste_gap = min(separation(a,b) for a,b in combinations(paste,2))
assert paste_gap > .15
# Independent top-view order check. Paste pads must have no electrical number.
for n,xsign,ysign in [(1,-1,-1),(5,-1,1),(7,1,1),(11,1,-1)]:
    point = next(pad.GetPosition() for pad in pads if pad.GetNumber()==str(n))
    assert point.x*xsign>0 and point.y*ysign>0
allpoints = [q for ps in copper.values() for q in ps]
bounds = [min(q[k] for q in allpoints) for k in (0,1)]+[max(q[k] for q in allpoints) for k in (0,1)]
assert 1.39 < bounds[2]-bounds[0] < 1.42 and 2.09 < bounds[3]-bounds[1] < 2.12
assert max(abs(q[0]) for q in allpoints)+.25 < .975
assert max(abs(q[1]) for q in allpoints)+.25 < 1.325

# Verify the standalone board really retained the library's polygons/pin order.
board = p.LoadBoard(str(OUT/'txu-dtr-review.kicad_pcb'))
review = list(board.GetFootprints()); assert len(review)==1
for pad in review[0].Pads():
    if not pad.GetNumber(): continue
    actual = polygon(pad,p.F_Cu)
    translated = [(round(x-100,6),round(y-100,6)) for x,y in actual]
    assert set(translated)=={(round(x,6),round(y,6)) for x,y in copper[pad.GetNumber()]}

result = dict(passed=True,scope='Reference footprint geometry and standalone KiCad serialization only',
              source='TI SCES937B DTR0012A 4226527/B; copper page41, stencil page42',
              pins=12,separate_unnumbered_paste_apertures=12,
              minimum_copper_gap_mm=round(gaps[0][0],6),closest_pins=list(gaps[0][1:]),
              minimum_paste_gap_mm=round(paste_gap,6),copper_bounds_mm=bounds,
              candidate_courtyard_mm=[1.95,2.65],solder_mask_expansion_mm=.025,
              candidate_body_nominal_mm=[1,1.7],candidate_body_max_mm=[1.1,1.8,.4],
              active_RUT_body_nominal_mm=[1.7,2],active_RUT_max_height_mm=.55,
              four_parts_nominal_body_saving_mm2=6.8,
              active_BOM_or_PCB_changed=False,manufacturer_CAD_verified=False,
              assembly_approved=False,full_placement_proven=False,physical_test=False,
              caveat='Vector drawing trace includes drawing quantization; not dimension-certified manufacturing artwork.')
active = ROOT/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
result['active_board_sha256'] = hashlib.sha256(active.read_bytes()).hexdigest()
(OUT/'geometry-check.json').write_text(json.dumps(result,indent=2)+'\n')

# Render the geometry read back from KiCad for human review.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="760" viewBox="0 0 1100 760">',
       '<rect width="1100" height="760" fill="#f5f7fa"/>',
       '<g font-family="sans-serif" fill="#102334">',
       '<text x="40" y="44" font-size="26">TXU0104DTRR · KiCad aday ayak izi</text>',
       '<text x="40" y="75" font-size="16">Üstten görünüm · mavi: bakır · kırmızı: ayrı lehim pastası</text>',
       '<text x="40" y="105" font-size="16">Üretim onayı yok; etkin PCB ve malzeme listesi değişmedi.</text>']
def screen(q): return (330+q[0]*205,405+q[1]*205)
for ps in copper.values():
    points = ' '.join(f'{x:.3f},{y:.3f}' for x,y in map(screen,ps))
    svg.append(f'<polygon points="{points}" fill="#b9ddf4" stroke="#087ac1" stroke-width="1.5"/>')
for ps in paste:
    points = ' '.join(f'{x:.3f},{y:.3f}' for x,y in map(screen,ps))
    svg.append(f'<polygon points="{points}" fill="none" stroke="#c82837" stroke-width="1.5"/>')
for pad in pads:
    if not pad.GetNumber():continue
    x,y = screen((p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)))
    svg.append(f'<text x="{x:.2f}" y="{y+5:.2f}" text-anchor="middle" font-size="14">{pad.GetNumber()}</text>')
for i,text in enumerate(['Gövde: 1 × 1,7 mm; azami yükseklik 0,4 mm',
                         '12 elektrik pedi + 12 ayrı pasta açıklığı',
                         f'En küçük bakır aralığı: {gaps[0][0]:.3f} mm',
                         'Kartın mevcut 0,15 mm kuralı korunabilir.',
                         'Dört parçanın gövde alanı kazancı: 6,8 mm²',
                         'Bu değer bütün kartın alan kazancı değildir.',
                         'Kaynak: TI SCES937B, DTR0012A',
                         '4226527/B · sayfa 41–42 · ölçek 40:1',
                         'Çizim izi, üretici onaylı CAD yerine geçmez.']):
    svg.append(f'<text x="580" y="{215+i*40}" font-size="17">{text}</text>')
svg.extend(['<text x="40" y="712" font-size="16">47 × 41 × 9,85 mm / en fazla 60 g: tam yerleşim ve fiziksel doğrulama tamamlanmadı.</text>','</g></svg>'])
(OUT/'preview.svg').write_text('\n'.join(svg)+'\n')
print(json.dumps(result,indent=2))
