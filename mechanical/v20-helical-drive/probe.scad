use <rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
angle=0; probe=0;
module cam_mesh(){pose20(angle)import("stl/cam.stl");}
module carrier_mesh(){pose20(angle)import("stl/carrier-final.stl");}
// Rebuild the actual fixed CAD primitives: the historical combined fixed STL
// has coincident assembly interfaces and cannot be imported as one closed Nef.
module fixed_mesh(){new_fixed();keeper_left();keeper_right();}
if(probe==0)intersection(){yoke(angle);cam_mesh();}
if(probe==1)intersection(){yoke(angle);fixed_mesh();}
if(probe==2)intersection(){yoke(angle);guard(angle);}
if(probe==3)intersection(){yoke(angle);servo();}
if(probe==4)intersection(){yoke(angle);pose20(angle){camera();glass();}}
if(probe==5)intersection(){yoke(angle);pin();}
if(probe==6)intersection(){cam_mesh();pose20(angle){camera();glass();}}
if(probe==7)intersection(){cam_mesh();fixed_mesh();}
if(probe==8)intersection(){cam_mesh();pin();}
if(probe==9)intersection(){yoke(angle);carrier_mesh();}
if(probe==10)intersection(){cam_mesh();carrier_mesh();}
