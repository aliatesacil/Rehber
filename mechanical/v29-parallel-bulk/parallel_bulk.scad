// Catalog upper body + PROJECT solder/XY/board allowances; no ferrite height proof.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module bank29(){for(y=[11.3,13.3,15.3])translate([25.055,y-.64,1.01])cube([.78,1.28,1.03]);}
module rf29(){translate([26.3,5.9,.51])cube([12.2,11.2,1.53]);}
if(probe==0){color([.2,.6,.4])bank29();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])rf29();}
if(probe==1)intersection(){bank29();fixed25();}
if(probe==2)intersection(){bank29();rf29();}
if(probe==3)intersection(){bank29();servo();}
if(probe==4)intersection(){bank29();battery25();}
if(probe==5)intersection(){bank29();aux25();}
if(probe==6)intersection(){rf29();fixed25();}
