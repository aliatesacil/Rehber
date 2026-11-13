// Inside-body servo study. Closed outer limit only, NOT a manufacturing assembly.
// Electronics/battery rerouting, rated dynamic flex and protective bellows are pending.
use <../v11/rehber_mini.scad>
$fn=48;
part="assembly"; angle=0; show_strap=true;
W=47; L=41; D=9.85;
hinge=[23,25.1,6.35];
module rounded(w,l,h,r){linear_extrude(h) hull() for(x=[r,w-r]) for(y=[r,l-r]) translate([x,y]) circle(r=r);}
module sweep_well(){translate([22.65,21.8,3.3])cube([23.55,18.4,25]);}
module base(){difference(){
 rounded(W,L,9.25,5);
 translate([1,1,1])rounded(45,39,9,4);
 sweep_well();
 for(x=[-.1,45.9])translate([x,19.5,1.5])cube([1.2,2,1]);
}}
module roof(){difference(){translate([0,0,9.25])rounded(W,L,.6,5);sweep_well();}}
module servo(){translate([2.8,2.4,3])cube([21.2,15,6]);}
// All servo mounting tabs, output geometry and lead paths require supplier drawings.
module servo_reservation(){translate([2.3,1.9,2.9])cube([22.2,16,6.25]);}
module pcb_plane(){translate([1.5,1.5,2.15])rounded(44,38,.6,3.5);}
module pose(a=angle){translate(hinge)rotate([a,0,0])translate([-hinge[0],-hinge[1],-hinge[2]])children();}
module carrier(){difference(){union(){
 translate([23,25.1,3.65])rounded(22.2,14.3,6.2,.5);
 translate([23,25.1,6.35])rotate([0,90,0])cylinder(r=1.05,h=22.2);
 }
 // Camera box clearance and optical opening. Lens/FFC centers not yet sourced.
 translate([23.45,26.35,4.15])cube([21.3,12.6,5.41]);
 translate([23.45,26.35,9.5])rounded(21.3,12.6,.5,.2);
 translate([22.9,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=22.4);
}}
module camera(){translate([23.5,26.4,4.15])cube([21.2,12.5,5.3]);}
module glass(){translate([23.45,26.35,9.55])rounded(21.3,12.6,.3,.2);}
module moving(){carrier();camera();glass();}
module pin(){translate([21.7,25.1,6.35])rotate([0,90,0])cylinder(d=1.2,h=24.5);}
module bearings(){for(x=[21.7,45.25])difference(){
 translate([x,23.95,5.2])cube([.95,2.3,2.3]);
 translate([x-.01,25.1,6.35])rotate([0,90,0])cylinder(d=1.4,h=.97);
}}
module fixed(){base();roof();bearings();}
// Nominal pulley swept envelope; actual cable/clutch and bellows are not modeled as solids.
module sector_reservation(){translate([22.7,25.1,6.35])rotate([0,90,0])cylinder(r=3,h=.25);}
module assembly(){
 color([.23,.28,.32,.5])base();color([.28,.32,.36,.8])roof();
 color([.05,.55,.35,.25])pcb_plane();
 color([1,.48,.08])servo();color([.75,.78,.8])pin();color("Silver")bearings();
 pose(){color([.1,.55,.8])carrier();color([.1,.12,.14])camera();color([.15,.8,.95,.6])glass();}
 if(show_strap)straps();
}
if(part=="assembly")assembly();
if(part=="fixed")fixed();
if(part=="base")base();
if(part=="roof")roof();
if(part=="servo")servo();
if(part=="servo_reservation")servo_reservation();
if(part=="carrier")pose()carrier();
if(part=="camera")pose()camera();
if(part=="moving")pose()moving();
if(part=="closed_body") {fixed();servo();pose(0)moving();pin();}
if(part=="open_body") {fixed();servo();pose(45)moving();pin();}
if(part=="moving_fixed_collision")intersection(){pose()moving();fixed();}
if(part=="moving_servo_collision")intersection(){pose()moving();servo_reservation();}
if(part=="sector_fixed_collision")intersection(){sector_reservation();fixed();}
if(part=="section")difference(){assembly();translate([-80,-80,-1])cube([300,100.5,50]);}
