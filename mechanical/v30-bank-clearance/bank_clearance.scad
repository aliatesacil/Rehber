// Catalog upper body + PROJECT solder/XY/board allowances; no ferrite height proof.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module bank30(){for(y=[11.3,13.3,15.3])translate([25.155,y-.64,1.01])cube([.78,1.28,1.03]);}
module rf30(){translate([26.26,5.86,.51])cube([12.28,11.28,1.53]);}
if(probe==0){color([.2,.6,.4])bank30();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])rf30();}
if(probe==1)intersection(){bank30();fixed25();}
if(probe==2)intersection(){bank30();rf30();}
if(probe==3)intersection(){bank30();servo();}
if(probe==4)intersection(){bank30();battery25();}
if(probe==5)intersection(){bank30();aux25();}
if(probe==6)intersection(){rf30();fixed25();}
