// Unqualified 1.35mm F-height SCREEN, not supplier maximum or full assembly.
use <../v25-health-under-battery/health_aux.scad>
use <../v24-moving-pcb/moving_pcb_reservations.scad>
use <../v23-dynamic-flex/carrier-port.scad>
use <../v23-dynamic-flex/rehber_dynamic_flex.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;
module front27(){
// R6
translate([27.179998999999995,19.938999999999993,2.26])cube([1.9100000000000108,0.9900000000000091,1.63]);
// U3
translate([38.303,22.132000000000005,2.26])cube([2.1999999999999886,2.4499999999999886,1.63]);
// C17
translate([34.245000000000005,19.295,2.26])cube([1.509999999999991,3.010000000000005,1.63]);
// C14
translate([35.86500000000001,21.655,2.26])cube([1.8700000000000045,0.9699999999999989,1.63]);
// C18
translate([37.22399999999999,22.733999999999995,2.26])cube([0.9699999999999989,1.8700000000000045,1.63]);
// Q501
translate([40.946,20.819000000000003,2.26])cube([3.4499999999999886,3.9099999999999966,1.63]);
// C23
translate([23.799999999999997,20.33,2.26])cube([1.8700000000000045,0.9699999999999989,1.63]);
// R502
translate([41.48599999999999,19.308999999999997,2.26])cube([0.9000000000000057,1.4000000000000057,1.63]);
// R12
translate([34.20400000000001,22.908,2.26])cube([0.9000000000000057,1.4000000000000057,1.63]);
// C13
translate([35.244,22.873000000000005,2.26])cube([1.8700000000000045,0.9699999999999989,1.63]);
// R11
translate([40.30500000000001,18.799999999999997,2.26])cube([0.9899999999999807,1.9099999999999966,1.63]);
}
module RF27(){translate([25.9,5.9,.51])cube([12.2,11.2,1.53]);}
module moving27(){pose20(angle){moving24(true);ported23();camera();glass();cam();}guard(angle);flex23(angle);}
if(probe==0){color([.1,.6,.4])front27();color([.8,.2,.5])RF27();color([.4,.4,.4,.15])fixed25();color([.3,.5,.8,.2])moving27();}
if(probe==1)intersection(){front27();fixed25();}
if(probe==2)intersection(){front27();battery25();}
if(probe==3)intersection(){front27();servo();}
if(probe==4)intersection(){RF27();fixed25();}
if(probe==5)intersection(){front27();moving27();}
if(probe==6)intersection(){front27();union(){input_sweep21();output_sweep21();electronics22();}}
