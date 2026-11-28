#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Whole-BOM XY screening. Bounding boxes/raster free area do not prove packing."""
from pathlib import Path
from collections import defaultdict
import csv, hashlib, html, json, math
import numpy as np
import pcbnew as p

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research'
board_path=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
b=p.LoadBoard(str(board_path))
design=json.loads((root/'hardware/v10/electrical/design.json').read_text())
parts={a['ref']:a for a in design}
placed=json.loads((root/'hardware/v10/electrical/placement.json').read_text())['placements']
mech=json.loads((root/'mechanical/v11/interface.json').read_text())
outline=mech['board']['outline_xy']
area=abs(sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(outline,outline[1:]+outline[:1])))/2
rows=[]; obstacles={'F':[],'B':[]}
for f in b.GetFootprints():
    ref=f.GetReference(); side='B' if f.GetLayer()==p.B_Cu else 'F'
    layer=p.B_CrtYd if side=='B' else p.F_CrtYd
    boxes=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
    assert boxes, (ref,'missing courtyard: cannot silently assign zero area')
    rect=[p.ToMM(min(q.GetLeft() for q in boxes))-100,p.ToMM(min(q.GetTop() for q in boxes))-100,
          p.ToMM(max(q.GetRight() for q in boxes))-100,p.ToMM(max(q.GetBottom() for q in boxes))-100]
    w,h=rect[2]-rect[0],rect[3]-rect[1]
    row=dict(ref=ref,value=f.GetValue(),group=parts[ref].get('group','control'),
             footprint=str(f.GetFPID().GetLibItemName()),placed=ref in placed,
             placed_side=side if ref in placed else None,DNP=bool(parts[ref].get('dnp')),
             exclude_from_BOM=bool(parts[ref].get('exclude_from_bom')),
             courtyard_bbox_width_mm=round(w,5),courtyard_bbox_height_mm=round(h,5),
             courtyard_bbox_area_mm2=round(w*h,6))
    rows.append(row)
    if ref in placed:obstacles[side].append(dict(ref=ref,rect=rect,kind='placed courtyard'))
for a in mech['items']:
    x,y,z=a['origin'];w,h,t=a['size']
    side='F' if z>=3.2-1e-6 else 'B' if z+t<=2.6+1e-6 else None
    if side:obstacles[side].append(dict(ref=a['ref'],rect=[x,y,x+w,y+h],kind='mechanical body or reservation'))

# Cell centres, not inclusive pixel edges. Round footprints outward for searches.
step=.05; xs=np.arange(step/2,47,step);ys=np.arange(step/2,41,step)
X,Y=np.meshgrid(xs,ys);inside=np.zeros(X.shape,dtype=bool)
for (ax,ay),(cx,cy) in zip(outline,outline[1:]+outline[:1]):
    if ay!=cy:inside^=((ay>Y)!=(cy>Y)) & (X<(cx-ax)*(Y-ay)/(cy-ay)+ax)
free={};integrals={};statistics={}
for side,items in obstacles.items():
    occupied=np.zeros(X.shape,dtype=bool)
    for a in items:
        x,y,x2,y2=a['rect'];occupied|=(X>=x)&(X<=x2)&(Y>=y)&(Y<=y2)
    free[side]=inside&~occupied
    integrals[side]=np.pad((~free[side]).astype(np.int32),((1,0),(1,0))).cumsum(0).cumsum(1)
    statistics[side]=dict(occupied_union_inside_board_mm2=round(float((inside&occupied).sum()*step**2),3),
                          free_xy_screening_area_mm2=round(float(free[side].sum()*step**2),3))
cache={}
def individual_search(w,h,side):
    key=(w,h,side)
    if key in cache:return cache[key]
    counts=[];examples=[]
    for angle,(width,height) in enumerate([(w,h),(h,w)]):
        wi,hi=math.ceil(width/step),math.ceil(height/step);ii=integrals[side]
        if hi>=ii.shape[0] or wi>=ii.shape[1]:counts.append(0);continue
        sums=ii[hi:,wi:]-ii[:-hi,wi:]-ii[hi:,:-wi]+ii[:-hi,:-wi]
        iy,ix=np.where(sums==0);counts.append(len(ix))
        for x,y in zip(ix[:1],iy[:1]):examples.append(dict(center_mm=[round((x+wi/2)*step,3),round((y+hi/2)*step,3)],angle_deg=angle*90))
    result=dict(sampled_positions=sum(counts),examples=examples)
    cache[key]=result;return result

for a in rows:
    if a['placed']:continue
    a['individual_XY_search']={side:individual_search(a['courtyard_bbox_width_mm'],a['courtyard_bbox_height_mm'],side) for side in ('F','B')}
groups=defaultdict(lambda:dict(count=0,unplaced=0,area_mm2=0.0,unplaced_area_mm2=0.0))
for a in rows:
    g=groups[a['group']];g['count']+=1;g['area_mm2']+=a['courtyard_bbox_area_mm2']
    if not a['placed']:g['unplaced']+=1;g['unplaced_area_mm2']+=a['courtyard_bbox_area_mm2']
missing=[a['ref'] for a in design if not a['footprint']]
unplaced=sorted([a for a in rows if not a['placed']],key=lambda a:a['courtyard_bbox_area_mm2'],reverse=True)
no_candidate=[a['ref'] for a in unplaced if not any(v['sampled_positions'] for v in a['individual_XY_search'].values())]
report=dict(scope='Conservative whole-BOM courtyard-bounding-box and fixed CAD XY screening; not a placement proof',
            board_sha256=hashlib.sha256(board_path.read_bytes()).hexdigest(),body_mm=mech['body_mm'],
            board_area_per_face_mm2=area,total_two_face_geometric_area_mm2=2*area,
            footprint_count=len(rows),placed_count=len(placed),unplaced_count=len(unplaced),missing_footprints=missing,
            sum_courtyard_bounding_boxes_mm2=round(sum(a['courtyard_bbox_area_mm2'] for a in rows),3),
            unplaced_courtyard_bounding_boxes_mm2=round(sum(a['courtyard_bbox_area_mm2'] for a in unplaced),3),
            grid_mm=step,sampled_board_area_per_face_mm2=round(float(inside.sum()*step**2),3),
            fixed_placement_and_CAD_XY=statistics,by_group=groups,
            no_individual_candidate_on_either_face_under_this_screen=no_candidate,
            largest_unplaced=unplaced[:15],all_footprints=rows,
            fit_proven=False,physical_impossibility_proven=False,PCB_modified=False,
            limitations=['Courtyard rectangles include stroke thickness; sums overestimate nonrectangular shapes and do not allow assembly courtyard overhang',
                         'Free area uses unions, so overlapping CAD and placed courtyard allocations are not double-counted',
                         'Unplaced LS401 speaker shares its SPK mechanical reservation; search currently treats that reservation as occupied, not an automatic acceptance or rejection',
                         'Unplaced audio/RF parts can eventually use their own AREA reservations; this conservative search does not assign those groups',
                         'Both sides are searched geometrically; connector orientation, height, contacts and service access can disallow apparent candidates',
                         'Candidates are independent and compete for the same space; no joint packing is claimed',
                         'Battery FPC and supports are height-dependent; projections are not counted as blanket exclusion, so searches can be false positives',
                         'Routing, optical access, shielding, antenna performance, terminations and enclosure tolerances are not captured',
                         'Missing J1/J202 footprints and unmodeled full component heights prevent any complete-fit claim'])
(out/'whole-board-packing.json').write_text(json.dumps(report,indent=2)+'\n')
with (out/'whole-board-inventory.csv').open('w',newline='') as f:
    fields=[k for k in rows[0] if k!='individual_XY_search'];writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(sorted(rows,key=lambda a:a['ref']))

# Code-native plot of current occupancy. Actual board is never edited.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="990" viewBox="0 0 1280 990">',
     '<rect width="1280" height="990" fill="#f7fafc"/>',
     '<g font-family="DejaVu Sans,sans-serif" fill="#19394b">',
     '<text x="40" y="48" font-size="28">REHBER • Tüm parça listesi için alan incelemesi</text>',
     '<text x="40" y="84" font-size="19">47 × 41 × 9,85 mm kasa • yerleşmiş parça + mekanik hacim izdüşümleri</text>']
for k,side in enumerate(('F','B')):
    ox=45+625*k;oy=160;scale=11.7
    svg.append(f'<text x="{ox}" y="130" font-size="23">{"Üst yüz" if side=="F" else "Alt yüz"}</text>')
    points=' '.join(f'{ox+x*scale},{oy+y*scale}' for x,y in outline)
    svg.append(f'<defs><clipPath id="clip{side}"><polygon points="{points}"/></clipPath></defs>')
    svg.append(f'<polygon points="{points}" fill="#fff" stroke="#274655" stroke-width="2"/>')
    svg.append(f'<g clip-path="url(#clip{side})">')
    for a in sorted(obstacles[side],key=lambda a:a['kind']=='placed courtyard'):
        x,y,x2,y2=a['rect'];color='#d7b8ee' if a['kind']=='placed courtyard' else '#7bc3d3'
        svg.append(f'<rect x="{ox+x*scale:.2f}" y="{oy+y*scale:.2f}" width="{(x2-x)*scale:.2f}" height="{(y2-y)*scale:.2f}" fill="{color}" fill-opacity=".55" stroke="#56656b" stroke-width=".5"/>')
        if a['ref'] in ('U601','U201','CAM','SPK','BATCONN','RF','AUDIO','U604'):
            svg.append(f'<text x="{ox+(x+.2)*scale:.2f}" y="{oy+(y+1)*scale:.2f}" font-size="11">{html.escape(a["ref"])}</text>')
    svg.append('</g>')
    svg.append(f'<text x="{ox}" y="684" font-size="18">Boş XY alanı: {statistics[side]["free_xy_screening_area_mm2"]:.1f} mm²</text>')
svg += [f'<text x="40" y="742" font-size="20">{len(rows)} footprint / {len(placed)} aday konum / {len(unplaced)} dışarıda / {len(missing)} footprint eksik</text>',
        f'<text x="40" y="778" font-size="19">Montaj kutuları toplamı: {report["sum_courtyard_bounding_boxes_mm2"]:.1f} mm² • iki yüz geometrik alanı: {2*area:.1f} mm²</text>',
        '<text x="40" y="814" font-size="18">Mor: yerleşmiş montaj alanı. Mavi: gövde veya ayrılmış hacmin XY izdüşümü.</text>',
        '<text x="40" y="850" font-size="18">Kamera / hoparlör / pil soketi, mevcut üst yüz boşluğunu güçlü biçimde sınırlar.</text>',
        '<text x="40" y="900" font-size="17">Bu toplamlar sığma veya sığmama kanıtı değildir; montaj taşması ve hacim paylaşımı ayrıca incelenir.</text>',
        '<text x="40" y="932" font-size="17">Boş görünen yerler yükseklik, batarya şeridi, yollar, servis ve antenler için onaylanmış değildir.</text>',
        '</g></svg>']
(out/'whole-board-packing.svg').write_text('\n'.join(svg))
print(json.dumps({k:v for k,v in report.items() if k not in ('all_footprints','largest_unplaced','by_group','limitations')},indent=2))
