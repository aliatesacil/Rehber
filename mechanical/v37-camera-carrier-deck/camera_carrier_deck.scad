// COMPOSITE DECK CANDIDATE. Bond/material/process/loads are NOT qualified.
use <../v23-dynamic-flex/carrier-port.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v36-clearance-moving/clearance_moving.scad>
use <../v34-short-camera-profile/short_camera_profile.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
angle=0;part="assembly";probe=0;$fn=48;
supports37=[[31.8, 28.8], [33.0, 38.4], [44.0, 28.8]];
wire_rect37=[28.499999618530275, 23.273398033941998, 35.519998931884764, 27.534479261640985];
module socket_relief37(){translate([23.45,24.5,0])cube([5.15,15.1,4.55]);}
module port37(){translate([28.5,25.1,6.35])rotate([0,90,0])difference(){cylinder(r=3.33,h=7.02);translate([0,0,-.01])cylinder(r=1.55,h=7.04);}}
module camera_pockets37(){
 // Center the complete upper module envelope in the old aperture; local relief
 // leaves0.1875mm polymer side walls. This thin section is NOT strength qualified.
 translate([23.3375,25.75,4.05])cube([.20,12.9,.55]);
 translate([44.65,27.8,4.05])cube([.2125,8.8,4.80]);
}
module polymer37(){difference(){ported23();translate([0,0,-1])cube([50,50,5.15]);socket_relief37();port37();camera_pockets37();}}
module plate_outline37(){difference(){
 intersection(){projection(cut=true)translate([0,0,-3.90])ported23();translate([28.6,24])square([17,16]);}
 translate([wire_rect37[0],wire_rect37[1]])square([wire_rect37[2]-wire_rect37[0],wire_rect37[3]-wire_rect37[1]]);
}}
module steel37(){translate([0,0,3.90])linear_extrude(.20)plate_outline37();}
module insulation37(){translate([0,0,3.85])linear_extrude(.05)plate_outline37();}
module frame_bond37(){translate([0,0,4.10])linear_extrude(.05)intersection(){plate_outline37();projection(cut=true)translate([0,0,-4.151])polymer37();}}
module camera37(){translate([-.0625,0,0])camera34();}
module camera_bond37(){translate([0,0,4.10])linear_extrude(.05)intersection(){plate_outline37();projection(cut=true)translate([0,0,-4.151])camera37();}}
module spacers37(){for(p=supports37)translate([p[0],p[1],3.35])cylinder(d=1.2,h=.50);}
module PCB_bond37(){for(p=supports37)translate([p[0],p[1],3.25])cylinder(d=1.2,h=.10);}
module carrier37(){polymer37();steel37();insulation37();frame_bond37();spacers37();PCB_bond37();}
function tag37(a)=a==0?"0p0":a==11.25?"11p25":a==22.5?"22p5":a==33.75?"33p75":"45p0";
module coil37(){assert(angle==0||angle==11.25||angle==22.5||angle==33.75||angle==45);import(str("stl/coil_",tag37(angle),".stl"));}
module collision_carrier37(){polymer37();steel37();insulation37();frame_bond37();spacers37();}
module core37(){translate([23.1,25.1,6.35])rotate([0,90,0])cylinder(r=1.4,h=22.0);}
if(part=="assembly"){color([.25,.55,.8,.65])pose(angle)polymer37();color([.7,.7,.72])pose(angle)steel37();color([.6,.6,.15])pose(angle)spacers37();color([.2,.6,.3,.5])pose(angle)moving35();color([.9,.5,.2,.6])pose(angle)camera37();color([.1,.6,.7])coil37();}
if(part=="polymer")polymer37();if(part=="steel")steel37();if(part=="insulation")insulation37();if(part=="frame_bond")frame_bond37();if(part=="camera_bond")camera_bond37();if(part=="spacers")spacers37();if(part=="PCB_bond")PCB_bond37();if(part=="carrier")carrier37();
if(probe==1)intersection(){collision_carrier37();moving35();}
if(probe==2)intersection(){pose(angle)carrier37();coil37();}
if(probe==3)intersection(){pose(angle)carrier37();fixed25();}
if(probe==4)intersection(){carrier37();camera37();}
if(probe==5)intersection(){core37();union(){difference(){ported23();polymer37();}difference(){polymer37();ported23();}}}
if(probe==6)intersection(){carrier37();cam();}
if(probe==7)intersection(){carrier37();pin();}
if(probe==8)intersection(){pose(angle)carrier37();union(){servo();battery25();}}
if(probe==9)intersection(){union(){steel37();insulation37();frame_bond37();spacers37();PCB_bond37();}glass();}
if(probe==10)intersection(){pose(angle)carrier37();guard(angle);}
if(probe==11)intersection(){minkowski(){trimmed_flanges();sphere(r=.02,$fn=8);}difference(){ported23();polymer37();}}
if(probe==12)intersection(){pose(angle)moving35();guard(angle);}
if(probe==13)intersection(){pose(angle)camera37();guard(angle);}
if(probe==15)intersection(){pose(angle){moving35();camera37();}coil37();}
if(probe==14)linear_extrude(1)intersection(){projection(cut=true)translate([0,0,-3.30])PCB_bond37();projection(cut=true)translate([0,0,-3.24])pcb35();}
