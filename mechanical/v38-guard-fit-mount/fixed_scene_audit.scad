use <guard_fit_mount.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <guard_seam.scad>
angle=0;probe=1;$fn=48;
if(probe==1)intersection(){pose(angle){moving38();camera38();glass();}union(){fixed25();servo();battery25();}}
if(probe==2)intersection(){pose(angle)moving38();guard38(angle);}
if(probe==3)guard38(angle);
