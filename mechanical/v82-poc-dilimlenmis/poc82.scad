// v82 PoC case: v81 SLICED with PrusaSlicer 2.9.2 (v81 itself is unchanged). Its support-spot check flagged the DRUM:
// "floating bridge anchors, loose extrusions". The drum prints standing, so the end wall away from the bed is a round 10.8 mm
// bridge over the drum's hollow; PrusaSlicer flags a bridge that size (a plain closed hollow cylinder of 10.8 mm does it too;
// 8.8 mm does not). A 1.2 mm 45 deg chamfer under that end wall makes it 8.4 mm; the camera stays 0.8 mm clear of it.
// Also the camera-cable slot in the drum's back wall (13.0 mm, 0.5 mm longer than the 12.5 mm hollow) ran 0.25 mm into that
// bridge; it now runs from 0.5 mm into the end wall on the bed to the hollow's far end, where the chamfer ends: same 13 mm.
// New: part="fit_test", a 30-minute plate of samples made from the same numbers as the case (lid key-cap and screw holes,
// a screw post, the journal boss and the drum journal, a pillar pin and the shelf hole, a strap lug, the USB-C hole, and the
// real key caps and key plate), to try every fit before the 3.7 h base.
// ---- v81 header ----
// v81 PoC case: v80 checked for what goes wrong AFTER printing (v80 itself is unchanged).
// v80's layer scan was faulty: it rebuilt each layer by joining cut segments end to end, and where two ends missed
// each other by ~0.003 mm whole loops were lost (whole outer walls, in some layers of the base). The new slicer walks the
// mesh's own edges, so no loop is lost (the slice areas add up to the volume). Run again, it found:
// - SHELF: a 0.25 mm wall between wire slot B and the GPS-ledge notch, and 0.15 / 0.35 / 0.45 mm walls round the pin
//   holes of pillars 3 and 4 (back right). Slot B now runs into the notch and out of the back edge; pillars 3 and 4 have
//   no pins (the shelf rests on them; pillars 1 and 2 locate it), so the shelf is solid there.
// - GPS DECK: a 0.7 x 9 mm strip right of its wire slot: the slot now opens to the edge.
// - KEY PLATE: 0.55 mm walls right of key 2's leg slots: those slots open to the edge too (as key 1's left ones did).
// - LID LIP: a 0.65 mm strip along the back over the board, a 0.5 mm one between the hood opening and the front-left
//   post, and small wedges beside key 2's hole: the board cut now stops at the lip's inner edge (full lip at the back),
//   the other two pieces are removed.
// - BACK-RIGHT KEY POST stood 0.33 mm from the screw post for 22 mm of height: the slicer fuses such a gap or strings
//   across it. A web now joins them (the 2.2 mm post, 22 mm tall, is also stiffer).
// Also against what printing does to a part:
// - FIRST LAYER spreads ~0.2 mm (elephant's foot): the lid's top (its first layer) would have narrowed the key-cap
//   holes to 0.1 mm round the caps and the 2.4 mm screw holes to the M2 thread. Cap holes are now 0.4 mm round the
//   caps (was 0.3); for the lid to stay 1.0 mm thick between the two holes the caps are 7.2 mm (was 7.6). Screw holes
//   2.6 mm. The strap slots get a 0.4 mm chamfer at the bed.
// - Drum journal: 0.25 mm in its U-slot took no more than 0.25 mm of print error on a turning fit: now 0.35.
// - USB-C hole: its 13.8 mm top is a bridge, which sags; 0.4 mm more room above the plug.
// - STRAP LUGS: the outer bar was 1.2 x 4 mm over 22.5 mm; a strap pull of ~25 N (estimate) would bend it past PETG's
//   yield. Now 2.0 x 5 mm (estimate ~85 N; beam fixed at both ends, PETG yield 50 MPa, not tested).
// - Key-cap marks 0.8 -> 1.0 mm wide (two nozzle lines plus margin).
// - HOOD glued 0.5 mm off: the servo cable's space under it (WT1, WT2) reached to 0.1 mm of its walls; now 0.6 mm.
// New probes 67..74: hood glued 0.5 mm off (4 directions); the printed case 0.5 % small with each module moved with what it
// sits on (68, per module); the first layer (0.2 mm) of every mating print face grown 0.35 mm (elephant's foot, 69..74).
// Printed-part clearances (62..66) are now checked at GP = 0.3 mm (v80: 0.2), and check_poc81.py lists every fit's margin.
// ---- v80 header ----
// v80 PoC case: v79 checked PRINTED PART AGAINST PRINTED PART before printing (v79 itself is unchanged).
// Until v79 every check put modules against the case, but never the lid against the base. Found:
// - LID LIP ON THE SCREW POSTS: the 1.2 mm lip under the lid ran across the four screw posts (17.5 mm3 overlap):
//   the lid would have stood 1.2 mm proud of the case (since v74). The lip now has a notch round each post
//   (0.35 mm clear, as from the walls).
// - The lip cut over the board stopped 0.05 mm short of the lip's outer edge and left an unprintable sliver, and a
//   0.4 mm wedge next to the back-right post: it now runs to the wall and back to that post.
// - The drum's JOURNAL BOSS only touched the floor: the base STL held it as a second, separate shell (why OpenSCAD
//   failed to re-import the base). It now starts 0.01 mm into the floor and fuses: one body.
// - SHELF PIN HOLES had 0.2 mm round the 1.2 mm pillar pins; printed small holes shrink about that much: now 0.35 mm.
// New probes 60..66: every printed part against every other one as assembled (both lids), and printed-part
// clearances grown by GP = 0.2 mm (shelf, deck, lid lip, cap shafts, drum journal).
// ---- v79 header ----
// v79 PoC case: v78 with five problems of a second review against the real parts fixed (v78 itself is unchanged).
// - Servo cable END: the SG90 drawing shows the cable leaving the end face NEAREST the shaft (the earlier review read it
//   the wrong way round). In the case that face is on top, 0.4 mm under the hood. The hood is now 3.2 mm higher inside
//   and has a cable chimney behind the servo (and a matching notch in the lid); new channels WT1..WT4 lead down behind
//   the servo to the shelf-front corridor. The v77 trough under the servo stays: either end of the servo has a way out.
// - Servo + horn HEIGHT: the drawing gives 31 mm from the servo base to the top of the horn; the model had 30.0 and the
//   drum only 0.5 mm of end play. The drum is now placed from SG_STACK = 31 and is 1.5 mm shorter: 1.0 mm of play at
//   each end, checked with the drum 0.9 mm either way (probe 35). Boss, journal finger and keys stay where they were.
// - SMALL CIRCUITS had no room: a 16 x 13 x 6.9 mm perfboard space for a regulator on an adapter, three electrolytics
//   (the mandatory 470 uF is about d 8 x 12 mm; 7.4 mm under the shelf), BC337, two diodes and 13 resistors. Now:
//   REG, a 7 x 5 hole front board above the PPG sensor under the drum (free since the camera cable left through the
//   drum's back) for the regulator and its capacitors; DRV, room beside the vibration motor for its driver; the bay
//   perfboard keeps only the audio filter and divider. The other resistors sit on the ADS1115 pads or in line.
// - Key-cap FLANGES were 0.10 mm from the lid's journal finger and 0.16 mm from a screw post: now 0.45 / 0.5 mm, and
//   the flanges are in the print-tolerance scan.
// - Battery-switch LEVER slot was 2.2 x 4.2 mm; the shop photo shows a lever about 3.4 mm wide: now 3.2 x 6.5 mm.
//   The switch's bent pins are modelled pointing to the back (the front wall is 2.5 mm away).
// - The one-plate print file (pocNN-build-plate.stl) of v76..v78 had NO BASE in it: OpenSCAD's union dropped the
//   re-imported base. print_check_poc79.py now joins the part meshes itself and checks the plate's volume.
// Also: FPC socket 22 mm in (set photo measured again), PPG window 8 x 7.2 mm (the chip is 5.6 mm long that way).
// ---- v78 header ----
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
L=70;W=63;H=33;WALL=1.8;FLOOR=1.6;LID=1.6;R=4;ZTOP=H-LID;LIP_IN=W-WALL-.35-1.2;   // v81: the lid lip's inner edge at the back

// ---- drum (v71) ----
AX=[0,9,H+.5-6.5];JCLR=.35;   // journal clearance in the U-slot (v76: 0.15 -> 0.25; v81: 0.35, a turning fit of two printed parts)
   // drum top 0.5 mm above the lid, as before
DR=6.5;DWALL=1.1;JR=1.5;DCH=1.2;   // v82: DCH, chamfer under the drum's far end wall: its bridge (it prints standing) 10.8 -> 8.4 mm

CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];
FPC_W=12.5;SLOT_W=13.0;   // v79: (src) 24 contacts x 0.5 mm at the socket end, which must pass the drum slot; the cable body is ~9 mm (set photo)
// ---- SG90 (v71) ----
SG_H=22.7;SG_TOWER=4.0;SG_W=12.2;SG_L=22.5;SG_SHAFT=6.1;
SERVO_P=[WALL+.9,AX[1]-SG_W/2,AX[2]-(SG_L-SG_SHAFT)];SERVO_S=[SG_H+SG_TOWER,SG_W,SG_L];
SG_STACK=31.0;   // v79: (src, SG90 drawing) servo base to the top of the horn; (est) clones differ, measure
AXCLR=1.0;BOSS_X=49.2;   // drum end play at each end; the journal boss stays where it was
DX=[SERVO_P[0]+SG_STACK,BOSS_X-AXCLR];JX=[DX[1],51.0];
HORN_R=6.0;HOOD_ROOF=1.2;HOOD_CAB=3.2;   // v79: room above the servo's upper end face for its cable to turn
HOOD=[0,17.4,SERVO_P[2]+SG_L+HOOD_CAB+HOOD_ROOF];CHIM=[6.0,11.5,17.6];CHIM_W=1.0;   // cable chimney behind the servo: x0, x1, back
// ---- board: ESP32-CAM on ESP32-CAM-MB, lengthwise, camera socket end at the front (v72) ----
BRD_P=[40.5,19.4,10.4];   // v76: 0.7 mm from the right wall
BRD_S=[27,40.5,16];      // (src) 27 x 40.5 footprint; (est) 16 mm stack
BTOP=BRD_P[2]+BRD_S[2];SOCK_IN=22;   // v77: (est, set photo) FPC socket opening ~21 mm in from the front edge (microSD end; USB-C end at the back)
SOCK=[BRD_P[0]+BRD_S[0]/2,BRD_P[1]+SOCK_IN,BTOP-.9];
USB_X=BRD_P[0]+BRD_S[0]/2;USB_Z=BRD_P[2]+2.6;
RAIL_F=[19.6,20.8];LEDGE_Y=58.7;LEDGE_Z=8.4;
MBJ_H=1.5;                                    // (est) MB female-header solder joints under the MB, both long edges
BAT_P=[42,22,1.8];BAT_S=[25,35,5];            // (src) 400 mAh 5 x 25 x 35, under the board
// ---- left bay, layer 1 on the floor: module + solder joints + wires, up to Z1 ----
Z1=8.5;SH_Z=9.0;SH_T=1.2;Z2=SH_Z+SH_T;Z2TOP=15.5;   // layer-1 top, shelf underside, shelf thickness, layer-2 base / top
CHG_P=[3.4,22.8,FLOOR];CHG_S=[17,28,Z1-FLOOR];    // (src class) TP4056 USB-C 17 x 28; clear of the front-left screw post
ACC_P=[23.0,17.4,FLOOR];ACC_S=[16.4,21.2,Z1-FLOOR];   // (src class) GY-521 16.4 x 21.2
PERF_P=[23.0,41.2,FLOOR];PERF_S=[16,13,Z1-FLOOR];     // (est) bay perfboard, low parts only (4 mm): audio RC filter + divider (v79)
// ---- layer 2 on the shelf ----
ADS_P=[3.4,22.8,Z2];ADS_S=[17,28,Z2TOP-Z2];       // (est) ADS1115 28 x 17
AMP_P=[21.0,19.3,Z2];  // behind the servo-cable corridor WSV3 (y 16.8-19.1)
AMP_S=[18.5,21.1,Z2TOP-Z2];  // (src) PAM8403 18.5 x 21.1
CONN_P=[24.2,41.2,Z2];   // v78: 0.7 mm right, room for the speaker cable beside the GPS-deck leg
CONN_S=[11,15.2,5.1];       // 2 x 6 pin-header pair lying flat (male on the board harness, female on the bay harness)
SHELF=[[2.3,19.2],[39.6,56.6]];   // front edge behind the camera cable
                   // x0,y0 / x1,y1
PILLARS=[[21.7,30],[21.7,50],[38.2,39.9],[38.2,55.5]];PIL_D=2.0;PIN_D=1.2;PIN_H=1.0;PIN_N=2;   // v81: pins on pillars 1, 2 only (3, 4 left 0.15..0.45 mm walls round their holes)
LEDGE_L=[1.8,3.0,30,48];   // v75: middle of the wall only; the GPS-deck ledge uses both ends above it
                          // left-wall shelf ledge: x0,x1,y0,y1 (top at SH_Z)
SLOT_A=[[35.6,41.2],[39.7,54.2]];SLOT_B=[[3.0,51.0],[20.4,56.8]];   // v81: into the ledge notch and out of the back edge (a 0.25 mm wall stood between)
   // wire openings in the shelf
// ---- level 3: GPS deck and GPS ----
GD_Z=16.0;GD_T=1.2;GDECK=[[2.3,19.7],[38.2,56.6]];GD_SLOT=[[33.0,44.0],[38.4,53.0]];   // v81: open to the right edge (left a 0.7 mm strip)

GD_LEGS=[[12.0,20.9],[21.7,52.5],[37.0,55.4]];GD_LEG_D=2.0;LEDGE_G=[1.8,3.0];LEDGE_G_Y=[[23,29],[49,56]];   // GPS-deck ledge segments; the shelf has notches here so it passes them
SH_NOTCH=[[22.5,29.6],[48.4,56.7]];
GPSM_P=[7,20.5,GD_Z+GD_T];GPSM_S=[25,35,5];       // (est) GY-NEO6MV2 module + solder joints + wires
GPSA_P=[7,25.5,GPSM_P[2]+GPSM_S[2]];GPSA_S=[25,25,8];   // (src) 25 x 25 patch, comes mounted on the module; (est) 8 mm with its base
SPK_P=[6,W-WALL-4,2];SPK_S=[20,4,14];
SPK_C=[SPK_P[0]+SPK_S[0]/2,W-WALL,SPK_P[2]+SPK_S[2]/2];
// ---- front strip (v71) ----
PPG_P=[26.35,1.55,FLOOR];PPG_S=[20.6,15.5,4.5];PPG_WIN=[8,7.2];   // v77: (src, shop photo) Alkatronik MAX30102 20.6 x 15.5; 3 mm board + joints/wires; sensor face down
PPG_WALL=1.2;   // front wall thinned to 1.2 mm behind the sensor
REG_P=[30.4,2.2,PPG_P[2]+PPG_S[2]+.2];REG_S=[18.0,13.6,12.5];   // v79: (est) front board, 7 x 5 holes, on the PPG module under the drum: TPS7333 on its adapter, 2 x 10 uF, 470 uF lying
DRV_P=[52.3,4.7,4.9];DRV_S=[5.4,8.4,16.4];                      // v79: (est) vibration driver beside the motor: BC337 + 1 k + 100 k in heat-shrink
ERM_C=[57.5,9.4];   // v74: 0.9 mm back so it drops in past the key-board front ledge
ERM_D=10;ERM_H=3;
KPCB_P=[52.2,3.2,H-9.5];   // v76: 0.3 mm forward, 0.4 mm clear of the back-right screw post
   // key board follows the lid (caps unchanged)
KPCB_S=[15.2,11.0,1.6];KEYS=[[55,9.0],[64,9.0]];KCAP_D=7.2;KCAP_CLR=.4;EF=.2;CH=.4;   // v81: caps 7.6 -> 7.2 mm, holes 0.4 mm round them (was 0.3): the lid between the two holes stays 1.0 mm
   // (0.6 with 7.6 mm caps). EF: first-layer spread; CH: chamfer at the bed on the strap slots
KSW=[6,6,5];KJ_H=1.5;   // v77: PRINTED key plate (notched round the screw post)
KLEG=[2.25,3.25];KFL=[4.8,1.0];FL_CLR=[.45,.5];   // v79: flange clear of the lid finger / the screw posts (.45: its flat is not tangent to the cap cylinder)   // 6 x 6 tact legs at +/-2.25 (x) and +/-3.25 (y); cap flange r 4.8 x 1.0 under the lid (hole r 4.1)
KPOST=[52.9,14.6];KPOST_D=2.2;KPOST2=[62.6,14.6];   // v77: both posts 0.7 mm back, clear of the key legs and the switch

SW_P=[61.8,4.35,5.0];SW_S=[6.4,5.7,10.5];SW_TRAVEL=2.4;SW_LEV=[2.6,3.5];SW_TAIL=3.2;   // v79: (est, shop photo) lever 3.4 mm wide; bent pins point to the back
   // v77: (src) IC206 10.5 x 5.7 x 10 (10 = 5.6 body + 4.6 lever); stands on end (slides up/down), lever into the wall,
   // above the motor, behind the case's rounded inner corner and the key-plate ledge

POSTS=[[2.8,19.8],[66.3,16.2],[2.8,W-2.8],[37.5,W-2.8]];POST_D=5.2;
INSERT=[3.2,4.2];FASTEN="screw";PILOT=[1.7,7.0];LID_HOLE=2.6;M2=2.0;   // v81: lid holes 2.4 -> 2.6 (0.3 mm round the M2)

STRAP_W=22.5;STRAP_T=2.5;LUG_H=5;LUG_BAR=2.0;LUG_IN=1.3;LUG_X=LUG_BAR+STRAP_T+LUG_IN;   // v81: outer bar 1.2 x 4 -> 2.0 x 5 mm

DEV_WIN=[6.0,19.8,63.5,57.0];                     // development lid: one window over the board and the whole bay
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
 [[55.0,12.9,KPCB_P[2]-1.6],[61.2,14.6,KPCB_P[2]-.05]], // WK (v78): key-switch joints under the plate, back to WD
 [[4.0,7.0,SERVO_P[2]+SG_L+.1],[11.4,15.8,HOOD[2]-HOOD_ROOF-.1]],        // WT1 (v79): servo cable over the servo's upper end face, under the hood
   // v81: 0.6 mm (was 0.1) from the hood's back wall, so a hood glued 0.5 mm off does not pinch the cable (probe 67)
 [[CHIM[0]+.6,SERVO_P[1]+SERVO_S[1]+.1,ZTOP-1.9],[CHIM[1]-.6,CHIM[2]-.6,HOOD[2]-HOOD_ROOF-.1]],   // WT2: down the chimney, through the lid (v81: 0.6 mm from its walls)
 [[CHIM[0]+.1,15.5,16.7],[CHIM[1]-.1,19.0,ZTOP-1.9]],                    // WT3: behind the servo, above the cradle
 [[6.1,16.7,12.0],[10.5,19.0,16.7]],                                     // WT4: on down to WSV2 / WSV3
 [[39.5,REG_P[1]+REG_S[1],REG_P[2]],[REG_P[0]+REG_S[0],17.4,8.5]]];      // WR (v79): front board to WF
WIRE_NAMES=["WL","WU","WF","WD","WS","WE","WSP","WSP2","WA","WG1","WG2","WSV","WSV2","WSV3","WK","WT1","WT2","WT3","WT4","WR"];
// what each channel must reach (module boxes: min, max), for the connectivity check
TERMS=[["servo",SERVO_P,SERVO_P+SERVO_S],["speaker",SPK_P,SPK_P+SPK_S],["PAM8403",AMP_P,AMP_P+AMP_S],
 ["vibration motor",[ERM_C[0]-ERM_D/2,ERM_C[1]-ERM_D/2,FLOOR],[ERM_C[0]+ERM_D/2,ERM_C[1]+ERM_D/2,FLOOR+ERM_H]],
 ["switch pins",[SW_P[0]-1.2,SW_P[1],SW_P[2]],SW_P+SW_S],["key-switch joints",[KEYS[0][0]-KLEG[0]-.6,KEYS[0][1]-KLEG[1]-.6,KPCB_P[2]-KJ_H],[KEYS[1][0]+KLEG[0]+.6,KEYS[1][1]+KLEG[1]+.6,KPCB_P[2]]],
 ["PPG sensor",PPG_P,PPG_P+PPG_S],["MB header joints",[BRD_P[0]+.3,BRD_P[1]+1.5,BRD_P[2]-MBJ_H],[BRD_P[0]+BRD_S[0]-.3,BRD_P[1]+BRD_S[1]-1.5,BRD_P[2]]],
 ["GPS module",GPSM_P,GPSM_P+GPSM_S],["2x6 connector",CONN_P,CONN_P+CONN_S],["perfboard",PERF_P,PERF_P+PERF_S],["MPU6050",ACC_P,ACC_P+ACC_S],
 ["front regulator board",REG_P,REG_P+REG_S],["vibration driver",DRV_P,DRV_P+DRV_S]];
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
module reg(){box(REG_P,REG_S);}
module drv(){box(DRV_P,DRV_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D+2*G,h=ERM_H);}
module servo(){box(SERVO_P,SERVO_S);axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);}
module sw_pins(){translate([SW_P[0]-1.2,SW_P[1],SW_P[2]])cube([1.21,SW_S[1],SW_S[2]]);}
module sw_tails(){translate([SW_P[0]-1.2,SW_P[1]+SW_S[1]-.01,SW_P[2]+1])cube([1.2,SW_TAIL,SW_S[2]-2]);}   // v79: pin ends, bent to the back
module sw(){box(SW_P,SW_S);sw_pins();sw_tails();}   // body + its bent pins and joints on the inner face
module horn(){difference(){axial(SERVO_P[0]+SERVO_S[0]+.3,DX[0],HORN_R);axial(SERVO_P[0]+SERVO_S[0],SERVO_P[0]+SERVO_S[0]+3.35,2.45);}}
module kplate2d(g=0){offset(delta=g)difference(){translate([KPCB_P[0],KPCB_P[1]])square([KPCB_S[0],KPCB_S[1]]);
 translate([POSTS[1][0],POSTS[1][1]])circle(r=POST_D/2+.4);}}   // v77: printed key plate, notched round the back-right screw post
module kplate(){translate([0,0,KPCB_P[2]])linear_extrude(KPCB_S[2])difference(){kplate2d();
 for(k=KEYS)for(sx=[-1,1])for(sy=[-1,1])translate([k[0]+sx*KLEG[0]-.6,k[1]+sy*KLEG[1]-1.0])square([k==KEYS[1]&&sx==1?3:1.2,k==KEYS[1]&&sx==1&&sy==1?KPCB_S[1]:2.0]);}}   // v81: key 2's right slots open to the edge (0.55 mm walls); the back one
   // also out of the back edge (the corner between it and the post notch was a loose piece)   // leg slots at the real 6.5 x 4.5 mm leg pitch
module kjoints(){for(k=KEYS)translate([k[0]-KLEG[0]-.6,k[1]-KLEG[1]-.6,KPCB_P[2]-KJ_H])cube([2*KLEG[0]+1.2,2*KLEG[1]+1.2,KJ_H]);}   // legs + wire joints under the plate
module keypcb(){kplate();kjoints();for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);}
CAP_Z=KPCB_P[2]+KPCB_S[2]+KSW[2];
module flange2d(k,g=0){offset(delta=g)difference(){intersection(){translate(k)circle(r=KFL[0]);
  x0=max(k[0]-4.2,BOSS_X+1.6+FL_CLR[0]);x1=min(k[0]+4.2,L-WALL-2.1);translate([x0,k[1]-KFL[0]])square([x1-x0,2*KFL[0]]);}
  for(p=POSTS)translate(p)circle(r=POST_D/2+FL_CLR[1]);}}   // v79: clipped clear of the lid's journal finger, the lid lip, the other cap and the screw posts
module flanges(g=0){translate([0,0,CAP_Z])linear_extrude(KFL[1])for(k=KEYS)flange2d(k,g);}
module caps(){for(k=KEYS)translate([k[0],k[1],CAP_Z])cylinder(d=KCAP_D,h=H+1-CAP_Z);flanges();}   // the flange under the lid keeps the cap in when upside down
module bodies(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();spk();ppg();reg();drv();erm();servo();keypcb();sw();}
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
 axial(DX[0]+1,DX[1]-1-DCH,DR-DWALL);translate([DX[1]-1-DCH-.01,AX[1],AX[2]])rotate([0,90,0])cylinder(r1=DR-DWALL,r2=DR-DWALL-DCH,h=DCH+.01);   // v82: 45 deg chamfer under the far end wall
 translate([MC-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([DX[1]-1-SLOT_W,AX[1]+CAM[1]/2-.5,FPC_EXIT_Z-.4])cube([SLOT_W,DR,1.1]);   // v77: cable slot in the back wall; v82: ends at the hollow's far end (it cut into that end wall, a bridge in print)
 axial(DX[0]-1,DX[0]+1.01,2.5);}}
module camera(a=tilt){about_axis(a)translate([MC-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module teardrop2d(r){union(){circle(r=r);rotate(45)square(r);}}
module boss(){translate([BOSS_X,AX[1]-3,FLOOR-.01])difference(){cube([2.5,6,AX[2]-FLOOR+3.01]);translate([-1,3,AX[2]-FLOOR+.01])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+JCLR);
 translate([-1,3-(JR+JCLR),AX[2]-FLOOR+.01])cube([5,2*(JR+JCLR),10]);}}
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
module strap_lugs(){for(sd=[0,1])translate([sd==0?-LUG_X:L,(W-STRAP_W)/2-2,0])difference(){translate([sd==0?0:-.01,0,0])cube([LUG_X+.01,STRAP_W+4,LUG_H]);   // 0.01 into the wall: one body
 translate([sd==0?LUG_BAR:LUG_IN,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);
 translate([sd==0?LUG_BAR:LUG_IN,2,0])hull(){translate([-CH,-CH,-.01])cube([STRAP_T+2*CH,STRAP_W+2*CH,.01]);translate([0,0,CH])cube([STRAP_T,STRAP_W,.01]);}}}   // v81: chamfer at the bed (first-layer spread)
USB_SAG=.4;   // v81: the hole's top is a 13.8 mm bridge; room for it to sag
module usb_hole(){translate([USB_X-6.9,BRD_P[1]+BRD_S[1]-.2,USB_Z-3.6])cube([13.8,W-(BRD_P[1]+BRD_S[1])+1,7.2+USB_SAG]);}
module sw_slot(){w=SW_LEV[0]+.6;h=SW_LEV[1]+SW_TRAVEL+.6;translate([L-WALL-1,SW_P[1]+SW_S[1]/2-w/2,SW_P[2]+SW_S[2]/2-h/2])cube([WALL+2,w,h]);}   // v77: vertical travel
module spk_grille(){for(i=[-2:2])for(j=[-1:1])translate([SPK_C[0]+2.6*i,W-WALL-1,SPK_C[2]+2.6*j])rotate([-90,0,0])linear_extrude(WALL+2)mirror([0,1])teardrop2d(.7);}
module ppg_window(){translate([PPG_P[0]+PPG_S[0]/2-PPG_WIN[0]/2,PPG_P[1]+PPG_S[1]/2-PPG_WIN[1]/2,-1])cube([PPG_WIN[0],PPG_WIN[1],FLOOR+2]);}
// v74 supports
module ledge_left(){hull(){translate([LEDGE_L[0]-.01,LEDGE_L[2],SH_Z-1.0])cube([LEDGE_L[1]-LEDGE_L[0]+.01,LEDGE_L[3]-LEDGE_L[2],1.0]);   // 45 deg underside
 translate([LEDGE_L[0]-.01,LEDGE_L[2],SH_Z-1.0-(LEDGE_L[1]-LEDGE_L[0])])cube([.11,LEDGE_L[3]-LEDGE_L[2],.01]);}}
module pillars(){for(i=[0:len(PILLARS)-1])translate([PILLARS[i][0],PILLARS[i][1],FLOOR-.01]){cylinder(d=PIL_D,h=SH_Z-FLOOR+.01);if(i<PIN_N)cylinder(d=PIN_D,h=SH_Z-FLOOR+PIN_H);}}
module front_ledge(){hull(){translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5])cube([KPCB_S[0]-1.2,KPCB_P[1]+.8-WALL+.01,2.5]);   // front-wall ledge, 45 deg underside
  translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5-(KPCB_P[1]+.8-WALL)])cube([KPCB_S[0]-1.2,.11,.01]);}}
module key_post(){translate([KPOST[0],KPOST[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);}
module key_post2(){translate([KPOST2[0],KPOST2[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);
 translate([KPOST2[0],KPOST2[1]-.05,FLOOR-.01])cube([POSTS[1][0]-KPOST2[0],1.15,KPCB_P[2]-FLOOR+.01]);}   // v81: web to the screw post (they stood 0.33 mm apart),
   // behind the key plate's edge (y 14.2)
module key_supports(){front_ledge();key_post();key_post2();}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();sw_holder();posts();strap_lugs();ledge_left();ledge_gps();pillars();key_supports();}
 usb_hole();sw_slot();spk_grille();ppg_window();
 translate([PPG_P[0]-.35,PPG_WALL,FLOOR-.01])cube([PPG_S[0]+.7,WALL-PPG_WALL+.01,ZTOP-FLOOR+.02]);   // v77: 1.2 mm front wall behind the PPG, full height so it drops in
 translate([DX[0]-AXCLR,-1,AX[2]+1])cube([BOSS_X-(DX[0]-AXCLR),WALL+2,H]);}}
module shelf2d(){difference(){translate(SHELF[0])offset(1)offset(-1)square(SHELF[1]-SHELF[0]);
 for(n=SH_NOTCH)translate([SHELF[0][0]-.1,n[0]])square([LEDGE_G[1]+.15-(SHELF[0][0]-.1),n[1]-n[0]]);   // pass the GPS-deck ledge
 translate([POSTS[0][0],POSTS[0][1]])circle(r=POST_D/2+.4);for(i=[0:PIN_N-1])translate(PILLARS[i])circle(d=PIN_D+.7);   // v80: 0.35 mm round the pins (was 0.2)
 translate(SLOT_A[0])square([SLOT_A[1][0]+1-SLOT_A[0][0],SLOT_A[1][1]-SLOT_A[0][1]]);translate(SLOT_B[0])square(SLOT_B[1]-SLOT_B[0]);}}
module shelf(){translate([0,0,SH_Z])linear_extrude(SH_T)shelf2d();}
module ledge_gps(){for(g=LEDGE_G_Y)hull(){translate([LEDGE_G[0]-.01,g[0],GD_Z-1.0])cube([LEDGE_G[1]-LEDGE_G[0]+.01,g[1]-g[0],1.0]);
 translate([LEDGE_G[0]-.01,g[0],GD_Z-1.0-(LEDGE_G[1]-LEDGE_G[0])])cube([.11,g[1]-g[0],.01]);}}
module deck2d(){difference(){translate(GDECK[0])offset(1)offset(-1)square(GDECK[1]-GDECK[0]);
 translate([POSTS[0][0],POSTS[0][1]])circle(r=POST_D/2+.4);translate(GD_SLOT[0])square(GD_SLOT[1]-GD_SLOT[0]);}}
module gd_leg(i){translate([GD_LEGS[i][0],GD_LEGS[i][1],Z2])cylinder(d=GD_LEG_D,h=GD_Z-Z2+.01);}
module deck(){translate([0,0,GD_Z])linear_extrude(GD_T)deck2d();for(i=[0:len(GD_LEGS)-1])gd_leg(i);}   // legs printed on the deck
module hood_inner(){translate([WALL+.1,WALL+.1,ZTOP-2])cube([DX[0]-WALL-.1+.01,HOOD[1]-1.0-WALL-.1,HOOD[2]-HOOD_ROOF-(ZTOP-2)]);
 translate([CHIM[0],HOOD[1]-1.1,ZTOP-2])cube([CHIM[1]-CHIM[0],CHIM[2]-(HOOD[1]-1.1),HOOD[2]-HOOD_ROOF-(ZTOP-2)]);}   // v79: cable chimney, also a notch in the lid
module hood_tile(){difference(){union(){intersection(){translate([0,0,H])rr(L,W,HOOD[2]-H,R);translate([0,0,H])cube([DX[0]-AXCLR-.1,HOOD[1],HOOD[2]-H]);}
  translate([CHIM[0]-CHIM_W,HOOD[1]-.01,H])cube([CHIM[1]-CHIM[0]+2*CHIM_W,CHIM[2]+CHIM_W-HOOD[1]+.01,HOOD[2]-H]);}hood_inner();}}
module journal_finger(){translate([BOSS_X+.2,AX[1]-1.4,AX[2]+JR+.3])cube([1.4,2.8,ZTOP-(AX[2]+JR+.3)+.01]);}
module lid(t=lid_type){union(){lid_plate(t);hood_tile();}}
module lid_plate(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);journal_finger();translate([WALL+.35,WALL+.35,ZTOP-1.2])difference(){rr(L-2*WALL-.7,W-2*WALL-.7,1.2,R-WALL);   // v76: lip 0.35 mm clear of the walls
   translate([1.2,1.2,-1])rr(L-2*WALL-3.1,W-2*WALL-3.1,3,max(.5,R-WALL-1.2));}}
 hood_inner();
 for(p=POSTS)translate([p[0],p[1],ZTOP-1.25])cylinder(r=POST_D/2+.35,h=1.25);   // v80: lip notched round the screw posts (it sat on them)
 translate([BRD_P[0]-.3,POSTS[1][1],ZTOP-1.3])cube([L-WALL+.01-(BRD_P[0]-.3),LIP_IN-POSTS[1][1],1.31]);   // v80: on to the wall and back to the post; v81: stops at the lip's inner edge (left a 0.65 mm strip)
 translate([WALL,HOOD[1]-1.2,ZTOP-1.3])cube([WALL+.35+1.3-WALL,POSTS[0][1]-(HOOD[1]-1.2),1.31]);   // v81: lip piece between the hood opening and the front-left post (0.5 mm)
 translate([KEYS[1][0],WALL-1,ZTOP-1.3])cube([L-WALL+.01-KEYS[1][0],POSTS[1][1]-(WALL-1),1.31]);   // v81: lip wedges beside key 2's hole
 translate([DX[0]-AXCLR-.1,-1,ZTOP-2])cube([BOSS_X+.1-(DX[0]-AXCLR-.1),AX[1]+DR+4,LID+4]);
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+2*KCAP_CLR,h=LID+4);
 if(t=="dev")translate([DEV_WIN[0],DEV_WIN[1],ZTOP-2])rr(DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1],LID+4,1.5);
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=LID_HOLE,h=LID+4);if(FASTEN=="insert")translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.9+i*2.8,KEYS[1][1]-2.5,H+1])cube([1.0,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();shelf();deck();lid(t);}
// ---- assembly: parts in the order they go in (README "Montaj sırası") ----
N_STEPS=19;
module part_n(i){if(i==1)erm();if(i==2)ppg();if(i==3)reg();if(i==4)sw();if(i==5)drv();if(i==6)bat();if(i==7)chg();if(i==8)acc();if(i==9)perf();if(i==10)shelf();
 if(i==11)ads();if(i==12)amp();if(i==13)conn();if(i==14)spk();if(i==15)deck();if(i==16){gpsm();gpsa();}if(i==17){servo();horn();drum(0);}if(i==18)keypcb();if(i==19){brd();mbj();}}
module up(){hull(){children();translate([0,0,40])children();}}       // the volume a part passes through when lowered from above
module sweep_n(i){if(i==17){up()box(SERVO_P,SERVO_S);up()axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);up()horn();
  up()axial(DX[0],DX[1],DR);up()axial(DX[1],JX[1],JR);}
 else if(i==4){up()box(SW_P,SW_S);up()sw_pins();up()sw_tails();}   // v79: each piece on its own (the hull of the L shape would fill its corner)
 else if(i==10)translate([0,0,SH_Z])linear_extrude(40)shelf2d();   // exact vertical sweep (the hull would fill the holes)
 else if(i==15){translate([0,0,GD_Z])linear_extrude(40)deck2d();for(j=[0:len(GD_LEGS)-1])up()gd_leg(j);}
 else if(i==18){translate([0,0,KPCB_P[2]])linear_extrude(40)kplate2d();up()kjoints();for(k=KEYS)up()translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]])cube([KSW[0],KSW[1],KPCB_S[2]+KSW[2]]);}
 else if(i==19){up()brd();up()mbj();}
 else up()part_n(i);}
SERVICE=[10,11,12,13,15,16,18,19];      // parts that must come out without removing anything else (once the parts resting on them are off)
function above(i)=i==10?[11,12,13,15,16]:(i==11||i==12||i==13)?[15,16]:i==15?[16]:[];
if(probe==1)pairs(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();spk();ppg();reg();drv();erm();servo();keypcb();sw();}
if(probe==2)intersection(){bodies();union(){base();shelf();deck();lid("dev");lid("closed");}}
if(probe==3)intersection(){drum_sweep();union(){bodies();case("closed");fpc();horn();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([USB_X-6.5,BRD_P[1]+BRD_S[1],USB_Z-3.25])cube([13,12,6.5]);union(){case("closed");wires();}}
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ads();acc();amp();perf();conn();gpsm();gpsa();mbj();spk();ppg();reg();drv();erm();servo();keypcb();sw();case("closed");horn();wires();}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([DEV_WIN[0]+.5,DEV_WIN[1]+.5,ZTOP-1.5])cube([DEV_WIN[2]-DEV_WIN[0]-1,DEV_WIN[3]-DEV_WIN[1]-1,10]);lid("dev");}   // dev lid open over board + bay
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-SW_LEV[0]/2,SW_P[2]+SW_S[2]/2-(SW_LEV[1]+SW_TRAVEL)/2])cube([8,SW_LEV[0],SW_LEV[1]+SW_TRAVEL]);case("closed");}   // the lever through its whole travel
if(probe==14)for(i=[-2:2])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}
if(probe==16)intersection(){translate(BAT_P-[0,0,.1])cube(BAT_S+[0,0,.2]);case("closed");}
if(probe==17)intersection(){journal_finger();union(){drum_sweep();bodies();base();}}
if(probe==18)intersection(){wires();union(){bodies();case("closed");drum_sweep();fpc();horn();}}       // wire channels are free
if(probe==19)intersection(){sweep_n(step);union(){base();for(j=[1:N_STEPS])if(j<step)part_n(j);}}       // step N drops in past the base and steps 1..N-1
if(probe==20)intersection(){sweep_n(step);union(){for(j=[1:N_STEPS])if(j!=step&&len(search(j,above(step)))==0)part_n(j);}}   // service: lifts out past everything else
// supports (these must NOT be empty): the part lowered 0.3 mm meets each support
if(probe==15)intersection(){translate([GPSA_P[0],GPSA_P[1],GPSA_P[2]+GPSA_S[2]+.01])cube([GPSA_S[0],GPSA_S[1],ZTOP-(GPSA_P[2]+GPSA_S[2])-.02]);
 union(){brd();mbj();bat();chg();ads();acc();amp();perf();conn();gpsm();spk();ppg();reg();drv();erm();servo();keypcb();sw();base();shelf();deck();wires();}}   // only the lid above the GPS patch
if(probe==21)intersection(){translate([0,0,-.3])shelf();ledge_left();}
if(probe==29)intersection(){translate([0,0,-.3])deck();ledge_gps();}
if(probe>=30&&probe<=32)intersection(){translate([0,0,-.3])gd_leg(probe-30);shelf();}
if(probe==33)intersection(){translate([0,0,-.3])gpsm();deck();}
if(probe>=22&&probe<=25)intersection(){translate([0,0,-.3])shelf();p=PILLARS[probe-22];translate([p[0],p[1],0])cylinder(d=PIL_D,h=SH_Z);}
if(probe==34)intersection(){translate([0,0,-.3])reg();ppg();}                    // v79: the front board rests on the PPG module
if(probe==35)for(dx=[-.9,.9])intersection(){translate([dx,0,0])drum_sweep();union(){bodies();case("closed");}}   // v79: servo + horn stack 0.9 mm shorter / taller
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
cut_y=0;   // v79: > 0 cuts every part of the assembly at this y (section view), each in its own colour
module cy(c){if(cut_y>0)difference(){children();color(c)translate([-20,-20,-5])cube([L+40,20+cut_y,H+30]);}else children();}
module assembly(){color([.25,.28,.32])cy([.25,.28,.32])base();color([.55,.6,.65])cy([.55,.6,.65])shelf();translate([0,0,explode])color([.30,.34,.38,.85])cy([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])cy([.95,.45,.1])keycaps();
 color([.18,.42,.70])cy([.18,.42,.70])drum(tilt);color([.1,.1,.1])cy([.1,.1,.1])camera(tilt);color([.9,.9,.9])cy([.9,.9,.9])horn();color([.85,.6,.2])cy([.85,.6,.2])fpc();
 color([.1,.35,.6])cy([.1,.35,.6])brd();color([.7,.7,.7])cy([.7,.7,.7])mbj();color([.8,.7,.2])cy([.8,.7,.2])bat();color([.15,.5,.8])cy([.15,.5,.8])chg();color([.5,.5,.1])cy([.5,.5,.1])ads();color([.5,.2,.6])cy([.5,.2,.6])acc();color([.1,.5,.2])cy([.1,.5,.2])amp();
 color([.6,.5,.3])cy([.6,.5,.3])perf();color([.9,.9,.2])cy([.9,.9,.2])conn();color([.55,.6,.65])cy([.55,.6,.65])deck();color([.2,.5,.2])cy([.2,.5,.2])gpsm();color([.8,.8,.75])cy([.8,.8,.75])gpsa();color([.2,.2,.2])cy([.2,.2,.2])spk();color([.3,.6,.9])cy([.3,.6,.9])ppg();color([.15,.55,.35])cy([.15,.55,.35])reg();color([.7,.45,.2])cy([.7,.45,.2])drv();color([.85,.25,.25])cy([.85,.25,.25])erm();
 color([.2,.3,.8])cy([.2,.3,.8])servo();color([.55,.6,.65])cy([.55,.6,.65])kplate();color([.9,.9,.9])cy([.9,.9,.9])kjoints();color([.1,.1,.1])cy([.1,.1,.1])for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);color([.9,.9,.9])cy([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="wires")color([1,.3,.3,.6])wires();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}

// ---- v76 tolerance scan: run with -D G=0.3 -D probe=50 -D step=i ----
module body_n(i){if(i==1)brd();if(i==2)bat();if(i==3)chg();if(i==4)ads();if(i==5)acc();if(i==6)amp();if(i==7)perf();if(i==8)conn();if(i==9)gpsm();if(i==10)gpsa();
 if(i==11)translate(SPK_P-[G,G,0])cube(SPK_S+[2*G,G,0]);if(i==12)ppg();if(i==13)erm();if(i==14)box(SERVO_P,SERVO_S);if(i==15)translate([0,0,KPCB_P[2]])linear_extrude(KPCB_S[2])kplate2d(G);if(i==16)translate(SW_P-[G,G,0])cube(SW_S+[G,2*G,0]);if(i==17)reg();if(i==18)drv();if(i==19)flanges(G);}   // speaker sits on its wall, switch lever through its wall
if(probe==50)intersection(){body_n(step);union(){base();shelf();deck();lid("closed");}}
// ---- v80: printed part against printed part ----
GP=0.3;   // printed-to-printed clearance that must stay open (both parts printed); v81: 0.2 -> 0.3
FL=0.35;FLH=0.2;   // v81: first layer (FLH thick) of a print face grown FL: ~0.2 mm spread plus the other part's error
if(probe==60)pairs(){base();shelf();deck();lid("closed");kplate();keycaps();drum(0);}   // as assembled, closed lid
if(probe==61)pairs(){base();shelf();deck();lid("dev");kplate();keycaps();drum(0);}      // development lid
if(probe==62)intersection(){translate([0,0,SH_Z+.01])linear_extrude(SH_T-.02)offset(delta=GP)shelf2d();base();}   // shelf edges, notches, pin holes
if(probe==63)intersection(){union(){translate([0,0,GD_Z+.01])linear_extrude(GD_T-.02)offset(delta=GP)deck2d();
 for(g=GD_LEGS)translate([g[0],g[1],Z2+.01])cylinder(d=GD_LEG_D+2*GP,h=GD_Z-Z2-.02);}union(){base();shelf();}}
if(probe==64)intersection(){translate([0,0,ZTOP-1.19])linear_extrude(1.18)offset(delta=GP)projection(cut=true)translate([0,0,-(ZTOP-.6)])lid_plate("closed");base();}   // lid lip
if(probe==65)intersection(){for(k=KEYS)translate([k[0],k[1],ZTOP-.5])cylinder(d=KCAP_D+2*GP,h=3);lid("closed");}   // cap shafts in their lid holes
if(probe==66)intersection(){translate([JX[0],AX[1],AX[2]])rotate([0,90,0])cylinder(r=JR+GP,h=JX[1]-JX[0]);boss();}   // drum journal in its U-slot
// ---- v81: after-print checks ----
module grow_band(z0,h,g){translate([0,0,z0])linear_extrude(h)offset(delta=g)projection(cut=true)translate([0,0,-(z0+h/2)])children();}   // a horizontal band of a part, grown sideways
if(probe==67)for(dx=[-.5,.5])for(dy=[-.5,.5])intersection(){translate([dx,dy,0])hood_tile();union(){servo();horn();drum_sweep();wires();bodies();}}   // hood glued 0.5 mm off
// probe 68: the printed case 0.5 % small in x and y; module STEP (grown G) moves with the surface it sits on: its centre, or for the
// speaker and the switch the wall they stand against, scales with the case. Run with -D G=0.15 -D probe=68 -D step=i.
SHR=.995;CEN=[L/2,W/2];
function ref(i)=i==1?BRD_P+BRD_S/2:i==2?BAT_P+BAT_S/2:i==3?CHG_P+CHG_S/2:i==4?ADS_P+ADS_S/2:i==5?ACC_P+ACC_S/2:i==6?AMP_P+AMP_S/2:i==7?PERF_P+PERF_S/2:
 i==8?CONN_P+CONN_S/2:i==9?GPSM_P+GPSM_S/2:i==10?GPSA_P+GPSA_S/2:i==11?[SPK_C[0],W-WALL]:i==12?PPG_P+PPG_S/2:i==13?ERM_C:i==14?SERVO_P+SERVO_S/2:
 i==15?KPCB_P+KPCB_S/2:i==16?[L-WALL,SW_P[1]+SW_S[1]/2]:i==17?REG_P+REG_S/2:i==18?DRV_P+DRV_S/2:(KEYS[0]+KEYS[1])/2;
if(probe==68)intersection(){r=ref(step);translate([(SHR-1)*(r[0]-CEN[0]),(SHR-1)*(r[1]-CEN[1]),0])body_n(step);
 translate([CEN[0],CEN[1],0])scale([SHR,SHR,1])translate([-CEN[0],-CEN[1],0])union(){base();shelf();deck();lid("closed");}}
if(probe==69)intersection(){union(){for(k=KEYS)translate([k[0],k[1],H-FLH])cylinder(d=KCAP_D+2*FL,h=FLH);for(p=POSTS)translate([p[0],p[1],H-FLH])cylinder(d=M2+2*EF,h=FLH);}lid("closed");}   // lid's first layer (its top) vs caps and the (steel) M2 screws
if(probe==70)intersection(){grow_band(SH_Z,FLH,FL)shelf();base();}                                  // shelf's first layer (its underside)
if(probe==71)intersection(){grow_band(GD_Z+GD_T-FLH,FLH,FL)deck();union(){base();shelf();}}        // GPS deck's first layer (its top)
if(probe==72)intersection(){grow_band(KPCB_P[2],FLH,FL)kplate();base();}                          // key plate's first layer (its underside)
if(probe==73)intersection(){grow_band(CAP_Z,FLH,FL)flanges();union(){base();lid("closed");}}       // key-cap flanges' first layer
if(probe==74)intersection(){for(a=[-45:15:45])about_axis(a)axial(DX[0],DX[0]+FLH,DR+FL);union(){bodies();case("closed");horn();}}   // drum's first layer (its servo end)
// v78: wire channels (red) in the cut-away assembly
// ---- v82: fit-test plate (print orientation, every sample from the case's own numbers) ----
module fit_test(){
 // A: lid sample (prints top down like the lid): key-cap hole and screw hole
 difference(){cube([24,12,LID]);translate([7,6,-1])cylinder(d=KCAP_D+2*KCAP_CLR,h=LID+2);translate([18.5,6,-1])cylinder(d=LID_HOLE,h=LID+2);}
 // B: screw post with its pilot hole, on a piece of floor
 translate([28,0,0]){cube([12,12,FLOOR]);translate([6,6,0])difference(){cylinder(d=POST_D,h=FLOOR+9);translate([0,0,FLOOR+9-HOLE[1]])cylinder(d=HOLE[0],h=HOLE[1]+1);}}
 // C: drum journal boss with its U-slot (as boss())
 translate([44,0,0]){cube([10,10,FLOOR]);translate([3.75,2,FLOOR-.01])difference(){cube([2.5,6,4+3.01]);
  translate([-1,3,4.01])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+JCLR);translate([-1,3-(JR+JCLR),4.01])cube([5,2*(JR+JCLR),10]);}}
 // D: drum end with the journal, standing as the drum prints
 translate([64,6,0]){cylinder(r=DR,h=2);cylinder(r=JR,h=2+JX[1]-JX[0]);}
 // E: pillar with its pin, F: shelf hole
 translate([76,0,0]){cube([8,8,FLOOR]);translate([4,4,0]){cylinder(d=PIL_D,h=FLOOR+3);cylinder(d=PIN_D,h=FLOOR+3+PIN_H);}}
 translate([88,0,0])difference(){cube([8,8,SH_T]);translate([4,4,-1])cylinder(d=PIN_D+.7,h=3);}
 // G: one strap lug with a piece of the case wall (the whole 22.5 mm slot, chamfered at the bed)
 translate([0,18,0]){translate([LUG_X,0,0])cube([WALL,STRAP_W+4,LUG_H]);difference(){cube([LUG_X+.01,STRAP_W+4,LUG_H]);
  translate([LUG_BAR,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);
  translate([LUG_BAR,2,0])hull(){translate([-CH,-CH,-.01])cube([STRAP_T+2*CH,STRAP_W+2*CH,.01]);translate([0,0,CH])cube([STRAP_T,STRAP_W,.01]);}}}
 // H: the USB-C hole in a piece of wall standing on a foot (its top is the same 13.8 mm bridge)
 translate([14,22,0]){cube([20,8,1.2]);translate([0,3,0])difference(){cube([20,WALL,1.5+7.2+USB_SAG+2]);translate([3.1,-1,1.5])cube([13.8,WALL+2,7.2+USB_SAG]);}}
 // I: the real key caps, J: the real key plate
 translate([38-KEYS[0][0]+KCAP_D/2+2,30-KEYS[0][1],-CAP_Z])keycaps();
 translate([60-KPCB_P[0],22-KPCB_P[1],-KPCB_P[2]])kplate();}
if(part=="fit_test")fit_test();
if(part=="wires_view"){color([.25,.28,.32])intersection(){base();translate([-10,-10,-1])cube([L+20,W+20,FLOOR+1.01]);}
 color([1,.15,.15])wires();color([.2,.3,.8,.35])servo();color([.1,.5,.2,.35])amp();color([.2,.2,.2,.5])spk();color([.9,.9,.2,.5])conn();
 color([.5,.2,.6,.35])acc();color([.3,.6,.9,.5])ppg();color([.6,.5,.3,.4])perf();color([.15,.55,.35,.5])reg();color([.7,.45,.2,.5])drv();color([.55,.6,.65,.5])gd_leg(1);color([.55,.6,.65,.5])kplate();}
// v80: the closed lid seen from below (lip notched round the four screw posts), the base's posts in grey
if(part=="lid_under")translate([0,W,H])rotate([180,0,0]){color([.35,.4,.45])lid_plate("closed");color([.6,.6,.6])intersection(){posts();translate([-1,-1,ZTOP-3])cube([L+2,W+2,3]);}}
