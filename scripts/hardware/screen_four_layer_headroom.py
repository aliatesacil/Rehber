import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Coupled fixed-planeZ/moving-window/servo headroom sensitivity, not fit."""
from pathlib import Path
import json,hashlib,math,re,csv,xml.etree.ElementTree as E
from shapely.geometry import Polygon,MultiPoint,box,mapping
from shapely.ops import unary_union
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/four-layer-thin-main';S=R/'hardware/v10/research/health-host-main';C=R/'hardware/v10/research/compact-moving-camera';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();native=json.loads((O/'native-check.json').read_text());parent=json.loads((S/'native-check.json').read_text());moving=json.loads((C/'native-check.json').read_text());policy=json.loads((C/'height-policy.json').read_text());old_sweep=json.loads((R/'hardware/v10/research/split-camera-main/sweep-check.json').read_text());mechanical=R/'mechanical/v16-servo-spec/rehber_servo_spec.scad';text=mechanical.read_text()
matched=re.search(r'module servo\(\)\{translate\(\[([^]]+)\]\)cube\(\[([^]]+)\]\);\}',text);assert matched;servo_origin=list(map(float,matched[1].split(',')));servo_size=list(map(float,matched[2].split(',')));assert servo_origin==[23.8,3.6,2.95] and servo_size==[21.2,15,6.5]
servo=box(servo_origin[0],servo_origin[1],servo_origin[0]+servo_size[0],servo_origin[1]+servo_size[1]);main=Polygon(parent['native_board_outline_unchanged_body_XY_mm']);heights={q['ref']:q['proxy_height_mm'] for q in policy['height_rows']};origin=policy['moving_board_global_origin_mm'];assert origin==[23.25,25.8,2.85]
def prisms(legacy):
 result=[]
 for q in moving['native_rectangles']:
  l,t,r,b=[v/1000 for v in q['rect_um']];h=2.15 if legacy and q['ref']=='J701' else heights[q['ref']];z=3.25 if q['face']=='F' else 2.85-h;result.append((q['ref'],[23.25+l,25.8+t,z,23.25+r,25.8+b,z+h]))
 result.append(('PCB_BOUNDING_BOX_SUPERSET',[23.25,25.8,2.85,44.95,39.4,3.25]));return result
def rotate(y,z,a):
 a=math.radians(a);return (25.1+(y-25.1)*math.cos(a)-(z-6.35)*math.sin(a),6.35+(y-25.1)*math.sin(a)+(z-6.35)*math.cos(a))
def projection(bounds,a,b,zlo,zhi,gap):
 x,y,z,X,Y,Z=bounds;corners=[(y,z),(Y,z),(Y,Z),(y,Z)];rho=max(math.hypot(v-25.1,w-6.35) for v,w in corners);eps=rho*(1-math.cos(math.radians(b-a)/2))+1e-8 if a!=b else 0;points=[rotate(v,w,t) for v,w in corners for t in [a,b]];hull=MultiPoint([(v+dv,w+dw) for v,w in points for dv in [-gap-eps,gap+eps] for dw in [-gap-eps,gap+eps]]).convex_hull;slab=hull.intersection(box(-100,zlo,100,zhi))
 if slab.is_empty or slab.area<1e-12:return Polygon()
 low,_,high,_=slab.bounds;return box(x-gap,low,X+gap,high)
fixed=parent['fixed_geometry'];area=lambda q:(q['courtyard_body_XY_mm'][2]-q['courtyard_body_XY_mm'][0])*(q['courtyard_body_XY_mm'][3]-q['courtyard_body_XY_mm'][1]);required=math.fsum(area(q) for q in fixed)
u901=next(q for q in fixed if q['ref']=='U901');assert u901['face']=='F' and box(*u901['courtyard_body_XY_mm']).intersects(servo)
# Extremely optimistic exemption: all R/RN/TP and bare-interface courtyards
# except B-only charging J1 are removed entirely from demand. That grants
# more than permitting them under the servo; their heights/access are ignored.
bare={'J1401','J1402','J1702','J1901','J2','J201'};exempt={q['ref'] for q in fixed if q['ref'].startswith(('R','TP')) or q['ref'] in bare};credit=math.fsum(area(q) for q in fixed if q['ref'] in exempt);reduced=required-credit;assert len(fixed)==295
rows=[];cuts={};checks=0
for label,thickness in [('parent0p60',.6),('thin0p40_nominal',.4),('thin0p50_published_high',.50)]:
 for legacy in [False,True]:
  zlo,zhi=2.15,2.15+thickness;projected=[]
  for ref,bounds in prisms(legacy):
   for angle in range(45):
    outer=projection(bounds,angle,angle+1,zlo,zhi,.2)
    if not outer.is_empty:projected.append(outer)
    for d in [.25,.5,.75]:
     exact=projection(bounds,angle+d,angle+d,zlo,zhi,.2);assert exact.is_empty or exact.difference(outer.buffer(1e-8)).area<1e-8;checks+=1
  cut=unary_union(projected).intersection(main);remaining=main.difference(cut);available_B=remaining.area;available_F=remaining.difference(servo).area;plain=2*remaining.area;typed=available_B+available_F;headroom=servo_origin[2]-zhi-.1;key=label+('_legacyJ701' if legacy else '_nominalJ701');cuts[key]=cut
  if label=='parent0p60' and not legacy:assert math.isclose(cut.area,next(q['conservative_window_area_within_main_mm2'] for q in old_sweep['scenarios'] if q['clearance_Linf_mm']==.2),abs_tol=1e-6)
  hits=[{'ref':q['ref'],'courtyard_area_under_servo_mm2':box(*q['courtyard_body_XY_mm']).intersection(servo).area,'available_max_mounted_height_with0p1gap_mm':headroom,'component_height_NOT_inferred_from_footprint':True} for q in fixed if q['face']=='F' and box(*q['courtyard_body_XY_mm']).intersection(servo).area>1e-8]
  rows.append({'key':key,'fixed_Z_mm':[zlo,zhi],'J701_height_screen_mm':2.15 if legacy else 1.15,'J701_height_screen_not_supplier_maximum':True,'moving_window_area_mm2':cut.area,'optimistic_untyped_two_face_capacity_mm2':plain,'remaining_B_area_mm2':available_B,'F_area_outside_servo_projection_mm2':available_F,'typed_capacity_without_under_servo_components_mm2':typed,'assembled_height_budget_F_under_servo_after0p1gap_mm':headroom,'required_area_mm2':required,'fully_exempt_courtyard_area_mm2':credit,'required_after_overgenerous_exemption_mm2':reduced,'conditional_area_deficit_after_exemption_mm2':reduced-typed,'relaxed_result':'EXCLUDED_FOR_THIS_FIXED_PLANE_RESERVATION_MODEL' if reduced>typed+1e-6 else 'AREA_RELAXATION_ONLY_NOT_EXCLUDED_NO_PACKING_SOLUTION','current_F_refs_under_servo':hits,'moving_window_XY_geojson':mapping(cut)})
rf_height=1.3+.15;floor=.37;rf_gap=2.15-rf_height-floor;assert math.isclose(rf_gap,.33,abs_tol=1e-12)
tradeoffs=[{'bottom_mm':bottom,'thickness_mm':t,'top_mm':bottom+t,'F_servo_height_budget_after0p1gap_mm':2.95-(bottom+t)-.1,'B_nrf_to_assumed_pocket_insulation_gap_mm':bottom-rf_height-floor,'project0p1mm_RF_floor_gap_condition':bottom-rf_height-floor>=.1-1e-9} for bottom,t in [(2.15,.6),(1.90,.6),(1.92,.6),(2.15,.4),(2.15,.50)]]
preview=O/'preview';preview.mkdir(exist_ok=True);im=Image.new('RGB',(1800,1120),'white');d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
for ox,key,title in [(35,'parent0p60_nominalJ701','Existing0.60mm fixed-plane reservation'),(940,'thin0p50_published_high_legacyJ701','0.50mm thickness upper screen + legacyJ701 screen')]:
 scale=18;oy=105;tr=lambda v:[(ox+x*scale,oy+y*scale) for x,y in v];d.text((ox,25),title,fill='black',font=font);d.polygon(tr(main.exterior.coords),fill='#dde8de',outline='#4b6550');cut=cuts[key]
 for q in list(cut.geoms) if hasattr(cut,'geoms') else [cut]:
  if not q.is_empty:d.polygon(tr(q.exterior.coords),fill='#efb5aa',outline='#9d2b23')
 d.rectangle([ox+23.8*scale,oy+3.6*scale,ox+45*scale,oy+18.6*scale],fill='#d5d4ec',outline='#6866a3');d.text((ox+24.2*scale,oy+8*scale),'SERVO ABOVE / F headroom limited',fill='black',font=small)
 q=next(q for q in rows if q['key']==key);d.text((ox,875),f'F mounted-height budget: {q["assembled_height_budget_F_under_servo_after0p1gap_mm"]:.2f} mm',fill='black',font=font);d.text((ox,910),f'Moving keepout: {q["moving_window_area_mm2"]:.2f} mm2',fill='#9d2b23',font=font);d.text((ox,945),f'Area deficit after FREE {credit:.2f} mm2 exemption: {q["conditional_area_deficit_after_exemption_mm2"]:.2f}',fill='black',font=small)
d.text((35,1020),'All295refs remain. Thin4layer process/material/stiffness, heights and complete placement NOT qualified.',fill='black',font=font);d.text((35,1060),'Red is conservative moving-window; purple blocks F only. Positive area is not fit; U901 still needs relocation/face review.',fill='black',font=small);png=preview/'coupled-headroom.png';im.save(png)
sources=[Path(__file__),O/'native-check.json',S/'native-check.json',C/'native-check.json',C/'height-policy.json',R/'hardware/v10/research/split-camera-main/sweep-check.json',mechanical,R/'hardware/v10/research/servo-internal-battery/all310-problem.json',R/'hardware/v10/research/servo-spec-correction/manufacturer-evidence.json']
specpath=R/'hardware/v10/research/servo-camera-circuit/circuit-spec.json';sources.extend([specpath,S/'netlist.xml']);partspec={q['ref']:q for q in json.loads(specpath.read_text())['new_parts']};comps={q.get('ref'):q for q in E.parse(S/'netlist.xml').getroot().findall('./components/comp')};inventory=[]
for q in fixed:
 ref=q['ref'];c=comps[ref];same=ref in partspec and partspec[ref]['footprint']==c.findtext('footprint') and partspec[ref]['value']==c.findtext('value');body=partspec[ref].get('height_max_mm') if same else None;basis='matching old circuit-spec height,still unqualified' if body is not None else 'UNKNOWN:exact component maximum/assembly height not audited'
 if ref=='U901':body=1.3;basis='old nrf_height_screen package_max;maximum/lot and solder still unqualified'
 hit=q['face']=='F' and box(*q['courtyard_body_XY_mm']).intersection(servo).area>1e-8
 inventory.append({'ref':ref,'face':q['face'],'footprint':c.findtext('footprint'),'native_courtyard_inside_outline':main.covers(box(*q['courtyard_body_XY_mm'])),'current_F_courtyard_hits_servo':hit,'parent_under_servo_F_mounted_budget_mm':.1 if hit else None,'thin_nominal_under_servo_F_mounted_budget_mm':.3 if hit else None,'thin_published_high_under_servo_F_mounted_budget_mm':.20 if hit else None,'inherited_body_height_screen_mm':body,'solder_allowance_NOT_in_body_screen_mm':.15 if body is not None else None,'height_basis':basis,'component_height_or_assembly_qualified':False})
assert len(inventory)==295;csvpath=O/'all295-height-audit.csv'
with csvpath.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(inventory[0]));w.writeheader();w.writerows(inventory)
report={'status':'COUPLED_FIXED_THICKNESS_MOVING_WINDOW_SERVO_HEADROOM_SENSITIVITY_NOT_FIT','all_fixed_refs':295,'main_outline_unchanged':True,'servo_origin_mm':servo_origin,'servo_size_screen_mm':servo_size,'servo6p5mm_screen_retained_not_replaced_by_catalog6mm':True,'clearance_gap_project_mm':.1,'moving_window_clearance_Linf_mm':.2,'fixed_bottom_Z_2p15mm_assembly_datum_unqualified':True,'all_nonexempt_parts_excluded_from_F_servo_projection_is_a_conditional_reservation_rule':True,'free_exemption_refs':sorted(exempt),'free_exemption_area_mm2':credit,'J1_external_charging_and_MHF4_not_exempted':True,'whole_exempt_area_free_is_more_generous_than_real_placement':True,'height_eligibility_not_established_by_reference_prefix':True,'continuous_enclosure':'1deg endpoint convex hull plus r*(1-cos(.5deg)) square dilation, then plane slab projection;interior checks supplement analytic enclosure.','interior_angle_implementation_checks':checks,'scenarios':rows,'B_nrf_module_max_plus_solder_screen_mm':rf_height,'assumed_RF_pocket_dielectric_top_mm':floor,'B_nrf_floor_gap_with_fixed_bottom2p15_mm':rf_gap,'Z_tradeoff_sensitivity':tradeoffs,'U901_still_F_and_intersects_servo_XY_no_RFish_face_move_done':True,'all_original295_positions_and_routing_remain_unresolved':True,'whole_component_height_and_case_FPC_Hall_guard_checks_not_complete':True,'published_plus0p1mm_screen_not_exact_stack_approval':True,'thin_stack_not_adopted_as_qualified_product':True,'thickness_tolerance_screen_mm':.1,'bottom_Z_tolerance_not_included':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources},'artifacts':{str(png.relative_to(R)):sha(png)}}
report['all295_height_inventory_rows']=inventory
report['inherited_body_height_screens_not_qualified_count']=sum(q['inherited_body_height_screen_mm'] is not None for q in inventory)
report['body_height_audit_missing_count']=sum(q['inherited_body_height_screen_mm'] is None for q in inventory)
report['height_part_fields_from_frozen_parent_validated_identical_to_new295_by_native_check']=True
report['artifacts'][str(csvpath.relative_to(R))]=sha(csvpath)
(O/'headroom-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps([{k:q[k] for k in ['key','moving_window_area_mm2','assembled_height_budget_F_under_servo_after0p1gap_mm','conditional_area_deficit_after_exemption_mm2','relaxed_result']} for q in rows]));print('checks',checks,'missingheights',report['body_height_audit_missing_count'])
