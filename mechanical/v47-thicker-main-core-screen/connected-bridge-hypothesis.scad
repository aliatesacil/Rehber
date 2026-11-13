//Connected-outline hypothesis, not adopted native PCB.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
probe=0;$fn=48;
module board51(){translate([0,0,1.81])linear_extrude(height=0.8799999999999999)polygon([[23.0, 2.0], [23.0, 23.048], [22.8, 23.048], [21.2, 23.048], [21.2, 24.048], [21.2, 31.0], [2.0, 31.0], [2.0, 37.0], [4.0, 39.0], [22.8, 39.0], [22.8, 32.0], [22.8, 31.0], [22.8, 24.048], [23.0, 24.048], [23.5, 24.048], [45.0, 24.048], [45.0, 4.0], [43.0, 2.0]]);}
if(probe==1)intersection(){board51();fixed25();}
if(probe==2)intersection(){board51();union(){servo();battery25();tray25();aux25();}}
if(probe==3)intersection(){board51();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){board51();union(){holder40();caps40();module43();}}
if(probe==0)board51();
