// v68 PoC wrist case: off-the-shelf modules (hardware/v10/research/v68-poc/README.md) in a two-part
// FDM-printed case (PETG). Camera drum on a micro servo, same idea as the final design: the drum
// turns +/-45 deg about X and its window looks up out of the lid.
// ALL MODULE SIZES BELOW ARE ESTIMATES until measured with calipers; change them here and rerun
// scripts/check_poc68.py (interference, camera view, USB/sensor/button access, wall thickness).
probe=0;part="none";tilt=0;explode=0;$fn=64;
// ---- case ----
L=62;W=46;H=26;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;                 // outer size; PETG walls
ZTOP=H-LID;                                                   // underside of the lid
// ---- modules: [x,y,z] position of the min corner, [dx,dy,dz] size (estimates) ----
BAT_P=[2.5,20.5,2.0];BAT_S=[30,20,6];                         // 602030 LiPo 400 mAh + PCM, on 0.4 mm foam
PPG_P=[36,24,FLOOR];PPG_S=[15.5,12.7,3.0];PPG_WIN=[8,6];      // MAX30102 module, sensor facing the floor window
ERM_C=[50,9];ERM_D=10;ERM_H=3;                                // coin ERM bonded to the floor
XIAO_P=[2.2,21.5,8.5];XIAO_S=[21,17.8,10];USB_ZOFF=6.5;       // XIAO ESP32S3 Sense stack, USB-C on the -X edge
ACC_P=[2.5,22,19];ACC_S=[20.5,15.5,3];                        // ADXL345 (GY-291) on top of the XIAO
AMP_P=[41,24.5,8.5];AMP_S=[19,17.8,3];                        // MAX98357A module
GPS_P=[41.5,25,12.5];GPS_S=[18,18,7];                         // ATGM336H + 18 mm ceramic patch, patch up
SPK_C=[34,32,19.6];SPK_D=20;SPK_H=4.5;                        // 20 mm 8 ohm speaker under the lid grille
SERVO_P=[3.5,5,8];SERVO_S=[17,8,16];                          // micro servo lying on its side, shaft along +X
// ---- drum (axis along X) ----
AX=[0,9,20];DR=6.5;DWALL=1.1;DX=[21.5,39.5];JR=1.5;JX=[39.5,42.2];   // drum, journal into the bearing boss
CAM=[8.5,8.5,5.5];                                            // OV camera module on the FPC extension
FOV=20;                                                       // half view angle across the tilt plane
VIEW=[[-45,FOV],[45,FOV],[0,FOV]];
// ---- keys (6 x 6 tactile on a small perfboard under the lid, caps through the lid) ----
KPCB_P=[43,3.5,16.5];KPCB_S=[16.5,12.5,1.6];KEYS=[[47,9.5],[56,9.5]];KCAP_D=7.6;KSW=[6,6,5];
// ---- lid posts (M2 self-tapping, screws from the top) and strap ----
POSTS=[[4.5,43],[16,18],[58,20.5]];POST_D=4.4;
STRAP_W=22.5;STRAP_T=2.5;
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
// ---- module bodies ----
module bat(){translate(BAT_P)cube(BAT_S);}
module ppg(){translate(PPG_P)cube(PPG_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D,h=ERM_H);}
module xiao(){translate(XIAO_P)cube(XIAO_S);}
module acc(){translate(ACC_P)cube(ACC_S);}
module amp(){translate(AMP_P)cube(AMP_S);}
module gps(){translate(GPS_P)cube(GPS_S);}
module spk(){translate(SPK_C)cylinder(d=SPK_D,h=SPK_H);}
module servo(){translate(SERVO_P)cube(SERVO_S);}
module horn(){axial(SERVO_P[0]+SERVO_S[0],DX[0],4);}           // horn/coupler disc (sweep-safe)
module keypcb(){translate(KPCB_P)cube(KPCB_S);for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
module caps(){for(k=KEYS)translate([k[0],k[1],KPCB_P[2]+KPCB_S[2]+KSW[2]])cylinder(d=KCAP_D,h=H+1-(KPCB_P[2]+KPCB_S[2]+KSW[2]));}
module bodies(){bat();ppg();erm();xiao();acc();amp();gps();spk();servo();keypcb();}
// ---- drum, camera, view ----
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([(DX[0]+DX[1])/2-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);   // window opening
 translate([(DX[0]+DX[1])/2-1.5,AX[1]-1.5,AX[2]-DR-1])cube([3,3,3]);}}                                   // FPC exit (bottom)
module camera(a=tilt){about_axis(a)translate([(DX[0]+DX[1])/2-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])cylinder(r=JR+.15,h=5);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.2,FLOOR])cube([SERVO_S[0]+.5,SERVO_S[1]+2.4,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.1,.15,0])cube(SERVO_S+[.2,.3,10]);}}
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);cylinder(d=1.6,h=ZTOP);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,6]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,8]);}}
module usb_hole(){translate([-1,XIAO_P[1]+XIAO_S[1]/2-5,XIAO_P[2]+USB_ZOFF-2.5])cube([WALL+2.5,10,5]);}
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();posts();strap_lugs();}usb_hole();ppg_window();
 // front wall dips to the drum axis height in front of the drum so the tilted view clears it
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module lid(){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);translate([WALL+.25,WALL+.25,ZTOP-1.2])difference(){rr(L-2*WALL-.5,W-2*WALL-.5,1.2,R-WALL);
   translate([1.2,1.2,-1])rr(L-2*WALL-2.9,W-2*WALL-2.9,3,max(.5,R-WALL-1.2));}}                            // locating lip
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);                                  // drum slot (open front, wide at the back for the +45 view)
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);                                     // key holes
 for(i=[-2:2])for(j=[-2:2])if(i*i+j*j<=5)translate([SPK_C[0]+2.6*i,SPK_C[1]+2.6*j,ZTOP-2])cylinder(d=1.4,h=LID+4);   // grille
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.3,h=LID+4);translate([0,0,LID+2-.9])cylinder(d1=2.3,d2=4.1,h=.91);}   // countersunk M2
 // tactile marks (READ dot, STOP bars) are on the caps: the lid prints top face down, so its top stays flat
 }}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(){base();lid();}
// ---- probes (volumes must be 0 except where noted) ----
module pair_overlaps(){
 intersection(){bat();union(){ppg();erm();xiao();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){ppg();union(){erm();xiao();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){erm();union(){xiao();acc();amp();gps();spk();servo();keypcb();}}
 intersection(){xiao();union(){acc();amp();gps();spk();servo();keypcb();}}
 intersection(){acc();union(){amp();gps();spk();servo();keypcb();}}
 intersection(){amp();union(){gps();spk();servo();keypcb();}}
 intersection(){gps();union(){spk();servo();keypcb();}}
 intersection(){spk();union(){servo();keypcb();}}
 intersection(){servo();keypcb();}}
if(probe==1)pair_overlaps();                                                       // modules vs each other
if(probe==2)intersection(){bodies();case();}                                      // modules vs case
if(probe==3)intersection(){drum_sweep();union(){bodies();case();}}                // drum -45..+45 vs everything
if(probe==4)intersection(){camera(0);drum(0);}                                    // camera inside the drum
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case();}   // view vs case
if(probe==6)intersection(){caps();union(){case();bodies();}}                      // key caps pass through the lid
if(probe==7)intersection(){translate([-15,XIAO_P[1]+XIAO_S[1]/2-4.25,XIAO_P[2]+USB_ZOFF-1.75])cube([15+XIAO_P[0],8.5,3.5]);case();}   // USB-C plug path
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case();}            // skin -> PPG sensor path
if(probe==9)intersection(){horn();union(){bodies();case();}}                      // horn turns freely
if(probe==10)intersection(){camera(0);drum(0);}                                   // (repeat of 4 for the camera at 0)
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case();}}   // camera at the ends
// ---- printable parts and display ----
if(part=="base")base();
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid();                          // printed top face down
if(part=="drum")rotate([0,90,0])translate([-DX[0],0,0])drum(0);
if(part=="caps")keycaps();
module assembly(){color([.25,.28,.32])base();translate([0,0,explode])color([.30,.34,.38,.85])lid();translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();
 color([.8,.7,.2])bat();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();color([.15,.15,.15])xiao();color([.5,.2,.6])acc();color([.1,.5,.2])amp();
 color([.8,.8,.75])gps();color([.2,.2,.2])spk();color([.2,.3,.8])servo();color([.1,.45,.25])keypcb();}
if(part=="assembly")assembly();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}
