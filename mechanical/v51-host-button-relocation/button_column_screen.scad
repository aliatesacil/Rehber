//Fixed non-case bodies in the button-column slab; projection only.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
use <../v50-elevated-power-card/elevated_card54.scad>
probe=0;part="none";$fn=32;
module bodies56(){union(){cell52();tray52();aux25();servo();input_sweep21();output_sweep21();holder_sweep22();electronics22();holder40();caps40();module43();flex52();card54();speaker53();}}
module case56(){fixed25();}
if(part=="bodies")projection()intersection(){bodies56();translate([-5,-5,2.6])cube([60,60,7.25]);}
if(part=="case")projection()intersection(){case56();translate([-5,-5,2.6])cube([60,60,6.0]);}
