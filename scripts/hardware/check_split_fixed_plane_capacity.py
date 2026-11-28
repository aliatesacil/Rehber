import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional two-face fixed-plane courtyard-box capacity after moving cut."""
from pathlib import Path
import json,hashlib,math
from shapely.geometry import Polygon,shape
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/split-camera-main';O=R/'hardware/v10/research/fixed-plane-capacity';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
native=json.loads((S/'native-check.json').read_text());sweep=json.loads((S/'sweep-check.json').read_text());assert native['fixed_refs']==338 and len(native['fixed_geometry'])==338
refs={v['ref'] for v in native['fixed_geometry']};assert len(refs)==338
areas={}
for v in native['fixed_geometry']:
 l,t,r,b=v['courtyard_body_XY_mm'];assert l<r and t<b;areas[v['ref']]=(r-l)*(b-t)
required=math.fsum(areas.values());main=Polygon(native['native_board_outline_unchanged_body_XY_mm']);assert main.area==976
rows=[]
for q in sweep['scenarios']:
 remaining=shape(q['remaining_main_body_XY_geojson']);window=shape(q['window_body_XY_geojson']);assert math.isclose(remaining.area,q['remaining_main_area_mm2'],abs_tol=1e-8)
 assert math.isclose(remaining.area+window.area,main.area,abs_tol=1e-8)
 capacity=2*remaining.area;deficit=required-capacity
 rows.append({'clearance_Linf_mm':q['clearance_Linf_mm'],'fixed_courtyard_box_area_mm2':required,'optimistic_two_face_remaining_XY_area_mm2':capacity,'required_minus_capacity_mm2':deficit,'area_condition':'FAIL_FOR_THIS_COURTYARD_BOX_PLANE_MODEL' if deficit>1e-6 else 'AREA_ONLY_NOT_EXCLUDED_NOT_A_PACKING_SOLUTION'})
sources=[Path(__file__),S/'native-check.json',S/'sweep-check.json',S/'review-manifest.json']
report={'status':'CONDITIONAL_FIXED_PLANE_CAPACITY_BOUND_NOT_UNIVERSAL_3D_IMPOSSIBILITY','fixed_refs_all_retained':338,'moving65_separate_not_charged_to_fixed_area':True,'required_fixed_courtyard_box_area_mm2':required,'assumptions':['One fixed PCB with unchanged native XY outline and unqualified Z2.15..2.75mm.','Reserve conservative continuous0..45deg moving-window of prior screen.','338 native courtyard bounding boxes, axis-aligned/90deg placements, disjoint on each face and contained in remaining PCB XY.','Both whole faces counted with no height/shadow/routing/edge/assembly penalty: optimistic capacity only.','Clearance values and proxies are sensitivity assumptions, not validated manufacturing/safety limits.'],'scenarios':rows,'next_action':'For0.10/0.20mm reserved-window candidates this same-plane box model cannot retainall338. Change fixed PCB Z/architecture or qualifying part footprints/placements together with battery/servo/camera; do not merely cut a window and delete required parts. Lower-clearance area survival is not a 3D fit.','full_body_mass_force_safety_health_runtime_proven':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p) for p in sources}}
(O/'capacity-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(rows))
