#pragma once
// RehberPoc build configuration. Developer secrets live in ConfigPrivate.h (see ConfigPrivate.h.example).
// They are only defaults: the phone's first setup over BLE (docs/architecture/TELEFONSUZ_AJAN.md section 3)
// stores Wi-Fi networks, server, token, CA, profile and contacts in NVS, and NVS wins (PocSettings.cpp).
#if __has_include("ConfigPrivate.h")
#include "ConfigPrivate.h"
#endif

#ifndef REHBER_WIFI_SSID
#define REHBER_WIFI_SSID ""
#endif
#ifndef REHBER_WIFI_PASS
#define REHBER_WIFI_PASS ""
#endif
// Server base address "https://host[:port][/prefix]" without a trailing slash; endpoints are appended
// ("/v1/read", "/v1/agent", ...). An older full ".../v1/read" value is accepted and cut to its base.
#ifndef REHBER_URL
#define REHBER_URL ""
#endif
#ifndef REHBER_TOKEN
#define REHBER_TOKEN ""
#endif
#ifndef REHBER_ROOT_CA
#define REHBER_ROOT_CA ""
#endif

// Module watch (hardware/v13-modullu): Seeed XIAO ESP32-S3 Sense, pins in poc/XiaoS3Board.h. A key per pin, battery on
// the chip's own ADC, dock detection, a reading light, a switched amplifier, the module's microphone; no servo, GPS,
// ADS1115, DRV2605L, distance or skin sensor. Build: README.md. Compiles; not tried on a board yet.
// REHBER_BOARD_V14: our own board (hardware/v14-anakart, pins in poc/AnaKart14.h): the module watch's program plus a switched
// camera supply, I2S sound, a DRV2605L, an LSM6DS3TR-C, a satellite receiver that sleeps and a pulse sensor on the skin side.
// NO SUCH BOARD EXISTS YET: it only compiles.
#ifndef REHBER_BOARD_V14
#define REHBER_BOARD_V14 0
#endif
#if REHBER_BOARD_V14
#undef REHBER_BOARD_V13
#define REHBER_BOARD_V13 1          // the same family: a key per pin, dock, reading light, switched amplifier, rest mode
#endif
#ifndef REHBER_BOARD_V13
#define REHBER_BOARD_V13 0
#endif
#if REHBER_BOARD_V13
#undef REHBER_POC_VOICE
#define REHBER_POC_VOICE 1          // the module has a microphone
#define REHBER_POC_OBSTACLE 0
#ifndef REHBER_POC_GLASS_DRUM_DEG
#define REHBER_POC_GLASS_DRUM_DEG 0   // the camera is fixed: straight out of the lid
#endif
// Wireless update (PocUpdate.h): only in a program built with the owner's public key, by scripts/firmware/firmware_release.py.
// The number after the tag tells the server which program runs here ("poc-0.6m.5"); without it none is offered.
#ifndef REHBER_FW_BUILD
#define REHBER_FW_BUILD 1
#endif
#ifndef REHBER_FW_TAG
#define REHBER_FW_STR_(x) #x
#define REHBER_FW_STR(x) REHBER_FW_STR_(x)
#if REHBER_BOARD_V14
#define REHBER_FW_TAG "poc-0.6a"    // no wireless update yet: a package for the module watch must not fit here
#elif defined(REHBER_OTA_KEY)
#define REHBER_FW_TAG "poc-0.6m." REHBER_FW_STR(REHBER_FW_BUILD)
#else
#define REHBER_FW_TAG "poc-0.6m"
#endif
#endif
#endif
#if REHBER_BOARD_V13 && !REHBER_BOARD_V14 && defined(REHBER_OTA_KEY)
#define REHBER_POC_OTA 1
#else
#define REHBER_POC_OTA 0
#endif

// Hardware variant. 0 = the v82 wiring (GY-NEO6MV2 GPS on GPIO13, ERM through a BC337 on GPIO12 by LEDC).
// 1 = voice PoC (TELEFONSUZ_AJAN.md section 2): no GPS, a PDM MEMS microphone (CLK GPIO13, DATA GPIO12) for the
// push-to-talk agent, and the ERM driven by a DRV2605L at I2C 0x5A. Pins: EspCamBoard.h, namespace voice.
// Build it with: --build-property "compiler.cpp.extra_flags=-DREHBER_POC_VOICE=1"
#ifndef REHBER_POC_VOICE
#define REHBER_POC_VOICE 0
#endif
// Satellite receiver: v82 (always on) and the v14 board (asleep until "Neredeyim?" or an SOS; poc/GnssReceiver.h).
#ifndef REHBER_POC_GPS
#define REHBER_POC_GPS (!REHBER_POC_VOICE || REHBER_BOARD_V14)
#endif
// A second motor on the module watch, so that a left turn is felt on the left and a right turn on the right (YOL_TARIFI.md
// section 2). 0 = one motor: left and right are then told apart by their rhythm alone. 1 = the second one is soldered to
// xiaos3::MOTOR_RIGHT and sits on the strap's right side; the one in the case is then "left" and the general one.
#ifndef REHBER_POC_TWO_MOTORS
#define REHBER_POC_TWO_MOTORS 0
#endif
#if REHBER_POC_TWO_MOTORS && (!REHBER_BOARD_V13 || REHBER_BOARD_V14)
#error "REHBER_POC_TWO_MOTORS: only the module watch (REHBER_BOARD_V13) has a drawn place for the second motor"
#endif
// Walking route on the module watch (docs/architecture/YOL_TARIFI.md): it has no satellite receiver, so while it shows the way
// Bluetooth is on and the phone in the pocket gives the position. ESP32-S3 only. NOT TRIED ON A BOARD: camera, Wi-Fi and
// Bluetooth together have not been seen to fit into its memory; 0 takes the feature out and gives Bluetooth's memory back.
#ifndef REHBER_POC_PHONE_POS
#define REHBER_POC_PHONE_POS (REHBER_BOARD_V13 && !REHBER_POC_GPS)
#endif
// Pulse, only when asked for (health/PulseMeter.h): the v14 board's skin-side MAX30101. The number is spoken and forgotten:
// it is not logged, stored or sent anywhere.
#ifndef REHBER_POC_PULSE
#define REHBER_POC_PULSE REHBER_BOARD_V14
#endif
// The motor behind a DRV2605L (voice PoC, v14 board) or behind a transistor (v82 and the module watch).
#define REHBER_POC_DRV2605 (REHBER_POC_VOICE && (!REHBER_BOARD_V13 || REHBER_BOARD_V14))
// Voice build: a recorded question goes through a 120 Hz high-pass and a peak limiter (AudioFrontEnd.h,
// SpeechConditioner). 0 = the older 13 Hz DC filter and int16 clip.
#ifndef REHBER_POC_SPEECH_FRONTEND
#define REHBER_POC_SPEECH_FRONTEND 1
#endif
// Voice build: int8 sound classifier (SoundClassifierInt8.h: ~69 KB less flash, ~48 KB less PSRAM). Off: its
// speed was never measured on a board, and the classic ESP32 has no int8 SIMD.
#ifndef REHBER_POC_SOUND_INT8
#define REHBER_POC_SOUND_INT8 0
#endif
// Short firmware tag sent to the server in X-Device-State ("fw=..."): letters, digits, '.', '-' only.
#ifndef REHBER_FW_TAG
#if REHBER_POC_VOICE
#define REHBER_FW_TAG "poc-0.6v"
#else
#define REHBER_FW_TAG "poc-0.6"
#endif
#endif
// 0 child, 1 standard, 2 senior, 3 expert. Default until the phone's setup or the agent sets one (NVS);
// the phone can also change it with PROFILE_* commands.
#ifndef REHBER_POC_PROFILE
#define REHBER_POC_PROFILE 1
#endif
// Fall detection: 0 = as the profile says (only Senior has it on), 1 = on, 2 = off.
// On for the PoC demo; the thresholds are untuned starting values (FallDetector.h). Default until NVS has one.
#ifndef REHBER_POC_FALL_MODE
#define REHBER_POC_FALL_MODE 1
#endif
// Obstacle sonar when a VL53L1X answers at 0x29 at boot (0 = never start the sensor). The on/off preference
// itself is stored in NVS (agent "obstacle=0|1"); this is its default.
#ifndef REHBER_POC_OBSTACLE
#define REHBER_POC_OBSTACLE 1
#endif
// BLE link to the Android app (Bluedroid). Measured with core 3.3.2: 0 makes the image
// ~730 kB smaller (1.86 MB -> 1.13 MB) and frees ~15 kB of static RAM (heap use not measured).
#ifndef REHBER_POC_BLE
#define REHBER_POC_BLE 1
#endif
// Which MPU6050 axis points along the ToF beam (toward the hand), and its sign. Check once:
// with the forearm held level the serial log must show pitch ~0, aimed at the floor negative.
#ifndef REHBER_IMU_TOF_AXIS
#define REHBER_IMU_TOF_AXIS 1
#endif
#ifndef REHBER_IMU_TOF_SIGN
#define REHBER_IMU_TOF_SIGN 1
#endif
// One-armed control for someone holding a cane (sensors/ArmGesture.h): two quick turns of the forearm stop, listen or
// read. Uses the axis above. 0 until it has been tried on a wrist: its thresholds come from simulated arms.
#ifndef REHBER_POC_ARM_CONTROL
#define REHBER_POC_ARM_CONTROL 0
#endif
// "Rehber" said to the watch starts a question, no key (sensors/WakeWordNet.h). Only while "sesleri dinle" (the sound watch)
// is on: the microphone is open then anyway, and nothing is recorded or sent before the word. Costs battery: the watch cannot
// sleep. 0 until it has been tried on a board with a real microphone; the network has only heard synthetic voices.
#ifndef REHBER_POC_WAKE_WORD
#define REHBER_POC_WAKE_WORD 0
#endif
// Drum angle for reading (deg, 0 = camera looking straight out of the lid).
#ifndef REHBER_POC_READ_ANGLE
#define REHBER_POC_READ_ANGLE 0
#endif
// OV3660 horizontal mirror correction (1 = mirror on; OV2640 default is already right, untouched).
// Measured on AI-Thinker ESP32-CAM with OV3660 (PID 0x3660, 8 Dec 2026): without this, printed text is reversed.
#ifndef REHBER_CAM_OV3660_HMIRROR
#define REHBER_CAM_OV3660_HMIRROR 1
#endif

// ---- Camera mount for the floor scan (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md, sensors/CameraMount.h) ----
// Each frame's X-Glass-Pose is IMU attitude x camera mount, so these must describe the real build: camera axes
// (OpenCV: x image right, y image down, z out of the lens) in the MPU6050 body frame at drum angle 0, and the
// drum's rotation axis there (+angle = right-hand rule; positive servo degrees = longer pulse, ServoDrum.h).
// Derivation (v82/v85 case, poc82.scad; masa testinde ölçülmeli):
//  - Case frame: X along the case (strap lugs at the X ends), Y across it (front Y = 0 = the hand side, poc-tof-engel
//    README "kayışın el tarafında"), Z out of the lid. Forearm = case Y.
//  - MPU6050 (GY-521) flat on the case floor, parts up: chip Z = case +Z. REHBER_IMU_TOF_AXIS/SIGN (Y, +) say chip +Y
//    points toward the hand = case -Y, so chip +X = case -X (right-handed). Values below assume exactly that.
//  - Camera at drum 0 looks straight out of the lid: optical axis = case +Z = chip +Z.
//  - Drum axis = case X (about_axis() in poc82.scad: rotate([a,0,0])). The SG90 sits at the case's low-X end with its
//    shaft toward +X. Assumed: a longer pulse turns it counter-clockwise seen from the horn, i.e. positive about case
//    +X, which tilts the lens toward case -Y (the hand). Case +X = chip -X: drumAxis = chip (-1, 0, 0). Makers differ
//    on this direction: if +REHBER_POC_GLASS_DRUM_DEG tilts the lens toward the elbow, set REHBER_POC_DRUM_SIGN -1
//    (the axes stay as they are).
//  - Image right: the OV2640's flex tail leaves the drum through its back wall (case +Y). Assumed: the tail is at the
//    image's bottom edge (as on ESP-EYE style modules), so image down = case +Y = chip -Y, image right = case +X =
//    chip -X. Least certain value: check with one frame of a known scene (an arrow on the floor) on the bench.
//    With an OV3660 too: the mirror correction above makes text readable but does not show a 180 deg turn (Espressif's
//    own example flips this sensor vertically instead). Upside down = image right is +1, 0, 0.
#if REHBER_BOARD_V14   // fixed in the corner at the thumb side, 50 degrees out of the lid (scripts/hardware/v14_cane_geometry.py)
#define REHBER_CAM_OPTICAL_AXIS 0.5414f, 0.5417f, 0.6430f
#define REHBER_CAM_IMAGE_RIGHT 0.7073f, -0.7069f, 0   // turned upright on the sensor (AnaKart14.h, CAM_VFLIP): image down = away from the lid
#endif
#ifndef REHBER_CAM_OPTICAL_AXIS
#define REHBER_CAM_OPTICAL_AXIS 0, 0, 1
#endif
#ifndef REHBER_CAM_IMAGE_RIGHT
#define REHBER_CAM_IMAGE_RIGHT -1, 0, 0
#endif
#ifndef REHBER_CAM_DRUM_AXIS
#define REHBER_CAM_DRUM_AXIS -1, 0, 0
#endif
// OV2640 stock lens of the AI-Thinker kit: sellers give "66 deg", taken as the diagonal of the 4:3 sensor ->
// ~55 x 43 deg; 54 x 41 is the contract's / server's default (glass.py). Estimate: masa testinde ölçülmeli
// (a ruler at a known distance). SVGA scan frames use the full sensor window, so the angles do not change with size.
#ifndef REHBER_CAM_HFOV_DEG
#define REHBER_CAM_HFOV_DEG 54
#endif
#ifndef REHBER_CAM_VFOV_DEG
#define REHBER_CAM_VFOV_DEG 41
#endif
// Drum angle for the floor scan (deg, positive = lens toward the hand on the left wrist; the runtime mirrors it for
// the right wrist). The FPC was checked to +/-45 deg (poc82.scad probes 3, 37); 40 keeps a margin for servo trim.
// With the forearm pointed down at the floor like a torch the lens then looks along it rather than up.
#ifndef REHBER_POC_GLASS_DRUM_DEG
#define REHBER_POC_GLASS_DRUM_DEG 40
#endif
// Servo direction (ServoMap::sign): 1 = a positive drum angle is a longer pulse; -1 if this servo turns the other way.
#ifndef REHBER_POC_DRUM_SIGN
#define REHBER_POC_DRUM_SIGN 1
#endif
// Camera height above the floor for the scan's distance estimate (cm); 0 = by profile (child 75, others 100).
#ifndef REHBER_POC_GLASS_HEIGHT_CM
#define REHBER_POC_GLASS_HEIGHT_CM 0
#endif
// 1 = one status line per second on the USB serial port (115200 baud), a "pwr:" line beside it and one "ttfa:"
// line per camera read (Deney B; format in README.md).
#ifndef REHBER_POC_LOG
#define REHBER_POC_LOG 1
#endif
// 1 = the MAX30102's IR bursts decide "worn" (off the wrist: no fall alarm, no obstacle pulses, no ordinary
// vibration). The thresholds (PocConfig::wear) are WearFitMonitor's starting values, not measured on this case: a
// threshold that is wrong for the floor window would mute fall detection on the wrist. 0 = the bursts still run
// (IR and temperature in the log, the comfort guard works) but the wristband counts as always worn, as before.
#ifndef REHBER_POC_WEAR_GATE
#define REHBER_POC_WEAR_GATE !REHBER_BOARD_V14   // v14: the sensor is only on the bus while a pulse is measured
#endif
// 1 = the CPU clock follows PocRuntime::cpuMhz() (240 MHz, 80 MHz when idle / off the wrist / hot / survival mode).
// Not available in Bluetooth setup mode. 0 = always the board's 240 MHz, as before 11 Dec 2026.
#ifndef REHBER_POC_DFS
#define REHBER_POC_DFS 1
#endif
// 1 = rest mode (poc/RestSleep.h): two quiet minutes with a still wrist -> camera and Wi-Fi off, light sleep in slices of
// 100 ms; a key, a movement or an alarm ends it. Only the module watch: its keys have a pin each and can wake the chip
// (the other two boards read their keys over I2C). NOT TRIED ON A BOARD; no current was measured.
#ifndef REHBER_POC_REST
#define REHBER_POC_REST REHBER_BOARD_V13
#endif
#if REHBER_POC_REST && !REHBER_BOARD_V13
#error "REHBER_POC_REST needs the module watch (REHBER_BOARD_V13=1)"
#endif
// 1 = the preview's brightness comes from the JPEG's own Huffman data (poc/FrameSharpness.h) instead of an esp_jpeg
// decode at 1/8 scale. The number is the server's own luma (Y): within 1 of 255 of PIL on nine UXGA frames of the
// OV3660 board, and 1-3 above the old (R + 2G + B) / 4 under warm light. Far less work: with the ROM decoder the board
// took ~300 ms per 43 kB and ~430 ms per 131 kB UXGA frame for grab + decode; the probe needs ~60-110 ms by
// instruction count (not timed on the board yet: the "frame: probe" line at the first preview says it). A frame the
// probe refuses still goes to esp_jpeg. 0 = esp_jpeg only, as before 20 Dec 2026.
#ifndef REHBER_POC_FAST_PROBE
#define REHBER_POC_FAST_PROBE 1
#endif
// 1 = a read keeps the sharper of two consecutive UXGA frames, by measured edge energy (poc/FrameSharpness.h, not by
// JPEG size: sensor noise makes a bad frame the bigger file). Costs one frame period (~70-130 ms) and two probes
// (~60-110 ms each) per read, ~0.2-0.35 s by calculation; no extra PSRAM (both frame buffers are held for a moment).
// Off until the board's "burst:" and "ttfa:" lines and the OCR results show it is worth the time.
#ifndef REHBER_POC_READ_BURST
#define REHBER_POC_READ_BURST 0
#endif
// A read frame waits up to this long (ms) for the wrist to stop turning (poc/ShutterGate.h); a wrist that is already
// still costs nothing, one that keeps moving costs the whole time. 400 is the value to try. 0 = no wait, as before:
// the stillness threshold has not been measured on a wrist.
#ifndef REHBER_POC_STILL_WAIT_MS
#define REHBER_POC_STILL_WAIT_MS 0
#endif
