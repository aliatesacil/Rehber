// v64: v61 mechanics with the ESP32-S3 host board (hardware/v10/research/v64-esp32-host).
// - Host board parts come in as generated boxes: host64_bodies.scad (scripts/check_v64_host_mech.py).
// - User ERM moved beside the nRF9151 (X 23.4..30.5, Y 20.2..30.0, long axis along Y).
// - The v48 static flex (flex52) is gone; the health link is a short 8-pin FFC (ffc64).
// - Module names keep the v61 suffix (drum61, case61, ...): geometry outside these three points is v61.
// Run probes from this folder: openscad -o p32.stl -D probe=32 drive64.scad
// v61: isolated camera drive, internal user motor, sealed drum box (from v59).
// - Drive: Ø6 lead-screw micro stepper (M2 x 0.4, 20 steps/rev) moves a nut whose yoke pin runs in
//   a helical groove on the drum's left journal: 2.0 mm of nut travel = 45 deg (linear, as
//   firmware/mechanics/DrumMotion.h assumes). The screw is not back-drivable: the drum holds
//   position unpowered. TMC2300 StealthChop driver.
// - Isolation: stepper, screw, nut, guide rail AND the drum sit on one rigid 5052 aluminium frame
//   (two ears carrying the journal tips + a spine) on four silicone-gel pads on the host PCB, so
//   motor/step ripple stays inside the module (scripts/drum_vibration_v61.py). Only the soft
//   journal V-rings and slot wipers touch both the drum and the case.
// - The barrel is shortened to X 31.8..42.1 (window 8.5 mm; the OV3660/M5 X field needs ~4.1 mm) to
//   make room for the cam between the vertical eSIM module (X <= 23.4) and the drum box.
// - Drum box: static walls from the roof to the host PCB around the barrel (+ bead to the PCB) make
//   the journal V-rings the only moving IP67 seals; v59 left the barrel bottom open to the interior.
// - User motor: one 307-105 ERM bonded to the host PCB in the freed servo space (rigid to the case,
//   the only motor meant to be felt), replacing the two strap-root motors.
// - The servo, its steel roof patch and bond are removed (polymer roof again).
// Concept CAD with interference probes only.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
use <../v52-buttons-vents/preview52.scad>
probe=0;part="none";angle=0;tilt=0;show_strap=false;case_stl=false;cutaway=false;$fn=72;
W=47;L=41;ROOF_IN=9.25;ROOF=9.85;PCB_TOP=2.75;
// ---- drum ----
AY=5.90;AZ=7.10;R=4.25;WALL=.45;CLR=.10;RJ=2.0;
XB=[31.8,42.1];                     // exposed full-radius barrel
XJ=[24.25,44.3];                    // journal (left part carries the cam sleeve)
TIP=.8;XT=[23.55,44.9];             // journal tip pins in the frame-ear bushings
XC=27.2;STROKE=2.0;                 // groove centre at 0 deg; nut travel per 45 deg (DrumGeometry)
GW=.80;GD=.55;PIN_R=.35;            // groove width/depth, yoke pin radius
CAM=[6.0,6.0,4.4];FOV_HALF=30;
WIN=[8.5,5.2,.4];
XM=(XB[0]+XB[1])/2;
function s_of(a)=STROKE*a/45;       // nut offset for drum tilt a
// ---- drive module (frame frame coordinates = case coordinates at rest) ----
MY=14.1;MZ=6.0;MOTOR_R=3.0;MX=[33.4,41.4];   // Ø6 x 8 can; FPC tail + bracket to X 42.2
SCREW_R=1.0;RAIL=[16.5,6.0];RAIL_R=.5;NUT_L=2.0;
EAR_T=.6;EARL=[23.55,24.15];EARR=[44.3,44.9];EAR_Y=[4.3,18.0];EAR_Z=[3.4,8.9];
SPINE_Y=[17.4,18.0];
PAD_D=2.2;PAD_H=EAR_Z[0]-PCB_TOP;   // 0.65 mm silicone gel pads bonded both sides
FEET=[[23.8,7.9,26.4,10.1],[43.0,7.4,45.6,9.8],[23.8,17.4,26.4,19.6],[42.9,17.4,45.5,19.6]];   // 0.3 mm frame feet
PADS=[for(q=FEET)[(q[0]+q[2])/2,(q[1]+q[3])/2]];
// ---- case features kept from v59 ----
CARD_XY=[23.0,30.9,45.4,39.7];CARD_Z=[7.0,7.6];SW_H=.6;
KEY_Y=[31.0,39.6];STOP_X=[24.4,33.4];READ_X=[34.8,43.8];KEY_R=2.5;KEY_CLR=.2;SHEET=.2;TRAVEL=.33;MARK=.3;
SPK=[5.1,31.0,18.1,39.0];SPK_TOP=6.14;GRILLE=[for(i=[0:2])for(j=[0:2])[5.8+1.2*i,34.4+1.2*j]];
VENT=[7.0,7.0];VENT_OD=10.2;VENT_ID=5.5;VENT_T=.31;
ERM=[23.4,20.2,PCB_TOP];ERM_S=[7.1,9.8,2.4];      // 307-105 + tab + adhesive envelope (v11 record); v64: beside the nRF9151, long axis along Y
HALL=[27.2,5.9];HALL_S=[2.9,2.8,1.1];             // TMAG5273 (SOT-23-6) under the cam sleeve magnet
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AY,AZ])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AY,AZ])rotate([a,0,0])translate([0,-AY,-AZ])children();}
// Helical groove in the drum frame: at drum angle th (measured from the +y side) its centre is at
// x = XC - STROKE*th/45, so the pin (fixed direction, x = XC + s(a)) sits in it at th = -a.
module groove61(){for(th=[-52:4:48])hull()for(t=[th,th+4])about_axis(t)translate([XC-STROKE*t/45,AY+RJ-GD,AZ])rotate([-90,0,0])cylinder(r=GW/2,h=GD+.2,$fn=24);}
module drum61(a=tilt){about_axis(a)difference(){union(){axial(XB[0],XB[1],R);axial(XJ[0],XJ[1],RJ);axial(XT[0],XJ[0]+.01,TIP);axial(XJ[1]-.01,XT[1],TIP);}
 axial(XB[0]+.5,XB[1]-.5,R-WALL);
 translate([XM-WIN[0]/2,AY-WIN[1]/2,AZ+R-WALL-.2])cube([WIN[0],WIN[1],WALL+.4]);
 groove61();}}
module window61(a=tilt){about_axis(a)intersection(){axial(XB[0]+.5,XB[1]-.5,R-.15);difference(){
 translate([XM-WIN[0]/2,AY-WIN[1]/2,AZ+R-WALL-.05])cube([WIN[0],WIN[1],WALL]);axial(XB[0],XB[1],R-WALL-.05);}}}
module camera61(a=tilt){about_axis(a)translate([XM-CAM[0]/2,AY-CAM[1]/2,AZ-CAM[2]/2])cube(CAM);}
module fov61(a=tilt,half=FOV_HALF){about_axis(a)translate([XB[0],0,0])rotate([90,0,90])linear_extrude(XB[1]-XB[0])
 polygon([[AY,AZ+CAM[2]/2],[AY-15*tan(half),AZ+CAM[2]/2+15],[AY+15*tan(half),AZ+CAM[2]/2+15]]);}
module fov_outside61(a=tilt,half=FOV_HALF){difference(){fov61(a,half);axial(XT[0]-1,XT[1]+1,R+.01);}}
module drum_sweep61(){for(a=[-45:15:45])drum61(a);}
// ---- drive module ----
module motor61(){translate([MX[0],MY,MZ])rotate([0,90,0])cylinder(r=MOTOR_R,h=MX[1]-MX[0]);
 translate([MX[1],MY-2,MZ-2])cube([.8,4,4]);}                                  // rear cap + FPC tail
module screw61(){translate([EARL[1],MY,MZ])rotate([0,90,0])cylinder(r=SCREW_R,h=MX[0]-EARL[1]);}
module rail61(){translate([EARL[1],RAIL[0],RAIL[1]])rotate([0,90,0])cylinder(r=RAIL_R,h=MX[0]-EARL[1],$fn=24);}
// Nut + yoke (POM): nut block on the screw, guide tab on the rail, arm down to the pin over the cam.
module yoke61(a=tilt){translate([s_of(a),0,0]){x0=XC-NUT_L/2;
 difference(){union(){translate([x0,MY-1.6,MZ-1.6])cube([NUT_L,3.2,3.2]);translate([x0,MY,MZ-.6])cube([NUT_L,RAIL[0]+.75-MY,1.2]);
  hull(){translate([x0,MY-1.6,MZ-.6])cube([NUT_L,.1,1.8]);translate([x0+.3,AY+RJ+.35,AZ-.5])cube([NUT_L-.6,.1,1.0]);}}
  translate([x0-.1,MY,MZ])rotate([0,90,0])cylinder(r=SCREW_R,h=NUT_L+.2);translate([x0-.1,RAIL[0],RAIL[1]])rotate([0,90,0])cylinder(r=RAIL_R+.03,h=NUT_L+.2,$fn=24);}
 translate([XC,AY+RJ-GD+.05,AZ])rotate([-90,0,0])cylinder(r=PIN_R,h=GD+.4,$fn=24);}}      // steel pin
module pin61(a=tilt){translate([s_of(a),0,0])translate([XC,AY+RJ-GD+.05,AZ])rotate([-90,0,0])cylinder(r=PIN_R,h=GD+.4,$fn=24);}
module ear61(x){difference(){union(){translate([x[0],EAR_Y[0],EAR_Z[0]])cube([EAR_T,EAR_Y[1]-EAR_Y[0],EAR_Z[1]-EAR_Z[0]]);}
 translate([x[0]-.1,AY,AZ])rotate([0,90,0])cylinder(r=TIP+.02,h=EAR_T+.2);}}                   // journal-tip bushing (PTFE-lined)
module frame61(){ear61(EARL);ear61(EARR);translate([EARL[0],SPINE_Y[0],EAR_Z[0]])cube([EARR[1]-EARL[0],SPINE_Y[1]-SPINE_Y[0],EAR_Z[1]-EAR_Z[0]]);
 translate([MX[0],MY+MOTOR_R-.4,MZ-1.5])cube([MX[1]-MX[0],SPINE_Y[0]-MY-MOTOR_R+.45,3]);   // motor saddle (bonded can)
 for(q=FEET)translate([q[0],q[1],EAR_Z[0]])cube([q[2]-q[0],q[3]-q[1],.3]);}
module pads61(){for(p=PADS)translate([p[0],p[1],PCB_TOP-.01])cylinder(d=PAD_D,h=PAD_H+.02,$fn=36);}   // bonded: 0.01 into both faces
// Everything that moves with the isolated frame, with the drum at tilt a.
module module61(a=tilt){frame61();motor61();screw61();rail61();yoke61(a);drum61(a);}
module module_rigid61(a=tilt){frame61();motor61();screw61();rail61();yoke61(a);}         // without the drum
// ---- case: v25 body, old lid well patched, drum bore, drum box, wipers, keys, holes ----
module well_patch58(){intersection(){translate([0,0,ROOF_IN])rounded(W,L,ROOF-ROOF_IN,5);translate([22.6,21.75,0])cube([23.65,18.5,20]);}}
module bore61(){union(){axial(XB[0]-CLR,XB[1]+CLR,R+CLR);axial(XB[0]-1,XB[1]+1,RJ+.2);}}   // journal holes 0.2 radial: the V-ring seals on the wall face
module drum_box61(){difference(){union(){translate([XB[0]-.8,10.3,PCB_TOP])cube([XB[1]-XB[0]+1.6,.55,ROOF_IN-PCB_TOP+.01]);       // +y wall
 translate([XB[0]-.8,.9,PCB_TOP])cube([XB[1]-XB[0]+1.6,.6,ROOF_IN-PCB_TOP+.01]);                                                  // -y wall (to the case wall)
 for(x=[XB[0]-.8,XB[1]+.2])translate([x,.9,PCB_TOP])cube([.6,9.95,ROOF_IN-PCB_TOP+.01]);}}}                                    // end walls
VIEW=[[-45,15],[45,15],[-30,25],[30,25],[0,30]];
module view_cut61(){for(v=VIEW)fov61(v[0],v[1]);}
module case61(){difference(){union(){fixed25();well_patch58();drum_box61();}bore61();view_cut61();key_openings58();grille_holes58();vent_holes58();}}
module end_wipers61(){for(x=[XB[0]-CLR,XB[1]])difference(){axial(x,x+CLR,R+.3);axial(x-.1,x+CLR+.1,RJ+.3);}}
module wipers61(){end_wipers61();intersection(){difference(){axial(XB[0]+.2,XB[1]-.2,R+.6);axial(XB[0],XB[1],R);}
 union(){for(s=[-1,1])translate([0,AY+s*(R+.3)-.6,AZ+.6])cube([W,1.2,.8]);}}}
// Journal V-rings (LSR): on the journal, lip against the inner face of each end wall.
module vrings61(a=tilt){about_axis(a){for(x=[[XB[0]-1.6,XB[0]-.8],[XB[1]+.8,XB[1]+1.6]])difference(){axial(x[0],x[1],RJ+.9);axial(x[0]-.1,x[1]+.1,RJ);}}}
// ---- power card, switches, keys, speaker, vent (unchanged from v59) ----
module card58(){translate([CARD_XY[0],CARD_XY[1],CARD_Z[0]])rr(CARD_XY[2]-CARD_XY[0],CARD_XY[3]-CARD_XY[1],CARD_Z[1]-CARD_Z[0],1.0);}
SW_C=[[28.9,36.95],[39.3,36.95]];
function kc(x)=[(x[0]+x[1])/2,(KEY_Y[0]+KEY_Y[1])/2];
module key_outline58(x,grow=0,h=1,z=0){translate([x[0]-grow,KEY_Y[0]-grow,z])rr(x[1]-x[0]+2*grow,KEY_Y[1]-KEY_Y[0]+2*grow,h,KEY_R+grow);}
module switches58(){for(c=SW_C)translate([c[0]-1.3,c[1]-.8,CARD_Z[1]])cube([2.6,1.6,SW_H]);}
module key_pins58(){for(c=SW_C)translate([c[0],c[1],CARD_Z[1]+SW_H+.05])cylinder(d=1.2,h=ROOF_IN-SHEET-CARD_Z[1]-SW_H-.05);}
module key_openings58(){for(x=[STOP_X,READ_X])key_outline58(x,KEY_CLR,2,ROOF_IN-.5);}
module keypad_sheet58(){translate([STOP_X[0]-2,KEY_Y[0]-2,ROOF_IN-SHEET])rr(READ_X[1]-STOP_X[0]+4,KEY_Y[1]-KEY_Y[0]+3.4,SHEET,2);}
module key_caps58(p=0){for(x=[STOP_X,READ_X])key_outline58(x,0,ROOF-ROOF_IN,ROOF_IN-p*TRAVEL);
 translate([0,0,-p*TRAVEL]){for(d=[-1.4,1.4])translate([kc(STOP_X)[0]+d-.5,kc(STOP_X)[1]-3,ROOF])rr(1,6,MARK,.4);
  translate([kc(READ_X)[0],kc(READ_X)[1],ROOF])scale([1,1,.12])sphere(d=5);}}
module key_shape2d58(x,grow){translate([x[0]-grow,KEY_Y[0]-grow])translate([KEY_R+grow,KEY_R+grow])offset(KEY_R+grow)square([x[1]-x[0]-2*KEY_R,KEY_Y[1]-KEY_Y[0]-2*KEY_R]);}
module rims58(){translate([0,0,ROOF])linear_extrude(MARK)for(x=[STOP_X,READ_X])difference(){key_shape2d58(x,KEY_CLR+.7);key_shape2d58(x,KEY_CLR);
 translate([x[0]-2,KEY_Y[0]-2])square([x[1]-x[0]+4,2.3]);}}
module keys58(p=0){key_caps58(p);rims58();}
module card_parts58(){difference(){union(){translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[1]])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);
 translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[0]-1.2])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);}
 for(c=SW_C)translate([c[0]-1.9,c[1]-1.9,CARD_Z[1]-.1])cube([3.8,3.8,2]);}}
module grille_holes58(){for(q=GRILLE)translate([q[0],q[1],ROOF_IN-.01])cylinder(d=.9,h=1);}
module speaker53(){translate([SPK[0],SPK[1],2.54])cube([SPK[2]-SPK[0],SPK[3]-SPK[1],SPK_TOP-2.54]);}
module duct58(){translate([4.6,33.2,SPK_TOP])difference(){rr(4.8,4.6,ROOF_IN-SPK_TOP,.8);translate([.6,.6,-.1])rr(3.6,3.4,ROOF_IN-SPK_TOP+.2,.5);}}
module vent58(){translate([VENT[0],VENT[1],ROOF_IN-VENT_T])difference(){cylinder(d=VENT_OD,h=VENT_T);translate([0,0,-.1])cylinder(d=VENT_ID,h=VENT_T+.2);}}
module vent_holes58(){for(i=[-1:1])for(j=[-1:1])translate([VENT[0]+1.3*i,VENT[1]+1.3*j,ROOF_IN-.01])cylinder(d=.9,h=1);}
// ---- new internal parts ----
module erm61(){translate(ERM)cube(ERM_S);}
module hall61(){translate([HALL[0]-HALL_S[0]/2,HALL[1]-HALL_S[1]/2,PCB_TOP])cube(HALL_S);}
include <host64_bodies.scad>
// v64: the v48 static flex is gone (everything it reached is on the host's top strip); the health link is ffc64()
module bodies61(){union(){cell52();tray52();aux25();holder40();caps40();module43();ffc64();speaker53();}}
module host_plane58(){pcb_plane();}
// ---- probes ----
STEPS=[-45:15:45];
if(probe==1)intersection(){drum_sweep61();union(){bodies61();erm61();hall61();}}
if(probe==2)intersection(){drum_sweep61();case61();}
if(probe==3)intersection(){camera61(0);drum61(0);}
if(probe==4)for(v=VIEW)intersection(){fov_outside61(v[0],v[1]);union(){case61();wipers61();keys58();}}
if(probe==5)intersection(){drum_sweep61();host_plane58();}
if(probe==6)intersection(){union(){card58();card_parts58();switches58();}union(){bore61();bodies61();case61();}}
if(probe==7)intersection(){union(){keys58(0);keys58(1);}union(){drum_sweep61();wipers61();}}
if(probe==8)intersection(){key_pins58();union(){bodies61();card_parts58();case61();}}
if(probe==9)intersection(){duct58();union(){bodies61();case61();}}
if(probe==10)intersection(){vent58();union(){bodies61();case61();}}
if(probe==11)intersection(){wipers61();drum_sweep61();}
if(probe==12)for(a=[-45,0,45])intersection(){camera61(a);union(){bodies61();case61();host_plane58();}}
if(probe==14)intersection(){key_caps58(1);case61();}
if(probe==15)intersection(){keypad_sheet58();union(){card_parts58();switches58();bodies61();}}
// drive module (drum excluded) vs everything rigid, at each tilt with the matching nut position
if(probe==21)for(a=STEPS)intersection(){module_rigid61(a);union(){bodies61();case61();card58();card_parts58();keypad_sheet58();erm61();hall61();host_plane58();}}
// isolation gap: the moving module (with drum, minus its bore-running barrel) shifted 0.1 mm in y/z still clears all rigid parts
if(probe==22)for(d=[[0,.08,.08],[0,-.08,.08],[0,.08,-.08],[0,-.08,-.08],[.08,0,0],[-.08,0,0]])intersection(){translate(d)union(){module_rigid61(0);difference(){drum61(0);axial(XB[0]-.01,XB[1]+.01,R+.01);}}
 union(){bodies61();case61();erm61();hall61();host_plane58();card58();card_parts58();}}
// groove: pin and drum never collide over the sweep (they share the motion law)
if(probe==23)for(a=[-45:5:45])intersection(){yoke61(a);drum61(a);}
// engagement: the pin reaches into the (ungrooved) sleeve at every angle (expected NON-empty)
if(probe==24)for(a=[-45:15:45])intersection(){pin61(a);about_axis(a)axial(XJ[0],XB[0]-1.6,RJ);}
// yoke and nut vs frame, motor, rail ends and drum barrel (internal clearances)
if(probe==25)for(a=STEPS)intersection(){yoke61(a);union(){frame61();motor61();about_axis(a)axial(XB[0]-1.6,XB[1],R);}}
// drum box walls vs drum sweep (only the bore/journal clearances in between)
if(probe==26)intersection(){difference(){drum_box61();bore61();}drum_sweep61();}
// user ERM and hall sensor vs everything
if(probe==27)intersection(){union(){erm61();hall61();}union(){bodies61();case61();card58();card_parts58();module61(-45);module61(45);}}
// gel pads touch the PCB and the frame feet (contact) but nothing else
if(probe==28)intersection(){pads61();union(){bodies61();case61();motor61();yoke61(-45);yoke61(45);erm61();hall61();drum_sweep61();}}
if(probe==29)intersection(){pads61();union(){frame61();host_plane58();}}   // expected contact (bonded)
// drum (journal tips in the ear bushings) vs frame over the sweep
if(probe==30)intersection(){drum_sweep61();frame61();}
// V-rings: lip touches the end-wall inner face (expected contact), nothing else on the case
if(probe==31)intersection(){vrings61(0);case61();}
// v64 host board parts (generated boxes) against the mechanics
if(probe==32)intersection(){host64_F();union(){case61();cell52();tray52();aux25();holder40();caps40();module43();speaker53();card58();card_parts58();keypad_sheet58();duct58();vent58();}}
if(probe==33)for(a=[-45,45])intersection(){host64_F();module61(a);}
if(probe==34)intersection(){host64_B();union(){case61();ffc64();aux25();cell52();tray52();}}
if(probe==35)intersection(){ffc64();union(){case61();cell52();tray52();module43();holder40();caps40();}}
if(probe==36)intersection(){erm61();union(){host64_F();module61(-45);module61(45);}}
if(probe==37)intersection(){drum_sweep61();host64_F();}
// ---- display ----
module device61(){
 if(!cutaway){color([.20,.24,.28])if(case_stl)import("preview/case61.stl");else case61();color([.12,.13,.14])wipers61();
  translate([0,0,.06]){color([.95,.45,.10])key_caps58();color([.25,.28,.32])rims58();}}
 else{color([.20,.24,.28,.35])intersection(){if(case_stl)import("preview/case61.stl");else case61();translate([-1,-1,-1])cube([60,60,ROOF_IN+.9]);}
  color([.75,.75,.78])frame61();color([.35,.35,.38])motor61();color([.85,.80,.40])screw61();color([.6,.6,.6])rail61();color([.95,.95,.92])yoke61();
  color([.30,.75,.45])pads61();color([.85,.25,.25])erm61();color([.2,.2,.2])hall61();color([.15,.15,.15])vrings61();
  color([.1,.45,.25])host_plane58();color([.80,.70,.20,.6])cell52();color([.3,.6,.9])aux25();color([.5,.5,.55])module43();
  color([.92,.92,.85])host64_F();color([.70,.70,.62])host64_B();color([.95,.55,.75])ffc64();}   // v64: host board parts + health FFC
 color([.18,.42,.70])drum61();color([.55,.85,.95,.8])window61();
 if(show_strap)strap57();}
if(part=="device")device61();
if(part=="case")case61();
// parts for mass properties (scripts/check_isolated_drive_v61.py)
if(part=="frame")frame61();
if(part=="drum0")drum61(0);
if(part=="yoke0")difference(){yoke61(0);pin61(0);}
if(part=="steel")union(){screw61();rail61();pin61(0);}
if(part=="pads")pads61();
