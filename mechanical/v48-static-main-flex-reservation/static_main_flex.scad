//Static flex reservation; no adopted PCB or qualified fold process.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
probe=0;$fn=96;
module xz(y,len){multmatrix([[1,0,0,0],[0,0,1,y],[0,1,0,0],[0,0,0,1]])linear_extrude(height=len)children();}
module arc52(x,y,len,left=true){xz(y,len)intersection(){
 translate([x,2.8])difference(){circle(r=1.05);circle(r=.95);}
 translate([left?x-1.1:x,1.7])square([1.1,1.1]);}}
module flex52(){
 translate([20.75,19.8,2.79])cube([.1,14.95,5.01]);
 arc52(21.8,19.8,3.4,true);
 translate([21.79,19.8,1.75])cube([11.91,3.4,.1]);
 arc52(19.8,31.35,3.4,false);
 translate([3,31.35,1.75])cube([16.81,3.4,.1]);
}
module cell52(){translate([-.35,.2,0])battery25();}
module tray52(){translate([-.35,.2,0])tray25();}
if(probe==1)intersection(){flex52();fixed25();}
if(probe==2)intersection(){flex52();union(){servo();cell52();tray52();aux25();}}
if(probe==3)intersection(){flex52();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}
if(probe==4)intersection(){flex52();union(){holder40();caps40();module43();}}
if(probe==5)intersection(){union(){cell52();tray52();}fixed25();}
if(probe==6)intersection(){union(){cell52();tray52();}aux25();}
if(probe==7)intersection(){union(){cell52();tray52();}servo();}
if(probe==0)flex52();
