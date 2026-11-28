#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit actual switch XY against existing case caps. Diagnostic, not a plunger design."""
from pathlib import Path
import hashlib,json,math,re
import pcbnew as pcb
R=Path(__file__).resolve().parents[2]
O=R/'mechanical/v11/button-interface';O.mkdir(exist_ok=True)
boardfile=R/'hardware/v10/research/camera3660-coherent-candidate/rehber-pico1.kicad_pcb'
interface=R/'mechanical/v11/interface.json';case=R/'mechanical/v11/rehber_mini.scad'
d=json.loads(interface.read_text());source=case.read_text()
# Do not silently analyse stale hardcoded case button geometry.
assert 'for(y=[8,17])' in source and 'translate([12,y,9.25+explode])button()' in source
assert 'module button(){cylinder(d=5,h=.6);}' in source
assert 'for(y=[8,17])translate([12,y,-.1])cylinder(d=5.2,h=1.2);' in source
assert d['body_mm']==[47,41,9.85] and d['board']['z']==2.6 and d['board']['thickness']==.6
b=pcb.LoadBoard(str(boardfile));before=hashlib.sha256(boardfile.read_bytes()).hexdigest()
fp={f.GetReference():f for f in b.GetFootprints()};poly=d['board']['outline_xy']
def inside(x,y):
 c=False
 for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
  if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:c=not c
 return c
# Native outline datum was chosen by build_v11_fit.py; read it back too.
native_edges={(round(pcb.ToMM(g.GetStart().x)-100,6),round(pcb.ToMM(g.GetStart().y)-100,6)) for g in b.GetDrawings() if isinstance(g,pcb.PCB_SHAPE) and g.GetLayer()==pcb.Edge_Cuts}
assert set(map(tuple,poly))==native_edges,(native_edges,poly)
window=d['cover']; wx,wy,wz=window['window_origin_mm'];ww,wh,wd=window['window_size_mm']
def circle_rect(cx,cy,r,x,y,w,h):
 return math.hypot(cx-max(x,min(cx,x+w)),cy-max(y,min(cy,y+h)))<r
rows=[]
for ref,cy in [('SW201',8),('SW202',17)]:
 f=fp[ref];assert f.GetLayer()==pcb.F_Cu and 'EVPBB' in f.GetValue()
 x=round(pcb.ToMM(f.GetPosition().x)-100,6);y=round(pcb.ToMM(f.GetPosition().y)-100,6)
 conflicts=[]
 for v in d['items']:
  ox,oy,oz=v['origin'];w,h,z=v['size']
  if circle_rect(12,cy,.5,ox,oy,w,h) and min(9.25,oz+z)>max(3.8,oz):conflicts.append(v['ref'])
 rows.append({'ref':ref,'native_case_xy_mm':[x,y],'angle_deg':f.GetOrientationDegrees(),
  'case_cap_xy_mm':[12,cy],'cap_diameter_mm':5,'hole_diameter_mm':5.2,
  'axis_offset_mm':round(math.hypot(x-12,y-cy),6),'cap_axis_over_PCB':inside(12,cy),
  'switch_axis_over_PCB':inside(x,y),'nominal_axes_coincident':math.isclose(x,12,abs_tol=1e-6) and math.isclose(y,cy,abs_tol=1e-6),
  'straight_cap_axis_swept_d1_z3p8_to9p25_conflicts_coarse_model':conflicts,
  'same_d5_cap_at_native_switch_intersects_current_window_XY':circle_rect(x,y,2.5,wx,wy,ww,wh)})
# Worst-case screen with ONLY switch-height tolerance; not a complete production stack.
# A hypothetical rigid tip .03 above nominal switch and .11 external movement.
nominal_tip=3.2+.5+.03
samples=[]
for h in [.4,.5,.6]:
 gap=nominal_tip-(3.2+h);samples.append({'height_mm':h,'released_gap_mm':round(gap,6),'after_0p11_movement_switch_compression_mm':round(.11-gap,6),'released_preload':gap<0,'nominal_0p08_actuation_reached':.11-gap>=.08-1e-9})
report={'scope':'Native switch/case registration and rigid-link screen; current PCB staged, coarse battery/camera model; not a feasible final placement',
 'body_mm':d['body_mm'],'native_PCB_origin_mm':[100,100],'switches':rows,
 'rigid_link_screen':{'switch_height_nominal_mm':.5,'switch_height_tolerance_mm':.1,'switch_nominal_travel_mm':.08,'travel_tolerance_and_allowed_overtravel_known':False,'other_tolerances_included':False,'hypothetical_tip_z_mm':nominal_tip,'hypothetical_external_travel_mm':.11,'samples':samples,'minimum_required_external_travel_with_0p03_minimum_rest_gap_mm':.31,'worst_case_switch_compression_at_that_travel_mm':.28,'safe_overtravel_proven':False},
 'current_cap_switch_alignment_pass':all(r['nominal_axes_coincident'] and r['cap_axis_over_PCB'] for r in rows),'actuator_qualified':False,'full_fit_proven':False,'PCB_geometry_changed':False,
 'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [boardfile,interface,case,R/'scripts/mechanical/check_v11_button_reach.py',R/'hardware/v10/research/tactile-evpbb-candidate/sources/panasonic-evpbb.pdf']}}
(O/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
# Review PCB preserves all footprints/nets/tracks. Add only explicit diagnostic drawings.
def point(x,y):return pcb.VECTOR2I(pcb.FromMM(100+x),pcb.FromMM(100+y))
def line(a,z):
 s=pcb.PCB_SHAPE();s.SetShape(pcb.SHAPE_T_SEGMENT);s.SetStart(point(*a));s.SetEnd(point(*z));s.SetWidth(pcb.FromMM(.15));s.SetLayer(pcb.Eco2_User);b.Add(s)
for r in rows:
 for xy in [r['case_cap_xy_mm'],r['native_case_xy_mm']]:
  s=pcb.PCB_SHAPE();s.SetShape(pcb.SHAPE_T_CIRCLE);s.SetCenter(point(*xy));s.SetEnd(point(xy[0]+2.5,xy[1]));s.SetWidth(pcb.FromMM(.15));s.SetLayer(pcb.Eco2_User);b.Add(s)
 line(r['case_cap_xy_mm'],r['native_case_xy_mm'])
 t=pcb.PCB_TEXT(b);t.SetText(r['ref']+' cap offset '+str(r['axis_offset_mm'])+' mm');t.SetPosition(point(12,r['case_cap_xy_mm'][1]-3.5));t.SetTextSize(pcb.VECTOR2I(pcb.FromMM(.65),pcb.FromMM(.65)));t.SetTextThickness(pcb.FromMM(.1));t.SetLayer(pcb.Eco2_User);b.Add(t)
p=O/'button-registration-review.kicad_pcb';pcb.SaveBoard(str(p),b)
rb=pcb.LoadBoard(str(p));rf={f.GetReference():f for f in rb.GetFootprints()}
assert len(rf)==len(fp)==241
for ref,f in fp.items():
 g=rf[ref];assert tuple(f.GetPosition())==tuple(g.GetPosition()) and f.GetOrientationDegrees()==g.GetOrientationDegrees()
 assert sorted((p.GetNumber(),p.GetNetname(),tuple(p.GetPosition())) for p in f.Pads())==sorted((p.GetNumber(),p.GetNetname(),tuple(p.GetPosition())) for p in g.Pads())
assert hashlib.sha256(boardfile.read_bytes()).hexdigest()==before
# 3D overlay: assembly envelopes use maximum switch height; towers show requested direct paths.
sc=['// Diagnostic from native PCB. NOT printable actuators or qualified assembly.','$fn=64;part="switches";']
sc.append('module switches(){')
for r in rows:
 x,y=r['native_case_xy_mm'];a=r['angle_deg'];sc.append(f'translate([{x},{y},3.2])rotate([0,0,{-a}])translate([-1.6,-.95,0])cube([3.2,1.9,.6]);')
sc.append('}')
sc.append('module direct_paths(){')
for r in rows:
 x,y=r['native_case_xy_mm'];sc.append(f'translate([{x},{y},3.8])cylinder(d=1,h=5.45); translate([{x},{y},9.25])cylinder(d=5,h=.6);')
sc.extend(['}','if(part=="switches")switches();','if(part=="direct_paths")direct_paths();'])
(O/'registration.scad').write_text('\n'.join(sc)+'\n')
# Original vector drawing, not a manufacturer illustration.
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="740" viewBox="0 0 1200 740">','<rect width="1200" height="740" fill="#f5f7fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#17334c">','<text x="35" y="40" font-size="25">Kasa düğmeleri ↔ gerçek KiCad anahtarları</text>','<text x="35" y="70" font-size="17">47 × 41 × 9,85 mm hedefi • mevcut konumlar hizalı değil</text>','<g transform="translate(45 100) scale(12)">','<rect x="0" y="0" width="47" height="41" rx="5" fill="#e5eaf0" stroke="#789" stroke-width=".15"/>',f'<polygon points="'+ ' '.join(f'{x},{y}' for x,y in poly)+'" fill="#c6ddcb" stroke="#46785a" stroke-width=".12"/>','<rect x="3.2" y="2" width="19" height="28" fill="#ecd49d"/>',f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx=".5" fill="#b8d9ed" stroke="#447898" stroke-width=".12"/>']
for r in rows:
 x,y=r['native_case_xy_mm'];cx,cy=r['case_cap_xy_mm']
 s.extend([f'<path d="M {cx} {cy} L {x} {y}" stroke="#c94740" stroke-width=".16" stroke-dasharray=".5 .4"/>',f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="#f29a51" stroke="#a65a24" stroke-width=".15"/>',f'<circle cx="{x}" cy="{y}" r="2.5" fill="none" stroke="#327357" stroke-width=".18"/>',f'<circle cx="{x}" cy="{y}" r=".5" fill="#327357"/>',f'<text x="{x-4}" y="{y-3}" font-size="1.1">{r["ref"]}</text>'])
s.extend(['</g>','<text x="660" y="135" font-size="20">Turuncu: mevcut dış düğme</text>','<text x="660" y="170" font-size="20">Yeşil: gerçek anahtar + Ø5 izdüşüm</text>','<text x="660" y="205" font-size="20">Mavi: mevcut kamera penceresi</text>','<text x="660" y="240" font-size="20">Sarı: eski pil zarfı</text>'])
for i,r in enumerate(rows):s.append(f'<text x="660" y="{300+40*i}" font-size="20">{r["ref"]}: eksen farkı {r["axis_offset_mm"]:.2f} mm</text>')
s.extend(['<text x="660" y="400" font-size="18">Düğmelerin altında PCB yok.</text>','<text x="660" y="435" font-size="18">Düz itici yolları pil zarfını kesiyor.</text>','<text x="660" y="470" font-size="18">SW202 üstüne taşınan Ø5 düğme</text>','<text x="660" y="497" font-size="18">mevcut kamera penceresini kesiyor.</text>','<text x="35" y="640" font-size="18">0,5 ± 0,1 mm anahtar yüksekliği; 0,08 mm nominal hareket. Sabit itici boyu yeterli değil.</text>','<text x="35" y="675" font-size="17">Çözüm: düğme/anahtar konumları, kılavuz, destek ve tolerans telafisi birlikte tasarlanmalı.</text>','<text x="35" y="707" font-size="16">Teşhis çizimi; yeni yerleşim uygulanmadı, tam sığma ve fiziksel çalışma doğrulanmadı.</text>','</g></svg>'])
(O/'registration.svg').write_text('\n'.join(s)+'\n')
print(json.dumps({'registration_pass':False,'offsets_mm':[r['axis_offset_mm'] for r in rows],'review_board_parts':len(rf),'PCB_source_unchanged':True}))
