"""HTTP contract, JPEG validation, pre-flight quality gates, low-light enhancement,
question-intent routing, age profiles, progressive streaming, and concurrency tests."""
import base64
import datetime
import io
import json
import os
import struct
import sys
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch
from PIL import Image, ImageDraw, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services/ocr'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ocr_fakes  # noqa: E402  (the second OCR channel goes through the faked app.subprocess.run too)
import ollama_fakes  # noqa: E402,F401  (tiers off unless set; the real Ollama transport refuses)
import app  # noqa: E402
from app import (
    App,
    CANONICAL_INTENTS,
    Engine,
    EngineError,
    MAX_JPEG,
    NoTextError,
    PROFILES,
    STREAM_STAGES,
    QueuedSlot,
    answer_question,
    classify_color,
    classify_light,
    classify_question_intent,
    diagnose_image,
    extract_smart_highlights,
    format_speech_text,
    guidance_hint,
    parse_expiry_date,
    parse_profile,
    parse_speech_rate,
    prepare_for_ocr,
    should_fast_reject,
    split_first_sentence,
)

TOKEN = 'a1' * 32
SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'


def make_jpeg(color=(128, 128, 128), size=(64, 64), striped=False):
    img = Image.new('RGB', size, color)
    if striped:
        draw = ImageDraw.Draw(img)
        for x in range(0, size[0], 4):
            draw.line([(x, 0), (x, size[1])], fill=(20, 20, 20), width=2)
    buf = io.BytesIO()
    img.save(buf, 'JPEG')
    return buf.getvalue()


def make_dim_text_jpeg(size=(320, 240), bg=42, fg=18):
    img = Image.new('RGB', size, (bg, bg, bg))
    draw = ImageDraw.Draw(img)
    for y in range(20, size[1] - 20, 18):
        draw.rectangle([(24, y), (size[0] - 24, y + 6)], fill=(fg, fg, fg))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=90)
    return buf.getvalue()


def make_glare_jpeg(size=(160, 120), bg=(95, 95, 95), hotspot_frac=0.35):
    img = Image.new('RGB', size, bg)
    draw = ImageDraw.Draw(img)
    w, h = size
    side_w = int(w * (hotspot_frac ** 0.5))
    side_h = int(h * (hotspot_frac ** 0.5))
    x0, y0 = (w - side_w) // 2, (h - side_h) // 2
    draw.rectangle([(x0, y0), (x0 + side_w, y0 + side_h)], fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=95)
    return buf.getvalue()


def write_silence_wav(path):
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00\x00' * 1600)


class _ChunkedStream:
    """Simulates a WSGI stream returning partial chunks on each .read()."""
    def __init__(self, data, step=2):
        self._data = data
        self._pos = 0
        self._step = step

    def read(self, n=-1):
        if self._pos >= len(self._data):
            return b''
        take = self._step if n < 0 else min(n, self._step)
        chunk = self._data[self._pos:self._pos + take]
        self._pos += len(chunk)
        return chunk


class ServiceTest(unittest.TestCase):
    def setUp(self):
        self.engine = Mock(convert=Mock(return_value=b'fake-mp3'))
        self.app = App(TOKEN, self.engine)

    def request(self, app=None, body_bytes=b'jpeg', **change):
        target = app or self.app
        env = dict(
            PATH_INFO='/v1/read',
            REQUEST_METHOD='POST',
            HTTP_AUTHORIZATION='Bearer ' + TOKEN,
            HTTP_X_REQUEST_ID='01' * 16,
            CONTENT_TYPE='image/jpeg',
            CONTENT_LENGTH=str(len(body_bytes)),
        )
        env['wsgi.input'] = io.BytesIO(body_bytes)
        env.update(change)
        response = []
        result = target(env, lambda status, headers: response.extend([status, dict(headers)]))
        body = b''.join(result)
        close_fn = getattr(result, 'close', None)
        if close_fn is not None:
            close_fn()
        return response[0], response[1], body

    # --- Existing core contract & regression tests ---

    def test_success(self):
        status, headers, body = self.request()
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, b'fake-mp3')
        self.assertEqual(headers['X-Request-Id'], '01' * 16)
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['Cache-Control'], 'no-store')

    def test_auth_before_body(self):
        source = Mock()
        self.assertTrue(
            self.request(HTTP_AUTHORIZATION='Bearer wrong', **{'wsgi.input': source})[0].startswith('401')
        )
        source.read.assert_not_called()
        self.engine.convert.assert_not_called()

    def test_ping_checks_the_token_and_reads_nothing(self):
        # the wristband's link check after a phone setup (TELEFONSUZ_AJAN.md §3.4)
        source = Mock()
        status, headers, body = self.request(PATH_INFO='/v1/ping', CONTENT_TYPE='application/octet-stream',
                                             CONTENT_LENGTH='0', **{'wsgi.input': source})
        self.assertEqual((status, body, headers['X-Request-Id']), ('200 OK', b'{"ok":true}', '01' * 16))
        source.read.assert_not_called()
        self.engine.convert.assert_not_called()
        self.assertTrue(self.request(PATH_INFO='/v1/ping', HTTP_AUTHORIZATION='Bearer wrong')[0].startswith('401'))
        self.assertTrue(self.request(PATH_INFO='/v1/ping', REQUEST_METHOD='GET')[0].startswith('404'))

    def test_bounds(self):
        for changes, expected in [
            ({'CONTENT_LENGTH': str(MAX_JPEG + 1)}, '413'),
            ({'CONTENT_LENGTH': '0'}, '413'),
            ({'CONTENT_LENGTH': 'invalid'}, '411'),
            ({'CONTENT_TYPE': 'image/png'}, '415'),
            ({'HTTP_X_REQUEST_ID': 'bad'}, '400'),
            ({'CONTENT_LENGTH': '5'}, '400'),
            ({'REQUEST_METHOD': 'GET'}, '404'),
            ({'PATH_INFO': '/v1/unknown'}, '404'),
        ]:
            with self.subTest(changes=changes):
                self.assertTrue(self.request(**changes)[0].startswith(expected))
        self.engine.convert.assert_not_called()

    def test_busy(self):
        self.app.slot.wait_s = 0
        self.app.slot.acquire()
        try:
            self.assertTrue(self.request()[0].startswith('503'))
        finally:
            self.app.slot.release()

    def test_short_queue_waits_for_the_slot_then_busy(self):
        # One extra request waits (REHBER_BUSY_WAIT_S) and runs once the slot frees.
        self.app.slot.wait_s = 2.0
        self.app.slot.acquire()
        timer = threading.Timer(0.2, self.app.slot.release)
        timer.start()
        t0 = time.monotonic()
        self.assertEqual(self.request()[0], '200 OK')
        self.assertGreaterEqual(time.monotonic() - t0, 0.15)
        timer.join()
        # Slot held for longer than the wait: busy after wait_s, never forever.
        self.app.slot.wait_s = 0.2
        self.app.slot.acquire()
        try:
            t0 = time.monotonic()
            self.assertTrue(self.request()[0].startswith('503'))
            self.assertLess(time.monotonic() - t0, 1.5)
        finally:
            self.app.slot.release()
        self.assertTrue(self.app.slot.acquire(blocking=False))
        self.app.slot.release()

    def test_only_one_request_waits_in_line(self):
        slot = QueuedSlot(capacity=1, max_waiters=1, wait_s=1.0)
        self.assertTrue(slot.acquire())
        waiting = threading.Event()
        results = []

        def waiter():
            waiting.set()
            results.append(slot.acquire())
        t = threading.Thread(target=waiter)
        t.start()
        waiting.wait(1)
        time.sleep(0.05)
        t0 = time.monotonic()
        self.assertFalse(slot.acquire())  # line full: refused at once, no thread parked
        self.assertLess(time.monotonic() - t0, 0.3)
        slot.release()
        t.join(2)
        self.assertEqual(results, [True])
        slot.release()
        self.assertTrue(QueuedSlot(1, 0, 5).acquire(blocking=False))  # a free slot is simply taken
        with patch.dict(os.environ, {'REHBER_BUSY_WAIT_S': 'x'}):
            self.assertEqual(QueuedSlot().wait_s, 3.0)
        with patch.dict(os.environ, {'REHBER_BUSY_WAIT_S': '99'}):
            self.assertEqual(QueuedSlot().wait_s, 10.0)
        with patch.dict(os.environ, {'REHBER_BUSY_WAIT_S': '0'}):
            self.assertEqual(QueuedSlot().wait_s, 0.0)

    def test_health_needs_no_token_and_says_nothing_else(self):
        status, headers, body = self.request(REQUEST_METHOD='GET', PATH_INFO='/health', HTTP_AUTHORIZATION='',
                                             HTTP_X_REQUEST_ID='')
        self.assertEqual((status, body), ('200 OK', b'{"ok":true}'))
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertTrue(self.request(REQUEST_METHOD='POST', PATH_INFO='/health')[0].startswith('404'))
        self.assertTrue(self.request(REQUEST_METHOD='GET', PATH_INFO='/healthz')[0].startswith('404'))
        self.engine.convert.assert_not_called()

    def test_busy_after_body(self):
        # The upload is consumed before the slot is checked, so a slow upload never holds it.
        source = io.BytesIO(b'jpeg')
        self.app.slot.wait_s = 0
        self.app.slot.acquire()
        try:
            self.assertTrue(self.request(**{'wsgi.input': source})[0].startswith('503'))
        finally:
            self.app.slot.release()
        self.assertEqual(source.tell(), 4)
        self.engine.convert.assert_not_called()

    def test_content_type_parameters(self):
        for value in ['image/jpeg; charset=binary', 'Image/JPEG', 'image/jpeg ;q=1']:
            with self.subTest(value=value):
                self.assertEqual(self.request(CONTENT_TYPE=value)[0], '200 OK')
        for value in ['image/jpegx', 'image/png; x=image/jpeg', '']:
            with self.subTest(value=value):
                self.assertTrue(self.request(CONTENT_TYPE=value)[0].startswith('415'))

    def test_partial_wsgi_reads_reassemble_body(self):
        raw = b'jpeg-chunked-body'
        status, _, body = self.request(
            body_bytes=raw,
            **{'wsgi.input': _ChunkedStream(raw, step=3)},
        )
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, b'fake-mp3')
        self.engine.convert.assert_called_once_with(raw)

    def test_failure_releases_slot(self):
        for error, expected in [(ValueError('no_text'), '422'), (EngineError(), '503')]:
            self.engine.convert.side_effect = error
            self.assertTrue(self.request()[0].startswith(expected))
            self.assertTrue(self.app.slot.acquire(blocking=False))
            self.app.slot.release()

    def test_config(self):
        for token in ['', 'short', 'x ' * 32, 'ü' * 32]:
            with self.assertRaises(ValueError):
                App(token)

    def test_real_image_validation(self):
        image = io.BytesIO()
        Image.new('RGB', (20, 20)).save(image, 'PNG')
        for data in [b'broken-jpeg', image.getvalue(), b'\xff\xd8\xff\xe0truncated']:
            with self.assertRaises(ValueError), patch('app.subprocess.run') as process:
                Engine().convert(data)
            process.assert_not_called()

    def test_temp_cleanup_on_engine_failure(self):
        image = io.BytesIO()
        Image.new('RGB', (20, 20)).save(image, 'JPEG')
        with tempfile.TemporaryDirectory() as root, patch('app.tempfile.tempdir', root), \
                patch('app.subprocess.run', side_effect=OSError('missing')):
            with self.assertRaises(EngineError):
                Engine().convert(image.getvalue())
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_non_utf8_ocr_output_is_engine_error(self):
        image = io.BytesIO()
        Image.new('RGB', (20, 20)).save(image, 'JPEG')

        def fake_run(cmd, **kwargs):
            Path(cmd[2] + '.txt').write_bytes(b'\xff\xfe')

        with tempfile.TemporaryDirectory() as root, patch('app.tempfile.tempdir', root), \
                patch('app.subprocess.run', side_effect=fake_run):
            with self.assertRaises(EngineError):
                Engine().convert(image.getvalue())
        self.engine.convert.side_effect = EngineError()
        status, _, body = self.request()
        self.assertTrue(status.startswith('503'))
        self.assertIn(b'engine', body)

    def test_image_diagnosis_and_light_detection(self):
        dark_diag = diagnose_image(Image.new('RGB', (40, 40), (10, 10, 10)))
        self.assertEqual(dark_diag['code'], 'dark')
        self.assertIn('karanlık', dark_diag['hint'])
        self.assertTrue(dark_diag['torch_recommended'])
        self.assertEqual(dark_diag['room_light_state'], 'dark')

        blur_diag = diagnose_image(Image.new('RGB', (40, 40), (140, 140, 140)))
        self.assertEqual(blur_diag['code'], 'blurry')
        self.assertIn('bulanık', blur_diag['hint'])

        sharp_img = Image.open(io.BytesIO(make_jpeg(color=(220, 220, 220), striped=True)))
        self.assertEqual(diagnose_image(sharp_img)['code'], 'ok')
        self.assertEqual(classify_light(sharp_img)['level'], 'bright')
        self.assertEqual(classify_light(Image.new('RGB', (40, 40), (10, 10, 10)))['level'], 'dark')

    def test_format_speech_text_pauses_and_truncation(self):
        formatted = format_speech_text("Parol 500 mg\nGünde iki kez\n\nSKT: 08/2027")
        self.assertEqual(formatted, "Parol 500 mg. Günde iki kez. SKT: 08/2027.")
        long_text = " ".join(["kelime"] * 200)
        truncated = format_speech_text(long_text, max_chars=80)
        self.assertIn("Metnin devamı var. Sayfanın alt kısmını okutun.", truncated)

    def test_speech_rate_bounds(self):
        self.assertEqual(parse_speech_rate(None), 165)
        self.assertEqual(parse_speech_rate('50'), 100)
        self.assertEqual(parse_speech_rate('240'), 240)
        self.assertEqual(parse_speech_rate('999'), 300)
        self.assertEqual(parse_speech_rate('bad'), 165)
        # Profile-driven defaults when rate omitted
        self.assertEqual(parse_speech_rate(None, profile='cocuk'), 150)
        self.assertEqual(parse_speech_rate(None, profile='yasli'), 140)
        self.assertEqual(parse_speech_rate(None, profile='uzman'), 220)
        self.assertEqual(parse_speech_rate('180', profile='yasli'), 180)

    def test_auto_rotate_recovers_upside_down_page(self):
        data = make_jpeg(color=(220, 220, 220), striped=True)
        calls = []

        seconds = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd[0])
            if cmd[0] == 'tesseract':
                seconds.append(Path(cmd[2]).name)
                if cmd[2].endswith('/ocr'):     # what Tesseract makes of a page that is upside down
                    ocr_fakes.write_reading(cmd, 'snsnpəds0Jd 3e]l', conf=41)
                else:
                    ocr_fakes.write_reading(cmd, 'İlaç prospektüsü')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-rotated')

        with patch('app.subprocess.run', side_effect=fake_run):
            audio = Engine().convert(data, speech_rate=220)
        self.assertEqual(audio, b'mp3-rotated')
        self.assertEqual(calls.count('tesseract') - seconds.count('ocr_second'), 2)

    def test_noise_is_never_taken_for_a_turned_page(self):
        # Before 21 Dec 2026 any text at 180 degrees was accepted, and at 0 degrees noise was read aloud as it was.
        def read(texts):
            """texts: {tag: (text, confidence)}; -> (text, meta, tags read)."""
            tags = []

            def fake_run(cmd, **kwargs):
                tags.append(Path(cmd[2]).name)
                text, conf = texts.get(tags[-1], ('', 95))
                ocr_fakes.write_reading(cmd, text, conf=conf)
            image = Image.open(io.BytesIO(make_jpeg(color=(220, 220, 220), size=(240, 180), striped=True)))
            with tempfile.TemporaryDirectory() as d, patch('app.subprocess.run', side_effect=fake_run):
                text, meta = Engine(enable_cache=False)._extract_raw_text(image, diagnose_image(image), Path(d))
            return text, meta, tags
        text, meta, tags = read({'ocr': ('PAROL 500 mg', 93)})
        self.assertEqual((text, meta['angle'], tags), ('PAROL 500 mg', 0, ['ocr']))   # a sure page costs nothing more
        text, meta, tags = read({'ocr': ('HaTa Xeu', 35), 'ocr_180': ('PAROL 500 mg', 93)})
        self.assertEqual((text, meta['angle'], tags), ('PAROL 500 mg', 180, ['ocr', 'ocr_180']))
        text, meta, tags = read({'ocr_180': ('ewsiueg xoy', 45), 'ocr_270': ('Yan sayfa', 91)})
        self.assertEqual((text, meta['angle']), ('Yan sayfa', 270))
        self.assertEqual(sorted(tags), ['ocr', 'ocr_180', 'ocr_270', 'ocr_90'])
        noise = {'ocr': ('vas 7S 4a', 30), 'ocr_180': ('ewsiueg', 38), 'ocr_90': ('Yeşi çay', 25)}
        self.assertEqual(read(noise)[0], '')                       # nothing legible in any direction: no text
        blurred = {'ocr': ('SAT O2029 100 mg', 54), 'ocr_180': ('ewsiueg', 48)}
        self.assertEqual(read(blurred)[0], 'SAT O2029 100 mg')     # poor but some words are right: kept
        self.assertEqual(read({'ocr': ('PAROL', 60), 'ocr_180': ('TOHVd', 71)})[1]['angle'], 180)
        self.assertEqual(read({'ocr': ('PAROL', 72), 'ocr_180': ('TOHVd', 90)})[1]['angle'], 0)   # not even tried

    def test_framing_of_a_turned_page_is_in_the_photo_as_taken(self):
        # The hint says where to move the wrist: a page upside down with its lines cut at the photo's left edge.
        words = [(200 + (i % 2) * 60, 40 + (i // 2) * 30, 58, 16, 95.0, f'kelime{i}') for i in range(6)]
        rows = ['h'] + ['\t'.join(map(str, ('5', 1, 1, 1, 1, i, *w))) for i, w in enumerate(words)]

        def fake_run(cmd, **kwargs):
            good = cmd[2].endswith('ocr_180')
            Path(cmd[2] + '.txt').write_text('kelimeler' if good else '', encoding='utf-8')
            Path(cmd[2] + '.tsv').write_text('\n'.join(rows) if good else '', encoding='utf-8')
        image = Image.open(io.BytesIO(make_jpeg(color=(220, 220, 220), size=(320, 240), striped=True)))
        with tempfile.TemporaryDirectory() as d, patch('app.subprocess.run', side_effect=fake_run):
            _, meta = Engine(enable_cache=False)._extract_raw_text(image, diagnose_image(image), Path(d))
        self.assertEqual(meta['layout']['angle'], 180)
        self.assertIn('left', meta['framing']['clipped'])          # x 200..318 of 320 upside down = 2..120 as taken
        self.assertGreater(meta['framing']['center'][1], 0.5)      # y 40..116 of 240 upside down = the lower half

    def test_guidance_hint_in_422_and_audio_mode(self):
        dark_jpg = make_jpeg(color=(8, 8, 8))

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text('', encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-dark-hint')

        with patch('app.subprocess.run', side_effect=fake_run):
            with self.assertRaises(NoTextError) as ctx:
                Engine().convert(dark_jpg)
        self.assertEqual(ctx.exception.diagnosis, 'dark')
        self.assertIn('karanlık', ctx.exception.hint)

        with patch('app.subprocess.run', side_effect=fake_run):
            audio = Engine().convert(dark_jpg, guidance_audio=True)
        self.assertEqual(audio, b'mp3-dark-hint')

        self.engine.convert.side_effect = NoTextError('dark')
        status, _, body = self.request()
        self.assertTrue(status.startswith('422'))
        parsed = json.loads(body.decode('utf-8'))
        self.assertEqual(parsed['error'], 'no_text')
        self.assertEqual(parsed['diagnosis'], 'dark')
        self.assertIn('karanlık', parsed['hint'])

    def test_light_endpoint_json(self):
        real_app = App(TOKEN, Engine())
        jpg = make_jpeg(color=(210, 210, 210), striped=True)
        status, headers, body = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/light')
        self.assertEqual(status, '200 OK')
        parsed = json.loads(body.decode('utf-8'))
        self.assertEqual(parsed['level'], 'bright')
        self.assertEqual(parsed['room_light_state'], 'bright')
        self.assertIn('aydınlık', parsed['message'])
        self.assertEqual(headers['X-Room-Light-State'], 'bright')

    def test_fast_dark_reject_skips_tesseract_and_caches_guidance_audio(self):
        dark_jpg = make_jpeg(color=(6, 6, 6), size=(80, 80))
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(cmd[0])
            if cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-dark-cached')

        eng = Engine()
        with patch('app.subprocess.run', side_effect=fake_run):
            first = eng.convert(dark_jpg, guidance_audio=True)
            second = eng.convert(dark_jpg, guidance_audio=True)
        self.assertEqual(first, b'mp3-dark-cached')
        self.assertEqual(second, b'mp3-dark-cached')
        self.assertEqual(calls.count('tesseract'), 0)
        self.assertEqual(calls.count('espeak-ng'), 1)
        self.assertEqual(eng.last_timing.get('cache'), 1)

    def test_downscale_and_parallel_90_270_rotation_and_timing_header(self):
        huge = Image.new('RGB', (3200, 1600), (200, 200, 200))
        prepped = prepare_for_ocr(huge)
        self.assertEqual(prepped.mode, 'L')
        self.assertLessEqual(max(prepped.size), 1600)

        data = make_jpeg(color=(220, 220, 220), striped=True)
        seen_inputs = []

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                seen_inputs.append(Path(cmd[1]).suffix.lower())
                ocr_fakes.write_reading(cmd, 'Yan sayfa okundu' if cmd[2].endswith('ocr_270') else '')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-sideways')

        real_app = App(TOKEN, Engine())
        with patch('app.subprocess.run', side_effect=fake_run):
            status, headers, body = self.request(real_app, body_bytes=data, PATH_INFO='/v1/read')
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, b'mp3-sideways')
        self.assertTrue(all(ext == '.bmp' for ext in seen_inputs))
        self.assertIn('X-Timing-Ms', headers)
        self.assertIn('total=', headers['X-Timing-Ms'])
        self.assertIn('X-Luma', headers)
        self.assertEqual(headers['X-Room-Light-State'], 'bright')

    def test_ocr_bmp_declares_no_resolution(self):
        # PIL writes BMPs at 96 dpi by default; Tesseract trusts that, misjudges the text size and can report
        # "Empty page!!" on a clean, readable frame (8 Dec 2026). With 0 it estimates the resolution, as for PNG.
        ppm = []

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                header = Path(cmd[1]).read_bytes()[:54]
                ppm.append(struct.unpack('<ii', header[38:46]))
                Path(cmd[2] + '.txt').write_text('okundu', encoding='utf-8')

        with tempfile.TemporaryDirectory() as d, patch('app.subprocess.run', side_effect=fake_run):
            Engine()._run_tesseract(Image.new('L', (320, 240), 230), Path(d))
        self.assertEqual(ppm, [(0, 0)])

    def test_smart_label_extraction_and_summary_mode(self):
        receipt = "MİGROS MARKET\nSüt 1L 34,50 TL\nSKT: 12.08.2027\nTOPLAM: 145,50 TL\nTel: 0850 200 40 00"
        hi = extract_smart_highlights(receipt, today=datetime.date(2026, 12, 5))
        self.assertEqual(hi['expiry'], '12.08.2027')
        self.assertEqual(hi['expiry_status'], 'valid')
        self.assertFalse(hi['expired'])
        self.assertEqual(hi['price'], '145,50 TL')
        self.assertEqual(hi['phone'], '0850 200 40 00')
        self.assertEqual(extract_smart_highlights("Süt 1L 39,90 ₺")['price'], '39,90 TL')

        smart = format_speech_text(receipt, mode='smart', today=datetime.date(2026, 12, 5))
        self.assertTrue(smart.startswith('Önemli bilgiler: Son kullanma tarihi 12.08.2027. Tutar 145,50 TL.'))
        summary = format_speech_text(receipt, mode='summary', today=datetime.date(2026, 12, 5))
        self.assertIn('MİGROS MARKET.', summary)
        self.assertIn('Son kullanma tarihi 12.08.2027.', summary)
        self.assertLess(len(summary), len(smart))

    def test_color_detector_solid_patterned_and_endpoint(self):
        self.assertEqual(classify_color(Image.new('RGB', (60, 60), (20, 35, 100)))['primary'], 'lacivert')
        self.assertEqual(classify_color(Image.new('RGB', (60, 60), (210, 30, 30)))['primary'], 'kırmızı')
        self.assertEqual(classify_color(Image.new('RGB', (60, 60), (245, 245, 245)))['primary'], 'beyaz')

        striped = Image.new('RGB', (60, 60), (245, 245, 245))
        draw = ImageDraw.Draw(striped)
        for x in range(0, 60, 4):
            draw.rectangle([(x, 0), (x + 1, 59)], fill=(20, 40, 120))
        pat = classify_color(striped)
        self.assertTrue(pat['patterned'])
        self.assertIn('Çok renkli', pat['message'])

        real_app = App(TOKEN, Engine())
        jpg = make_jpeg(color=(210, 30, 30))
        status, _, body = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/color')
        self.assertEqual(status, '200 OK')
        parsed = json.loads(body.decode('utf-8'))
        self.assertEqual(parsed['primary'], 'kırmızı')
        self.assertFalse(parsed['warm_light_cast'])

    def test_progressive_streaming_yields_first_sentence_early_and_releases_slot(self):
        first, rest = split_first_sentence("Birinci cümle burada biter. " + "İkinci cümle " * 20)
        self.assertEqual(first, "Birinci cümle burada biter.")
        self.assertTrue(rest.startswith("İkinci cümle"))

        data = make_jpeg(color=(220, 220, 220), striped=True)
        tts_inputs = []

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text(
                    "Acil başlık hemen okunmalı.\n" + "Uzun açıklama metni burada devam ediyor. " * 6,
                    encoding='utf-8',
                )
            elif cmd[0] == 'espeak-ng':
                tts_inputs.append(Path(cmd[cmd.index('-f') + 1]).read_text(encoding='utf-8'))
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(f'chunk-{len(tts_inputs)}|'.encode('ascii'))

        real_app = App(TOKEN, Engine(enable_cache=False))
        env = dict(
            PATH_INFO='/v1/read/stream', REQUEST_METHOD='POST', HTTP_AUTHORIZATION='Bearer ' + TOKEN,
            HTTP_X_REQUEST_ID='05' * 16, CONTENT_TYPE='image/jpeg', CONTENT_LENGTH=str(len(data)),
        )
        env['wsgi.input'] = io.BytesIO(data)
        response = []
        with patch('app.subprocess.run', side_effect=fake_run):
            stream_iter = real_app(env, lambda status, headers: response.extend([status, dict(headers)]))
            self.assertEqual(response[0], '200 OK')
            self.assertEqual(response[1]['X-Stream-Mode'], 'sentence-progressive')
            self.assertEqual(response[1]['X-Accel-Buffering'], 'no')
            # First sentence was synthesized BEFORE second chunk even ran!
            self.assertEqual(len(tts_inputs), 1)
            chunk1 = next(stream_iter)
            self.assertEqual(chunk1, b'chunk-1|')
            # One MP3 per sentence, each spoken only when the previous one has been taken.
            self.assertEqual(next(stream_iter), b'chunk-2|')
            self.assertEqual(len(tts_inputs), 2)
            self.assertEqual(list(stream_iter), [f'chunk-{n}|'.encode('ascii') for n in range(3, 8)])
            self.assertEqual(tts_inputs, ['Acil başlık hemen okunmalı.']
                             + ['Uzun açıklama metni burada devam ediyor.'] * 6)
        self.assertTrue(real_app.slot.acquire(blocking=False))
        real_app.slot.release()

        # Early client disconnect (iterator close after chunk 1) must also release the slot
        env['wsgi.input'] = io.BytesIO(data)
        response.clear()
        with patch('app.subprocess.run', side_effect=fake_run):
            aborted_iter = real_app(env, lambda status, headers: response.extend([status, dict(headers)]))
            self.assertEqual(next(aborted_iter), b'chunk-8|')
            aborted_iter.close()
        self.assertTrue(real_app.slot.acquire(blocking=False))
        real_app.slot.release()

        # Regression: closing stream BEFORE calling next() must STILL release the slot!
        env['wsgi.input'] = io.BytesIO(data)
        response.clear()
        with patch('app.subprocess.run', side_effect=fake_run):
            uniterated = real_app(env, lambda status, headers: response.extend([status, dict(headers)]))
            uniterated.close()
        self.assertTrue(real_app.slot.acquire(blocking=False))
        real_app.slot.release()

    def test_streamed_reading_is_cut_at_the_audio_limit_not_dropped(self):
        data = make_jpeg(color=(220, 220, 220), striped=True)

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text('Bu belgenin cümlelerinden yalnız biridir. ' * 8, encoding='utf-8')
        said = []

        def fake_voice(text, root, rate):
            said.append(text)
            return b'n' * 9000 if text == 'Metin uzun, gerisi okunmadı.' else b'm' * 100000
        engine = Engine()
        with patch('app.subprocess.run', side_effect=fake_run), patch.object(engine, '_synthesize_mp3', side_effect=fake_voice):
            first, rest = engine.convert_stream(data)
            # 3 x 100 kB > MAX_AUDIO; a listener who cannot see the page must hear that it goes on.
            self.assertEqual((len(first), [len(chunk) for chunk in rest]), (100000, [100000, 9000]))
        self.assertEqual(said[-1], 'Metin uzun, gerisi okunmadı.')
        self.assertIsNone(engine._read_cache.get(next(iter(engine._read_cache._data), None)))    # a cut one is not kept

    # --- New tests: pre-flight gates, low-light, glare, warm-bulb color ---

    def test_preflight_glare_covered_blur_overexposed_and_endpoint(self):
        # Finger over lens (warm reddish uniform) -> covered + fast_reject
        finger_img = Image.new('RGB', (80, 80), (118, 36, 26))
        finger_diag = diagnose_image(finger_img)
        self.assertEqual(finger_diag['code'], 'covered')
        self.assertTrue(finger_diag['camera_covered_suspected'])
        self.assertTrue(should_fast_reject(finger_img, finger_diag))

        # Specular glare hotspot on moderate background -> glare_detected + code='glare'
        glare_jpg = make_glare_jpeg(size=(160, 120), bg=(90, 90, 90), hotspot_frac=0.32)
        glare_img = Image.open(io.BytesIO(glare_jpg))
        glare_diag = diagnose_image(glare_img)
        self.assertTrue(glare_diag['glare_detected'])
        self.assertEqual(glare_diag['code'], 'glare')
        self.assertIn('Parlama', glare_diag['hint'])

        # Overexposed frame -> overexposed + glare_detected + fast_reject
        over_img = Image.new('RGB', (80, 80), (252, 252, 252))
        over_diag = diagnose_image(over_img)
        self.assertEqual(over_diag['code'], 'overexposed')
        self.assertEqual(over_diag['room_light_state'], 'overexposed')
        self.assertTrue(should_fast_reject(over_img, over_diag))

        # Completely uniform blurry frame -> blurry + fast_reject (skips OCR!)
        blur_jpg = make_jpeg(color=(135, 135, 135), size=(80, 80))
        with patch('app.subprocess.run') as proc:
            with self.assertRaises(NoTextError) as ctx:
                Engine().convert(blur_jpg)
        self.assertEqual(ctx.exception.diagnosis, 'blurry')
        proc.assert_not_called()

        # /v1/preflight endpoint returns full lighting telemetry + headers
        real_app = App(TOKEN, Engine())
        status, headers, body = self.request(
            real_app, body_bytes=glare_jpg, PATH_INFO='/v1/preflight', QUERY_STRING='profile=yasli'
        )
        self.assertEqual(status, '200 OK')
        parsed = json.loads(body.decode('utf-8'))
        self.assertEqual(parsed['quality_code'], 'glare')
        self.assertTrue(parsed['glare_detected'])
        self.assertEqual(parsed['profile'], 'yasli')
        self.assertEqual(headers['X-Glare-Detected'], '1')
        self.assertEqual(headers['X-Quality-Code'], 'glare')
        self.assertEqual(headers['X-Profile'], 'yasli')

    def test_a_dim_frame_is_only_made_brighter(self):
        """Same gray in, same gray out: no halos round the letters and no sharpened noise (80 dim pages of 240,
        spent seeds 40/41: mean character error 0.39-0.47 with sharpening, 0.08 without)."""
        noisy = Image.frombytes('L', (120, 90), bytes(28 + (x * 7 + y * 13) % 23 for y in range(90) for x in range(120)))
        noisy.paste(12, (30, 30, 90, 36))
        out = app._enhance_low_light_gray(noisy, ImageStat.Stat(noisy).mean[0])
        tones = {}
        for before, after in zip(noisy.tobytes(), out.tobytes()):
            self.assertEqual(tones.setdefault(before, after), after)
        self.assertEqual([tones[t] for t in sorted(tones)], sorted(tones.values()))

    def test_low_light_and_glare_enhancement_boosts_contrast(self):
        dim_jpg = make_dim_text_jpeg(size=(320, 240), bg=42, fg=18)
        dim_img = Image.open(io.BytesIO(dim_jpg))
        diag = diagnose_image(dim_img)
        self.assertEqual(diag['room_light_state'], 'dim')
        self.assertTrue(diag['low_light_candidate'])
        self.assertTrue(diag['torch_recommended'])
        self.assertFalse(should_fast_reject(dim_img, diag))

        before_stat = ImageStat.Stat(dim_img.convert('L'))
        enhanced, meta = prepare_for_ocr(dim_img, diag=diag, return_meta=True)
        after_stat = ImageStat.Stat(enhanced)
        self.assertTrue(meta['low_light_enhanced'])
        self.assertGreater(after_stat.mean[0], before_stat.mean[0] * 2.5)
        self.assertGreater(after_stat.stddev[0], before_stat.stddev[0] * 4.0)

        # Glare-aware compensation path on readable glossy frame
        glare_text = Image.new('RGB', (320, 240), (140, 140, 140))
        d = ImageDraw.Draw(glare_text)
        d.rectangle([(100, 70), (220, 160)], fill=(255, 255, 255))
        for y in range(15, 225, 16):
            d.rectangle([(12, y), (308, y + 4)], fill=(25, 25, 25))
        g_diag = diagnose_image(glare_text)
        self.assertTrue(g_diag['glare_detected'])
        _, g_meta = prepare_for_ocr(glare_text, diag=g_diag, return_meta=True)
        self.assertTrue(g_meta['glare_compensated'])
        self.assertFalse(g_meta['low_light_enhanced'])

    def test_warm_bulb_color_compensation_and_warning(self):
        # Warm 2700K tungsten-lit white paper (R>G>B with moderate-low saturation)
        warm_paper = Image.new('RGB', (80, 80), (226, 194, 146))
        res = classify_color(warm_paper)
        self.assertTrue(res['warm_light_cast'])
        self.assertTrue(res['warm_light_compensated'])
        self.assertIn(res['primary'], ('beyaz', 'açık gri', 'gri'))
        self.assertIn('Sarı ışık', res['message'])

        # Warm room border around a navy garment keeps navy classified as lacivert
        warm_navy = Image.new('RGB', (100, 100), (220, 185, 138))
        draw = ImageDraw.Draw(warm_navy)
        draw.rectangle([(26, 26), (74, 74)], fill=(34, 40, 88))
        navy_res = classify_color(warm_navy)
        self.assertTrue(navy_res['warm_light_cast'])
        self.assertEqual(navy_res['primary'], 'lacivert')

    # --- New tests: expiry date checking, daily extractors, Q&A routing, profiles ---

    def test_expiry_date_parser_and_expired_or_expiring_soon_warnings(self):
        today = datetime.date(2026, 12, 5)
        self.assertEqual(parse_expiry_date('12.08.2027'), datetime.date(2027, 8, 12))
        self.assertEqual(parse_expiry_date('01.2025'), datetime.date(2025, 1, 31))
        self.assertEqual(parse_expiry_date('08/2027'), datetime.date(2027, 8, 31))
        self.assertEqual(parse_expiry_date('2025-01'), datetime.date(2025, 1, 31))
        self.assertEqual(parse_expiry_date('02/25'), datetime.date(2025, 2, 28))
        self.assertEqual(parse_expiry_date('2024-01-15'), datetime.date(2024, 1, 15))
        self.assertEqual(parse_expiry_date('OCAK 2025'), datetime.date(2025, 1, 31))
        self.assertEqual(parse_expiry_date('15 Ağustos 2026'), datetime.date(2026, 8, 15))
        self.assertIsNone(parse_expiry_date('barkod 123'))

        # Expired medicine box (also checks Turkish negation: "Gluten içermez" must NOT flag gluten!)
        expired_med = "PAROL 500 mg Tablet\nGünde 2 kez, tok karnına\nSKT: 01.2025\nGluten içermez, laktoz içerir."
        hi = extract_smart_highlights(expired_med, today=today)
        self.assertTrue(hi['expired'])
        self.assertFalse(hi['expiring_soon'])
        self.assertEqual(hi['expiry_status'], 'expired')
        self.assertIn('500 mg', hi['dosage'])
        self.assertIn('Günde 2 kez', hi['dosage'])
        self.assertIn('süt', hi['allergens'])
        self.assertNotIn('gluten', hi['allergens'])
        self.assertEqual(hi['product'], 'PAROL 500 mg Tablet')

        # Expiring within 30 days
        soon_milk = "GÜNLÜK SÜT\nSKT: 20.12.2026\nFiyat: 38,50 TL"
        hi_soon = extract_smart_highlights(soon_milk, today=today)
        self.assertFalse(hi_soon['expired'])
        self.assertTrue(hi_soon['expiring_soon'])
        self.assertEqual(hi_soon['expiry_days_remaining'], 15)

        # Banknote & transit/door numbers (without false positives on mg / L / no sugar)
        self.assertEqual(extract_smart_highlights("TÜRKİYE CUMHURİYET MERKEZ BANKASI\n200 TÜRK LİRASI")['price'], '200 TL')
        self.assertEqual(extract_smart_highlights("İETT 500T TUZLA - CEVİZLİBAĞ")['number'], '500T')
        self.assertEqual(extract_smart_highlights("Kardiyoloji Polikliniği\nKat 3\nKapı 12")['number'], 'Kat 3')
        self.assertNotIn('number', extract_smart_highlights("Diet Cola no sugar 500 mg 1L"))

    def test_all_10_canonical_intents_and_age_profile_adaptation(self):
        samples = [
            ('Işık açık mı?', 'light'),
            ('Bu gömlek ne renk?', 'color'),
            ('Son kullanma tarihi geçmiş mi?', 'expiry'),
            ('Günde kaç kez, doz ne?', 'dosage'),
            ('Kaç mg?', 'dosage'),
            ('Bu süt kaç lira?', 'price'),
            ('Bu para kaç lira?', 'price'),
            ('İçinde gluten var mı?', 'allergen'),
            ('Telefon numarası ne?', 'phone'),
            ('Tel?', 'phone'),
            ('Kaç numaralı otobüs bu?', 'number'),
            ('Kaçıncı kat?', 'number'),
            ('Hangi hat?', 'number'),
            ('Bu ne ilacı, kısaca özetle?', 'summary'),
            ('Hepsini baştan oku', 'full'),
            ('Bu paragrafı oku', 'full'),
            ('Otelin adı ne?', 'full'),
            ('Dikkat edin lütfen', 'full'),
        ]
        for question, expected in samples:
            with self.subTest(question=question):
                intent = classify_question_intent(question)
                self.assertEqual(intent, expected)
                self.assertIn(intent, CANONICAL_INTENTS)

        # Profile aliases normalize cleanly
        for raw, canonical in [
            ('cocuk', 'cocuk'), ('CHILD', 'cocuk'), ('çocuk', 'cocuk'),
            ('yetiskin', 'yetiskin'), ('STANDARD', 'yetiskin'), ('standart', 'yetiskin'),
            ('yasli', 'yasli'), ('SENIOR', 'yasli'), ('kıdemli', 'yasli'),
            ('uzman', 'uzman'), ('EXPERT', 'uzman'),
        ]:
            self.assertEqual(parse_profile(raw), canonical)
            self.assertIn(canonical, PROFILES)

        # Age-adapted expired medicine answers
        today = datetime.date(2026, 12, 5)
        med = "PAROL 500 mg\nGünde 2 kez tok karnına\nSKT: 01.2025"
        child_ans = answer_question(med, question='SKT geçmiş mi?', profile='cocuk', today=today)
        senior_ans = answer_question(med, question='SKT geçmiş mi?', profile='yasli', today=today)
        expert_ans = answer_question(med, question='SKT geçmiş mi?', profile='uzman', today=today)
        self.assertTrue(child_ans['expired'])
        self.assertIn('büyüğüne', child_ans['answer'])
        self.assertIn('önemli uyarı', senior_ans['answer'])
        self.assertLess(len(expert_ans['answer']), len(senior_ans['answer']))

        # Even when asking dosage on an expired box, safety warning leads!
        dose_ans = answer_question(med, question='Doz ne?', profile='yasli', today=today)
        self.assertEqual(dose_ans['intent'], 'dosage')
        self.assertIn('geçmiş', dose_ans['answer'])
        self.assertIn('500 mg', dose_ans['answer'])

        # Allergen specific query
        cookie = "Kakaolu Bisküvi\nİçindekiler: Buğday unu (gluten), süt tozu, fındık."
        al_yes = answer_question(cookie, question='Gluten var mı?', profile='yetiskin')
        self.assertEqual(al_yes['intent'], 'allergen')
        self.assertIn('gluten', al_yes['answer'].lower())
        al_no = answer_question(cookie, question='Yumurta var mı?', profile='yetiskin')
        self.assertIn('görülmedi', al_no['answer'].lower())

    def test_critical_intents_win_over_light_and_colour_words(self):
        # 10 Dec 2026 audit: "ışığa duyarlı" made a medicine question 'light', so the bridge answered about the room.
        critical = [
            ('Bu ilaç ışığa duyarlı mı, son kullanma tarihi ne?', 'expiry'),
            ('Işıktan korunmalı mı, SKT ne?', 'expiry'),
            ('Kutunun rengi ne, son kullanma tarihi geçmiş mi?', 'expiry'),
            ('Lamba ışığında dozu ne yazıyor?', 'dosage'),
            ('Kaç mg, ışığa dayanıklı mı?', 'dosage'),
            ('Bu kırmızı paket kaç lira?', 'price'),
            ('Işıklı oyuncağın fiyatı ne?', 'price'),
        ]
        plain = [
            ('Oda ışığı açık mı?', 'light'),
            ('Işık açık mı?', 'light'),
            ('Işığı bul', 'light'),
            ('Lamba yanıyor mu?', 'light'),
            ('Flaş açık mı?', 'light'),
            ('Oda karanlık mı?', 'light'),
            ('Bu para ne renk?', 'color'),
            ('Gömleğin rengi ne?', 'color'),
            ('Işık ne kadar parlak?', 'light'),
        ]
        for question, expected in critical + plain:
            with self.subTest(question=question):
                self.assertEqual(classify_question_intent(question), expected)

    def test_ask_endpoint_zero_ocr_routing_cache_and_audio_mode(self):
        real_app = App(TOKEN, Engine())
        dark_jpg = make_jpeg(color=(10, 10, 10), size=(80, 80))

        # 1. "Işık açık mı?" on pitch-black frame -> ZERO Tesseract calls, returns ok=True!
        with patch('app.subprocess.run') as proc:
            status, headers, body = self.request(
                real_app,
                body_bytes=dark_jpg,
                PATH_INFO='/v1/ask',
                QUERY_STRING='question=I%C5%9F%C4%B1k+a%C3%A7%C4%B1k+m%C4%B1%3F&profile=cocuk',
            )
        proc.assert_not_called()
        self.assertEqual(status, '200 OK')
        parsed = json.loads(body.decode('utf-8'))
        self.assertTrue(parsed['ok'])
        self.assertEqual(parsed['intent'], 'light')
        self.assertEqual(parsed['profile'], 'cocuk')
        self.assertIn('karanlık', parsed['answer'].lower())
        self.assertEqual(headers['X-Detected-Intent'], 'light')
        self.assertEqual(headers['X-Torch-Recommended'], '1')

        # 2. "Bu ne renk?" -> ZERO Tesseract calls!
        red_jpg = make_jpeg(color=(215, 25, 25), size=(80, 80))
        with patch('app.subprocess.run') as proc:
            status, headers, body = self.request(
                real_app,
                body_bytes=red_jpg,
                PATH_INFO='/v1/ask',
                HTTP_X_QUESTION='Bu ne renk?',
            )
        proc.assert_not_called()
        self.assertEqual(status, '200 OK')
        parsed = json.loads(body.decode('utf-8'))
        self.assertEqual(parsed['intent'], 'color')
        self.assertIn('kırmızı', parsed['answer'].lower())

        # 3. Follow-up Q&A on same image reuses _ocr_cache: Tesseract runs once for 3 questions, plus once
        #    for the offline agreement check's second channel (also cached by frame digest).
        page_jpg = make_jpeg(color=(220, 220, 220), size=(120, 90), striped=True)
        ocr_calls = []

        def fake_run(cmd, **kwargs):
            ocr_calls.append(cmd[0])
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text(
                    "PAROL 500 mg\nGünde 2 kez tok karnına\nSKT: 08.2028\nFiyat: 89,50 TL",
                    encoding='utf-8',
                )
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-qa-answer')

        with patch('app.subprocess.run', side_effect=fake_run):
            s1, h1, b1 = self.request(
                real_app, body_bytes=page_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=SKT+ne%3F&profile=yasli',
            )
            s2, h2, b2 = self.request(
                real_app, body_bytes=page_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Doz+ne%3F&profile=yetiskin',
            )
            s3, h3, b3 = self.request(
                real_app, body_bytes=page_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Ka%C3%A7+lira%3F',
                HTTP_ACCEPT='audio/mpeg',
            )
        self.assertEqual(s1, '200 OK')
        self.assertEqual(s2, '200 OK')
        self.assertEqual(s3, '200 OK')
        self.assertEqual(ocr_calls.count('tesseract'), 2)
        p1 = json.loads(b1.decode('utf-8'))
        self.assertEqual((p1['intent'], p1['offline_check']), ('expiry', 'agree'))
        self.assertEqual(h1['X-Cache-Hit'], '0')
        p2 = json.loads(b2.decode('utf-8'))
        self.assertEqual(p2['intent'], 'dosage')
        self.assertIn('500 mg', p2['answer'])
        self.assertTrue(p2['cache_hit'])
        self.assertEqual(h2['X-Cache-Hit'], '1')
        self.assertEqual(b3, b'mp3-qa-answer')
        self.assertEqual(h3['X-Audio-Format'], 'mp3_16000_mono')

    def test_ask_stream_ndjson_sse_low_light_and_reject_stages(self):
        real_app = App(TOKEN, Engine(enable_cache=False))
        dim_jpg = make_dim_text_jpeg(size=(240, 180), bg=42, fg=18)

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text("MİGROS\nSKT: 10.2028\nTOPLAM: 62,00 TL", encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-stream-bytes')

        # 1. NDJSON stream on dim frame -> includes enhancing_low_light + audio_ready + done
        with patch('app.subprocess.run', side_effect=fake_run):
            status, headers, body = self.request(
                real_app,
                body_bytes=dim_jpg,
                PATH_INFO='/v1/ask/stream',
                QUERY_STRING='question=Fiyat+ne%3F&audio=1&profile=yasli',
            )
        self.assertEqual(status, '200 OK')
        self.assertIn('application/x-ndjson', headers['Content-Type'])
        self.assertEqual(headers['X-Accel-Buffering'], 'no')
        self.assertEqual(headers['X-Stream-Mode'], 'stage-progressive')

        events = [json.loads(line) for line in body.decode('utf-8').splitlines() if line.strip()]
        stages = [e['stage'] for e in events]
        for st in stages:
            self.assertIn(st, STREAM_STAGES)
        self.assertEqual(
            stages,
            ['quality_warn', 'enhancing_low_light', 'ocr_started', 'first_answer', 'full_text', 'audio_ready', 'done'],
        )
        ans_ev = next(e for e in events if e['stage'] == 'first_answer')
        self.assertEqual(ans_ev['intent'], 'price')
        self.assertIn('62,00 TL', ans_ev['answer'])
        aud_ev = next(e for e in events if e['stage'] == 'audio_ready')
        self.assertEqual(base64.b64decode(aud_ev['audio_b64']), b'mp3-stream-bytes')
        self.assertTrue(events[-1]['ok'])
        self.assertTrue(events[-1]['low_light_enhanced'])

        # 2. SSE stream format (Accept: text/event-stream) on bright frame
        bright_jpg = make_jpeg(color=(220, 220, 220), size=(120, 90), striped=True)
        with patch('app.subprocess.run', side_effect=fake_run):
            status, headers, body = self.request(
                real_app,
                body_bytes=bright_jpg,
                PATH_INFO='/v1/ask/stream',
                HTTP_ACCEPT='text/event-stream',
                QUERY_STRING='question=Fiyat+ne%3F',
            )
        self.assertEqual(status, '200 OK')
        self.assertIn('text/event-stream', headers['Content-Type'])
        text = body.decode('utf-8')
        self.assertIn('event: quality_ok\n', text)
        self.assertIn('event: first_answer\n', text)
        self.assertIn('event: done\n', text)

        # 3. Pitch-black frame -> quality_reject -> done with 0 Tesseract calls
        dark_jpg = make_jpeg(color=(6, 6, 6), size=(80, 80))
        with patch('app.subprocess.run') as proc:
            status, _, body = self.request(
                real_app,
                body_bytes=dark_jpg,
                PATH_INFO='/v1/ask/stream',
                QUERY_STRING='question=Fiyat+ne%3F',
            )
        proc.assert_not_called()
        self.assertEqual(status, '200 OK')
        rej_events = [json.loads(line) for line in body.decode('utf-8').splitlines() if line.strip()]
        self.assertEqual([e['stage'] for e in rej_events], ['quality_reject', 'done'])
        self.assertFalse(rej_events[-1]['ok'])
        self.assertEqual(rej_events[0]['quality_code'], 'dark')

        # 4. Closing /v1/ask/stream BEFORE next() still releases slot!
        env = dict(
            PATH_INFO='/v1/ask/stream', REQUEST_METHOD='POST', HTTP_AUTHORIZATION='Bearer ' + TOKEN,
            HTTP_X_REQUEST_ID='06' * 16, CONTENT_TYPE='image/jpeg', CONTENT_LENGTH=str(len(bright_jpg)),
        )
        env['wsgi.input'] = io.BytesIO(bright_jpg)
        resp = []
        with patch('app.subprocess.run', side_effect=fake_run):
            stream_obj = real_app(env, lambda s, h: resp.extend([s, dict(h)]))
            stream_obj.close()
        self.assertTrue(real_app.slot.acquire(blocking=False))
        real_app.slot.release()

    def test_concurrent_fast_preflight_not_blocked_by_active_ocr_slot(self):
        real_app = App(TOKEN, Engine())
        jpg = make_jpeg(color=(210, 210, 210), size=(80, 80), striped=True)

        started = threading.Event()
        release_ocr = threading.Event()
        results = {}

        def slow_run(cmd, **kwargs):
            if cmd[0] == 'tesseract':
                started.set()
                release_ocr.wait(timeout=3.0)
                Path(cmd[2] + '.txt').write_text('Paralel test metni', encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-concurrent')

        def run_heavy():
            results['heavy'] = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/read')

        with patch('app.subprocess.run', side_effect=slow_run):
            t = threading.Thread(target=run_heavy)
            t.start()
            self.assertTrue(started.wait(timeout=2.0))

            # Another heavy OCR request gets 503 busy (queue off here; its wait is tested separately)
            real_app.slot.wait_s = 0
            busy_status, _, _ = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/read')
            self.assertTrue(busy_status.startswith('503'))

            # Fast vision /v1/preflight and JSON /v1/light STILL succeed concurrently!
            pf_status, _, pf_body = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/preflight')
            lt_status, _, _ = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/light')
            self.assertEqual(pf_status, '200 OK')
            self.assertEqual(json.loads(pf_body.decode('utf-8'))['quality_code'], 'ok')
            self.assertEqual(lt_status, '200 OK')

            release_ocr.set()
            t.join(timeout=3.0)

        self.assertEqual(results['heavy'][0], '200 OK')
        self.assertEqual(results['heavy'][2], b'mp3-concurrent')

    def test_read_stream_cache_hit_skips_ocr_and_tts(self):
        real_app = App(TOKEN, Engine(enable_cache=True))
        jpg = make_jpeg(color=(220, 220, 220), size=(80, 80), striped=True)
        calls = []

        def fake_run(cmd, **kwargs):
            calls.append(Path(cmd[2]).name if cmd[0] == 'tesseract' else cmd[0])
            if cmd[0] == 'tesseract':
                Path(cmd[2] + '.txt').write_text("Kısa metin.", encoding='utf-8')
            elif cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-short')

        with patch('app.subprocess.run', side_effect=fake_run):
            s1, h1, b1 = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/read/stream')
            s2, h2, b2 = self.request(real_app, body_bytes=jpg, PATH_INFO='/v1/read/stream')
        self.assertEqual((s1, b1), ('200 OK', b'mp3-short'))
        self.assertEqual((s2, b2), ('200 OK', b'mp3-short'))
        self.assertEqual(calls.count('ocr'), 1)
        self.assertEqual(calls.count('espeak-ng'), 1)
        self.assertEqual(h1['X-Cache-Hit'], '0')
        self.assertEqual(h2['X-Cache-Hit'], '1')

    def test_wsgi_headers_latin1_safe_on_turkish_color_audio_and_ask_guidance_consistency(self):
        real_app = App(TOKEN, Engine(enable_cache=False))

        def fake_run(cmd, **kwargs):
            if cmd[0] == 'espeak-ng':
                write_silence_wav(cmd[cmd.index('-w') + 1])
            elif cmd[0] == 'ffmpeg':
                Path(cmd[-1]).write_bytes(b'mp3-audio')

        # 1. /v1/color?guidance_audio=1 on a red frame ('kırmızı') must emit latin-1-safe headers (PEP 3333 / Gunicorn)
        red_jpg = make_jpeg(color=(215, 25, 25), size=(80, 80))
        with patch('app.subprocess.run', side_effect=fake_run):
            status, headers, body = self.request(
                real_app,
                body_bytes=red_jpg,
                PATH_INFO='/v1/color',
                QUERY_STRING='guidance_audio=1',
            )
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, b'mp3-audio')
        self.assertEqual(headers['X-Color-Primary'], 'kirmizi')
        for k, v in headers.items():
            k.encode('latin-1')
            v.encode('latin-1')

        # 2. /v1/ask consistency: guidance_audio=0 returns 422 no_text even with Accept: audio/mpeg or audio=1;
        #    guidance_audio=1 returns 200 OK spoken guidance (both JSON and audio/mpeg).
        dark_jpg = make_jpeg(color=(6, 6, 6), size=(80, 80))
        with patch('app.subprocess.run', side_effect=fake_run):
            s_json, h_json, b_json = self.request(
                real_app, body_bytes=dark_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Fiyat+ne%3F&audio=1',
            )
            s_mp3, h_mp3, b_mp3 = self.request(
                real_app, body_bytes=dark_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Fiyat+ne%3F',
                HTTP_ACCEPT='audio/mpeg',
            )
            s_g_mp3, h_g_mp3, b_g_mp3 = self.request(
                real_app, body_bytes=dark_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Fiyat+ne%3F&guidance_audio=1',
                HTTP_ACCEPT='audio/mpeg',
            )
            s_g_json, h_g_json, b_g_json = self.request(
                real_app, body_bytes=dark_jpg, PATH_INFO='/v1/ask',
                QUERY_STRING='question=Fiyat+ne%3F&guidance_audio=1',
            )
        self.assertTrue(s_json.startswith('422'))
        self.assertEqual(json.loads(b_json.decode('utf-8'))['diagnosis'], 'dark')
        self.assertTrue(s_mp3.startswith('422'))
        self.assertEqual(json.loads(b_mp3.decode('utf-8'))['diagnosis'], 'dark')
        self.assertEqual(s_g_mp3, '200 OK')
        self.assertEqual(b_g_mp3, b'mp3-audio')
        self.assertEqual(s_g_json, '200 OK')
        parsed_gj = json.loads(b_g_json.decode('utf-8'))
        self.assertFalse(parsed_gj['ok'])
        self.assertEqual(parsed_gj['diagnosis'], 'dark')
        self.assertEqual(base64.b64decode(parsed_gj['audio_b64']), b'mp3-audio')
        for hdrs in (h_json, h_mp3, h_g_mp3, h_g_json):
            for k, v in hdrs.items():
                k.encode('latin-1')
                v.encode('latin-1')

    def test_caddyfile_and_dockerfile_streaming_and_limits(self):
        caddy = (SERVICE_DIR / 'Caddyfile').read_text(encoding='utf-8')
        self.assertIn('flush_interval -1', caddy)
        self.assertIn('max_size 2MiB', caddy)
        self.assertIn('key_type rsa2048', caddy)
        self.assertIn('issuer acme', caddy)   # Let's Encrypt only: the phone fills in ISRG Root X1 (setup_qr.py)
        self.assertEqual(caddy.count('{'), caddy.count('}'))

        dockerfile = (SERVICE_DIR / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('gunicorn', dockerfile)
        self.assertIn('--keep-alive', dockerfile)
        self.assertIn('--threads', dockerfile)
        self.assertIn('setup_qr.py', dockerfile)   # docker compose run --rm ocr python setup_qr.py


class LabelPatternsTest(unittest.TestCase):
    """What counts as an allergen, a dose and an expiry label; the phone's SmartTextAnalyzer has the same rules."""
    DAY = datetime.date(2026, 12, 5)

    def field(self, text, name):
        return extract_smart_highlights(text, today=self.DAY).get(name)

    def test_a_dose_is_never_cut_out_of_a_longer_number(self):
        # Reported from the phone's side on 21 Dec 2026: "2x0.125 mg" gave "125 mg", and both OCR channels agree on it.
        self.assertEqual(app.extract_smart_highlights('2x0.125 mg')['dosage'], '2x0.125 mg')
        for label in ('.5 mg tablet', ',5 mg tablet', 'O,5 mg tablet', 'v1.500 mg', '500/125 mg'):
            self.assertNotIn('dosage', app.extract_smart_highlights(label), label)
        self.assertEqual(app.extract_smart_highlights('PENADUR 1.200.000 IU')['dosage'], '1.200.000 IU')
        for label in ('1.200.000 IU', '1000 IU', '0,125 mg'):   # whole: compared and confirmed by the second channel
            self.assertEqual(app.offline_agreement('dosage', label, label, first_text=label), 'agree', label)
        self.assertEqual(app.offline_agreement('dosage', '1.200.000 IU', '1.200 IU', first_text='1.200.000 IU'), 'differ')
        self.assertEqual(app.offline_agreement('dosage', '1.2.3 mg', '1.2.3 mg', first_text='1.2.3 mg'), 'missing')

    def test_allergens_with_suffixes_and_without_accents(self):
        for text, groups in (
                ('Sütlü çikolata', ['süt']), ('Fındıklı gofret', ['fındık']), ('SÜTÜN PROTEİNİ', ['süt']),
                ('Buğdaylı, susamlı kraker', ['gluten', 'susam']), ('sut, bugday, cavdar', ['gluten', 'süt']),
                ('Hardal, kereviz ve sülfit içerir', ['hardal', 'kereviz', 'sülfit']),
                ('Koruyucu: E 223', ['sülfit']), ('Acı bakla unu', ['acı bakla']), ('İÇİNDEKİLER: SÜT TOZU', ['süt'])):
            with self.subTest(text=text):
                self.assertEqual(sorted(self.field(text, 'allergens') or []), sorted(groups))

    def test_free_from_claims_and_lookalikes_are_not_allergens(self):
        for text in ('Glutensiz', 'Laktozsuz, glutensiz ürün', 'Gluten içermez', 'Şekersiz sakız', 'Adı Soyadı: Ayşe',
                     'Balıkesir Cevizlibağ Çavdarhisar', 'Tablo sütun başlığı', 'Fındık ve susam bulunmamaktadır'):
            with self.subTest(text=text):
                self.assertFalse(self.field(text, 'allergens'), text)
        # The first word that decides is the one that counts: milk is in, gluten is not.
        self.assertEqual(self.field('Süt içerir gluten içermez', 'allergens'), ['süt'])

    def test_allergen_question_finds_the_suffixed_word(self):
        # Before 21 Dec 2026 the answer was "Metinde süt görülmedi" for a bar of milk chocolate.
        answer = answer_question('Sütlü çikolata 80 g', 'Süt var mı?', today=self.DAY)['answer']
        self.assertEqual(answer, 'Dikkat! Metinde süt geçiyor.')
        self.assertEqual(answer_question('Hardal içerir', 'Hardal var mı?', today=self.DAY)['intent'], 'allergen')

    def test_net_weight_is_not_a_dose(self):
        for text in ('Süzme Yoğurt\nNet: 250 g', 'Makarna 500 g', 'Maden suyu 200 ml', 'Net Ağırlık 400 gr',
                     '30 g krem', 'Kola 2x1 L', 'Net 1 g tablet şeker'):
            with self.subTest(text=text):
                self.assertIsNone(self.field(text, 'dosage'))

    def test_strengths_and_usage_that_are_doses(self):
        for text, dose in (
                ('Augmentin 1 g film tablet', '1 g'), ('250 mg/5 ml şurup', '250 mg/5 ml'), ('PAROL 500 mg', '500 mg'),
                ('Günde 3 kez 5 ml', 'Günde 3 kez 5 ml'), ('2x1 tok karnına', '2x1 tok karnına'),
                ('1 x 1/2 tablet', '1 x 1/2 tablet'), ('Vitamin D 1000 IU', '1000 IU'), ('5 g/100 ml', '5 g/100 ml')):
            with self.subTest(text=text):
                self.assertEqual(self.field(text, 'dosage'), dose)

    def test_expiry_labels_tesseract_garbles(self):
        for text in ('Son Tüketim Tatihi: 21.11.2027', 'Son Kul. Tar.: 21.11.2027', 'EXP DATE: 21/11/2027'):
            with self.subTest(text=text):
                self.assertEqual(self.field(text, 'expiry_iso'), '2027-11-21')
        for text in ('Üretim Tatihi: 21.11.2026', 'EXPRES 10.2027', 'Parti 21.11.2027'):
            with self.subTest(text=text):
                self.assertIsNone(self.field(text, 'expiry'))


if __name__ == '__main__':
    unittest.main()
