// v70 PoC case for FIRMWARE DEVELOPMENT (from v69; v69 itself is unchanged).
// - ESP32-S3 CAM board on the top layer, parts side up: with the DEV lid its whole top is open
//   (BOOT/RESET buttons, LEDs, pins for probes); the CLOSED lid fits the same base for demos.
// - Lid on 4 M2 brass heat-set inserts (repeated opening does not strip printed threads).
// - Battery isolator switch in the right wall: run from USB only, or cut the cell while flashing.
// - Speaker on the back wall (15 mm), firing through a wall grille; the top is left for the board.
// - Board rests on two rails over the battery/amp bay; lifting the board opens the bay.
// Sizes: (src) vendor listing, (est) to be measured. Checks: scripts/check_poc70.py.
probe=0;part="none";lid_type="dev";tilt=0;explode=0;$fn=64;
L=66;W=48;H=28;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;
// ---- drum (v69 drum, axis raised with the case) ----
AX=[0,9,22];DR=6.5;DWALL=1.1;DX=[21.5,39.5];JR=1.5;JX=[39.5,42.2];
CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];FPC_W=13;
// ---- modules ----
BRD_P=[23,18.85,20.2];BRD_S=[40,27,6];        // (src 40 x 27, est 6 mm) ESP32-S3 N16R8 CAM, parts side up
USB_Y=32.5;USB_Z=24.0;                        // (est) USB-C on the +X short edge
RAIL_Y=[[19.0,20.2],[44.5,45.7]];             // board rails under its long edges
BAT_P=[24,20.6,1.8];BAT_S=[32.5,20.5,6.2];    // (src) 602030 + protection board, on the floor
AMP_P=[24,21.6,8.5];AMP_S=[19.4,17.8,3];      // (src) Adafruit 3006
CHG_P=[5.4,15.5,FLOOR];CHG_S=[17,26,4];       // (src class) TP4056 USB-C module
LDO_P=[7,18,6];LDO_S=[10,10,3];               // (est) 3.3 V LDO on perfboard
ACC_P=[2.5,23,9.5];ACC_S=[20.4,15.8,3];       // (src) GY-291
GPS_P=[4,23,20.3];GPS_S=[18,18,6];            // (src) BN-180, patch up, under the closed part of the lid
SPK_C=[13,46.2,11];SPK_D=15;SPK_H=3.5;        // (est) 15 mm 8 ohm speaker against the back wall (centre x, wall y, centre z)
PPG_P=[24,2.5,FLOOR];PPG_S=[14,14,3.0];PPG_WIN=[8,6];
ERM_C=[50,9];ERM_D=10;ERM_H=3;
SERVO_P=[4.5,4.9,9.5];SERVO_S=[16.5,8.2,16.5];// (src) AFRC D1602, shaft at Y 9, Z 22 (est: 4 mm below its top)
KPCB_P=[45,3.5,18.5];KPCB_S=[15.5,10,1.6];KEYS=[[48.5,9.5],[57.5,9.5]];KCAP_D=7.6;KSW=[6,6,5];
SW_P=[60.4,22,12];SW_S=[3.8,8.6,3.5];SW_TRAVEL=2;   // (src class) SK12D07 slide switch, lever through the right wall
POSTS=[[2.8,18.0],[42,16.2],[62.3,16.2],[2.8,45.2]];POST_D=5.2;
INSERT=[3.2,4.2];                             // M2 heat-set insert: hole diameter, depth (insert M2 x 3, OD 3.5)
STRAP_W=22.5;STRAP_T=2.5;LUG_H=4;
DEV_WIN=[24.3,20.3,61.7,44.3];                      // dev lid opening over the board (x0,y0,x1,y1)
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
module brd(){translate(BRD_P)cube(BRD_S);}
module bat(){translate(BAT_P)cube(BAT_S);}
module chg(){translate(CHG_P)cube(CHG_S);}
module ldo(){translate(LDO_P)cube(LDO_S);}
module ppg(){translate(PPG_P)cube(PPG_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D,h=ERM_H);}
module acc(){translate(ACC_P)cube(ACC_S);}
module amp(){translate(AMP_P)cube(AMP_S);}
module gps(){translate(GPS_P)cube(GPS_S);}
module spk(){translate([SPK_C[0],SPK_C[1]-SPK_H,SPK_C[2]])rotate([-90,0,0])cylinder(d=SPK_D,h=SPK_H);}
module servo(){translate(SERVO_P)cube(SERVO_S);}
module sw(){translate(SW_P)cube(SW_S);}
module horn(){axial(SERVO_P[0]+SERVO_S[0],DX[0],3.8);}
module keypcb(){translate(KPCB_P)cube(KPCB_S);for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
module caps(){for(k=KEYS)translate([k[0],k[1],KPCB_P[2]+KPCB_S[2]+KSW[2]])cylinder(d=KCAP_D,h=H+1-(KPCB_P[2]+KPCB_S[2]+KSW[2]));}
module bodies(){brd();bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();}
MC=(DX[0]+DX[1])/2;
// camera FPC: drops from the drum's bottom slot, runs back low, rises in front of the front rail and over
// the board's front edge to its socket (75 mm cable; the loop under the drum takes the +/-45 deg twist)
module fpc(){translate([MC-FPC_W/2,AX[1]-.5,5.0])cube([FPC_W,1,AX[2]-DR-.5-5.0]);
 translate([MC-FPC_W/2,AX[1]-.5,5.0])cube([FPC_W,18.4-AX[1],.3]);
 translate([MC-FPC_W/2,18.1,5.0])cube([FPC_W,.3,BRD_P[2]+BRD_S[2]-5.0+.2]);}
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([MC-5.5,AX[1]-1,AX[2]-DR-1])cube([11,2,3]);}}
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])cylinder(r=JR+.15,h=5);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.2,FLOOR])cube([SERVO_S[0]+.5,SERVO_S[1]+2.4,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.1,.15,0])cube(SERVO_S+[.2,.3,10]);}}
module rails(){for(r=RAIL_Y)translate([BRD_P[0]+1,r[0],FLOOR])difference(){cube([BRD_S[0]-2,r[1]-r[0],BRD_P[2]-FLOOR-.01]);
 if(r[0]<25)translate([MC-FPC_W/2-BRD_P[0]-1.5,-1,-1])cube([FPC_W+1,5,6]);}}            // (front rail notch: not needed, cable passes in front)
module sw_holder(){difference(){translate([SW_P[0]-1.2,SW_P[1]-1.2,FLOOR])cube([L-WALL-SW_P[0]+1.2,SW_S[1]+2.4,SW_P[2]-FLOOR+SW_S[2]]);translate(SW_P-[0,.1,0])cube(SW_S+[2,.2,5]);}}
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);translate([0,0,ZTOP-FLOOR-INSERT[1]])cylinder(d=INSERT[0],h=INSERT[1]+1);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,LUG_H]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);}}
module usb_hole(){translate([BRD_P[0]+BRD_S[0]-.2,USB_Y-6.9,USB_Z-3.6])cube([L-BRD_P[0]-BRD_S[0]+1,13.8,7.2]);}   // from the board edge out: the plug overmold passes wall and lid lip
module sw_slot(){translate([L-WALL-1,SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-1.1,SW_P[2]+SW_S[2]/2-1.1])cube([WALL+2,SW_TRAVEL+2.2,2.2]);}
module spk_grille(){for(i=[-1:1])for(j=[-1:1])translate([SPK_C[0]+2.6*i,W-WALL-1,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.4,h=WALL+2);}
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();sw_holder();posts();strap_lugs();}usb_hole();sw_slot();spk_grille();ppg_window();
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module lid(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);translate([WALL+.25,WALL+.25,ZTOP-1.2])difference(){rr(L-2*WALL-.5,W-2*WALL-.5,1.2,R-WALL);
   translate([1.2,1.2,-1])rr(L-2*WALL-2.9,W-2*WALL-2.9,3,max(.5,R-WALL-1.2));}}
 translate([BRD_P[0]-.3,BRD_P[1]-.3,ZTOP-1.3])cube([BRD_S[0]+.6,BRD_S[1]+.6,1.31]);                        // no lip over the board
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);                                 // drum slot
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);
 usb_hole();                                                                                               // USB notch reaches the lid edge
 if(t=="dev")translate([DEV_WIN[0],DEV_WIN[1],ZTOP-2])rr(DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1],LID+4,1);   // open over the board
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.4,h=LID+4);translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();lid(t);}
module pair_overlaps(){
 intersection(){brd();union(){bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){bat();union(){chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){chg();union(){ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){ldo();union(){ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){ppg();union(){erm();acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){erm();union(){acc();amp();gps();spk();servo();keypcb();sw();}}
 intersection(){acc();union(){amp();gps();spk();servo();keypcb();sw();}}
 intersection(){amp();union(){gps();spk();servo();keypcb();sw();}}
 intersection(){gps();union(){spk();servo();keypcb();sw();}}
 intersection(){spk();union(){servo();keypcb();sw();}}
 intersection(){servo();union(){keypcb();sw();}}
 intersection(){keypcb();sw();}}
if(probe==1)pair_overlaps();
if(probe==2)intersection(){bodies();union(){case("dev");lid("closed");}}
if(probe==3)intersection(){drum_sweep();union(){bodies();case("closed");fpc();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([BRD_P[0]+BRD_S[0],USB_Y-6.5,USB_Z-3.25])cube([12,13,6.5]);case("closed");}   // USB-C plug + overmold
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();sw();case("closed");}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([BRD_P[0]+2.5,BRD_P[1]+2.5,BRD_P[2]+BRD_S[2]])cube([BRD_S[0]-5,BRD_S[1]-5,10]);lid("dev");}   // dev lid: board top open except a 2.5 mm border
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-.6,SW_P[2]+SW_S[2]/2-.6])cube([8,SW_TRAVEL+1.2,1.2]);case("closed");}   // switch lever reachable
if(probe==14)for(i=[-1:1])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}   // grille holes open in front of the speaker
if(part=="base")base();
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid(lid_type);
if(part=="drum")rotate([0,90,0])translate([-DX[0],0,0])drum(0);
if(part=="caps")keycaps();
module assembly(){color([.25,.28,.32])base();translate([0,0,explode])color([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();color([.85,.6,.2])fpc();
 color([.1,.35,.6])brd();color([.8,.7,.2])bat();color([.15,.5,.8])chg();color([.4,.4,.4])ldo();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();
 color([.5,.2,.6])acc();color([.1,.5,.2])amp();color([.8,.8,.75])gps();color([.2,.2,.2])spk();color([.2,.3,.8])servo();color([.1,.45,.25])keypcb();color([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}
