//Volume exports for the v57 mass budget; part selector only.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v25-health-under-battery/health_aux.scad>
part="none";$fn=48;
if(part=="polymer")new_polymer();
if(part=="keepers")union(){keeper_left();keeper_right();}
if(part=="steel")union(){front_plate();rear_plate();plate25();}
if(part=="adhesive")union(){front_bond();rear_bond();bond25();}
if(part=="film")union(){front_insulation();rear_insulation();dielectric25();}
if(part=="guard")guard(0);
if(part=="carrier")driven_carrier();
if(part=="cam_yoke")union(){cam();yoke(0);}
if(part=="window")glass();
if(part=="optical")windows25();
