use <rehber_camera_flex_leads.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0;probe=0;
if(probe==0)intersection(){moving_lead24(angle);pose20(angle)carrier24();}
if(probe==1)intersection(){dynamic24(angle);pose20(angle)carrier24();}
if(probe==2)intersection(){fixed_lead24();pose20(angle)carrier24();}
if(probe==3)intersection(){connector24();pose20(angle)carrier24();}
if(probe==4)intersection(){dynamic24(angle);moving_lead24(angle);}
if(probe==5)intersection(){dynamic24(angle);fixed_lead24();}
if(probe==6)intersection(){fixed_lead24();moving_lead24(angle);}
if(probe==7)intersection(){moving_lead24(angle);head24(angle);}
if(probe==8)intersection(){fixed_lead24();head24(angle);}
if(probe==9)intersection(){connector24();head24(angle);}
if(probe==10)intersection(){union(){dynamic24(angle);moving_lead24(angle);fixed_lead24();connector24();head24(angle);}union(){fixed21();servo();battery();pin();input_sweep21();output_sweep21();holder_sweep22();electronics22();guard(angle);pose20(angle)cam();}}
