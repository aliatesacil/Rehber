// Existing uncut floor retained. Thin reference body plus PROJECT mount/datum/XY allowances.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v30-bank-clearance/bank_clearance.scad>
probe=0;
module ferrite32(){translate([24.665,6.485,1.16])cube([1.03,1.83,.88]);}
module worst_fixed32(){fixed25();translate([24.5,6.3,1])cube([.54,2.2,.04]);}
if(probe==0){color([.25,.5,.8,.7])ferrite32();color([.5,.5,.5,.25])fixed25();}
if(probe==1)intersection(){ferrite32();fixed25();}
if(probe==2)intersection(){ferrite32();worst_fixed32();}
if(probe==3)intersection(){ferrite32();rf30();}
if(probe==4)intersection(){ferrite32();servo();}
if(probe==5)intersection(){ferrite32();battery25();}
if(probe==6)intersection(){ferrite32();aux25();}
if(probe==7)intersection(){worst_fixed32();union(){bank30();rf30();}}
