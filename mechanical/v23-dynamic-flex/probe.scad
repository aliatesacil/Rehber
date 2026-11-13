use <rehber_dynamic_flex.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;
if(probe==0)intersection(){flex23(angle);union(){fixed21();servo();battery();pin();input_sweep21();output_sweep21();holder_sweep22();electronics22();guard(angle);}}
if(probe==1)intersection(){flex23(angle);pose20(angle)camera();}
if(probe==2)intersection(){flex23(angle);pose20(angle)import("../v20-helical-drive/stl/carrier-final.stl");}
if(probe==3)intersection(){flex23(angle);pose20(angle)cam();}
