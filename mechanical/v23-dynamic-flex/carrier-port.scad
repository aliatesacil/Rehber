// Candidate annular access only. Strength, clamping, real camera/leads pending.
use <rehber_dynamic_flex.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
part="carrier";angle=0;$fn=96;
module port23(){translate([25.05,25.1,6.35])rotate([0,90,0])difference(){cylinder(r=2.9,h=6.8);translate([0,0,-.01])cylinder(r=1.3,h=6.82);}}
module ported23(){difference(){import("../v20-helical-drive/stl/carrier-final.stl");port23();}}
if(part=="carrier")ported23();
if(part=="collision")intersection(){flex23(angle);pose20(angle)ported23();}
