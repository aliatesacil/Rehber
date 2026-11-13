// Conditional native courtyard/height reservations only; no retention design.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v38-guard-fit-mount/guard_fit_mount.scad>
use <../v38-guard-fit-mount/guard_seam.scad>
angle=0;probe=0;part="none";$fn=48;
module orient41(){translate([21.15,18.7,2.8])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}
module oldorient41(){translate([44.2,18.8,2.8])multmatrix([[-1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]])children();}
module blade41(){orient41()union(){cube([12,6.2,.4]);
// C902 height 1.35 PROJECT SCREEN, not supplier maximum
translate([1.9549999999999983,2.4250009999999946,.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
// U3 height 1.35 PROJECT SCREEN, not supplier maximum
translate([6.599999999999994,3.2750000000000057,.4])cube([2.200000000000003,2.4499999999999886,1.35]);
// C17 height 1.35 PROJECT SCREEN, not supplier maximum
translate([0.7950000000000017,3.944999999999993,.4])cube([3.010000000000005,1.5100000000000051,1.35]);
// C14 height 1.35 PROJECT SCREEN, not supplier maximum
translate([9.064999999999998,2.9150000000000063,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// C18 height 1.35 PROJECT SCREEN, not supplier maximum
translate([4.064999999999998,4.665000000000006,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// J2102 height 0.17 PROJECT SCREEN, not supplier maximum
translate([1.1749999999999972,0.5250000000000057,.4])cube([9.650000000000006,1.3499999999999943,0.17]);
// R12 height 1.35 PROJECT SCREEN, not supplier maximum
translate([4.700000000000003,2.2249999999999943,.4])cube([1.3999999999999915,0.9000000000000057,1.35]);
// C13 height 1.35 PROJECT SCREEN, not supplier maximum
translate([4.064999999999998,3.364999999999995,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// R11 height 1.35 PROJECT SCREEN, not supplier maximum
translate([9.045000000000002,4.655000000000001,.4])cube([1.9099999999999966,0.9899999999999949,1.35]);
}}
module oldblade41(){oldorient41()union(){cube([14.8,6.2,.4]);
// C902 height 1.35 PROJECT SCREEN, not supplier maximum
translate([1.9549999999999983,2.4250009999999946,.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
// U3 height 1.35 PROJECT SCREEN, not supplier maximum
translate([8.599999999999994,3.2750000000000057,.4])cube([2.200000000000003,2.4499999999999886,1.35]);
// C17 height 1.35 PROJECT SCREEN, not supplier maximum
translate([1.1949999999999932,3.944999999999993,.4])cube([3.010000000000005,1.5100000000000051,1.35]);
// C14 height 1.35 PROJECT SCREEN, not supplier maximum
translate([11.564999999999998,3.7650000000000006,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// C18 height 1.35 PROJECT SCREEN, not supplier maximum
translate([5.564999999999998,4.665000000000006,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// J2102 height 0.17 PROJECT SCREEN, not supplier maximum
translate([1.5750000000000028,0.5250000000000057,.4])cube([9.649999999999991,1.3499999999999943,0.17]);
// R12 height 1.35 PROJECT SCREEN, not supplier maximum
translate([7.299999999999997,2.3499999999999943,.4])cube([1.4000000000000057,0.9000000000000057,1.35]);
// C13 height 1.35 PROJECT SCREEN, not supplier maximum
translate([5.564999999999998,3.364999999999995,.4])cube([1.8700000000000045,0.9699999999999989,1.35]);
// R11 height 1.35 PROJECT SCREEN, not supplier maximum
translate([10.844999999999999,2.305000000000007,.4])cube([1.9099999999999966,0.9899999999999949,1.35]);
}}
module nativehost41(){
// unchanged host C23 broad height screen
translate([23.799999999999997,20.33,2.26])cube([1.8700000000000045,0.9699999999999989,5.28]);
// unchanged host SW1 broad height screen
translate([18.102000000000004,31.00200000000001,2.26])cube([4.75,3.25,5.28]);
// unchanged host SW202 broad height screen
translate([23.325000000000003,17.775000000000006,2.26])cube([3.75,2.4499999999999886,5.28]);
// unchanged host C502 broad height screen
translate([19.573999999999998,31.22200000000001,-3.04])cube([1.5100000000000051,3.009999999999991,5.08]);
// unchanged host C201 broad height screen
translate([21.447999999999993,31.99600000000001,-3.04])cube([1.5500000000000114,2.6499999999999773,5.08]);
}
module mechanism41(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}
if(probe==1)intersection(){blade41();fixed25();}
if(probe==2)intersection(){blade41();union(){servo();battery25();tray25();aux25();mod40();holder40();caps40();flexbody40();}}
if(probe==3)intersection(){blade41();mechanism41();}
if(probe==4)intersection(){blade41();nativehost41();}
if(probe==5)intersection(){blade41();union(){pose(angle){carrier38();moving38();camera38();}guard38(angle);coil38();}}
if(probe==6)intersection(){oldblade41();mechanism41();}
if(part=="module")blade41();if(part=="oldmodule")oldblade41();
