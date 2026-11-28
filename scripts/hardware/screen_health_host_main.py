import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Re-evaluate conditional fixed-plane area after actual native health split."""
from pathlib import Path
import json,hashlib,math,csv
from shapely.geometry import Polygon,shape,box
from shapely.ops import unary_union
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/health-host-main';S=R/'hardware/v10/research/split-camera-main';A=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();native=json.loads((O/'native-check.json').read_text());old=json.loads((S/'native-check.json').read_text());sweep=json.loads((S/'sweep-check.json').read_text());aux=json.loads((A/'native-check.json').read_text());stack=json.loads((A/'stack-check.json').read_text());main=Polygon(native['native_board_outline_unchanged_body_XY_mm']);health=set(old['health44_refs_retained_with_identical_fields_pin_graph_and_native_footprint_blocks'])
def area(q):l,t,r,b=q['courtyard_body_XY_mm'];return (r-l)*(b-t)
required=math.fsum(area(q) for q in native['fixed_geometry']);old_required=math.fsum(area(q) for q in old['fixed_geometry']);migrated=math.fsum(area(q) for q in old['fixed_geometry'] if q['ref'] in health);port=next(q for q in native['fixed_geometry'] if q['ref']=='J1901');portbox=box(*port['courtyard_body_XY_mm']);portarea=area(port);assert math.isclose(old_required-migrated+portarea,required,abs_tol=1e-8)
cut=shape(next(q for q in sweep['scenarios'] if q['clearance_Linf_mm']==.2)['window_body_XY_geojson']);region=main.buffer(-.6).difference(cut.buffer(.1));assert port['face']=='B' and region.covers(portbox)
obstacles=unary_union([box(*q['courtyard_body_XY_mm']).buffer(.1,join_style=2) for q in native['fixed_geometry'] if q['ref']!='J1901' and q['face']=='B']);assert not portbox.intersects(obstacles)
outside=[q['ref'] for q in native['fixed_geometry'] if not box(*q['courtyard_body_XY_mm']).intersects(box(0,0,47,41))];rows=[]
for q in sweep['scenarios']:
 remaining=shape(q['remaining_main_body_XY_geojson']);capacity=2*remaining.area;difference=required-capacity;rows.append({'clearance_Linf_mm':q['clearance_Linf_mm'],'fixed295_courtyard_box_area_mm2':required,'optimistic_two_face_remaining_area_mm2':capacity,'required_minus_capacity_mm2':difference,'area_condition':'NOT_EXCLUDED_BY_AREA_ONLY_NOT_PACKED' if difference<=0 else 'EXCLUDED_FOR_THIS_SAME_PLANE_BOX_MODEL'})
csvpath=O/'health-interface-pin-map.csv'
with csvpath.open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['J1901 pin','J1902 pin','Net','Status'])
 for q in native['health_port16']:w.writerow([q['pin'],q['pin'],q['net'],'Logical match only;physical flex/attachment/rating not implemented'])
im=Image.new('RGB',(1700,1120),'white');d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15);scale=20;ox=40;oy=110
def pts(coords):return [(ox+x*scale,oy+y*scale) for x,y in coords]
d.text((40,25),'295 main + 45 skin health + 65 moving camera = 405 PCB references',fill='black',font=font);d.text((40,60),'Projection only / battery and height layers not a complete assembled fit',fill='black',font=font);d.polygon(pts(main.exterior.coords),fill='#e2e8e2',outline='#435743')
for q in native['fixed_geometry']:
 g=box(*q['courtyard_body_XY_mm']).intersection(box(0,0,47,41))
 if g.is_empty:continue
 l,t,r,b=g.bounds;d.rectangle([ox+l*scale,oy+t*scale,ox+r*scale,oy+b*scale],outline='#8394b0')
# Health lower board shown in its proposed global XY, without claiming its
# old main-stage parts remain there too. Different Z is explicitly labeled.
d.rectangle([ox+3*scale,oy+4.7*scale,ox+20*scale,oy+29.7*scale],fill='#d0e0f5',outline='#2a5689',width=2)
for q in aux['native_rectangles']:
 if q['ref'] not in ['D1551','D1552','D1553','J1902']:continue
 l,t,r,b=q['rect_mm'];d.rectangle([ox+(3+l)*scale,oy+(4.7+t)*scale,ox+(3+r)*scale,oy+(4.7+b)*scale],fill='#f0d29d',outline='#846224');d.text((ox+(3+l)*scale,oy+(4.7+t)*scale),q['ref'],fill='black',font=small)
for g in list(cut.geoms) if hasattr(cut,'geoms') else [cut]:
 if g.is_empty:continue
 d.line(pts(g.exterior.coords),fill='#c0392b',width=2)
l,t,r,b=port['courtyard_body_XY_mm'];d.rectangle([ox+l*scale,oy+t*scale,ox+r*scale,oy+b*scale],fill='#f4c458',outline='#8a4a00',width=3);d.text((ox+l*scale,oy+t*scale-23),'J1901',fill='#813800',font=small)
d.text((1070,150),'Proposed lower health PCB',fill='#2a5689',font=font);d.text((1070,185),'Z 1.27..1.57 mm; skin face below',fill='black',font=small);d.text((1070,235),'Main PCB unchanged outline/Z',fill='black',font=font);d.text((1070,270),'Z 2.15..2.75 mm is unqualified',fill='black',font=small);d.text((1070,320),'Red: previous moving-window reserve',fill='#c0392b',font=small);d.text((1070,350),'Conflicting main parts still need relocation.',fill='#c0392b',font=small);d.text((1070,410),'Health link: 12 nets / 16 contacts',fill='black',font=font);d.text((1070,445),'Pin-by-pin matches; no physical cable yet.',fill='black',font=small);d.text((1070,505),f'{len(outside)} fixed courtyards outside body',fill='#a00000',font=font);d.text((1070,540),'They remain staged; full layout is open.',fill='black',font=small)
d.text((40,990),f'Fixed-plane box demand {required:.4f} mm2; area-only margin at0.20mm reserve {rows[-1]["optimistic_two_face_remaining_area_mm2"]-required:.4f} mm2.',fill='black',font=small);d.text((40,1025),'Positive area margin is NOT a packing, routing, RF, battery, mass, mechanical or safety proof.',fill='black',font=font);preview=O/'preview';preview.mkdir(exist_ok=True);png=preview/'system-partition-and-port.png';im.save(png)
sources=[Path(__file__),O/'native-check.json',S/'native-check.json',S/'sweep-check.json',A/'native-check.json',A/'stack-check.json']
report={'status':'ACTUAL_HEALTH44_SPLIT_REDUCES_FIXED_PLANE_DEMAND_BUT_FULL_PACKING_OPEN','main_refs':295,'health_refs':45,'camera_refs':65,'system_board_refs':405,'old_fixed338_courtyard_box_area_mm2':old_required,'migrated_health44_courtyard_box_area_mm2':migrated,'new_host_port_courtyard_box_area_mm2':portarea,'new_fixed295_courtyard_box_area_mm2':required,'host_port_body_XY_mm':port['courtyard_body_XY_mm'],'host_port_face':'B','host_port_inside_main_outline_inset_mm':.6,'host_port_vs_other_B_courtyard_box_gap_mm':.1,'host_port_avoids_previous0p2mm_moving_window_plus0p1mm':True,'host_port_new_DRC_violations':0,'fixed_courtyards_entirely_outside_body':outside,'capacity_scenarios':rows,'capacity_assumptions':['Same fixedZ2.15..2.75mm unqualified candidate, unchanged native XY.','Whole two faces counted optimistically;disjoint axis-aligned/90deg courtyard boxes.','Previous conservative0..45deg moving-window reserve;heights/shadows/routing/edge penalties not charged.','Health45 lowerboard and mounting remain conditional on prior thin-floor/raised-cell assumptions;whole system not packed.'],'health_migration_not_counted_twice_in_fixed_plane':True,'no_window_cut_no_old294_fixed_parts_relocated':True,'physical_static_flex_not_implemented':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources},'artifacts':{str(f.relative_to(R)):sha(f) for f in [png,csvpath]}}
(O/'capacity-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','new_fixed295_courtyard_box_area_mm2','migrated_health44_courtyard_box_area_mm2','new_host_port_courtyard_box_area_mm2']}));print(json.dumps(rows))
