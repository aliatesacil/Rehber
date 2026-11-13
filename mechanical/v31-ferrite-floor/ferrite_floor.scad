// Reference upper ferrite + PROJECT solder, datum and XY allowances. Not mechanical qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v30-bank-clearance/bank_clearance.scad>
probe=0;
module ferrite31(){translate([24.665,6.485,.86])cube([1.03,1.83,1.18]);}
module rounded_relief31(pos,size){translate(pos)hull()for(x=[.1,size[0]-.1])for(y=[.1,size[1]-.1])translate([x,y,0])cylinder(r=.1,h=size[2],$fn=64);}
module relief31(worst=false){
 if(!worst)rounded_relief31([24.5,6.3,.70],[1.3,2.2,.40]);
 if(worst)rounded_relief31([24.54,6.34,.74],[1.22,2.12,.36]);
}
module fixed31(worst=false){difference(){fixed25();relief31(worst);}}
module deepest31(){translate([24.46,6.26,.66])cube([1.38,2.28,.50]);}
if(probe==0){color([.25,.5,.8,.7])ferrite31();color([.5,.5,.5,.25])fixed31();}
if(probe==1)intersection(){ferrite31();fixed25();}
if(probe==2)intersection(){ferrite31();fixed31();}
if(probe==3)intersection(){ferrite31();fixed31(true);}
if(probe==4)intersection(){ferrite31();rf30();}
if(probe==5)intersection(){ferrite31();servo();}
if(probe==6)intersection(){ferrite31();battery25();}
if(probe==7)intersection(){ferrite31();aux25();}
if(probe==8)difference(){fixed25();fixed31();}
if(probe==9)intersection(){deepest31();union(){rear_plate();rear_bond();}}
if(probe==10)intersection(){fixed31(true);union(){bank30();rf30();}}
