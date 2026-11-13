// v59: v58 drum moved to the empty (bottom-right in top view) corner; the linear servo moves
// +6.9 mm in Y into the freed band and its thin steel roof patch moves with it. Speaker grille
// and vent holes become equal 3 x 3 grids.
// v58 concept: sealed camera DRUM that turns both ways (-45..+45 deg) about X, replacing
// the one-way hinged lid + bellows. The old lid well is closed by a roof patch; the drum
// runs in a bore with 0.10 mm radial clearance and two LSR wiper lips along the slot.
// Freed space takes the power card (bottom right) with READ/STOP on its F face, so the
// keys sit near the bottom-right corner; the speaker grille moves to the bottom-left
// corner over LS401; one Gore VE80510 vent sits near the top-left corner.
// Concept CAD with interference / line-of-sight probes only.
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v19-collar-flanges/rehber_collar_flanges.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v25-health-under-battery/health_aux.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
use <../v48-static-main-flex-reservation/static_main_flex.scad>
use <../v52-buttons-vents/preview52.scad>
probe=0;part="none";angle=0;tilt=0;show_strap=false;case_stl=false;$fn=72;
W=47;L=41;ROOF_IN=9.25;ROOF=9.85;
// Drum
AY=5.90;AZ=7.10;    // corner drum: bore Y 1.55..10.25 (inner wall Y 1, moved servo from Y 10.5)
R=4.25;WALL=.45;CLR=.10;DX=[25.5,43.5];   // r_in 3.80 holds the 6.0 x 4.4 mm OV3660/M5 module (needs 3.72)
// Stepped drum: only the full-radius barrel (DX inset by EXP) shows in the roof slot; the closed
// ends step down to journals of radius RJ that stay under the roof (top 0.15 mm below ROOF_IN),
// so the journal V-ring seals and the camera flex chamber are inside the sealed body.
EXP=1.4;RJ=2.0;
// Selected camera: OV3660 CSP3 (5.01x4.96, 0.81 max) + iadiy M5 board lens CL5P1.6I3.6FL2.9 in a
// 6x6 mm holder on a 6x6 mm sensor PCB. Envelope (X, Y, optical depth), centred on the axis.
CAM=[6.0,6.0,4.4];
FOV_HALF=30;                        // half field of view in the tilt plane
WIN=[14,5.2,.4];                    // PC window (X, arc chord, thickness)
// Power card moved to the freed bottom-right region; READ/STOP on its F face.
CARD_XY=[23.0,30.9,45.4,39.7];CARD_Z=[7.0,7.6];SW_H=.6;
// Flush silicone keypad: PC-insert caps in roof openings, top flush with the roof; marks/rims +0.3.
KEY_Y=[31.0,39.6];STOP_X=[24.4,33.4];READ_X=[34.8,43.8];KEY_R=2.5;KEY_CLR=.2;SHEET=.2;TRAVEL=.33;MARK=.3;
// Speaker LS401 (host F, X 5.1..18.1, Y 31..39, top Z 6.14) and its corner grille.
SPK=[5.1,31.0,18.1,39.0];SPK_TOP=6.14;GRILLE=[for(i=[0:2])for(j=[0:2])[5.8+1.2*i,34.4+1.2*j]];   // 3 x 3, equal rows, inside the acoustic duct (X 5.2..8.8, Y 33.8..37.4)
VENT=[7.0,7.0];VENT_OD=10.2;VENT_ID=5.5;VENT_T=.31;
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AY,AZ])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AY,AZ])rotate([a,0,0])translate([0,-AY,-AZ])children();}
// ---- drum, camera, window, field of view (all in the drum frame, rotated by tilt) ----
module drum58(a=tilt){about_axis(a)difference(){union(){axial(DX[0]+EXP,DX[1]-EXP,R);axial(DX[0],DX[1],RJ);}
 axial(DX[0]+EXP+.5,DX[1]-EXP-.5,R-WALL);   // closed ends: 0.5 mm end walls
 translate([(DX[0]+DX[1])/2-WIN[0]/2,AY-WIN[1]/2,AZ+R-WALL-.2])cube([WIN[0],WIN[1],WALL+.4]);}}
module window58(a=tilt){about_axis(a)intersection(){axial(DX[0]+EXP+.5,DX[1]-EXP-.5,R-.15);difference(){
 translate([(DX[0]+DX[1])/2-WIN[0]/2,AY-WIN[1]/2,AZ+R-WALL-.05])cube([WIN[0],WIN[1],WALL]);axial(DX[0],DX[1],R-WALL-.05);}}}
module camera58(a=tilt){about_axis(a)translate([(DX[0]+DX[1])/2-CAM[0]/2,AY-CAM[1]/2,AZ-CAM[2]/2])cube(CAM);}
// FOV wedge from the lens (top of the camera envelope) through the window, 3 mm wide in X.
module fov58(a=tilt,half=FOV_HALF){about_axis(a)translate([DX[0]+EXP,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-2*EXP)
 polygon([[AY,AZ+CAM[2]/2],[AY-15*tan(half),AZ+CAM[2]/2+15],[AY+15*tan(half),AZ+CAM[2]/2+15]]);}
module fov_outside58(a=tilt,half=FOV_HALF){difference(){fov58(a,half);axial(DX[0]-1,DX[1]+1,R+.01);}}   // only the part outside the drum
// ---- case: v25 body, old lid well closed by a roof patch, drum bore, wipers ----
module well_patch58(){intersection(){translate([0,0,ROOF_IN])rounded(W,L,ROOF-ROOF_IN,5);translate([22.6,21.75,0])cube([23.65,18.5,20]);}}
module bore58(){union(){axial(DX[0]+EXP-CLR,DX[1]-EXP+CLR,R+CLR);axial(DX[0]-.2,DX[1]+.2,RJ+CLR);}}
// Required clear field: +/-15 deg at +/-45 tilt, +/-25 at +/-30, full +/-30 at 0 (edge vignetting allowed
// beyond these). The roof is cut back exactly along these wedges (a V-trough beside the drum).
VIEW=[[-45,15],[45,15],[-30,25],[30,25],[0,30]];
module view_cut58(){for(v=VIEW)fov58(v[0],v[1]);}
module case58(){difference(){union(){difference(){union(){fixed25();well_patch58();}servo_bay59();}servo_plate59();servo_bond59();}bore58();view_cut58();key_openings58();grille_holes58();vent_holes58();}}
// Wiper lips: LSR strips on both slot edges, touching the drum (0.1 mm interference in practice).
// End lips on the slot end walls, touching the drum shoulders (sand stop at the slot ends).
module end_wipers58(){for(x=[DX[0]+EXP-CLR,DX[1]-EXP])difference(){axial(x,x+CLR,R+.3);axial(x-.1,x+CLR+.1,RJ+.3);}}
module wipers58(){end_wipers58();intersection(){difference(){axial(DX[0]+EXP+.2,DX[1]-EXP-.2,R+.6);axial(DX[0],DX[1],R);}
 union(){for(s=[-1,1])translate([0,AY+s*(R+.3)-.6,AZ+.6])cube([W,1.2,.8]);}}}   // lips at ~75 deg from the top
// ---- power card + switches + keys (bottom right) ----
module card58(){translate([CARD_XY[0],CARD_XY[1],CARD_Z[0]])rr(CARD_XY[2]-CARD_XY[0],CARD_XY[3]-CARD_XY[1],CARD_Z[1]-CARD_Z[0],1.0);}
module card_parts58(){translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[1]])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);
 translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[0]-1.2])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);}
function kc(x)=[(x[0]+x[1])/2,(KEY_Y[0]+KEY_Y[1])/2];
// Switch/actuator centres from the v58 card plan (1.65 mm below the key centres).
SW_C=[[28.9,36.95],[39.3,36.95]];
module key_outline58(x,grow=0,h=1,z=0){translate([x[0]-grow,KEY_Y[0]-grow,z])rr(x[1]-x[0]+2*grow,KEY_Y[1]-KEY_Y[0]+2*grow,h,KEY_R+grow);}
module switches58(){for(c=SW_C)translate([c[0]-1.3,c[1]-.8,CARD_Z[1]])cube([2.6,1.6,SW_H]);}
// Actuator nub moulded under the keypad sheet; stops PIN_GAP above the switch.
module key_pins58(){for(c=SW_C)translate([c[0],c[1],CARD_Z[1]+SW_H+.05])cylinder(d=1.2,h=ROOF_IN-SHEET-CARD_Z[1]-SW_H-.05);}
module key_openings58(){for(x=[STOP_X,READ_X])key_outline58(x,KEY_CLR,2,ROOF_IN-.5);}
// Keypad sheet bonded under the roof: the IP67 boundary for both keys (2 mm bond land).
module keypad_sheet58(){difference(){translate([STOP_X[0]-2,KEY_Y[0]-2,ROOF_IN-SHEET])rr(READ_X[1]-STOP_X[0]+4,KEY_Y[1]-KEY_Y[0]+3.4,SHEET,2);}}
module key_caps58(p=0){for(x=[STOP_X,READ_X])key_outline58(x,0,ROOF-ROOF_IN,ROOF_IN-p*TRAVEL);
 translate([0,0,-p*TRAVEL]){for(d=[-1.4,1.4])translate([kc(STOP_X)[0]+d-.5,kc(STOP_X)[1]-3,ROOF])rr(1,6,MARK,.4);
  translate([kc(READ_X)[0],kc(READ_X)[1],ROOF])scale([1,1,.12])sphere(d=5);}}
// Tactile rims around each opening and a divider ridge between the keys.
// Built from 2D offsets (no 3D difference): avoids preview artefacts on the caps below.
module key_shape2d58(x,grow){translate([x[0]-grow,KEY_Y[0]-grow])translate([KEY_R+grow,KEY_R+grow])offset(KEY_R+grow)square([x[1]-x[0]-2*KEY_R,KEY_Y[1]-KEY_Y[0]-2*KEY_R]);}
module rims58(){translate([0,0,ROOF])linear_extrude(MARK)for(x=[STOP_X,READ_X])difference(){key_shape2d58(x,KEY_CLR+.7);key_shape2d58(x,KEY_CLR);
 translate([x[0]-2,KEY_Y[0]-2])square([x[1]-x[0]+4,2.3]);}}   // open toward the drum: no rim in the view
module keys58(p=0){key_caps58(p);rims58();}
module card_parts58(){difference(){union(){translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[1]])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);
 translate([CARD_XY[0]+.3,CARD_XY[1]+.3,CARD_Z[0]-1.2])rr(CARD_XY[2]-CARD_XY[0]-.6,CARD_XY[3]-CARD_XY[1]-.6,1.2,.8);}
 for(c=SW_C)translate([c[0]-1.9,c[1]-1.9,CARD_Z[1]-.1])cube([3.8,3.8,2]);}}
// ---- speaker grille (bottom-left corner) and vent (top-left corner) ----
module grille_holes58(){for(q=GRILLE)translate([q[0],q[1],ROOF_IN-.01])cylinder(d=.9,h=1);}
module speaker53(){translate([SPK[0],SPK[1],2.54])cube([SPK[2]-SPK[0],SPK[3]-SPK[1],SPK_TOP-2.54]);}
// Acoustic duct: LSR gasket tube from the speaker top to the roof under the grille + ePTFE acoustic membrane.
module duct58(){translate([4.6,33.2,SPK_TOP])difference(){rr(4.8,4.6,ROOF_IN-SPK_TOP,.8);translate([.6,.6,-.1])rr(3.6,3.4,ROOF_IN-SPK_TOP+.2,.5);}}
module vent58(){translate([VENT[0],VENT[1],ROOF_IN-VENT_T])difference(){cylinder(d=VENT_OD,h=VENT_T);translate([0,0,-.1])cylinder(d=VENT_ID,h=VENT_T+.2);}}
module vent_holes58(){for(i=[-1:1])for(j=[-1:1])translate([VENT[0]+1.3*i,VENT[1]+1.3*j,ROOF_IN-.01])cylinder(d=.9,h=1);}   // 3 x 3 inside the 5.5 mm active area
SERVO_DY=6.9;
module servo59(){translate([0,SERVO_DY,0])servo();}
// Thin roof over the moved servo (its top Z 9.45 is above the 9.25 roof underside), as v16 did:
// polymer bay cut + 0.132 mm bond + 0.15 mm 316L plate, clipped to the body outline.
module servo_bay59(){translate([23.3,3.1+SERVO_DY,9.2])cube([22.2,16,1]);}
module servo_plate59(){intersection(){translate([0,0,9.70])rounded(W,L,.15,5);translate([22.3,2.1+SERVO_DY,0])cube([24.2,18,20]);}}
module servo_bond59(){difference(){intersection(){translate([0,0,9.568])rounded(W,L,.132,5);translate([22.3,2.1+SERVO_DY,0])cube([24.2,18,20]);}servo_bay59();}}
module bodies58(){union(){cell52();tray52();aux25();servo59();holder40();caps40();module43();flex52();speaker53();}}
module drum_sweep58(){for(a=[-45:15:45])drum58(a);}
module host_plane58(){pcb_plane();}
// ---- probes ----
if(probe==1)intersection(){drum_sweep58();bodies58();}
if(probe==2)intersection(){drum_sweep58();case58();}
if(probe==3)intersection(){camera58(0);drum58(0);}
if(probe==4)for(v=VIEW)intersection(){fov_outside58(v[0],v[1]);union(){case58();wipers58();keys58();}}
if(probe==5)intersection(){drum_sweep58();host_plane58();}
if(probe==6)intersection(){union(){card58();card_parts58();switches58();}union(){bore58();bodies58();case58();}}
if(probe==7)intersection(){union(){keys58(0);keys58(1);}union(){drum_sweep58();wipers58();}}
if(probe==14)intersection(){key_caps58(1);case58();}   // pressed caps clear the case; pressing the sheet is the actuation
if(probe==16)intersection(){servo59();union(){case58();card58();card_parts58();keypad_sheet58();}}
if(probe==15)intersection(){keypad_sheet58();union(){card_parts58();switches58();bodies58();}}
if(probe==8)intersection(){key_pins58();union(){bodies58();card_parts58();case58();}}
if(probe==9)intersection(){duct58();union(){bodies58();case58();}}
if(probe==10)intersection(){vent58();union(){bodies58();case58();}}
if(probe==11)intersection(){wipers58();drum_sweep58();}
if(probe==12)for(a=[-45,0,45])intersection(){camera58(a);union(){bodies58();case58();host_plane58();}}
// ---- display ----
module device58(){
 color([.20,.24,.28])if(case_stl)import("preview/case59.stl");else case58();   // pre-rendered case avoids preview artefactscolor([.12,.13,.14])wipers58();
 color([.18,.42,.70])drum58();color([.55,.85,.95,.8])window58();
 translate([0,0,.06]){color([.95,.45,.10])key_caps58();color([.25,.28,.32])rims58();}   // display offset only (coplanar faces)
 if(show_strap)strap57();}
if(part=="device")device58();
if(part=="case")case58();
