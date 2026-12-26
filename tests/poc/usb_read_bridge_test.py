"""USB kablosuyla okuma köprüsü (scripts/hardware/usb_read_bridge.py).

Cihaz (firmware/esp32/RehberUsbRead) aynı protokolü konuşan sahte bir seri portla taklit edilir. Yerel okuma yolu,
PIL ve Tesseract (sistemde ya da .tools/ocr-debs) varsa çizilmiş bir etiketle uçtan uca denenir.
"""
import base64
import datetime
import importlib.util
import io
import json
import queue
import shutil
import struct
import sys
import threading
import time
import unittest
import unittest.mock
import urllib.error
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('usb_read_bridge', ROOT / 'scripts/hardware/usb_read_bridge.py')
ub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ub)

JPEG = b'\xff\xd8' + bytes(range(256)) * 20 + b'\xff\xd9'


def rfrm(jpeg=JPEG):
    return b'RFRM' + struct.pack('<I', len(jpeg)) + jpeg


def rimg(read_id, jpeg=JPEG, crc=None):
    return b'RIMG' + struct.pack('<III', read_id, len(jpeg), zlib.crc32(jpeg) if crc is None else crc) + jpeg


class EncodeTest(unittest.TestCase):
    def test_text_frame_layout(self):
        f = ub.encode_text(7, 'Son kullanma: 12.05.2027')
        self.assertEqual(f[:4], b'RTXT')
        read_id, n, crc = struct.unpack_from('<III', f, 4)
        body = f[16:]
        self.assertEqual((read_id, n, crc), (7, len(body), zlib.crc32(body)))
        self.assertEqual(body.decode('utf-8'), 'Son kullanma: 12.05.2027')

    def test_long_text_is_cut_on_a_character_boundary(self):
        f = ub.encode_text(1, 'ğ' * 5000)   # 2 bytes each: the cut must not split one
        body = f[16:]
        self.assertLessEqual(len(body), ub.MAX_TEXT)
        self.assertEqual(body.decode('utf-8'), 'ğ' * (ub.MAX_TEXT // 2))

    def test_read_command(self):
        self.assertEqual(ub.read_command(42), b'READ 42\n')
        self.assertEqual(ub.read_command(42, flash_duty=0), b'READ 42\n')
        self.assertEqual(ub.read_command(42, flash_duty=140), b'READ 42 F140\n')
        self.assertEqual(ub.read_command(42, flash_duty=999), b'READ 42 F255\n')


class ParserTest(unittest.TestCase):
    def stream(self):
        boot = b'ets Jul 29 2019\r\n\x8f\x00junk\xff\n'   # ROM log at the wrong baud rate
        return (boot + b'\n#RehberUsbRead psram=1\n#ready\n' + rfrm() + b'#LIVE 1\n' + rimg(3)
                + b'\n#READ 3 sent 5124 B 1600x1200\n' + rfrm())

    def expected(self):
        return [('line', '#RehberUsbRead psram=1'), ('line', '#ready'), ('live', JPEG), ('line', '#LIVE 1'),
                ('read', 3, JPEG), ('line', '#READ 3 sent 5124 B 1600x1200'), ('live', JPEG)]

    def test_whole_stream(self):
        self.assertEqual(ub.LinkParser().feed(self.stream()), self.expected())

    def test_byte_by_byte(self):
        p, events = ub.LinkParser(), []
        for b in self.stream():
            events += p.feed(bytes([b]))
        self.assertEqual(events, self.expected())

    def test_bad_crc_is_reported_not_read(self):
        self.assertEqual(ub.LinkParser().feed(rimg(5, crc=1) + rfrm()), [('bad', 5, 'crc'), ('live', JPEG)])

    def test_impossible_length_resyncs_on_next_magic(self):
        junk = b'RFRM' + struct.pack('<I', 10 ** 9)
        self.assertEqual(ub.LinkParser().feed(junk + rfrm()), [('live', JPEG)])

    def test_non_text_lines_are_dropped(self):
        self.assertEqual(ub.LinkParser().feed(b'#ok\n#\xc3\xa7\nplain\n'), [('line', '#ok')])


class FakeDevice:
    """RehberUsbRead's serial side in Python: answers READ with RIMG, acks RTXT with '#TXT <id> ok ...'."""

    def __init__(self, behaviour='ok', jpeg=JPEG):
        self.behaviour, self.jpeg = behaviour, jpeg
        self.out = queue.Queue()
        self.inbox = bytearray()
        self.texts = {}
        self.commands = []
        self.out.put(b'\n#RehberUsbRead psram=1\n#ready\n' + rfrm())

    def live(self, jpeg):
        self.out.put(rfrm(jpeg))

    @property
    def in_waiting(self):
        return self.out.qsize()

    def read(self, n):
        try:
            return self.out.get(timeout=0.05)
        except queue.Empty:
            return b''

    def write(self, data):
        self.inbox += data
        while True:
            if self.inbox[:4] == b'RTXT':
                if len(self.inbox) < 16:
                    return
                read_id, n, crc = struct.unpack_from('<III', self.inbox, 4)
                if len(self.inbox) < 16 + n:
                    return
                body = bytes(self.inbox[16:16 + n])
                del self.inbox[:16 + n]
                ok = zlib.crc32(body) == crc
                self.texts[read_id] = body.decode('utf-8')
                self.out.put(b'#TXT %d %s %d B\n' % (read_id, b'ok' if ok else b'bad', n))
                continue
            cut = self.inbox.find(b'\n')
            if cut < 0:
                return
            line = bytes(self.inbox[:cut]).decode()
            del self.inbox[:cut + 1]
            self.commands.append(line)
            if line.startswith('READ '):
                read_id = int(line.split()[1])
                if self.behaviour == 'ok':
                    self.out.put(rimg(read_id, self.jpeg) + b'\n#READ %d sent %d B 1600x1200\n' % (read_id, len(self.jpeg)))
                elif self.behaviour == 'fail':
                    self.out.put(b'#READ %d fail frame 0\n' % read_id)
                elif self.behaviour == 'corrupt' or (self.behaviour == 'corrupt_once' and read_id == 1):
                    self.out.put(rimg(read_id, self.jpeg, crc=0))
                elif self.behaviour == 'corrupt_once':
                    self.out.put(rimg(read_id, self.jpeg))
                # 'silent': no answer


def _have_pil():
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return True


CAP_LINE = b'#CAP flash=1 night=1 beacon=1 btn=13 pid=0x3660\n'


def _have_cv2_and_segno():
    try:
        import cv2  # noqa: F401
        import segno  # noqa: F401
        import PIL  # noqa: F401
    except ImportError:
        return False
    return True


def qr_jpeg(payload, scale=8):
    import segno
    from PIL import Image
    mat = list(segno.make(payload, error='m', micro=False).matrix_iter(scale=scale, border=4))
    im = Image.new('L', (len(mat[0]), len(mat)))
    im.putdata([15 if cell else 240 for row in mat for cell in row])
    buf = io.BytesIO()
    im.convert('RGB').save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def wait_until(cond, seconds=2.0):
    deadline = time.monotonic() + seconds
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.01)
    return cond()


class BridgeTest(unittest.TestCase):
    def run_bridge(self, behaviour, reader=None, timeout=3.0, steady_wait=0, dev=None, **kw):
        # steady_wait: the shutter's wait is off here (nothing measures the preview); the shutter tests turn it on
        dev = dev or FakeDevice(behaviour)
        seen = []
        reader = reader or (lambda jpeg: seen.append(jpeg) or {'ok': True, 'answer': 'Son kullanma tarihi 12 Mayıs 2027.'})
        b = ub.Bridge(dev, reader, log=lambda *a: None, read_timeout=timeout, **kw)
        b.steady_wait = steady_wait
        t = threading.Thread(target=b.pump, daemon=True)
        t.start()
        self.addCleanup(b.stop.set)
        with b.cond:
            self.assertTrue(b.cond.wait_for(lambda: b.live_n > 0, timeout=2))
        return b, dev, seen

    # --- steady shutter: a manual read waits (at most steady_wait) for a still, sharp preview ----------------------
    def scene(self, b, motion, sharp=50.0, peak=50.0):
        """What auto_loop last measured on the preview (auto_loop does not run here, so nothing overwrites it)."""
        with b.trigger_lock:
            b.trigger.status = {'state': 'armed', 'sharp': sharp, 'peak': peak, 'motion': motion, 'hint': ''}

    def preview(self, dev, every=0.04):
        """The board's preview stream: a frame every `every` seconds until the test ends."""
        stop = threading.Event()

        def run():
            while not stop.wait(every):
                dev.live(JPEG)
        threading.Thread(target=run, daemon=True).start()
        self.addCleanup(stop.set)

    def wait_stage(self, b, stage, seconds=2.0):
        deadline = time.monotonic() + seconds
        while b.status()['stage'] != stage and time.monotonic() < deadline:
            time.sleep(0.005)
        return b.status()['stage']

    def test_steady_scene_is_shot_at_once(self):
        b, dev, seen = self.run_bridge('ok', steady_wait=0.5)
        self.scene(b, motion=0.4)
        r = b.request_read()
        self.assertIsNone(r['error'])
        self.assertEqual(seen, [JPEG])
        self.assertTrue(r['shutter']['steady'])
        self.assertLess(r['shutter']['waited_ms'], 150)
        self.assertEqual((r['shutter']['motion'], r['shutter']['sharp']), (0.4, 50.0))

    def test_moving_scene_waits_at_most_half_a_second(self):
        b, dev, _ = self.run_bridge('ok', steady_wait=0.5)
        self.scene(b, motion=20.0)
        self.preview(dev)                  # new frames keep coming, each one is looked at, none is still
        r = b.request_read()
        self.assertIsNone(r['error'])      # the photo is still taken
        self.assertEqual(r['shutter'], {**r['shutter'], 'steady': False, 'motion': 20.0})
        self.assertTrue(450 <= r['shutter']['waited_ms'] <= 700, r['shutter'])

    def test_blurry_or_past_peak_scene_is_not_steady(self):
        b, _, _ = self.run_bridge('ok', steady_wait=0.2)
        for sharp, peak in ((6.0, 6.0), (30.0, 100.0)):   # flat/very blurry; a sharper distance was just seen
            self.scene(b, motion=0.4, sharp=sharp, peak=peak)
            self.assertFalse(b.wait_steady(0.2)['steady'], (sharp, peak))
        self.scene(b, motion=None)                         # one frame only: no motion measured yet
        self.assertFalse(b.wait_steady(0.2)['steady'])

    def test_shot_as_soon_as_the_scene_settles(self):
        b, dev, _ = self.run_bridge('ok', steady_wait=0.5)
        self.scene(b, motion=20.0)
        self.preview(dev)

        def settle():
            time.sleep(0.15)
            self.scene(b, motion=0.4)
        threading.Thread(target=settle, daemon=True).start()
        r = b.request_read()
        self.assertTrue(r['shutter']['steady'])
        self.assertTrue(120 <= r['shutter']['waited_ms'] <= 350, r['shutter'])   # the next frame after settling

    def test_no_preview_frames_do_not_hang_the_shutter(self):
        # the camera stuck (10 Dec: "kamera takılırsa"): no new preview frame ever arrives to look at
        b, _, _ = self.run_bridge('ok')
        t0 = time.monotonic()
        self.assertIsNone(b.request_read()['error'])
        base = time.monotonic() - t0
        b.steady_wait = 0.5
        self.scene(b, motion=20.0)
        t0 = time.monotonic()
        r = b.request_read()
        extra = time.monotonic() - t0 - base
        self.assertIsNone(r['error'])
        self.assertFalse(r['shutter']['steady'])
        self.assertTrue(450 <= r['shutter']['waited_ms'] <= 700, r['shutter'])
        self.assertLessEqual(extra, 0.7)

    def test_auto_read_does_not_wait_and_cannot_cut_in(self):
        b, dev, _ = self.run_bridge('ok', steady_wait=0.5)
        self.scene(b, motion=20.0)
        r = b.request_read(source='auto')   # the auto trigger fires only on a still, sharp preview anyway
        self.assertEqual(r['shutter'], {'waited_ms': 0, 'steady': True, 'skipped': 'auto'})
        manual = []
        t = threading.Thread(target=lambda: manual.append(b.request_read()), daemon=True)
        t.start()
        self.assertEqual(self.wait_stage(b, 'steadying'), 'steadying')
        self.assertIsNone(b.request_read(source='auto', blocking=False))   # no second READ while it waits
        t.join(3)
        self.assertEqual((r['id'], manual[0]['id']), (1, 2))
        self.assertEqual(sorted(dev.texts), [1, 2])
        self.assertEqual(b.next_id, 3)       # two READs in all

    def test_page_sees_the_shutter_wait(self):
        b, _, _ = self.run_bridge('ok', steady_wait=0.5)
        self.scene(b, motion=20.0)
        t = threading.Thread(target=b.request_read, daemon=True)
        t.start()
        self.assertEqual(self.wait_stage(b, 'steadying'), 'steadying')
        self.assertFalse(b.reading)   # auto_loop keeps measuring the preview the shutter waits on
        t.join(3)
        st = b.status()
        self.assertIsNone(st['stage'])
        self.assertFalse(st['last']['shutter']['steady'])

    def test_steady_wait_zero_turns_the_shutter_off(self):
        b, _, _ = self.run_bridge('ok', steady_wait=0)
        self.scene(b, motion=20.0)
        r = b.request_read()
        self.assertEqual((r['shutter']['skipped'], r['shutter']['steady']), ('off', False))
        self.assertLess(r['shutter']['waited_ms'], 50)

    def test_round_trip_over_the_cable(self):
        b, dev, seen = self.run_bridge('ok')
        r = b.request_read()
        self.assertIsNone(r['error'])
        self.assertEqual(seen, [JPEG])                    # the read frame reached the reader intact
        self.assertEqual(r['answer'], 'Son kullanma tarihi 12 Mayıs 2027.')
        self.assertEqual(dev.texts[r['id']], r['answer'])  # ... and the answer reached the device
        self.assertTrue(r['acked'])
        self.assertEqual(r['jpeg_bytes'], len(JPEG))

    def test_a_question_reaches_the_reader_with_its_frame(self):
        asked = []

        def reader(jpeg, question=None):
            asked.append(question)
            return {'ok': True, 'answer': f'cevap: {question}'}
        b, dev, _ = self.run_bridge('ok', reader=reader)
        r = b.request_read(source='ask', kind='ask', question='Bu ne renk?')
        self.assertEqual((r['answer'], r['question'], r['source']), ('cevap: Bu ne renk?', 'Bu ne renk?', 'ask'))
        self.assertEqual(dev.texts[r['id']], 'cevap: Bu ne renk?')
        b.request_read()                      # a plain read does not pass a question
        self.assertEqual(asked, ['Bu ne renk?', None])
        self.assertEqual(b.last_read_jpeg, JPEG)

    def test_the_page_sees_whether_the_photo_or_the_answer_is_awaited(self):
        go = threading.Event()
        b, _, _ = self.run_bridge('ok', reader=lambda jpeg: go.wait(5) and {'ok': True, 'answer': 'tamam'})
        self.assertIsNone(b.status()['stage'])
        t = threading.Thread(target=b.request_read, daemon=True)
        t.start()
        deadline = time.monotonic() + 3
        while b.status()['stage'] != 'thinking' and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(b.status()['stage'], 'thinking')   # the frame is here; the reader works on it
        go.set()
        t.join(5)
        self.assertIsNone(b.status()['stage'])

    def test_ids_increase_and_answers_stay_paired(self):
        b, dev, _ = self.run_bridge('ok', reader=lambda jpeg: {'ok': True, 'answer': f'{len(jpeg)}'})
        r1, r2 = b.request_read(), b.request_read()
        self.assertEqual((r1['id'], r2['id']), (1, 2))
        self.assertEqual(dev.texts, {1: str(len(JPEG)), 2: str(len(JPEG))})

    def test_device_capture_failure_is_reported(self):
        b, _, seen = self.run_bridge('fail')
        r = b.request_read()
        self.assertIn('cihaz kareyi alamadı', r['error'])
        self.assertEqual(seen, [])

    def test_corrupt_frame_is_not_read(self):
        b, _, seen = self.run_bridge('corrupt')
        r = b.request_read()
        self.assertEqual(r['error'], 'bozuk kare (crc)')
        self.assertEqual(r['attempts'], 2)   # one retry, then give up
        self.assertEqual(seen, [])

    def test_frame_lost_on_the_cable_is_requested_again(self):
        b, dev, seen = self.run_bridge('corrupt_once')
        r = b.request_read()
        self.assertIsNone(r['error'])
        self.assertEqual((r['id'], r['attempts']), (2, 2))
        self.assertEqual(seen, [JPEG])
        self.assertTrue(r['acked'])
        self.assertEqual(list(dev.texts), [2])

    def test_no_text_answer_is_not_retried(self):
        seen = []
        b, _, _ = self.run_bridge('ok', reader=lambda jpeg: seen.append(jpeg) or {'ok': False, 'answer': 'Yazı yok.'})
        r = b.request_read()
        self.assertEqual((r['attempts'], r['answer'], len(seen)), (1, 'Yazı yok.', 1))

    def test_slow_reader_is_waited_for_not_retried(self):
        # 10 Dec 2026 on the board: Gemma 4 E4B + Tesseract took longer than the 8 s cable timeout, so every
        # answer was thrown away, the frame was asked for again and the page said the device sent nothing.
        seen = []

        def slow(jpeg):
            seen.append(jpeg)
            time.sleep(0.6)
            return {'ok': True, 'answer': 'yavaş ama doğru'}
        b, dev, _ = self.run_bridge('ok', reader=slow, timeout=0.2)
        r = b.request_read()
        self.assertIsNone(r['error'])
        self.assertEqual((r['answer'], r['attempts'], len(seen)), ('yavaş ama doğru', 1, 1))
        self.assertTrue(r['acked'])
        self.assertEqual(dev.texts, {1: 'yavaş ama doğru'})

    def test_stuck_reader_is_blamed_not_the_cable(self):
        seen = []

        def stuck(jpeg):
            seen.append(jpeg)
            time.sleep(1.0)
            return {'ok': True, 'answer': 'geç'}
        b, _, _ = self.run_bridge('ok', reader=stuck, timeout=0.2, answer_timeout=0.3)
        r = b.request_read()
        self.assertEqual(r['error'], 'zaman aşımı: okuyucu cevap vermedi')
        self.assertEqual((r['attempts'], len(seen)), (1, 1))   # the intact frame is not asked for again

    def test_frame_for_an_abandoned_read_is_not_read(self):
        seen = []
        b, _, _ = self.run_bridge('ok', reader=lambda jpeg: seen.append(jpeg) or {'ok': True, 'answer': 'x'})
        b._on_event(('read', 99, JPEG))   # no read 99 is waiting
        time.sleep(0.1)
        self.assertEqual(seen, [])

    def test_silent_device_times_out(self):
        b, _, _ = self.run_bridge('silent', timeout=0.3)
        r = b.request_read()
        self.assertIn('zaman aşımı', r['error'])
        self.assertEqual(r['attempts'], 2)
        self.assertFalse(r['acked'])

    # --- 10 Dec 2026 audit -------------------------------------------------------------------------------------
    def test_cancel_stops_the_answer_reaching_the_board_and_the_voice(self):
        # Durdur / Escape / #BTN STOP while the model thinks: the late answer is dropped, not sent nor spoken
        go, said, aborted = threading.Event(), [], []

        def slow(jpeg):
            go.wait(3)
            return {'ok': True, 'answer': 'geç gelen cevap'}
        slow.abort = lambda: aborted.append(True)   # OllamaReader.abort: the model request is cut
        b, dev, _ = self.run_bridge('ok', reader=slow)
        b.speech = lambda text, **kw: said.append(text) or b'RIFF'
        out = []
        t = threading.Thread(target=lambda: out.append(b.request_read()), daemon=True)
        t.start()
        self.assertEqual(self.wait_stage(b, 'thinking'), 'thinking')
        b.cancel_read()
        t.join(3)
        self.assertTrue(out[0]['cancelled'])
        self.assertEqual(aborted, [True])
        go.set()                              # the reader still finishes, after the cancel
        time.sleep(0.4)
        self.assertEqual(dev.texts, {})       # no RTXT on the cable
        self.assertEqual(said, [])            # no voice prepared
        self.assertIsNone(b.last_result)
        self.assertEqual((b.current_read, b.reads), (None, {}))
        r = b.request_read()                  # the next read is not affected
        self.assertEqual(dev.texts, {r['id']: 'geç gelen cevap'})
        self.assertTrue(wait_until(lambda: said == ['geç gelen cevap']))

    def test_a_cancel_just_before_the_answer_is_recorded_still_wins(self):
        b, dev, _ = self.run_bridge('ok')
        real = b._finish

        def finish_then_cancel(read_id, **kw):   # the cancel lands between the RTXT and the page's record
            b.cancel_read()
            real(read_id, **kw)
        b._finish = finish_then_cancel
        r = b.request_read()
        self.assertTrue(r['cancelled'])
        self.assertIsNone(b.last_result)
        self.assertEqual(list(b.recent), [])

    def test_a_pulled_cable_does_not_leave_the_read_behind(self):
        class Unplugged(FakeDevice):
            def write(self, data):
                if data.startswith(b'READ'):
                    raise OSError(5, 'Input/output error')
                super().write(data)
        b, dev, _ = self.run_bridge('ok', dev=Unplugged())
        r = b.request_read()
        self.assertIn('kablo', r['error'])
        self.assertFalse(r['acked'])
        self.assertEqual((b.current_read, b.reads, b.reading), (None, {}, False))
        b2, _, _ = self.run_bridge('ok')
        self.assertIsNone(b2.request_read()['error'])
        self.assertEqual((b2.current_read, b2.reads), (None, {}))   # and on a normal exit

    def test_a_crashing_reader_is_reported_at_once(self):
        def broken(jpeg):
            raise RuntimeError('model çöktü')
        b, dev, _ = self.run_bridge('ok', reader=broken, answer_timeout=5)
        t0 = time.monotonic()
        r = b.request_read()
        self.assertLess(time.monotonic() - t0, 2)
        self.assertIn('okuyucu', r['error'])
        self.assertEqual(dev.texts, {})

    def test_any_voice_taking_keywords_gets_the_profile_rate(self):
        b, _, _ = self.run_bridge('ok')
        b.set_profile('yasli')
        got = []
        b._call_voice(lambda text, **kw: got.append(kw) or b'', 'merhaba', slow=True)
        b._call_voice(lambda text, rate_wpm=None: got.append({'only': rate_wpm}) or b'', 'merhaba')
        b._call_voice(lambda text: got.append('plain') or b'', 'merhaba')
        self.assertEqual(got, [{'rate_wpm': 140, 'slow': True}, {'only': 140}, 'plain'])

    def caps(self, b, dev):
        dev.out.put(CAP_LINE)
        self.assertTrue(wait_until(lambda: b.board_caps.get('flash')))

    def luma(self, b, value):
        with b.trigger_lock:
            b.trigger.status['luma'] = value

    def reads(self, dev):
        return [c for c in dev.commands if c.startswith('READ ')]

    def test_flash_is_a_capture_flash_never_a_torch(self):
        b, dev, _ = self.run_bridge('ok')
        self.caps(b, dev)
        self.luma(b, 160.0)                                  # bright room
        answers = ub.bridge_tools.FLASH_ANSWERS
        self.assertEqual(b.try_instant('Flaş aç')['answer'], answers['on'])
        b.request_read()
        self.assertRegex(self.reads(dev)[-1], r'^READ \d+ F\d+$')   # flash on every read, even in the light
        self.assertEqual(b.try_instant('Flaş oto')['answer'], answers['auto'])
        self.assertEqual(b.flash_mode, 'auto')
        b.request_read()
        self.assertRegex(self.reads(dev)[-1], r'^READ \d+$')        # auto: bright -> no flash
        self.luma(b, 15.0)
        b.request_read()
        self.assertRegex(self.reads(dev)[-1], r'^READ \d+ F\d+$')   # auto: dark -> flash
        self.assertEqual(b.try_instant('Flaşı kapat')['answer'], answers['off'])
        b.request_read()
        self.assertRegex(self.reads(dev)[-1], r'^READ \d+$')        # off: never
        self.assertEqual([c for c in dev.commands if c.startswith('FLASH')], [])   # no torch was ever lit
        b.try_instant('Flaş aç')
        b.request_read(kind='who')                                   # never into a face
        self.assertRegex(self.reads(dev)[-1], r'^READ \d+$')

    def test_flush_ends_boot_junk_before_the_first_read(self):
        b, dev, _ = self.run_bridge('ok', timeout=0.4)
        dev.inbox += b'CA'                  # what was left of a CAP written while the board booted
        r = b.request_read()
        # glued: the board says "#? unknown command", the bridge waits out read_timeout (8 s live) and asks again
        self.assertEqual((dev.commands, r['attempts']), (['CAREAD 1', 'READ 2'], 2))
        b2, dev2, _ = self.run_bridge('ok')
        dev2.inbox += b'CA'
        self.assertTrue(b2.flush_board())
        r = b2.request_read()
        self.assertEqual(dev2.commands, ['CA', 'CAP', 'READ 1'])   # the junk is a line of its own
        self.assertEqual((r['error'], r['attempts']), (None, 1))

    def test_without_cap_the_board_has_no_flash_night_beacon_or_button(self):
        b, dev, _ = self.run_bridge('ok')                   # old firmware: never answers CAP
        self.luma(b, 15.0)
        r = b.try_instant('Flaş aç')
        self.assertEqual(r['answer'], 'Bu kartta flaş yok.')
        st = b.set_flash(mode='on', night=True, beacon=True)
        self.assertEqual((st['flash_mode'], st['night'], st['beacon'], st['flash_available']), ('auto', False, False, False))
        b.request_read()
        self.assertEqual(dev.commands, ['READ 2'])          # id 1 went to the instant answer
        dev.out.put(b'#BTN READ\n#BTN LIGHT\n')
        time.sleep(0.3)
        self.assertEqual((b.next_id, dev.commands), (3, ['READ 2']))

    def test_the_board_reports_keep_the_bridge_in_step(self):
        b, dev, _ = self.run_bridge('ok')
        self.caps(b, dev)
        dev.out.put(b'#NIGHT 1\n#BEACON 1\n#FLASH 80\n')
        self.assertTrue(wait_until(lambda: b.status()['board_flash_duty'] == 80))
        st = b.status()
        self.assertEqual((st['night'], st['beacon'], st['flash_thermal']), (True, True, False))
        b.cancel_read()                                     # Durdur: a lit LED goes off, the walking beacon stays
        self.assertIn('FLASH 0', dev.commands)
        self.assertNotIn('BEACON 0', dev.commands)
        b.try_instant('Flaş aç')
        dev.out.put(b'#FLASH 0 thermal\n#NIGHT 0\n')
        self.assertTrue(wait_until(lambda: b.status()['flash_thermal'] and not b.status()['night']))
        self.assertEqual((b.status()['board_flash_duty'], b.flash_mode), (0, 'on'))   # the user's choice stays
        dev.commands.clear()
        b.cancel_read()                                     # nothing lit: nothing sent
        dev.out.put(b'#FLASH 60\n#BTN STOP\n')              # long press on GPIO13 with the LED lit
        self.assertTrue(wait_until(lambda: 'FLASH 0' in dev.commands))
        self.assertEqual(dev.commands, ['FLASH 0'])

    @unittest.skipUnless(_have_cv2_and_segno(), 'cv2, segno ya da PIL yok')
    def test_qr_is_read_from_the_live_preview_first(self):
        b, dev, _ = self.run_bridge('ok')
        code = qr_jpeg('https://ornek.gov.tr/menu')
        dev.live(code)
        self.assertTrue(wait_until(lambda: b.live_jpeg == code))
        r = b.run_tool('qr')
        self.assertEqual((r['ok'], r['frame'], r['kind']), (True, 'live', 'qr'))
        self.assertIn('ornek.gov.tr', r['answer'])
        self.assertEqual(self.reads(dev), [])                # no UXGA capture
        r = b.ask('Karekodu oku')                            # the same from the ask box
        self.assertEqual((r['ok'], r['frame'], r['question']), (True, 'live', 'Karekodu oku'))
        self.assertEqual(self.reads(dev), [])

    @unittest.skipUnless(_have_cv2_and_segno(), 'cv2, segno ya da PIL yok')
    def test_qr_falls_back_to_a_full_frame(self):
        b, dev, _ = self.run_bridge('ok')
        dev.jpeg = qr_jpeg('Seri 4471')
        dev.live(page_jpeg())                                # no code in the preview
        self.assertTrue(wait_until(lambda: b.live_n >= 2))
        r = b.run_tool('qr')
        self.assertEqual((r['ok'], r['frame'], len(self.reads(dev))), (True, 'read', 1))
        self.assertIn('4471', r['answer'])
        dev.live(qr_jpeg('Seri 9'))                          # a code in an old preview frame is not trusted
        self.assertTrue(wait_until(lambda: b.live_n >= 3))
        b.live_at -= 5
        r = b.run_tool('qr')
        self.assertEqual((r['frame'], len(self.reads(dev))), ('read', 2))

    @unittest.skipUnless(_have_pil(), 'PIL yok')
    def test_colour_and_light_use_only_a_fresh_preview(self):
        b, dev, _ = self.run_bridge('ok', reader=lambda jpeg, question=None: {'ok': True, 'answer': f'okuyucu: {question}'})
        dev.live(page_jpeg())
        self.assertTrue(wait_until(lambda: b.live_n >= 2))
        self.assertEqual(b.run_tool('color')['ask_path'], 'color')
        self.assertEqual(self.reads(dev), [])
        b.live_at -= 5                                       # the camera stopped sending
        self.luma(b, 150.0)
        r = b.run_tool('color')
        self.assertEqual((r['answer'], len(self.reads(dev))), ('okuyucu: Bu ne renk?', 1))
        self.assertIn('ölçülemedi', b.run_tool('light')['answer'])
        self.assertIsNone(b.try_instant('Işık açık mı?'))   # an old light level is not said as now


def _have_local_ocr():
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return bool(shutil.which('tesseract') or (ROOT / '.tools/ocr-debs/root/usr/bin/tesseract').exists())


def _font(size):
    from PIL import ImageFont
    for path in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
                 '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return None


class UnpluggableDevice(FakeDevice):
    """A FakeDevice whose cable can be pulled: then every read and write fails as pyserial's does."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.gone = False
        self.closed = False

    def unplug(self):
        self.gone = True

    def close(self):
        self.closed = True

    @property
    def in_waiting(self):
        if self.gone:
            raise OSError(5, 'Input/output error')
        return self.out.qsize()

    def read(self, n):
        if self.gone:
            raise OSError('device reports readiness to read but returned no data (device disconnected?)')
        return super().read(n)

    def write(self, data):
        if self.gone:
            raise OSError('write failed: device disconnected')
        return super().write(data)


class ReconnectTest(unittest.TestCase):
    """11 Dec 2026: the cable was pulled and plugged back; the pump died and the board came back as /dev/ttyUSB1."""

    def test_pick_port(self):
        pick = ub.pick_port
        ports = [('/dev/ttyS0', None), ('/dev/ttyUSB1', 0x1A86), ('/dev/ttyACM0', 0x303A)]
        self.assertEqual(pick('/dev/ttyUSB1', ports), '/dev/ttyUSB1')
        self.assertEqual(pick('/dev/ttyUSB0', ports), '/dev/ttyUSB1')       # gone: the CH340 wherever it is now
        self.assertEqual(pick('auto', ports), '/dev/ttyUSB1')
        self.assertEqual(pick('auto', [('/dev/ttyS0', None), ('/dev/ttyACM0', 0x303A)]), '/dev/ttyACM0')
        self.assertIsNone(pick('auto', [('/dev/ttyS0', None)]))              # a built-in UART is never the board
        self.assertIsNone(pick('/dev/ttyUSB0', []))

    def start(self, reconnect):
        self.dev = UnpluggableDevice('ok')
        self.logged = []
        b = ub.Bridge(self.dev, lambda jpeg: {'ok': True, 'answer': 'okundu'},
                      log=lambda *a: self.logged.append(' '.join(map(str, a))), read_timeout=3)
        b.steady_wait = 0
        b.reconnect, b.reconnect_every = reconnect, 0.05
        threading.Thread(target=b.pump, daemon=True).start()
        self.addCleanup(b.stop.set)
        with b.cond:
            self.assertTrue(b.cond.wait_for(lambda: b.live_n > 0, timeout=2))
        return b

    def test_a_pulled_cable_is_found_again(self):
        tries, new = [], UnpluggableDevice('ok')

        def reconnect():
            tries.append(1)
            if len(tries) < 3:
                raise OSError('kart yok')   # not plugged back yet
            return new
        b = self.start(reconnect)
        b.set_flash(night=True)            # the user turned night mode on before the cable came out
        self.dev.out.put(CAP_LINE + b'#NIGHT 1\n')
        self.assertTrue(wait_until(lambda: b.night))
        self.dev.unplug()
        self.assertTrue(wait_until(lambda: b.status()['link']['up'] is False))
        self.assertTrue(self.dev.closed)
        t0 = time.monotonic()
        r = b.request_read()
        self.assertLess(time.monotonic() - t0, 1.0)   # no 8 s wait for a frame that cannot come
        self.assertTrue(r['error'].startswith('kablo'), r['error'])
        self.assertTrue(wait_until(lambda: b.status()['link']['up'], seconds=3))
        self.assertEqual((len(tries), b.status()['link']['reconnects']), (3, 1))
        self.assertTrue(wait_until(lambda: 'NIGHT 1' in new.commands))   # first frame: flush, CAP, night again
        self.assertEqual(new.commands[:3], ['', 'CAP', 'NIGHT 1'])
        n = b.live_n
        new.live(JPEG)
        self.assertTrue(wait_until(lambda: b.live_n > n))   # the picture flows again
        r = b.request_read()
        self.assertEqual((r['error'], r['answer']), (None, 'okundu'))
        self.assertTrue(any('yeniden bağlandı' in line for line in self.logged))

    def test_without_reconnect_the_pump_stops_quietly(self):
        b = self.start(None)
        self.dev.unplug()
        self.assertTrue(wait_until(lambda: b.status()['link']['up'] is False))
        r = b.request_read()
        self.assertTrue(r['error'].startswith('kablo'))


WAV = b'RIFF' + b'\x24\x00\x00\x00WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 16000, 32000, 2, 16) + b'data\x00\x00\x00\x00'


class FakeStt:
    """stt_turkish.py --serve in its place: returns the next sentence as Whisper would."""

    def __init__(self, *texts, error=None):
        self.texts, self.error, self.calls = list(texts), error, []
        self.state, self.info = 'ready', {'device': 'cuda', 'model': 'small'}

    def __call__(self, wav):
        self.calls.append(wav)
        if self.error:
            raise self.error
        text = self.texts.pop(0) if self.texts else ''
        return {'ok': bool(text), 'text': text, 'reason': 'ok' if text else 'empty', 'ms': 80.0, 'audio_s': 1.5,
                'speech_s': 1.0, 'avg_logprob': -0.1, 'device': 'cuda'}


class VoiceRequestTest(unittest.TestCase):
    """Konuş / eller serbest: duyulan istek kendi fotoğrafını çeker, cevabı sesli hazırlanır."""

    def setUp(self):
        self.dev = FakeDevice('ok')
        self.asked, self.logged = [], []

        def reader(jpeg, question=None):
            self.asked.append(question)
            return {'ok': True, 'answer': f'cevap: {question}' if question else 'Son kullanma tarihi 12 Mayıs 2027.'}
        self.b = ub.Bridge(self.dev, reader, log=lambda *a: self.logged.append(' '.join(map(str, a))), read_timeout=3)
        self.b.steady_wait = 0
        self.b.speech = lambda text, **kw: b'RIFF' + text.encode('utf-8')
        threading.Thread(target=self.b.pump, daemon=True).start()
        self.addCleanup(self.b.stop.set)
        with self.b.cond:
            self.assertTrue(self.b.cond.wait_for(lambda: self.b.live_n > 0, timeout=2))

    def caps_and_light(self, luma):
        if not self.b.board_caps.get('flash'):
            self.dev.out.put(CAP_LINE)
            self.assertTrue(wait_until(lambda: self.b.board_caps.get('flash')))
        with self.b.trigger_lock:
            self.b.trigger.status['luma'] = luma

    def reads(self):
        return [c for c in self.dev.commands if c.startswith('READ ')]

    def test_hear_only_understands(self):
        self.b.stt = FakeStt('Rehber, bunu oku.')
        h = self.b.hear(WAV, wake=True)
        self.assertEqual((h['ok'], h['action'], h['heard'], h['question'], h['wake']),
                         (True, 'read', 'Rehber, bunu oku.', 'bunu oku.', True))
        self.assertEqual((h['stt']['device'], h['stt']['reason']), ('cuda', 'ok'))
        self.assertEqual(self.b.stt.calls, [WAV])
        self.assertEqual((self.reads(), list(self.b.recent)), ([], []))   # nothing shot, nothing kept

    def test_hands_free_ignores_other_talk_and_does_not_log_it(self):
        self.b.stt = FakeStt('Yarın annemlere gidiyoruz.', 'Yarın annemlere gidiyoruz.')
        h = self.b.hear(WAV, wake=True)
        self.assertEqual((h['action'], h['heard'], h['question']), ('ignore', '', ''))   # not even to the page
        out = self.b.listen(WAV, wake=True)
        self.assertEqual((out['action'], out['voice']), ('ignore', True))
        self.assertEqual((self.reads(), list(self.b.recent)), ([], []))
        self.assertFalse(any('annemlere' in line for line in self.logged))
        self.assertIn('ses: "Rehber" duyulmadı, yok sayıldı', self.logged)   # that it happened, not what was said

    def test_each_request_gets_its_own_photo(self):
        self.caps_and_light(45.0)   # a dim room
        self.b.stt = FakeStt('Bunu oku.', 'Önümde ne var?', 'Önümde ne var?', 'Son kullanma tarihi ne?')
        r = self.b.listen(WAV)
        self.assertEqual((r['action'], r['heard'], r['voice'], r['shot']['name']), ('read', 'Bunu oku.', True, 'text'))
        self.assertRegex(self.reads()[-1], r'^READ \d+ F100$')               # close text, dim: fill flash
        self.assertEqual(r['shot']['flash_duty'], 100)
        r = self.b.listen(WAV)
        self.assertEqual((r['action'], r['shot']['name'], r['question']), ('ask', 'scene', 'Önümde ne var?'))
        self.assertRegex(self.reads()[-1], r'^READ \d+$')                    # a scene: no flash unless dark
        self.caps_and_light(15.0)
        self.b.listen(WAV)
        self.assertRegex(self.reads()[-1], r'^READ \d+ F160$')               # dark: the scene gets light too
        r = self.b.listen(WAV)
        self.assertEqual(r['shot']['name'], 'text')
        self.assertEqual(self.asked, [None, 'Önümde ne var?', 'Önümde ne var?', 'Son kullanma tarihi ne?'])
        wav, err = self.b.speech_for(r['id'])
        self.assertEqual((wav, err), (b'RIFF' + 'cevap: Son kullanma tarihi ne?'.encode(), None))
        self.assertEqual([i.get('heard') for i in self.b.recent][-1], 'Son kullanma tarihi ne?')
        self.assertEqual(self.b.status()['last']['heard'], 'Son kullanma tarihi ne?')

    def test_instant_unclear_wake_and_stop(self):
        self.b.stt = FakeStt('Saat kaç?', '', 'Rehber.', 'Dur.')
        r = self.b.listen(WAV)
        self.assertTrue(r['answer'].startswith('Saat '))
        self.assertEqual((r['shot']['name'], r['instant'], self.reads()), ('none', True, []))   # no photo needed
        r = self.b.listen(WAV)                                             # push-to-talk, nothing understood
        self.assertEqual((r['action'], r['answer']), ('unclear', ub.bridge_tools.WAIT_CUES['unclear']))
        self.assertIsNotNone(self.b.speech_for(r['id'])[0])               # said out loud
        r = self.b.listen(WAV, wake=True)
        self.assertEqual((r['action'], self.reads()), ('wake', []))
        r = self.b.listen(WAV)
        self.assertEqual((r['action'], r['stopped'], r['cancelled']), ('stop', True, True))

    def test_tools_by_voice(self):
        self.b.stt = FakeStt('Karekodu oku', 'Bu kaç liralık?')
        self.b.listen(WAV)
        self.assertEqual(len(self.reads()), 1)                             # no QR on the live frame: a full read
        r = self.b.listen(WAV)
        self.assertEqual((r['action'], r['shot']['name'], r['heard']), ('tool', 'money', 'Bu kaç liralık?'))

    def test_no_recogniser(self):
        h = self.b.hear(WAV)
        self.assertEqual((h['ok'], h['action']), (False, 'off'))
        self.b.stt = FakeStt(error=OSError('connection refused'))
        h = self.b.hear(WAV)
        self.assertEqual(h['action'], 'error')
        self.assertIn('connection refused', h['error'])
        self.b.stt.state, self.b.stt.error = 'error', 'faster-whisper yok'
        self.assertEqual(self.b.hear(WAV)['error'], 'faster-whisper yok')
        self.assertEqual(self.b.status()['stt']['state'], 'error')
        self.assertEqual(self.reads(), [])


class SttClientTest(unittest.TestCase):
    def test_health_transcription_and_errors(self):
        calls = []

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=None):
            url = req if isinstance(req, str) else req.full_url
            calls.append((url, None if isinstance(req, str) else req.data))
            if url.endswith('/health'):
                return Resp(b'{"ok": true, "model": "small", "device": "cuda", "compute_type": "int8_float16"}')
            if req.data == b'bad':
                raise urllib.error.HTTPError(url, 400, 'bad', {}, io.BytesIO('{"error": "WAV değil"}'.encode()))
            return Resp('{"ok": true, "text": "Bu ne renk?"}'.encode())
        c = ub.SttClient('http://127.0.0.1:8097/', opener=opener)
        self.assertEqual(c.state, 'starting')
        self.assertTrue(c.wait_ready(timeout=1, log=lambda *a: None))
        self.assertEqual((c.state, c.info['device']), ('ready', 'cuda'))
        self.assertEqual(c(WAV)['text'], 'Bu ne renk?')
        self.assertEqual(calls[-1], ('http://127.0.0.1:8097/stt', WAV))
        with self.assertRaisesRegex(ValueError, 'WAV değil'):
            c(b'bad')

    def test_a_dead_server_is_started_again(self):
        alive = {'up': False}

        class Proc:
            def __init__(self, code):
                self.code = code

            def poll(self):
                return self.code

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=None):
            if not alive['up']:
                raise urllib.error.URLError(ConnectionRefusedError(111, 'refused'))
            url = req if isinstance(req, str) else req.full_url
            return Resp(b'{"ok": true, "device": "cpu"}' if url.endswith('/health') else '{"ok": true, "text": "Dur."}'.encode())
        c = ub.SttClient(opener=opener)
        c.state, c.process, c.log = 'ready', Proc(-15), lambda *a: None   # killed
        started = []

        def spawn():
            started.append(1)
            alive['up'] = True
            return Proc(None)
        c.spawn = spawn
        with self.assertRaisesRegex(OSError, 'yeniden başlıyor'):
            c(WAV)
        self.assertEqual(started, [1])
        self.assertTrue(wait_until(lambda: c.state == 'ready'))
        self.assertEqual(c(WAV)['text'], 'Dur.')
        alive['up'] = False
        with self.assertRaises(OSError):   # still running (poll() is None): not started twice
            c(WAV)
        self.assertEqual(started, [1])

    def test_a_server_that_never_comes_up(self):
        def opener(req, timeout=None):
            raise urllib.error.URLError('refused')
        c = ub.SttClient(opener=opener)
        msgs = []
        self.assertFalse(c.wait_ready(timeout=0.6, log=msgs.append))
        self.assertEqual(c.state, 'error')
        self.assertTrue(msgs and 'Konuş' in msgs[0])


@unittest.skipUnless(_have_local_ocr(), 'PIL ya da Tesseract yok')
class HttpTest(unittest.TestCase):
    """The page's endpoints over real HTTP: a fake device on the cable, a fake reader."""

    def setUp(self):
        self.dev = FakeDevice('ok')
        self.asked = []

        def reader(jpeg, question=None):
            self.asked.append(question)
            return {'ok': True, 'answer': f'cevap: {question}' if question else 'okundu'}
        self.b = ub.Bridge(self.dev, reader, log=lambda *a: None, read_timeout=3)
        self.b.frame_wait = 0.3
        self.b.steady_wait = 0   # nothing measures the preview here: the shutter would always wait it out
        threading.Thread(target=self.b.pump, daemon=True).start()
        self.addCleanup(self.b.stop.set)
        srv = ub.serve_http(self.b, 0)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.base, self.token = f'http://127.0.0.1:{srv.server_address[1]}', srv.token
        with self.b.cond:
            self.assertTrue(self.b.cond.wait_for(lambda: self.b.live_n > 0, timeout=2))

    def get(self, path, token=True):
        req = urllib.request.Request(self.base + path, headers={'X-Bridge-Token': self.token} if token else {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def post(self, path, obj):
        req = urllib.request.Request(self.base + path, data=json.dumps(obj).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', 'X-Bridge-Token': self.token})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b'{}')

    def post_wav(self, path, data, token=True):
        req = urllib.request.Request(self.base + path, data=data, method='POST',
                                     headers={'Content-Type': 'audio/wav', **({'X-Bridge-Token': self.token} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, (json.loads(body) if body.startswith(b'{') else {})

    def test_spoken_request_over_http(self):
        self.assertEqual(self.post_wav('/hear', WAV)[1]['action'], 'off')     # no recogniser: the page hides Konuş
        self.assertIsNone(json.loads(self.get('/status')[2])['stt'])
        self.b.stt = FakeStt('Rehber, bu ne renk?', 'Bunu oku')
        self.assertEqual(json.loads(self.get('/status')[2])['stt']['state'], 'ready')
        code, h = self.post_wav('/hear?wake=1', WAV)
        self.assertEqual((code, h['action'], h['tool'], h['question']), (200, 'tool', 'color', 'bu ne renk?'))
        code, r = self.post_wav('/listen', WAV)
        self.assertEqual((code, r['action'], r['heard'], r['shot']['name']), (200, 'read', 'Bunu oku', 'text'))
        self.assertEqual(self.post_wav('/hear', WAV, token=False)[0], 403)
        self.assertEqual(self.post_wav('/hear', b'not audio')[0], 400)
        self.assertEqual(self.post_wav('/hear', b'')[0], 400)
        self.assertEqual(len(self.b.stt.calls), 2)                            # refused bodies never reached Whisper

    def test_the_page_says_what_it_heard(self):
        code, r = self.post('/ask', {'question': 'Önümde ne var?', 'heard': 'Rehber, önümde ne var?'})
        self.assertEqual((code, r['heard'], r['voice'], r['shot']['name']), (200, 'Rehber, önümde ne var?', True, 'scene'))
        code, r = self.post('/read', {'heard': 'Bunu oku'})
        self.assertEqual((r['heard'], r['shot']['name']), ('Bunu oku', 'text'))
        code, r = self.post('/ask', {'question': 'Bu ne?'})
        self.assertNotIn('heard', r)                                           # typed: no "Duyulan"
        items = json.loads(self.get('/recent')[2])['results']
        self.assertEqual([i.get('heard') for i in items], ['Rehber, önümde ne var?', 'Bunu oku', None])

    def test_frames_come_one_by_one_and_never_hang(self):
        code, headers, body = self.get('/frame?after=-1')
        self.assertEqual((code, body), (200, JPEG))
        n = int(headers['X-Frame-N'])
        self.assertEqual(self.get(f'/frame?after={n}')[0], 204)   # nothing newer within frame_wait: no hang
        self.dev.live(JPEG)
        code, headers, _ = self.get(f'/frame?after={n}')
        self.assertEqual((code, int(headers['X-Frame-N'])), (200, n + 1))
        self.assertEqual(self.get(f'/frame?after={n + 50}')[0], 200)   # the bridge restarted: start over
        self.assertEqual(self.get('/frame?after=-1', token=False)[0], 403)

    def test_ask_sends_the_question_with_a_fresh_frame(self):
        code, r = self.post('/ask', {'question': '  Bu ne renk? '})
        self.assertEqual((code, r['answer'], r['question'], r['source']), (200, 'cevap: Bu ne renk?', 'Bu ne renk?', 'ask'))
        self.assertEqual(self.asked, ['Bu ne renk?'])
        for bad in ({'question': ''}, {'question': '   '}, {'question': 'x' * 201}, {'question': 7}, {}):
            self.assertEqual(self.post('/ask', bad)[0], 400, bad)
        self.assertEqual(len(self.asked), 1)                    # nothing was read for a bad question

    def test_the_last_read_photo_can_be_shown(self):
        self.assertEqual(self.get('/last.jpg')[0], 404)
        self.post('/read', {})
        code, headers, body = self.get('/last.jpg')
        self.assertEqual((code, body, headers['Content-Type']), (200, JPEG, 'image/jpeg'))
        self.assertEqual(self.get('/last.jpg', token=False)[0], 403)

    def test_recent_answers_survive_a_page_reload(self):
        self.assertEqual(json.loads(self.get('/recent')[2]), {'results': []})
        self.post('/read', {})
        self.post('/ask', {'question': 'Bu ne?'})
        got = json.loads(self.get('/recent')[2])['results']
        self.assertEqual([(r['answer'], r.get('question')) for r in got], [('okundu', None), ('cevap: Bu ne?', 'Bu ne?')])
        self.assertNotIn('jpeg', got[0])                    # no photo bytes in the list
        self.assertEqual(self.get('/recent', token=False)[0], 403)

    def test_no_voice_means_no_speech(self):
        self.post('/read', {})
        self.assertFalse(json.loads(self.get('/status', token=False)[2])['speech'])
        self.assertEqual(self.get('/speech?id=1')[0], 404)

    def test_the_answer_can_be_heard_in_the_wrist_voice(self):
        said = []
        self.b.speech = lambda text: said.append(text) or b'RIFF-' + text.encode('utf-8')
        code, r = self.post('/read', {})
        self.assertTrue(json.loads(self.get('/status', token=False)[2])['speech'])
        code, headers, body = self.get(f'/speech?id={r["id"]}')
        self.assertEqual((code, headers['Content-Type'], body), (200, 'audio/wav', 'RIFF-okundu'.encode('utf-8')))
        self.get(f'/speech?id={r["id"]}')
        self.assertEqual(said, ['okundu'])                   # made once (ahead of time), then served from memory
        self.assertEqual(self.get('/speech?id=999')[0], 404)
        self.assertEqual(self.get('/speech?id=x')[0], 404)
        self.assertEqual(self.get(f'/speech?id={r["id"]}', token=False)[0], 403)

    def test_the_first_sentence_is_served_before_the_rest_is_made(self):
        second = threading.Event()

        class Voice(ub.PiperVoice):
            def __init__(self):
                pass

            def stream(self, text, rate_wpm=None, slow=False):
                yield b'RIFF1-' + str(rate_wpm).encode()
                second.wait(5)
                yield b'RIFF2'
        self.b.speech = Voice()
        _, r = self.post('/read', {})
        url = f'/speech?id={r["id"]}&part='
        code, headers, body = self.get(url + '0')
        self.assertEqual((code, headers['X-Speech-More'], body), (200, '1', b'RIFF1-165'))
        second.set()
        code, headers, body = self.get(url + '1')
        self.assertEqual((code, body), (200, b'RIFF2'))
        self.assertEqual(self.get(url + '2')[0], 204)            # nothing after the last one
        self.assertEqual(self.get(url + '1')[1]['X-Speech-More'], '0')
        self.assertEqual(self.get(f'/speech?id={r["id"]}')[2], b'RIFF1-165RIFF2')      # the old way: all of it
        self.assertEqual(self.get('/speech?id=999&part=0')[0], 404)
        self.assertEqual(self.get(url + '0', token=False)[0], 403)

    def test_a_voice_that_breaks_half_way_serves_what_it_made(self):
        class Voice(ub.PiperVoice):
            def __init__(self):
                pass

            def stream(self, text, rate_wpm=None, slow=False):
                yield b'RIFF1'
                raise OSError('piper yok')
        self.b.speech = Voice()
        _, r = self.post('/read', {})
        self.assertEqual(self.get(f'/speech?id={r["id"]}&part=0')[2], b'RIFF1')
        self.assertEqual(self.get(f'/speech?id={r["id"]}&part=1')[0], 503)          # an error, not "that was all"
        self.assertEqual(self.get(f'/speech?id={r["id"]}')[0], 503)

    def test_a_broken_voice_does_not_break_the_read(self):
        def broken(text):
            raise OSError('piper yok')
        self.b.speech = broken
        code, r = self.post('/read', {})
        self.assertEqual((code, r['answer']), (200, 'okundu'))
        self.assertEqual(self.get(f'/speech?id={r["id"]}')[0], 503)

    def test_the_page_loads_nothing_from_outside(self):
        code, _, body = self.get('/', token=False)
        page = body.decode()
        self.assertEqual(code, 200)
        self.assertIn(self.token, page)
        self.assertNotRegex(page, r'(?i)(?:src|href)\s*=\s*["\']?(?:https?:)?//')   # no CDN, font or script from outside
        self.assertNotIn('@import', page)
        for element_id in ('video', 'read', 'stop', 'question', 'ask', 'answer', 'profiles',
                           'tool-qr', 'tool-money', 'tool-color', 'tool-seeker', 'flash-btn',
                           'night', 'beacon', 'listen-slow', 'help-open'):
            self.assertIn(f'id="{element_id}"', page, element_id)

    def test_instant_local_questions_skip_camera_and_product_date_does_not(self):
        with self.b.trigger_lock:
            self.b.trigger.status['luma'] = 18.0
        code, r = self.post('/ask', {'question': 'Saat kaç?'})
        self.assertEqual((code, r['instant'], r['intent']), (200, True, 'time'))
        self.assertIn('Saat ', r['answer'])
        code, r = self.post('/ask', {'question': 'Işık açık mı?'})
        self.assertEqual((code, r['instant'], r['intent']), (200, True, 'light'))
        self.assertIn('Karanlık', r['answer'])
        code, r = self.post('/ask', {'question': 'Yavaş tekrar et'})
        self.assertEqual((code, r['instant'], r['slow']), (200, True, True))
        self.assertIn('Karanlık', r['answer'])
        code, r = self.post('/ask', {'question': 'Yaşlı profiline geç'})
        self.assertEqual((code, r['instant'], self.b.profile), (200, True, 'yasli'))
        self.assertEqual(self.asked, [])                         # zero camera captures for instant Q&A!

        # Product expiry date MUST NOT be intercepted as today's calendar date
        code, r = self.post('/ask', {'question': 'Son kullanma tarihi ne?'})
        self.assertEqual(code, 200)
        self.assertFalse(r.get('instant', False))
        self.assertEqual(self.asked, ['Son kullanma tarihi ne?'])

    def test_profile_flash_caps_and_board_button_events(self):
        self.dev.out.put(b'#CAP flash=1 night=1 beacon=1 btn=13 pid=0x3660\n')
        deadline = time.monotonic() + 2
        while not self.b.board_caps.get('flash') and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(self.b.board_caps.get('flash'))

        code, st = self.post('/profile', {'profile': 'yasli'})
        self.assertEqual((code, st['profile']), (200, 'yasli'))
        code, st = self.post('/flash', {'mode': 'on', 'night': True, 'beacon': True})
        self.assertEqual((code, st['flash_mode'], st['night'], st['beacon']), (200, 'on', True, True))
        self.assertEqual([c for c in self.dev.commands if c.startswith('FLASH')], [])   # capture flash, no torch
        self.assertIn('NIGHT 1', self.dev.commands)
        self.assertIn('BEACON 1', self.dev.commands)

        # Auto-flash in dark environment appends F<duty> to READ command
        self.post('/flash', {'mode': 'auto'})
        with self.b.trigger_lock:
            self.b.trigger.status['luma'] = 15.0
        code, _ = self.post('/read', {})
        self.assertEqual(code, 200)
        self.assertTrue(any(c.startswith('READ ') and ' F' in c for c in self.dev.commands), self.dev.commands)

        # Optional physical button on GPIO13: LIGHT emits instant light answer via on_result
        got = []
        self.b.on_result = got.append
        self.dev.out.put(b'#BTN LIGHT\n')
        deadline = time.monotonic() + 2
        while not got and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]['kind'], 'light')

    def test_the_bridge_profile_given_on_the_command_line_wins_over_the_page(self):
        # 10 Dec audit: a Kıdemli choice stored in the browser overrode `--profile uzman` at every page load
        page = self.get('/', token=False)[2].decode()
        self.assertIn('data-profile="yetiskin"', page)
        self.assertIn('data-profile-source="default"', page)   # nobody chose: the page may restore its own
        self.b.set_profile('uzman', source='cli')
        page = self.get('/', token=False)[2].decode()
        self.assertIn('data-profile="uzman"', page)
        self.assertIn('data-profile-source="cli"', page)
        st = json.loads(self.get('/status', token=False)[2])
        self.assertEqual((st['profile'], st['profile_source']), ('uzman', 'cli'))
        code, st = self.post('/profile', {'profile': 'yasli'})
        self.assertEqual((code, st['profile'], st['profile_source']), (200, 'yasli', 'page'))

    def test_tools_cue_slow_speech_and_cancel(self):
        # Tool endpoints: light (instant), invalid (400), qr, money
        self.dev.jpeg = page_jpeg()
        self.dev.live(page_jpeg())
        time.sleep(0.05)
        code, r_light = self.post('/tool', {'tool': 'light'})
        self.assertEqual((code, r_light['kind'], r_light['ok']), (200, 'light', True))
        code, r_col = self.post('/tool', {'tool': 'color'})
        self.assertEqual((code, r_col['kind']), (200, 'color'))
        code, r_qr = self.post('/tool', {'tool': 'qr'})
        self.assertEqual((code, r_qr['kind']), (200, 'qr'))
        code, r_money = self.post('/tool', {'tool': 'money'})
        self.assertEqual((code, r_money['kind']), (200, 'money'))
        self.assertEqual(self.post('/tool', {'tool': 'bogus'})[0], 400)

        # Cue & slow speech endpoints
        calls = []

        def voice(text, rate_wpm=None, slow=False):
            calls.append((text, rate_wpm, slow))
            return b'RIFF' + text.encode('utf-8')

        self.b.speech = voice
        code, hdrs, body = self.get('/cue?name=filler_read')
        self.assertEqual((code, hdrs['Content-Type'], body), (200, 'audio/wav', 'RIFFOkuyorum.'.encode('utf-8')))
        self.assertEqual(self.get('/cue?name=yok')[0], 404)
        self.assertEqual(self.get('/cue?name=filler_read', token=False)[0], 403)
        # Warm-up: every waiting cue is ready before the first read (a slow natural voice must not delay "Okuyorum.").
        self.b.warm_cues().join(timeout=5)
        spoken = {t for t, _, _ in calls}
        self.assertTrue(set(ub.bridge_tools.WAIT_CUES.values()) <= spoken)
        n = len(calls)
        self.get('/cue?name=still')
        self.assertEqual(len(calls), n)   # served from the cache
        # Pre-rendered natural-voice cues (chatterbox_voice.py --cues) win over the live voice, without calling it.
        tmp = Path(self.enterContext(__import__('tempfile').TemporaryDirectory()))
        (tmp / 'slow.wav').write_bytes(b'RIFF-natural-slow')
        self.b.cue_dir = tmp
        code, hdrs, body = self.get('/cue?name=slow')
        self.assertEqual((code, body), (200, b'RIFF-natural-slow'))
        self.assertEqual(len(calls), n)
        self.b.cue_dir = tmp / 'yok'   # a missing folder falls back to the live voice
        self.assertEqual(self.get('/cue?name=steady')[0], 200)
        self.b.cue_dir = None

        code, r = self.post('/read', {})
        self.assertEqual(code, 200)
        code, _, _ = self.get(f'/speech?id={r["id"]}&slow=1')
        self.assertEqual(code, 200)
        self.assertTrue(any(slow is True for _, _, slow in calls), calls)

        # Cancel interrupts an in-progress slow read
        self.dev.behaviour = 'silent'
        holder = []
        t = threading.Thread(target=lambda: holder.append(self.post('/read', {})))
        t.start()
        deadline = time.monotonic() + 2
        while (self.b.current_read is None or not self.b.reading) and time.monotonic() < deadline:
            time.sleep(0.01)
        code, c = self.post('/cancel', {})
        self.assertEqual((code, c['cancelled']), (200, True))
        t.join(timeout=3)
        self.assertEqual(len(holder), 1)
        self.assertTrue(holder[0][1].get('cancelled') or holder[0][1].get('error') == 'cancelled')


class PiperVoiceTest(unittest.TestCase):
    def test_runs_piper_with_the_voice_and_returns_the_wav(self):
        seen = {}

        def run(cmd, input, timeout, check, capture_output):
            seen.update(cmd=cmd, input=input)
            Path(cmd[cmd.index('--output_file') + 1]).write_bytes(b'RIFFwav')
            return None
        voice = ub.PiperVoice('/x/piper', '/x/tr.onnx', run=run)
        self.assertEqual(voice('Önünde bir kupa var.'), b'RIFFwav')
        self.assertEqual(seen['cmd'][:3], ['/x/piper', '--model', '/x/tr.onnx'])
        self.assertEqual(seen['input'], 'Önünde bir kupa var.'.encode('utf-8'))
        self.assertNotIn('--length_scale', seen['cmd'])

        voice('Yavaş oku.', rate_wpm=140, slow=True)
        self.assertIn('--length_scale', seen['cmd'])
        ls = float(seen['cmd'][seen['cmd'].index('--length_scale') + 1])
        self.assertGreater(ls, 1.2)

    def test_numbers_are_spoken_turkish_and_the_wav_is_mastered(self):
        import wave as wave_mod
        seen = {}

        def run(cmd, input, timeout, check, capture_output):
            seen.update(cmd=cmd, input=input)
            buf = io.BytesIO()
            with wave_mod.open(buf, 'wb') as w:   # a quiet tone with a second of silence on each side
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                t = [int(800 * __import__('math').sin(2 * 3.14159 * 300 * i / 16000)) for i in range(8000)]
                w.writeframes(bytes(32000) + b''.join(v.to_bytes(2, 'little', signed=True) for v in t) + bytes(32000))
            Path(cmd[cmd.index('--output_file') + 1]).write_bytes(buf.getvalue())
            return None
        voice = ub.PiperVoice('/x/piper', '/x/tr.onnx', run=run)
        wav = voice('SKT 12.2027, 500 mg, günde 2x1. Tutar 12,50 TL. Saat 23:50.')
        spoken = seen['input'].decode('utf-8')
        self.assertFalse(any(ch.isdigit() for ch in spoken), spoken)
        for words in ('son kullanma tarihi', 'Aralık iki bin yirmi yedi', 'beş yüz miligram', 'iki kere bir',
                      'on iki lira elli kuruş', 'yirmi üç elli'):
            self.assertIn(words, spoken)
        self.assertEqual(seen['cmd'][seen['cmd'].index('--noise_scale') + 1], '0.45')
        self.assertEqual(seen['cmd'][seen['cmd'].index('--noise_w') + 1], '0.6')
        with wave_mod.open(io.BytesIO(wav), 'rb') as w:   # silence trimmed, level raised
            self.assertLess(w.getnframes() / w.getframerate(), 0.75)
            frames = w.readframes(w.getnframes())
        peak = max(abs(int.from_bytes(frames[i:i + 2], 'little', signed=True)) for i in range(0, len(frames), 2))
        self.assertGreater(peak, 3000)

    def test_natural_voice_uses_the_server_and_falls_back_to_piper(self):
        calls = []

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        state = {'up': True}

        def opener(req, timeout):
            url = req if isinstance(req, str) else req.full_url
            calls.append(url)
            if not state['up']:
                raise OSError('connection refused')
            if url.endswith('/health'):
                return Resp(b'{"ok": true}')
            body = json.loads(req.data)
            self.assertEqual(body['text'], 'Saat 23:50.')   # the server normalises itself
            return Resp(b'RIFF-natural')

        piper_calls = []

        def piper(text, rate_wpm=None, slow=False):
            piper_calls.append((text, rate_wpm, slow))
            return b'RIFF-piper'
        v = ub.NaturalVoice('http://127.0.0.1:8096', piper, opener=opener, retry_s=60.0)
        self.assertTrue(v.available())
        self.assertEqual(v('Saat 23:50.'), b'RIFF-natural')
        self.assertEqual((v.last_used, piper_calls), ('chatterbox', []))
        state['up'] = False
        self.assertEqual(v('Saat 23:50.', rate_wpm=140, slow=True), b'RIFF-piper')
        self.assertEqual((v.last_used, piper_calls), ('piper', [('Saat 23:50.', 140, True)]))
        n = len(calls)
        self.assertEqual(v('Saat 23:50.'), b'RIFF-piper')   # down: not retried on every answer
        self.assertEqual(len(calls), n)
        self.assertFalse(v.available())

    # --- 20 Dec 2026: a voice that stays loaded, sentence by sentence, at the listener's speed ------------------
    @staticmethod
    def tone(seconds=0.5, sr=22050, hz=300):
        import math
        import wave as wave_mod
        buf = io.BytesIO()
        with wave_mod.open(buf, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(b''.join(int(9000 * math.sin(2 * math.pi * hz * i / sr)).to_bytes(2, 'little', signed=True)
                                   for i in range(int(seconds * sr))))
        return buf.getvalue()

    @staticmethod
    def seconds(wav):
        import wave as wave_mod
        with wave_mod.open(io.BytesIO(wav)) as w:
            return w.getnframes() / w.getframerate()

    def test_the_loaded_voice_is_used_cached_and_backed_by_the_command(self):
        asked, runs = [], []

        class Live:
            usable, broken = True, False

            def wav(live, spoken, scale, timeout=None):
                asked.append((spoken, scale))
                if live.broken:
                    raise ub.tts.SpeechUnavailable('worker')
                return self.tone()

        def run(cmd, input, timeout, check, capture_output):
            runs.append(input.decode('utf-8'))
            Path(cmd[cmd.index('--output_file') + 1]).write_bytes(b'RIFFcommand')
        live = Live()
        voice = ub.PiperVoice('/x/piper', '/x/tr.onnx', run=run, live=live)
        first = voice('Doz: 500 mg', rate_wpm=165)
        self.assertEqual(voice('Doz: 500mg', rate_wpm=165), first)                 # said alike: from memory
        self.assertEqual((asked, runs), ([('Doz: beş yüz miligram', 1.0)], []))
        voice('Doz: 500 mg', rate_wpm=140)
        self.assertEqual(asked[-1], ('Doz: beş yüz miligram', 1.18))
        live.broken = True
        self.assertEqual(voice('Merhaba.'), b'RIFFcommand')
        live.usable = False                                                         # gave up: not asked again
        n = len(asked)
        self.assertEqual(voice('Günaydın.'), b'RIFFcommand')
        self.assertEqual((len(asked), runs), (n, ['Merhaba.', 'Günaydın.']))

    def test_answers_come_sentence_by_sentence(self):
        said = []
        voice = ub.PiperVoice('/x/piper', '/x/tr.onnx', live=type('L', (), {
            'usable': True, 'wav': lambda live, spoken, scale, timeout=None: said.append(spoken) or self.tone()})())
        stream = voice.stream('Bu bir ilaç kutusu. Doz 500 mg olarak yazılmış. Son kullanma tarihi 12.2027 görünüyor.')
        next(stream)
        self.assertEqual(said, ['Bu bir ilaç kutusu.'])
        self.assertEqual(len(list(stream)), 2)
        self.assertEqual(said[1:], ['Doz beş yüz miligram olarak yazılmış.',
                                    'Son kullanma tarihi Aralık iki bin yirmi yedi görünüyor.'])

    def test_join_wavs(self):
        one, two = self.tone(0.5), self.tone(0.5, sr=24000)
        self.assertEqual(ub.join_wavs([one]), one)
        self.assertAlmostEqual(self.seconds(ub.join_wavs([one, two, one])), 1.5 + 2 * 0.15, delta=0.01)
        self.assertEqual(ub.join_wavs([b'RIFFa', b'RIFFb']), b'RIFFaRIFFb')

    def chatterbox(self, chunk):
        """The real server of chatterbox_voice.py on a free port; only the GPU model is a fake."""
        import collections
        import chatterbox_voice as cb
        voice = cb.ChatterboxTurkish.__new__(cb.ChatterboxTurkish)
        voice.sr, voice.device, voice.lock, voice.cache, voice.cache_dir = 24000, 'cpu', threading.Lock(), collections.OrderedDict(), None
        voice._chunk = chunk
        ready, box = threading.Event(), []
        threading.Thread(target=cb.serve, args=(0, voice, lambda httpd: (box.append(httpd), ready.set())), daemon=True).start()
        ready.wait(5)
        self.addCleanup(box[0].server_close)
        self.addCleanup(box[0].shutdown)
        return f'http://127.0.0.1:{box[0].server_port}'

    def test_chatterbox_streams_the_first_sentence_while_the_next_is_made(self):
        import numpy as np
        go_on, made = threading.Event(), []

        def chunk(text, slow, seed=None):
            if made:
                go_on.wait(5)
            made.append((text, slow))
            return 0.3 * np.sin(2 * np.pi * 220 * np.arange(24000) / 24000)
        v = ub.NaturalVoice(self.chatterbox(chunk), None)
        self.assertTrue(v.available())
        stream = v.stream('Önünde bir otobüs durağı var. Tabelada Kadıköy yazıyor. Saat 23:50.', rate_wpm=165)
        first = next(stream)
        self.assertEqual(made, [('Önünde bir otobüs durağı var.', False)])          # heard before the second exists
        self.assertAlmostEqual(self.seconds(first), 1.0, delta=0.03)
        go_on.set()
        self.assertEqual(len(list(stream)), 2)
        self.assertEqual([text for text, _ in made[1:]], ['Tabelada Kadıköy yazıyor.', 'Saat yirmi üç elli.'])
        self.assertEqual(v.last_used, 'chatterbox')
        # the listener's speed: yaşlı 140 -> 18 % longer, uzman 220 -> 25 % shorter, and the cached sound is reused
        n = len(made)
        self.assertAlmostEqual(self.seconds(v('Önünde bir otobüs durağı var.', rate_wpm=140)), 1.18, delta=0.04)
        self.assertAlmostEqual(self.seconds(v('Önünde bir otobüs durağı var.', rate_wpm=220)), 0.75, delta=0.04)
        self.assertEqual(len(made), n)

    def test_a_broken_stream_is_finished_by_piper_without_gaps_or_repeats(self):
        import numpy as np
        made = []

        def chunk(text, slow, seed=None):
            if made:
                raise RuntimeError('CUDA out of memory')
            made.append(text)
            return 0.3 * np.sin(2 * np.pi * 220 * np.arange(24000) / 24000)
        piper = []
        v = ub.NaturalVoice(self.chatterbox(chunk), lambda text, rate_wpm=None, slow=False: piper.append((text, rate_wpm)) or b'RIFFp')
        with unittest.mock.patch('sys.stderr', io.StringIO()):
            got = list(v.stream('Birinci cümle burada biter. İkinci cümle burada biter. Üçüncü cümle burada biter.', rate_wpm=140))
        self.assertEqual(made, ['Birinci cümle burada biter.'])
        self.assertEqual(piper, [('İkinci cümle burada biter.', 140), ('Üçüncü cümle burada biter.', 140)])
        self.assertEqual((len(got), v.last_used), (3, 'piper'))
        self.assertEqual(list(v.stream('Dördüncü cümle burada biter.')), [b'RIFFp'])   # down: straight to Piper

    def test_found_only_when_both_piper_and_the_voice_exist(self):
        tmp = Path(self.enterContext(__import__('tempfile').TemporaryDirectory()))
        model = tmp / 'tr.onnx'
        self.assertIsNone(ub.PiperVoice.find(model, piper=str(tmp / 'piper')))
        model.write_bytes(b'x')
        piper = tmp / 'piper'
        piper.write_text('#!/bin/sh\n')
        piper.chmod(0o755)
        self.assertIsInstance(ub.PiperVoice.find(model, piper=str(piper)), ub.PiperVoice)
        self.assertIsNone(ub.PiperVoice.find(tmp / 'yok.onnx', piper=str(piper)))


class LocalReaderTest(unittest.TestCase):
    def test_paragraph_that_came_back_empty_is_read(self):
        # 8 Dec 2026: with the engine's BMP at PIL's default 96 dpi, Tesseract answered "Empty page!!" for this
        # clean paragraph, and the 180-degree retry then returned mirrored garbage. Same layout as that frame.
        from PIL import Image, ImageDraw, ImageFont
        regular = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
        if not regular.exists():
            self.skipTest('DejaVuSans.ttf yok')
        font = ImageFont.truetype(str(regular), 30)
        lines = ('Ağaçların gölgesinde dinlenen öğrenciler, öğretmenlerinin anlattığı hikâyeyi dikkatle dinlediler.',
                 "1937 yılının bahar mevsimi idi. Gazi Orman Çiftliği'ne, Akköprü tarafındaki yoldan gidiyorduk.",
                 'Aşağıdaki metinleri okuyunuz. Sizden istenen çalışmayı bu metinlere göre yapınız.')
        img = Image.new('L', (1600, 1200), 217)   # the failing frame's exact layout (benchmark seed 23, image 2)
        d = ImageDraw.Draw(img)
        for i, line in enumerate(lines):
            d.text((103, 357 + i * 46), line, fill=25, font=font)
        img = img.rotate(-1.9217, fillcolor=228, resample=Image.BICUBIC)
        buf = io.BytesIO()
        img.convert('RGB').save(buf, 'JPEG', quality=80)
        r = ub.LocalReader(mode='full')(buf.getvalue())
        self.assertTrue(r['ok'], r)
        self.assertIn('gölgesinde', r['full_text'])
        self.assertIn('Akköprü', r['full_text'])

    def test_reads_a_drawn_label_through_the_bridge(self):
        from PIL import Image, ImageDraw
        font = _font(40)
        if font is None:
            self.skipTest('TTF yazı tipi yok')
        img = Image.new('RGB', (1600, 1200), (235, 235, 230))
        d = ImageDraw.Draw(img)
        for i, line in enumerate(('PARACETAMOL 500 MG', 'SON KULLANMA 12.2027', 'PARTI 4471')):
            d.text((300, 450 + i * 60), line, fill=(15, 15, 15), font=font)
        buf = io.BytesIO()
        img.save(buf, 'JPEG', quality=90)
        jpeg = buf.getvalue()

        dev = FakeDevice('ok', jpeg=jpeg)
        b = ub.Bridge(dev, ub.LocalReader(mode='full'), log=lambda *a: None, read_timeout=30)
        threading.Thread(target=b.pump, daemon=True).start()
        self.addCleanup(b.stop.set)
        r = b.request_read()
        self.assertIsNone(r['error'])
        self.assertTrue(r['ok'])
        self.assertIn('PARACETAMOL', r['answer'].upper())
        self.assertTrue(r['acked'])
        self.assertEqual(dev.texts[r['id']], r['answer'])

    def test_expiry_and_dose_together_without_the_model(self):
        label = 'PAROL 500 mg\nGünde 2 kez tok karnına\nSKT: 12.2099'
        reader = ub.LocalReader()

        class Engine:   # Engine.ask answers the first intent of a question
            def ask(self, jpeg, question='', **kw):
                return {'ok': True, 'full_text': label, 'answer': 'PAROL: 500 mg.' if 'Dozu' in question
                        else 'Son kullanma tarihi 12.2099.'}
        reader.engine = Engine()
        out = reader(b'jpeg', question='Son kullanma tarihi ve dozu ne?')
        self.assertIn('12.2099', out['answer'])
        self.assertIn('500 mg', out['answer'])
        self.assertEqual(reader(b'jpeg', question='Son kullanma tarihi ne?')['answer'], 'Son kullanma tarihi 12.2099.')

    def test_each_part_of_a_question_is_compared_with_the_second_reading(self):
        # Red team, 22 Dec 2026: the combined question was answered from the raw text of the first channel.
        sys.path.insert(0, str(ROOT / 'tests/service'))
        self.addCleanup(sys.path.remove, str(ROOT / 'tests/service'))
        import ocr_fakes
        from offline_check_test import page_jpeg
        first, second = 'PAROL 500 mg\nSKT: 08.2099', 'PAROL 50 mg\nSKT: 08.2095'
        reader = ub.LocalReader()

        def run(cmd, **kw):
            if cmd[0] == 'tesseract':
                ocr_fakes.write_reading(cmd, second if cmd[2].endswith('ocr_second') else first)
        with unittest.mock.patch('app.subprocess.run', side_effect=run):
            for question in ('Son kullanma tarihi ve dozu ne?', 'Dozu ve son kullanma tarihi ne?', 'Dozu ne?'):
                out = reader(page_jpeg(), question=question)
                self.assertNotRegex(json.dumps(out, ensure_ascii=False).split('"timing_ms"')[0], r'\d', question)
            self.assertEqual(out['answer'].count('Bileğini'), 1)
            second = first
            answer = reader(page_jpeg((260, 180)), question='Son kullanma tarihi ve dozu ne?')['answer']
        self.assertIn('08.2099', answer)
        self.assertIn('500 mg', answer)


class AutoTriggerTest(unittest.TestCase):
    """Kareler sayıyla temsil edilir: iki kare arasındaki fark = |a - b|. Kareler 1/8 s arayla gelir."""

    def trig(self, **kw):
        return ub.AutoTrigger(diff=lambda a, b: abs(a - b), **kw)

    def feed(self, t, frames, start=0.0, dt=0.125):
        return [t.update(scene, sharp, start + i * dt) for i, (scene, sharp) in enumerate(frames)]

    def test_fires_after_three_still_sharp_frames(self):
        self.assertEqual(self.feed(self.trig(), [(0, 50)] * 5), [False, False, False, True, True])

    def test_moving_frames_do_not_fire(self):
        t = self.trig()
        self.assertFalse(any(self.feed(t, [(i * 5, 50) for i in range(10)])))
        self.assertEqual(t.status['hint'], 'Sabit tutun.')

    def test_flat_or_very_blurry_scene_does_not_fire(self):
        t = self.trig()
        self.assertFalse(any(self.feed(t, [(0, 6)] * 10)))
        self.assertIn('bulanık', t.status['hint'])

    def test_dark_or_covered_camera_does_not_fire(self):
        # sensor noise in the dark looks "sharp" (a face-down board fired a read on 8 Dec); brightness gates it
        t = self.trig()
        self.assertFalse(any(t.update(0, 80, i * 0.125, luma=12) for i in range(10)))
        self.assertIn('karanlık', t.status['hint'])
        self.assertEqual((t.status['luma'], t.status['light_level']), (12.0, 'dark'))
        self.assertTrue(t.update(0, 80, 1.25, luma=140))
        self.assertEqual((t.status['luma'], t.status['light_level']), (140.0, 'bright'))

    def test_waits_for_the_sharp_distance(self):
        # the page passed through focus (100) and is held still at a blurry distance (40): no read yet ...
        t = self.trig(window=4.0)
        self.assertFalse(any(self.feed(t, [(i * 5, 100) for i in range(3)] + [(20, 40)] * 8)))
        self.assertIn('Daha net', t.status['hint'])
        # ... brought back to the sharp distance and held: reads at once
        self.assertTrue(self.feed(t, [(20, 95)], start=1.5)[0])

    def test_held_at_a_blurry_distance_reads_once_the_sharp_moment_is_old(self):
        t = self.trig(window=1.0)   # the OCR's own "bulanık" answer then tells the user
        self.assertTrue(any(self.feed(t, [(i * 5, 100) for i in range(3)] + [(20, 40)] * 20)))

    def test_same_page_is_not_read_again_until_it_changes(self):
        t = self.trig(settle=0.5)
        self.assertTrue(self.feed(t, [(0, 50)] * 4)[-1])
        t.read_done(1.0)
        self.assertFalse(any(self.feed(t, [(0.5, 50)] * 24, start=1.0)))   # 3 s, same page
        self.assertEqual(t.state, 'cooldown')
        self.assertIn('Yeni sayfa', t.status['hint'])
        self.assertTrue(self.feed(t, [(30, 50)] * 5, start=4.0)[-1])       # a new page, held still


def page_jpeg(blur=0, shift=0, size=(640, 480)):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    img = Image.new('L', (640, 480), 232)
    d = ImageDraw.Draw(img)
    for y in range(40, 440, 24):
        for x in range(30, 600, 40):
            d.rectangle([x, y, x + 6 + (x * 7 + y) % 25, y + 10], fill=20)   # word-like blocks
    if shift:
        img = ImageChops.offset(img, shift, 0)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if size != img.size:
        img = img.resize(size)
    buf = io.BytesIO()
    img.convert('RGB').save(buf, 'JPEG', quality=88)
    return buf.getvalue()


@unittest.skipUnless(_have_pil(), 'PIL yok')
class FrameMetricsTest(unittest.TestCase):
    def test_defocus_lowers_sharpness(self):
        s0, _, _ = ub.frame_metrics(page_jpeg())
        s3, _, _ = ub.frame_metrics(page_jpeg(blur=3))
        self.assertGreater(s0, 3 * s3)
        self.assertGreater(s3, 0)

    def test_motion_is_zero_for_the_same_frame_and_grows_with_shift(self):
        _, a, _ = ub.frame_metrics(page_jpeg())
        _, b, _ = ub.frame_metrics(page_jpeg())
        _, c, _ = ub.frame_metrics(page_jpeg(shift=4))
        _, d, _ = ub.frame_metrics(page_jpeg(shift=32))
        self.assertEqual(ub.mean_abs_diff(a, b), 0)
        self.assertLess(ub.mean_abs_diff(a, c), ub.mean_abs_diff(a, d))
        self.assertGreater(ub.mean_abs_diff(a, d), 10.0)   # a new view re-arms the trigger

    def test_other_sizes_are_measured_at_vga_and_torn_frames_raise(self):
        s, small, luma = ub.frame_metrics(page_jpeg(size=(1600, 1200)))
        self.assertGreater(s, 0)
        self.assertEqual(small.size, (80, 60))
        self.assertGreater(luma, 150)   # light page with dark blocks
        jpeg = page_jpeg()
        with self.assertRaises(OSError):
            ub.frame_metrics(jpeg[:len(jpeg) // 2])


@unittest.skipUnless(_have_pil(), 'PIL yok')
class AutoReadTest(unittest.TestCase):
    def test_reads_a_held_page_once_and_the_next_page_again(self):
        import time
        dev = FakeDevice('ok')
        seen = []
        b = ub.Bridge(dev, lambda jpeg: seen.append(jpeg) or {'ok': True, 'answer': f'sayfa {len(seen)}'},
                      log=lambda *a: None, trigger=ub.AutoTrigger(settle=0.2))
        results = []
        b.on_result = results.append
        b.auto = True
        threading.Thread(target=b.pump, daemon=True).start()
        threading.Thread(target=b.auto_loop, daemon=True).start()
        self.addCleanup(b.stop.set)

        def hold(jpeg, seconds):
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                dev.live(jpeg)
                time.sleep(0.04)

        hold(page_jpeg(), 2.0)              # held still: one read, then cooldown on the same page
        self.assertEqual([r['answer'] for r in results], ['sayfa 1'])
        hold(page_jpeg(shift=200), 2.0)     # next page
        self.assertEqual([r['answer'] for r in results], ['sayfa 1', 'sayfa 2'])
        self.assertTrue(all(r['source'] == 'auto' and r['acked'] for r in results))
        self.assertEqual(sorted(dev.texts.values()), ['sayfa 1', 'sayfa 2'])

    def test_the_steady_shutter_waits_on_the_live_measurement(self):
        # the shutter waits before `reading` is set, so auto_loop measures the very frames it waits on
        import time
        dev = FakeDevice('ok')
        b = ub.Bridge(dev, lambda jpeg: {'ok': True, 'answer': 'x'}, log=lambda *a: None)
        b.steady_wait = 1.0
        threading.Thread(target=b.pump, daemon=True).start()
        threading.Thread(target=b.auto_loop, daemon=True).start()
        stop = threading.Event()
        self.addCleanup(stop.set)
        self.addCleanup(b.stop.set)

        def held():
            while not stop.wait(0.04):
                dev.live(page_jpeg())
        threading.Thread(target=held, daemon=True).start()
        r = b.request_read()
        self.assertTrue(r['shutter']['steady'], r['shutter'])
        self.assertLess(r['shutter']['waited_ms'], 600)
        self.assertGreater(r['shutter']['sharp'], 10)

    def test_off_by_default_and_status_says_when_to_press(self):
        import time
        dev = FakeDevice('ok')
        b = ub.Bridge(dev, lambda jpeg: {'ok': True, 'answer': 'x'}, log=lambda *a: None)
        threading.Thread(target=b.pump, daemon=True).start()
        threading.Thread(target=b.auto_loop, daemon=True).start()
        self.addCleanup(b.stop.set)
        for _ in range(25):
            dev.live(page_jpeg())
            time.sleep(0.04)
        st = b.status()
        self.assertFalse(st['auto'])
        self.assertIsNone(b.last_result)
        self.assertIn('Oku', st['hint'])
        self.assertGreater(st['sharp'], 10)

    def test_each_measurement_names_its_preview_frame(self):
        # the page's light seeker counts "3 stable frames" by this number, not by its own status polls
        import time
        dev = FakeDevice('ok')
        b = ub.Bridge(dev, lambda jpeg: {'ok': True, 'answer': 'x'}, log=lambda *a: None)
        threading.Thread(target=b.pump, daemon=True).start()
        threading.Thread(target=b.auto_loop, daemon=True).start()
        self.addCleanup(b.stop.set)
        seen = set()
        for _ in range(10):
            dev.live(page_jpeg())
            time.sleep(0.05)
            seen.add(b.status()['frame_n'])
        self.assertGreaterEqual(len(seen - {None}), 5)
        self.assertTrue(wait_until(lambda: b.status()['frame_n'] == b.live_n))
        st1 = b.status()
        time.sleep(0.2)
        self.assertEqual(b.status()['frame_n'], st1['frame_n'])   # no new frame: same number


class CleanTranscriptionTest(unittest.TestCase):
    def test_leaks_markers_and_none_are_removed(self):
        self.assertEqual(ub.clean_transcription('<start_of_image> SORU [?] KİTAPÇIK\nSALON NO. NONE\nNONE'),
                         'SORU KİTAPÇIK\nSALON NO.')
        self.assertEqual(ub.clean_transcription('NONE'), '')

    def test_arrow_glyphs_are_not_spoken(self):
        # 10 Dec 2026: "Hamitler 9 $\\rightarrow$" would have been read out as "dolar rightarrow"
        self.assertEqual(ub.clean_transcription('Hamitler 9 $\\rightarrow$'), 'Hamitler 9')
        self.assertEqual(ub.clean_transcription('← Terminal\nÇatah ↗'), 'Terminal\nÇatah')
        self.assertEqual(ub.clean_transcription('Fiyat $5'), 'Fiyat $5')

    def test_repeated_digits_are_kept_and_only_line_loops_collapse(self):
        self.assertEqual(ub.clean_transcription('0 0 0 0 0 0 0 0 0 0 4'), '0 0 0 0 0 0 0 0 0 0 4')   # a real number
        self.assertEqual(ub.clean_transcription('SKT\nSKT\nx'), 'SKT\nSKT\nx')                        # twice is fine
        self.assertEqual(ub.clean_transcription('a\nb\nb\nb\nb\nc'), 'a\nb\nc')                        # a loop


NO_LOOK = {'sign': 'none', 'speed_value': '', 'mandatory': 'none', 'destinations': [], 'object': '', 'confidence': 'high'}


@unittest.skipUnless(_have_pil(), 'PIL yok')
class OllamaReaderTest(unittest.TestCase):
    """The model's and Tesseract's readings are faked; the answer goes through the real services/ocr pipeline
    (answer_question, verify_critical_values, compose_speech)."""
    TODAY = datetime.date(2026, 12, 8)

    def reader(self, vlm_text='', ocr_text='', fail=None, done='stop', look=None, look_fail=None, web=None,
               summary=None, ask=None):
        calls = []

        def generate(body):
            calls.append(body)
            if 'format' in body and 'images' not in body:   # --web: one sentence from the search results
                return {'response': json.dumps(summary or {'relevant': False, 'sentence': ''}), 'done_reason': 'stop'}
            if 'format' in body and 'answer' in body['format']['properties']:   # a question about the picture
                return {'response': ask if isinstance(ask, str) else json.dumps(ask), 'done_reason': 'stop'}
            if 'format' in body:   # the second call: road sign / object, JSON
                if look_fail is not None:
                    raise look_fail
                return {'response': look if isinstance(look, str) else json.dumps(look or NO_LOOK), 'done_reason': 'stop'}
            if fail is not None:
                raise fail
            return {'response': vlm_text, 'done_reason': done}

        return ub.OllamaReader(generate=generate, ocr=lambda jpeg, image, diag: ocr_text, today=self.TODAY,
                               web=web), calls

    def test_confirmed_values_are_spoken(self):
        label = 'Parasetamol 500 mg tablet. Son kullanma tarihi 12.2027.'
        r, calls = self.reader(label, ocr_text=label)
        out = r(page_jpeg())
        self.assertTrue(out['ok'])
        self.assertIn('500 mg', out['answer'])
        self.assertIn('2027', out['answer'])
        self.assertNotIn('doğrulayamadım', out['answer'])
        self.assertEqual({c['kind']: c['status'] for c in out['checked']}, {'expiry': 'verified', 'dosage': 'verified'})
        self.assertEqual(out['reader'], ub.VLM_DEFAULT)
        body = calls[0]
        self.assertEqual((body['options']['temperature'], body['options']['num_predict']), (0, 600))
        self.assertEqual(body['prompt'], ub.VLM_PROMPT)
        self.assertTrue(body['images'][0])

    def test_invented_expiry_day_is_not_spoken(self):
        # 8 Dec 2026: Gemma 3n read the label's "12.2027" as "12.02.2027"; Tesseract had the real value
        r, _ = self.reader('Parasetamol 500 mg tablet. Son kullanma tarihi 12.02.2027.',
                           ocr_text='Parasetamol 500 mg tablet. Son kullanma tarihi 12.2027.')
        out = r(page_jpeg())
        self.assertNotIn('12.02', out['answer'])
        self.assertNotIn('2027', out['answer'])
        self.assertIn('doğrulayamadım', out['answer'])
        self.assertNotEqual({c['kind']: c['status'] for c in out['checked']}['expiry'], 'verified')

    def test_unconfirmed_dose_is_never_spoken(self):
        r, _ = self.reader('Parasetamol 500 mg tablet. Günde en fazla dört tablet.', ocr_text='')   # Tesseract: nothing
        out = r(page_jpeg())
        self.assertNotIn('500', out['answer'])
        self.assertIn('Doz', out['answer'])

    def test_text_without_critical_numbers_is_spoken_as_read(self):
        r, _ = self.reader('SORU KİTAPÇIK NUMARASI\nSALON NO.', ocr_text='')
        out = r(page_jpeg())
        self.assertTrue(out['ok'])
        self.assertIn('KİTAPÇIK', out['answer'])
        self.assertEqual(out['checked'], [])

    def test_no_text_gives_the_retake_hint(self):
        r, _ = self.reader('NONE')
        out = r(page_jpeg())
        self.assertFalse(out['ok'])
        self.assertEqual(out['answer'], r.app.guidance_hint(out['diagnosis'], 'yetiskin'))

    def test_model_down_does_not_speak_tesseract(self):
        # 10 Dec 2026: on battery every read timed out and Tesseract's reading was spoken ("SİNCAN OM/DIŞ Har.
        # ANKAR."); the user asked for Gemma to do the reading. Tesseract now only checks numbers.
        r, calls = self.reader(fail=urllib.error.URLError('connection refused'),
                               ocr_text='Aşağıdaki metinleri okuyunuz. Sizden istenen çalışmayı yapınız.')
        out = r(page_jpeg())
        self.assertFalse(out['ok'])
        self.assertEqual(out['answer'], ub.OllamaReader.VLM_FAILED)
        self.assertNotIn('okuyunuz', out['answer'])
        self.assertIn('URLError', out['vlm_error'])
        self.assertEqual(len(calls), 1)   # no second look without a reading

    # --- second look: road signs and objects (scene_look) -------------------------------------------------------
    def look(self, **kw):
        return {**NO_LOOK, **kw}

    def test_stop_sign_is_named_with_its_meaning(self):
        r, calls = self.reader('DUR', look=self.look(sign='stop', confidence='high'))
        out = r(page_jpeg())
        self.assertEqual(out['answer'], 'Dur tabelası. Araçlar burada tamamen durmak zorunda.')
        self.assertEqual((out['kind'], out['look']['sign']), ('sign', 'stop'))
        self.assertEqual(calls[1]['format'], ub.scene_look.LOOK_SCHEMA)
        self.assertEqual(calls[1]['prompt'], ub.scene_look.LOOK_PROMPT)
        self.assertEqual(calls[1]['options']['temperature'], 0)

    def test_crossing_sign_adds_the_ear_check(self):
        r, _ = self.reader('NONE', look=self.look(sign='pedestrian_crossing', confidence='high'))
        out = r(page_jpeg())
        self.assertTrue(out['answer'].startswith('Yaya geçidi tabelası.'))
        self.assertTrue(out['answer'].endswith('Geçmeden önce trafiği kulağınla da kontrol et.'))
        self.assertNotIn('geçebilirsin', out['answer'])

    def test_speed_limit_number_only_when_it_was_read(self):
        r, _ = self.reader('50', look=self.look(sign='speed_limit', speed_value='50', confidence='high'))
        self.assertIn('Saatte en fazla 50 kilometre.', r(page_jpeg())['answer'])
        r, _ = self.reader('NONE', look=self.look(sign='speed_limit', speed_value='50', confidence='high'))
        out = r(page_jpeg())
        self.assertNotIn('50', out['answer'])
        self.assertEqual(out['answer'], 'Galiba hız sınırı tabelası, emin değilim. Sayısını okuyamadım.')

    def test_direction_sign_speaks_only_places_that_were_read(self):
        look = self.look(sign='direction', confidence='high', destinations=[
            {'place': 'Kızılay', 'arrow': 'right', 'distance': '2 km'},
            {'place': 'Ulus', 'arrow': 'ahead', 'distance': ''}])          # Ulus is not on the sign: invented
        r, _ = self.reader('KIZILAY 2 km\nSIHHİYE', look=look)
        out = r(page_jpeg())
        self.assertEqual(out['answer'], 'Yön tabelası: Kızılay sağda, 2 kilometre.')
        self.assertEqual(out['kind'], 'direction')

    def test_object_is_named_when_there_is_no_text(self):
        r, _ = self.reader('NONE', look=self.look(object='Bir su şişesi', confidence='high'))
        out = r(page_jpeg())
        self.assertTrue(out['ok'])
        self.assertEqual((out['answer'], out['kind']), ('Önünde bir su şişesi var.', 'object'))

    def test_clothes_are_named_with_their_colour(self):
        r, _ = self.reader('NONE', look=self.look(object='bir kazak', clothing=True, colors=['burgundy'],
                                                  pattern='plain', confidence='high'))
        out = r(page_jpeg())
        self.assertTrue(out['ok'])
        self.assertEqual((out['answer'], out['kind']), ('Önünde bordo bir kazak var.', 'clothing'))
        self.assertEqual(out['look']['colors'], ['burgundy'])

    # --- --web: optional text-only Wikipedia search (web_lookup) ----------------------------------------------------
    def web(self, results=None, fail=None, names=()):
        sent = []

        def search(query):
            sent.append(query)
            if fail is not None:
                raise fail
            return results if results is not None else [{'title': 'Galata Kulesi', 'lang': 'tr',
                                                         'extract': "İstanbul'da bir kuledir."}]
        return ub.web_lookup.WebLookup(search=search, blocked_names=lambda: list(names)), sent

    def test_without_web_no_query_is_asked_and_nothing_is_searched(self):
        r, calls = self.reader('NONE', look=self.look(object='bir kule', search_query='Galata Kulesi'))
        out = r(page_jpeg())
        self.assertNotIn('search_query', calls[1]['format']['properties'])
        self.assertEqual(out['answer'], 'Önünde bir kule var.')
        self.assertIsNone(out['web'])

    def test_a_half_seen_thing_is_looked_up_with_text_only(self):
        web, sent = self.web()
        r, calls = self.reader('GALAT', look=self.look(object='bir kule', search_query='Galata Kulesi'), web=web,
                               summary={'relevant': True, 'sentence': "Galata Kulesi, İstanbul'da bir kuledir."})
        out = r(page_jpeg())
        self.assertIn('search_query', calls[1]['format']['properties'])
        self.assertEqual(sent, ['Galata Kulesi'])                    # only the query leaves the laptop
        self.assertNotIn('images', calls[2])                         # the summary call gets no image either
        self.assertTrue(out['answer'].endswith("Vikipedi'ye göre: Galata Kulesi, İstanbul'da bir kuledir."), out)
        self.assertEqual(out['web']['query'], 'Galata Kulesi')
        self.assertEqual(out['web']['titles'], ['tr: Galata Kulesi'])

    def test_search_is_optional(self):
        web, sent = self.web()
        r, calls = self.reader('NONE', look=self.look(object='bir kalem', search_query=''), web=web)
        out = r(page_jpeg())
        self.assertEqual((out['answer'], sent, len(calls)), ('Önünde bir kalem var.', [], 2))
        self.assertIsNone(out['web'])

    def test_identifying_queries_are_not_sent(self):
        web, sent = self.web(names=['Ayşe Demir'])
        for q, why in (('Ayşe Demir', 'enrolled_name'), ('Sayın Yılmaz', 'personal'), ('0532 123 45 67', 'number')):
            r, _ = self.reader('NONE', look=self.look(object='bir zarf', search_query=q), web=web)
            out = r(page_jpeg())
            self.assertEqual(out['web'], {'query': q, 'blocked': why})
            self.assertEqual(out['answer'], 'Önünde bir zarf var.')
        r, _ = self.reader('Sayın Ali Veli\nFatura', look=self.look(object='bir mektup', search_query='Ali Veli'),
                           web=web)
        self.assertEqual(r(page_jpeg())['web']['blocked'], 'personal_document')
        self.assertEqual(sent, [])

    def test_failed_or_irrelevant_search_keeps_the_answer(self):
        web, _ = self.web(fail=OSError('ağ yok'))
        r, _ = self.reader('NONE', look=self.look(object='bir kule', search_query='Galata Kulesi'), web=web)
        out = r(page_jpeg())
        self.assertEqual(out['answer'], 'Önünde bir kule var.')
        self.assertIn('ağ yok', out['web']['error'])
        web, _ = self.web()
        r, _ = self.reader('NONE', look=self.look(object='bir kule', search_query='Galata Kulesi'), web=web,
                           summary={'relevant': False, 'sentence': 'Alakasız.'})
        self.assertEqual(r(page_jpeg())['answer'], 'Önünde bir kule var.')

    def test_unverified_numbers_from_the_web_are_not_spoken(self):
        web, _ = self.web()
        r, _ = self.reader('NONE', look=self.look(object='bir kutu', search_query='Ülker gofret'), web=web,
                           summary={'relevant': True, 'sentence': 'Fiyatı 45 TL civarındadır.'})
        out = r(page_jpeg())
        self.assertEqual(out['answer'], 'Önünde bir kutu var.')
        self.assertEqual(out['web']['dropped'], 'Fiyatı 45 TL civarındadır.')

    def test_enrolled_names_are_read_even_with_faces_off(self):
        tmp = Path(self.enterContext(__import__('tempfile').TemporaryDirectory()))
        store = tmp / 'kayitli.json'
        store.write_text(json.dumps({'people': {'Ayşe Demir': {'template': [1.0, 0.0], 'samples': 5,
                                                              'consent': {'recorded_at': 'x'}}}}), 'utf-8')
        self.assertEqual(ub._enrolled_names(None, store)(), ['Ayşe Demir'])
        self.assertEqual(ub._enrolled_names(None, tmp / 'yok.json')(), [])
        store.write_text('bozuk', 'utf-8')
        self.assertEqual(ub._enrolled_names(None, store)(), [])

    def test_road_signs_are_not_looked_up(self):
        web, sent = self.web()
        r, _ = self.reader('NONE', look=self.look(sign='pedestrian_crossing', search_query='yaya geçidi'), web=web)
        out = r(page_jpeg())
        self.assertTrue(out['answer'].endswith(ub.scene_look.EAR_CHECK))
        self.assertEqual(sent, [])

    # --- a question about the picture ---------------------------------------------------------------------------
    def test_a_question_about_the_picture_is_answered_from_it(self):
        r, calls = self.reader('NONE', ask={'about_person': False, 'answer': 'Bardak mavi.'})
        out = r(page_jpeg(), question='Bu bardak ne renk?')
        self.assertEqual((out['ok'], out['answer'], out['kind'], out['ask_path']), (True, 'Bardak mavi.', 'ask', 'visual'))
        self.assertEqual(len(calls), 1)                       # single VLM call (Tesseract runs in parallel on CPU)
        self.assertIn('Bu bardak ne renk?', calls[0]['prompt'])
        self.assertIn('images', calls[0])
        self.assertNotIn('search_query', calls[0]['format']['properties'])   # --web is off

    def test_light_and_qr_questions_skip_vlm_completely(self):
        r, calls = self.reader('NONE', ask={'about_person': False, 'answer': 'kullanılmamalı'})
        out_light = r(page_jpeg(), question='Oda ışığı açık mı?')
        self.assertEqual((out_light['ok'], out_light['ask_path']), (True, 'light'))
        self.assertEqual(calls, [])
        out_qr = r(page_jpeg(), question='Karekodu oku')
        self.assertEqual(out_qr['ask_path'], 'qr')
        self.assertEqual(calls, [])

    def test_medicine_and_date_questions_keep_the_verified_path(self):
        label = 'Parasetamol 500 mg tablet. Son kullanma tarihi 12.2027.'
        r, calls = self.reader(label, ocr_text=label)
        out = r(page_jpeg(), question='Son kullanma tarihi ne?')
        self.assertEqual(out['ask_path'], 'text')
        self.assertIn('2027', out['answer'])
        self.assertEqual(len(calls), 1)                       # Gemma's free answer is not used for dates
        self.assertEqual([c['status'] for c in out['checked'] if c['kind'] == 'expiry'], ['verified'])

    def test_the_medicine_button_gets_expiry_and_dose_together(self):
        # page "İlaç SKT" (M) asks "Son kullanma tarihi ve dozu ne?": both answered, both verified by Tesseract
        label = 'PAROL 500 mg\nGünde 2 kez tok karnına\nSKT: 12.2027'
        r, calls = self.reader(label, ocr_text=label)
        out = r(page_jpeg(), question='Son kullanma tarihi ve dozu ne?')
        self.assertEqual((out['ok'], out['ask_path']), (True, 'text'))
        self.assertIn('12.2027', out['answer'])
        self.assertIn('500 mg', out['answer'])
        self.assertIn('tok karnına', out['answer'])
        self.assertEqual(sorted(c['kind'] for c in out['checked'] if c['status'] == 'verified'), ['dosage', 'expiry'])
        self.assertEqual(len(calls), 1)
        expired = 'PAROL 500 mg\nGünde 2 kez tok karnına\nSKT: 01.2025'
        r, _ = self.reader(expired, ocr_text=expired)
        out = r(page_jpeg(), question='Son kullanma tarihi ve dozu ne?')
        self.assertEqual(out['answer'].count('geçmiş'), 1)    # the warning once, then the dose
        self.assertTrue(out['answer'].startswith('Dikkat!'))
        self.assertIn('500 mg', out['answer'])
        r, _ = self.reader(label, ocr_text='PAROL\nSKT: 12.2027')   # the dose not confirmed: not spoken
        out = r(page_jpeg(), question='Son kullanma tarihi ve dozu ne?')
        self.assertIn('12.2027', out['answer'])
        self.assertNotIn('500 mg', out['answer'])

    def test_a_number_in_a_free_answer_is_spoken_only_if_verified(self):
        r, _ = self.reader('SKT 12.2027', ocr_text='', ask={'about_person': False,
                                                          'answer': 'Son kullanma tarihi Aralık 2027.'})
        out = r(page_jpeg(), question='Bu kutuda ne var?')
        self.assertNotIn('2027', out['answer'])

    def test_questions_about_people_are_not_answered_with_a_description(self):
        r, _ = self.reader('NONE', ask={'about_person': True, 'answer': 'Uzun boylu, sakallı bir adam.'})
        out = r(page_jpeg(), question='Önümdeki kişi nasıl biri?')
        self.assertEqual(out['answer'], ub.OllamaReader.ASK_PERSON)

    def test_an_unsafe_free_answer_is_filtered(self):
        r, _ = self.reader('NONE', ask={'about_person': False, 'answer': 'Yol boş, karşıya geçebilirsin.'})
        out = r(page_jpeg(), question='Geçebilir miyim?')
        self.assertNotIn('geçebilirsin', out['answer'])

    def test_no_answer_says_so(self):
        for broken in ('not json', {'about_person': False, 'answer': ''}):
            r, _ = self.reader('NONE', ask=broken)
            out = r(page_jpeg(), question='Bu ne?')
            self.assertEqual(out['answer'], ub.OllamaReader.ASK_UNSURE, broken)

    def test_a_question_may_be_looked_up(self):
        web, sent = self.web()
        r, calls = self.reader('NONE', web=web, ask={'about_person': False, 'answer': 'Bir kule görünüyor.',
                                                     'search_query': 'Galata Kulesi'},
                               summary={'relevant': True, 'sentence': "Galata Kulesi İstanbul'da bir kuledir."})
        out = r(page_jpeg(), question='Bu hangi yapı?')
        self.assertIn('search_query', calls[0]['format']['properties'])
        self.assertEqual(sent, ['Galata Kulesi'])
        self.assertTrue(out['answer'].endswith("Vikipedi'ye göre: Galata Kulesi İstanbul'da bir kuledir."), out)

    # --- phone-style processing: each reader gets the frame that the measurement says it reads better ----------
    def enhanced_reader(self, enhance, **kw):
        got = {}

        def ocr(jpeg, image, diag):
            got['ocr'] = jpeg
            return ''
        calls = []

        def generate(body):
            calls.append(body)
            if 'format' in body:
                return {'response': json.dumps(NO_LOOK), 'done_reason': 'stop'}
            return {'response': 'NONE', 'done_reason': 'stop'}
        return ub.OllamaReader(generate=generate, ocr=ocr, today=self.TODAY, enhance=enhance, **kw), calls, got

    def test_the_processed_frame_goes_only_where_it_helps(self):
        raw, processed = page_jpeg(), page_jpeg(blur=1)
        info = {'ok': True, 'gamma': 0.7, 'ms': 12.0}
        r, calls, got = self.enhanced_reader(lambda jpeg: (processed, info), enhance_vlm=False, enhance_ocr=True)
        out = r(raw)
        self.assertEqual(calls[0]['images'], [base64.b64encode(raw).decode('ascii')])   # Gemma: the original
        self.assertEqual(got['ocr'], processed)                                          # Tesseract: brightened
        self.assertEqual(out['enhance'], {**info, 'vlm': False, 'ocr': True})
        r, calls, got = self.enhanced_reader(lambda jpeg: (processed, info), enhance_vlm=True, enhance_ocr=False)
        r(raw)
        self.assertEqual(calls[0]['images'], [base64.b64encode(processed).decode('ascii')])
        self.assertEqual(got['ocr'], raw)

    def test_failed_processing_reads_the_original(self):
        raw = page_jpeg()
        r, calls, got = self.enhanced_reader(lambda jpeg: (jpeg, {'ok': False, 'error': 'çözülemedi'}), enhance_ocr=True)
        out = r(raw)
        self.assertEqual(got['ocr'], raw)
        self.assertFalse(out['enhance']['ok'])

        def broken(jpeg):
            raise RuntimeError('cv2 yok')
        r, calls, got = self.enhanced_reader(broken, enhance_ocr=True)
        out = r(raw)
        self.assertEqual(got['ocr'], raw)
        self.assertIn('cv2 yok', out['enhance']['error'])

    def test_no_processing_by_default(self):
        r, calls, got = self.enhanced_reader(None)
        self.assertIsNone(r(page_jpeg())['enhance'])

    def test_a_person_is_only_ever_a_person(self):
        r, _ = self.reader('NONE', look=self.look(object='genç bir kadın', confidence='high'))
        self.assertEqual(r(page_jpeg())['answer'], 'Önünde bir kişi var.')

    def test_low_confidence_is_said(self):
        r, _ = self.reader('NONE', look=self.look(object='bir kupa', confidence='low'))
        self.assertEqual(r(page_jpeg())['answer'], 'Galiba önünde bir kupa var, emin değilim.')
        r, _ = self.reader('NONE', look=self.look(sign='no_entry', confidence='low'))
        self.assertTrue(r(page_jpeg())['answer'].startswith('Galiba girilmez tabelası, emin değilim.'))

    def test_text_that_is_not_a_sign_is_read_as_before(self):
        r, _ = self.reader('SORU KİTAPÇIK NUMARASI\nSALON NO.', look=self.look(object='bir kağıt', confidence='high'))
        out = r(page_jpeg())
        self.assertEqual(out['kind'], 'text')
        self.assertIn('KİTAPÇIK', out['answer'])
        self.assertNotIn('kağıt', out['answer'])

    def test_unknown_traffic_sign_is_not_guessed(self):
        r, _ = self.reader('NONE', look=self.look(sign='other', confidence='medium'))
        self.assertEqual(r(page_jpeg())['answer'], ub.scene_look.UNSURE_SIGN)

    def test_a_page_of_text_is_not_looked_at(self):
        page = ' '.join(['sözcük'] * 40)
        r, calls = self.reader(page)
        r(page_jpeg())
        self.assertEqual(len(calls), 1)

    def test_failed_or_broken_look_keeps_the_reading(self):
        for kw in ({'look_fail': urllib.error.URLError('timed out')}, {'look': 'not json'},
                   {'look': {'sign': 'flying_saucer'}}):
            r, _ = self.reader('SALON NO. 4', **kw)
            out = r(page_jpeg())
            self.assertTrue(out['ok'], kw)
            self.assertIn('SALON', out['answer'])
            self.assertIsNone(out['look'])
        self.assertIn('URLError', self.reader('SALON NO. 4', look_fail=urllib.error.URLError('x'))[0](page_jpeg())['look_error'])

    def test_nothing_seen_gives_the_retake_hint(self):
        r, _ = self.reader('NONE', look=self.look(confidence='low'))
        out = r(page_jpeg())
        self.assertFalse(out['ok'])
        self.assertEqual(out['answer'], r.app.guidance_hint(out['diagnosis'], 'yetiskin'))

    def test_thinking_is_switched_off_and_capabilities_asked_once(self):
        r = ub.OllamaReader(ocr=lambda *a: '', today=self.TODAY)
        sent = []

        def fake_post(path, body):
            sent.append((path, dict(body)))
            if path == '/api/show':
                return {'capabilities': ['completion', 'vision', 'thinking']}
            return {'response': 'yazı', 'done_reason': 'stop'}

        r._post = fake_post
        r.transcribe(page_jpeg())
        r.transcribe(page_jpeg())
        self.assertEqual([p for p, _ in sent], ['/api/show', '/api/generate', '/api/generate'])
        self.assertTrue(all(b.get('think') is False for p, b in sent if p == '/api/generate'))

    def test_model_without_vision_is_refused(self):
        r = ub.OllamaReader(ocr=lambda *a: '', today=self.TODAY)
        r._post = lambda path, body: {'capabilities': ['completion']}
        with self.assertRaises(RuntimeError):
            r.check()

    def test_every_request_asks_for_the_servers_context_length(self):
        # another num_ctx would make Ollama reload the model (20 Dec 2026, ≈4,8 s)
        import http.server
        got = []

        class Ollama(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                got.append((self.path, json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(200)
                self.send_header('Content-Length', '2')
                self.end_headers()
                self.wfile.write(b'{}')
        srv = http.server.HTTPServer(('127.0.0.1', 0), Ollama)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        r = ub.OllamaReader(url=f'http://127.0.0.1:{srv.server_port}', ocr=lambda *a: '', today=self.TODAY)
        r._think = False
        r.warm_up()
        r.transcribe(page_jpeg())
        r.channel().generate({'model': 'm', 'prompt': 'p', 'options': {'temperature': 0, 'num_predict': 5}})
        ctx = ub.local_vlm.env_num_ctx()
        self.assertEqual([b['options']['num_ctx'] for p, b in got], [ctx] * 3)
        self.assertEqual(got[2][1]['options'], {'num_ctx': ctx, 'temperature': 0, 'num_predict': 5})

    def test_cancel_while_the_connection_is_being_made(self):
        # abort() used to miss a request whose socket did not exist yet (seen as a 10 s wait on a busy machine)
        r = ub.OllamaReader(url='http://127.0.0.1:1', ocr=lambda *a: '', today=self.TODAY)

        class Slow:
            sock = None

            def connect(conn):
                r.abort()

            def request(conn, *a, **kw):
                raise AssertionError('sent after the abort')

            def close(conn):
                pass
        with unittest.mock.patch.object(ub.http.client, 'HTTPConnection', lambda *a, **kw: Slow()):
            with self.assertRaises(OSError):
                r._post('/api/generate', {'model': 'm'})
        self.assertEqual(r._inflight, set())

    def test_cancel_cuts_the_model_request(self):
        # Durdur: the bridge calls reader.abort(); Ollama stops generating when the connection closes
        import socket
        srv = socket.socket()
        srv.bind(('127.0.0.1', 0))
        srv.listen(1)
        self.addCleanup(srv.close)
        conns, release = [], threading.Event()

        def accept():   # takes the request and never answers (a model thinking for a long time)
            c, _ = srv.accept()
            conns.append(c)
            release.wait(5)
            c.close()
        threading.Thread(target=accept, daemon=True).start()
        self.addCleanup(release.set)
        r = ub.OllamaReader(url=f'http://127.0.0.1:{srv.getsockname()[1]}', ocr=lambda *a: '', today=self.TODAY,
                            timeout=10)
        r._think = False
        got = []

        def call():
            try:
                got.append(r.transcribe(page_jpeg()))
            except OSError as e:
                got.append(e)
        t = threading.Thread(target=call, daemon=True)
        t.start()
        self.assertTrue(wait_until(lambda: conns and r._inflight))
        t0 = time.monotonic()
        r.abort()
        t.join(3)
        self.assertLess(time.monotonic() - t0, 1.5)
        self.assertIsInstance(got[0], OSError)
        self.assertEqual(r._inflight, set())


if __name__ == '__main__':
    unittest.main()
