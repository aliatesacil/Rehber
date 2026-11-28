#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Camera connector area/relocation screen; does not modify the active circuit."""
from pathlib import Path
import contextlib, hashlib, io, json, runpy, math, html
import numpy as np
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research'
# Reuse the actual board/courtyard extraction, preserving its own report scope.
with contextlib.redirect_stdout(io.StringIO()):
    env=runpy.run_path(str(root/'scripts/hardware/analyze_v10_packing.py'))
before=env['report']['board_sha256']
fixed={'MCU','LTE','CAM','SPK','BATCONN','RF','AUDIO','GNSS','ESIM'}
outline=env['outline']

def inside_poly(x,y):
    result=np.zeros(np.broadcast_shapes(np.shape(x),np.shape(y)),dtype=bool)
    for (ax,ay),(bx,by) in zip(outline,outline[1:]+outline[:1]):
        if ay!=by:result^=((ay>y)!=(by>y))&(x<(bx-ax)*(y-ay)/(by-ay)+ax)
    return result

def relocation_search(width,height):
    candidates=[]
    for side in ('F','B'):
        obstacles=env['obstacles'][side]
        for angle,(w,h) in enumerate(((width,height),(height,width))):
            xx,yy=np.meshgrid(np.arange(.5,47-w,.25),np.arange(.5,41-h,.25))
            x,y=xx.ravel(),yy.ravel();valid=np.ones(x.shape,dtype=bool)
            # Perimeter samples handle the re-entrant L corner. This raster
            # screening has no copper edge/assembly clearance qualification.
            for dx in np.arange(0,w+.05,.05):
                valid &= inside_poly(x+min(dx,w),y+.001)&inside_poly(x+min(dx,w),y+h-.001)
            for dy in np.arange(0,h+.05,.05):
                valid &= inside_poly(x+.001,y+min(dy,h))&inside_poly(x+w-.001,y+min(dy,h))
            refs=[]; bodies=[]; intersects=[]; area=np.zeros(x.shape)
            for ob in obstacles:
                a,b,c,d=ob['rect'];iw=np.maximum(0,np.minimum(x+w,c)-np.maximum(x,a));ih=np.maximum(0,np.minimum(y+h,d)-np.maximum(y,b));hit=(iw>1e-6)&(ih>1e-6)
                if ob['kind']!='placed courtyard' and ob['ref'] in fixed:valid &= ~hit
                elif ob['kind']=='placed courtyard':refs.append(ob['ref']);intersects.append(hit);area+=iw*ih
                else:bodies.append((ob['ref'],hit))
            hits=np.array(intersects);counts=hits.sum(0)
            indexes=np.where(valid)[0]
            # Rank part count first, then overlapped courtyard area. This is
            # not a routing-cost optimizer or evidence that those parts can move.
            for i in sorted(indexes,key=lambda i:(counts[i],area[i]))[:200]:
                candidates.append(dict(side=side,angle_deg=angle*90,origin_mm=[float(x[i]),float(y[i])],size_mm=[w,h],center_mm=[round(float(x[i]+w/2),3),round(float(y[i]+h/2),3)],overlapping_placed_refs=[ref for ref,hit in zip(refs,hits) if hit[i]],overlapping_CAD_refs=[ref for ref,hit in bodies if hit[i]],overlapping_courtyard_area_sum_mm2=round(float(area[i]),3),count=int(counts[i])))
    result=[]
    for a in sorted(candidates,key=lambda a:(a['count'],a['overlapping_courtyard_area_sum_mm2'])):
        if any(a['side']==b['side'] and math.dist(a['center_mm'],b['center_mm'])<3 for b in result):continue
        result.append(a)
        if len(result)==8:break
    return result

# Independent exact rectangle containment for this particular chamfered L.
# Unlike the search perimeter raster, these inequalities have no grid error.
assert outline==[[23,2],[43,2],[45,4],[45,37],[43,39],[4,39],[2,37],[2,31],[23,31]]
def verify_option(a):
    x,y=a['origin_mm'];w,h=a['size_mm']
    assert x>=2 and y>=2 and x+w<=45 and y+h<=39
    assert x>=23 or y>=31
    assert x+w-y<=41 and x+w+y+h<=82 and y+h-x<=35
    overlapping=[]
    for ob in env['obstacles'][a['side']]:
        l,t,r,b=ob['rect']
        hit=min(x+w,r)>max(x,l)+1e-6 and min(y+h,b)>max(y,t)+1e-6
        if ob['kind']=='placed courtyard' and hit:overlapping.append(ob['ref'])
        if ob['kind']!='placed courtyard' and ob['ref'] in fixed:assert not hit
    assert sorted(overlapping)==sorted(a['overlapping_placed_refs'])

cases=[]
for label,w,h in [('nominal body ONLY',14,3.8),('assumed assembly box',14.8,4.3),('box plus assumed 2.5mm cable access',14.8,6.8)]:
    cases.append(dict(label=label,dimensions_mm=[w,h],independent_unmodified_layout_search={side:env['individual_search'](w,h,side) for side in ('F','B')},relocation_options=relocation_search(w,h)))
for case in cases:
    for option in case['relocation_options']:verify_option(option)
old_area=next(a['courtyard_bbox_area_mm2'] for a in env['rows'] if a['ref']=='J701')
report=dict(scope='FH34SRJ camera connector compactness and required relocation; candidate only',board_sha256=before,mechanical_revision='v11',body_mm=[47,41,9.85],candidate='FH34SRJ-24S-0.5SH(50)',active_J701_changed=False,candidate_approved=False,whole_device_fit=False,grid_mm=.25,independent_exact_containment_check=True,fixed_CAD_reservations=sorted(fixed),assumed_closed_assembly_box_mm=[14.8,4.3,1.2],assumed_cable_access_extension_mm=2.5,old_J701_courtyard_box_mm2=old_area,assumed_new_assembly_box_mm2=round(14.8*4.3,3),assumed_box_area_reduction_percent=round((1-14.8*4.3/old_area)*100,2),cases=cases,limitations=['Body-only test ignores solder lands and tolerances; never use it as placement approval','14.8x4.3x1.2 box includes assumed assembly allowances; exact customer drawing and land pin1 require review','Access extension is an engineering placeholder, not a manufacturer bend-radius guarantee','Relocation ranking counts intersected existing footprints, then summed courtyard overlap; CAD bodies and copper routing must also move','Fixed reservations are held in place only for this search; changing them can change the answer','Cable contact side, pin reversal, exposed length, stiffener and camera-tail exit are unverified','Battery FPC/support, PCB vias/tracks, open latch tool access and final case tolerances not verified by XY search'])
assert hashlib.sha256(env['board_path'].read_bytes()).hexdigest()==before
(out/'camera-connector-fit.json').write_text(json.dumps(report,indent=2)+'\n')
# Human-readable, code-native overview of the best closed-box relocation option.
option=cases[1]['relocation_options'][0]
side=option['side'];scale=14;ox=45;oy=150
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1380" height="870" viewBox="0 0 1380 870">','<rect width="1380" height="870" fill="#f6f8fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#183848">','<text x="40" y="45" font-size="28">REHBER • Kamera bağlantısına yer açma incelemesi</text>','<text x="40" y="83" font-size="20">FH34SRJ adayı • elektrik PCB’sine uygulanmadı • tam uyum kanıtı değildir</text>']
points=' '.join(f'{ox+x*scale},{oy+y*scale}' for x,y in outline)
svg.append(f'<polygon points="{points}" fill="white" stroke="#314a54" stroke-width="2"/>')
for a in env['obstacles'][side]:
    x,y,x2,y2=a['rect'];color='#ef9d94' if a['ref'] in option['overlapping_placed_refs'] else '#c7d9e7'
    svg.append(f'<rect x="{ox+x*scale:.2f}" y="{oy+y*scale:.2f}" width="{(x2-x)*scale:.2f}" height="{(y2-y)*scale:.2f}" fill="{color}" opacity=".45" stroke="#80929d" stroke-width=".5"/>')
x,y=option['origin_mm'];w,h=option['size_mm']
svg.append(f'<rect x="{ox+x*scale}" y="{oy+y*scale}" width="{w*scale}" height="{h*scale}" fill="#e7b23d" fill-opacity=".25" stroke="#ac6805" stroke-width="3" stroke-dasharray="7 4"/>')
lines=[f'Gösterilen yüz: {"alt" if side=="B" else "üst"} • kapalı montaj kutusu adayı',f'Kutu: 14,8 × 4,3 mm • yükseklik tahsisi: 1,2 mm',f'Merkez: {option["center_mm"][0]:g}, {option["center_mm"][1]:g} mm',f'Çakışan yerleşmiş parça: {option["count"]}',', '.join(option['overlapping_placed_refs'][:6]),', '.join(option['overlapping_placed_refs'][6:]),'Sarı kesikli alan yeni soket için inceleme alanıdır.','Kırmızı parçalar mevcut konumlarında çakışır.','Bu parçaların taşınabileceği henüz kanıtlanmadı.','','Mevcut J701: 137,4 mm² montaj kutusu','Yeni aday kutusu: 63,6 mm² (varsayımsal)','Kablo ve kilit erişimi ayrıca alan ister.','','Kamera kablosu / pin1 yönü / büküm yolu açık.','Bakır yollar ve via’lar bu taramada çözülmedi.']
for i,line in enumerate(lines):svg.append(f'<text x="740" y="{155+i*33}" font-size="18">{html.escape(line)}</text>')
svg+=['<text x="40" y="825" font-size="18">47 × 41 × 9,85 mm hedefi korunur. Devre, gerçek ağırlık ve çalışma süresi henüz doğrulanmadı.</text>','</g></svg>']
(out/'camera-connector-fit.svg').write_text('\n'.join(svg))
print(json.dumps(dict(candidate=report['candidate'],cases=[dict(label=c['label'],zero_move_candidates={side:v['sampled_positions'] for side,v in c['independent_unmodified_layout_search'].items()},best_relocation=c['relocation_options'][:1]) for c in cases]),indent=2))
