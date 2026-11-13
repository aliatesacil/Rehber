// Nominal geometry only. Custom flex/retention not qualified.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
probe=0;hostF=2.4;part="assembly";$fn=48;PI=3.141592653589793;
module orient40(){translate([21.65,3.25,3.0])multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}
module card40(){orient40()cube([15,6,.4]);}
module parts40(){
orient40()translate([12.925000999999995,2.555000000000007,.4])cube([0.9499980000000079,1.4899999999999949,1.35]);
orient40()translate([0.355000000000004,3.1750009999999946,.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
orient40()translate([2.855000000000004,3.1750009999999946,.4])cube([1.4899999999999949,0.9499980000000079,1.35]);
orient40()translate([0.355000000000004,4.525001000000003,.4])cube([1.4899999999999949,0.9499979999999937,1.35]);
orient40()translate([12.915000000000006,0.5150000000000006,.4])cube([0.9699999999999989,1.8700000000000045,1.35]);
orient40()translate([0.4749999999999943,0.9249999999999972,.4])cube([3.25,1.3500000000000085,0.17]);
orient40()translate([2.855000000000004,4.525001000000003,.4])cube([1.4899999999999949,0.9499979999999937,1.35]);
orient40()translate([5.174999999999997,0.07500000000000284,.4])cube([6.8500000000000085,5.849999999999994,1.05]);
}
Lf=5.863937979737194;
module arc40(z=hostF){r=3.0-(z+.05);translate([22.10+r,3.35,3.0])rotate([90,0,0])linear_extrude(4)intersection(){difference(){circle(r=r+.05);circle(r=r-.05);}translate([-r-.1,-r-.1])square([r+.1,r+.1]);}}
module flexbody40(z=hostF){r=3.0-(z+.05);xe=22.10+r+Lf-2.6-r*PI/2;translate([22.05,3.35,3.0])cube([.1,4,2.6]);translate([0,4,0])arc40(z);translate([22.10+r,3.35,z])cube([xe-(22.10+r),4,.1]);}
module holder40(){for(y=[3.05,18.05])difference(){translate([21.35,y,.9])cube([1,.4,8.15]);translate([21.60,y-.01,2.95])cube([.5,.42,6.2]);}}
module caps40(){for(y=[3.05,18.05])translate([21.35,y,9.05])cube([1,.4,.10]);}
module mod40(){card40();parts40();}
if(part=="assembly"){color([.2,.6,.35])card40();color([.9,.6,.2])parts40();color([.6,.4,.1])flexbody40();color([.4,.4,.5])holder40();color([.8,.4,.5])caps40();}
if(part=="card")card40();if(part=="flex")flexbody40();if(part=="holder"){holder40();caps40();}
if(probe==1)intersection(){mod40();fixed25();}
if(probe==2)intersection(){mod40();union(){servo();battery25();aux25();}}
if(probe==3)intersection(){mod40();union(){input_sweep21();output_sweep21();electronics22();}}
if(probe==4)intersection(){flexbody40();union(){fixed25();servo();battery25();aux25();}}
if(probe==5)intersection(){union(){holder40();caps40();}union(){mod40();battery25();servo();aux25();}}
