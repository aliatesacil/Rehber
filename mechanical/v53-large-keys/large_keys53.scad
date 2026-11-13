// v53: large lever keys for blind users.
// Each 13 x 12 mm PC key plate is overmoulded in LSR; its outer edge is a bonded LSR
// living hinge (fulcrum) and its inner-edge nub presses a flat LSR seal membrane that
// is bonded on top of the roof over the READ/STOP pusher holes. The membrane is the
// IP67 boundary (v52 pocket skin left a 0.4 mm uncovered strip of both holes).
// Candidate CAD with interference probes only.
use <../v52-buttons-vents/buttons_vents52.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v20-helical-drive/rehber_helical_drive.scad>
use <../v52-buttons-vents/preview52.scad>
probe=0;part="none";angle=0;press=0;show_strap=false;$fn=48;
ROOF=9.85;MEM=.25;GAP=.65;SPRING=.25;   // LSR spring post: 0.25 mm pre-travel before the EVPBB click
PLATE=.55;COVER=.15;MARK=.30;SW_TOP=3.14;
// Pusher tips (v52 positions; STOP offset inside the EVPBB actuator to clear the servo).
STOP_PIN=[25.2,19.25,1.0];READ_PIN=[28.5,19.5,1.2];HOLE_CLR=.3;
MEM_XY=[23.0,17.5,31.0,21.3];            // membrane patch; >= 0.8 mm bond land around holes
Y0=9.5;Y1=21.5;                          // lid sweep above the roof starts at Y 23.65
STOP_K=[12.8,25.8];READ_K=[28.0,41.0];   // X spans; outer edges are the hinges
TRAVEL=.08+SPRING;                        // plate travel at the nub: spring pre-travel + EVPBB stroke
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module pins53(){for(q=[STOP_PIN,READ_PIN])translate([q[0],q[1],SW_TOP+.05])cylinder(d=q[2],h=ROOF-SW_TOP-.05);}
module pin_holes53(){for(q=[STOP_PIN,READ_PIN])translate([q[0],q[1],SW_TOP])cylinder(d=q[2]+HOLE_CLR,h=7);}
module case53(){difference(){fixed25();pin_holes53();vent_holes52();}}
module membrane53(){translate([MEM_XY[0],MEM_XY[1],ROOF])rr(MEM_XY[2]-MEM_XY[0],MEM_XY[3]-MEM_XY[1],MEM,.8);}
module key53(x0,x1,pin){
 w=x1-x0;l=Y1-Y0;
 translate([x0,Y0,ROOF+GAP])union(){
  rr(w,l,PLATE+COVER,1.5);
  // Pressed: the post is SPRING shorter, so its tip only pushes the membrane by the 0.08 mm stroke.
  translate([pin[0]-x0,pin[1]-Y0,-(GAP-MEM-press*SPRING)])cylinder(d=1.6,h=GAP-MEM-press*SPRING+.01);
  translate([0,0,PLATE+COVER])children();}}
module read_mark(){translate([6.5,6,0])scale([1,1,.12])sphere(d=5);}            // one dome
module stop_mark(){for(dx=[-1.4,1.4])translate([6.5+dx-.5,3,0])rr(1,6,MARK,.4);}  // pause bars
module hinges53(){translate([STOP_K[0],Y0,ROOF])cube([1,Y1-Y0,GAP]);translate([READ_K[1]-1,Y0,ROOF])cube([1,Y1-Y0,GAP]);}
// Raised divider between the keys for finger location (ends before the membrane).
module divider53(){translate([STOP_K[1]+.4,Y0+1,ROOF])rr(READ_K[0]-STOP_K[1]-.8,MEM_XY[1]-Y0-1.4,GAP+PLATE+COVER+MARK,.5);}
module hinge_rot(hx,nubx,sgn){a=sgn*atan(TRAVEL/abs(nubx-hx));translate([hx,0,ROOF])rotate([0,a,0])translate([-hx,0,-ROOF])children();}
module stop53(){hinge_rot(STOP_K[0],STOP_PIN[0],press)key53(STOP_K[0],STOP_K[1],STOP_PIN)stop_mark();}
module read53(){hinge_rot(READ_K[1],READ_PIN[0],-press)key53(READ_K[0],READ_K[1],READ_PIN)read_mark();}
module keys53(){stop53();read53();}
module lid_sweep53(){for(a=[0:5:45]){pose20(a)moving52();guard(a);}}
if(probe==1)intersection(){keys53();lid_sweep53();}
if(probe==2)intersection(){stop53();read53();}
if(probe==3)intersection(){keys53();case53();}
if(probe==4)intersection(){keys53();divider53();}
if(probe==5)intersection(){union(){divider53();membrane53();hinges53();}lid_sweep53();}
if(probe==6)intersection(){keys53();membrane53();}
if(probe==7)intersection(){pins53();fixed_bodies52();}
if(probe==8)intersection(){pins53();lid_sweep53();}
if(probe==9)intersection(){pins53();case53();}
if(probe==10)intersection(){membrane53();case53();}
if(part=="keys")union(){keys53();hinges53();divider53();membrane53();}
module large_keys53_device(){union(){
 color([.20,.24,.28])case53();color([.30,.30,.32])membrane53();color([.25,.28,.32])divider53();color([.15,.15,.16])hinges53();
 color([.95,.45,.10])keys53();
 pose20(angle){color([.18,.42,.70])carrier52();color([.08,.09,.10])camera52();color([.55,.85,.95,.7])glass52();}
 color([.85,.30,.55,.55])guard(angle);}
 if(show_strap)strap57();}
if(part=="device")large_keys53_device();
