// CONDITIONAL FLAT module profile; existing B-side socket cannot mate this pose.
// Source drawing pp1-3 conflict: use larger4.6mm head bound. No SKU acceptance.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v33-camera-microcoax/microcoax_envelope.scad>
angle=0;probe=0;
module camera34(){
 // total21.25+.075; head8.5+.1; tail12.5+.075; neck6.5+.05.
 // FPC .30 is PROJECT height proxy; no guaranteed thickness/profile known.
 translate([36.225,27.9,4.15])cube([8.6,8.6,4.6]);
 translate([27.55,28.925,4.15])cube([8.675,6.55,.30]);
 translate([23.5,25.9125,4.15])cube([4.05,12.575,.30]);
}
module coil34(){translate([2.91,0,0])coil33(angle);}
if(probe==0){color([.9,.5,.2])pose(angle)camera34();color([.1,.6,.7])coil34();color([.5,.5,.5,.12])fixed25();}
if(probe==1)intersection(){coil34();pose(angle)camera34();}
if(probe==2)intersection(){coil34();pose(angle)camera();}
if(probe==3)intersection(){coil34();fixed25();}
