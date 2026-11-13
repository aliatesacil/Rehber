// v71 PoC case for the 3,000 TL budget (from v70; v70 itself is unchanged).
// Parts that changed for the budget and drive the case:
// - SG90 9 g servo (sold locally) instead of the imported AFRC D1602. The SG90 is longer along the shaft and
//   its body reaches 6 mm above the drum axis, so: case 70 mm long (was 66), drum 16 mm long (was 18),
//   and a 1.5 mm servo HOOD on the lid over the servo and its horn. SG90 mounting tabs are cut off flush;
//   the printed cradle and the hood hold the body.
// - 400 mAh LiPo 35 x 25 x 5 mm (Direnc.net, with protection) instead of 602030: the back board rail is now
//   a ledge on the back wall, so the cell can use the full floor width under the board.
// - PAM8403 amp (18.5 x 21.1), MPU6050 (GY-521), NEO-6M mini GPS, MT3608 5 V boost for the servo,
//   6.7 x 14.5 mm pager vibration motor in two floor saddles.
// Everything else (dev lid / closed lid, M2 heat-set inserts, battery switch, board on top) as v70.
// Sizes: (src) shop page or datasheet, (est) to be measured. Checks: scripts/check_poc71.py.
probe=0;part="none";lid_type="dev";tilt=0;explode=0;$fn=64;
L=70;W=48;H=28;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;
// ---- drum ----
AX=[0,9,22];DR=6.5;DWALL=1.1;DX=[32.7,48.7];JR=1.5;JX=[48.7,51.4];
CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];FPC_W=13;
// ---- SG90 (shaft along +X on the drum axis; tabs cut off) ----
SG_H=22.7;SG_TOWER=4.0;SG_W=12.2;SG_L=22.5;SG_SHAFT=6.1;     // (src class) TowerPro SG90 drawing; (est) shaft 6.1 mm from the body end: measure
SERVO_P=[WALL+.3,AX[1]-SG_W/2,AX[2]-(SG_L-SG_SHAFT)];SERVO_S=[SG_H+SG_TOWER,SG_W,SG_L];   // body + gear tower (whole footprint, conservative)
HORN_R=6.0;                                   // SG90 horn: hub + arm trimmed to 12 mm, screwed to the drum end
HOOD_ROOF=1.2;HOOD=[0,17.4,AX[2]+max(SG_SHAFT,HORN_R)+.4+HOOD_ROOF];   // lid hood over servo + horn: y extent, top z (servo top + 0.4 + roof)
// ---- modules ----
BRD_P=[27,18.85,20.2];BRD_S=[40,27,6];        // (src 40 x 27, est 6 mm) ESP32-S3 N16R8 CAM, parts side up
USB_Y=32.5;USB_Z=24.0;                        // (est) USB-C on the +X short edge
RAIL_F=[19.0,20.2];LEDGE_Y=44.5;LEDGE_Z=7.4;  // front rail from the floor; back ledge on the wall above the cell
BAT_P=[28,20.6,1.8];BAT_S=[35,25,5];          // (src) Direnc.net 16406 3.7 V 400 mAh, 5 x 25 x 35, with protection
AMP_P=[28,21.6,8.5];AMP_S=[21.1,18.5,3];      // (src) PAM8403 HW-104, 1.85 x 2.11 cm
MT_P=[27,26,12.3];MT_S=[36,17,6];             // (src class) MT3608 module 36 x 17, (est) 6 mm with the trimmer
CHG_P=[5.8,16.6,FLOOR];CHG_S=[17,26,4];       // (src class) TP4056 USB-C module
LDO_P=[7,18,6];LDO_S=[10,10,3];               // (est) LR9102 3.3 V on perfboard
ACC_P=[2.5,23,9.5];ACC_S=[21.2,16.4,3];       // (src class) GY-521 MPU6050
GPS_P=[6,21,18.8];GPS_S=[17,23,7];            // (est) NEO-6M mini 17 x 23, antenna up, under the closed part of the lid
SPK_C=[13,46.2,11];SPK_D=15;SPK_H=3.5;        // (est) 15 mm 8 ohm speaker against the back wall
PPG_P=[34,2.5,FLOOR];PPG_S=[14,14,3.0];PPG_WIN=[8,6];
ERM_X=[53.2,67.7];ERM_Y=8.5;ERM_Z=FLOOR+.5+3.7;ERM_D=6.9;ERM_MASS=[63.2,7.4];   // (src) 6.7 x 14.5 pager motor; mass end swept at 7.4 mm
KPCB_P=[51.8,3.5,18.5];KPCB_S=[15.5,10,1.6];KEYS=[[55,9.5],[64,9.5]];KCAP_D=7.6;KSW=[6,6,5];
SW_P=[64.4,22,12];SW_S=[3.8,8.6,3.5];SW_TRAVEL=2;   // (src class) SK12D07 slide switch, lever through the right wall
POSTS=[[2.8,19.8],[54.5,16.2],[66.3,16.2],[2.8,45.2]];POST_D=5.2;
INSERT=[3.2,4.2];                             // M2 heat-set insert: hole diameter, depth
STRAP_W=22.5;STRAP_T=2.5;LUG_H=4;
DEV_WIN=[28.3,20.3,65.7,44.3];                // dev lid opening over the board (x0,y0,x1,y1)
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
module brd(){translate(BRD_P)cube(BRD_S);}
module bat(){translate(BAT_P)cube(BAT_S);}
module chg(){translate(CHG_P)cube(CHG_S);}
module ldo(){translate(LDO_P)cube(LDO_S);}
module ppg(){translate(PPG_P)cube(PPG_S);}
module erm(){translate([ERM_X[0],ERM_Y,ERM_Z])rotate([0,90,0])cylinder(d=ERM_D,h=ERM_MASS[0]-ERM_X[0]);
 translate([ERM_MASS[0],ERM_Y,ERM_Z])rotate([0,90,0])cylinder(d=ERM_MASS[1],h=ERM_X[1]-ERM_MASS[0]);}   // body + swept mass
module acc(){translate(ACC_P)cube(ACC_S);}
module amp(){translate(AMP_P)cube(AMP_S);}
module mt(){translate(MT_P)cube(MT_S);}
module gps(){translate(GPS_P)cube(GPS_S);}
module spk(){translate([SPK_C[0],SPK_C[1]-SPK_H,SPK_C[2]])rotate([-90,0,0])cylinder(d=SPK_D,h=SPK_H);}
module servo(){translate(SERVO_P)cube(SERVO_S);axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);}   // + output spline
module sw(){translate(SW_P)cube(SW_S);}
module horn(){difference(){axial(SERVO_P[0]+SERVO_S[0]+.3,DX[0],HORN_R);axial(SERVO_P[0]+SERVO_S[0],SERVO_P[0]+SERVO_S[0]+3.35,2.45);}}   // hub bore takes the 4.8 mm spline
module keypcb(){translate(KPCB_P)cube(KPCB_S);for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
module caps(){for(k=KEYS)translate([k[0],k[1],KPCB_P[2]+KPCB_S[2]+KSW[2]])cylinder(d=KCAP_D,h=H+1-(KPCB_P[2]+KPCB_S[2]+KSW[2]));}
module bodies(){brd();bat();chg();ldo();ppg();erm();acc();amp();mt();gps();spk();servo();keypcb();sw();}
module pairs(){for(i=[0:$children-2])intersection(){children(i);union(){for(j=[i+1:$children-1])children(j);}}}
MC=(DX[0]+DX[1])/2;
// camera FPC: drops from the drum's bottom slot, runs back low, rises in front of the front rail and over
// the board's front edge to its socket (75 mm cable; the loop under the drum takes the +/-45 deg twist)
module fpc(){translate([MC-FPC_W/2,AX[1]-.5,5.0])cube([FPC_W,1,AX[2]-DR-.5-5.0]);
 translate([MC-FPC_W/2,AX[1]-.5,5.0])cube([FPC_W,18.4-AX[1],.3]);
 translate([MC-FPC_W/2,18.1,5.0])cube([FPC_W,.3,BRD_P[2]+BRD_S[2]-5.0+.2]);}
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([MC-(FPC_W+.6)/2,AX[1]-1,AX[2]-DR-1])cube([FPC_W+.6,2,3]);}}      // bottom slot as wide as the FPC (v70: 11 mm)
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])cylinder(r=JR+.15,h=5);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.2,FLOOR])cube([SERVO_S[0]+.5,SERVO_S[1]+2.4,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.1,.15,0])cube(SERVO_S+[.2,.3,10]);}}
module rails(){translate([BRD_P[0]+1,RAIL_F[0],FLOOR])cube([BRD_S[0]-2,RAIL_F[1]-RAIL_F[0],BRD_P[2]-FLOOR-.01]);
 translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,BRD_P[2]-LEDGE_Z-.01]);}   // back: ledge on the wall, cell slides under it
module erm_saddles(){for(x=[54.2,59.2])translate([x,ERM_Y-4.6,FLOOR])difference(){cube([2,9.2,ERM_Z-FLOOR+1.2]);translate([-1,4.6,ERM_Z-FLOOR])rotate([0,90,0])cylinder(d=ERM_D+.1,h=4);}}
module sw_holder(){difference(){translate([SW_P[0]-1.2,SW_P[1]-1.2,FLOOR])cube([L-WALL-SW_P[0]+1.2,SW_S[1]+2.4,SW_P[2]-FLOOR+SW_S[2]]);translate(SW_P-[0,.1,0])cube(SW_S+[2,.2,5]);}}
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);translate([0,0,ZTOP-FLOOR-INSERT[1]])cylinder(d=INSERT[0],h=INSERT[1]+1);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,LUG_H]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);}}
module usb_hole(){translate([BRD_P[0]+BRD_S[0]-.2,USB_Y-6.9,USB_Z-3.6])cube([L-BRD_P[0]-BRD_S[0]+1,13.8,7.2]);}
module sw_slot(){translate([L-WALL-1,SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-1.1,SW_P[2]+SW_S[2]/2-1.1])cube([WALL+2,SW_TRAVEL+2.2,2.2]);}
module spk_grille(){for(i=[-1:1])for(j=[-1:1])translate([SPK_C[0]+2.6*i,W-WALL-1,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.4,h=WALL+2);}
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();erm_saddles();sw_holder();posts();strap_lugs();}usb_hole();sw_slot();spk_grille();ppg_window();
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module hood_outer(){intersection(){translate([0,0,ZTOP])rr(L,W,HOOD[2]-ZTOP,R);translate([0,0,ZTOP])cube([DX[0]-.6,HOOD[1],HOOD[2]-ZTOP]);}}
module hood_inner(){translate([WALL+.1,WALL+.1,ZTOP-2])cube([DX[0]-WALL-.1+.01,HOOD[1]-1.0-WALL-.1,HOOD[2]-HOOD_ROOF-(ZTOP-2)]);}
module lid(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);hood_outer();translate([WALL+.25,WALL+.25,ZTOP-1.2])difference(){rr(L-2*WALL-.5,W-2*WALL-.5,1.2,R-WALL);
   translate([1.2,1.2,-1])rr(L-2*WALL-2.9,W-2*WALL-2.9,3,max(.5,R-WALL-1.2));}}
 hood_inner();                                                                                             // servo + horn pocket under the hood
 translate([BRD_P[0]-.3,BRD_P[1]-.3,ZTOP-1.3])cube([BRD_S[0]+.6,BRD_S[1]+.6,1.31]);                        // no lip over the board
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);                                 // drum slot
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);
 usb_hole();
 if(t=="dev")translate([DEV_WIN[0],DEV_WIN[1],ZTOP-2])rr(DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1],LID+4,1);
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.4,h=LID+4);translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();lid(t);}
if(probe==1)pairs(){brd();bat();chg();ldo();ppg();erm();acc();amp();mt();gps();spk();servo();keypcb();sw();}
if(probe==2)intersection(){bodies();union(){case("dev");lid("closed");}}
if(probe==3)intersection(){drum_sweep();union(){bodies();case("closed");fpc();horn();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([BRD_P[0]+BRD_S[0],USB_Y-6.5,USB_Z-3.25])cube([12,13,6.5]);case("closed");}   // USB-C plug + overmold
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ldo();ppg();erm();acc();amp();mt();gps();spk();servo();keypcb();sw();case("closed");horn();}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([BRD_P[0]+2.5,BRD_P[1]+2.5,BRD_P[2]+BRD_S[2]])cube([BRD_S[0]-5,BRD_S[1]-5,10]);lid("dev");}
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-.6,SW_P[2]+SW_S[2]/2-.6])cube([8,SW_TRAVEL+1.2,1.2]);case("closed");}
if(probe==14)for(i=[-1:1])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}
if(probe==15)intersection(){translate([ERM_MASS[0],ERM_Y,ERM_Z])rotate([0,90,0])cylinder(d=ERM_MASS[1],h=ERM_X[1]-ERM_MASS[0]);union(){case("closed");fpc();}}   // vibration mass spins free
if(probe==16)intersection(){translate(BAT_P-[0,0,.1])cube(BAT_S+[0,0,.2]);case("closed");}   // the cell (and its insertion path under the ledge) is clear of the case
if(part=="base")base();
if(part=="lid")translate([0,W,HOOD[2]])rotate([180,0,0])lid(lid_type);
if(part=="drum")rotate([0,90,0])translate([-DX[0],0,0])drum(0);
if(part=="caps")keycaps();
module assembly(){color([.25,.28,.32])base();translate([0,0,explode])color([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();color([.85,.6,.2])fpc();
 color([.1,.35,.6])brd();color([.8,.7,.2])bat();color([.15,.5,.8])chg();color([.4,.4,.4])ldo();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();
 color([.5,.2,.6])acc();color([.1,.5,.2])amp();color([.6,.3,.1])mt();color([.8,.8,.75])gps();color([.2,.2,.2])spk();color([.2,.3,.8])servo();color([.1,.45,.25])keypcb();color([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}
