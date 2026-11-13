// Nominal linear-servo / helical-cam alternative. Not a qualified actuator.
// No cable bend, no fixed-hinge friction brake. Force limiter / retention,
// exact servo-slider attachment, bearings, dynamic FPC and process pending.
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly"; angle=0; $fn=32;
cam_x0=34; advance_per_rad=3; cam_left=33.1; cam_right=37.3;
cam_outer=1.15; cam_bore=.70; follower_d=.25; slot_d=.34;
function rad(a)=a*PI/180;
function input_x(a)=cam_x0+advance_per_rad*rad(a);
module pose20(a=angle){translate([0,25.1,6.35])rotate([a,0,0])translate([0,-25.1,-6.35])children();}
module cam_tube(r,h){translate([cam_left,25.1,6.35])rotate([0,90,0])cylinder(r=r,h=h);}
module radial_tool(a){
 // Groove in the cam's own frame; local polar angle90-a plus body rotationa
 // brings it to the follower's fixed upper radial line. Pin translates in X.
 for(r=[.64,1.35])translate([input_x(a),25.1+r*sin(a),6.35+r*cos(a)])sphere(d=slot_d,$fn=16);
}
module slot_tool(){for(a=[-5:2.5:47.5])hull(){radial_tool(a);radial_tool(a+2.5);}}
module cam_blank(clearance=0){union(){
 translate([cam_left-clearance,25.1,6.35])rotate([0,90,0])cylinder(r=cam_outer+clearance,h=cam_right-cam_left+2*clearance);
 translate([cam_left-clearance,25.1,6.35])rotate([0,90,0])cylinder(r=1.25+clearance,h=.30+2*clearance,$fn=16);
 translate([cam_right-.30-clearance,25.1,6.35])rotate([0,90,0])cylinder(r=1.25+clearance,h=.30+2*clearance,$fn=16);}}
module cam(){difference(){
 cam_blank();
 translate([cam_left-.1,25.1,6.35])rotate([0,90,0])cylinder(r=cam_bore,h=cam_right-cam_left+.2);
 slot_tool();
}}
module yoke(a=angle){
 x=input_x(a);
 // Upper strip contacts a PROJECT slider datum atY8/Z9.45; the actual OEM
 // attachment is unmeasured. This is not a manufacturer-derived bracket.
 union(){
  translate([x-.75,8,9.45])cube([1.5,10.95,.10]);
  translate([x-.75,18.8,7.80])cube([1.5,.15,1.75]);
  translate([x-.75,18.8,7.80])cube([1.5,6.30,.10]);
  translate([x,25.1,7.18])cylinder(d=follower_d,h=.72);
 }
}
module distal_yoke(a){intersection(){yoke(a);translate([cam_left-1,21.9,6.9])cube([6.2,4,2]);}}
module inverse_yoke(a){pose20(-a)distal_yoke(a);}
module yoke_port(){
 // A single convex hull of all samples is enlarged by0.075mm. Analytic rotation
 // sagitta plus0.05mm design gap must be checked separately by the script.
 minkowski(){hull(){for(a=[0:5:45])inverse_yoke(a);}sphere(r=.075,$fn=12);}
}
module cam_pocket(){translate([cam_left+.30,25.1,6.35])rotate([0,90,0])cylinder(r=1.20,h=cam_right-cam_left-.60);}
module driven_carrier(){difference(){new_carrier();cam_blank(.025);cam_pocket();yoke_port();}}
module moving20(){driven_carrier();cam();camera();glass();}
module fixed20(){new_fixed();keeper_left();keeper_right();}
module assembly20(){color([.4,.5,.6,.18])fixed20();color([.2,.5,.8])pose20()moving20();color([.8,.5,.15])yoke();color([.8,.2,.5,.3])guard(angle);color([.4,.4,.4,.3])servo();color([.3,.8,.4,.3])battery();pin();}
if(part=="cam")cam();
if(part=="cam_pose")pose20()cam();
if(part=="yoke")yoke();
if(part=="yoke_port")yoke_port();
if(part=="carrier")driven_carrier();
if(part=="moving")pose20()moving20();
if(part=="assembly")assembly20();
if(part=="closed_body"){fixed20();moving20();yoke(0);servo();battery();nrf_rear();pin();guard(0);}
if(part=="yoke_cam_collision")intersection(){yoke();pose20()cam();}
if(part=="yoke_carrier_collision")intersection(){yoke();pose20()driven_carrier();}
if(part=="yoke_camera_collision")intersection(){yoke();pose20(){camera();glass();}}
if(part=="yoke_fixed_collision")intersection(){yoke();fixed20();}
if(part=="yoke_guard_collision")intersection(){yoke();guard(angle);}
if(part=="yoke_servo_collision")intersection(){yoke();servo();}
if(part=="yoke_BAT_collision")intersection(){yoke();battery();}
if(part=="yoke_pin_collision")intersection(){yoke();pin();}
if(part=="cam_camera_collision")intersection(){pose20()cam();pose20(){camera();glass();}}
if(part=="cam_fixed_collision")intersection(){pose20()cam();fixed20();}
if(part=="cam_pin_collision")intersection(){pose20()cam();pin();}
if(part=="cam_carrier_contact")intersection(){cam();driven_carrier();}
