//Selected3 native poses. R/C height bounds are not manufacturer qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
probe=0;$fn=48;
module selected53(){
//U101
translate([24.381999999999998, 20.883999999999993, 2.26])cube([2.200000000000003, 2.200000000000003, 0.73]);
//R403
translate([26.855, 21.495, 2.26])cube([1.0899999999999963, 2.009999999999998, 1.0300000000000002]);
//C23
translate([27.035000000000007, 23.435000000000006, 1.5799999999999998])cube([0.7299999999999969, 0.4299999999999997, 0.4600000000000002]);
}
module flex53(){difference(){flex52();translate([33.6,-1,-1])cube([20,50,20]);}}
if(probe==1)intersection(){selected53();fixed25();}
if(probe==2)intersection(){selected53();union(){servo();cell52();tray52();aux25();}}
if(probe==3)intersection(){selected53();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){selected53();union(){holder40();caps40();module43();}}
if(probe==5)intersection(){selected53();flex53();}
if(probe==0)flex53();
