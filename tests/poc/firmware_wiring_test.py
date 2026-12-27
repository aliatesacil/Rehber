#!/usr/bin/env python3
"""Kartta çalışan dosyalarda (Arduino; bilgisayarda derlenmez) tek satırlık bağlantılar: biri silinirse C++ testleri görmez.

Kaynak metnine bakar; kartta denemenin yerini tutmaz."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POC = ROOT / 'firmware' / 'esp32' / 'RehberPoc'


def code(path):
    """The file without its comments."""
    text = path.read_text(encoding='utf-8')
    return re.sub(r'//[^\n]*|/\*.*?\*/', '', text, flags=re.DOTALL)


def body(text, head):
    """The braces after `head`, the inner ones included."""
    at = text.index('{', text.index(head))
    depth = 0
    for n in range(at, len(text)):
        depth += {'{': 1, '}': -1}.get(text[n], 0)
        if depth == 0:
            return text[at:n + 1]
    raise ValueError(head)


class FactoryResetTest(unittest.TestCase):
    def test_every_key_of_the_wearer_is_in_the_list(self):
        settings = code(POC / 'PocSettings.cpp')
        keys = set(re.findall(r'(?:put|get)\w+\("(\w+)"', settings)) | set(re.findall(r'saveString\(p, "(\w+)"', settings))
        keys |= set(re.findall(r'constexpr const char\* k\w*Key = "(\w+)"', settings))
        listed = re.search(r'kWearerKeys\[\] = \{(.*?)\}', code(ROOT / 'firmware' / 'poc' / 'FactoryWipe.h'), re.DOTALL)[1]
        self.assertIn('ct', keys)
        self.assertIn('alm', keys)
        self.assertEqual(keys - {'hcal', 'sos'}, set(re.findall(r'"(\w+)"', listed)))       # the motor's, and an alarm on its way

    def test_the_boot_finishes_it_before_anything_is_read(self):
        start = body(code(POC / 'PocSettings.cpp'), 'uint8_t begin()')
        self.assertIn('finishWipe(p)', start)
        self.assertIn('if (clean && p.begin(kNs, true))', start)
        self.assertLess(start.index('finishWipe(p)'), re.search(r'get(?:Bytes|UShort|UChar)|loadString', start).start())

    def test_an_ordinary_save_finishes_an_open_reset_first(self):
        save = body(code(POC / 'PocSettings.cpp'), 'bool save()')
        self.assertRegex(save, r'if \(p\.isKey\(rehber::poc::kWipeKey\)\) \{\s*forgetSaved\(\);\s*ok = rehber::poc::finishWipe\(p\);')
        self.assertLess(save.index('finishWipe(p)'), save.index('writeAll(p)'))

    def test_the_reset_clears_memory_and_flash(self):
        setup = body(code(POC / 'RehberPoc.ino'), 'void handleSetup(')
        self.assertRegex(setup, r'factoryReset \? poc_settings::resetAndSave\(\) : poc_settings::save\(\)')
        reset = body(setup, 'if (factoryReset)')
        self.assertIn('rt.eraseWearer(now);', reset)
        self.assertIn('hapticThresholdSaved = 0;', reset)


class LinkAndSensorTest(unittest.TestCase):
    def test_only_the_module_watch_has_the_closed_case_limits(self):
        ino = code(POC / 'RehberPoc.ino')
        self.assertRegex(ino, r'#if REHBER_BOARD_V13 && !REHBER_BOARD_V14\n\s*rehber::poc::closedCase\(cfg\);[^\n]*\n#endif')
        self.assertEqual(ino.count('closedCase('), 1)
        self.assertIn('(!resting() || rt.coolingDown())', ino)      # asleep and cooling: the processor is still read, or it never ends
        self.assertIn('wifiOn && clockSet, rt.idleMs(), rt.moving(now));', ino)
        self.assertIn('|| rt.moving(now)) return;', ino)
        self.assertIn('!(heat && rt.holdCamera())', ino)
        self.assertIn('const bool heat = rt.cameraOff() && (heatOff || rt.cameraIdle());', ino)

    def test_the_module_watch_puts_the_sensor_in_standby_and_sleeps_in_the_station(self):
        ino, cam = code(POC / 'RehberPoc.ino'), code(POC / 'PocCamera.cpp')
        self.assertIn('#define CAMERA_STANDBY (REHBER_BOARD_V13 && !REHBER_BOARD_V14)', cam)
        self.assertIn('0x3008, 0xFF, on ? 0x42 : 0x02', body(cam, 'bool sensorStandby('))
        park = body(cam, 'bool park(')
        self.assertLess(park.index('sensorStandby(true)'), park.index('esp_camera_deinit()'))   # its clock stops after the command
        self.assertNotRegex(cam, r'camOk_ && useSize|camOk_ \? freshFrame')      # a sleeping sensor sends no frame: 4 s of waiting
        self.assertIn('poc_cam::park(20, true)', ino)
        rest = body(ino, 'void restStep(')
        self.assertIn('if (!poc_cam::off() && !poc_cam::park(20)) return;', rest)    # the chip sleeps: the driver goes down
        self.assertLess(rest.index('sensors.docked ? GPIO_INTR_LOW_LEVEL : GPIO_INTR_HIGH_LEVEL'), rest.index('esp_light_sleep_start()'))

    def test_only_the_module_watch_watches_the_cell_fill_in_the_station(self):
        self.assertIn('cfg.chargeWatch = REHBER_BOARD_V13 && !REHBER_BOARD_V14;', code(POC / 'RehberPoc.ino'))

    def test_an_sos_takes_the_network_from_a_link_check(self):
        self.assertIn('poc_net::ping(j.meta, &sosWaits)', body(code(POC / 'PocCamera.cpp'), 'void doPing('))
        ping = body(code(POC / 'PocNet.cpp'), 'Ping ping(')
        after = ping[ping.index('tcp.connect('):]
        self.assertGreaterEqual(ping.count('Ping::Cancelled'), 4)            # the name, before and after TCP, the request
        self.assertRegex(after, r'if \(r != ReadResult::Ok && dropped\(\)\) return Ping::Cancelled;\s*if \(r == ReadResult::Network\)')

    def test_an_sos_does_not_wait_for_a_camera_that_does_not_wake(self):
        # The task that takes the pictures also sends the SOS; the driver's own wait for a frame is 4 s, and a wake-up that
        # fails waits, starts the camera again and waits once more.
        cam = code(POC / 'PocCamera.cpp')
        grab = body(cam, 'camera_fb_t* nextFrame(')
        loop = grab[grab.index('for ('):]
        self.assertLess(loop.index('if (sosWaits() ||'), loop.index('esp_camera_available_frames()'))   # asked before every frame,
        self.assertLess(loop.index('esp_camera_available_frames()'), loop.index('esp_camera_fb_get()'))  # also one that lies ready
        self.assertEqual(cam.count('esp_camera_fb_get()'), 1)
        self.assertEqual(grab.count('esp_camera_fb_get()'), 1)
        resume = body(cam, 'void resumeCamera()')
        self.assertRegex(resume, r'if \(needInit_ [^{]*&& !sosWaits\(\)\) \{\s*camOk_ = initCamera\(\);')
        self.assertIn('if (!fb) return sosWaits();', body(cam, 'bool settle()'))     # interrupted is not broken

    def test_an_imu_that_sleeps_or_changed_its_range_is_no_reading(self):
        bus = code(POC / 'PocBus.cpp')
        read = body(bus, 'bool Mpu6050::read(')
        self.assertIn('if (rehber::poc::imuAsleep(b, sizeof b)) return false;', read)
        self.assertLess(read.index('imuAsleep'), read.index('out.axMg'))
        self.assertRegex(read, r'if \(!rehber::poc::sameRange\(now, range_\)\) \{\s*configure\(\);\s*return false;')
        self.assertEqual(read.count('accelMg('), 3)
        self.assertNotIn('4096', read)                                       # the range the chip told, not the one we asked for
        self.assertIn('readReg8(kAddr, 0x1B, range_, 2)', body(bus, 'bool Mpu6050::configure('))

    def test_a_camera_that_rests_is_off_and_a_request_wakes_it(self):
        self.assertIn('rt.cameraOff()', body(code(POC / 'RehberPoc.ino'), 'void powerStep()'))
        camera = code(POC / 'PocCamera.cpp')
        for head in ('void requestPreview()', 'bool requestScanFrame(', 'bool requestLive('):
            request = body(camera, head)                                     # else the job finds no camera: "kamera hatası"
            self.assertLess(request.index('unpark();'), request.index('queue(j)'), head)

    def test_a_silent_imu_is_set_up_again(self):
        loop = code(POC / 'RehberPoc.ino')
        self.assertRegex(loop, r'misses = sensors\.imuFresh \? 0 : uint8_t\(misses \+ 1\);\s*if \(misses >= 25\)')
        self.assertIn('imu.configure()', loop)

    def test_a_silent_key_converter_is_asked_again_and_lets_the_keys_go(self):
        # Until 27 Dec 2026 one failed I2C transfer ended READ, STOP and the SOS chord until the next power-on.
        sensors = body(code(POC / 'RehberPoc.ino'), 'void readSensors(')
        ask = sensors.index('adsWatch.step(now)')
        self.assertLess(ask, sensors.index('if (ads.ok())'))                 # outside it, or it never comes to that
        self.assertRegex(sensors[ask:], r'poc_hw::busRecover\(\)')
        self.assertRegex(sensors, r'if \(adsWatch\.lost\(\)\) \{\s*sensors\.keyRaw = KEY_IDLE_RAW;\s*sensors\.keyFresh = true;')
        got = sensors[sensors.index('if (ads.result(v)) {'):]
        self.assertLess(got.index('adsWatch.answered();'), got.index('ads.channel()'))

    def test_a_camera_that_gives_no_frames_is_started_again_on_every_board(self):
        # Until 27 Dec 2026 a silent sensor on the ESP32-CAM held the task for 8 s at every press and never came back.
        cam = code(POC / 'PocCamera.cpp')
        self.assertRegex(body(cam, 'bool begin('), r'camOk_ = camera && initCamera\(\);\s*needInit_ = camera && !camOk_;')
        resume = body(cam, 'void resumeCamera()')
        self.assertLess(resume.index('if (silent_ && camOk_) cameraDown();'), resume.index('initCamera()'))
        self.assertNotRegex(cam, r'#if CAMERA_STANDBY(?:(?!#endif)[\s\S])*void cameraDown\(')
        self.assertIn('(stoppable && cancelled())', body(cam, 'camera_fb_t* nextFrame('))
        # set by the time without a frame, cleared only by a frame: a cancelled job must not make it forgotten
        self.assertIn('if (waited >= kSilentMs) silent_ = true;', body(cam, 'camera_fb_t* nextFrame('))
        self.assertEqual(len(re.findall(r'\bsilent_ = ', cam)), 4)          # declaration, too long, a frame, cameraDown()
        fresh = body(cam, 'camera_fb_t* freshFrame()')
        self.assertIn('if (!fb) return nullptr;', fresh)                     # not four seconds more
        self.assertEqual(fresh.count('nextFrame(true)'), 2)
        size = body(cam, 'bool useSize(')
        self.assertRegex(size, r'if \(!fb\) \{\s*size_ = FRAMESIZE_INVALID;\s*return false;')

    def test_a_sound_that_cannot_be_decoded_is_not_silence(self):
        audio = code(POC / 'PocAudio.cpp')
        self.assertIn('return outCount > 0 || gen != gen_;', body(audio, 'bool playMp3('))
        self.assertIn('const bool ok = playMp3(buf, n, gen);', body(audio, 'bool playBuffer('))
        self.assertRegex(body(audio, 'void task(void*)'), r'if \(!heard && !playClip\(Prompt::ReadFailed, r\.gen\)\) promptTone\(')

    def test_a_refused_token_is_told_apart_from_a_broken_server(self):
        read = body(code(POC / 'PocNet.cpp'), 'ReadResult postImage(')
        self.assertLess(read.index('if (s.code() == 401 || s.code() == 403) return ReadResult::Denied;'), read.index('s.code() != 200'))

    def test_the_reply_head_has_one_time_limit(self):
        head = body(code(POC / 'PocNet.cpp'), 'ReadResult readHead(')
        self.assertIn('const uint32_t rest = millis() + kIdleMs;', head[:head.index('for (;;)')])
        self.assertIn('readLine(line, sizeof line, rest, cancelled, stop)', body(head, 'for (;;)'))   # not a new limit per line

    def test_the_number_of_an_sos_goes_from_the_flash_to_the_server(self):
        sketch, cam, settings = code(POC / 'RehberPoc.ino'), code(POC / 'PocCamera.cpp'), code(POC / 'PocSettings.cpp')
        self.assertIn('uint32_t newSosId() override { return esp_random(); }', sketch)
        self.assertIn('s.id = rt.sosId();', body(sketch, 'void Io::alert('))
        self.assertIn('req.id = in.id;', body(cam, 'void doSos('))
        self.assertIn('poc_settings::keepSos(record)', body(sketch, 'void Io::keepSos(uint32_t record)'))
        self.assertIn('cfg.keptSos = poc_settings::keptSos();', body(sketch, 'void setup()'))
        self.assertIn('p.putUInt(kSosKey, record) == 4', body(settings, 'bool keepSos(uint32_t record)'))   # kind and number in one write
        self.assertIn('p.getUInt(kSosKey, 0)', body(settings, 'uint32_t keptSos()'))

    def test_the_watch_remembers_which_server_knows_the_number(self):
        net, sketch, settings = code(POC / 'PocNet.cpp'), code(POC / 'RehberPoc.ino'), code(POC / 'PocSettings.cpp')
        self.assertIn('!strcasecmp(line, "X-Sos-Id")) sosIds_ = v[0] == ', body(net, 'ReadResult readHead('))
        self.assertIn('if (head == ReadResult::Ok && code_ == 200 && idOk()) sosIdServer_ = sosIds_ ? mark_ : agent::kNoSosIds;',
                      body(net, 'ReadResult postParts('))
        self.assertIn('mark_ = agent::serverMark(s.url);', body(net, 'bool loadServer('))
        self.assertIn('sensors.sosIds = poc_settings::sosIdServer() == server;', sketch)
        self.assertIn('if (heard == server || heard == agent::kNoSosIds) poc_settings::keepSosIdServer(heard);', sketch)
        keep = body(settings, 'void keepSosIdServer(')
        self.assertLess(keep.index('if (mark == sosIdServer_) return;'), keep.index('p.putUInt(kSosIdKey, mark)'))   # not a write a step
        self.assertIn('sosIdServer_ = 0;', body(settings, 'static void forgetSaved()'))

    def test_the_boot_line_says_why_the_board_started(self):
        self.assertIn('esp_reset_reason()', body(code(POC / 'RehberPoc.ino'), 'void setup()'))


class BluetoothTest(unittest.TestCase):
    """The setup carries the Wi-Fi password and the server's token: no unencrypted write or read (EN 303 645, 5.5-5, 5.5-6)."""

    def test_every_characteristic_asks_for_encryption_on_both_stacks(self):
        # ESP32: Bluedroid, setAccessPermissions(). ESP32-S3: NimBLE, where that function is empty and only the
        # property flags count (BLECharacteristic.cpp of core 3.3.11); there the setup took unencrypted writes until 26 Dec 2026.
        ble = code(POC / 'PocBle.cpp')
        made = re.findall(r'(\w+)\s*=\s*svc->createCharacteristic\(\w+,(.*?)\);', ble, re.DOTALL)
        self.assertEqual(len(made), 4)   # commands, events, setup, and the phone's position
        for name, flags in made:
            name = name.split()[-1]
            self.assertRegex(ble, rf'\b{name}->setAccessPermissions\(ESP_GATT_PERM_\w+_ENCRYPTED\)')
            for kind in ('READ', 'WRITE'):
                if re.search(rf'PROPERTY_{kind}\b', flags):
                    self.assertRegex(flags, rf'PROPERTY_{kind}_ENC\b', name)

    def test_the_controller_is_started_once(self):
        # nimble_port_init() (ESP32-S3) starts the controller itself: a controller that is already on makes it fail with
        # ESP_ERR_INVALID_STATE, and the server of a Bluetooth that did not start is a null pointer.
        begin = body(code(POC / 'PocBle.cpp'), 'bool start(')
        only = re.search(r'#if defined\(CONFIG_BLUEDROID_ENABLED\)(.*?)#endif', begin, re.DOTALL)[1]
        for call in ('btStartMode(', 'esp_bt_controller_mem_release(', 'heap_caps_malloc_extmem_enable(64)'):
            self.assertIn(call, only)
            self.assertEqual(begin.count(call), 1, call)

    def test_a_bluetooth_that_does_not_start_is_told_not_used(self):
        begin = body(code(POC / 'PocBle.cpp'), 'bool start(')
        self.assertRegex(begin, r'= [^;]*BLEDevice::init\(name\);')
        self.assertLess(begin.index('if (!started) return false;'), begin.index('BLEDevice::setMTU('))
        for name, call in (('server', 'createServer()'), ('svc', 'createService('), ('cmd', 'createCharacteristic(kCmd'),
                           ('event_', 'createCharacteristic(kEvent'), ('setup', 'createCharacteristic(kSetup'),
                           ('loc', 'createCharacteristic(kLoc')):
            made = begin.index(call)
            check = re.search(rf'if \([^)]*!{name}\b[^)]*\) return false;', begin)
            self.assertTrue(check and made < check.start(), name)
            used = re.search(rf'\b{name}->', begin)
            self.assertLess(check.start(), used.start(), name)
        ino = code(POC / 'RehberPoc.ino')
        self.assertIn('cfg.setupLink = !plan.refused && (!bleMode || bleOk);', ino)
        self.assertIn('cfg.setupAtBoot = setupAtBoot || setupBoot || plan.refused;', ino)

    def test_a_bluetooth_that_hangs_ends_in_a_restart_that_is_counted(self):
        # NimBLE's BLEDevice::init() waits for its host without a limit, and nobody watches the loop task (core 3.3.11). What
        # becomes of the count: bluetooth_start_test.cpp.
        ble = code(POC / 'PocBle.cpp')
        nimble, other = re.search(r'#if defined\(CONFIG_NIMBLE_ENABLED\)\n([^#]*?bool begin\(.*?)#else(.*?)#endif', ble, re.DOTALL).groups()
        begin = body(nimble, 'bool begin(')
        steps = [begin.index(x) for x in ('esp_task_wdt_add(nullptr)', 'keepHangs(', 'start(name)', 'keepHangs(0)', 'esp_task_wdt_delete(nullptr)')]
        self.assertEqual(steps, sorted(steps))
        self.assertRegex(begin, r'keepHangs\([^;]*\+ 1\)\) && start\(name\)')       # no start that is not counted
        self.assertNotIn('return', begin[steps[1]:steps[4]])                       # and none that leaves the watchdog on
        self.assertRegex(other, r'bool begin\(const char\* name, bool\) \{ return start\(name\); \}')          # ESP32: as it was
        self.assertRegex(other, r'uint8_t hangs\(\) \{ return 0; \}')
        ino = code(POC / 'RehberPoc.ino')
        self.assertIn('bluetoothStart(configured, setupAtBoot || setupBoot, poc_ble::hangs())', ino)
        self.assertIn('bleMode = plan.on || !configured;', ino)
        self.assertIn('const bool bleOk = plan.on && poc_ble::begin("Rehber PoC");', ino)

    def test_the_walking_route_turns_bluetooth_on_and_off_again(self):
        # Module watch, YOL_TARIFI.md section 5: on only while it shows the way. The daily mode of the other boards gives
        # Bluetooth's memory back for good; here it must stay, or the second start is refused by the library.
        ino = code(POC / 'RehberPoc.ino')
        self.assertRegex(ino, r'#if REHBER_POC_BLE && !REHBER_POC_PHONE_POS\s*if \(!bleMode\) esp_bt_controller_mem_release\(')
        self.assertRegex(code(POC / 'Config.h'), r'#define REHBER_POC_PHONE_POS \(REHBER_BOARD_V13 && !REHBER_POC_GPS\)')
        self.assertIn('if (!bleMode) poc_ble::end();', body(ino, 'void Io::stopPhonePosition()'))   # not under the setup's feet
        end = body(code(POC / 'PocBle.cpp'), 'void end()')
        steps = [end.index(x) for x in ('ending_ = true;', 'event_ = nullptr;', 'server->disconnect(', 'BLEDevice::deinit(false);', 'delete c')]
        self.assertEqual(steps, sorted(steps))
        # a position is neither printed nor stored
        for name in ('void phonePositionStep(', 'void Io::requestRoute('):
            self.assertNotRegex(body(ino, name), r'Serial|Preferences|poc_settings')
        self.assertNotIn('Serial', body(code(POC / 'PocNet.cpp'), 'ReadResult postRoute('))

    def test_on_the_street_only_a_phone_that_was_paired_before(self):
        # Pairing asks nobody here: a passer-by could write a false position (a wrong side) or end the way.
        ino, ble = code(POC / 'RehberPoc.ino'), code(POC / 'PocBle.cpp')
        self.assertIn('poc_ble::begin("Rehber PoC", true)', body(ino, 'bool Io::startPhonePosition()'))
        self.assertEqual(ino.count('poc_ble::begin("Rehber PoC")'), 1)   # the setup takes a new phone
        for name in ('CmdCb', 'SetupCb', 'LocCb'):
            self.assertIn(f'class {name} : public WriteCb', ble)
        self.assertRegex(ble, r'if \(!stranger\(d\)\) onWrite\(c\);')
        self.assertRegex(ble, r'if \(\(value & 1\) && !stranger\(desc\)\) sub_ = desc->conn_handle;')
        done = body(ble, 'void onAuthenticationComplete(')
        self.assertLess(done.index('ble_store_util_delete_peer('), done.index('ble_gap_terminate('))   # not "known" next time
        for gone in ('sensors.pos = ', 'sensors.latE7 = sensors.lonE7 = 0;'):
            self.assertIn(gone, body(ino, 'void Io::stopPhonePosition()'))

    def test_a_phone_is_an_encrypted_link_that_asked_for_events(self):
        # NimBLE's BLE2902::getNotifications() is only the characteristic's NOTIFY property: true for every stranger.
        ble = code(POC / 'PocBle.cpp')
        nimble = '\n'.join(re.findall(r'#if defined\(CONFIG_NIMBLE_ENABLED\)(.*?)#(?:else|endif)', ble, re.DOTALL))
        self.assertIn('onSubscribe(', nimble)
        self.assertIn('sec_state.encrypted', nimble)
        self.assertNotIn('getNotifications', nimble)
        self.assertRegex(body(ble, 'void onConnect('), r'forgetPhone\(\);')       # Bluedroid keeps the last phone's 0x2902
        self.assertRegex(ble, r'void forgetPhone\(\) \{\s*link_ = false;\s*if \(ccc_\) ccc_->setNotifications\(false\);')
        self.assertIn('poc_ble::accepted()', code(POC / 'RehberPoc.ino'))
        self.assertRegex(body(ble, 'void onStatus('), r'SUCCESS_NOTIFY')


class OlderHardwareTest(unittest.TestCase):
    def test_both_nrf52_programs_end_at_opcode_22(self):
        # 23 / 24 (SOS_SENT / SOS_FAILED) are refused there; tests/media/all_ages_assist_integration_test.cpp runs one of them
        for name in ('RehberBileklik', 'RehberBileklikV03'):
            text = code(ROOT / 'firmware' / 'nrf52' / name / 'Protocol.h')
            self.assertIn('LIGHT_CHECK=22', text)
            self.assertIn('(p[1]<=STOP_ALL || (p[1]>=WAIT_ACK && p[1]<=LIGHT_CHECK))', text)


class SosAnswerTest(unittest.TestCase):
    def test_the_servers_answer_carries_the_number_of_its_request(self):
        ino, camera = code(POC / 'RehberPoc.ino'), code(POC / 'PocCamera.cpp')
        self.assertIn('s.request = rt.sosRequest();', body(ino, 'void Io::alert('))
        self.assertIn('r.sosRequest = in.request;', body(camera, 'void doSos('))
        self.assertEqual(['r.sos, now, r.sosRequest'], re.findall(r'rt\.onSosResult\((.*?)\);', ino))


class RestartTest(unittest.TestCase):
    """A restart on purpose wipes the memory without a word: a fall being counted down, an SOS, a ringing alarm."""

    def test_every_restart_of_the_sketch_asks_the_runtime_first(self):
        texts = {path.name: code(path) for path in POC.iterdir() if path.suffix in ('.ino', '.cpp', '.h')}
        restart = r'ESP\.restart\(\)|esp_restart\(|rollback_and_reboot\(|esp_deep_sleep'
        self.assertEqual({'RehberPoc.ino': 1, 'PocUpdate.cpp': 2},
                         {name: len(re.findall(restart, text)) for name, text in texts.items() if re.search(restart, text)})
        mode = body(texts['RehberPoc.ino'], 'void modeStep(')
        self.assertRegex(mode, r'if \(poc_audio::busy\(\) \|\| !rt\.mayRestart\(now\)\) return;')
        self.assertLess(mode.index('mayRestart'), mode.index('ESP.restart()'))
        self.assertLess(mode.index('rt.beforeRestart(now);'), mode.index('ESP.restart()'))

    def test_the_old_program_comes_back_only_when_nothing_is_lost(self):
        trial = body(code(POC / 'RehberPoc.ino'), 'void trialStep(')
        self.assertRegex(trial, r'const bool quiet = [^;]*rt\.mayRestart\(now\)')
        self.assertRegex(trial, r'if \(!poc_update::step\(now, partsOk, quiet\)\) return;\s*rt\.beforeRestart\(now\);\s*poc_update::goBack\(\);')

    def test_what_waits_quietly_is_kept_and_taken_back(self):
        ino = code(POC / 'RehberPoc.ino')
        self.assertIn('poc_settings::keepReminders(n)', body(ino, 'void keepReminders('))
        self.assertIn('poc_settings::takeReminders(cfg.keptReminders);', ino)
        take = body(code(POC / 'PocSettings.cpp'), 'void takeReminders(')
        self.assertIn('p.remove(kRemindKey)', take)                                  # a later reset must not bring them back

    def test_the_question_for_help_reaches_the_runtime(self):
        self.assertIn('rt.onAgentReply(r.answer, r.actions, r.mp3 != nullptr, now, r.asksHelp);', code(POC / 'RehberPoc.ino'))
        self.assertIn('res.asksHelp = r == ReadResult::Ok && rep.asksHelp;', code(POC / 'PocCamera.cpp'))
        self.assertRegex(code(POC / 'PocNet.cpp'), r'"X-Agent-Intent"\)\) asksHelp_ = !strcmp\(v, rehber::poc::agent::kHelpIntent\);')
        link = code(ROOT / 'firmware' / 'poc' / 'AgentLink.h')
        intent = re.search(r'kHelpIntent = "(\w+)"', link)[1]
        agent = (ROOT / 'services' / 'ocr' / 'agent.py').read_text(encoding='utf-8')
        self.assertGreaterEqual(agent.count(f"intent='{intent}'"), 3)
        seconds = float(re.search(r'^PENDING_TTL_S = ([\d.]+)', (ROOT / 'services' / 'ocr' / 'dialogue.py').read_text(encoding='utf-8'), re.M)[1])
        self.assertGreater(int(re.search(r'kHelpAnswerMs = (\d+);', link)[1]), seconds * 1000)


if __name__ == '__main__':
    unittest.main()
