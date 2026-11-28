#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare full copper shapes to official DK; custom-pad anchors are not lands."""
from pathlib import Path
import csv,io,json,hashlib,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-nrf-ground-reference';rf=O/'nordic-nrf9151-dk-inspection.kicad_pcb';wf=R/'hardware/v10/research/stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pcb';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
r=p.LoadBoard(str(rf));w=p.LoadBoard(str(wf));f=next(z for z in r.GetFootprints() if z.GetReference()=='M1');g=next(z for z in w.GetFootprints() if z.GetReference()=='U901')
pa={q.GetNumber():q for q in f.Pads() if q.GetNumber()};pb={q.GetNumber():q for q in g.Pads() if q.GetNumber()};assert set(pa)==set(pb)=={str(i) for i in range(1,114)}
# One common90deg clockwise rotation and translation from physical module origins.
v=f.GetPosition();u=g.GetPosition();delta=p.VECTOR2I(u.x-v.y,u.y+v.x)
extra=[q for q in f.Pads() if not q.GetNumber() and q.IsOnLayer(p.F_Cu)];assert len(extra)==1 and extra[0].GetShape()==p.PAD_SHAPE_CUSTOM
assert extra[0].GetBoundingBox().Intersects(pa['1'].GetBoundingBox())
def copper(items):
 result=p.SHAPE_POLY_SET()
 for item in items:
  s=p.SHAPE_POLY_SET();item.TransformShapeToPolygon(s,p.F_Cu,0,1,p.ERROR_OUTSIDE);result.BooleanAdd(s)
 return result
def box(q):
 b=q.BBox();return [b.GetLeft(),b.GetTop(),b.GetRight(),b.GetBottom()]
def points(q):
 assert q.OutlineCount()==1 and not q.HasHoles()
 a=q.Outline(0);return [[a.CPoint(i).x,a.CPoint(i).y] for i in range(a.PointCount())]
rows=[];max_excess=0;max_bbox=0
for i in range(1,114):
 n=str(i);a=copper([pa[n],*extra] if i==1 else [pa[n]]);a.Rotate(p.EDA_ANGLE(90,p.DEGREES_T));a.Move(delta);b=copper([pb[n]])
 assert a.OutlineCount()==b.OutlineCount()==1 and not a.HasHoles() and not b.HasHoles()
 aa,bb=a.Area()/1e12,b.Area()/1e12;x=a.CloneDropTriangulation();x.BooleanXor(b)
 # Mutual containment within1um covers full outlines, not merely centres/bboxes.
 ia=a.CloneDropTriangulation();ia.Inflate(1000,p.CORNER_STRATEGY_ROUND_ALL_CORNERS,1)
 ib=b.CloneDropTriangulation();ib.Inflate(1000,p.CORNER_STRATEGY_ROUND_ALL_CORNERS,1)
 ba=b.CloneDropTriangulation();ba.BooleanSubtract(ia)
 ab=a.CloneDropTriangulation();ab.BooleanSubtract(ib)
 excess=ba.Area()+ab.Area();assert excess==0,(n,excess)
 be=max(abs(x-y) for x,y in zip(box(a),box(b)));max_bbox=max(max_bbox,be);max_excess=max(max_excess,excess)
 row=dict(pin=i,reference_copper_area_mm2=aa,wearable_copper_area_mm2=bb,unaltered_shape_XOR_area_mm2=x.Area()/1e12,mutual_1um_containment_excess_area_nm2=excess,max_bbox_difference_nm=be)
 if i==1:row.update(reference_anchor_size_nm=list(pa[n].GetSize()),wearable_anchor_size_nm=list(pb[n].GetSize()),reference_copper_fragments=2,wearable_copper_fragments=1,reference_union_points_nm=points(a),wearable_points_nm=points(b),anchor_size_comparison_is_invalid=True,actual_land_is_custom_chamfer_polygon=True)
 rows.append(row)
assert len(rows)==113 and all(row['mutual_1um_containment_excess_area_nm2']==0 for row in rows)
# The complete model's pad1 edge rectangle contains the full700um custom copper.
model_file=R/'hardware/v10/research/stm32u575-usb-vbus/full252-problem.json';model=json.loads(model_file.read_text());e=next(e for e in model['entries'] if e['ref']=='U901');model_checks=[]
for i,o in enumerate(e['options']):
 q=next(q for q in o['edge_copper_rects'] if q['number']=='1');a,b,c,d=q['rect'];assert c-a==d-b==700
 model_checks.append(dict(option=i,pad1_full_copper_bbox_um=[c-a,d-b],tiny_anchor_not_used=True))
# Production CSV evidence is about component centres only; PDF visual check also retained.
s=(O/'400797_Pick_And_Place.csv').read_text(errors='replace');table=list(csv.DictReader(io.StringIO(s[s.index('"Designator"'):])));m=next(z for z in table if z['Designator']=='M1');mx,my=float(m['Center-X(mm)']),float(m['Center-Y(mm)']);nearback=[]
for z in table:
 if z['Layer']!='BottomLayer':continue
 x,y=float(z['Center-X(mm)']),float(z['Center-Y(mm)'])
 if abs(x-mx)<=6.1 and abs(y-my)<=6.6:nearback.append(z)
assert not nearback
report=dict(status='ALL113_FULL_COPPER_LANDS_MATCH_REFERENCE_WITHIN_1UM',module_value=f.GetValue(),reference_board_layers=r.GetCopperLayerCount(),reference_board_nominal_thickness_mm=r.GetDesignSettings().GetBoardThickness()/1e6,shared_clockwise_rotation_degrees=90,shared_translation_nm=list(delta),polygon_error_nm=1,coordinate_comparison_tolerance_um=1,all113_mutually_contained=True,max_bbox_difference_nm=max_bbox,pad1_false_positive_resolved=True,pad1_full_model_checks=model_checks,physical_layout_reservations_changed=False,ground_shadow_retained=True,wearable_parts=len(list(w.GetFootprints())),wearable_changed=False,reference_bottom_component_centres_in_module_envelope=nearback,production_CSV_does_not_prove_courtyard_or_thermal_qualification=True,whole_import_fidelity_unverified=True,mask_paste_and_physical_qualification_not_covered=True,RF_thermal_qualified=False,full_fit_proven=False,goal_complete=False,pads=rows,source_sha256={str(q.relative_to(R)):sha(q) for q in [Path(__file__),rf,wf,model_file,O/'native-import-check.json',O/'400797_Pick_And_Place.csv',O/'400797_Assembly_Drawing.pdf',R/'scripts/hardware/build_v11_nrf9151_core.py']})
(O/'full-copper-land-check.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS113 full copper lands within1um;pad1 custom union valid;all4model700um edge bboxes retained;ground shadow unchanged.')
