//Bare material only. Board datum/thickness allowances are project assumptions.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
probe=0;back=39;$fn=48;
module plate54(){translate([0,0,6.36])linear_extrude(height=.78)polygon([[2,31.35],[20.55,31.35],[20.55,35],[22.8,35],[22.8,back],[back-35,back],[2,37]]);}
if(probe==1)intersection(){plate54();fixed25();}
if(probe==2)intersection(){plate54();union(){cell52();tray52();aux25();servo();}}
if(probe==3)intersection(){plate54();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();module43();}}
if(probe==4)intersection(){plate54();flex52();}
if(probe==0)plate54();
