import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Toleranced Z reservation and explicit cut-board MCAD candidate; not PCB fit."""
from pathlib import Path
import json,hashlib,math
from shapely.geometry import Polygon,MultiPoint,box,mapping
from shapely.ops import unary_union
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lowered-main-datum';M=R/'mechanical/v26-lowered-main';O.mkdir(exist_ok=True);M.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
N=R/'hardware/v10/research/four-layer-thin-main';C=R/'hardware/v10/research/compact-moving-camera';H=R/'hardware/v10/research/health-host-main'
for stage in [N,C,H]:
 manifest=json.loads((stage/'review-manifest.json').read_text())
 for name,h in manifest['files'].items():
  if name in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/name)==h,name
native=json.loads((N/'native-check.json').read_text());assert native['copper_layers']==4 and native['refs']==295
parent=json.loads((H/'native-check.json').read_text());moving=json.loads((C/'native-check.json').read_text());policy=json.loads((C/'height-policy.json').read_text());previous=json.loads((N/'headroom-check.json').read_text())
main=Polygon(parent['native_board_outline_unchanged_body_XY_mm']);servo=box(23.8,3.6,45,18.6);h={q['ref']:q['proxy_height_mm'] for q in policy['height_rows']}
def rotate(y,z,a):
 a=math.radians(a);return 25.1+(y-25.1)*math.cos(a)-(z-6.35)*math.sin(a),6.35+(y-25.1)*math.sin(a)+(z-6.35)*math.cos(a)
def bounds(legacy):
 out=[]
 for q in moving['native_rectangles']:
  x,y,X,Y=[v/1000 for v in q['rect_um']];height=2.15 if legacy and q['ref']=='J701' else h[q['ref']];z=3.25 if q['face']=='F' else 2.85-height
  out.append([x+23.25,y+25.8,z,X+23.25,Y+25.8,z+height])
 return out+[[23.25,25.8,2.85,44.95,39.4,3.25]]
def project(q,a,b,zlo,zhi):
 x,y,z,X,Y,Z=q;corners=[(y,z),(Y,z),(Y,Z),(y,Z)];rho=max(math.hypot(v-25.1,w-6.35) for v,w in corners);sag=rho*(1-math.cos(math.radians(b-a)/2))+1e-8
 points=[rotate(v,w,t) for v,w in corners for t in [a,b]];hull=MultiPoint([(v+dv,w+dw) for v,w in points for dv in [-.2-sag,.2+sag] for dw in [-.2-sag,.2+sag]]).convex_hull
 slab=hull.intersection(box(-100,zlo,100,zhi))
 if slab.is_empty or slab.area<1e-12:return Polygon()
 lo,_,hi,_=slab.bounds;return box(x-.2,lo,X+.2,hi)
rows=[];cuts={}
for name,zlo,zhi in [('old_upper',2.15,2.65),('lowered_nominal',2.0,2.4),('lowered_full_envelope',1.96,2.54)]:
 for legacy in [False,True]:
  cut=unary_union([project(q,a,a+1,zlo,zhi) for q in bounds(legacy) for a in range(45)]).intersection(main)
  key=name+('_legacyJ701' if legacy else '_nominalJ701');cuts[key]=cut;remaining=main.difference(cut)
  parts=list(remaining.geoms) if hasattr(remaining,'geoms') else [remaining];largest=max(parts,key=lambda p:p.area)
  row={'key':key,'slab_envelope_Z_mm':[zlo,zhi],'window_mm2':cut.area,'remaining_polygons_areas_mm2':sorted([p.area for p in parts],reverse=True),'retained_largest_polygon_mm2':largest.area,'discarded_unmounted_islands_mm2':remaining.area-largest.area,'F_under_servo_mounted_budget_after0p1gap_mm':2.95-zhi-.1,'B_nrf_to0p37floor_gap_mm':zlo-1.45-.37,'conditional_capacity_F_excludes_servo_B_unrestricted_largest_only_mm2':largest.area+largest.difference(servo).area}
  required=previous['scenarios'][0]['required_after_overgenerous_exemption_mm2'];row['conditional_area_deficit_after_parent_free_exemption_mm2']=required-row['conditional_capacity_F_excludes_servo_B_unrestricted_largest_only_mm2'];rows.append(row)
old=next(q for q in rows if q['key']=='old_upper_nominalJ701');assert math.isclose(old['window_mm2'],previous['scenarios'][-2]['moving_window_area_mm2'],abs_tol=1e-8)
robust=next(q for q in rows if q['key']=='lowered_full_envelope_legacyJ701');assert robust['B_nrf_to0p37floor_gap_mm']>=.1 and robust['F_under_servo_mounted_budget_after0p1gap_mm']>=.3
# Explicit interval arithmetic, not a vendor tolerance claim.
assert math.isclose(2.0-.04,1.96) and math.isclose(2.0+.04+.4+.1,2.54)
cut=cuts['lowered_full_envelope_legacyJ701'];remaining=main.difference(cut);parts=list(remaining.geoms) if hasattr(remaining,'geoms') else [remaining];retained=max(parts,key=lambda p:p.area)
def scad_polygon(p):
 s='polygon('+json.dumps(list(p.exterior.coords)[:-1])+');'
 if p.interiors:s='difference(){'+s+''.join('polygon('+json.dumps(list(r.coords)[:-1])+');' for r in p.interiors)+'}'
 return s
scad='''// Proposed Z datum only; native U901 is STILL F. No supplier/test qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v24-moving-pcb/moving_pcb_reservations.scad>
use <../v23-dynamic-flex/carrier-port.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;angle=0;
module main26(){translate([0,0,1.96])linear_extrude(.58){'''+scad_polygon(retained)+'''}}
module uncut26(){translate([0,0,1.96])linear_extrude(.58){'''+scad_polygon(main)+'''}}
module proposed_RF26(){translate([25.9,5.9,.51])cube([12.2,11.2,1.45]);}
if(probe==0){color([.2,.6,.3])main26();color([.2,.5,.8,.2])pose20(angle)moving24(true);color([.7,.3,.2,.3])servo();color([.7,.5,.2,.3])battery25();color([.8,.2,.7])proposed_RF26();}
if(probe==1)intersection(){uncut26();fixed25();}
if(probe==2)intersection(){uncut26();battery25();}
if(probe==3)intersection(){uncut26();aux25();}
if(probe==4)intersection(){uncut26();servo();}
if(probe==5)intersection(){proposed_RF26();fixed25();}
if(probe==6)intersection(){main26();pose20(angle)moving24(true);}
if(probe==7)intersection(){main26();pose20(angle)ported23();}
'''
scadpath=M/'lowered_main.scad';scadpath.write_text(scad)
# Clear, exported plan and Z-budget figure.
image=Image.new('RGB',(1500,970),'white');d=ImageDraw.Draw(image);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
for ox,key,title in [(25,'old_upper_legacyJ701','2.15 bottom / 0.50 thickness'),(775,'lowered_full_envelope_legacyJ701','2.00 +/-0.04 bottom / 0.30..0.50 thickness')]:
 scale=15;tr=lambda pts:[(ox+x*scale,70+y*scale) for x,y in pts];d.text((ox,20),title,fill='black',font=small);d.polygon(tr(main.exterior.coords),fill='#dcebdd',outline='black');v=cuts[key]
 for p in list(v.geoms) if hasattr(v,'geoms') else [v]:
  if not p.is_empty:d.polygon(tr(p.exterior.coords),fill='#edb1a7',outline='#9d3025')
 d.rectangle([ox+23.8*scale,70+3.6*scale,ox+45*scale,70+18.6*scale],fill='#d2d0ea',outline='#666399');q=next(q for q in rows if q['key']==key)
 for i,label in enumerate([f'Window: {q["window_mm2"]:.2f} mm2',f'F assembled-height budget: {q["F_under_servo_mounted_budget_after0p1gap_mm"]:.2f} mm',f'B proposed RF floor gap: {q["B_nrf_to0p37floor_gap_mm"]:.2f} mm',f'Conditional area deficit: {q["conditional_area_deficit_after_parent_free_exemption_mm2"]:.2f} mm2']):d.text((ox,700+i*34),label,fill='black',font=f)
d.text((25,865),'Reservation study only. RF flip, full placement, mounting tolerance and heights NOT qualified.',fill='black',font=f);d.text((25,905),'Native U901 remains F under servo; green area does not prove all parts fit. 60 g and safety remain open.',fill='black',font=small)
png=O/'datum-comparison.png';image.save(png)
sources=[Path(__file__),N/'native-check.json',N/'headroom-check.json',N/'review-manifest.json',H/'native-check.json',C/'native-check.json',C/'height-policy.json']
report={'status':'LOWERED_DATUM_CONDITIONAL_CONTINUOUS_RESERVATION_CANDIDATE','main_refs_preserved_as_input':295,'native_PCB_changed':False,'native_U901_still_F_not_rear':True,'nominal_main_bottom_mm':2.,'project_mounting_tolerance_mm':.04,'mounting_tolerance_manufactured_or_verified':False,'nominal_PCB_thickness_mm':.4,'published_thickness_tolerance_screen_mm':.1,'conservative_board_slab_mm':[1.96,2.54],'RF_body_plus_solder_height_screen_mm':1.45,'RF_floor_insulation_top_screen_mm':.37,'RF_floor_and_body_tolerance_not_supplier_qualified':True,'J701_nominal_and_legacy_heights_NOT_vendor_max':True,'method':'1 degree endpoint convex hull plus radius*(1-cos(0.5degree)) square dilation, 0.2mm moving gap; union all prisms. Entire Z tolerance envelope used. Largest remaining polygon only; detached islands dropped.','scenarios':rows,'parent_free_exemption_refs':previous['free_exemption_refs'],'parent_free_exemption_mm2':previous['free_exemption_area_mm2'],'free_exemption_not_real_component_height_eligibility_or_packing':True,'MCAD_main_cut_is_not_native_PCB_edge_or_routing_change':True,'no_stiffness_supports_FPC_routing_full_component_or_guard_validation':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p) for p in sources},'artifacts':{str(p.relative_to(R)):sha(p) for p in [scadpath,png]}}
(O/'datum-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(rows,indent=2))
