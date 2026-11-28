import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Composite deck candidate; actual hinge core retained, no strength/mating claim."""
from pathlib import Path
import json,hashlib,math,itertools,re
import numpy as np,trimesh
from shapely.geometry import Polygon,box,Point,MultiPoint
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';M=R/'mechanical/v38-guard-fit-mount'
O.mkdir(exist_ok=True);M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
parent=R/'hardware/v10/research/front-socket-clearance-moving';n=json.loads((parent/'native-check.json').read_text());wire_source=R/'hardware/v10/research/camera-carrier-deck/coil-profile.json';wires=json.loads(wire_source.read_text());sources={Path(__file__),parent/'native-check.json',parent/'height-policy.json',wire_source};bounds=[]
for row in wires['meshes']:
 f=R/row['path'];assert sha(f)==row['SHA256'];sources.add(f);mesh=trimesh.load_mesh(f,process=True);mesh.apply_transform(trimesh.transformations.rotation_matrix(-math.radians(row['angle_deg']),[1,0,0],point=[0,25.1,6.35]));vertices=[]
 for tri in mesh.triangles:
  polygon=list(tri)
  for level,sign in [(3.75,1),(4.25,-1)]:
   clipped=[]
   for a,b in zip(polygon,polygon[1:]+polygon[:1]):
    aa=sign*(a[2]-level)>=0;bb=sign*(b[2]-level)>=0
    if aa:clipped.append(a)
    if aa!=bb:clipped.append(a+(b-a)*((level-a[2])/(b[2]-a[2])))
   polygon=clipped
  vertices.extend(polygon)
 if vertices:bounds.append([np.min(vertices,axis=0),np.max(vertices,axis=0)])
lo=np.min([b[0]for b in bounds],axis=0)-[.15,.15,0];hi=np.max([b[1]for b in bounds],axis=0)+[.15,.15,0];keepout=[float(lo[0]),float(lo[1]),float(hi[0]),float(hi[1])]
board=Polygon([(23.25,23.95),(44.95,23.95),(44.95,37.15),(42.95,39.15),(23.25,39.15)])
obstacles=[]
for q in n['native_rectangles']:
 if q['face']!='F':continue
 l,t,r,b=[v/1000 for v in q['rect_um']];obstacles.append(box(23.25+l,23.95+t,23.25+r,23.95+b))
# Pads sit within courtyards in this candidate. Reserve both actual native edge
# and nominal connector tool strip independently; no mount under the strip.
obstacles.extend([box(*keepout),box(28.454,24.275,30.954,38.829)])
blocked=unary_union(obstacles).buffer(.80);allowed=board.buffer(-.80).intersection(box(31.8,28.8,44.2,38.4)).difference(blocked)
points=[(round(float(x),3),round(float(y),3))for x in np.arange(31.8,44.201,.2)for y in np.arange(28.8,38.401,.2)if allowed.covers(Point(float(x),float(y)))]
assert len(points)>10;hull=list(MultiPoint(points).convex_hull.exterior.coords)[:-1]
triples=[p for p in itertools.combinations(hull,3)if min(math.dist(a,b)for a,b in itertools.combinations(p,2))>=6]
supports=max(triples,key=lambda p:Polygon(p).area);assert Polygon(supports).area>=25
for center in supports:
 disk=Point(center).buffer(.6,resolution=32);assert board.covers(disk)and not unary_union(obstacles).intersects(disk.buffer(.19))
seam=M/'guard_seam.scad';assert seam.is_file();guard_src=R/'mechanical/v19-collar-flanges/rehber_collar_flanges.scad';assert json.loads(re.search(r';B=(\[.*?\]);',guard_src.read_text()).group(1))==json.loads(re.search(r'seam_B38=(\[.*?\]);',seam.read_text()).group(1));sources|={seam,guard_src}
scad=M/'guard_fit_mount.scad';scad.write_text('''// COMPOSITE DECK CANDIDATE. Bond/material/process/loads are NOT qualified.
use <../v23-dynamic-flex/carrier-port.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v34-short-camera-profile/short_camera_profile.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <guard_seam.scad>
angle=0;part="assembly";probe=0;$fn=48;
supports38='''+json.dumps(supports)+''';
wire_rect38='''+json.dumps(keepout)+''';
module socket_relief38(){translate([23.45,24.175,0])cube([5.15,14.75,4.55]);}
module port38(){translate([28.5,25.1,6.35])rotate([0,90,0])difference(){cylinder(r=3.33,h=7.02);translate([0,0,-.01])cylinder(r=1.55,h=7.04);}}
module camera_pockets38(){
 // Center the complete upper module envelope in the old aperture; local relief
 // leaves0.1875mm polymer side walls. This thin section is NOT strength qualified.
 translate([23.3375,25.10,4.05])cube([.20,12.9,.55]);
 translate([44.65,27.15,4.05])cube([.2125,8.8,4.80]);
}
module polymer_base38(){difference(){ported23();translate([23.45,26.35,-1])cube([21.3,12.6,5.15]);socket_relief38();port38();camera_pockets38();}}
module deck_void38(){translate([0,0,3.85])linear_extrude(.30)plate_outline38();}
module polymer38(){difference(){polymer_base38();deck_void38();}}
module plate_outline38(){difference(){
 intersection(){projection(cut=true)translate([0,0,-3.90])ported23();translate([28.6,24])square([17,16]);}
 translate([wire_rect38[0],wire_rect38[1]])square([wire_rect38[2]-wire_rect38[0],wire_rect38[3]-wire_rect38[1]]);
}}
module steel38(){translate([0,0,3.90])linear_extrude(.20)plate_outline38();}
module insulation38(){translate([0,0,3.85])linear_extrude(.05)plate_outline38();}
module frame_bond38(){translate([0,0,4.10])linear_extrude(.05)intersection(){plate_outline38();projection(cut=true)translate([0,0,-4.151])polymer_base38();}}
module moving38(){translate([0,-.65,0])moving35();}
module camera38(){translate([-.0625,-.65,0])camera34();}
module camera_bond38(){translate([0,0,4.10])linear_extrude(.05)intersection(){plate_outline38();projection(cut=true)translate([0,0,-4.151])camera38();}}
module spacers38(){for(p=supports38)translate([p[0],p[1],3.35])cylinder(d=1.2,h=.50);}
module PCB_bond38(){for(p=supports38)translate([p[0],p[1],3.25])cylinder(d=1.2,h=.10);}
module carrier38(){polymer38();steel38();insulation38();frame_bond38();spacers38();PCB_bond38();}
function tag38(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module coil38(){assert(angle==0||angle==11.25||angle==22.5||angle==33.75||angle==45);import(str("../v37-camera-carrier-deck/stl/coil_",tag38(angle),".stl"));}
module collision_carrier38(){polymer38();steel38();insulation38();frame_bond38();spacers38();}
module core38(){translate([23.1,25.1,6.35])rotate([0,90,0])cylinder(r=1.4,h=22.0);}
if(part=="assembly"){color([.25,.55,.8,.65])pose(angle)polymer38();color([.7,.7,.72])pose(angle)steel38();color([.6,.6,.15])pose(angle)spacers38();color([.2,.6,.3,.5])pose(angle)moving38();color([.9,.5,.2,.6])pose(angle)camera38();color([.1,.6,.7])coil38();}
if(part=="polymer")polymer38();if(part=="steel")steel38();if(part=="insulation")insulation38();if(part=="frame_bond")frame_bond38();if(part=="camera_bond")camera_bond38();if(part=="spacers")spacers38();if(part=="PCB_bond")PCB_bond38();if(part=="carrier")carrier38();
if(probe==1)intersection(){collision_carrier38();moving38();}
if(probe==2)intersection(){pose(angle)carrier38();coil38();}
if(probe==3)intersection(){pose(angle)carrier38();fixed25();}
if(probe==4)intersection(){carrier38();camera38();}
if(probe==5)intersection(){core38();union(){difference(){ported23();carrier38();}difference(){polymer38();ported23();}}}
if(probe==6)intersection(){carrier38();cam();}
if(probe==7)intersection(){carrier38();pin();}
if(probe==8)intersection(){pose(angle)carrier38();union(){servo();battery25();}}
if(probe==9)intersection(){union(){steel38();insulation38();frame_bond38();spacers38();PCB_bond38();}glass();}
if(probe==10)intersection(){pose(angle)carrier38();guard38(angle);}
if(probe==11)intersection(){minkowski(){trimmed_flanges();sphere(r=.02,$fn=8);}difference(){ported23();carrier38();}}
if(probe==12)intersection(){pose(angle)moving38();guard38(angle);}
if(probe==13)intersection(){pose(angle)camera38();guard38(angle);}
if(probe==15)intersection(){pose(angle){moving38();camera38();}coil38();}
if(probe==20)difference(){guard(angle);guard38(angle);}
if(probe==21)difference(){guard38(angle);guard(angle);}
if(probe==16)intersection(){pose(angle)moving38();main35();}
module moving_bond_domain38(){minkowski(){trimmed_flanges();sphere(r=.02,$fn=8);}}
if(probe==17)intersection(){pose(angle)carrier38();difference(){guard38(angle);pose(angle)moving_bond_domain38();}}
if(probe==18)intersection(){guard38(angle);difference(){fixed25();collar_bond_zone();}}
if(probe==14)linear_extrude(1)intersection(){projection(cut=true)translate([0,0,-3.30])PCB_bond38();projection(cut=true)translate([0,0,-3.24])translate([0,-.65,0])pcb35();}
''')
report={'status':'FORWARD_PCB_CAMERA_MOUNT_AND_RESTORED_PERIMETER_CANDIDATE_NOT_QUALIFIED','steel_Z_mm':[3.90,4.10],'dielectric_Z_mm':[3.85,3.90],'frame_and_camera_bond_Z_mm':[4.10,4.15],'spacer_diameter_mm':1.2,'spacer_Z_mm':[3.35,3.85],'PCB_bond_Z_mm':[3.25,3.35],'support_centers_mm':supports,'support_triangle_area_mm2':Polygon(supports).area,'support_footprints_and_project_0p19_extra_clearance_outside_F_courts_and_tool_strip':True,'keepout_world_XY_mm':keepout,'keepout_method':'five inverse-posed coil meshes triangle-clipped Z3.75..4.25, unionXY plus0.15 each side','camera_X_shift_from_v34_mm':-.0625,'local_camera_pockets_min_nominal_side_wall_mm':.1875,'camera_nominal_max_envelope_side_gap_mm':.10,'pocket_strength_and_mount_tolerances_NOT_qualified':True,'camera_profile_mating_SKU_rails_and_FPC_NOT_qualified':True,'perimeter_restored_and_deck_materials_typed_without_overlap':True,'PCB_mount_translation_from_v36_mm':[0,-.65,0],'new_board_global_origin_mm':[23.25,23.95,2.85],'original_guard_geometry_NOT_removed_seam_material_added':True,'seam_B_points_match_frozen_original':True,'seam_radius_mm':.055,'rear_corner_radius_mm':.08,'rear_corner_local_Z_shift_mm':-.03,'seam_local_Z_shift_mm':-.01,'guard_pose_envelopes_NOT_inextensible_material_motion_or_fatigue_proof':True,'hinge_core_preservation_must_be_native_checked':True,'port_axial_X_mm':[28.5,35.52],'port_inner_outer_radius_mm':[1.55,3.33],'project_outer_port_radial_gap_mm':3.33-wires['outer_surface_radial_upper_bound_mm'],'PCB_contact_adhesive_plane_excluded_from_collision_query_separate_area_probe':True,'metal_grade_dielectric_adhesive_structural_force_and_fatigue_NOT_selected_or_qualified':True,'main_PCB_firmware_and_native_moving_PCB_NOT_modified':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources|{scad})},'physical_test':False,'goal_complete':False}
(O/'build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'supports':supports,'triangle_area_mm2':Polygon(supports).area,'keepout':keepout}))
