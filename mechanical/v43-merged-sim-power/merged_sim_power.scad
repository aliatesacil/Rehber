// Original15 component project-height screens. Both static flexes and holding NOT qualified.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
probe=0;part="none";$fn=48;
module orient43(){translate([21.65,2.0,3.0])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}
module card43(){orient43()cube([16,6,.4]);}
module parts43(){orient43(){
// C902 conditional mounted-height 1.35
translate([6.920000000000002,4.739999999999995,0.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
// U910 conditional mounted-height 1.05
translate([8.674999999999997,0.07500000000000284,0.4])cube([6.8500000000000085,5.849999999999994,1.05]);
// C931 conditional mounted-height 1.35
translate([2.25,0.18000000000000682,0.4])cube([1.4899999999999949,0.9499979999999937,1.35]);
// C933 conditional mounted-height 1.35
translate([3.489999999999995,1.1800000000000068,0.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// U3 conditional mounted-height 0.85
translate([5.409999999999997,0.22499999999999432,0.4])cube([2.450000000000003,2.200000000000003,0.85]);
// C17 conditional mounted-height 1.35
translate([2.2900000000000063,4.269999999999996,0.4])cube([3.009999999999991,1.5100000000000051,1.35]);
// C14 conditional mounted-height 1.35
translate([3.489999999999995,2.2450000000000045,0.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// C18 conditional mounted-height 1.35
translate([2.2900000000000063,1.1800000000000068,0.4])cube([0.9699999999999989,1.8699999999999903,1.35]);
// C932 conditional mounted-height 1.35
translate([3.805000000000007,3.269999999999996,0.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
// R923 conditional mounted-height 1.35
translate([1.25,0.18000000000000682,0.4])cube([0.9499979999999937,1.4899999999999949,1.35]);
// C908 conditional mounted-height 1.35
translate([5.3799999999999955,4.739999999999995,0.4])cube([1.490000000000009,0.9499980000000079,1.35]);
// R12 conditional mounted-height 1.35
translate([2.355000000000004,3.2650000000000006,0.4])cube([1.3999999999999915,0.9000000000000057,1.35]);
// C930 conditional mounted-height 1.35
translate([3.8349999999999937,0.18000000000000682,0.4])cube([1.490000000000009,0.9499979999999937,1.35]);
// C13 conditional mounted-height 1.35
translate([1.25,3.805000000000007,0.4])cube([0.9699999999999989,1.8699999999999903,1.35]);
// R11 conditional mounted-height 1.35
translate([1.25,1.7199999999999989,0.4])cube([0.9899999999999949,1.9099999999999966,1.35]);
// J2102 conditional mounted-height 0.17
translate([3.174999999999997,0.5250000000000057,-0.17])cube([9.650000000000006,1.3499999999999943,0.17]);
// J2002 conditional mounted-height 0.17
translate([1.5499999999999972,3.5250000000000057,-0.17])cube([3.25,1.3499999999999943,0.17]);
}}
module module43(){card43();parts43();}
module host43(){
// unchanged host C905, project height bound
translate([23.327000999999996,7.561999999999998,2.26])cube([0.9499980000000079,1.490000000000009,5.28]);
// unchanged host J2001, project height bound
translate([23.375,3.549999999999997,2.26])cube([1.3499999999999943,3.25,0.45]);
// unchanged host SW202, project height bound
translate([23.325000000000003,17.775000000000006,2.26])cube([3.75,2.4499999999999886,5.28]);
// unchanged host C906, project height bound
translate([23.326999999999998,9.055999999999997,2.26])cube([0.9699999999999989,1.8700000000000045,5.28]);
// unchanged host C904, project height bound
translate([23.665000000000006,9.265,-3.04])cube([1.8699999999999903,0.9699999999999989,5.08]);
// unchanged host TP901, project height bound
translate([23.227000000000004,2.227000000000004,-3.04])cube([1.5499999999999972,1.5499999999999972,5.08]);
// unchanged host R922, project height bound
translate([23.754999999999995,4.3750009999999975,-3.04])cube([1.490000000000009,0.9499980000000079,5.08]);
// unchanged host FB901, project height bound
translate([24.455,6.025000000000006,-3.04])cube([1.4500000000000028,2.75,5.08]);
// unchanged host R206, project height bound
translate([23.001999999999995,6.109999999999999,-3.04])cube([0.9000000000000057,1.4000000000000057,5.08]);
}
if(probe==1)intersection(){module43();fixed25();}
if(probe==2)intersection(){module43();union(){servo();battery25();tray25();aux25();}}
if(probe==3)intersection(){module43();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){module43();host43();}
if(probe==5)intersection(){module43();union(){holder40();caps40();}}
if(part=="module")module43();
