import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native PCB contact clearance and carrier material accounting."""
from pathlib import Path
import os,json,hashlib,math
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-carrier-mount-'+k.lower())
import pcbnew as p
from shapely.geometry import Point,box,Polygon
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
parent=R/'hardware/v10/research/front-socket-clearance-moving';file=parent/'rehber-clearance-moving-camera.kicad_pcb';reference=json.loads((parent/'native-check.json').read_text());assert reference['source_sha256'][str(file.relative_to(R))]==sha(file)
b=p.LoadBoard(str(file));outline=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline)and outline.OutlineCount()==1
board=Polygon([(p.ToMM(outline.Outline(0).CPoint(i).x)+23.25,p.ToMM(outline.Outline(0).CPoint(i).y)+23.95)for i in range(outline.Outline(0).PointCount())]);courts=[];pads=[]
for f in b.GetFootprints():
 if f.GetLayer()!=p.F_Cu:continue
 boxes=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==p.F_CrtYd];assert boxes
 lo=[min(q.GetLeft()for q in boxes),min(q.GetTop()for q in boxes)];hi=[max(q.GetRight()for q in boxes),max(q.GetBottom()for q in boxes)];rect=[v/1000 for v in [*lo,*hi]];q=next(q for q in reference['native_rectangles']if q['ref']==f.GetReference());assert rect==q['rect_um']
 courts.append((f.GetReference(),box(lo[0]/1e6+23.25,lo[1]/1e6+23.95,hi[0]/1e6+23.25,hi[1]/1e6+23.95)))
for f in b.GetFootprints():
 for q in f.Pads():
  assert q.GetDrillSize().x==0 and q.GetDrillSize().y==0
  if not q.IsOnLayer(p.F_Cu):continue
  z=q.GetBoundingBox();pads.append((f.GetReference()+'.'+q.GetNumber(),box(p.ToMM(z.GetLeft())+23.25,p.ToMM(z.GetTop())+23.95,p.ToMM(z.GetRight())+23.25,p.ToMM(z.GetBottom())+23.95)))
assert not list(b.GetTracks())
build=json.loads((O/'build-check.json').read_text());rows=[]
for x,y in build['support_centers_mm']:
 disk=Point(x,y).buffer(.6,resolution=64);assert board.covers(disk)
 nearest=min((disk.distance(poly),ref)for ref,poly in courts);pad=min((disk.distance(poly),ref)for ref,poly in pads)
 assert nearest[0]>=.19 and pad[0]>=.19
 rows.append({'center_mm':[x,y],'native_edge_gap_mm':disk.distance(board.boundary),'nearest_F_courtyard_gap_mm':nearest[0],'nearest_F_courtyard_ref':nearest[1],'nearest_native_F_pad_bbox_gap_mm':pad[0],'nearest_F_pad_ref':pad[1]})
native=json.loads((O/'native-check.json').read_text());parts={q['label']:q for q in native['results']if q['probe']==0};expected={'polymer':1,'steel':1,'insulation':1,'frame_bond':1,'camera_bond':1,'spacers':3,'PCB_bond':3,'carrier':1}
for ref,count in expected.items():assert parts[ref]['watertight']and parts[ref]['winding_consistent']and parts[ref]['edge_connected_components']==count,ref
material_volumes={k:parts[k]['volume_mm3']for k in expected if k!='carrier'}
assert Polygon(build['support_centers_mm']).covers(board.centroid)
report={'status':'PASS_FORWARD_MOUNT_NATIVE_CONTACT_CLEARANCE_AND_TYPED_TOPOLOGY_NOT_STRENGTH','supports':rows,'actual_native_board_edges_and_all_F_pad_bboxes_checked':True,'mount_origin_mm':[23.25,23.95,2.85],'native_outline_world_XY_mm':list(board.exterior.coords),'support_triangle_covers_PCB_geometric_centroid_NOT_mass_CG':True,'source_board_has_no_tracks_or_drills_so_future_routing_REQUIRES_reaudit':True,'contact_diameter_mm':1.2,'part_volume_mm3':material_volumes,'mass_coefficients_g_per_density_g_cm3':{k:v/1000 for k,v in material_volumes.items()},'mass_formula':'sum(volume_mm3 / 1000 * selected_density_g_cm3); camera/PCB/glass/straps/etc excluded','no_material_grade_density_or_actual_weight_claimed':True,'PCB_bond_area_probe':next(q for q in native['results']if q['probe']==14),'bond_area_is_NOT_bond_strength_or_retention_qualification':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),file,parent/'native-check.json',O/'build-check.json',O/'native-check.json']},'physical_test':False,'goal_complete':False}
(O/'mount-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
