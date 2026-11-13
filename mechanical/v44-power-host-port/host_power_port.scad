// Bare lap project reservation, same height screen as source J2001; not assembly qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
probe=0;part="none";$fn=48;
module port44(){translate([27.025000000000006,3.674999999999997,2.26])cube([1.3499999999999943,9.650000000000006,.45]);}
if(probe==1)intersection(){port44();fixed25();}
if(probe==2)intersection(){port44();union(){servo();battery25();tray25();aux25();}}
if(probe==3)intersection(){port44();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){port44();union(){holder40();caps40();}}
if(part=="port")port44();
