import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conservative continuous0..45deg main-PCB window reservation impact.

Rotated YZ rectangles are enclosed over each1degree interval by endpoint
convex hull plus L-infinity sagitta dilation. X is constant. Horizontal-slab
clipping then projects a superset of all intersections onto fixed-main XY.
This is reservation geometry, never a structural/physical safety proof.
"""
from pathlib import Path
import json,hashlib,math,csv
from shapely.geometry import Polygon,MultiPoint,box,mapping
from shapely.ops import unary_union
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/split-camera-main';M=R/'hardware/v10/research/compact-moving-camera';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
native=json.loads((O/'native-check.json').read_text());policy=json.loads((M/'height-policy.json').read_text());moving=json.loads((M/'native-check.json').read_text());height=json.loads((M/'height-check.json').read_text())
main=Polygon(native['native_board_outline_unchanged_body_XY_mm']);zlo,zhi=policy['main_Z_from_old_mechanical_candidate_mm'];origin=policy['moving_board_global_origin_mm'];assert origin==[23.25,25.8,2.85] and policy['board_mm']==[21.7,13.6,.4]
rows={q['ref']:q for q in policy['height_rows']};prisms=[]
for q in moving['native_rectangles']:
 l,t,r,b=[v/1000 for v in q['rect_um']];h=rows[q['ref']]['proxy_height_mm'];zl=3.25 if q['face']=='F' else 2.85-h;zh=zl+h
 prisms.append({'ref':q['ref'],'face':q['face'],'bounds':[origin[0]+l,origin[1]+t,zl,origin[0]+r,origin[1]+b,zh]})
# Bounding box includes the PCB's chamfer as an intentional conservative
# excess. This is recorded; the true chamfer is retained in native CAD.
prisms.append({'ref':'PCB_BOUNDING_BOX_SUPERSET','face':'board','bounds':[23.25,25.8,2.85,44.95,39.4,3.25]})
def rotate(y,z,a):
 a=math.radians(a);return (25.1+(y-25.1)*math.cos(a)-(z-6.35)*math.sin(a),6.35+(y-25.1)*math.sin(a)+(z-6.35)*math.cos(a))
def yz(prism,a):
 x,y,z,X,Y,Z=prism['bounds'];return [rotate(v,w,a) for v,w in [(y,z),(Y,z),(Y,Z),(y,Z)]]
def projection(prism,start,end,gap):
 x,y,z,X,Y,Z=prism['bounds'];radius=max(math.hypot(v-25.1,w-6.35) for v,w in [(y,z),(Y,z),(Y,Z),(y,Z)])
 eps=radius*(1-math.cos(math.radians(end-start)/2))+1e-8 if start!=end else 0
 points=yz(prism,start)+yz(prism,end)
 hull=MultiPoint([(v+dy,w+dz) for v,w in points for dy in [-gap-eps,gap+eps] for dz in [-gap-eps,gap+eps]]).convex_hull
 slab=hull.intersection(box(-100,zlo,100,zhi))
 if slab.is_empty or slab.area<1e-12:return Polygon(),eps
 lo,_,hi,_=slab.bounds
 return box(x-gap,lo,X+gap,hi),eps
scenarios=[];geometries={};validation_cases=0;maxeps=0
for gap in [0,.05,.1,.2]:
 envelopes=[]
 for prism in prisms:
  for angle in range(45):
   envelope,eps=projection(prism,angle,angle+1,gap);maxeps=max(maxeps,eps)
   if not envelope.is_empty:envelopes.append(envelope)
   # Interior-angle implementation checks supplement the analytic enclosure.
   for delta in [.25,.5,.75]:
    exact,_=projection(prism,angle+delta,angle+delta,gap)
    assert exact.is_empty or exact.difference(envelope.buffer(1e-8)).area<1e-8,(prism['ref'],gap,angle,delta)
    validation_cases+=1
 sweep=unary_union(envelopes);cut=sweep.intersection(main);remaining=main.difference(cut);geometries[str(gap)]=cut
 impacts=[]
 for q in native['fixed_geometry']:
  court=q['courtyard_body_XY_mm'];overlap=box(*court).intersection(cut).area if court else None
  pads=[{'pin':v['pin'],'net':v['net'],'pad_bbox_intersection_area_mm2':box(*v['bbox_body_XY_mm']).intersection(cut).area} for v in q['pads'] if box(*v['bbox_body_XY_mm']).intersection(cut).area>1e-8]
  if pads or overlap and overlap>1e-8:impacts.append({'ref':q['ref'],'sheet':q['sheet'],'face':q['face'],'value':q['value'],'courtyard_overlap_area_mm2':overlap,'pad_bbox_hits':pads,'must_relocate_before_cutting_if_pad_bbox_hit':bool(pads),'pad_bbox_not_exact_rotated_pad_shape':True})
 pieces=list(remaining.geoms) if hasattr(remaining,'geoms') else [remaining]
 scenarios.append({'clearance_Linf_mm':gap,'conservative_window_area_within_main_mm2':cut.area,'remaining_main_area_mm2':remaining.area,'remaining_main_polygon_components':len(pieces),'remaining_piece_areas_mm2':sorted([v.area for v in pieces]),'affected_courtyard_or_pad_bbox_refs':len(impacts),'pad_bbox_hit_refs':len([v for v in impacts if v['pad_bbox_hits']]),'affected_refs':impacts,'window_body_XY_geojson':mapping(cut),'remaining_main_body_XY_geojson':mapping(remaining)})
# Independent closed-plane volume cross-check against the earlier OpenSCAD
# probe using the SAME nominal prism reservations, not against real parts.
volume=0
for q in prisms:
 if q['face']=='board':continue
 x,y,z,X,Y,Z=q['bounds'];volume+=box(x,y,X,Y).intersection(main).area*max(0,min(Z,zhi)-max(z,zlo))
expected=next(v['volume_mm3'] for v in height['results'] if v['probe']=='main0');assert math.isclose(volume,expected,abs_tol=1e-5),(volume,expected)
# Map shows all fixed parts that intersect body bounds, keeping staged-outside
# parts counted in the report instead of hiding them as if fitted.
preview=O/'preview';preview.mkdir(exist_ok=True);im=Image.new('RGB',(1900,1120),'white');draw=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
def render_geom(g,offset,color,outline):
 shapes=list(g.geoms) if hasattr(g,'geoms') else [g]
 for shape in shapes:
  if shape.is_empty:continue
  pts=[(offset+x*20,110+y*20) for x,y in shape.exterior.coords];draw.polygon(pts,fill=color,outline=outline)
  for ring in shape.interiors:draw.polygon([(offset+x*20,110+y*20) for x,y in ring.coords],fill='white',outline=outline)
outside=0
for q in native['fixed_geometry']:
 if q['courtyard_body_XY_mm'] and not box(*q['courtyard_body_XY_mm']).intersects(box(0,0,47,41)):outside+=1
for off,gap in [(35,0),(980,.2)]:
 draw.text((off,20),f'0..45 deg swept reservation / clearance {gap:g} mm',fill='black',font=font)
 render_geom(main,off,'#e6f0e6','#456045');render_geom(geometries[str(gap)],off,'#f6b7ad','#a32922')
 impacted={q['ref'] for q in next(v for v in scenarios if v['clearance_Linf_mm']==gap)['affected_refs']}
 for q in native['fixed_geometry']:
  if not q['courtyard_body_XY_mm']:continue
  clipped=box(*q['courtyard_body_XY_mm']).intersection(box(0,0,47,41))
  if clipped.is_empty:continue
  x,y,X,Y=clipped.bounds;draw.rectangle([off+x*20,110+y*20,off+X*20,110+Y*20],outline='#a00000' if q['ref'] in impacted else '#465479',width=1);draw.text((off+x*20+1,110+y*20),q['ref'],fill='#202020',font=small)
 draw.text((off,980),f'{outside} fixed reference courtyards entirely outside body: NOT fitted.',fill='black',font=font)
 draw.text((off,1010),'Red = conservative PCB-material window; no cut applied.',fill='#a32922',font=font)
draw.text((35,1060),'Reservation heights / main Z unqualified. No complete assembly, routing, force or safety proof.',fill='black',font=font);imagepath=preview/'main-window-impact.png';im.save(imagepath)
sources=[Path(__file__),O/'native-check.json',M/'height-policy.json',M/'native-check.json',M/'height-check.json']
csvpath=O/'window-relocation-review.csv'
with csvpath.open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['clearance_Linf_mm','Reference','Sheet','Value','Face','CourtyardOverlap_mm2','PadBBoxHits','Decision'])
 for scenario in scenarios:
  for q in scenario['affected_refs']:w.writerow([scenario['clearance_Linf_mm'],q['ref'],q['sheet'],q['value'],q['face'],q['courtyard_overlap_area_mm2'],';'.join(v['pin'] for v in q['pad_bbox_hits']),'Review relocation/reroute if this conservative window is cut; no automatic deletion'])
report={'status':'CONTINUOUS_0_TO45_DEG_CONSERVATIVE_MAIN_WINDOW_IMPACT_WITH_REQUIRED_RELOCATIONS','angle_step_deg':1,'proof':'Each rotated rectangle corner arc is within endpoint chord hull plus r*(1-cos(delta/2)) L-infinity square; convex combinations enclose whole rectangle. Slab projection conservatively encloses intersection for every angle.','rotation_axis_YZ_mm':[25.1,6.35],'main_Z_unqualified_candidate_mm':[zlo,zhi],'maximum_angular_enclosure_sagitta_mm':maxeps,'interior_angle_enclosure_checks':validation_cases,'closed_analytic_volume_mm3':volume,'prior_OpenSCAD_closed_volume_mm3':expected,'closed_volume_tolerance_mm3':1e-5,'main_outline_area_mm2':main.area,'PCB_chamfer_filled_only_in_conservative_window_screen':True,'actual_native_chamfer_unchanged':True,'component_prisms_use_courtyards_and_unqualified_height_proxies':True,'clearance_scenarios_are_design_sensitivity_not_accepted_safety_limits':True,'full_guard_clutch_yoke_Hall_FPC_component_component_contacts_not_covered':True,'window_not_cut_no_fixed_part_removed_or_moved':True,'fixed_courtyards_entirely_outside_body':outside,'scenarios':scenarios,'native_refs':338,'moving_refs':65,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources},'artifacts':{str(imagepath.relative_to(R)):sha(imagepath)}}
report['artifacts'][str(csvpath.relative_to(R))]=sha(csvpath)
(O/'sweep-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','interior_angle_enclosure_checks','closed_analytic_volume_mm3','fixed_courtyards_entirely_outside_body']}));print(json.dumps([{k:v for k,v in s.items() if k not in ['affected_refs','window_body_XY_geojson','remaining_main_body_XY_geojson']} for s in scenarios]))
