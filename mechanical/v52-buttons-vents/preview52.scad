// Visual preview of the v57/v52 device: case, dual-key skin, recessed window,
// lid + bellows at `angle`, and the 55/130 mm LSR strap. Rendering only.
use <buttons_vents52.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
angle=0;show_strap=true;$fn=48;
module rr(w,l,h,r){linear_extrude(h)offset(r)square([w-2*r,l-2*r]);}
// v57 strap: 24 mm LSR, 1.6 mm, arms 55 / 130 mm, POM buckle on the short arm.
module arm57(len,holes){difference(){
 translate([0,0,0])rr(len,24,1.6,3);
 if(holes)for(x=[40:7:len-10])translate([x,11,-.1])rr(3,2,1.8,.8);}}
module buckle57(){difference(){rr(8,28,2,2);translate([2,2,-.1])rr(4,24,2.2,1);}translate([1,13,1])cube([6,1,1.5]);}
module strap57(){
 color([.10,.12,.14])translate([0,32.5,.6])rotate([0,0,180])arm57(55,false);
 color([.10,.12,.14])translate([47,8.5,.6])arm57(130,true);
 color([.86,.86,.82])translate([-58.5,6.5,.3])buckle57();}   // strap end (X -55) passes through the buckle slot
module device52(){
 color([.20,.24,.28])fixed52();
 color([.95,.45,.10])skin52();
 pose20(angle){color([.18,.42,.70])carrier52();color([.08,.09,.10])camera52();color([.55,.85,.95,.7])glass52();}
 color([.85,.30,.55,.55])guard(angle);
 if(show_strap)strap57();}
device52();
