use <rehber_input_feedback.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;angle=0;
if(probe==0)intersection(){holder_sweep22();fixed21();}
if(probe==1)intersection(){holder_sweep22();servo();}
if(probe==2)intersection(){holder_sweep22();battery();}
if(probe==3)intersection(){holder_sweep22();pin();}
if(probe==4)intersection(){holder_sweep22();output_sweep21();}
if(probe==5)intersection(){holder_sweep22();input_sweep21();}
if(probe==6)intersection(){holder_sweep22();electronics22();}
if(probe==7)intersection(){electronics22();fixed21();}
if(probe==8)intersection(){electronics22();servo();}
if(probe==9)intersection(){electronics22();battery();}
if(probe==10)intersection(){electronics22();pin();}
if(probe==11)intersection(){sensors22();caps22();}
if(probe==12)intersection(){electronics22();output_sweep21();}
if(probe==13)intersection(){electronics22();input_sweep21();}
if(probe==14)intersection(){holder_sweep22();pose20(angle)moving21();}
if(probe==15)intersection(){electronics22();pose20(angle)moving21();}
if(probe==16)intersection(){holder_sweep22();guard(angle);}
if(probe==17)intersection(){electronics22();guard(angle);}
if(probe==18)intersection(){magnet22(34,true);union(){cup22(34);cap22(34);seam22(34);topbond22(34);}}
if(probe==19)intersection(){cup22(34);cap22(34);}
if(probe==20)intersection(){seam22(34);cup22(34);}
if(probe==21)intersection(){seam22(34);cap22(34);}
if(probe==22)intersection(){topbond22(34);cap22(34);}
if(probe==23)intersection(){magnet22(34);potting22(34);}
