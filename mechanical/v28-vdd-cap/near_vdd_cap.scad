// Reference body maxima + unqualified solder/XY/mount allowances. Not full fit.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module cap28(){translate([23.96,9.36,1.11])cube([1.28,.78,.93]);}
if(probe==0){color([.2,.6,.4])cap28();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])nrf_rear();}
if(probe==1)intersection(){cap28();fixed25();}
if(probe==2)intersection(){cap28();nrf_rear();}
if(probe==3)intersection(){cap28();servo();}
if(probe==4)intersection(){cap28();battery25();}
if(probe==5)intersection(){cap28();aux25();}
