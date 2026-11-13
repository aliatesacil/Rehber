//v54 populated energy card: courtyard XY, max body Z, planned plane windows. Not process-qualified.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
probe=0;part="none";$fn=48;
module plate54(){translate([0,0,7.01])linear_extrude(height=0.78)polygon([[2, 31.35], [20.55, 31.35], [20.55, 35.0], [22.8, 35.0], [22.8, 39.4], [4.4, 39.4], [2, 37]]);}
module parts54(){
//C1
translate([4.1, 37.65, 7.51])cube([1.97, 1.07, 0.93]);
//C10
translate([10.9, 31.7, 7.51])cube([3.11, 1.61, 1.33]);
//C11
translate([10.75, 33.45, 7.51])cube([3.11, 1.61, 1.33]);
//C12
translate([12.85, 36.95, 6.36])cube([1.07, 1.97, 0.73]);
//C2
translate([4.85, 37.65, 6.36])cube([1.97, 1.07, 0.73]);
//C25
translate([6.8, 37.65, 6.36])cube([1.97, 1.07, 0.73]);
//C3
translate([13.9, 37.65, 6.36])cube([1.97, 1.07, 0.73]);
//C4
translate([6.15, 35.55, 7.51])cube([1.61, 3.11, 1.33]);
//C5
translate([20.05, 35.6, 7.51])cube([1.61, 3.11, 1.33]);
//C501
translate([7.75, 35.65, 7.51])cube([1.61, 3.11, 1.33]);
//C502
translate([9.35, 35.65, 7.51])cube([1.61, 3.11, 1.33]);
//C503
translate([10.9, 37.7, 6.36])cube([1.97, 1.07, 0.73]);
//C6
translate([3.05, 36.05, 7.51])cube([3.11, 1.61, 1.33]);
//C7
translate([18.3, 31.6, 5.96])cube([1.61, 3.11, 1.13]);
//C8
translate([3.25, 31.65, 5.96])cube([1.61, 3.11, 1.13]);
//C9
translate([3.25, 34.75, 5.96])cube([1.61, 3.11, 1.13]);
//L1
translate([2.45, 31.6, 7.51])cube([4.3, 4.0, 1.53]);
//L2
translate([14.8, 31.6, 7.51])cube([3.45, 2.85, 1.53]);
//Q1
translate([18.3, 35.25, 5.76])cube([4.01, 3.55, 1.33]);
//R1
translate([10.15, 31.6, 6.7])cube([1.0, 1.5, 0.39]);
//R10
translate([4.85, 31.65, 6.7])cube([1.5, 1.0, 0.39]);
//R2
translate([2.25, 35.25, 6.7])cube([1.0, 1.5, 0.39]);
//R3
translate([4.85, 35.25, 6.7])cube([1.5, 1.0, 0.39]);
//R4
translate([4.85, 36.2, 6.7])cube([1.5, 1.0, 0.39]);
//R5
translate([8.9, 37.35, 6.56])cube([2.01, 1.09, 0.53]);
//R6
translate([15.85, 37.35, 6.56])cube([2.01, 1.09, 0.53]);
//R7
translate([16.8, 36.35, 6.7])cube([1.5, 1.0, 0.39]);
//U1
translate([6.75, 31.6, 7.51])cube([4.05, 3.65, 1.13]);
//U2
translate([18.2, 31.6, 7.51])cube([2.024, 2.935, 0.955]);
//U501
translate([9.95, 35.25, 6.56])cube([1.65, 1.97, 0.53]);
}
module card54(){plate54();parts54();}
module speaker53(){translate([5.1, 31.0, 2.54])cube([13.0, 8.0, 3.6]);}
if(probe==1)intersection(){card54();fixed25();}
if(probe==2)intersection(){card54();union(){cell52();tray52();aux25();servo();}}
if(probe==3)intersection(){card54();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();module43();}}
if(probe==4)intersection(){card54();flex52();}
if(probe==5)intersection(){card54();speaker53();}
if(part=="card")card54();
