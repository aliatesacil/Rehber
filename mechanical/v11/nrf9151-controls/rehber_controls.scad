// v11: 47 x 41 x 9.85 mm catalog-part layout. NOT a released enclosure.
include <../components.scad>
$fn=64;part="assembly";
control_xy=[[20, 36.25], [25.0, 19.0]];
W=47;L=41;D=9.85;split=8.85;
module rr2(w,l,r){hull()for(x=[r,w-r])for(y=[r,l-r])translate([x,y])circle(r=r);}
module rr(w,l,h,r){linear_extrude(h)rr2(w,l,r);}
// Nominal wire passages follow existing strap channels; seal/strain relief absent.
module motor_wire_passages(){for(x=[-.1,45.9])translate([x,19.5,1.5])cube([1.2,2,1]);}
module plain_base(){difference(){rr(W,L,split,5);translate([1,1,1])rr(W-2,L-2,split,4);motor_wire_passages();}}
// Enlarged optical window covers camera allocation. Actual optic/connector drawing still required.
module plain_lid(){difference(){rr(W,L,1,5);
 translate([23.1,26.1,-.1])rr(21.8,13.3,1.2,.5);
 for(x=[6:2:16])translate([x,35,-.1])cylinder(d=.65,h=1.2);
 for(xy=control_xy)translate([xy[0],xy[1],-.1])cylinder(d=5.2,h=1.2);
}}
module board(){translate([0,0,2.6])linear_extrude(.6)polygon([[23,2],[43,2],[45,4],[45,37],[43,39],[4,39],[2,37],[2,31],[23,31]]);}
// UNSOURCED 0.30 mm optical-sheet envelope; retention and seal absent.
module window(){rr(21.8,13.3,.3,.5);}
module button(){cylinder(d=5,h=.6);}
// Thickened root contains motor; straps remain one band with unequal halves and one closure.
// Motor tab and wiring volumes are conservative rectangular reservations, not a mould design.
module strap(len=55,holes=false){difference(){union(){
 rr(len,24,1.5,3);rr(26,24,3.6,3);
 hull(){translate([25,0,0])cube([1,24,3.6]);translate([33,0,0])cube([1,24,1.5]);}
 }
 translate([9.6,8,.4])cube([10.6,7.9,2.8]);
 translate([-.1,11,.9])cube([10.1,2,1]);
 if(holes)for(x=[57:7:len-8])translate([x,12,-.1])rr(3,2,1.7,.8);
}}
module buckle(){difference(){rr(8,28,2,2);translate([2,2,-.1])rr(4,24,2.2,1);}translate([1,13,1])cube([6,1,1.5]);}
module keeper(){difference(){rr(5,27,5,1);translate([-.1,1.5,1])cube([5.2,24,3]);}}
module straps(){
 color([.12,.15,.17])translate([0,32.5,.6])rotate([0,0,180])strap(55);
 color([.12,.15,.17])translate([47,8.5,.6])strap(145,true);
 color("Silver")translate([-59,6.5,.6])buckle();
 color([.1,.12,.13])translate([-43,7,.3])keeper();
}
module shell(){base();translate([0,0,split])lid();}
module assembly(explode=0){
 color([.2,.24,.27])base();color("SeaGreen")board();control_switches(); // controls-only assembly; full electronics intentionally not represented
 color([.25,.29,.32])translate([0,0,split+explode])lid();
 color([.08,.27,.35])translate([23.1,26.1,9.55+explode])window();
 for(i=[0:1])color(i==0?[1,.32,.05]:[.1,.1,.12])translate([control_xy[i][0],control_xy[i][1],9.25+explode])button();
 straps();
}
if(part=="base")base();if(part=="lid")lid();if(part=="board")board();
if(part=="window")window();if(part=="button")button();
if(part=="strap_short")strap(55);if(part=="strap_long")strap(145,true);
if(part=="buckle")buckle();if(part=="keeper")keeper();
if(part=="assembly")assembly();if(part=="exploded")assembly(15);
if(part=="section")difference(){assembly();translate([-100,-100,-1])cube([400,120.5,100]);}

if(part=="modem_envelope")modem_envelope();
if(part=="modem_max_body")modem_max_body();

// Nominal printed/cast structures only. No retention, spring or force claim.
module supports(){for(xy=control_xy)translate([xy[0],xy[1],1])cylinder(d=3,h=1.6);}
module guides(){for(i=[0:1])translate([control_xy[i][0],control_xy[i][1],0])difference(){union(){translate([0,0,4.1])cylinder(d=3,h=4.75);translate([0,0,8.55])rotate([0,0,i==0?90:0])translate([-3.2,-.3,0])cube([6.4,.6,.5]);}translate([0,0,4.09])cylinder(d=1.4,h=4.98);}}
module base(){union(){plain_base();supports();}}
// Local lid coordinates: guides reach the underside at global z8.85.
module lid(){union(){plain_lid();translate([0,0,-split])guides();}}
module control_caps(){for(xy=control_xy)translate([xy[0],xy[1],9.25])button();}
module control_switches(){color("Gold")for(i=[0:1])translate([control_xy[i][0],control_xy[i][1],3.2])rotate([0,0,i==0?-90:0])translate([-1.6,-.95,0])cube([3.2,1.9,.6]);}
if(part=="caps")control_caps();
if(part=="guides")guides();
if(part=="supports")supports();
