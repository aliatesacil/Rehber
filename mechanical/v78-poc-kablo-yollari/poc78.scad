// v78 PoC case: v77 with the WIRE ROUTES fixed (v77 itself is unchanged; printed parts are the same as v77).
// A connectivity check of the wire channels (new in check_poc78.py) found:
// - Servo cable: its channel (WSV, WSV2) ended in front of the shelf and joined no other channel. There is no way over
//   the shelf (ADS1115 and PAM8403 fill it up to 0.5 mm under the GPS deck) nor under it (TP4056 / MPU6050 0.3 mm
//   apart). New WSV3: a corridor along the front of the shelf, above the MPU6050, to the bay <-> under-board channel.
// - Speaker cable: the only way from the speaker (behind the ADS1115) to the PAM8403 passed the middle GPS-deck leg
//   with 0.8 mm to spare. The 2 x 6 connector lies 0.7 mm further right; new channel WSP2 (1.4 mm) beside the leg.
// - The under-MB channel (WU) was 0.6 mm from the bay channel (WL) in the model; it now reaches it.
// - Key-switch joints were 1.65 mm from their down channel (WD); new channel WK under the key plate.
// ---- v77 header ----
// v77 PoC case: v76 with the problems a review found against the REAL parts fixed (v76 itself is unchanged).
// - PPG: the Alkatronik MAX30102 is 20.6 x 15.5 mm (shop photo), not 14 x 14. The servo cradle now ends where the SG90
//   body ends (its gear tower is near the shaft, not at the bottom), the front wall is 1.2 mm thick behind the sensor,
//   and the front wire channel runs behind it: the sensor fits with 0.35 mm around it.
// - Camera cable: the FPC socket is ~21 mm in from the board's front (microSD) edge, not at the edge, and the "75 mm"
//   of the set includes the ~11 mm camera module (photo), so ~64 mm of cable. Routed under the drum it was ~10 mm
//   short. Now the cable leaves the drum through a slot in its BACK wall at the camera's base, sags once between drum
//   and board (the rolling slack for +/-45 deg) and lies flat on the board, with two 45 deg folds for the 13.3 mm
//   sideways step to the socket. Modelled as such (no more flat sheet bent in its own plane).
// - Servo cable: the SG90 cable leaves the end face opposite the shaft, the face that sits on the cradle floor. The
//   cradle has a cable trough under that end and an open slot up its back wall (the plug drops in from above).
// - Keys: 6 x 6 tact legs (6.5 x 4.5 mm) do not land on 2.54 mm perfboard at 9 mm key pitch. The key board is now a
//   PRINTED KEY PLATE with leg holes at the real leg pitch; wires solder straight to the legs. Caps have a flange
//   under the lid, so they cannot fall out when the device is turned over.
// - Battery switch: Robotistan gives IC206 as 10.5 x 5.7 x 10 mm; the pocket was 9.3 x 4.5. It now stands on end on a
//   pedestal beside the vibration motor, between a front and a back stop; the lever slides up/down in a vertical wall slot.
// ---- v76 header ----
// v76 PoC case, FINAL CHECK version of v75 (v75 itself is unchanged). Found by a 0.3 mm print-tolerance scan
// (every part grown 0.3 mm sideways against the printed parts; G variable, probe 50):
// - board stack 0.2 mm from the right wall -> board 0.5 mm to the left (0.7 mm)
// - servo pocket 0.10 / 0.15 mm per side -> 0.35 mm (SG90 bodies vary)
// - drum journal in its U-slot 0.15 mm radial -> 0.25 mm (printed holes shrink)
// - battery-switch pocket 0.1 mm per side -> 0.35 mm
// - key board 0.1 mm from the back-right screw post and the drum boss -> board 0.3 mm forward, 0.4 mm right and 0.3 mm narrower (15.2 mm); the back-right tab became a
//   second post (the switch below still drops in), motor/switch wire channel moved 1 mm left
// - pillars, deck legs and wall ledges 0.1 mm from modules -> pillars and legs d 2.4 -> 2.0, ledges 1.5 -> 1.2 mm
// - lid lip 0.25 -> 0.35 mm per side
// - servo corner on the case's rounded inner corner -> servo 0.6 mm right (horn 3.0 mm, shaft clear of the drum)
// - TP4056 / ADS1115 0.27 mm from the front-left screw post -> 0.2 mm back
// ---- v75 header ----
// v75 PoC case WITH GPS, from v74 (v74 itself is unchanged). Parts are being bought: v75 is the build version.
// GPS pin: the board's white LED (GPIO4) is inside the case and cannot light the camera's view, so GPIO4 now
// drives the servo and GPIO13 receives the GY-NEO6MV2 (firmware/poc/EspCamBoard.h, compile-time checked).
// GPS place: a third level. A printed GPS DECK on three legs (standing on the shelf) and a left-wall ledge
// carries the GY-NEO6MV2 with its 25 x 25 mm patch antenna on top, facing the lid. For that the case is 5 mm
// taller (H 28 -> 33); drum, servo, key board and camera-cable loop move up with it, so the camera view,
// the drum's protrusion above the lid and the key caps stay as in v74.
// The 2 x 6 harness connector lies flat on the shelf now (it stood 11 mm tall), under the deck.
// Everything else, and every v74 check (fit, wire channels, assembly order, service removal, supports),
// is kept and extended to the deck and the GPS.
// ---- v74 header ----
// v74 PoC case: v73 made EASY TO ASSEMBLE and usable as the SOFTWARE DEVELOPMENT box (v73 is unchanged).
// Problems found in v73 (by checking how each part gets in and where its wires go):
// - Left bay: TP4056 / ADS1115 and MPU6050 / PAM8403 were stacked 0.4 mm apart with nothing holding the
//   upper module, no room for header pins or solder joints, and the GPS + patch antenna floated on top.
// - The key board (READ / STOP) had nothing to sit on.
// - The GPS had no pin: the ESP32-CAM's six free pins (2, 4, 12, 13, 14, 15) are all used
//   (firmware/poc/EspCamBoard.h), and UART0 is the USB serial. v74 has no GPS; location comes from the phone.
// - Wires had no planned path; the ESP32-CAM's GPIO row could face either side, and the right side has
//   no room (screw post 0.6 mm from the board, 0.2 mm board-to-wall).
// v74 changes:
// - Left bay in two layers: TP4056, MPU6050 and perfboard on the floor; a printed SHELF on a wall ledge and
//   four pillars carries ADS1115, PAM8403 and the 2 x 6 harness connector. Every module envelope includes
//   room for its solder joints and wires.
// - Key board on a front-wall ledge, a right-wall ledge and a post.
// - Board wiring: wires are soldered to the ESP32-CAM-MB's header joints on its UNDERSIDE (both pin rows
//   are there), run under the board above the cell, and meet the bay at one 2 x 6 connector. The
//   ESP32-CAM itself still unplugs from the MB with no soldering.
// - Wire channels are modelled and checked (bay <-> under-board <-> front strip <-> keys / switch / motor).
// - Development lid: one large window over the board and the whole bay (modules, connector, wires reachable
//   with the lid on); keys, drum and servo hood stay covered as in use.
// - Assembly order is checked: each part drops straight in from above onto the parts before it, and the
//   board, top-shelf modules, connector and key board come out without removing anything else.
// Sizes: (src) shop page or datasheet, (est) to measure. Checks: scripts/check_poc74.py, scripts/print_check_poc74.py.
G=0;probe=0;step=0;   // G: grow every module sideways by G mm (tolerance scan, probe 50)
part="none";lid_type="dev";tilt=0;explode=0;$fn=64;
L=70;W=63;H=33;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;
// ---- drum (v71) ----
AX=[0,9,H+.5-6.5];JCLR=.25;   // journal clearance in the U-slot (v76: 0.15 -> 0.25)
   // drum top 0.5 mm above the lid, as before
DR=6.5;DWALL=1.1;DX=[32.7,48.7];JR=1.5;JX=[48.7,51.4];
CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];FPC_W=13;
// ---- SG90 (v71) ----
SG_H=22.7;SG_TOWER=4.0;SG_W=12.2;SG_L=22.5;SG_SHAFT=6.1;
SERVO_P=[WALL+.9,AX[1]-SG_W/2,AX[2]-(SG_L-SG_SHAFT)];SERVO_S=[SG_H+SG_TOWER,SG_W,SG_L];
HORN_R=6.0;HOOD_ROOF=1.2;HOOD=[0,17.4,AX[2]+max(SG_SHAFT,HORN_R)+.4+HOOD_ROOF];
// ---- board: ESP32-CAM on ESP32-CAM-MB, lengthwise, camera socket end at the front (v72) ----
BRD_P=[40.5,19.4,10.4];   // v76: 0.7 mm from the right wall
BRD_S=[27,40.5,16];      // (src) 27 x 40.5 footprint; (est) 16 mm stack
BTOP=BRD_P[2]+BRD_S[2];SOCK_IN=21;   // v77: (est, set photo) FPC socket opening ~21 mm in from the front edge (microSD end; USB-C end at the back)
SOCK=[BRD_P[0]+BRD_S[0]/2,BRD_P[1]+SOCK_IN,BTOP-.9];
USB_X=BRD_P[0]+BRD_S[0]/2;USB_Z=BRD_P[2]+2.6;
RAIL_F=[19.6,20.8];LEDGE_Y=58.7;LEDGE_Z=8.4;
MBJ_H=1.5;                                    // (est) MB female-header solder joints under the MB, both long edges
BAT_P=[42,22,1.8];BAT_S=[25,35,5];            // (src) 400 mAh 5 x 25 x 35, under the board
// ---- left bay, layer 1 on the floor: module + solder joints + wires, up to Z1 ----
Z1=8.5;SH_Z=9.0;SH_T=1.2;Z2=SH_Z+SH_T;Z2TOP=15.5;   // layer-1 top, shelf underside, shelf thickness, layer-2 base / top
CHG_P=[3.4,22.8,FLOOR];CHG_S=[17,28,Z1-FLOOR];    // (src class) TP4056 USB-C 17 x 28; clear of the front-left screw post
ACC_P=[23.0,17.4,FLOOR];ACC_S=[16.4,21.2,Z1-FLOOR];   // (src class) GY-521 16.4 x 21.2
PERF_P=[23.0,41.2,FLOOR];PERF_S=[16,13,Z1-FLOOR];     // (est) perfboard: TPS7333, BC337, diodes, ladder, divider, RC filter
// ---- layer 2 on the shelf ----
ADS_P=[3.4,22.8,Z2];ADS_S=[17,28,Z2TOP-Z2];       // (est) ADS1115 28 x 17
AMP_P=[21.0,19.3,Z2];  // behind the servo-cable corridor WSV3 (y 16.8-19.1)
AMP_S=[18.5,21.1,Z2TOP-Z2];  // (src) PAM8403 18.5 x 21.1
CONN_P=[24.2,41.2,Z2];   // v78: 0.7 mm right, room for the speaker cable beside the GPS-deck leg
CONN_S=[11,15.2,5.1];       // 2 x 6 pin-header pair lying flat (male on the board harness, female on the bay harness)
SHELF=[[2.3,19.2],[39.6,56.6]];   // front edge behind the camera cable
                   // x0,y0 / x1,y1
PILLARS=[[21.7,30],[21.7,50],[38.2,39.9],[38.2,55.5]];PIL_D=2.0;PIN_D=1.2;PIN_H=1.0;
LEDGE_L=[1.8,3.0,30,48];   // v75: middle of the wall only; the GPS-deck ledge uses both ends above it
                          // left-wall shelf ledge: x0,x1,y0,y1 (top at SH_Z)
SLOT_A=[[35.6,41.2],[39.7,54.2]];SLOT_B=[[3.4,51.0],[20.4,55.0]];   // wire openings in the shelf
// ---- level 3: GPS deck and GPS ----
GD_Z=16.0;GD_T=1.2;GDECK=[[2.3,19.7],[38.2,56.6]];GD_SLOT=[[33.0,44.0],[37.5,53.0]];
GD_LEGS=[[12.0,20.9],[21.7,52.5],[37.0,55.4]];GD_LEG_D=2.0;LEDGE_G=[1.8,3.0];LEDGE_G_Y=[[23,29],[49,56]];   // GPS-deck ledge segments; the shelf has notches here so it passes them
SH_NOTCH=[[22.5,29.6],[48.4,56.7]];
GPSM_P=[7,20.5,GD_Z+GD_T];GPSM_S=[25,35,5];       // (est) GY-NEO6MV2 module + solder joints + wires
GPSA_P=[7,25.5,GPSM_P[2]+GPSM_S[2]];GPSA_S=[25,25,8];   // (src) 25 x 25 patch, comes mounted on the module; (est) 8 mm with its base
SPK_P=[6,W-WALL-4,2];SPK_S=[20,4,14];
SPK_C=[SPK_P[0]+SPK_S[0]/2,W-WALL,SPK_P[2]+SPK_S[2]/2];
// ---- front strip (v71) ----
PPG_P=[26.35,1.55,FLOOR];PPG_S=[20.6,15.5,4.5];PPG_WIN=[8,6];   // v77: (src, shop photo) Alkatronik MAX30102 20.6 x 15.5; 3 mm board + joints/wires; sensor face down
PPG_WALL=1.2;   // front wall thinned to 1.2 mm behind the sensor
ERM_C=[57.5,9.4];   // v74: 0.9 mm back so it drops in past the key-board front ledge
ERM_D=10;ERM_H=3;
KPCB_P=[52.2,3.2,H-9.5];   // v76: 0.3 mm forward, 0.4 mm clear of the back-right screw post
   // key board follows the lid (caps unchanged)
KPCB_S=[15.2,11.0,1.6];KEYS=[[55,9.0],[64,9.0]];KCAP_D=7.6;KSW=[6,6,5];KJ_H=1.5;   // v77: PRINTED key plate (notched round the screw post)
KLEG=[2.25,3.25];KFL=[4.8,1.0];   // 6 x 6 tact legs at +/-2.25 (x) and +/-3.25 (y); cap flange r 4.8 x 1.0 under the lid (hole r 4.1)
KPOST=[52.9,14.6];KPOST_D=2.2;KPOST2=[62.6,14.6];   // v77: both posts 0.7 mm back, clear of the key legs and the switch

SW_P=[61.8,4.35,5.0];SW_S=[6.4,5.7,10.5];SW_TRAVEL=2;   // v77: (src) IC206 10.5 x 5.7 x 10 (10 = 5.6 body + 4.6 lever); stands on end (slides up/down), lever into the wall,
   // above the motor, behind the case's rounded inner corner and the key-plate ledge

POSTS=[[2.8,19.8],[66.3,16.2],[2.8,W-2.8],[37.5,W-2.8]];POST_D=5.2;
INSERT=[3.2,4.2];FASTEN="screw";PILOT=[1.7,7.0];
STRAP_W=22.5;STRAP_T=2.5;LUG_H=4;
DEV_WIN=[6.0,19.0,63.5,57.0];                     // development lid: one window over the board and the whole bay
// ---- wire channels (each is free space a wire bundle can use) ----
WIRES=[[[39.5,17.4,FLOOR],[41.4,57.0,8.9]],      // WL: bay <-> under-board, between the bay and the cell (clear of the front rail)
 [[41.4,21.5,6.85],[67.0,57.0,8.85]],             // WU: under the MB (header joints) above the cell (v78: reaches WL)
 [[39.5,17.4,FLOOR],[62.5,19.4,8.5]],             // WF: front strip <-> bay (v77: behind the PPG sensor)
 [[58.5,14.5,FLOOR],[61.2,17.5,KPCB_P[2]-.1]],    // WD: key board, switch, motor down to WF (v76: 1 mm left, clear of post 2)
 [[58.0,4.6,5.0],[60.3,14.6,12.0]],               // WS: switch pins over to WD (under the key board, clear of post 2)
 [[55.0,14.5,FLOOR],[60.0,17.5,4.0]],             // WE: vibration motor to WF
 [[6.0,54.0,Z2],[23.0,57.1,15.9]],                // WSP: speaker cable behind the ADS1115
 [[22.75,40.45,Z2+.05],[24.15,54.05,15.4]],       // WSP2 (v78): on to the PAM8403, between the GPS-deck leg and the 2 x 6 connector
 [[36.0,41.2,Z1+.1],[39.6,54.2,Z2TOP]],           // WA: through shelf slot A, layer 1 <-> connector
 [[32.1,44.0,GD_Z+GD_T+.05],[37.5,55.0,GD_Z+GD_T+4]],   // WG1: GPS pins along the deck to its slot
 [[33.2,44.2,Z2TOP-.1],[37.3,52.8,GD_Z+GD_T+.1]],    // WG2: down through the deck slot to the connector
 [[6.0,6.5,SERVO_P[2]-4.5],[10.5,16.7,SERVO_P[2]-.05]],   // WSV (v77): servo cable trough under the servo, out through the cradle's back wall
 [[6.0,16.7,SERVO_P[2]-4.5],[10.5,19.0,12.0]],            // WSV2: up behind the cradle, in front of the shelf
 [[10.4,16.8,8.6],[41.4,19.1,12.0]],                     // WSV3 (v78): along the shelf front, above the MPU6050, to WL
 [[55.0,12.9,KPCB_P[2]-1.6],[61.2,14.6,KPCB_P[2]-.05]]]; // WK (v78): key-switch joints under the plate, back to WD
WIRE_NAMES=["WL","WU","WF","WD","WS","WE","WSP","WSP2","WA","WG1","WG2","WSV","WSV2","WSV3","WK"];
// what each channel must reach (module boxes: min, max), for the connectivity check
TERMS=[["servo",SERVO_P,SERVO_P+SERVO_S],["speaker",SPK_P,SPK_P+SPK_S],["PAM8403",AMP_P,AMP_P+AMP_S],
 ["vibration motor",[ERM_C[0]-ERM_D/2,ERM_C[1]-ERM_D/2,FLOOR],[ERM_C[0]+ERM_D/2,ERM_C[1]+ERM_D/2,FLOOR+ERM_H]],
 ["switch pins",[SW_P[0]-1.2,SW_P[1],SW_P[2]],SW_P+SW_S],["key-switch joints",[KEYS[0][0]-KLEG[0]-.6,KEYS[0][1]-KLEG[1]-.6,KPCB_P[2]-KJ_H],[KEYS[1][0]+KLEG[0]+.6,KEYS[1][1]+KLEG[1]+.6,KPCB_P[2]]],
 ["PPG sensor",PPG_P,PPG_P+PPG_S],["MB header joints",[BRD_P[0]+.3,BRD_P[1]+1.5,BRD_P[2]-MBJ_H],[BRD_P[0]+BRD_S[0]-.3,BRD_P[1]+BRD_S[1]-1.5,BRD_P[2]]],
 ["GPS module",GPSM_P,GPSM_P+GPSM_S],["2x6 connector",CONN_P,CONN_P+CONN_S],["perfboard",PERF_P,PERF_P+PERF_S],["MPU6050",ACC_P,ACC_P+ACC_S]];
echo(WIRES=WIRES,WIRE_NAMES=WIRE_NAMES,TERMS=TERMS);
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
module box(p,s){translate(p-[G,G,0])cube(s+[2*G,2*G,0]);}
module boxp(a,b){translate(a)cube(b-a);}
module brd(){box(BRD_P,BRD_S);}
module mbj(){for(x=[BRD_P[0]+.3,BRD_P[0]+BRD_S[0]-2.8])translate([x,BRD_P[1]+1.5,BRD_P[2]-MBJ_H])cube([2.5,BRD_S[1]-3,MBJ_H]);}
module bat(){box(BAT_P,BAT_S);}
module chg(){box(CHG_P,CHG_S);}
module ads(){box(ADS_P,ADS_S);}
module acc(){box(ACC_P,ACC_S);}
module amp(){box(AMP_P,AMP_S);}
module perf(){box(PERF_P,PERF_S);}
module conn(){box(CONN_P,CONN_S);}
module gpsm(){box(GPSM_P,GPSM_S);}
module gpsa(){box(GPSA_P,GPSA_S);}
module spk(){box(SPK_P,SPK_S);}
module ppg(){box(PPG_P,PPG_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D+2*G,h=ERM_H);}
module servo(){box(SERVO_P,SERVO_S);axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);}
module sw(){box(SW_P,SW_S);translate([SW_P[0]-1.2,SW_P[1],SW_P[2]])cube([1.21,SW_S[1],SW_S[2]]);}   // body + its bent pins and joints on the inner face
module horn(){difference(){axial(SERVO_P[0]+SERVO_S[0]+.3,DX[0],HORN_R);axial(SERVO_P[0]+SERVO_S[0],SERVO_P[0]+SERVO_S[0]+3.35,2.45);}}
module kplate2d(g=0){offset(delta=g)difference(){translate([KPCB_P[0],KPCB_P[1]])square([KPCB_S[0],KPCB_S[1]]);
 translate([POSTS[1][0],POSTS[1][1]])circle(r=POST_D/2+.4);}}   // v77: printed key plate, notched round the back-right screw post
module kplate(){translate([0,0,KPCB_P[2]])linear_extrude(KPCB_S[2])difference(){kplate2d();
 for(k=KEYS)for(sx=[-1,1])for(sy=[-1,1])translate([k[0]+sx*KLEG[0]-.6,k[1]+sy*KLEG[1]-1.0])square([1.2,2.0]);}}   // leg slots at the real 6.5 x 4.5 mm leg pitch
module kjoints(){for(k=KEYS)translate([k[0]-KLEG[0]-.6,k[1]-KLEG[1]-.6,KPCB_P[2]-KJ_H])cube([2*KLEG[0]+1.2,2*KLEG[1]+1.2,KJ_H]);}   // legs + wire joints under the plate
module keypcb(){kplate();kjoints();for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
CAP_Z=KPCB_P[2]+KPCB_S[2]+KSW[2];
module caps(){for(k=KEYS){translate([k[0],k[1],CAP_Z])cylinder(d=KCAP_D,h=H+1-CAP_Z);
 intersection(){translate([k[0],k[1],CAP_Z])cylinder(r=KFL[0],h=KFL[1]);x0=max(k[0]-4.2,JX[0]+2.2);x1=min(k[0]+4.2,L-WALL-1.9);
  translate([x0,k[1]-KFL[0],CAP_Z])cube([x1-x0,2*KFL[0],KFL[1]]);}}}   // v77: flange under the lid keeps the cap in when upside down (clipped clear of the other cap, the journal finger and the lid lip)
module bodies(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();spk();ppg();erm();servo();keypcb();sw();}
module wires(){for(w=WIRES)boxp(w[0],w[1]);}
module pairs(){for(i=[0:$children-2])intersection(){children(i);union(){for(j=[i+1:$children-1])children(j);}}}
MC=(DX[0]+DX[1])/2;
FPC_EXIT_Z=AX[2]+DR-DWALL-CAM[2]+.6;   // v77: the cable leaves the camera module's base sideways, out through the drum's BACK wall
module fpc(){translate([MC-FPC_W/2,AX[1]+DR+.3,FPC_EXIT_Z])cube([FPC_W,BRD_P[1]-(AX[1]+DR+.3),.3]);   // drum -> board front edge
 translate([MC-FPC_W/2,AX[1]+DR+.3,FPC_EXIT_Z-6])cube([FPC_W,BRD_P[1]-.3-(AX[1]+DR+.3),6]);           // the sag: rolling slack for +/-45 deg
 translate([MC-FPC_W/2,BRD_P[1],BTOP])cube([SOCK[0]+FPC_W/2-(MC-FPC_W/2),FPC_W,.9]);                 // flat on the board: two 45 deg folds (3 layers)
 translate([SOCK[0]-FPC_W/2,BRD_P[1]+FPC_W,BTOP])cube([FPC_W,SOCK[1]-(BRD_P[1]+FPC_W),.3]);}          // straight into the socket
FPC_LEN=(DR-CAM[1]/2)+sqrt(pow(BRD_P[1]-(AX[1]+DR),2)+pow(FPC_EXIT_Z-BTOP,2))+FPC_W/2+(SOCK[0]-MC)+(SOCK[1]-(BRD_P[1]+FPC_W/2))+4+2;   // +4 into the socket, +2 for the folds
FPC_LOOP=DR*PI/4*2;
echo(FPC_LEN=FPC_LEN,FPC_LOOP=FPC_LOOP);
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+1,DX[1]-1,DR-DWALL);translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([MC-(FPC_W+.6)/2,AX[1]+CAM[1]/2-.5,FPC_EXIT_Z-.4])cube([FPC_W+.6,DR,1.1]);   // v77: cable slot in the back wall
 axial(DX[0]-1,DX[0]+1.01,2.5);}}
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module teardrop2d(r){union(){circle(r=r);rotate(45)square(r);}}
module boss(){translate([JX[0]+.5,AX[1]-3,FLOOR])difference(){cube([2.5,6,AX[2]-FLOOR+3]);translate([-1,3,AX[2]-FLOOR])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+JCLR);
 translate([-1,3-(JR+JCLR),AX[2]-FLOOR])cube([5,2*(JR+JCLR),10]);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.5,FLOOR])cube([SG_H+1.6,SERVO_S[1]+3.0,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.35,.35,0])cube(SERVO_S+[.7,.7,10]);   // v77: ends with the body (tower is at the shaft end), room for the PPG
 translate([SERVO_P[0]-.35,AX[1]-2.5,SERVO_P[2]-4.5])cube([10.5-(SERVO_P[0]-.35),5,4.6]);          // cable trough under the end face opposite the shaft
 translate([6.0,AX[1]-2.5,SERVO_P[2]-4.5])cube([4.5,SERVO_P[1]+SERVO_S[1]+1.7-(AX[1]-2.5),4.6]);   // out to the back
 translate([6.0,SERVO_P[1]+SERVO_S[1]-.2,SERVO_P[2]-4.5])cube([4.5,3,20]);}}                       // open slot up the back wall: the plug drops in from above
module rails(){translate([BRD_P[0]+1,RAIL_F[0],FLOOR])cube([BRD_S[0]-2,RAIL_F[1]-RAIL_F[0],BRD_P[2]-FLOOR-.01]);
 translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,BRD_P[2]-LEDGE_Z-.01]);
 hull(){translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,.01]);
  translate([BRD_P[0]+1,W-WALL-.01,LEDGE_Z-(W-WALL-LEDGE_Y)])cube([BRD_S[0]-2,.51,.01]);}}
module sw_holder(){translate([63.0,SW_P[1]-.35,FLOOR])cube([L-WALL-63.0+.01,SW_S[1]+.7,SW_P[2]-FLOOR]);   // v77: pedestal beside the vibration motor
 for(y=[SW_P[1]-.35-1.2,SW_P[1]+SW_S[1]+.35])translate([63.0,y,FLOOR])cube([L-WALL-63.0+.01,1.2,SW_P[2]+SW_S[2]-FLOOR]);}   // front and back stops
HOLE=FASTEN=="insert"?INSERT:PILOT;
module posts(){for(p=POSTS)translate([p[0],p[1],FLOOR])difference(){cylinder(d=POST_D,h=ZTOP-FLOOR);translate([0,0,ZTOP-FLOOR-HOLE[1]])cylinder(d=HOLE[0],h=HOLE[1]+1);}}
module strap_lugs(){for(x=[-5,L])translate([x,(W-STRAP_W)/2-2,0])difference(){cube([5,STRAP_W+4,LUG_H]);translate([1.2,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);}}
module usb_hole(){translate([USB_X-6.9,BRD_P[1]+BRD_S[1]-.2,USB_Z-3.6])cube([13.8,W-(BRD_P[1]+BRD_S[1])+1,7.2]);}
module sw_slot(){translate([L-WALL-1,SW_P[1]+SW_S[1]/2-1.1,SW_P[2]+SW_S[2]/2-SW_TRAVEL/2-1.1])cube([WALL+2,2.2,SW_TRAVEL+2.2]);}   // v77: vertical travel
module spk_grille(){for(i=[-2:2])for(j=[-1:1])translate([SPK_C[0]+2.6*i,W-WALL-1,SPK_C[2]+2.6*j])rotate([-90,0,0])linear_extrude(WALL+2)mirror([0,1])teardrop2d(.7);}
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
// v74 supports
module ledge_left(){hull(){translate([LEDGE_L[0]-.01,LEDGE_L[2],SH_Z-1.0])cube([LEDGE_L[1]-LEDGE_L[0]+.01,LEDGE_L[3]-LEDGE_L[2],1.0]);   // 45 deg underside
 translate([LEDGE_L[0]-.01,LEDGE_L[2],SH_Z-1.0-(LEDGE_L[1]-LEDGE_L[0])])cube([.11,LEDGE_L[3]-LEDGE_L[2],.01]);}}
module pillars(){for(p=PILLARS)translate([p[0],p[1],FLOOR-.01]){cylinder(d=PIL_D,h=SH_Z-FLOOR+.01);cylinder(d=PIN_D,h=SH_Z-FLOOR+PIN_H);}}
module front_ledge(){hull(){translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5])cube([KPCB_S[0]-1.2,KPCB_P[1]+.8-WALL+.01,2.5]);   // front-wall ledge, 45 deg underside
  translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5-(KPCB_P[1]+.8-WALL)])cube([KPCB_S[0]-1.2,.11,.01]);}}
module key_post(){translate([KPOST[0],KPOST[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);}
module key_post2(){translate([KPOST2[0],KPOST2[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);}
module key_supports(){front_ledge();key_post();key_post2();}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();sw_holder();posts();strap_lugs();ledge_left();ledge_gps();pillars();key_supports();}
 usb_hole();sw_slot();spk_grille();ppg_window();
 translate([PPG_P[0]-.35,PPG_WALL,FLOOR-.01])cube([PPG_S[0]+.7,WALL-PPG_WALL+.01,ZTOP-FLOOR+.02]);   // v77: 1.2 mm front wall behind the PPG, full height so it drops in
 translate([DX[0]-.5,-1,AX[2]+1])cube([DX[1]-DX[0]+1,WALL+2,H]);}}
module shelf2d(){difference(){translate(SHELF[0])offset(1)offset(-1)square(SHELF[1]-SHELF[0]);
 for(n=SH_NOTCH)translate([SHELF[0][0]-.1,n[0]])square([LEDGE_G[1]+.15-(SHELF[0][0]-.1),n[1]-n[0]]);   // pass the GPS-deck ledge
 translate([POSTS[0][0],POSTS[0][1]])circle(r=POST_D/2+.4);for(p=PILLARS)translate(p)circle(d=PIN_D+.4);
 translate(SLOT_A[0])square([SLOT_A[1][0]+1-SLOT_A[0][0],SLOT_A[1][1]-SLOT_A[0][1]]);translate(SLOT_B[0])square(SLOT_B[1]-SLOT_B[0]);}}
module shelf(){translate([0,0,SH_Z])linear_extrude(SH_T)shelf2d();}
module ledge_gps(){for(g=LEDGE_G_Y)hull(){translate([LEDGE_G[0]-.01,g[0],GD_Z-1.0])cube([LEDGE_G[1]-LEDGE_G[0]+.01,g[1]-g[0],1.0]);
 translate([LEDGE_G[0]-.01,g[0],GD_Z-1.0-(LEDGE_G[1]-LEDGE_G[0])])cube([.11,g[1]-g[0],.01]);}}
module deck2d(){difference(){translate(GDECK[0])offset(1)offset(-1)square(GDECK[1]-GDECK[0]);
 translate([POSTS[0][0],POSTS[0][1]])circle(r=POST_D/2+.4);translate(GD_SLOT[0])square(GD_SLOT[1]-GD_SLOT[0]);}}
module gd_leg(i){translate([GD_LEGS[i][0],GD_LEGS[i][1],Z2])cylinder(d=GD_LEG_D,h=GD_Z-Z2+.01);}
module deck(){translate([0,0,GD_Z])linear_extrude(GD_T)deck2d();for(i=[0:len(GD_LEGS)-1])gd_leg(i);}   // legs printed on the deck
module hood_inner(){translate([WALL+.1,WALL+.1,ZTOP-2])cube([DX[0]-WALL-.1+.01,HOOD[1]-1.0-WALL-.1,HOOD[2]-HOOD_ROOF-(ZTOP-2)]);}
module hood_tile(){difference(){intersection(){translate([0,0,H])rr(L,W,HOOD[2]-H,R);translate([0,0,H])cube([DX[0]-.6,HOOD[1],HOOD[2]-H]);}hood_inner();}}
module journal_finger(){translate([JX[0]+.7,AX[1]-1.4,AX[2]+JR+.3])cube([1.4,2.8,ZTOP-(AX[2]+JR+.3)+.01]);}
module lid(t=lid_type){union(){lid_plate(t);hood_tile();}}
module lid_plate(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);journal_finger();translate([WALL+.35,WALL+.35,ZTOP-1.2])difference(){rr(L-2*WALL-.7,W-2*WALL-.7,1.2,R-WALL);   // v76: lip 0.35 mm clear of the walls
   translate([1.2,1.2,-1])rr(L-2*WALL-3.1,W-2*WALL-3.1,3,max(.5,R-WALL-1.2));}}
 hood_inner();
 translate([BRD_P[0]-.3,BRD_P[1]-.3,ZTOP-1.3])cube([BRD_S[0]+.6,BRD_S[1]+.6,1.31]);
 translate([DX[0]-.6,-1,ZTOP-2])cube([DX[1]-DX[0]+1.2,AX[1]+DR+4,LID+4]);
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+.6,h=LID+4);
 if(t=="dev")translate([DEV_WIN[0],DEV_WIN[1],ZTOP-2])rr(DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1],LID+4,1.5);
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=2.4,h=LID+4);if(FASTEN=="insert")translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.8+i*2.8,KEYS[1][1]-2.5,H+1])cube([.8,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();shelf();deck();lid(t);}
// ---- assembly: parts in the order they go in (README "Montaj sırası") ----
N_STEPS=17;
module part_n(i){if(i==1)erm();if(i==2)ppg();if(i==3)sw();if(i==4)bat();if(i==5)chg();if(i==6)acc();if(i==7)perf();if(i==8)shelf();
 if(i==9)ads();if(i==10)amp();if(i==11)conn();if(i==12)spk();if(i==13)deck();if(i==14){gpsm();gpsa();}if(i==15){servo();horn();drum(0);}if(i==16)keypcb();if(i==17){brd();mbj();}}
module up(){hull(){children();translate([0,0,40])children();}}       // the volume a part passes through when lowered from above
module sweep_n(i){if(i==15){up()box(SERVO_P,SERVO_S);up()axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);up()horn();
  up()axial(DX[0],DX[1],DR);up()axial(DX[1],JX[1],JR);}
 else if(i==8)translate([0,0,SH_Z])linear_extrude(40)shelf2d();   // exact vertical sweep (the hull would fill the holes)
 else if(i==13){translate([0,0,GD_Z])linear_extrude(40)deck2d();for(j=[0:len(GD_LEGS)-1])up()gd_leg(j);}
 else if(i==16){translate([0,0,KPCB_P[2]])linear_extrude(40)kplate2d();up()kjoints();for(k=KEYS)up()translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]])cube([KSW[0],KSW[1],KPCB_S[2]+KSW[2]]);}
 else if(i==17){up()brd();up()mbj();}
 else up()part_n(i);}
SERVICE=[8,9,10,11,13,14,16,17];      // parts that must come out without removing anything else (once the parts resting on them are off)
function above(i)=i==8?[9,10,11,13,14]:(i==9||i==10||i==11)?[13,14]:i==13?[14]:[];
if(probe==1)pairs(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();spk();ppg();erm();servo();keypcb();sw();}
if(probe==2)intersection(){bodies();union(){base();shelf();deck();lid("dev");lid("closed");}}
if(probe==3)intersection(){drum_sweep();union(){bodies();case("closed");fpc();horn();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([USB_X-6.5,BRD_P[1]+BRD_S[1],USB_Z-3.25])cube([13,12,6.5]);union(){case("closed");wires();}}
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();mbj();spk();ppg();erm();servo();keypcb();sw();case("closed");horn();wires();}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([DEV_WIN[0]+.5,DEV_WIN[1]+.5,ZTOP-1.5])cube([DEV_WIN[2]-DEV_WIN[0]-1,DEV_WIN[3]-DEV_WIN[1]-1,10]);lid("dev");}   // dev lid open over board + bay
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-.6,SW_P[2]+SW_S[2]/2-SW_TRAVEL/2-.6])cube([8,1.2,SW_TRAVEL+1.2]);case("closed");}
if(probe==14)for(i=[-2:2])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}
if(probe==16)intersection(){translate(BAT_P-[0,0,.1])cube(BAT_S+[0,0,.2]);case("closed");}
if(probe==17)intersection(){journal_finger();union(){drum_sweep();bodies();base();}}
if(probe==18)intersection(){wires();union(){bodies();case("closed");drum_sweep();fpc();horn();}}       // wire channels are free
if(probe==19)intersection(){sweep_n(step);union(){base();for(j=[1:N_STEPS])if(j<step)part_n(j);}}       // step N drops in past the base and steps 1..N-1
if(probe==20)intersection(){sweep_n(step);union(){for(j=[1:N_STEPS])if(j!=step&&len(search(j,above(step)))==0)part_n(j);}}   // service: lifts out past everything else
// supports (these must NOT be empty): the part lowered 0.3 mm meets each support
if(probe==15)intersection(){translate([GPSA_P[0],GPSA_P[1],GPSA_P[2]+GPSA_S[2]+.01])cube([GPSA_S[0],GPSA_S[1],ZTOP-(GPSA_P[2]+GPSA_S[2])-.02]);
 union(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();spk();ppg();erm();servo();keypcb();sw();base();shelf();deck();wires();}}   // only the lid above the GPS patch
if(probe==21)intersection(){translate([0,0,-.3])shelf();ledge_left();}
if(probe==29)intersection(){translate([0,0,-.3])deck();ledge_gps();}
if(probe>=30&&probe<=32)intersection(){translate([0,0,-.3])gd_leg(probe-30);shelf();}
if(probe==33)intersection(){translate([0,0,-.3])gpsm();deck();}
if(probe>=22&&probe<=25)intersection(){translate([0,0,-.3])shelf();p=PILLARS[probe-22];translate([p[0],p[1],0])cylinder(d=PIL_D,h=SH_Z);}
if(probe==26)intersection(){translate([0,0,-.3])kplate();front_ledge();}
if(probe==27)intersection(){translate([0,0,-.3])kplate();translate([KPOST2[0],KPOST2[1],0])cylinder(d=KPOST_D,h=KPCB_P[2]);}
if(probe==28)intersection(){translate([0,0,-.3])kplate();translate([KPOST[0],KPOST[1],0])cylinder(d=KPOST_D,h=KPCB_P[2]);}
if(part=="base")base();
if(part=="shelf")translate([0,0,-SH_Z])shelf();
if(part=="deck")translate([0,0,GD_Z+GD_T])mirror([0,0,1])deck();   // plate on the bed, legs up
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid_plate(lid_type);
if(part=="hood")translate([0,0,HOOD[2]])rotate([180,0,0])hood_tile();
if(part=="drum")translate([AX[2],-AX[1],0])rotate([0,-90,0])translate([-DX[0],0,0])drum(0);
if(part=="caps")translate([0,0,-CAP_Z])keycaps();
if(part=="keyplate")translate([0,0,-KPCB_P[2]])kplate();
module assembly(){color([.25,.28,.32])base();color([.55,.6,.65])shelf();translate([0,0,explode])color([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])keycaps();
 color([.18,.42,.70])drum(tilt);color([.1,.1,.1])camera(tilt);color([.9,.9,.9])horn();color([.85,.6,.2])fpc();
 color([.1,.35,.6])brd();color([.7,.7,.7])mbj();color([.8,.7,.2])bat();color([.15,.5,.8])chg();color([.5,.5,.1])ads();color([.5,.2,.6])acc();color([.1,.5,.2])amp();
 color([.6,.5,.3])perf();color([.9,.9,.2])conn();color([.55,.6,.65])deck();color([.2,.5,.2])gpsm();color([.8,.8,.75])gpsa();color([.2,.2,.2])spk();color([.3,.6,.9])ppg();color([.85,.25,.25])erm();
 color([.2,.3,.8])servo();color([.55,.6,.65])kplate();color([.9,.9,.9])kjoints();color([.1,.1,.1])for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);color([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="wires")color([1,.3,.3,.6])wires();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}

// ---- v76 tolerance scan: run with -D G=0.3 -D probe=50 -D step=i ----
module body_n(i){if(i==1)brd();if(i==2)bat();if(i==3)chg();if(i==4)ads();if(i==5)acc();if(i==6)amp();if(i==7)perf();if(i==8)conn();if(i==9)gpsm();if(i==10)gpsa();
 if(i==11)translate(SPK_P-[G,G,0])cube(SPK_S+[2*G,G,0]);if(i==12)ppg();if(i==13)erm();if(i==14)box(SERVO_P,SERVO_S);if(i==15)translate([0,0,KPCB_P[2]])linear_extrude(KPCB_S[2])kplate2d(G);if(i==16)translate(SW_P-[G,G,0])cube(SW_S+[G,2*G,0]);}   // speaker sits on its wall, switch lever through its wall
if(probe==50)intersection(){body_n(step);union(){base();shelf();deck();lid("closed");}}
// v78: wire channels (red) in the cut-away assembly
if(part=="wires_view"){color([.25,.28,.32])intersection(){base();translate([-10,-10,-1])cube([L+20,W+20,FLOOR+1.01]);}
 color([1,.15,.15])wires();color([.2,.3,.8,.35])servo();color([.1,.5,.2,.35])amp();color([.2,.2,.2,.5])spk();color([.9,.9,.2,.5])conn();
 color([.5,.2,.6,.35])acc();color([.3,.6,.9,.5])ppg();color([.6,.5,.3,.4])perf();color([.55,.6,.65,.5])gd_leg(1);color([.55,.6,.65,.5])kplate();}
