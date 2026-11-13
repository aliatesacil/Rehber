use <vertical_esim.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;hostF=2.4;part="none";
module mainparts40(){
// C903
translate([25.060000000000002,10.364999999999995,-3.04])cube([0.9699999999999989,1.8700000000000045,5.08]);
// C904
translate([23.665000000000006,9.265,-3.04])cube([1.8699999999999903,0.9699999999999989,5.08]);
// FB901
translate([24.455,6.025000000000006,-3.04])cube([1.4500000000000028,2.75,5.08]);
// C905
translate([23.327000999999996,7.561999999999998,2.26])cube([0.9499980000000079,1.490000000000009,5.28]);
// SW202
translate([23.325000000000003,17.775000000000006,2.26])cube([3.75,2.4499999999999886,5.28]);
// C906
translate([23.326999999999998,9.055999999999997,2.26])cube([0.9699999999999989,1.8700000000000045,5.28]);
// TP901
translate([23.227000000000004,2.227000000000004,-3.04])cube([1.5499999999999972,1.5499999999999972,5.08]);
// R206
translate([23.001999999999995,6.109999999999999,-3.04])cube([0.9000000000000057,1.4000000000000057,5.08]);
// TP902
translate([25.227000000000004,2.227000000000004,-3.04])cube([1.5499999999999972,1.5499999999999972,5.08]);
// C935
translate([25.060000000000002,14.364999999999995,-3.04])cube([0.9699999999999989,1.8700000000000045,5.08]);
// C934
translate([25.060000000000002,12.364999999999995,-3.04])cube([0.9699999999999989,1.8700000000000045,5.08]);
}
if(probe==1)intersection(){mod40();fixed25();}
if(probe==2)intersection(){mod40();union(){servo();battery25();aux25();}}
if(probe==3)intersection(){mod40();mainparts40();}
if(probe==4)intersection(){flexbody40(hostF);union(){fixed25();servo();battery25();aux25();mainparts40();}}
if(probe==5)intersection(){union(){holder40();caps40();}union(){mod40();battery25();servo();aux25();mainparts40();}}
if(probe==6)intersection(){difference(){union(){holder40();caps40();}translate([20,0,0])cube([4,20,1.001]);}fixed25();}
if(part=="module")mod40();if(part=="flex")flexbody40(hostF);if(part=="holder"){holder40();caps40();}
