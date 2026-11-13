// v09 DIMENSIONAL CONCEPT. No manufacturing-ready seals, latches, circuit or camera.
// Body exactly 47 x 41 x 9.85 mm including flush controls and recessed strap slots.
include <components.scad>
$fn=64; part="assembly";
W=47; L=41; D=9.85; split=8.65; band_w=24; short_l=55; long_l=145;
module rr2(w,l,r){hull()for(x=[r,w-r])for(y=[r,l-r])translate([x,y])circle(r=r);}
module rr(w,l,h,r){linear_extrude(h)rr2(w,l,r);}
module base(){difference(){union(){
 difference(){rr(W,L,split,5);translate([1,1,1])rr(W-2,L-2,split,4);}
 // Blind band slot supports; inner wall retained. Locking mechanism is unspecified.
 for(x=[0,W-2.8])translate([x,3,1])cube([2.8,L-6,3.1]);
 }
 for(x=[-.1,W-1.8])translate([x,8.2,1.5])cube([1.9,24.6,1.8]);
}}
module lid(){difference(){rr(W,L,1.2,5);
 translate([33,10.5,-.1])cylinder(d=6.8,h=1.4);
 translate([33,10.5,.6])cylinder(d=8.2,h=.7);
 for(q=[[12,11],[12,19]])translate([q[0],q[1],-.1])cylinder(d=5.2,h=1.4);
 // Acoustic and pressure apertures. Membrane seats only reserved, not qualified.
 for(x=[28:2:36])translate([x,29,-.1])cylinder(d=.6,h=1.4);
 translate([21,31,-.1])cylinder(d=.5,h=1.4);
}}
module window(){cylinder(d=8,h=.5);}
module button(){cylinder(d=5,h=.6);}
module board(){translate([2,2,4.45])rr(43,37,.6,2.5);}
module strap(len=55,holes=false){difference(){rr(len,24,1.5,3);
 // Antenna section nearest the housing stays solid. Cut/bend qualification required.
 if(holes)for(x=[57:7:len-8])translate([x,12,-.1])rr(3,2,1.7,.8);
}}
module buckle(){difference(){rr(8,28,2,2);translate([2,2,-.1])rr(4,24,2.2,1);}translate([1,13,1])cube([6,1,1.5]);}
module keeper(){difference(){rr(5,27,5,1);translate([-.1,1.5,1])cube([5.2,24,3]);}}
module straps(){
 color([.13,.16,.18])translate([1.6,32.5,1.65])rotate([0,0,180])strap(short_l,false);
 color([.13,.16,.18])translate([W-1.6,8.5,1.65])strap(long_l,true);
 color("Silver")translate([-short_l-4,6.5,1.45])buckle();
 color([.09,.11,.13])translate([-short_l+12,7,.75])keeper();
}
module shell(){base();translate([0,0,split])lid();}
module assembly(explode=0){
 color([.20,.24,.27])base();
 color("SeaGreen")board();electronic_envelopes();
 color([.25,.29,.32])translate([0,0,split+explode])lid();
 color([.08,.27,.35])translate([33,10.5,9.30+explode])window();
 for(i=[0,1])color(i==0?[1,.32,.05]:[.07,.09,.10])translate([12,11+8*i,9.25+explode])button();
 // No extra top protrusion or liner outside the 9.85mm body budget.
 straps();
}
if(part=="base")base();if(part=="lid")lid();if(part=="window")window();if(part=="button")button();
if(part=="board")board();if(part=="strap_short")strap(short_l,false);if(part=="strap_long")strap(long_l,true);
if(part=="buckle")buckle();if(part=="keeper")keeper();if(part=="assembly")assembly();if(part=="exploded")assembly(14);
if(part=="section")difference(){assembly();translate([-100,-100,-1])cube([400,120.5,100]);}
