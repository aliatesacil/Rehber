// COMPOSITE DECK CANDIDATE. Bond/material/process/loads are NOT qualified.
use <../v23-dynamic-flex/carrier-port.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v34-short-camera-profile/short_camera_profile.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <guard_seam.scad>
angle=0;part="assembly";probe=0;$fn=48;
supports38=[[31.8, 28.8], [31.8, 38.2], [44.0, 36.8]];
wire_rect38=[28.499999618530275, 23.273398033941998, 35.519998931884764, 27.534479261640985];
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
