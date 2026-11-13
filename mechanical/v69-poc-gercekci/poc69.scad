// v69 PoC wrist case: v68 checked against real module sizes (sources in README).
// Main correction: the XIAO ESP32S3 Sense camera uses a board-to-board connector and extending it
// is not usable (Espressif), so a camera on the rotating drum cannot reach a XIAO. v69 uses an
// ESP32-S3 N16R8 CAM board (standard 24-pin DVP FPC socket) and an OV2640/OV3660 module with a
// native 75 mm FPC: the camera sits in the v68 drum and its own cable loops to the board.
// The board has no LiPo charger: a TP4056 module charges the cell from the board's USB 5 V and a
// small 3.3 V LDO feeds the board. Sizes: (src) vendor listing, (est) to be measured.
probe=0;part="none";tilt=0;explode=0;$fn=64;
L=66;W=48;H=26;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;
// ---- drum (as v68) ----
AX=[0,9,20];DR=6.5;DWALL=1.1;DX=[21.5,39.5];JR=1.5;JX=[39.5,42.2];
CAM=[8.5,8.5,5.5];                            // (est) OV2640/OV3660 head (8 x 8 lens holder)
FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];
FPC_W=13;                                     // (est) 24-pin 0.5 mm FPC width at the connector end
// ---- modules ----
BRD_P=[23,18.85,4];BRD_S=[40,27,6];              // (src 40 x 27) ESP32-S3 N16R8 CAM board on 2.4 mm standoffs; (est) 6 mm with both sides
USB_Y=32.5;USB_Z=7.5;                         // (est) USB-C on the +X short edge
BAT_P=[24,20,10.4];BAT_S=[32.5,20.5,6.2];     // (src) 602030 + protection board, on top of the board (foam)
CHG_P=[5.8,19.5,FLOOR];CHG_S=[17,26,4];       // (src class) TP4056 USB-C charger/protection module, 26 x 17
LDO_P=[7,20,6];LDO_S=[10,10,3];               // (est) 3.3 V LDO on a scrap of perfboard
PPG_P=[24,2.5,FLOOR];PPG_S=[14,14,3.0];PPG_WIN=[8,6];   // (src) 14 x 14 MAX30102 board, under the drum
ERM_C=[50,9];ERM_D=10;ERM_H=3;                // (src) 10 x 3 coin ERM on the floor under the keys
ACC_P=[2.5,26,10];ACC_S=[20.4,15.8,3];        // (src) GY-291
AMP_P=[24,21,16.8];AMP_S=[19.4,17.8,3];       // (src) Adafruit 3006
GPS_P=[44.5,25,18];GPS_S=[18,18,6];           // (src) Beitian BN-180, patch up
SPK_C=[13.5,34,19.6];SPK_D=20;SPK_H=4.5;        // (est) 20 mm 8 ohm speaker
SERVO_P=[4.5,4.9,7.5];SERVO_S=[16.5,8.2,16.5];// (src) AFRC D1602, shaft along +X at Y 9, Z 20 (est: 4 mm below its top)
KPCB_P=[43,3.5,16.5];KPCB_S=[16.5,12.5,1.6];KEYS=[[47,9.5],[56,9.5]];KCAP_D=7.6;KSW=[6,6,5];
POSTS=[[3.4,16.9],[62,16.5],[3.4,44.6]];POST_D=4.4;
STRAP_W=22.5;STRAP_T=2.5;LUG_H=4;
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
module spk(){translate(SPK_C)cylinder(d=SPK_D,h=SPK_H);}
module servo(){translate(SERVO_P)cube(SERVO_S);}
module horn(){axial(SERVO_P[0]+SERVO_S[0],DX[0],3.8);}
module keypcb(){translate(KPCB_P)cube(KPCB_S);for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
module caps(){for(k=KEYS)translate([k[0],k[1],KPCB_P[2]+KPCB_S[2]+KSW[2]])cylinder(d=KCAP_D,h=H+1-(KPCB_P[2]+KPCB_S[2]+KSW[2]));}
module bodies(){brd();bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();}
// camera FPC (fixed part): drops from the drum's bottom slot, runs back above the PPG board and up onto
// the board's socket at its front edge. The loop under the drum takes the +/-45 deg twist.
MC=(DX[0]+DX[1])/2;
module fpc(){translate([MC-FPC_W/2,AX[1]-.5,4.9])cube([FPC_W,1,AX[2]-DR-.5-4.9]);       // loop under the drum
 translate([MC-FPC_W/2,AX[1]-.5,4.9])cube([FPC_W,BRD_P[1]-AX[1]+.3,.3]);                 // run above the PPG board
 translate([MC-FPC_W/2,BRD_P[1]-.5,4.9])cube([FPC_W,.3,BRD_P[2]+BRD_S[2]-4.9+.2]);}      // up the board's front edge
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);       // window
 translate([MC-5.5,AX[1]-1,AX[2]-DR-1])cube([11,2,3]);}}                                     // FPC slot (bottom)
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])cylinder(r=JR+.15,h=5);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.2,FLOOR])cube([SERVO_S[0]+.5,SERVO_S[1]+2.4,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.1,.15,0])cube(SERVO_S+[.2,.3,10]);}}
module standoffs(){for(x=[BRD_P[0]+2.5,BRD_P[0]+BRD_S[0]-2.5])for(y=[BRD_P[1]+2.5,BRD_P[1]+BRD_S[1]-2.5])translate([x,y,FLOOR])cylinder(d=3,h=BRD_P[2]-FLOOR-.01);}   // board rests on them (contact by design)
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);cylinder(d=1.6,h=ZTOP);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,LUG_H]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);}}
module usb_hole(){translate([L-WALL-1,USB_Y-6.9,USB_Z-3.6])cube([WALL+2.5,13.8,7.2]);}   // fits the plug overmold: the socket sits 3 mm inside
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();standoffs();posts();strap_lugs();}usb_hole();ppg_window();
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module lid(){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);translate([WALL+.25,WALL+.25,ZTOP-1.2])difference(){rr(L-2*WALL-.5,W-2*WALL-.5,1.2,R-WALL);
   translate([1.2,1.2,-1])rr(L-2*WALL-2.9,W-2*WALL-2.9,3,max(.5,R-WALL-1.2));}}
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);
 for(i=[-2:2])for(j=[-2:2])if(i*i+j*j<=5)translate([SPK_C[0]+2.6*i,SPK_C[1]+2.6*j,ZTOP-2])cylinder(d=1.4,h=LID+4);
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.3,h=LID+4);translate([0,0,LID+2-.9])cylinder(d1=2.3,d2=4.1,h=.91);}}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(){base();lid();}
module pair_overlaps(){
 intersection(){brd();union(){bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){bat();union(){chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){chg();union(){ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){ldo();union(){ppg();erm();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){ppg();union(){erm();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){erm();union(){acc();amp();gps();spk();servo();keypcb();}}
 intersection(){acc();union(){amp();gps();spk();servo();keypcb();}}
 intersection(){amp();union(){gps();spk();servo();keypcb();}}
 intersection(){gps();union(){spk();servo();keypcb();}}
 intersection(){spk();union(){servo();keypcb();}}
 intersection(){servo();keypcb();}}
if(probe==1)pair_overlaps();
if(probe==2)intersection(){bodies();case();}
if(probe==3)intersection(){drum_sweep();union(){bodies();case();fpc();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case();}
if(probe==6)intersection(){caps();union(){case();bodies();}}
if(probe==7)intersection(){translate([BRD_P[0]+BRD_S[0],USB_Y-4.25,USB_Z-1.75])cube([20,8.5,3.5]);case();}     // USB-C plug path (+X)
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case();}
if(probe==9)intersection(){horn();union(){bodies();case();}}
if(probe==10)intersection(){fpc();union(){bat();chg();ldo();ppg();erm();acc();amp();gps();spk();servo();keypcb();case();}}   // camera cable route
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case();}}
if(probe==12)intersection(){translate([BRD_P[0]+BRD_S[0],USB_Y-6.5,USB_Z-3.25])cube([12,13,6.5]);union(){case();}}   // USB-C overmold (6.5 x 13) clears lug
if(part=="base")base();
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid();
if(part=="drum")rotate([0,90,0])translate([-DX[0],0,0])drum(0);
if(part=="caps")keycaps();
module assembly(){color([.25,.28,.32])base();translate([0,0,explode])color([.30,.34,.38,.85])lid();translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();color([.85,.6,.2])fpc();
 color([.1,.35,.6])brd();color([.8,.7,.2])bat();color([.15,.5,.8])chg();color([.4,.4,.4])ldo();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();
 color([.5,.2,.6])acc();color([.1,.5,.2])amp();color([.8,.8,.75])gps();color([.2,.2,.2])spk();color([.2,.3,.8])servo();color([.1,.45,.25])keypcb();}
if(part=="assembly")assembly();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}
