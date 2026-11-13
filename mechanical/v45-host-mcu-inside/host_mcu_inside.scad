// Conservative MCU reservation only; not assembly qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
probe=0;part="none";$fn=48;
module mcu45(){translate([35.120000000000005,18.939999999999998,1.27])cube([4.759999999999991,4.519999999999996,.77]);}
if(probe==1)intersection(){mcu45();fixed25();}
if(probe==2)intersection(){mcu45();union(){servo();battery25();tray25();aux25();}}
if(probe==3)intersection(){mcu45();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){mcu45();union(){holder40();caps40();module43();}}
if(part=="mcu")mcu45();
