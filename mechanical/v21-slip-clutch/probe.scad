use <rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;angle=0;
module carrier(){pose20(angle)import("../v20-helical-drive/stl/carrier-final.stl");}
module cam_pose(){pose20(angle)import("../v20-helical-drive/stl/cam.stl");}
if(probe==0)intersection(){input_sweep21();output_sweep21();}
if(probe==1)intersection(){input_sweep21();fixed21();}
if(probe==2)intersection(){output_sweep21();fixed21();}
if(probe==3)intersection(){input_sweep21();servo();}
if(probe==4)intersection(){output_sweep21();servo();}
if(probe==5)intersection(){input_sweep21();battery();}
if(probe==6)intersection(){output_sweep21();battery();}
if(probe==7)intersection(){input_sweep21();cam_tube(1.25,4.2);}
if(probe==8)intersection(){output21(angle);cam_pose();}
if(probe==9)intersection(){input_sweep21();guard(angle);}
if(probe==10)intersection(){output_sweep21();guard(angle);}
if(probe==11)intersection(){input_sweep21();carrier();}
if(probe==12)intersection(){output21(angle);carrier();}
if(probe==13)intersection(){output_sweep21();pin();}
if(probe==14)intersection(){input_sweep21();pin();}
if(probe==15)intersection(){input_sweep21();pose20(angle){camera();glass();}}
if(probe==16)intersection(){output21(angle);pose20(angle){camera();glass();}}
