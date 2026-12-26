// v85 PoC case, MICROPHONE VARIANT (7 Dec 2026), from v82 rev8 (v82 itself is unchanged and stays the non-voice PoC).
// Firmware REHBER_POC_VOICE=1 (docs/architecture/TELEFONSUZ_AJAN.md §2, hardware/v10/research/poc-ses-ajani/): the
// ESP32-CAM has no free pin, so two parts come out and two go in:
// - OUT: the GY-NEO6MV2 GPS module (GPSM) and its 25 x 25 mm patch antenna (GPSA): frees GPIO13. Clock from Wi-Fi (SNTP).
// - OUT: the BC337 ERM driver beside the motor (old DRV, assembly step 9): frees GPIO12.
// - IN: DRV2605L haptic driver (Adafruit 2305, published 25.8 x 17.8 x 4.6 mm; I2C 0x5A on the shelf bus GPIO14/15),
//   flat on the GPS deck where the GPS module lay, 25.8 mm along Y (drv2605(), DRV2_*). It drives the ERM over I2C.
// - IN: PDM MEMS microphone breakout (Adafruit 3492, published 14.0 x 12.8 x 2.8 mm; CLK GPIO13, DAT GPIO12, SEL GND)
//   under the lid in the old antenna volume (mic(), MIC_*), held by a printed 3-sided RAIL POCKET hanging from the lid
//   (mic_holder(): two rails with 0.6 mm lips under the board's 12.8 mm edges and a back stop; the board, wires soldered
//   to its pads (assumed on the back 14.0 mm edge; they hang down between the lips), slides in from the open front (-Y)
//   end. It cannot slide out backwards: the lid's back lip hangs 1.2 mm, as deep as the gasket. A 1.2 mm closed-cell foam ring (gasket()) seals between the
//   mic top and the lid; a d 1.5 mm ACOUSTIC HOLE runs through the lid over the mic centre, with a 0.6 mm 45 deg chamfer
//   at the lid's top (its first layer, which spreads). Mic part position and port side are NOT published: the port is
//   assumed top-facing at the board centre (MIC_PORT_OFF) and must be checked on the real board.
// - The development lid gets the same pocket on a TONGUE (MIC_TONGUE) left in its window at the back-left (the window
//   loses that corner); the closed lid carries the pocket directly.
// - The second 470 uF boost capacitor (BST_CAP) keeps its place (Z 22.4) and now rests on the DRV2605L on a 0.3 mm
//   foam/Kapton spacer (cap_pad()) instead of on the GPS module.
// - New wire channels: WDRV (DRV2605L front edge -> WT3/WCAP: VIN, GND, SDA, SCL to the shelf I2C bus, and the ERM pair
//   coming up from WE/WF/WSV3/WT4), WDRV2 (along the DRV2605L's right side), WMIC1 (mic pads down from the lid) and
//   WMIC2 (on the deck behind the DRV2605L: mic wires and their service slack, on to WG1 -> deck slot -> MB joints).
//   The lid now has wires attached: the five mic wires need slack to lift the lid off.
// - Assembly: N_STEPS 23 -> 22 (no vibration driver; DRV2605L and the cap on its pad replace the GPS and the cap).
// - New probes 79..85 (cap pad on the DRV2605L, lid with mic lowered onto the case, mic clear of the moving drum/cable,
//   cap, adasup and 4524, mic slides out of its rails, sound path through the lid's first layer, mic on its lips in both
//   lids); probe 15 is now the acoustic path (was: only the lid above the GPS patch); probe 33 the DRV2605L on the deck;
//   probe 43 the cap on its pad; probe 12 the development window minus the mic tongue.
// ---- v82 rev8 header ----
// v82 PoC case (rev8): fixes for the 25 Nov 2026 review findings:
// 1. Battery retainer (bat_ret()): a flat 1.2 mm PETG bar (Z 7.1..8.3, 0.3 mm above the cell) slides under the rear board
//    ledge and into a closed-top slot in the front board rail, hard-stopping cell lift at +0.7 mm (1.4 mm clear of MB
//    underside joints). WU is split into WU_L / WU_D / WU_T around the retainer so board wires stay clear of the cell.
// 2. Camera extension FFC 40 -> 70 mm A-type (Connfly DS1057-03-5J24W4L8701A, 8 mm stiffeners, 4 mm strips): 40 mm could not
//    keep its stiffeners flat across the 14.0 mm socket gap. The 70 mm cable leaves 4524 (+Y, 5 mm exposed stiffener flat),
//    loops 180 deg over the 4524 (Z 27.50 -> 28.65 -> 29.80), shifts 13.25 mm right via two 45 deg folds (4 flips = even:
//    pin 1 stays pin 1), ramps down past the microSD cage, and enters the socket flat at exact SOCK[2] = 25.50 mm.
// 3. Assembly order: MB + wires + battery + battery retainer go in first; front-strip modules and sensors are soldered
//    outside the case BEFORE gluing/taping (Montaj 4 -> 4b reordered, N_STEPS=23).
// 4. Slicer end G-code (REHBER-PETG-0.4mm.ini): M140 S0 added to turn off the 80 C heated bed after printing.
// 5. Fit-test coupon (fit_test() E): pillar sample includes the 0.4 mm PIL_FLARE shoulder (d 2.30 mm) matching base().
// 6. Optional FASTEN="insert": stepped d 2.4 x 8.5 mm M2 clearance bore added below the d 3.2 x 4.2 mm insert pocket
//    (base + fit-test) so M2 x 8 screws (6.4 mm past lid) clear by 2.1 mm instead of bottoming at 4.2 mm (probe 52).
// ---- v82 rev6-rev7 header ----
// v82 PoC case (rev6): fixes for the 25 Nov 2026 review (rev5 could not be assembled as drawn):
// 1. The keyed 2x5 header pair is GONE. Lying on the shelf it could not be mated in place (6 mm of pin travel ran into the
//    PAM8403 in front or the wall/speaker/post 4 behind), the wires on its front tails had 0.6 mm to the PAM8403, and the GPS
//    deck covered it. The nine board wires are now soldered from the MB's underside straight to the modules. The MB (mb(), with
//    its wires) goes in right after the cell; the ESP32-CAM (esp()) plugs onto it last and is the service part. The free shelf
//    space is a channel for the wires' service slack (WH).
// 2. Camera extension FFC 100 -> 40 mm (rev7; Ozdisan DS1057-03-5J24W4L6-40-1A, 70 mm ...L8701A as the spare). The 100 mm
//    cable's 64 mm excess needed 5-6 layers (4.5-5.9 mm with r 0.5 mm bends) under 4.95 mm of lid room.
//    rev7: the ESP32-CAM camera socket opens to the FRONT (microSD end): the camera normally lies on the microSD slot and its
//    tail runs straight into the socket (shop photos and the Random Nerd Tutorials drawing, scaled by the 2.54 mm pins: mouth
//    23.5 mm from the front edge, not 22). So the FFC goes out of the 4524 (+Y), two 45 deg folds right behind it shift it
//    13.25 mm right (a 12.5 mm band, 2 face flips: pin 1 stays pin 1 with an A-type cable), and it enters the socket from the
//    front. The 4524 moves 0.8 mm forward (front 0.8 mm over the board edge) so the band clears the mouth by 1.3 mm.
//    Path 34.3 mm: 40 mm leaves 5.7 mm (one small Z-fold), 70 mm leaves 35.7 mm (a Z-fold in each lane of the band).
// 3. Shelf supports: pinned pillars 1, 2 widen 0.15 mm at the top, so the shelf rests on a 0.2 mm ring (was 0.05 mm
//    round its 1.9 mm pin holes); new pillar 5 under GPS-deck leg 1 (that leg stood on an unsupported part of the shelf).
// 4. Reported size: OUTER echoes the outside with strap lugs and hood (81.6 x 63 x 37.5 mm); the body stays 70 x 63 x 33.
// ---- v82 rev5 header ----
// v82 PoC case (rev5): production-audit fixes over rev4:
// 1. Adafruit 4524 carrier pedestal (ada_sup): printed PETG column+ledge on GPS deck supporting the 8.9 mm overhang flush with ESP32-CAM top (Z=26.4), plus explicit 2-pleat 100 mm FFC S-fold envelope (Z=26.45..29.45, +1.95 mm under lid; probes 42,44,45,75,76).
// 2. Second 470 uF 16V buffer cap (BST_CAP, Ø8x12 mm) modeled on Kapton-insulated GPSM front (+2.0 mm front of GPSA, +1.0 mm under lid; probe 43) + hard caliper gate on 5V mini step-up (<=10.5x11.8x6.2 mm; 20x20 / 26x18 boards do NOT fit without CAD resize).
// 3. Keyed 2x5 harness connector (CONN_S=[12.7,15.4,5.1]): 15.4 mm mated axis along Y (8.5 F + 2.5 M + 2x2.0 trimmed/heat-shrunk tails = 15.0 mm) with Pin 2 mechanical key; SLOT_A, GD_SLOT & GD_LEG 2 adjusted over Pillar 4.
// 4. Full main-network wire connectivity: WCHG (TP4056), WADS (ADS1115), and WCAP (BST_CAP) added to WIRES & TERMS (all main parts checked against main network only).
// 5. Screw-post pilot depth PILOT=[1.7,8.5] (2.1 mm clearance w/ lid, 0.5 mm even w/o lid) + fit-test post height FLOOR+10.5.
// v82 PoC case (rev4): five mechanical/BOM audit issues fixed:
// 1. Left-back screw post pilot hole (Post 2 at [2.8, 60.2]): post_holes() now subtracted in base() AFTER union() with shell(ZTOP) so rounded inner corner cannot fill the Ø1.7 mm bore (probe 40).
// 2. True Adafruit 4524 dims (18.3 x 10.3 x 2.0 mm; 13.0 mm unlocked ears) + GPSA shifted to [5.0, 30.5, 22.2] (+1.60 mm X clear even with ears open, probe 41).
// 3. Exact 2-segment camera cable math echoed: short OV2640 tail (~21 mm est, 12.5 mm wide) + 100 mm A-Type FFC via Adafruit 4524 (no obsolete 64 mm check).
// 4. Robotistan 5 V mini step-up: marked (est), 3 straight header pins underneath must be desoldered (vendor 20x20 mm image label conflicts with 2.54 mm pin pitch ~10.5x11 mm PCB), envelope [10.5, 11.8, 6.2].
// 5. SG90 body length updated to 23.1 mm (Direnc.net) & vertical journal room enlarged to +/-0.75 mm (JV_DROP=0.40 mm in U-slot & fit_test; journal_finger bottom +0.45 mm), checked at dz=+/-0.65 mm (probe 39).
// v82 PoC case: v81 SLICED with PrusaSlicer 2.9.2 (v81 itself is unchanged). Its support-spot check flagged the DRUM:
// "floating bridge anchors, loose extrusions". The drum prints standing, so the end wall away from the bed is a round 10.8 mm
// bridge over the drum's hollow; PrusaSlicer flags a bridge that size (a plain closed hollow cylinder of 10.8 mm does it too;
// 8.8 mm does not). A 1.2 mm 45 deg chamfer under that end wall makes it 8.4 mm; the camera stays 0.8 mm clear of it.
// Also the camera-cable slot in the drum's back wall (13.0 mm, 0.5 mm longer than the 12.5 mm hollow) ran 0.25 mm into that
// bridge; it now runs from 0.5 mm into the end wall on the bed to the hollow's far end, where the chamfer ends: same 13 mm.
// New: part="fit_test", a 30-minute plate of samples made from the same numbers as the case (lid key-cap and screw holes,
// a screw post, the journal boss and the drum journal, a pillar pin and the shelf hole, a strap lug, the USB-C hole, and the
// real key caps and key plate), to try every fit before the 3.7 h base.
// v82 PoC case (rev2): five review findings fixed:
// 1. GPS deck: proper 180-deg X rotation (det=+1) replaces mirror([0,0,1]) so printed legs, post notch and wire slot match assembly.
// 2. Battery switch: IC206 lever modeled in sw(); sweep_n(4) models drop-left-5mm then slide-right-into-slot L-path.
// 3. Camera FPC slot: drum slot symmetric +/-0.40 mm clearance around 12.5 mm cable (DEND_BED=DEND_FAR=0.8), plus moving FPC across -45..+45 deg.
// 4. Servo 5V boost: Pololu U1V10F5 (BST) modeled on top of front regulator board (REG height trimmed to 10.1 mm, 0.7 mm clear under drum). (rev4: the Robotistan mini step-up replaced it; see BST_S.)
// 5. Compact build plate (in print_check_poc82.py) fits 200 x 200 mm bed with 6 mm skirt; elefant_foot_compensation=0.1 mm in INI.
// ---- v82 header ----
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
AX=[0,9,H+.5-6.5];JCLR=.35;JV_DROP=.40;JVCLR=JCLR+JV_DROP;   // U-slot lateral clearance 0.35 mm; vertical clearance +/-0.75 mm (Direnc.net SG90 23.1 mm & gluing margin)
   // drum top 0.5 mm above the lid, as before
DR=6.5;DWALL=1.1;JR=1.5;DCH=1.2;   // v82: DCH, chamfer under the drum's far end wall: its bridge (it prints standing) 10.8 -> 8.4 mm

CAM=[8.5,8.5,5.5];FOV=20;VIEW=[[-45,FOV],[45,FOV],[0,FOV]];
FPC_W=12.5;   // v79: (src) 24 contacts x 0.5 mm at the socket end, which must pass the drum slot; the cable body is ~9 mm (set photo)
// ---- SG90 (v71) ----
SG_H=22.7;SG_TOWER=4.0;SG_W=12.2;SG_L=23.1;SG_SHAFT=6.1;   // (src, Direnc.net SG90) 23.1 x 12.2 x 29 mm; SERVO_P[2]+SG_L invariant so HOOD unchanged
SERVO_P=[WALL+.9,AX[1]-SG_W/2,AX[2]-(SG_L-SG_SHAFT)];SERVO_S=[SG_H+SG_TOWER,SG_W,SG_L];
SG_STACK=31.0;   // v79: (src, SG90 drawing) servo base to the top of the horn; (est) clones differ, measure
AXCLR=1.0;BOSS_X=49.2;   // drum end play at each end; the journal boss stays where it was
DX=[SERVO_P[0]+SG_STACK,BOSS_X-AXCLR];JX=[DX[1],51.0];
DEND_BED=0.8;DEND_FAR=0.8;SLOT_X0=DX[0]+.4;SLOT_X1=DX[1]-DEND_FAR;SLOT_W=SLOT_X1-SLOT_X0;CAM_X=(SLOT_X0+SLOT_X1)/2;   // +/-0.40 mm symmetric clearance around 12.5 mm FPC
HORN_R=6.0;HOOD_ROOF=1.2;HOOD_CAB=3.2;   // v79: room above the servo's upper end face for its cable to turn
HOOD=[0,17.4,SERVO_P[2]+SG_L+HOOD_CAB+HOOD_ROOF];CHIM=[6.0,11.5,17.6];CHIM_W=1.0;   // cable chimney behind the servo: x0, x1, back
// ---- board: ESP32-CAM on ESP32-CAM-MB, lengthwise, camera socket end at the front (v72) ----
BRD_P=[40.5,19.4,10.4];   // v76: 0.7 mm from the right wall
BRD_S=[27,40.5,16];      // (src) 27 x 40.5 footprint; (est) 16 mm stack
MB_H=10.1;   // rev6: (est) ESP32-CAM-MB 1.6 mm board + 8.5 mm female headers; the ESP32-CAM plugs in on top of that
BTOP=BRD_P[2]+BRD_S[2];SOCK_IN=23.5;   // rev7: camera socket mouth 23.5 mm in from the front (microSD) edge and OPENING TO THE FRONT (RNT drawing scaled by the 2.54 mm pins; shop photos)
SOCK=[BRD_P[0]+BRD_S[0]/2,BRD_P[1]+SOCK_IN,BTOP-.9];
USB_X=BRD_P[0]+BRD_S[0]/2;USB_Z=BRD_P[2]+2.6;   // (est) MB Micro-USB socket centre: measure (the hole takes +/-0.40 mm sideways)
RAIL_F=[19.6,20.8];LEDGE_Y=58.7;LEDGE_Z=8.4;
BR_X=[48.5,60.5];BR_TX=[50.5,58.5];BR_SX=[50.1,58.9];BR_Y=[19.7,59.7];BR_BY=[21.4,57.1];BR_Z=[7.1,8.3];BR_SZ=[6.8,8.7];BR_DY=1.3;   // rev8: printed battery retainer & rail/ledge slot bounds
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
// rev6: no harness connector here any more (the 2x5 pair could not be mated in place); this space is wire channel WH
SHELF=[[2.3,19.2],[39.6,56.6]];   // front edge behind the camera cable
                   // x0,y0 / x1,y1
PILLARS=[[21.7,30],[21.7,50],[38.2,39.9],[38.2,55.5],[12.0,20.9]];PIL_D=2.0;PIN_D=1.2;PIN_H=1.0;PIN_N=2;PIL_FLARE=.15;   // rev6: pillar 5 under GPS-deck leg 1; pinned pillars widen PIL_FLARE at the top (the shelf sat on a 0.05 mm ring)
     // v81: pins on pillars 1, 2 only (3, 4 left 0.15..0.45 mm walls round their holes)
LEDGE_L=[1.8,3.0,30,48];   // v75: middle of the wall only; the GPS-deck ledge uses both ends above it
                          // left-wall shelf ledge: x0,x1,y0,y1 (top at SH_Z)
SLOT_A=[[37.2,41.2],[39.7,53.4]];SLOT_B=[[3.0,51.0],[20.4,56.8]];   // v82 rev5: SLOT_A shifted right & shortened (3.2 mm bridge to GD_LEG 2); rev6: board wires up to WH
   // wire openings in the shelf
// ---- level 3: GPS deck and GPS ----
GD_Z=16.0;GD_T=1.2;GDECK=[[2.3,19.7],[39.4,56.6]];GD_SLOT=[[34.0,44.0],[39.6,53.0]];   // v82 rev5: deck extended to X=39.4 for GD_LEG 2 over Pillar 4

GD_LEGS=[[12.0,20.9],[21.7,52.5],[38.3,55.5]];GD_LEG_D=2.0;LEDGE_G=[1.8,3.0];LEDGE_G_Y=[[23,29],[49,56]];   // GPS-deck ledge segments; the shelf has notches here so it passes them
SH_NOTCH=[[22.5,29.6],[48.4,56.7]];
// v85: no GPS (GPSM / GPSA gone). In their place (hardware/v10/research/poc-ses-ajani/fit.json):
DRV2_S=[17.8,25.8,4.6];DRV2_M=.3;   // (src, Adafruit 2305 page) DRV2605L breakout, 25.8 mm along Y; M: wire/solder margin per side and on top
DRV2_P=[8.0,21.0,GD_Z+GD_T];DRV2_E=[DRV2_S[0]+2*DRV2_M,DRV2_S[1]+2*DRV2_M,DRV2_S[2]+DRV2_M];   // envelope 18.4 x 26.4 x 4.9 flat on the deck (Z 17.2..22.1)
DRV2_B=[DRV2_P[0]+DRV2_M,DRV2_P[1]+DRV2_M];   // the board's own outline (published size) inside the envelope
CAP_PAD=.3;   // foam/Kapton spacer between the DRV2605L and the 470 uF cap
MIC_S=[14.0,12.8,2.8];   // (src, Adafruit 3492 page) PDM mic breakout incl. the mic; mic part, port side and pad edge NOT published: measure
MIC_GASKET=1.2;MIC_GK=[3.5,2.0];   // closed-cell foam ring (OD, ID) between the mic top and the lid underside (1.5 mm foam pressed to 1.2)
MIC_P=[9.3,38.3,ZTOP-MIC_GASKET-MIC_S[2]];   // board underside at Z 27.4, top 30.2 (fit.json envelope X 9.0..23.6, Y 38.0..51.4 = board + 0.3 mm)
MIC_PORT_OFF=[0,0];   // (est) mic port from the board centre: the mic is assumed centred; measure and set, the hole follows
MIC_PORT=[MIC_P[0]+MIC_S[0]/2+MIC_PORT_OFF[0],MIC_P[1]+MIC_S[1]/2+MIC_PORT_OFF[1]];
MIC_HOLE_D=1.5;MIC_HOLE_CH=.6;MIC_PATH_D=.4;MIC_ALIGN=.5;   // acoustic hole, its 45 deg chamfer at the lid top; probe: a 0.4 mm sound path 0.5 mm off the port
MIC_CLR=.3;MIC_RAIL_T=1.2;MIC_LIP=[.6,1.0];   // board in its pocket (as every printed-part fit); rail wall; lip under the board's 12.8 mm edges: width, thickness
MIC_PADS=[1.0,2.2,1.0];   // (est) 5 pads (3V GND SEL CLK DAT) along the back 14.0 mm edge: joints inset from the ends, strip depth, height under the board
MIC_HX=[MIC_P[0]-MIC_CLR-MIC_RAIL_T,MIC_P[0]+MIC_S[0]+MIC_CLR+MIC_RAIL_T];   // holder outside X 7.8..24.8
MIC_HY=[MIC_P[1]-MIC_CLR,MIC_P[1]+MIC_S[1]+MIC_CLR+MIC_RAIL_T];              // holder Y 38.0..52.6: open at the front, back stop behind the pad strip
MIC_HZ=MIC_P[2]-MIC_LIP[1];                                                   // holder bottom Z 26.4
MIC_TONGUE=[[0,MIC_HY[0]-1.0],[MIC_HX[1]+1.0,W]];   // development lid: the back-left corner of its window kept as a tongue for the pocket
SPK_P=[6,W-WALL-4,2];SPK_S=[20,4,14];
SPK_C=[SPK_P[0]+SPK_S[0]/2,W-WALL,SPK_P[2]+SPK_S[2]/2];
// ---- front strip (v71) ----
PPG_P=[26.35,1.55,FLOOR];PPG_S=[20.6,15.5,4.5];PPG_WIN=[8,7.2];   // v77: (src, shop photo) Alkatronik MAX30102 20.6 x 15.5; 3 mm board + joints/wires; sensor face down
PPG_WALL=1.2;   // front wall thinned to 1.2 mm behind the sensor
REG_P=[30.4,2.2,PPG_P[2]+PPG_S[2]+.2];REG_S=[18.0,13.6,6.2];REG_CAP_P=[40.5,2.2,REG_P[2]+REG_S[2]-.01];REG_CAP_S=[7.9,13.6,3.61];   // front board (7 x 5 holes): TPS7333 (6.2 mm) + lying 470 uF on right (9.8 mm)
BST_P=[29.75,4.0,REG_P[2]+REG_S[2]+.2];BST_S=[10.5,11.8,6.2];   // (est) Robotistan 5V mini step-up (desolder 3 pins; hard ceiling <=10.5x11.8x6.2 mm — 20x20 / 26x18 boards do NOT fit w/o CAD resize; caliper gate before printing!)
BST_CAP_P=[15.0,20.5,DRV2_P[2]+DRV2_E[2]+CAP_PAD];BST_CAP_S=[12.0,8.0,8.0];   // 2nd 470 uF 16V (Ø8x12 mm) for 5V step-up output; v85: on a 0.3 mm spacer on the DRV2605L (Z 22.4 as in v82, 1.0 mm under the lid)
CAP_PAD_P=[BST_CAP_P[0],max(BST_CAP_P[1],DRV2_B[1]),DRV2_P[2]+DRV2_E[2]];CAP_PAD_S=[min(BST_CAP_P[0]+BST_CAP_S[0],DRV2_B[0]+DRV2_S[0])-CAP_PAD_P[0],BST_CAP_P[1]+BST_CAP_S[1]-CAP_PAD_P[1],CAP_PAD];   // under the cap, over the board itself
CAP_ON_DRV=CAP_PAD_S[0]*CAP_PAD_S[1]/(BST_CAP_S[0]*BST_CAP_S[1]);   // share of the cap's footprint over the DRV2605L board (published outline, not the envelope)
CAP_ON_DRV_ENV=(min(BST_CAP_P[0]+BST_CAP_S[0],DRV2_P[0]+DRV2_E[0])-max(BST_CAP_P[0],DRV2_P[0]))*(min(BST_CAP_P[1]+BST_CAP_S[1],DRV2_P[1]+DRV2_E[1])-max(BST_CAP_P[1],DRV2_P[1]))/(BST_CAP_S[0]*BST_CAP_S[1]);
CAP_AXIS_ON_DRV=(min(BST_CAP_P[0]+BST_CAP_S[0],DRV2_B[0]+DRV2_S[0])-BST_CAP_P[0])/BST_CAP_S[0];   // share of the lying cap's bottom line (Y 24.5) over the board
// v85: the v79 BC337 vibration driver (DRV_P) is gone: the DRV2605L drives the ERM over I2C
ERM_C=[57.5,9.4];   // v74: 0.9 mm back so it drops in past the key-board front ledge
ERM_D=10;ERM_H=3;
KPCB_P=[52.2,3.2,H-9.5];   // v76: 0.3 mm forward, 0.4 mm clear of the back-right screw post
   // key board follows the lid (caps unchanged)
KPCB_S=[15.2,11.0,1.6];KEYS=[[55,9.0],[64,9.0]];KCAP_D=7.2;KCAP_CLR=.4;EF=.2;CH=.4;   // v81: caps 7.6 -> 7.2 mm, holes 0.4 mm round them (was 0.3): the lid between the two holes stays 1.0 mm
   // (0.6 with 7.6 mm caps). EF: first-layer spread; CH: chamfer at the bed on the strap slots
KSW=[6,6,5];KJ_H=1.5;   // v77: PRINTED key plate (notched round the screw post)
KLEG=[2.25,3.25];KFL=[4.8,1.0];FL_CLR=[.45,.5];   // v79: flange clear of the lid finger / the screw posts (.45: its flat is not tangent to the cap cylinder)   // 6 x 6 tact legs at +/-2.25 (x) and +/-3.25 (y); cap flange r 4.8 x 1.0 under the lid (hole r 4.1)
KPOST=[52.9,14.6];KPOST_D=2.2;KPOST2=[62.6,14.6];   // v77: both posts 0.7 mm back, clear of the key legs and the switch

SW_P=[61.8,4.35,5.0];SW_S=[6.4,5.7,10.5];SW_TRAVEL=2.4;SW_LEV=[2.6,3.5];SW_LEV_L=4.6;SW_TAIL=3.2;SW_INSERT_DX=5.0;   // IC206 lever + 5 mm left drop before sliding right into wall slot
   // v77: (src) IC206 10.5 x 5.7 x 10 (10 = 5.6 body + 4.6 lever); stands on end (slides up/down), lever into the wall,
   // above the motor, behind the case's rounded inner corner and the key-plate ledge

POSTS=[[2.8,19.8],[66.3,16.2],[2.8,W-2.8],[37.5,W-2.8]];POST_D=5.2;
INSERT=[3.2,4.2];INSERT_CLR=[2.4,8.5];FASTEN="screw";PILOT=[1.7,8.5];LID_HOLE=2.6;M2=2.0;   // v82 rev8: optional insert adds 8.5 mm stepped M2 clearance bore (2.1 mm clear w/ lid); screw mode pilot 8.5 mm

STRAP_W=22.5;STRAP_T=2.5;LUG_H=5;LUG_BAR=2.0;LUG_IN=1.3;LUG_X=LUG_BAR+STRAP_T+LUG_IN;   // v81: outer bar 1.2 x 4 -> 2.0 x 5 mm

DEV_WIN=[6.0,19.8,63.5,57.0];                     // development lid: one window over the board and the whole bay
// ---- wire channels (each is free space a wire bundle can use) ----
WIRES=[[[39.5,17.4,FLOOR],[41.4,57.0,8.9]],      // WL: bay <-> under-board, between the bay and the cell (clear of the front rail)
 [[41.4,21.5,7.8],[48.1,57.0,8.85]],             // WU_L (rev8): under-MB left of battery retainer, joins WL
 [[43.4,21.5,8.35],[48.1,57.0,10.35]],            // WU_D (rev8): step up clear of left mbj() and bat_ret()
 [[43.4,21.5,8.85],[64.6,57.0,10.35]],            // WU_T (rev8): above bat_ret() even at its slot ceiling (Z<=8.70), between mbj() rows, below mb() (Z>=10.40)
 [[39.5,17.4,FLOOR],[62.5,19.4,8.5]],             // WF: front strip <-> bay (v77: behind the PPG sensor)
 [[58.5,14.5,FLOOR],[61.2,17.5,KPCB_P[2]-.1]],    // WD: key board, switch, motor down to WF (v76: 1 mm left, clear of post 2)
 [[58.0,4.6,5.0],[60.3,14.6,12.0]],               // WS: switch pins over to WD (under the key board, clear of post 2)
 [[55.0,14.5,FLOOR],[60.0,17.5,4.0]],             // WE: vibration motor to WF
 [[6.0,54.0,Z2],[23.0,57.1,15.9]],                // WSP: speaker cable behind the ADS1115
 [[22.75,40.45,Z2+.05],[24.15,54.05,15.4]],       // WSP2 (v78): on to the PAM8403, between the GPS-deck leg and channel WH
 [[37.3,41.2,Z1+.1],[39.6,53.3,Z2TOP]],           // WA: through shelf slot A, layer 1 <-> 2x5 connector
 [[32.1,44.0,GD_Z+GD_T+.05],[39.2,55.0,GD_Z+GD_T+4]],   // WG1: along the deck to its slot (v85: the mic wires, was the GPS pins)
 [[37.3,44.2,Z2TOP-.1],[39.2,52.8,GD_Z+GD_T+.1]],    // WG2: down through the deck slot to the connector
 [[6.0,6.5,SERVO_P[2]-4.5],[10.5,16.7,SERVO_P[2]-.05]],   // WSV (v77): servo cable trough under the servo, out through the cradle's back wall
 [[6.0,16.7,SERVO_P[2]-4.5],[10.5,19.0,12.0]],            // WSV2: up behind the cradle, in front of the shelf
 [[10.4,16.8,8.6],[41.4,19.1,12.0]],                     // WSV3 (v78): along the shelf front, above the MPU6050, to WL
 [[55.0,12.9,KPCB_P[2]-1.6],[61.2,14.6,KPCB_P[2]-.05]], // WK (v78): key-switch joints under the plate, back to WD
 [[4.0,7.0,SERVO_P[2]+SG_L+.1],[11.4,15.8,HOOD[2]-HOOD_ROOF-.1]],        // WT1 (v79): servo cable over the servo's upper end face, under the hood
   // v81: 0.6 mm (was 0.1) from the hood's back wall, so a hood glued 0.5 mm off does not pinch the cable (probe 67)
 [[CHIM[0]+.6,SERVO_P[1]+SERVO_S[1]+.1,ZTOP-1.9],[CHIM[1]-.6,CHIM[2]-.6,HOOD[2]-HOOD_ROOF-.1]],   // WT2: down the chimney, through the lid (v81: 0.6 mm from its walls)
 [[CHIM[0]+.1,15.5,16.7],[CHIM[1]-.1,19.0,ZTOP-1.9]],                    // WT3: behind the servo, above the cradle
 [[6.1,16.7,12.0],[10.5,19.0,16.7]],                                     // WT4: on down to WSV2 / WSV3
 [[39.5,REG_P[1]+REG_S[1],REG_P[2]],[REG_P[0]+REG_S[0],17.4,19.0]],      // WR: front board & 5V mini boost up to Z=19.0 down to WF
 [[13.3,19.0,FLOOR+.05],[22.8,22.7,8.9]],                                // WCHG (v82 rev5): TP4056 front -> WSV3 (rev6: starts right of pillar 5)
 [[13.2,19.0,Z2+.05],[20.8,22.7,15.5]],                                  // WADS (v82 rev5): ADS1115 front -> WSV3
 [[11.3,17.5,22.3],[14.9,21.5,26.5]],                                    // WCAP (v82 rev5): 2nd 470 uF cap -> WT3 (rev6: wired across the servo leads there)
 [[24.2,41.0,Z2+.05],[37.2,56.4,15.4]],                                   // WH (rev6): board wires and their service slack on the shelf (the old connector space), WA <-> WSP2 side
 [[8.0,17.5,GD_Z+GD_T+.05],[14.9,DRV2_P[1],22.3]],                         // WDRV (v85): DRV2605L front edge over the deck edge to WT3/WCAP: VIN GND SDA SCL to the shelf I2C bus, ERM pair up from WE/WF/WSV3/WT4
 [[DRV2_P[0]+DRV2_E[0]+.2,DRV2_P[1],GD_Z+GD_T+.05],[32.2,47.8,21.5]],      // WDRV2 (v85): along the DRV2605L's right side (its pad edges are not published)
 [[MIC_P[0]+MIC_PADS[0]-.3,47.6,21.45],[MIC_P[0]+MIC_S[0]-MIC_PADS[0]+.3,MIC_P[1]+MIC_S[1]+2.3,MIC_P[2]-MIC_PADS[2]-.05]],   // WMIC1 (v85): mic pads down from the lid, between the rail lips, behind the DRV2605L
 [[8.0,47.6,GD_Z+GD_T+.05],[32.2,55.4,21.5]]];                             // WMIC2 (v85): on the deck behind the DRV2605L (mic wires + their lid slack) to WG1 -> deck slot
WIRE_NAMES=["WL","WU_L","WU_D","WU_T","WF","WD","WS","WE","WSP","WSP2","WA","WG1","WG2","WSV","WSV2","WSV3","WK","WT1","WT2","WT3","WT4","WR","WCHG","WADS","WCAP","WH","WDRV","WDRV2","WMIC1","WMIC2"];
// what each channel must reach (module boxes: min, max), for the connectivity check
TERMS=[["servo",SERVO_P,SERVO_P+SERVO_S],["speaker",SPK_P,SPK_P+SPK_S],["PAM8403",AMP_P,AMP_P+AMP_S],
 ["vibration motor",[ERM_C[0]-ERM_D/2,ERM_C[1]-ERM_D/2,FLOOR],[ERM_C[0]+ERM_D/2,ERM_C[1]+ERM_D/2,FLOOR+ERM_H]],
 ["switch pins",[SW_P[0]-1.2,SW_P[1],SW_P[2]],SW_P+SW_S],["key-switch joints",[KEYS[0][0]-KLEG[0]-.6,KEYS[0][1]-KLEG[1]-.6,KPCB_P[2]-KJ_H],[KEYS[1][0]+KLEG[0]+.6,KEYS[1][1]+KLEG[1]+.6,KPCB_P[2]]],
 ["PPG sensor",PPG_P,PPG_P+PPG_S],["MB header joints",[BRD_P[0]+.3,BRD_P[1]+1.5,BRD_P[2]-MBJ_H],[BRD_P[0]+BRD_S[0]-.3,BRD_P[1]+BRD_S[1]-1.5,BRD_P[2]]],
 ["DRV2605L",DRV2_P,DRV2_P+DRV2_E],["PDM mic",[MIC_P[0],MIC_P[1],MIC_P[2]-MIC_PADS[2]],MIC_P+MIC_S],["perfboard",PERF_P,PERF_P+PERF_S],["MPU6050",ACC_P,ACC_P+ACC_S],
 ["TP4056",CHG_P,CHG_P+CHG_S],["ADS1115",ADS_P,ADS_P+ADS_S],["5V boost 470uF cap",BST_CAP_P,BST_CAP_P+BST_CAP_S],
 ["front regulator board",REG_P,REG_P+[18.0,13.6,9.8]],["5V servo boost",BST_P,BST_P+BST_S]];   // v85: no GPS module, no BC337 vibration driver
echo(WIRES=WIRES,WIRE_NAMES=WIRE_NAMES,TERMS=TERMS);
echo(OUTER=[L+2*LUG_X,W,HOOD[2]]);   // rev6: outside with strap lugs and hood
module rr(w,l,h,r){linear_extrude(h)translate([r,r])offset(r)square([w-2*r,l-2*r]);}
module axial(x0,x1,r){translate([x0,AX[1],AX[2]])rotate([0,90,0])cylinder(r=r,h=x1-x0);}
module about_axis(a){translate([0,AX[1],AX[2]])rotate([a,0,0])translate([0,-AX[1],-AX[2]])children();}
module box(p,s){translate(p-[G,G,0])cube(s+[2*G,2*G,0]);}
module boxp(a,b){translate(a)cube(b-a);}
module mb(){box(BRD_P,[BRD_S[0],BRD_S[1],MB_H]);}            // rev6: ESP32-CAM-MB with its female headers (wired in, goes in after the cell)
module esp(){box(BRD_P+[0,0,MB_H],[BRD_S[0],BRD_S[1],BRD_S[2]-MB_H]);}   // rev6: ESP32-CAM, plugs onto the MB (the service part)
module brd(){mb();esp();}
module mbj(){for(x=[BRD_P[0]+.3,BRD_P[0]+BRD_S[0]-2.8])translate([x,BRD_P[1]+1.5,BRD_P[2]-MBJ_H])cube([2.5,BRD_S[1]-3,MBJ_H]);}
module bat(){box(BAT_P,BAT_S);}
module chg(){box(CHG_P,CHG_S);}
module ads(){box(ADS_P,ADS_S);}
module acc(){box(ACC_P,ACC_S);}
module amp(){box(AMP_P,AMP_S);}
module perf(){box(PERF_P,PERF_S);}
module drv2605(){box(DRV2_P,DRV2_E);}   // v85: DRV2605L envelope (board + joints + wire exits), on the deck
module cap_pad(){translate(CAP_PAD_P)cube(CAP_PAD_S);}   // v85: 0.3 mm foam/Kapton spacer under the cap
module mic_board(){box(MIC_P,MIC_S);}
module mic_joints(){box([MIC_P[0]+MIC_PADS[0],MIC_P[1]+MIC_S[1]-MIC_PADS[1],MIC_P[2]-MIC_PADS[2]],[MIC_S[0]-2*MIC_PADS[0],MIC_PADS[1],MIC_PADS[2]]);}   // pad joints + wire roots under the back strip
module mic(){mic_board();mic_joints();}   // v85: PDM mic breakout, mic up
module gasket(){translate([MIC_PORT[0],MIC_PORT[1],MIC_P[2]+MIC_S[2]])difference(){cylinder(d=MIC_GK[0],h=MIC_GASKET);translate([0,0,-1])cylinder(d=MIC_GK[1],h=MIC_GASKET+2);}}
// v85: rail pocket under the lid (part of lid_plate()): rails along the board's 12.8 mm edges with lips under them, a back
// stop behind the pad strip, open at the front (-Y). The lid prints top down, so the lips are 0.9 mm overhangs at the top of
// the rails (0.3 mm clearance + 0.6 mm under the board).
module mic_holder(){
 for(x=[MIC_HX[0],MIC_P[0]+MIC_S[0]+MIC_CLR])translate([x,MIC_HY[0],MIC_HZ])cube([MIC_RAIL_T,MIC_HY[1]-MIC_HY[0],ZTOP-MIC_HZ+.01]);   // rails
 translate([MIC_HX[0],MIC_HY[1]-MIC_RAIL_T,MIC_HZ])cube([MIC_HX[1]-MIC_HX[0],MIC_RAIL_T,ZTOP-MIC_HZ+.01]);   // back stop
 for(x=[MIC_P[0]-MIC_CLR-.01,MIC_P[0]+MIC_S[0]-MIC_LIP[0]])translate([x,MIC_HY[0],MIC_HZ])cube([MIC_CLR+MIC_LIP[0]+.01,MIC_HY[1]-MIC_RAIL_T+.01-MIC_HY[0],MIC_LIP[1]]);}   // lips
MIC_HOLE_XY=MIC_PORT;   // the hole is drilled over the (assumed) port
module mic_hole(){translate([MIC_HOLE_XY[0],MIC_HOLE_XY[1],ZTOP-1]){cylinder(d=MIC_HOLE_D,h=LID+2);
 translate([0,0,1+LID-MIC_HOLE_CH])cylinder(d1=MIC_HOLE_D,d2=MIC_HOLE_D+2*MIC_HOLE_CH+.02,h=MIC_HOLE_CH+.01);}}   // 45 deg chamfer at the lid top
MIC_HOLE_WALL=min(MIC_TONGUE[1][0]-MIC_HOLE_XY[0],MIC_HOLE_XY[1]-MIC_TONGUE[0][1],MIC_HOLE_XY[0],W-MIC_HOLE_XY[1])-(MIC_HOLE_D/2+MIC_HOLE_CH);   // lid left round the hole (dev tongue edges, lid edges)
MIC_TOP_TO_LID=ZTOP-(MIC_P[2]+MIC_S[2]);
MIC_ALIGN_WORST=norm(MIC_HOLE_XY-MIC_PORT)+MIC_CLR;   // hole over the port; the board can sit MIC_CLR sideways in its pocket (pushed home against the back stop in Y)
echo(DEVWIN=[DEV_WIN,MIC_TONGUE]);
echo(MIC=[MIC_TOP_TO_LID,MIC_ALIGN_WORST,MIC_HOLE_D,MIC_HOLE_WALL,MIC_HZ,CAP_ON_DRV,CAP_ON_DRV_ENV,CAP_AXIS_ON_DRV,BST_CAP_P[2]-(DRV2_P[2]+DRV2_E[2]),ZTOP-(BST_CAP_P[2]+BST_CAP_S[2])]);
module spk(){box(SPK_P,SPK_S);}
module ppg(){box(PPG_P,PPG_S);}
module reg(){box(REG_P,REG_S);box(REG_CAP_P,REG_CAP_S);}
module bst(){box(BST_P,BST_S);}
module bst_cap(){box(BST_CAP_P,BST_CAP_S);}
module erm(){translate([ERM_C[0],ERM_C[1],FLOOR])cylinder(d=ERM_D+2*G,h=ERM_H);}
module servo(){box(SERVO_P,SERVO_S);axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);}
module sw_pins(){translate([SW_P[0]-1.2,SW_P[1],SW_P[2]])cube([1.21,SW_S[1],SW_S[2]]);}
module sw_tails(){translate([SW_P[0]-1.2,SW_P[1]+SW_S[1]-.01,SW_P[2]+1])cube([1.2,SW_TAIL,SW_S[2]-2]);}   // v79: pin ends, bent to the back
module sw_lever(){translate([SW_P[0]+SW_S[0]-.01,SW_P[1]+SW_S[1]/2-SW_LEV[0]/2,SW_P[2]+SW_S[2]/2-(SW_LEV[1]+SW_TRAVEL)/2])cube([SW_LEV_L+.01,SW_LEV[0],SW_LEV[1]+SW_TRAVEL]);}
module sw(){box(SW_P,SW_S);sw_pins();sw_tails();sw_lever();}   // body + bent pins/joints + travel-swept lever into right wall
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
module bodies(){brd();mbj();bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();spk();ppg();reg();bst();bst_cap();erm();servo();keypcb();sw();}
module wires(){for(w=WIRES)boxp(w[0],w[1]);}
module pairs(){for(i=[0:$children-2])intersection(){children(i);union(){for(j=[i+1:$children-1])children(j);}}}
MC=(DX[0]+DX[1])/2;
FPC_EXIT_Z=AX[2]+DR-DWALL-CAM[2]+.6;   // v77: the cable leaves the camera module's base sideways, out through the drum's BACK wall
module fpc_in_slot(a=tilt,dx=0){about_axis(a)translate([CAM_X-FPC_W/2+dx,AX[1]+CAM[1]/2+.05,FPC_EXIT_Z])cube([FPC_W,DR-CAM[1]/2+.25,.3]);}
module fpc_span(a=tilt){hull(){about_axis(a)translate([CAM_X-FPC_W/2,AX[1]+DR+.3,FPC_EXIT_Z])cube([FPC_W,.3,.3]);translate([CAM_X-FPC_W/2,ADA_Y0-.5,BTOP])cube([FPC_W,.3,.3]);}
 translate([CAM_X-FPC_W/2,AX[1]+DR+.3,FPC_EXIT_Z-6])cube([FPC_W,ADA_Y0-.5-(AX[1]+DR+.3),BTOP-(FPC_EXIT_Z-6)]);}
ADA_W=18.3;ADA_L=10.3;ADA_L_OPEN=13.0;ADA_H=2.0;   // (src, Adafruit 4524 24-pin drawing: DIM C=18.30, closed 10.3, unlocked ears 13.0, height 2.0)
// rev7: NO SUPPORT UNDER THE GPS-DECK CORNER THAT CARRIES ada_sup (left out on purpose, 25 Nov 2026 review).
//  ada_sup stands on the deck's front-right corner (x 32.8-39.0, y 20.0-29.8), where the deck has no leg or ledge: the nearest
//  supports are leg 1 ~24 mm to the left and leg 3 ~31 mm behind. There is no free column for one: under the deck the PAM8403
//  lies on the shelf (x 21-39.5, y 19.3-40.4, top 15.5: 0.5 mm below the deck), under the shelf the MPU6050 lies on the floor
//  (x 23-39.4, y 17.4-38.6, top 8.5: 0.5 mm below the shelf), and in front the shelf edge is 0.1 mm from the PAM8403 with the
//  servo-cable corridor WSV3 ahead of it. A leg from the deck would stand on the PAM8403; a pillar from the floor would go
//  through the MPU6050. Freeing a column means moving the PAM8403 and the MPU6050, and then the perfboard (no room behind it:
//  pillar 4, post 4, the speaker): a new bay layout with new wire channels and every fit/assembly check redone.
//  Why it can stay: in use the corner carries only the 4524 (a few grams); the lid is 2.9 mm above the 4524 and never touches it.
//  The only real force, closing the 4524 latches, is applied outside the case (BOM Montaj 10). Pressed anyway, the corner bends
//  ~0.5 mm onto the PAM8403 and stops there: nothing breaks, but the 4524 tilts. Revisit if the 4524 has to be re-latched in the
//  case or a drop test shows the corner moving.
ADA_SUP_BASE=[[32.8,20.0],[39.0,29.8]];
ADA_SUP_TOP=[[31.6,19.8],[40.0,29.8]];
ADA_SUP_Z0=GD_Z+GD_T;   // 17.2 (rests on GPS deck)
ADA_SUP_Z1=BTOP;        // 26.4 (flush with ESP32-CAM top)
module ada_sup_col(){translate([ADA_SUP_BASE[0][0],ADA_SUP_BASE[0][1],ADA_SUP_Z0])cube([ADA_SUP_BASE[1][0]-ADA_SUP_BASE[0][0],ADA_SUP_BASE[1][1]-ADA_SUP_BASE[0][1],6.0]);}
module ada_sup_top(){hull(){
 translate([ADA_SUP_BASE[0][0],ADA_SUP_BASE[0][1],ADA_SUP_Z0+5.99])cube([ADA_SUP_BASE[1][0]-ADA_SUP_BASE[0][0],ADA_SUP_BASE[1][1]-ADA_SUP_BASE[0][1],.01]);
 translate([ADA_SUP_TOP[0][0],ADA_SUP_TOP[0][1],ADA_SUP_Z1-1.6])cube([ADA_SUP_TOP[1][0]-ADA_SUP_TOP[0][0],ADA_SUP_TOP[1][1]-ADA_SUP_TOP[0][1],1.6]);}}
module ada_sup(){union(){ada_sup_col();ada_sup_top();}}
ADA_Y0=BRD_P[1]-.8;   // rev7: front of the 4524, 0.8 mm over the board's front edge (above the tail's sag), so the fold band behind it clears the socket mouth
module fpc_coupler(open=false){l=open?ADA_L_OPEN:ADA_L;translate([CAM_X-ADA_W/2,ADA_Y0-(l-ADA_L)/2,BTOP+.1])cube([ADA_W,l,ADA_H]);}
EXT_CABLE=70;   // rev8: 70 mm 24-pin 0.5 mm A-type FFC (Connfly DS1057-03-5J24W4L8701A: 8 mm stiffeners, 4 mm strips; 40 mm rejected: stiffeners collide across 14.0 mm gap)
FPC_T=.15;FPC_STIFF_T=.30;FPC_BEND_R=.5;FOLD_H=.5;FPC_STIFF=8.0;FPC_INS_4524=3.0;FPC_INS_SOCK=4.0;
FPC_Z1=BTOP+.1+ADA_H/2;   // 27.50: flat exit from 4524 back (Y=28.9); 5.0 mm exposed stiffener ends at Y=33.9
FPC_Z2=FPC_Z1+2*FPC_BEND_R+FPC_T;             // 0.15 mm above 4524 top (28.50) on the -Y return pass
FPC_Z3=FPC_Z2+2*FPC_BEND_R+FPC_T;             // layer 3 base for the two 45 deg folds (top at 30.30, 1.10 mm below lid ZTOP=31.4)
FPC_YB1_MIN=ADA_Y0+ADA_L+(FPC_STIFF-FPC_INS_4524)+.5;   // 34.4: min bend-1 Y keeping 4524 stiffener 0.5 mm flat
FPC_YB1_MAX=LIP_IN-1.5;   // 58.15: max bend-1 Y clear of back lid lip
FPC_YB2=22.6;             // bend-2 Y over the front of 4524 (4524 front is 18.6)
FB_Y0=FPC_YB2+.5;FB_Y1=FB_Y0+FPC_W;   // 23.1..35.6: two 45 deg folds shift +13.25 mm right to SOCK[0]=54.0 (4 flips = even: pin 1 stays pin 1)
FPC_SOCK_S0=SOCK[1]-(FPC_STIFF-FPC_INS_SOCK);   // 38.9: start of exposed 4 mm stiffener into ESP32-CAM socket (3.3 mm ramp past FB_Y1=35.6, clears microSD <=34.5)
FPC_RAMP_L=sqrt(pow(FPC_SOCK_S0-FB_Y1,2)+pow(FPC_Z3-SOCK[2],2));
FPC_BEND1_L=PI*(FPC_Z2-FPC_Z1)/2;FPC_BEND2_L=PI*(FPC_Z3-FPC_Z2)/2;
FPC_EXT_PATH=FPC_INS_4524+(FPC_YB1_MIN-(ADA_Y0+ADA_L))+FPC_BEND1_L+(FPC_YB1_MIN-FPC_YB2)+FPC_BEND2_L+(FB_Y1-FPC_YB2)+(SOCK[0]-CAM_X)+FPC_RAMP_L+FPC_STIFF;
FPC_YB1=FPC_YB1_MIN+max(0,(EXT_CABLE-FPC_EXT_PATH)/2);   // actual bend-1 Y taking up nominal slack (~37.6)
FPC_LOOP_TAKES=2*(FPC_YB1_MAX-FPC_YB1_MIN);
FPC_LID_CLR=ZTOP-(FPC_Z3+FOLD_H);
FPC_STIFF_4524_CLR=FPC_YB1-(ADA_Y0+ADA_L+(FPC_STIFF-FPC_INS_4524));
FPC_STIFF_SOCK_CLR=FPC_SOCK_S0-FB_Y1;
FPC_TIP=[SOCK[0]-FPC_W/2,FPC_SOCK_S0,SOCK[2]];
FPC_SOCK_Z_ERR=FPC_TIP[2]-SOCK[2];
module fpc_board(){
 translate([CAM_X-FPC_W/2,ADA_Y0-.5,BTOP+.05])cube([FPC_W,.5,.6]);
 fpc_coupler(false);   // Adafruit 4524 on Kapton tape, supported across ada_sup (left) + ESP32-CAM (right)
 // Layer 1 (+Y out of 4524, 5 mm exposed stiffener flat to Y=33.9, continuing to Bend 1 at FPC_YB1)
 translate([CAM_X-FPC_W/2,ADA_Y0+ADA_L,FPC_Z1])cube([FPC_W,FPC_STIFF-FPC_INS_4524,FPC_STIFF_T]);
 translate([CAM_X-FPC_W/2,ADA_Y0+ADA_L+(FPC_STIFF-FPC_INS_4524),FPC_Z1])cube([FPC_W,FPC_YB1-(ADA_Y0+ADA_L+(FPC_STIFF-FPC_INS_4524)),FPC_T]);
 // Bend 1 (+Y -> -Y) and Layer 2 (-Y return over 4524 to FPC_YB2)
 translate([CAM_X-FPC_W/2,FPC_YB1,(FPC_Z1+FPC_Z2+FPC_T)/2])rotate([0,90,0])cylinder(d=FPC_Z2-FPC_Z1+FPC_T,h=FPC_W);
 translate([CAM_X-FPC_W/2,FPC_YB2,FPC_Z2])cube([FPC_W,FPC_YB1-FPC_YB2,FPC_T]);
 // Bend 2 (-Y -> +Y) and Layer 3 (two 45 deg folds across +13.25 mm right in Y=23.1..35.6)
 translate([CAM_X-FPC_W/2,FPC_YB2,(FPC_Z2+FPC_Z3+FPC_T)/2])rotate([0,90,0])cylinder(d=FPC_Z3-FPC_Z2+FPC_T,h=FPC_W);
 translate([CAM_X-FPC_W/2,FPC_YB2,FPC_Z3])cube([SOCK[0]+FPC_W/2-(CAM_X-FPC_W/2),FB_Y1-FPC_YB2,FOLD_H]);
 // Smooth flex ramp (Y=35.6..38.9) down to exact socket Z=SOCK[2]=25.50, then 8 mm flat stiffener (4 mm outside + 4 mm inside)
 hull(){translate([SOCK[0]-FPC_W/2,FB_Y1,FPC_Z3])cube([FPC_W,.2,FPC_T]);translate([SOCK[0]-FPC_W/2,FPC_SOCK_S0-.2,SOCK[2]])cube([FPC_W,.2,FPC_STIFF_T]);}
 translate(FPC_TIP)cube([FPC_W,FPC_STIFF,FPC_STIFF_T]);}
module fpc(a=tilt){fpc_span(a);fpc_board();}
function fpc_short_at(a)=(DR-CAM[1]/2)+sqrt(pow((ADA_Y0)-(AX[1]+DR*cos(a)-(FPC_EXIT_Z-AX[2])*sin(a)),2)+pow((BTOP+.1+ADA_H/2)-(AX[2]+DR*sin(a)+(FPC_EXIT_Z-AX[2])*cos(a)),2))+3.0;
FPC_SHORT_MAX=max(fpc_short_at(-45),fpc_short_at(0),fpc_short_at(45));   // worst-case taut short OV2640 tail (inside drum + span at +/-45 deg + 3.0 mm into 4524)
FPC_SHORT_BEND=2.0;   // bend-radius allowance for rolling slack
echo(FPC_SHORT_MAX=FPC_SHORT_MAX,FPC_SHORT_BEND=FPC_SHORT_BEND,FPC_EXT_PATH=FPC_EXT_PATH,EXT_CABLE=EXT_CABLE,FPC_LOOP_TAKES=FPC_LOOP_TAKES,FPC_LID_CLR=FPC_LID_CLR,FPC_STIFF_4524_CLR=FPC_STIFF_4524_CLR,FPC_STIFF_SOCK_CLR=FPC_STIFF_SOCK_CLR,FPC_SOCK_Z_ERR=FPC_SOCK_Z_ERR);
module drum(a=tilt){about_axis(a)difference(){union(){axial(DX[0],DX[1],DR);axial(DX[1],JX[1],JR);}
 axial(DX[0]+DEND_BED,DX[1]-DEND_FAR-DCH,DR-DWALL);translate([DX[1]-DEND_FAR-DCH-.01,AX[1],AX[2]])rotate([0,90,0])cylinder(r1=DR-DWALL,r2=DR-DWALL-DCH,h=DCH+.01);   // 45 deg chamfer under far end wall
 translate([CAM_X-5,AX[1]-4.6,AX[2]])cube([10,9.2,DR+1]);
 translate([SLOT_X0,AX[1]+CAM[1]/2-.5,FPC_EXIT_Z-.4])cube([SLOT_W,DR,1.1]);   // symmetric +/-0.40 mm clearance around 12.5 mm FPC, clear of far end wall bridge
 axial(DX[0]-1,DX[0]+DEND_BED+.01,2.5);}}
module camera(a=tilt){about_axis(a)translate([CAM_X-CAM[0]/2,AX[1]-CAM[1]/2,AX[2]+DR-DWALL-CAM[2]+.6])cube(CAM);}
module fov(a=tilt,half=FOV){about_axis(a)translate([DX[0]+3,0,0])rotate([90,0,90])linear_extrude(DX[1]-DX[0]-6)
 polygon([[AX[1],AX[2]+DR],[AX[1]-20*tan(half),AX[2]+DR+20],[AX[1]+20*tan(half),AX[2]+DR+20]]);}
module drum_sweep(){for(a=[-45:15:45])drum(a);}
// ---- case ----
module shell(h){difference(){rr(L,W,h,R);translate([WALL,WALL,FLOOR])rr(L-2*WALL,W-2*WALL,h,R-WALL);}}
module teardrop2d(r){union(){circle(r=r);rotate(45)square(r);}}
module boss(){translate([BOSS_X,AX[1]-3,FLOOR-.01])difference(){cube([2.5,6,AX[2]-FLOOR+3.01]);translate([-1,3,AX[2]-JV_DROP-FLOOR+.01])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+JCLR);
 translate([-1,3-(JR+JCLR),AX[2]-JV_DROP-FLOOR+.01])cube([5,2*(JR+JCLR),10]);}}
module servo_cradle(){difference(){translate([SERVO_P[0]-1,SERVO_P[1]-1.5,FLOOR])cube([SG_H+1.6,SERVO_S[1]+3.0,SERVO_P[2]-FLOOR+6]);translate(SERVO_P-[.35,.35,0])cube(SERVO_S+[.7,.7,10]);   // v77: ends with the body (tower is at the shaft end), room for the PPG
 translate([SERVO_P[0]-.35,AX[1]-2.5,SERVO_P[2]-4.5])cube([10.5-(SERVO_P[0]-.35),5,4.6]);          // cable trough under the end face opposite the shaft
 translate([6.0,AX[1]-2.5,SERVO_P[2]-4.5])cube([4.5,SERVO_P[1]+SERVO_S[1]+1.7-(AX[1]-2.5),4.6]);   // out to the back
 translate([6.0,SERVO_P[1]+SERVO_S[1]-.2,SERVO_P[2]-4.5])cube([4.5,3,20]);}}                       // open slot up the back wall: the plug drops in from above
module rails(){difference(){union(){
 translate([BRD_P[0]+1,RAIL_F[0],FLOOR])cube([BRD_S[0]-2,RAIL_F[1]-RAIL_F[0],BRD_P[2]-FLOOR-.01]);
 translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,BRD_P[2]-LEDGE_Z-.01]);
 hull(){translate([BRD_P[0]+1,LEDGE_Y,LEDGE_Z])cube([BRD_S[0]-2,W-WALL-LEDGE_Y+.5,.01]);
  translate([BRD_P[0]+1,W-WALL-.01,LEDGE_Z-(W-WALL-LEDGE_Y)])cube([BRD_S[0]-2,.51,.01]);}}
 translate([BR_SX[0],RAIL_F[0]-.1,BR_SZ[0]])cube([BR_SX[1]-BR_SX[0],RAIL_F[1]-RAIL_F[0]+.2,BR_SZ[1]-BR_SZ[0]]);
 translate([BR_SX[0],LEDGE_Y-.1,FLOOR+.01])cube([BR_SX[1]-BR_SX[0],W-WALL-(LEDGE_Y-.1),BR_SZ[1]-(FLOOR+.01)]);}}
module bat_ret2d(g=0){offset(delta=g)union(){
 translate([BR_X[0],BR_BY[0]])square([BR_X[1]-BR_X[0],BR_BY[1]-BR_BY[0]]);
 translate([BR_TX[0],BR_Y[0]])square([BR_TX[1]-BR_TX[0],BR_Y[1]-BR_Y[0]]);}}
module br_body(){translate([BR_X[0],BR_BY[0],BR_Z[0]])cube([BR_X[1]-BR_X[0],BR_BY[1]-BR_BY[0],BR_Z[1]-BR_Z[0]]);}
module br_spine(){translate([BR_TX[0],BR_Y[0],BR_Z[0]])cube([BR_TX[1]-BR_TX[0],BR_Y[1]-BR_Y[0],BR_Z[1]-BR_Z[0]]);}
module bat_ret(){union(){br_body();br_spine();}}
module sw_holder(){translate([63.0,SW_P[1]-.35,FLOOR])cube([L-WALL-63.0+.01,SW_S[1]+.7,SW_P[2]-FLOOR]);   // v77: pedestal beside the vibration motor
 for(y=[SW_P[1]-.35-1.2,SW_P[1]+SW_S[1]+.35])translate([63.0,y,FLOOR])cube([L-WALL-63.0+.01,1.2,SW_P[2]+SW_S[2]-FLOOR]);}   // front and back stops
HOLE=FASTEN=="insert"?INSERT:PILOT;
module post_bodies(){for(p=POSTS)translate([p[0],p[1],FLOOR])cylinder(d=POST_D,h=ZTOP-FLOOR);}
module post_holes(){for(p=POSTS)translate([p[0],p[1],0]){
 translate([0,0,ZTOP-HOLE[1]])cylinder(d=HOLE[0],h=HOLE[1]+1);
 if(FASTEN=="insert")translate([0,0,ZTOP-INSERT_CLR[1]])cylinder(d=INSERT_CLR[0],h=INSERT_CLR[1]+1);}}
module posts(){difference(){post_bodies();post_holes();}}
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
module pillar(i){translate([PILLARS[i][0],PILLARS[i][1],FLOOR-.01]){cylinder(d=PIL_D,h=SH_Z-FLOOR+.01);
 if(i<PIN_N){translate([0,0,SH_Z-FLOOR+.01-.4])cylinder(d1=PIL_D,d2=PIL_D+2*PIL_FLARE,h=.4);cylinder(d=PIN_D,h=SH_Z-FLOOR+PIN_H);}}}   // rev6: flared top (0.15 mm: the TP4056 and MPU6050 are lowered past it, 1.3 mm from the axis)
module pillars(){for(i=[0:len(PILLARS)-1])pillar(i);}
module front_ledge(){hull(){translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5])cube([KPCB_S[0]-1.2,KPCB_P[1]+.8-WALL+.01,2.5]);   // front-wall ledge, 45 deg underside
  translate([KPCB_P[0]+.7,WALL-.01,KPCB_P[2]-2.5-(KPCB_P[1]+.8-WALL)])cube([KPCB_S[0]-1.2,.11,.01]);}}
module key_post(){translate([KPOST[0],KPOST[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);}
module key_post2(){translate([KPOST2[0],KPOST2[1],FLOOR-.01])cylinder(d=KPOST_D,h=KPCB_P[2]-FLOOR+.01);
 translate([KPOST2[0],KPOST2[1]-.05,FLOOR-.01])cube([POSTS[1][0]-KPOST2[0],1.15,KPCB_P[2]-FLOOR+.01]);}   // v81: web to the screw post (they stood 0.33 mm apart),
   // behind the key plate's edge (y 14.2)
module key_supports(){front_ledge();key_post();key_post2();}
module base(){difference(){union(){shell(ZTOP);boss();servo_cradle();rails();sw_holder();post_bodies();strap_lugs();ledge_left();ledge_gps();pillars();key_supports();}
 post_holes();usb_hole();sw_slot();spk_grille();ppg_window();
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
module journal_finger(){translate([BOSS_X+.2,AX[1]-1.4,AX[2]+JR+JVCLR])cube([1.4,2.8,ZTOP-(AX[2]+JR+JVCLR)+.01]);}
module lid(t=lid_type){union(){lid_plate(t);hood_tile();}}
module lid_plate(t=lid_type){difference(){union(){translate([0,0,ZTOP])rr(L,W,LID,R);journal_finger();translate([WALL+.35,WALL+.35,ZTOP-1.2])difference(){rr(L-2*WALL-.7,W-2*WALL-.7,1.2,R-WALL);   // v76: lip 0.35 mm clear of the walls
   translate([1.2,1.2,-1])rr(L-2*WALL-3.1,W-2*WALL-3.1,3,max(.5,R-WALL-1.2));}
  mic_holder();}   // v85: the mic's rail pocket hangs from both lids (from the window's tongue on the development lid)
 hood_inner();mic_hole();   // v85: acoustic hole over the mic
 for(p=POSTS)translate([p[0],p[1],ZTOP-1.25])cylinder(r=POST_D/2+.35,h=1.25);   // v80: lip notched round the screw posts (it sat on them)
 translate([BRD_P[0]-.3,POSTS[1][1],ZTOP-1.3])cube([L-WALL+.01-(BRD_P[0]-.3),LIP_IN-POSTS[1][1],1.31]);   // v80: on to the wall and back to the post; v81: stops at the lip's inner edge (left a 0.65 mm strip)
 translate([WALL,HOOD[1]-1.2,ZTOP-1.3])cube([WALL+.35+1.3-WALL,POSTS[0][1]-(HOOD[1]-1.2),1.31]);   // v81: lip piece between the hood opening and the front-left post (0.5 mm)
 translate([KEYS[1][0],WALL-1,ZTOP-1.3])cube([L-WALL+.01-KEYS[1][0],POSTS[1][1]-(WALL-1),1.31]);   // v81: lip wedges beside key 2's hole
 translate([DX[0]-AXCLR-.1,-1,ZTOP-2])cube([BOSS_X+.1-(DX[0]-AXCLR-.1),AX[1]+DR+4,LID+4]);
 for(k=KEYS)translate([k[0],k[1],ZTOP-2])cylinder(d=KCAP_D+2*KCAP_CLR,h=LID+4);
 if(t=="dev")translate([0,0,ZTOP-2])linear_extrude(LID+4)dev_win2d();   // v85: the v82 window minus the mic tongue
 for(p=POSTS)translate([p[0],p[1],ZTOP-2]){cylinder(d=LID_HOLE,h=LID+4);if(FASTEN=="insert")translate([0,0,LID+2-.9])cylinder(d1=2.4,d2=4.2,h=.91);}}}
module dev_win2d(){offset(r=1.5)offset(delta=-1.5)offset(r=-1.5)offset(delta=1.5)difference(){   // all corners r 1.5 (v82: rr(..., 1.5))
 translate([DEV_WIN[0],DEV_WIN[1]])square([DEV_WIN[2]-DEV_WIN[0],DEV_WIN[3]-DEV_WIN[1]]);translate(MIC_TONGUE[0])square(MIC_TONGUE[1]-MIC_TONGUE[0]);}}
module keycaps(){caps();for(i=[0,1])translate([KEYS[1][0]-1.9+i*2.8,KEYS[1][1]-2.5,H+1])cube([1.0,5,.5]);translate([KEYS[0][0],KEYS[0][1],H+1])sphere(d=2.4);}
module case(t=lid_type){base();shelf();deck();ada_sup();bat_ret();lid(t);}
// ---- assembly: parts in the order they go in (README "Montaj sırası") ----
N_STEPS=22;   // v85: no vibration driver (BC337); the DRV2605L and the cap on its pad take the GPS's and the cap's places
module part_n(i){if(i==1)bat();if(i==2)bat_ret();if(i==3){mb();mbj();}if(i==4)erm();if(i==5)ppg();if(i==6)reg();if(i==7)bst();if(i==8)sw();if(i==9)chg();if(i==10)acc();if(i==11)perf();
 if(i==12)shelf();if(i==13)ads();if(i==14)amp();if(i==15)spk();if(i==16)deck();if(i==17)drv2605();if(i==18){cap_pad();bst_cap();}if(i==19)ada_sup();if(i==20){servo();horn();drum(0);}if(i==21)keypcb();if(i==22)esp();}   // rev8: cell + battery retainer + wired MB go in first, then pre-soldered front-strip parts, then left bay, ESP32-CAM last; v85: the mic goes in with the lid (probe 80)
module up(){hull(){children();translate([0,0,40])children();}}       // the volume a part passes through when lowered from above
module br_at(a,dy=0,dz=0){translate([0,dy,dz])translate([0,57.0,7.0])rotate([a,0,0])translate([0,-57.0,-7.0])translate([0,BR_DY,0])children();}
module br_sweep_box(){up()br_at(-10,-2.6,.5)children();hull(){br_at(-10,-2.6,.5)children();br_at(-10,0,.5)children();}
 for(k=[0:4])hull(){br_at(-10+2*k,0,.5*(5-k)/5)children();br_at(-10+2*(k+1),0,.5*(4-k)/5)children();}
 hull(){translate([0,BR_DY,0])children();children();}}
module sweep_n(i){if(i==20){up()box(SERVO_P,SERVO_S);up()axial(SERVO_P[0]+SERVO_S[0]-.01,SERVO_P[0]+SERVO_S[0]+3.3,2.4);up()horn();
  up()axial(DX[0],DX[1],DR);up()axial(DX[1],JX[1],JR);}
 else if(i==2){br_sweep_box()br_body();br_sweep_box()br_spine();}   // rev8: tilt rear tongue under rear ledge, lower flat, slide forward into rail slot
 else if(i==8){translate([-SW_INSERT_DX,0,0]){up()box(SW_P,SW_S);up()sw_pins();up()sw_tails();up()sw_lever();}
  hull(){translate([-SW_INSERT_DX,0,0])box(SW_P,SW_S);box(SW_P,SW_S);}
  hull(){translate([-SW_INSERT_DX,0,0])sw_pins();sw_pins();}
  hull(){translate([-SW_INSERT_DX,0,0])sw_tails();sw_tails();}
  hull(){translate([-SW_INSERT_DX,0,0])sw_lever();sw_lever();}}   // drop left 5 mm past wall, then slide right into slot
 else if(i==12)translate([0,0,SH_Z])linear_extrude(40)shelf2d();   // exact vertical sweep (the hull would fill the holes)
 else if(i==16){translate([0,0,GD_Z])linear_extrude(40)deck2d();for(j=[0:len(GD_LEGS)-1])up()gd_leg(j);}
 else if(i==19){up()ada_sup_col();up()ada_sup_top();}
 else if(i==21){translate([0,0,KPCB_P[2]])linear_extrude(40)kplate2d();up()kjoints();for(k=KEYS)up()translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]])cube([KSW[0],KSW[1],KPCB_S[2]+KSW[2]]);}
 else if(i==3){up()mb();up()mbj();}
 else if(i==22)up()esp();
 else up()part_n(i);}
SERVICE=[12,13,14,16,17,18,19,21,22];      // parts that must come out without removing anything else (once the parts resting on them are off)
function above(i)=i==12?[13,14,16,17,18,19]:(i==13||i==14)?[16,17,18,19]:i==16?[17,18,19]:i==17?[18]:[];   // v85: the cap (18) rests on the DRV2605L (17)
if(probe==1)pairs(){brd();mbj();bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();spk();ppg();reg();bst();bst_cap();erm();servo();keypcb();sw();}
if(probe==2)intersection(){bodies();union(){base();shelf();deck();ada_sup();bat_ret();lid("dev");lid("closed");}}
if(probe==3)for(a=[-45:15:45])intersection(){drum(a);union(){bodies();case("closed");fpc_in_slot(a,0);fpc(a);horn();}}
if(probe==4)intersection(){camera(0);drum(0);}
if(probe==5)for(v=VIEW)intersection(){difference(){fov(v[0],v[1]);axial(DX[0]-1,DX[1]+1,DR+.01);}case("closed");}
if(probe==6)intersection(){caps();union(){case("closed");bodies();}}
if(probe==7)intersection(){translate([USB_X-6.5,BRD_P[1]+BRD_S[1],USB_Z-3.25])cube([13,12,6.5]);union(){case("closed");wires();}}
if(probe==8)intersection(){translate([PPG_P[0]+PPG_S[0]/2-2.5,PPG_P[1]+PPG_S[1]/2-2,-3])cube([5,4,PPG_P[2]+3]);case("closed");}
if(probe==9)intersection(){horn();union(){bodies();case("closed");}}
if(probe==10)intersection(){fpc();union(){bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();mbj();spk();ppg();reg();bst();bst_cap();erm();servo();keypcb();sw();case("closed");horn();wires();}}
if(probe==11)for(a=[-45,45])intersection(){camera(a);union(){bodies();case("closed");}}
if(probe==12)intersection(){translate([0,0,ZTOP-1.5])linear_extrude(10)offset(delta=-.5)dev_win2d();lid("dev");}   // dev lid open over board + bay (v85: minus the mic tongue)
if(probe==13)intersection(){translate([SW_P[0]+SW_S[0],SW_P[1]+SW_S[1]/2-SW_LEV[0]/2,SW_P[2]+SW_S[2]/2-(SW_LEV[1]+SW_TRAVEL)/2])cube([8,SW_LEV[0],SW_LEV[1]+SW_TRAVEL]);case("closed");}   // the lever through its whole travel
if(probe==14)for(i=[-2:2])for(j=[-1:1])intersection(){translate([SPK_C[0]+2.6*i,W-WALL-.01,SPK_C[2]+2.6*j])rotate([-90,0,0])cylinder(d=1.2,h=WALL+1);base();}
if(probe==16)intersection(){translate(BAT_P-[0,0,.1])cube(BAT_S+[0,0,.2]);case("closed");}
if(probe==17)intersection(){journal_finger();union(){drum_sweep();bodies();base();}}
if(probe==18)intersection(){wires();union(){bodies();case("closed");drum_sweep();fpc();horn();}}       // wire channels are free
if(probe==19)intersection(){sweep_n(step);union(){base();for(j=[1:N_STEPS])if(j<step)part_n(j);}}       // step N drops in past the base and steps 1..N-1
if(probe==20)intersection(){sweep_n(step);union(){for(j=[1:N_STEPS])if(j!=step&&len(search(j,above(step)))==0)part_n(j);}}   // service: lifts out past everything else
// supports (these must NOT be empty): the part lowered 0.3 mm meets each support
// v85 probe 15 (was: only the lid above the GPS patch): the ACOUSTIC PATH, both lids. (a) a 0.4 mm sound path from the mic top,
// on the assumed port and MIC_ALIGN = 0.5 mm off it in 4 directions, passes the gasket and the lid; (b) over the mic, under
// the hole, there is nothing but air: the hole's column meets no part, channel, moving part or other lid feature; (c) the
// hole (with its chamfer) and the gasket ring lie inside the board's outline: the hole is over the mic and nothing else.
if(probe==15){
 for(t=["closed","dev"])for(d=[[0,0],[MIC_ALIGN,0],[-MIC_ALIGN,0],[0,MIC_ALIGN],[0,-MIC_ALIGN]])intersection(){
  translate([MIC_PORT[0]+d[0],MIC_PORT[1]+d[1],MIC_P[2]+MIC_S[2]+.01])cylinder(d=MIC_PATH_D,h=H+1-(MIC_P[2]+MIC_S[2]));union(){lid(t);gasket();}}
 intersection(){translate([MIC_HOLE_XY[0],MIC_HOLE_XY[1],MIC_P[2]+MIC_S[2]+.01])cylinder(d=MIC_HOLE_D-.04,h=H+1-(MIC_P[2]+MIC_S[2]));
  union(){bodies();case("closed");lid("dev");wires();fpc();horn();drum_sweep();}}
 linear_extrude(1)difference(){translate(MIC_HOLE_XY)circle(d=max(MIC_HOLE_D+2*MIC_HOLE_CH,MIC_GK[0]));translate([MIC_P[0],MIC_P[1]])square([MIC_S[0],MIC_S[1]]);}}
if(probe==21)intersection(){translate([0,0,-.3])shelf();ledge_left();}
if(probe==29)intersection(){translate([0,0,-.3])deck();ledge_gps();}
if(probe>=30&&probe<=32)intersection(){translate([0,0,-.3])gd_leg(probe-30);shelf();}
if(probe==33)intersection(){translate([0,0,-.3])drv2605();deck();}   // v85: the DRV2605L on the deck (was the GPS module)
if(probe>=22&&probe<=25)intersection(){translate([0,0,-.3])shelf();pillar(probe-22);}
if(probe==46)intersection(){translate([0,0,-.3])shelf();pillar(4);}   // rev6: pillar 5 under GPS-deck leg 1
if(probe==34)intersection(){translate([0,0,-.3])reg();ppg();}                    // v79: the front board rests on the PPG module
if(probe==35)for(dx=[-.9,.9])intersection(){translate([dx,0,0])drum_sweep();union(){bodies();case("closed");}}   // v79: servo + horn stack 0.9 mm shorter / taller
if(probe==36)for(dx=[-.35,.35])intersection(){fpc_in_slot(0,dx);drum(0);}   // FPC wide end has >= 0.35 mm lateral margin on both sides
if(probe==37)for(a=[-45:15:45])intersection(){union(){fpc_in_slot(a,0);fpc_span(a);fpc_board();}union(){bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();mbj();spk();ppg();reg();bst();bst_cap();erm();servo();keypcb();sw();case("closed");horn();wires();drum(a);}}
if(probe==38)intersection(){translate([0,0,-.3])bst();reg();}
if(probe==39)for(dz=[-.65,.65]){intersection(){translate([0,0,dz])drum_sweep();union(){bodies();case("closed");}}
 intersection(){translate([0,0,dz])horn();union(){brd();mbj();bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();spk();ppg();reg();bst();bst_cap();erm();keypcb();sw();case("closed");}}}
if(probe==40)intersection(){for(p=POSTS)translate([p[0],p[1],ZTOP-HOLE[1]+.02])cylinder(d=HOLE[0]-.02,h=HOLE[1]+.5);base();}
if(probe==41)intersection(){fpc_coupler(true);union(){bat();chg();ads();acc();amp();perf();drv2605();cap_pad();mic();gasket();mbj();spk();ppg();reg();bst();bst_cap();erm();servo();keypcb();sw();case("closed");horn();drum_sweep();wires();}}
if(probe==42)intersection(){translate([0,0,-.3])ada_sup();deck();}
if(probe==43)intersection(){translate([0,0,-.3])bst_cap();cap_pad();}   // v85: the cap on its spacer (was: on the GPS module's front)
if(probe==79)intersection(){translate([0,0,-.3])cap_pad();drv2605();}   // v85: the spacer on the DRV2605L
if(probe==84)intersection(){translate([0,0,-.3])mic_board();lid_plate("closed");}   // v85: the mic board on its rail lips (pressed down by the gasket), closed lid
if(probe==85)intersection(){translate([0,0,-.3])mic_board();lid_plate("dev");}      // v85: the same in the development lid's tongue
// v85 probe 80: the lid goes on last, with the mic in its pocket: the pocket, the mic and the gasket lowered from above meet no
// part of the assembled case (every step's part) and no wire channel
if(probe==80)intersection(){union(){up()mic_holder();up()mic_board();up()mic_joints();up()gasket();}union(){base();for(j=[1:N_STEPS])part_n(j);wires();fpc(0);}}
// v85 probe 81: the mic, its gasket and its pocket vs everything that moves or sits near them: the drum sweep (also 0.9 mm
// shorter / taller servo stack and +/-0.65 mm vertical), the moving camera cable (-45..+45), the horn, the 470 uF cap and its
// spacer, the 4524 pedestal (adasup), the 4524 with its ears open, the DRV2605L
module mic_all(){mic();gasket();mic_holder();}
if(probe==81){for(a=[-45:15:45])for(o=[[0,0,0],[-.9,0,0],[.9,0,0],[0,0,-.65],[0,0,.65]])intersection(){mic_all();translate(o)drum(a);}
 for(a=[-45:15:45])intersection(){mic_all();union(){fpc_in_slot(a,0);fpc_span(a);}}
 intersection(){mic_all();union(){fpc_board();horn();bst_cap();cap_pad();ada_sup();fpc_coupler(true);drv2605();}}}
// v85 probe 82: service: with the lid off (upside down), the mic board slides out of its pocket to the front (-Y) past the
// lips, the lid and its lip (board and joints swept 16 mm; the foam gasket stays on the lid)
if(probe==82)for(t=["closed","dev"])intersection(){union(){hull(){mic_board();translate([0,-16,0])mic_board();}hull(){mic_joints();translate([0,-16,0])mic_joints();}}lid(t);}
// v85 probe 83: the lid's first layer (its top, ~0.2 mm spread) grown 0.35 mm does not close the sound path (0.4 mm, 0.5 mm off the port)
if(probe==83)for(t=["closed","dev"])for(d=[[0,0],[MIC_ALIGN,0],[-MIC_ALIGN,0],[0,MIC_ALIGN],[0,-MIC_ALIGN]])intersection(){
 translate([MIC_PORT[0]+d[0],MIC_PORT[1]+d[1],H-FLH-.01])cylinder(d=MIC_PATH_D,h=FLH+.5);grow_band(H-FLH,FLH,FL)lid_plate(t);}
if(probe==44)intersection(){translate([0,0,-.3])fpc_coupler(false);ada_sup();}
if(probe==45)intersection(){translate([0,0,-.3])fpc_coupler(false);esp();}
if(probe==47)intersection(){translate([0,0,.5])bat();bat_ret();}
if(probe==48)intersection(){translate([0,0,.6])intersection(){bat_ret();cube([L,30,H]);}base();}
if(probe==49)intersection(){translate([0,0,.6])intersection(){bat_ret();translate([0,30,0])cube([L,40,H]);}base();}
BR_LIFT=BR_SZ[1]-BR_Z[1];
if(probe==51)intersection(){translate([0,0,BR_Z[0]+BR_LIFT-(BAT_P[2]+BAT_S[2])])bat();union(){mbj();wires();}}
if(probe==53)intersection(){
 hull(){translate([0,0,BR_SZ[0]-BR_Z[0]])bat_ret();translate([0,0,BR_LIFT])bat_ret();}
 union(){mbj();wires();}
}
if(probe==52)intersection(){for(p=POSTS)translate([p[0],p[1],0]){
 translate([0,0,ZTOP-INSERT[1]+.02])cylinder(d=INSERT[0]-.02,h=INSERT[1]+.5);
 translate([0,0,ZTOP-INSERT_CLR[1]+.02])cylinder(d=INSERT_CLR[0]-.02,h=INSERT_CLR[1]+.5);
 translate([0,0,ZTOP-7.3])cylinder(d=M2,h=7.5);}base();}
if(probe==26)intersection(){translate([0,0,-.3])kplate();front_ledge();}
if(probe==27)intersection(){translate([0,0,-.3])kplate();translate([KPOST2[0],KPOST2[1],0])cylinder(d=KPOST_D,h=KPCB_P[2]);}
if(probe==28)intersection(){translate([0,0,-.3])kplate();translate([KPOST[0],KPOST[1],0])cylinder(d=KPOST_D,h=KPCB_P[2]);}
if(part=="base")base();
if(part=="shelf")translate([0,0,-SH_Z])shelf();
if(part=="deck")translate([0,GDECK[0][1]+GDECK[1][1],GD_Z+GD_T])rotate([180,0,0])deck();   // proper 180 deg flip (det=+1), plate on bed, legs up
if(part=="adasup")translate([0,ADA_SUP_TOP[0][1]+ADA_SUP_TOP[1][1],ADA_SUP_Z1])rotate([180,0,0])ada_sup();   // prints upside-down (top platform flat on bed)
if(part=="batret")translate([0,0,-BR_Z[0]])rotate([0,0,-90])bat_ret();
if(part=="lid")translate([0,W,H])rotate([180,0,0])lid_plate(lid_type);
if(part=="hood")translate([0,0,HOOD[2]])rotate([180,0,0])hood_tile();
DRUM_BRIM=3.0;   // rev7: the drum's 3 mm brim is in its STL (one 0.2 mm layer), so it is there on the one-plate file too
if(part=="drum"){translate([AX[2],-AX[1],0])rotate([0,-90,0])translate([-DX[0],0,0])drum(0);difference(){cylinder(r=DR+DRUM_BRIM,h=.2);translate([0,0,-1])cylinder(r=DR-.4,h=2);}}
if(part=="caps")translate([0,0,-CAP_Z])keycaps();
if(part=="keyplate")translate([0,0,-KPCB_P[2]])kplate();
cut_y=0;   // v79: > 0 cuts every part of the assembly at this y (section view), each in its own colour
module cy(c){if(cut_y>0)difference(){children();color(c)translate([-20,-20,-5])cube([L+40,20+cut_y,H+30]);}else children();}
module assembly(){color([.25,.28,.32])cy([.25,.28,.32])base();color([.55,.6,.65])cy([.55,.6,.65])shelf();color([.55,.6,.65])cy([.55,.6,.65])bat_ret();translate([0,0,explode])color([.30,.34,.38,.85])cy([.30,.34,.38,.85])lid(lid_type);translate([0,0,2*explode])color([.95,.45,.1])cy([.95,.45,.1])keycaps();
 color([.18,.42,.70])cy([.18,.42,.70])drum(tilt);color([.1,.1,.1])cy([.1,.1,.1])camera(tilt);color([.9,.9,.9])cy([.9,.9,.9])horn();color([.85,.6,.2])cy([.85,.6,.2])fpc();
 color([.1,.35,.6])cy([.1,.35,.6])brd();color([.7,.7,.7])cy([.7,.7,.7])mbj();color([.8,.7,.2])cy([.8,.7,.2])bat();color([.15,.5,.8])cy([.15,.5,.8])chg();color([.5,.5,.1])cy([.5,.5,.1])ads();color([.5,.2,.6])cy([.5,.2,.6])acc();color([.1,.5,.2])cy([.1,.5,.2])amp();
 color([.6,.5,.3])cy([.6,.5,.3])perf();color([.55,.6,.65])cy([.55,.6,.65])deck();color([.55,.6,.65])cy([.55,.6,.65])ada_sup();color([.2,.5,.2])cy([.2,.5,.2])drv2605();color([.95,.95,.9])cy([.95,.95,.9])cap_pad();translate([0,0,explode])color([.1,.1,.12])cy([.1,.1,.12])mic();translate([0,0,explode])color([.95,.8,.2])cy([.95,.8,.2])gasket();color([.2,.2,.2])cy([.2,.2,.2])spk();color([.3,.6,.9])cy([.3,.6,.9])ppg();color([.15,.55,.35])cy([.15,.55,.35])reg();color([.9,.3,.7])cy([.9,.3,.7])bst();color([.15,.55,.35])cy([.15,.55,.35])bst_cap();color([.85,.25,.25])cy([.85,.25,.25])erm();
 color([.2,.3,.8])cy([.2,.3,.8])servo();color([.55,.6,.65])cy([.55,.6,.65])kplate();color([.9,.9,.9])cy([.9,.9,.9])kjoints();color([.1,.1,.1])cy([.1,.1,.1])for(k=KEYS)translate([k[0]-KSW[0]/2,k[1]-KSW[1]/2,KPCB_P[2]+KPCB_S[2]])cube(KSW);color([.9,.9,.9])cy([.9,.9,.9])sw();}
if(part=="assembly")assembly();
if(part=="wires")color([1,.3,.3,.6])wires();
if(part=="cutaway")intersection(){assembly();translate([-10,-10,-1])cube([L+20,W+20,ZTOP-.5]);}

// ---- v76 tolerance scan: run with -D G=0.3 -D probe=50 -D step=i ----
module body_n(i){if(i==1)brd();if(i==2)bat();if(i==3)chg();if(i==4)ads();if(i==5)acc();if(i==6)amp();if(i==7)perf();if(i==9)drv2605();if(i==10)mic();
 if(i==11)translate(SPK_P-[G,G,0])cube(SPK_S+[2*G,G,0]);if(i==12)ppg();if(i==13)erm();if(i==14)box(SERVO_P,SERVO_S);if(i==15)translate([0,0,KPCB_P[2]])linear_extrude(KPCB_S[2])kplate2d(G);if(i==16)translate(SW_P-[G,G,0])cube(SW_S+[G,2*G,0]);if(i==17)reg();if(i==19)flanges(G);if(i==20)bst();if(i==21)bst_cap();}   // speaker sits on its wall, switch lever through its wall
if(probe==50)intersection(){body_n(step);union(){base();shelf();deck();ada_sup();bat_ret();lid("closed");lid("dev");}}   // v85: both lids (each carries the mic pocket)
// ---- v80: printed part against printed part ----
GP=0.3;   // printed-to-printed clearance that must stay open (both parts printed); v81: 0.2 -> 0.3
FL=0.35;FLH=0.2;   // v81: first layer (FLH thick) of a print face grown FL: ~0.2 mm spread plus the other part's error
if(probe==60)pairs(){base();shelf();deck();ada_sup();bat_ret();lid("closed");kplate();keycaps();drum(0);}   // as assembled, closed lid
if(probe==61)pairs(){base();shelf();deck();ada_sup();bat_ret();lid("dev");kplate();keycaps();drum(0);}      // development lid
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
 i==9?DRV2_P+DRV2_E/2:i==10?MIC_P+MIC_S/2:i==11?[SPK_C[0],W-WALL]:i==12?PPG_P+PPG_S/2:i==13?ERM_C:i==14?SERVO_P+SERVO_S/2:
 i==15?KPCB_P+KPCB_S/2:i==16?[L-WALL,SW_P[1]+SW_S[1]/2]:i==17?REG_P+REG_S/2:i==19?(KEYS[0]+KEYS[1])/2:i==20?BST_P+BST_S/2:BST_CAP_P+BST_CAP_S/2;
if(probe==68)intersection(){r=ref(step);translate([(SHR-1)*(r[0]-CEN[0]),(SHR-1)*(r[1]-CEN[1]),0])body_n(step);
 translate([CEN[0],CEN[1],0])scale([SHR,SHR,1])translate([-CEN[0],-CEN[1],0])union(){base();shelf();deck();ada_sup();bat_ret();lid("closed");}}
if(probe==69)intersection(){union(){for(k=KEYS)translate([k[0],k[1],H-FLH])cylinder(d=KCAP_D+2*FL,h=FLH);for(p=POSTS)translate([p[0],p[1],H-FLH])cylinder(d=M2+2*EF,h=FLH);}lid("closed");}   // lid's first layer (its top) vs caps and the (steel) M2 screws
if(probe==70)intersection(){grow_band(SH_Z,FLH,FL)shelf();base();}                                  // shelf's first layer (its underside)
if(probe==71)intersection(){grow_band(GD_Z+GD_T-FLH,FLH,FL)deck();union(){base();shelf();}}        // GPS deck's first layer (its top)
if(probe==72)intersection(){grow_band(KPCB_P[2],FLH,FL)kplate();base();}                          // key plate's first layer (its underside)
if(probe==73)intersection(){grow_band(CAP_Z,FLH,FL)flanges();union(){base();lid("closed");}}       // key-cap flanges' first layer
if(probe==74)intersection(){for(a=[-45:15:45])about_axis(a)axial(DX[0],DX[0]+FLH,DR+FL);union(){bodies();case("closed");horn();}}   // drum's first layer (its servo end)
if(probe==75)intersection(){union(){
 translate([ADA_SUP_BASE[0][0]-GP,ADA_SUP_BASE[0][1]-GP,ADA_SUP_Z0+.01])cube([ADA_SUP_BASE[1][0]-ADA_SUP_BASE[0][0]+2*GP,ADA_SUP_BASE[1][1]-ADA_SUP_BASE[0][1]+2*GP,5.98]);
 hull(){translate([ADA_SUP_BASE[0][0]-GP,ADA_SUP_BASE[0][1]-GP,ADA_SUP_Z0+5.99])cube([ADA_SUP_BASE[1][0]-ADA_SUP_BASE[0][0]+2*GP,ADA_SUP_BASE[1][1]-ADA_SUP_BASE[0][1]+2*GP,.01]);
  translate([ADA_SUP_TOP[0][0]-GP,ADA_SUP_TOP[0][1]-GP,ADA_SUP_Z1-1.6])cube([ADA_SUP_TOP[1][0]-ADA_SUP_TOP[0][0]+2*GP,ADA_SUP_TOP[1][1]-ADA_SUP_TOP[0][1]+2*GP,1.59]);}}
 union(){base();shelf();deck();lid("closed");drv2605();cap_pad();mic();gasket();bst_cap();brd();}}   // v85: DRV2605L, mic (was GPS)
if(probe==76)intersection(){grow_band(ADA_SUP_Z1-FLH,FLH,FL)ada_sup();union(){base();deck();lid("closed");mic();bst_cap();brd();}}   // v85: mic, cap (was GPSA)
if(probe==77)intersection(){translate([0,0,BR_Z[0]+.01])linear_extrude(BR_Z[1]-BR_Z[0]-.02)bat_ret2d(GP);base();}
if(probe==78)intersection(){grow_band(BR_Z[0],FLH,FL)bat_ret();base();}
// v78: wire channels (red) in the cut-away assembly
// ---- v82: fit-test plate (print orientation, every sample from the case's own numbers) ----
module fit_test(){
 // A: lid sample (prints top down like the lid): key-cap hole and screw hole
 difference(){cube([24,12,LID]);translate([7,6,-1])cylinder(d=KCAP_D+2*KCAP_CLR,h=LID+2);translate([18.5,6,-1])cylinder(d=LID_HOLE,h=LID+2);}
 // B: screw post with its pilot hole, on a piece of floor
 translate([28,0,0]){cube([12,12,FLOOR]);translate([6,6,0])difference(){cylinder(d=POST_D,h=FLOOR+10.5);translate([0,0,FLOOR+10.5-HOLE[1]])cylinder(d=HOLE[0],h=HOLE[1]+1);if(FASTEN=="insert")translate([0,0,FLOOR+10.5-INSERT_CLR[1]])cylinder(d=INSERT_CLR[0],h=INSERT_CLR[1]+1);}}
 // C: drum journal boss with its U-slot (as boss())
 translate([44,0,0]){cube([10,10,FLOOR]);translate([3.75,2,FLOOR-.01])difference(){cube([2.5,6,4+3.01]);
  translate([-1,3,4.01-JV_DROP])rotate([0,90,0])linear_extrude(5)rotate(90)teardrop2d(JR+JCLR);translate([-1,3-(JR+JCLR),4.01-JV_DROP])cube([5,2*(JR+JCLR),10]);}}
 // D: drum end with the journal, standing as the drum prints
 translate([64,6,0]){cylinder(r=DR,h=2);cylinder(r=JR,h=2+JX[1]-JX[0]);}
 // E: pillar with its pin (including PIL_FLARE shoulder), F: shelf hole
 translate([76,0,0]){cube([8,8,FLOOR]);translate([4,4,0]){cylinder(d=PIL_D,h=FLOOR+3);translate([0,0,FLOOR+3-.4])cylinder(d1=PIL_D,d2=PIL_D+2*PIL_FLARE,h=.4);cylinder(d=PIN_D,h=FLOOR+3+PIN_H);}}
 translate([88,0,0])difference(){cube([8,8,SH_T]);translate([4,4,-1])cylinder(d=PIN_D+.7,h=3);}
 // G: one strap lug with a piece of the case wall (the whole 22.5 mm slot, chamfered at the bed)
 translate([0,18,0]){translate([LUG_X,0,0])cube([WALL,STRAP_W+4,LUG_H]);difference(){cube([LUG_X+.01,STRAP_W+4,LUG_H]);
  translate([LUG_BAR,2,-1])cube([STRAP_T,STRAP_W,LUG_H+2]);
  translate([LUG_BAR,2,0])hull(){translate([-CH,-CH,-.01])cube([STRAP_T+2*CH,STRAP_W+2*CH,.01]);translate([0,0,CH])cube([STRAP_T,STRAP_W,.01]);}}}
 // H: the USB-C hole in a piece of wall standing on a foot (its top is the same 13.8 mm bridge)
 translate([14,22,0]){cube([20,8,1.2]);translate([0,3,0])difference(){cube([20,WALL,1.5+7.2+USB_SAG+2]);translate([3.1,-1,1.5])cube([13.8,WALL+2,7.2+USB_SAG]);}}
 // I: the real key caps, J: the real key plate
 translate([38-KEYS[0][0]+KCAP_D/2+2,30-KEYS[0][1],-CAP_Z])keycaps();
 translate([60-KPCB_P[0],22-KPCB_P[1],-KPCB_P[2]])kplate();
 // K (v85): the mic pocket with the acoustic hole, cut from the closed lid and printed top down like it: slide the real mic
 // board (wires on) in, check the lips, the stop, the hole over the mic and the gasket
 translate([79-(MIC_HX[0]-1.5),14-(W-(MIC_HY[1]+1.5)),0])intersection(){translate([0,W,H])rotate([180,0,0])lid_plate("closed");
  translate([MIC_HX[0]-1.5,W-(MIC_HY[1]+1.5),-1])cube([MIC_HX[1]-MIC_HX[0]+3,MIC_HY[1]-MIC_HY[0]+3,H-MIC_HZ+2]);}}
if(part=="fit_test")fit_test();
if(part=="wires_view"){color([.25,.28,.32])intersection(){base();translate([-10,-10,-1])cube([L+20,W+20,FLOOR+1.01]);}
 color([1,.15,.15])wires();color([.2,.3,.8,.35])servo();color([.1,.5,.2,.35])amp();color([.2,.2,.2,.5])spk();
 color([.5,.2,.6,.35])acc();color([.3,.6,.9,.5])ppg();color([.6,.5,.3,.4])perf();color([.15,.55,.35,.5])reg();color([.9,.3,.7,.5])bst();color([.2,.5,.2,.5])drv2605();color([.1,.1,.12,.5])mic();color([.55,.6,.65,.5])gd_leg(1);color([.55,.6,.65,.5])kplate();}
// v80: the closed lid seen from below (lip notched round the four screw posts), the base's posts in grey
if(part=="lid_under")translate([0,W,H])rotate([180,0,0]){color([.35,.4,.45])lid_plate("closed");color([.1,.1,.12])mic();color([.95,.8,.2])gasket();   // v85: with the mic in its pocket
 color([.6,.6,.6])intersection(){posts();translate([-1,-1,ZTOP-3])cube([L+2,W+2,3]);}}
