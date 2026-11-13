// Candidate only: NO full358 PCB fit, retention, magnetic field or force proof.
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly";angle=0;drive_x=undef;$fn=48;
function input22()=is_undef(drive_x)?output_x21(angle):drive_x;
module magnet22(x,maxsize=false){translate([x,20.4,maxsize?5.45:5.5])cylinder(d=maxsize?2.1:2,h=maxsize?.8:.7);}
module cup22(x){difference(){translate([x,20.4,5.20])cylinder(d=2.6,h=1.2);translate([x,20.4,5.40])cylinder(d=2.2,h=1.01);}}
module cap22(x){union(){translate([x,20.4,6.45])cylinder(d=2.6,h=.90);translate([x,20.4,6.30])cylinder(d=2.18,h=.15);}}
module seam22(x){difference(){translate([x,20.4,6.40])cylinder(d=2.6,h=.05);translate([x,20.4,6.39])cylinder(d=2.2,h=.07);}}
module topbond22(x){translate([x,20.4,7.35])cylinder(d=2.3,h=.15);}
// Nominal liquid potting volume; real fill displaces with real magnet size.
// It is not a fixed rigid part against which the max magnet is collision-tested.
module potting22(x){difference(){translate([x,20.4,5.40])cylinder(d=2.2,h=.9);magnet22(x);}}
module holder22(x){cup22(x);cap22(x);seam22(x);topbond22(x);potting22(x);magnet22(x);}
module outer22(x){translate([x,20.4,5.20])cylinder(d=2.6,h=2.15);topbond22(x);}
module holder_sweep22(){hull(){outer22(30.5);outer22(39.5);}}
// Conservative XY reservations about Z ACTIVE points, not package centers.
// Halfmax-package diagonal+nominal active offset<1.15mm. Unknown active-position
// tolerances and exact die rotation are NOT qualified by these reservations.
module sensors22(){for(x=[32.75,37.25])translate([x-1.15,20.4-1.15,2.75])cube([2.3,2.3,.5]);}
module caps22(){for(x=[30.5,39.5])translate([x-.7,20.4-.7,2.75])cube([1.4,1.4,.5]);}
module electronics22(){sensors22();caps22();}
module assembly22(){assembly21();color([.8,.5,.2])holder22(input22());color([.15,.8,.6])electronics22();}
if(part=="assembly")assembly22();
if(part=="cup")cup22(input22());
if(part=="cap")cap22(input22());
if(part=="seam")seam22(input22());
if(part=="topbond")topbond22(input22());
if(part=="potting")potting22(input22());
if(part=="magnet")magnet22(input22());
if(part=="magnet_max")magnet22(input22(),true);
if(part=="holder_sweep")holder_sweep22();
if(part=="sensors")sensors22();
if(part=="capacitors")caps22();
