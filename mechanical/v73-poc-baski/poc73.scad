// v73 PoC case, PRINT-READY version of v72 (v72 itself is unchanged). Same parts, same layout, same checks.
// Changes for printing (found by checking v72's print orientation):
// - The servo hood is a separate 1.7 mm tile glued on the lid: v72's one-piece lid, printed top-down,
//   stood on the hood only and its whole plate floated 1.7 mm above the bed.
// - The drum prints standing on its flat horn end (v72 stood on its 3 mm journal pin); a 5 mm hole in
//   that end clears the SG90 horn screw head.
// - The back board ledge gets a 45 deg chamfer underneath (no flat overhang).
// - Lid screws: M2 x 8 pan-head (in stock) self-tap into 1.7 mm pilots in the posts; heat-set inserts
//   (not in stock) are still possible with FASTEN="insert".
// ---- v72 header ----
// v72 PoC case for parts IN STOCK in Turkey on 2026-11-06 (from v71; v71 itself is unchanged).
// Main board: ESP32-CAM (ESP32, not S3) on its ESP32-CAM-MB USB-C programmer, sold as one set with a
// 75 mm OV2640 camera (Trendyol). The ESP32-S3 CAM boards are out of stock in Turkey, and no 75 mm
// camera is in stock on its own.
// - The ESP32-CAM's camera socket is on its SHORT end. Lying across the case (as v71) the cable path from
//   the drum to the socket is ~73 mm + rolling loop: too long for 75 mm. So the board stands lengthwise,
//   socket end facing the drum: path ~54 mm. Case 70 x 63 x 28 (v71: 70 x 48 x 28).
// - ESP32-CAM-MB stays plugged under the ESP32-CAM: USB-C (power, flashing, serial) in the back wall.
// - The extra depth also takes the GY-NEO6MV2 GPS (module + 25 mm patch antenna) in the left bay.
// - No MT3608: SG90 and PAM8403 run from the cell; LR9102 makes 3.3 V on a small perfboard.
// - ADS1115 reads the READ/STOP ladder and the cell voltage (the ESP32-CAM has no free ADC1 pin).
// - Coin vibration motor (10 x 3) on the floor, battery switch moved to the front of the right wall.
// Servo, drum, keys, hood, dev / closed lids: as v71. Sizes: (src) shop page or datasheet, (est) to measure.
// Checks: scripts/check_poc73.py.
probe=0;part="none";lid_type="dev";tilt=0;explode=0;$fn=64;
L=70;W=63;H=28;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;
// ---- drum (v71) ----
AX=[0,9,22];DR=6.5;DWALL=1.1;DX=[32.7,48.7];JR=1.5;JX=[48.7,51.4];
CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];FPC_W=13;
// ---- SG90 (v71) ----
SG_H=22.7;SG_TOWER=4.0;SG_W=12.2;SG_L=22.5;SG_SHAFT=6.1;
SERVO_P=[WALL+.3,AX[1]-SG_W/2,AX[2]-(SG_L-SG_SHAFT)];SERVO_S=[SG_H+SG_TOWER,SG_W,SG_L];
HORN_R=6.0;HOOD_ROOF=1.2;HOOD=[0,17.4,AX[2]+max(SG_SHAFT,HORN_R)+.4+HOOD_ROOF];
// ---- board: ESP32-CAM on ESP32-CAM-MB, lengthwise, camera socket end at the front ----
BRD_P=[41,19.4,10.4];BRD_S=[27,40.5,16];      // (src) 27 x 40.5 footprint; (est) 16 mm stack: MB 1.6 + 8.5 header + CAM 1 + 3.2 module + parts
SOCK=[BRD_P[0]+BRD_S[0]/2,BRD_P[1],BRD_P[2]+BRD_S[2]-.9];   // (est) camera FPC socket: centre x, front edge y, entry z
USB_X=BRD_P[0]+BRD_S[0]/2;USB_Z=BRD_P[2]+2.6; // (est) MB USB-C at the back end, centred
RAIL_F=[19.6,20.8];LEDGE_Y=58.7;LEDGE_Z=8.4;  // front rail under the socket end; back ledge on the wall
BAT_P=[42,22,1.8];BAT_S=[25,35,5];            // (src) Direnc.net 16406 400 mAh, 5 x 25 x 35, under the board
// ---- left bay ----
CHG_P=[6,23,FLOOR];CHG_S=[17,28,4];           // (src class) TP4056 USB-C module
ADS_P=[6,23,6.0];ADS_S=[17,28,3];             // (est) ADS1115 module 28 x 17
ACC_P=[24,22,FLOOR];ACC_S=[16.4,21.2,3];      // (src class) GY-521 MPU6050
AMP_P=[23.4,22,5.0];AMP_S=[18.5,21.1,3];      // (src) PAM8403, 1.85 x 2.11 cm
PERF_P=[24,44,FLOOR];PERF_S=[16,13,5];        // (est) perfboard: LR9102, ERM MOSFET, Schottky, key ladder, RC audio filter
GPSM_P=[2.5,31,11.5];GPSM_S=[35,25,5];        // (est) GY-NEO6MV2 module 25 x 35
GPSA_P=[14,31.5,17.1];GPSA_S=[25,25,8];       // (est) its 25 mm ceramic patch, facing up under the closed lid
SPK_P=[6,W-WALL-4,2];SPK_S=[20,4,14];         // (src) 14 x 20 mm 1 W 8 ohm speaker on the back wall
SPK_C=[SPK_P[0]+SPK_S[0]/2,W-WALL,SPK_P[2]+SPK_S[2]/2];
// ---- front strip (v71) ----
PPG_P=[34,2.5,FLOOR];PPG_S=[14,14,3.0];PPG_WIN=[8,6];
ERM_C=[57.5,8.5];ERM_D=10;ERM_H=3;            // (src) Robotistan 10 x 3 mm coin, 13500 rpm at 3 V
KPCB_P=[51.8,3.5,18.5];KPCB_S=[15.5,10,1.6];KEYS=[[55,9.5],[64,9.5]];KCAP_D=7.6;KSW=[6,6,5];
SW_P=[64.4,4.5,3.0];SW_S=[3.8,8.6,3.5];SW_TRAVEL=2;   // (src class) slide switch, lever through the right wall
FPC_Z=9.0;                                    // the cable runs back under the drum at this height (rolling loop above it)
FPC_Y=18.6;                                   // rises in the gap between drum and board
POSTS=[[2.8,19.8],[66.3,16.2],[2.8,W-2.8],[37.5,W-2.8]];POST_D=5.2;
INSERT=[3.2,4.2];FASTEN="screw";PILOT=[1.7,7.0];   // M2 self-tap pilot: diameter, depth
STRAP_W=22.5;STRAP_T=2.5;LUG_H=4;
DEV_WIN=[BRD_P[0]+1.3,BRD_P[1]+1.4,BRD_P[0]+BRD_S[0]-1.3,BRD_P[1]+BRD_S[1]-1.4];
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
module box(p,s){translate(p)cube(s);}
module brd(){box(BRD_P,BRD_S);}
module bat(){box(BAT_P,BAT_S);}
module chg(){box(CHG_P,CHG_S);}
module ads(){box(ADS_P,ADS_S);}
module acc(){box(ACC_P,ACC_S);}
module amp(){box(AMP_P,AMP_S);}
module perf(){box(PERF_P,PERF_S);}
module gpsm(){box(GPSM_P,GPSM_S);}
module gpsa(){box(GPSA_P,GPSA_S);}
module spk(){box(SPK_P,SPK_S);}
module ppg(){box(PPG_P,PPG_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D,h=ERM_H);}
module servo(){box(SERVO_P,SERVO_S);axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);}
module sw(){box(SW_P,SW_S);}
module horn(){difference(){axial(SERVO_P[0]+SERVO_S[0]+.3,DX[0],HORN_R);axial(SERVO_P[0]+SERVO_S[0],SERVO_P[0]+SERVO_S[0]+3.35,2.45);}}
module keypcb(){box(KPCB_P,KPCB_S);for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
module caps(){for(k=KEYS)translate([k[0],k[1],KPCB_P[2]+KPCB_S[2]+KSW[2]])cylinder(d=KCAP_D,h=H+1-(KPCB_P[2]+KPCB_S[2]+KSW[2]));}
module bodies(){brd();bat();chg();ads();acc();amp();perf();gpsm();gpsa();spk();ppg();erm();servo();keypcb();sw();}
module pairs(){for(i=[0:$children-2])intersection(){children(i);union(){for(j=[i+1:$children-1])children(j);}}}
MC=(DX[0]+DX[1])/2;
// camera FPC: leaves the drum's bottom slot, drops to FPC_Z (the slack rolls here as the drum turns),
// runs back to FPC_Y, then rises in the drum-to-board gap and steps sideways (two 45 deg creases)
// to the socket on the board's front end. Modelled as the envelope it can occupy.
module fpc(){translate([MC-FPC_W/2,AX[1]-.5,FPC_Z])cube([FPC_W,1,AX[2]-DR-.5-FPC_Z]);
 translate([MC-FPC_W/2,AX[1]-.5,FPC_Z])cube([FPC_W,FPC_Y+.3-(AX[1]-.5),.3]);
 translate([MC-FPC_W/2,FPC_Y,FPC_Z])cube([SOCK[0]+FPC_W/2-(MC-FPC_W/2),.3,SOCK[2]+.3-FPC_Z]);
 translate([SOCK[0]-FPC_W/2,FPC_Y,SOCK[2]-.3])cube([FPC_W,BRD_P[1]-FPC_Y,.6]);}
FPC_LEN=(AX[2]+DR-DWALL-CAM[2]+.6-(AX[2]-DR))      // inside the drum, camera to bottom slot
 +(AX[2]-DR-FPC_Z)+(FPC_Y-AX[1])                     // drop + run back
 +sqrt(pow(SOCK[2]-FPC_Z,2)+pow(SOCK[0]-MC,2))       // rise with the sideways step
 +(BRD_P[1]-FPC_Y)+4;                                // into the socket (4 mm contact length)
FPC_LOOP=DR*PI/4*2;                                  // rolling slack for +/-45 deg (arc at the drum surface, both ways)
echo(FPC_LEN=FPC_LEN,FPC_LOOP=FPC_LOOP);
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([MC-(FPC_W+.6)/2,AX[1]-1,AX[2]-DR-1])cube([FPC_W+.6,2,3]);
 axial(DX[0]-1,DX[0]+1.01,2.5);}}                                      // horn screw head clearance
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
// teardrop: circle + 45 deg peak toward +y (2D), so horizontal holes print without support
module teardrop2d(r){union(){circle(r=r);rotate(45)square(r);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+.15);
 translate([-1,3-(JR+.15),AX[2]-FLOOR])cube([5,2*(JR+.15),10]);}}   // U-slot: drum + servo drop in from above together
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.2,FLOOR])cube([SERVO_S[0]+.5,SERVO_S[1]+2.4,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.1,.15,0])cube(SERVO_S+[.2,.3,10]);}}
module rails(){translate([BRD_P[0]+1,RAIL_F[0],FLOOR])cube([BRD_S[0]-2,RAIL_F[1]-RAIL_F[0],BRD_P[2]-FLOOR-.01]);
 translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,BRD_P[2]-LEDGE_Z-.01]);
 hull(){translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,.01]);                     // 45 deg chamfer under the ledge
  translate([BRD_P[0]+1,W-WALL-.01,LEDGE_Z-(W-WALL-LEDGE_Y)])cube([BRD_S[0]-2,.51,.01]);}}
module sw_holder(){difference(){translate([SW_P[0]-1.2,SW_P[1]-1.2,FLOOR])cube([L-WALL-SW_P[0]+1.2,SW_S[1]+2.4,SW_P[2]-FLOOR+SW_S[2]]);translate(SW_P-[0,.1,0])cube(SW_S+[2,.2,5]);}}
HOLE=FASTEN=="insert"?INSERT:PILOT;
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);translate([0,0,ZTOP-FLOOR-HOLE[1]])cylinder(d=HOLE[0],h=HOLE[1]+1);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,LUG_H]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);}}
module usb_hole(){translate([USB_X-6.9,BRD_P[1]+BRD_S[1]-.2,USB_Z-3.6])cube([13.8,W-(BRD_P[1]+BRD_S[1])+1,7.2]);}   // MB USB-C through the back wall
module sw_slot(){translate([L-WALL-1,SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-1.1,SW_P[2]+SW_S[2]/2-1.1])cube([WALL+2,SW_TRAVEL+2.2,2.2]);}
module spk_grille(){for(i=[-2:2])for(j=[-1:1])translate([SPK_C[0]+2.6*i,W-WALL-1,SPK_C[2]+2.6*j])rotate([-90,0,0])linear_extrude(WALL+2)mirror([0,1])teardrop2d(.7);}   // peak up
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();sw_holder();posts();strap_lugs();}usb_hole();sw_slot();spk_grille();ppg_window();
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module hood_outer(){intersection(){translate([0,0,ZTOP])rr(L,W,HOOD[2]-ZTOP,R);translate([0,0,ZTOP])cube([DX[0]-.6,HOOD[1],HOOD[2]-ZTOP]);}}
module hood_inner(){translate([WALL+.1,WALL+.1,ZTOP-2])cube([DX[0]-WALL-.1+.01,HOOD[1]-1.0-WALL-.1,HOOD[2]-HOOD_ROOF-(ZTOP-2)]);}
module hood_tile(){difference(){intersection(){translate([0,0,H])rr(L,W,HOOD[2]-H,R);translate([0,0,H])cube([DX[0]-.6,HOOD[1],HOOD[2]-H]);}hood_inner();}}   // glued on the lid
module journal_finger(){translate([JX[0]+.7,AX[1]-1.4,AX[2]+JR+.3])cube([1.4,2.8,ZTOP-(AX[2]+JR+.3)+.01]);}   // under the lid: keeps the journal in its U-slot
module lid(t=lid_type){union(){lid_plate(t);hood_tile();}}
module lid_plate(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);journal_finger();translate([WALL+.25,WALL+.25,ZTOP-1.2])difference(){rr(L-2*WALL-.5,W-2*WALL-.5,1.2,R-WALL);
   translate([1.2,1.2,-1])rr(L-2*WALL-2.9,W-2*WALL-2.9,3,max(.5,R-WALL-1.2));}}
 hood_inner();
 translate([BRD_P[0]-.3,BRD_P[1]-.3,ZTOP-1.3])cube([BRD_S[0]+.6,BRD_S[1]+.6,1.31]);                        // no lip over the board
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);                                 // drum slot
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);
 if(t=="dev")translate([DEV_WIN[0],DEV_WIN[1],ZTOP-2])rr(DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1],LID+4,1);
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.4,h=LID+4);if(FASTEN=="insert")translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}   // pan heads sit on top
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();lid(t);}
if(probe==1)pairs(){brd();bat();chg();ads();acc();amp();perf();gpsm();gpsa();spk();ppg();erm();servo();keypcb();sw();}
if(probe==2)intersection(){bodies();union(){case("dev");lid("closed");}}
if(probe==3)intersection(){drum_sweep();union(){bodies();case("closed");fpc();horn();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([USB_X-6.5,BRD_P[1]+BRD_S[1],USB_Z-3.25])cube([13,12,6.5]);case("closed");}   // USB-C plug + overmold to the MB
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ads();acc();amp();perf();gpsm();gpsa();spk();ppg();erm();servo();keypcb();sw();case("closed");horn();}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([BRD_P[0]+2.5,BRD_P[1]+2.5,BRD_P[2]+BRD_S[2]])cube([BRD_S[0]-5,BRD_S[1]-5,10]);lid("dev");}
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-SW_TRAVEL/2-.6,SW_P[2]+SW_S[2]/2-.6])cube([8,SW_TRAVEL+1.2,1.2]);case("closed");}
if(probe==14)for(i=[-2:2])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}
if(probe==15)intersection(){gpsa();union(){brd();translate([0,0,GPSA_P[2]+GPSA_S[2]])cube([L,W,H]);}}   // nothing but the lid above the GPS patch
if(probe==17)intersection(){journal_finger();union(){drum_sweep();bodies();base();}}   // finger clear of journal, slot walls, keys
if(probe==16)intersection(){translate(BAT_P-[0,0,.1])cube(BAT_S+[0,0,.2]);case("closed");}
if(part=="base")base();
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid_plate(lid_type);              // top face on the bed
if(part=="hood")translate([0,0,HOOD[2]])rotate([180,0,0])hood_tile();                 // roof on the bed
if(part=="drum")translate([AX[2],-AX[1],0])rotate([0,-90,0])translate([-DX[0],0,0])drum(0);   // flat horn end on the bed
if(part=="caps")translate([0,0,-(KPCB_P[2]+KPCB_S[2]+KSW[2])])keycaps();
module assembly(){color([.25,.28,.32])base();translate([0,0,explode])color([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();color([.85,.6,.2])fpc();
 color([.1,.35,.6])brd();color([.8,.7,.2])bat();color([.15,.5,.8])chg();color([.5,.5,.1])ads();color([.5,.2,.6])acc();color([.1,.5,.2])amp();
 color([.6,.5,.3])perf();color([.2,.5,.2])gpsm();color([.8,.8,.75])gpsa();color([.2,.2,.2])spk();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();
 color([.2,.3,.8])servo();color([.1,.45,.25])keypcb();color([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}
