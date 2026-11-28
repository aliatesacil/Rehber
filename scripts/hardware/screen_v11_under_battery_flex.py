#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional under-pack component flex architecture; never grants solver area.

Checks a specified Z budget and the *entire* bend/lap projection against the
current invalid whole-board hint. Courtyards are allocation conflicts, not
measured 3D collisions. No resistor or net is relocated by this script.
"""
from pathlib import Path
import hashlib
import json
import math
from html import escape

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'mechanical/v11/under-battery-flex'
OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
interface = ROOT / 'mechanical/v11/interface.json'
requirements = ROOT / 'hardware/current-requirements.json'
resistors = ROOT / 'hardware/v10/research/compact-passives/manifest.json'
problem = ROOT / 'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/problem.json'
hint = problem.with_name('joint-hint.json')
mech = json.loads(interface.read_text())
bat = next(v for v in mech['items'] if v['ref'] == 'BAT')
assert mech['body_mm'] == [47,41,9.85]
assert bat['size'] == [19,28,7.1] and bat['origin'] == [3.2,2,1.2]
rh = json.loads(resistors.read_text())['body_max_mm'][2]
assert rh == .26

# These are maximum *design allocations*, not selected manufacturing stackups.
a = dict(finished_flex_max_mm=.25, resistor_body_max_mm=rh,
         solder_standoff_allocation_mm=.10, floor_component_gap_mm=.10,
         pack_carrier_and_insulation_allocation_mm=.15, lid_pack_gap_mm=.20,
         lid_underside_z_mm=8.85, candidate_floor_mm=.60,
         main_board_bottom_z_mm=2.6, main_board_top_z_mm=3.2,
         solder_lap_gap_mm=.10, inside_bend_radius_mm=3.0,
         bend_to_battery_X_gap_mm=.25, neck_width_mm=4., flat_lap_length_mm=2.,
         XY_assembly_clearance_each_side_mm=.15)
add = a['floor_component_gap_mm'] + rh + a['solder_standoff_allocation_mm'] + a['finished_flex_max_mm'] + a['pack_carrier_and_insulation_allocation_mm']
maxbottom = a['lid_underside_z_mm'] - a['lid_pack_gap_mm'] - bat['size'][2]
maximum_floor = maxbottom - add
scenarios = []
for name, floor in [('unchanged_floor',1.),('conditional_thinner_floor',a['candidate_floor_mm'])]:
    bottom = floor + add
    scenarios.append(dict(name=name,floor_mm=floor,required_pack_bottom_z_mm=bottom,
                          pack_top_z_mm=bottom+bat['size'][2],
                          required_lift_from_current_mm=bottom-bat['origin'][2],
                          remaining_Z_margin_after_allocations_mm=maxbottom-bottom,
                          allocated_Z_screen_pass=bottom<=maxbottom,
                          structure_qualified=False))
assert not scenarios[0]['allocated_Z_screen_pass'] and scenarios[1]['allocated_Z_screen_pass']
assert math.isclose(maximum_floor,.69,abs_tol=1e-9)
assert math.isclose(scenarios[1]['remaining_Z_margin_after_allocations_mm'],.09,abs_tol=1e-9)

t = a['finished_flex_max_mm']
low_bottom = a['candidate_floor_mm'] + a['floor_component_gap_mm'] + rh + a['solder_standoff_allocation_mm']
low = low_bottom + t/2
high = a['main_board_bottom_z_mm'] - a['solder_lap_gap_mm'] - t/2
radius = a['inside_bend_radius_mm'] + t/2
delta = high-low
assert a['inside_bend_radius_mm'] >= 12*t
assert 0 < delta < 2*radius
theta = math.acos(1-delta/(2*radius))
run = 2*radius*math.sin(theta)
# Independent algebraic endpoint check for two symmetric arcs.
assert math.isclose(run,math.sqrt(4*radius*delta-delta*delta),abs_tol=1e-10)
x0 = bat['origin'][0] + bat['size'][0] + a['bend_to_battery_X_gap_mm']
x1 = x0+run
x2 = x1+a['flat_lap_length_mm']
points = [(3.7,low,0),(x0,low,0)]
for i in range(1,129):
    ang = theta*i/128
    points.append((x0+radius*math.sin(ang),low+radius*(1-math.cos(ang)),ang))
xm,zm,_ = points[-1]
for i in range(1,129):
    ang = theta*(1-i/128)
    points.append((xm+radius*(math.sin(theta)-math.sin(ang)),
                   zm+radius*(math.cos(ang)-math.cos(theta)),ang))
assert math.isclose(points[-1][0],x1) and math.isclose(points[-1][1],high)
points.append((x2,high,0))
upper = [(x-t/2*math.sin(q),z+t/2*math.cos(q)) for x,z,q in points]
lower = [(x+t/2*math.sin(q),z-t/2*math.cos(q)) for x,z,q in points]
poly = upper+list(reversed(lower))
arc_error = (radius+t/2)*(1-math.cos(theta/256))
assert arc_error < .00002

d = json.loads(problem.read_text()); h = json.loads(hint.read_text())
assert h['problem_sha256'] == sha(problem) and h['status']=='INVALID_HINT' and not h['applied']
entries = {e['ref']:e for e in d['entries']}
boxes = [dict(ref=q['ref'],rect=[v/1000 for v in q['rect']],kind='fixed') for q in d['fixed'] if q['side']=='B']
for pose in h['placements']:
    o = entries[pose['ref']]['options'][pose['option']]
    for q in o['members']+o['shadows']:
        if q['side']!='B':continue
        r=q['rect']; x,y=pose['x'],pose['y']
        boxes.append(dict(ref=q['ref'],rect=[(r[0]+x)/1000,(r[1]+y)/1000,(r[2]+x)/1000,(r[3]+y)/1000],kind='member_or_shadow'))
def overlap(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
lanes=[]
c=a['XY_assembly_clearance_each_side_mm']
for centi_y in range(415,2786):
    y=centi_y/100
    rect=[x0-c,y-a['neck_width_mm']/2-c,x2+c,y+a['neck_width_mm']/2+c]
    conflicts=[dict(ref=q['ref'],area_mm2=overlap(rect,q['rect'])) for q in boxes if overlap(rect,q['rect'])>1e-10]
    lanes.append(dict(y_center_mm=y,rect_mm=rect,conflict_count=len(conflicts),
                      summed_intersection_area_mm2=sum(q['area_mm2'] for q in conflicts),conflicts=conflicts))
best=min(lanes,key=lambda q:(q['conflict_count'],q['summed_intersection_area_mm2'],q['y_center_mm']))
report=dict(scope='Conditional Z/bend/courtyard screen only; no transferred components or new usable area credited',
 date='2026-10-06',body_mm=mech['body_mm'],battery=bat,assumptions=a,
 maximum_pack_bottom_z_mm=maxbottom,maximum_floor_for_allocations_mm=maximum_floor,
 maximum_floor_if_current_pack_position_kept_mm=bat['origin'][2]-add,
 Z_scenarios=scenarios,
 bend=dict(low_center_z_mm=low,high_center_z_mm=high,inside_radius_mm=a['inside_bend_radius_mm'],
           center_radius_mm=radius,angle_each_rad=theta,run_mm=run,developed_arc_mm=2*radius*theta,
           start_x_mm=x0,end_x_mm=x1,lap_end_x_mm=x2,polygon_XZ_mm=poly,
           polygon_chord_error_bound_mm=arc_error,
           minimum_layer_count_guideline_ratio=12,custom_stack_qualified=False),
 corridor_screen=dict(source_hint_status=h['status'],source_hint_overlap_count=len(h['violations']),
                      y_step_mm=.01,lanes_checked=len(lanes),best_by_count_then_area=best,
                      zero_conflict_lanes=sum(v['conflict_count']==0 for v in lanes),
                      scope='Entire proposed bend+lap XY projection vs all B courtyards/shadows. Conservative allocation test only; individual heights and net routing unqualified.'),
 future_requirements=['Qualify <=0.69mm local case floor including deflection, impact and skin/RF/thermal behavior.',
 'Select <=0.25mm completed flex and a separate pack carrier/insulation within0.15mm; prove pack loads bypass soldered parts.',
 'Raise protected pack0.26mm and redesign existing pack power FPC; prior high-side battery flex is not unchanged-compatible.',
 'Allocate actual bend/lap pads or rigid-flex transition and rerun ALL parts with corresponding B-face reserves.',
 'Select low-frequency relocatable resistors; do not move chip decouplers, RF, current loops or source series resistors by area alone.',
 'Verify nets, signal return paths, fabrication and electrical/height rules before adding flex area to the placement model.'],
 flex_electrical_netlist_created=False,components_moved=0,area_added_to_solver_mm2=0,
 active_case_changed=False,full_fit_proven=False,physical_test=False,
 sources=[dict(url='https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf',page=8,
               fact='Double-layer minimum bend radius guidance12times circuit thickness; custom stack approval is still required.'),
          dict(url='https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf',page=4,
               fact='ERJ1RH body height0.23+/-0.03mm; prior63-resistor native candidate record retained.')],
 source_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),interface,requirements,resistors,problem,hint]})
(OUT/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'corridor-options.json').write_text(json.dumps(lanes,indent=2)+'\n')

# Review-only solids: coloured assembly allocations, not an accepted enclosure.
y=best['y_center_mm']; packbottom=scenarios[1]['required_pack_bottom_z_mm']
coords=','.join('[%.8f,%.8f]'%v for v in poly)
scad='// CONDITIONAL under-battery flex architecture; allocations, NOT fabrication CAD.\n'
scad+='// No netlist or components moved. Thin floor/pack carrier/lap/stack unqualified.\n'
scad+='color("silver")translate([2.7,1.5,0])cube([20,29,.6]);\n'
scad+=f'color("gold",.45)translate([3.2,2,{packbottom}])cube([19,28,7.1]);\n'
scad+=f'color("green",.5)translate([23,2,2.6])cube([6,28,.6]);\n'
scad+=f'color("orange")translate([0,{y+2},0])rotate([90,0,0])linear_extrude(height=4)polygon(points=[{coords}]);\n'
scad+='color("red",.35)translate([4,3,.7])cube([17.2,26,.36]); // resistor+standoff allocation, empty\n'
scad+='color("lightblue",.35)translate([3.2,2,1.31])cube([19,28,.15]); // pack carrier allocation\n'
(OUT/'architecture-review.scad').write_text(scad)

# Scaled orthographic cross-section, native SVG (not a generated concept image).
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="790" viewBox="0 0 1300 790">',
 '<rect width="1300" height="790" fill="#f7f9fc"/>',
 '<g font-family="DejaVu Sans, sans-serif" fill="#18283e">',
 '<text x="35" y="42" font-size="24" font-weight="bold">Pil altında flex: yalnızca koşullu mimari incelemesi</text>',
 '<text x="35" y="70" font-size="16">47 × 41 × 9,85 mm korunur · Elektrik bağlantıları ve taşıyıcı tasarlanmamıştır</text>']
def text(x,y,s,size=15):svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(s)}</text>')
sx,sy,ox,oy=37,40,55,535
def rectangle(x,z,w,h,color,opacity=1):svg.append(f'<rect x="{ox+x*sx:.3f}" y="{oy-(z+h)*sy:.3f}" width="{w*sx:.3f}" height="{h*sy:.3f}" fill="{color}" fill-opacity="{opacity}" stroke="#45576a" stroke-width="1"/>')
rectangle(2.7,0,20,.6,'#98a8bd')
rectangle(3.2,packbottom,19,7.1,'#ffe8a3')
rectangle(3.2,1.31,19,.15,'#8dd3ed')
rectangle(4,.7,17.2,.36,'#ffb4ae')
rectangle(23,2.6,6,.6,'#7bc4a1')
path=' '.join(('M' if i==0 else 'L')+f'{ox+x*sx:.3f},{oy-z*sy:.3f}' for i,(x,z) in enumerate(poly))+' Z'
svg.append(f'<path d="{path}" fill="#e69321" stroke="#945408" stroke-width=".7"/>')
for z,label in [(8.85,'Kapak içi 8,85'),(9.85,'Dış sınır 9,85')]:
    svg.append(f'<path d="M {ox+3.2*sx},{oy-z*sy} H {ox+29*sx}" stroke="#7e4db0" stroke-dasharray="5 4"/>')
    text(920,oy-z*sy-8,label)
text(235,260,'7,1 mm mevcut pil zarfı',19)
text(235,288,'Alt yüz: 1,46 mm (+0,26 mm)')
text(235,314,'Kapasite / koruma doğrulanmadı')
text(922,365,'Ana kart: 2,60–3,20 mm')
text(922,389,'Alt yüzde yeni bağlantı gerekir')
text(70,571,'0,60 taban + 0,10 boşluk + 0,36 parça/lehim + 0,25 flex + 0,15 taşıyıcı = 1,46 mm',17)
text(70,603,'Kapakta 0,20 mm paydan sonra kalan: yalnızca 0,09 mm. Bunlar tasarım paylarıdır.',17)
text(70,638,f'Bükülme R3,00 mm; yatay ilerleme {run:.3f} mm; 2,00 mm düz bağlantı ilave.',16)
text(70,669,f'{len(lanes)} koridor konumu incelendi; en az {best["conflict_count"]} mevcut alt yüz rezerviyle kesişme.',16)
text(70,705,'Mevcut 1,00 mm tabanla sığmaz. İnce taban, pil taşıyıcısı ve bükülme henüz onaylı değil.',17)
text(70,748,'Gerçek kazanılan kart alanı: 0 mm² · Taşınan parça: 0 · Tam sığma: doğrulanmadı',17)
svg.append('</g></svg>')
(OUT/'section.svg').write_text('\n'.join(svg)+'\n')
print(json.dumps(dict(maximum_floor_mm=maximum_floor,scenarios=scenarios,bend_run_mm=run,
 best_corridor=best,zero_conflict_lanes=report['corridor_screen']['zero_conflict_lanes'],full_fit_proven=False),indent=2))
