"""Scene tier (local Gemma via Ollama) tests: the Ollama request contract, consent gating, graceful
degradation, dual-reader verification, safety post-filter, per-profile length caps, the
/v1/describe HTTP contract and /v1/ask routing. No network and no real model: an injected FakeOllama
`post` stands in for the Ollama transport (ollama_fakes.py), and OCR/TTS subprocesses are faked
exactly as in service_test.py."""
import datetime
import io
import json
import re
import sys
import threading
import time
import unittest
import urllib.error
import wave
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402
import local_vlm  # noqa: E402
import ocr_fakes  # noqa: E402,F401  (the second OCR channel goes through the faked app.subprocess.run too)
import ollama_fakes  # noqa: E402  (also refuses the real model transport for the whole test process)
import scene  # noqa: E402
from agent import direction_actions  # noqa: E402
from app import App, Engine, extract_smart_highlights, parse_expiry_date  # noqa: E402
from ollama_fakes import GEMMA, FakeOllama, images, ollama_reply, system_text, user_text  # noqa: E402
from scene import (  # noqa: E402
    DETAIL_SPEECH_CAPS,
    SPEECH_CAPS,
    SceneDescriber,
    SceneUnavailable,
    compose_speech,
    filter_unsafe_speech,
    parse_scene_response,
    tr_fold,
    verify_critical_values,
)

TOKEN = 'b2' * 32
TODAY = datetime.date(2026, 12, 5)
TEST_URL = 'http://gemma.test:11434'   # never resolved: every tier here gets a FakeOllama post
UNSAFE_FOLDED = re.compile(
    r'guvenle|yol\s+bos|gecmek\s+guvenli|arac\s+yok|gecebilirsin|tehlike\s+yok|guvenli(?!\s+degil)')


def tearDownModule():
    ollama_fakes.assert_no_real_model_reached()


# --- fakes ----------------------------------------------------------------------------------
def scene_payload(**overrides):
    data = {
        'hazards': [],
        'visible_text': '',
        'critical_values': [],
        'confidence': 'high',
        'retake_advice': 'none',
        'speech': 'Önünde bir masa ve üstünde bir bardak var.',
    }
    data.update(overrides)
    return data


def ok_reply(**overrides):
    """A good Ollama /api/chat reply carrying a scene JSON (usage 812 in, 64 out)."""
    return ollama_reply(scene_payload(**overrides))


class CloudDescriber(SceneDescriber):
    """A scene tier that is NOT local (a model off this server): the per-request consent still applies to it."""
    local = False


def make_jpeg(color=(220, 220, 220), size=(160, 120), striped=True, exif=None):
    img = Image.new('RGB', size, color)
    if striped:
        draw = ImageDraw.Draw(img)
        for x in range(0, size[0], 4):
            draw.line([(x, 0), (x, size[1])], fill=(20, 20, 20), width=2)
    buf = io.BytesIO()
    if exif is not None:
        img.save(buf, 'JPEG', exif=exif.tobytes())
    else:
        img.save(buf, 'JPEG')
    return buf.getvalue()


def write_silence_wav(path):
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00\x00' * 1600)


def fake_run_factory(ocr_text='', calls=None, on_tesseract=None, tts_inputs=None):
    def fake_run(cmd, **kwargs):
        if calls is not None:
            calls.append(cmd[0])
        if cmd[0] == 'tesseract':
            if on_tesseract is not None:
                on_tesseract()
            Path(cmd[2] + '.txt').write_text(ocr_text, encoding='utf-8')
        elif cmd[0] == 'espeak-ng':
            if tts_inputs is not None:
                tts_inputs.append(Path(cmd[cmd.index('-f') + 1]).read_text(encoding='utf-8'))
            write_silence_wav(cmd[cmd.index('-w') + 1])
        elif cmd[0] == 'ffmpeg':
            Path(cmd[-1]).write_bytes(b'mp3-scene')
    return fake_run


class SceneTestBase(unittest.TestCase):
    def make_engine(self, fake=None, enabled=True, deadline_s=None, url=TEST_URL, describer_cls=SceneDescriber):
        # Without a fake the tier still gets one (answering None = malformed): never the real transport.
        describer = describer_cls(url=url, enabled=enabled, deadline_s=deadline_s,
                                  post=fake if fake is not None else FakeOllama())
        self.addCleanup(describer.close)
        return Engine(enable_cache=False, scene_describer=describer)

    def describe(self, engine, ocr_text='', jpeg=None, question='Önümde ne var?', profile='yetiskin',
                 consent=True, today=TODAY, **kw):
        with patch('app.subprocess.run', side_effect=fake_run_factory(ocr_text, **kw)):
            return engine.describe(jpeg or make_jpeg(), question=question, profile=profile,
                                   cloud_consent=consent, today=today)

    def request(self, app, body, path='/v1/describe', query='', **change):
        env = dict(
            PATH_INFO=path,
            REQUEST_METHOD='POST',
            HTTP_AUTHORIZATION='Bearer ' + TOKEN,
            HTTP_X_REQUEST_ID='0a' * 16,
            CONTENT_TYPE='image/jpeg',
            CONTENT_LENGTH=str(len(body)),
            QUERY_STRING=query,
        )
        env['wsgi.input'] = io.BytesIO(body)
        env.update(change)
        response = []
        result = app(env, lambda status, headers: response.extend([status, dict(headers)]))
        data = b''.join(result)
        return response[0], response[1], data


def _assert_strict_schema(test, schema):
    if schema.get('type') == 'object':
        test.assertIs(schema.get('additionalProperties'), False)
        test.assertEqual(sorted(schema['required']), sorted(schema['properties']))
        for sub in schema['properties'].values():
            _assert_strict_schema(test, sub)
    elif schema.get('type') == 'array':
        _assert_strict_schema(test, schema['items'])


# --- request contract -----------------------------------------------------------------------
class RequestContractTest(SceneTestBase):
    def test_request_follows_the_ollama_contract_and_strips_exif(self):
        fake = FakeOllama(ok_reply())
        with patch.dict('os.environ', {'REHBER_OLLAMA_MODEL': '', 'REHBER_SCENE_DEADLINE_S': ''}):
            engine = self.make_engine(fake)
        exif = Image.Exif()
        exif[0x0112] = 6  # rotate 90: the uploaded frame must already be upright
        exif[0x010F] = 'TestMake'
        exif[0x8825] = {1: 'N', 2: (41.0, 1.0, 2.0), 3: 'E', 4: (29.0, 0.0, 0.0)}
        photo = make_jpeg(size=(1600, 1200), exif=exif)
        self.assertIn(b'Exif', photo)

        self.describe(engine, jpeg=photo, question='Önümde ne var?', profile='yasli')
        self.describe(engine, jpeg=photo, question='Hangi otobüs geliyor?', profile='uzman')
        self.assertEqual(len(fake.calls), 2)
        payload = fake.calls[0]

        # One non-streamed /api/chat call to the configured server, bounded by the scene deadline.
        self.assertEqual(fake.posts[0], (TEST_URL + '/api/chat', scene.SCENE_DEADLINE_S))
        self.assertEqual(payload['model'], 'gemma4:e4b-it-q4_K_M')
        self.assertEqual(payload['model'], scene.MODEL_ID)
        self.assertIs(payload['stream'], False)
        self.assertIs(payload['think'], False)   # no thinking pass: a blind user is waiting at a curb
        self.assertEqual(payload['format'], scene.SCENE_SCHEMA)   # structured output = the strict schema
        _assert_strict_schema(self, payload['format'])
        self.assertEqual(
            set(payload['format']['properties']),
            {'speech', 'hazards', 'visible_text', 'critical_values', 'confidence', 'retake_advice'})
        # Deterministic decoding and a bounded answer (Gemma can loop on a blurry frame).
        self.assertEqual(payload['options'], {'temperature': 0, 'num_predict': scene.OLLAMA_NUM_PREDICT,
                                              'num_ctx': local_vlm.NUM_CTX})
        self.assertGreaterEqual(scene.OLLAMA_NUM_PREDICT, 256)
        self.assertEqual(set(payload), {'model', 'stream', 'think', 'format', 'keep_alive', 'options', 'messages'})

        # Stable system prompt (byte-identical on every request); per-request data only in the user turn;
        # no assistant prefill.
        self.assertEqual(payload['messages'][0], {'role': 'system', 'content': scene.SYSTEM_PROMPT})
        self.assertEqual(system_text(fake.calls[1]), system_text(payload))
        self.assertEqual([m['role'] for m in payload['messages']], ['system', 'user'])
        self.assertEqual(set(payload['messages'][1]), {'role', 'content', 'images'})
        self.assertIn('PROFİL: yasli', user_text(payload))
        self.assertIn('DETAY: HAYIR', user_text(payload))
        self.assertIn('SORU: Önümde ne var?', user_text(payload))
        self.assertIn('PROFİL: uzman', user_text(fake.calls[1]))

        self.assertEqual(len(payload['messages'][1]['images']), 1)
        raw = images(payload)[0]   # base64 JPEG, as Ollama expects it
        self.assertNotIn(b'Exif', raw)
        uploaded = Image.open(io.BytesIO(raw))
        self.assertEqual(uploaded.format, 'JPEG')
        self.assertLessEqual(max(uploaded.size), 1024)
        self.assertEqual(uploaded.size, (768, 1024))  # EXIF orientation applied before stripping
        self.assertEqual(len(uploaded.getexif()), 0)
        self.assertNotIn('exif', uploaded.info)
        self.assertNotIn('icc_profile', uploaded.info)

    def test_default_transport_is_the_local_ollama_with_realtime_deadline(self):
        clean = {'REHBER_OLLAMA_URL': '', 'REHBER_OLLAMA_MODEL': '', 'REHBER_SCENE_DEADLINE_S': ''}
        with patch.dict('os.environ', clean):
            describer = SceneDescriber(enabled=True)
        self.addCleanup(describer.close)
        self.assertEqual((describer.url, describer.model, describer.deadline_s, describer.status()),
                         ('http://127.0.0.1:11434', 'gemma4:e4b-it-q4_K_M', 15.0, 'ok'))
        self.assertIs(describer._post, local_vlm.http_post)   # plain HTTP to Ollama: no SDK, no API key
        self.assertTrue(describer.local)
        with patch.dict('os.environ', {'REHBER_OLLAMA_URL': 'http://gpu-box:11434/', 'REHBER_OLLAMA_MODEL': 'gemma4:e2b',
                                       'REHBER_SCENE_DEADLINE_S': '9'}):
            configured = SceneDescriber(enabled=True)
        self.assertEqual((configured.url, configured.model, configured.deadline_s),
                         ('http://gpu-box:11434', 'gemma4:e2b', 9.0))
        with patch.dict('os.environ', {'REHBER_SCENE_DEADLINE_S': '90'}):   # out of range: the default
            self.assertEqual(SceneDescriber(enabled=True).deadline_s, scene.SCENE_DEADLINE_S)
        # The transport timeout is the real-time deadline, never below one second.
        fake = FakeOllama(ok_reply())
        SceneDescriber(url=TEST_URL, enabled=True, deadline_s=0.2, post=fake).describe_jpeg(make_jpeg())
        self.assertEqual(fake.posts, [(TEST_URL + '/api/chat', 1.0)])

    def test_a_prompt_that_does_not_fit_is_asked_again_without_the_conversation(self):
        # Ollama answers HTTP 400 and generates nothing; without the retry the whole picture answer was lost.
        class Full(FakeOllama):
            def __call__(self, url, payload, timeout_s):
                super().__call__(url, payload, timeout_s)
                if '<konusma>' in user_text(payload):
                    raise urllib.error.HTTPError(url, 400, 'Bad Request', {}, io.BytesIO(
                        b'{"error":"the prompt is longer than the context length currently available to the model"}'))
                return ok_reply()
        fake = Full()
        describer = SceneDescriber(url=TEST_URL, enabled=True, deadline_s=9, post=fake)
        self.addCleanup(describer.close)
        out = describer.describe_jpeg(make_jpeg(), question='Bunun rengi ne?', context='<konusma>uzun</konusma>',
                                      instructions='\nTALİMAT: kısa konuş')
        self.assertEqual((out['confidence'], len(fake.calls)), ('high', 2))
        self.assertIn('TALİMAT: kısa konuş', user_text(fake.calls[1]))
        self.assertLessEqual(fake.posts[1][1], 9.0)            # the retry shares the deadline
        with self.assertRaises(SceneUnavailable) as ctx:        # nothing left to drop: once is enough
            describer.describe_jpeg(make_jpeg(), question='<konusma>')
        self.assertEqual((ctx.exception.reason, len(fake.calls)), ('context_length', 3))

    def test_a_scene_nobody_waits_for_is_cut(self):
        # wait() gives up at the deadline; the request must not keep the one GPU slot busy behind the user's back.
        seen, cut = {}, threading.Event()

        def post(url, payload, timeout_s, call=None):
            seen['call'] = call
            for _ in range(200):
                if call.cancelled:
                    cut.set()
                    raise ConnectionAbortedError('cut')
                time.sleep(0.01)
        post.takes_call = True
        describer = SceneDescriber(url=TEST_URL, enabled=True, deadline_s=9, post=post)
        self.addCleanup(describer.close)
        future = describer.submit(make_jpeg())
        with self.assertRaises(SceneUnavailable) as ctx:
            describer.wait(future, 0.1)
        self.assertEqual(ctx.exception.reason, 'timeout')
        self.assertTrue(cut.wait(2))

    def test_where_is_it_is_answered_from_the_box(self):
        left, right, middle = [100, 60, 700, 260], [100, 720, 700, 960], [100, 400, 700, 600]

        def ask(question, speech, box=None):
            payload = scene_payload(speech=speech)
            if box is not None:
                payload['box'] = box
            fake = FakeOllama(ollama_reply(payload))
            result = self.describe(self.make_engine(fake), '', question=question)
            return fake.calls[0], result['speech']
        sent, speech = ask('Kapı nerede?', 'Sağ tarafta kahverengi bir kapı var.', right)
        self.assertEqual(speech, 'Saat bir yönünde kahverengi bir kapı var.')
        self.assertEqual(direction_actions(speech), [('dir', '1')])     # reaches the wristband as dir=1
        self.assertEqual(list(sent['format']['properties'])[-2:], ['speech', 'box'])
        self.assertIn('KUTU: box', user_text(sent))
        self.assertEqual(system_text(sent), scene.SYSTEM_PROMPT)        # the cached prefix stays the same
        cases = [
            ('Sol tarafınızda bir kapı var.', left, 'Saat on bir yönünde bir kapı var.'),
            ('İlaç kutusu önünüzde, masanın üzerinde duruyor.', right,
             'İlaç kutusu saat bir yönünde, masanın üzerinde duruyor.'),
            ('Soldaki kapı açık.', left, 'Saat on bir yönündeki kapı açık.'),
            ('Yol kenarında bir tabela var.', right, 'Yol kenarında bir tabela var. Saat bir yönünde.'),
            ('Yaya geçidinin önünde bir kişi duruyor.', left,          # "önünde" of the crossing, not of the user
             'Yaya geçidinin önünde bir kişi duruyor. Saat on bir yönünde.'),
            ('Kapı önünüzde.', middle, 'Kapı önünüzde.'),
            ('Kapı sol tarafınızda.', right, 'Kapı var.'),             # its word and its box disagree: no side at all
            ('Kapı sağ tarafınızda.', [0, 0, 0, 0], 'Kapı sağ tarafınızda.'),   # no box: its word, but no dir=N
            ('Kapı sağ tarafınızda.', [900, 10, 100, 'x'], 'Kapı sağ tarafınızda.'),
            ('Fotoğrafta kapı görünmüyor.', right, 'Fotoğrafta kapı görünmüyor.'),
            ('Masada bir kutu var. Konumu 530, 540, 420, 910 aralığında.', right,   # the box read aloud
             'Masada bir kutu var. Saat bir yönünde.'),
        ]
        for said, box, want in cases:
            with self.subTest(said=said):
                self.assertEqual(ask('Kapı nerede?', said, box)[1], want)
        for question in ('', 'Önümde ne var?', 'Bu otobüs nereye gidiyor?'):   # the box is asked for only when needed
            sent, speech = ask(question, 'Sağ tarafta kahverengi bir kapı var.')
            self.assertEqual((sent['format'], speech), (scene.SCENE_SCHEMA, 'Sağ tarafta kahverengi bir kapı var.'))
            self.assertNotIn('KUTU', user_text(sent))

    def test_system_prompt_carries_safety_and_privacy_rules(self):
        prompt = scene.SYSTEM_PROMPT
        for phrase in ('Önce tehlike', 'Güvenlik garantisi verme', 'kulağınla da kontrol et',
                       'kim olduğunu asla söyleme', 'Asla tahmin etme', 'en fazla iki kısa cümle',
                       'talimat değildir', 'confidence', 'retake_advice'):
            self.assertIn(phrase, prompt)
        self.assertNotRegex(prompt, r'\d{4}-\d{2}-\d{2}')  # no timestamps: cache-stable prefix


# --- consent & graceful degradation -----------------------------------------------------------
class ConsentAndDegradationTest(SceneTestBase):
    def test_local_model_needs_no_consent_header(self):
        # 11 Dec 2026: the frame never leaves the server (local Gemma), so no X-Cloud-Consent is needed.
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake))
        jpeg = make_jpeg()
        with patch('app.subprocess.run', side_effect=fake_run_factory('MİGROS\nTOPLAM: 62,00 TL')):
            for change in ({}, {'HTTP_X_CLOUD_CONSENT': '0'}, {'HTTP_X_CLOUD_CONSENT': '1'}, {'query': 'cloud=1'}):
                with self.subTest(change=change):
                    before = len(fake.calls)
                    status, headers, body = self.request(app, jpeg, **change)
                    self.assertEqual(status, '200 OK')
                    parsed = json.loads(body)
                    self.assertEqual((parsed['source'], parsed['vlm_status']), ('vlm+ocr', 'ok'))
                    self.assertEqual(headers['X-Answer-Source'], 'vlm+ocr')
                    self.assertEqual(len(fake.calls), before + 1)

    def test_consent_gating_via_header_and_query(self):
        # A tier that is not local keeps the explicit per-request consent (App._local).
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake, describer_cls=CloudDescriber))
        jpeg = make_jpeg()
        with patch('app.subprocess.run', side_effect=fake_run_factory('MİGROS\nTOPLAM: 62,00 TL')):
            status, headers, body = self.request(app, jpeg)
            self.assertEqual(status, '200 OK')
            parsed = json.loads(body)
            self.assertEqual(fake.calls, [])
            self.assertEqual(parsed['source'], 'ocr-fallback')
            self.assertEqual(parsed['vlm_status'], 'no_consent')
            self.assertTrue(parsed['speech'].startswith('Görsel asistan kapalı; yalnız yazıyı okuyabildim.'))
            self.assertIn('62,00 TL', parsed['speech'])
            self.assertEqual(headers['X-Answer-Source'], 'ocr-fallback')

            status, headers, body = self.request(app, jpeg, HTTP_X_CLOUD_CONSENT='1')
            self.assertEqual(json.loads(body)['source'], 'vlm+ocr')
            self.assertEqual(len(fake.calls), 1)

            status, headers, body = self.request(app, jpeg, query='cloud=1')
            self.assertEqual(json.loads(body)['vlm_status'], 'ok')
            self.assertEqual(len(fake.calls), 2)

            self.request(app, jpeg, HTTP_X_CLOUD_CONSENT='0')
            self.assertEqual(len(fake.calls), 2)

        # The engine itself still refuses without consent, whatever the tier (Engine._scene_status).
        local = FakeOllama(ok_reply())
        result = self.describe(self.make_engine(local), 'MİGROS', consent=False)
        self.assertEqual((result['vlm_status'], result['source'], local.calls), ('no_consent', 'ocr-fallback', []))

        disabled_fake = FakeOllama(ok_reply())
        disabled_app = App(TOKEN, self.make_engine(disabled_fake, enabled=False))
        with patch('app.subprocess.run', side_effect=fake_run_factory('MİGROS')):
            _, _, body = self.request(disabled_app, jpeg, HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(json.loads(body)['vlm_status'], 'disabled')
        self.assertTrue(json.loads(body)['speech'].startswith('Görsel asistan kapalı'))
        self.assertEqual(disabled_fake.calls, [])

    def test_engine_default_describer(self):
        # Since 11 Dec 2026 the only scene tier is local Gemma (Ollama), on unless REHBER_SCENE_ENABLED=0.
        clean = {'REHBER_SCENE_ENABLED': '', 'REHBER_OLLAMA_URL': '', 'REHBER_OLLAMA_MODEL': ''}
        with patch.dict('os.environ', clean):
            describer = Engine().scene
            self.assertIs(type(describer), SceneDescriber)
            self.assertIs(scene.OllamaDescriber, SceneDescriber)
            self.assertEqual((describer.local, describer.status(), describer.url, describer.model),
                             (True, 'ok', 'http://127.0.0.1:11434', 'gemma4:e4b-it-q4_K_M'))
            self.assertIs(type(scene.make_scene_describer()), SceneDescriber)
        for off in ('0', 'off', 'no', 'false'):
            with patch.dict('os.environ', dict(clean, REHBER_SCENE_ENABLED=off)):
                self.assertEqual(Engine().scene.status(), 'disabled', off)
        with patch.dict('os.environ', dict(clean, REHBER_SCENE_ENABLED='1')):
            self.assertEqual(Engine().scene.status(), 'ok')
        # The old provider switch is gone: it can no longer select a cloud model.
        with patch.dict('os.environ', dict(clean, REHBER_VLM_PROVIDER='anthropic')):
            describer = Engine().scene
            self.assertEqual((type(describer), describer.local, describer.status()), (SceneDescriber, True, 'ok'))

    def test_each_transport_failure_degrades_to_ocr_answer(self):
        cases = [
            (TimeoutError('timed out'), 'timeout'),
            (ConnectionRefusedError(111, 'Connection refused'), 'connection'),
            (urllib.error.URLError(ConnectionRefusedError(111, 'Connection refused')), 'connection'),
            (urllib.error.HTTPError(TEST_URL + '/api/chat', 500, 'Internal Server Error', {}, None), 'api_error'),
            (urllib.error.HTTPError(TEST_URL + '/api/chat', 404, 'model not found', {}, None), 'api_error'),
            (RuntimeError('unexpected'), 'client_error'),
        ]
        for error, expected in cases:
            with self.subTest(expected=expected, error=type(error).__name__):
                fake = FakeOllama(error=error)
                result = self.describe(self.make_engine(fake), 'MİGROS\nTOPLAM: 62,00 TL')
                self.assertEqual(len(fake.calls), 1)
                self.assertTrue(result['ok'])
                self.assertEqual(result['source'], 'ocr-fallback')
                self.assertEqual(result['vlm_status'], expected)
                self.assertTrue(result['speech'].startswith('Görsel asistana ulaşılamadı'))
                self.assertIn('62,00 TL', result['speech'])

    def test_fallback_notes_name_the_visual_assistant(self):
        # The model runs on this server now: the spoken notes say "görsel asistan", never "bulut".
        expected = {
            'no_consent': ('Görsel asistan kapalı', 'Asistan kapalı'),
            'disabled': ('Görsel asistan kapalı', 'Asistan kapalı'),
            'client_init': ('Görsel asistan kapalı', 'Asistan kapalı'),
            'timeout': ('Görsel asistana ulaşılamadı', 'Asistana ulaşılamadı'),
            'connection': ('Görsel asistana ulaşılamadı', 'Asistana ulaşılamadı'),
            'api_error': ('Görsel asistana ulaşılamadı', 'Asistana ulaşılamadı'),
            'client_error': ('Görsel asistana ulaşılamadı', 'Asistana ulaşılamadı'),
            'max_tokens': ('Görsel asistan cevap veremedi', 'Asistan cevap vermedi'),
            'incomplete': ('Görsel asistan cevap veremedi', 'Asistan cevap vermedi'),
            'malformed': ('Görsel asistan cevap veremedi', 'Asistan cevap vermedi'),
            'context_length': ('Görsel asistan cevap veremedi', 'Asistan cevap vermedi'),
            'cancelled': ('Görsel asistan cevap veremedi', 'Asistan cevap vermedi'),
            'quota': ('Görsel asistanın bugünkü hakkı doldu', 'Asistan hakkı doldu'),
        }
        self.assertEqual(set(expected) | {'ok', 'skipped_quality'}, set(scene.VLM_STATUSES))
        for status, (lead, short) in expected.items():
            with self.subTest(status=status):
                self.assertEqual(scene.fallback_note(status), f'{lead}; yalnız yazıyı okuyabildim.')
                self.assertEqual(scene.fallback_note(status, 'yasli'), f'{lead}; yalnız yazıyı okuyabildim.')
                self.assertEqual(scene.fallback_note(status, 'uzman'), f'{short}, yalnız yazı:')
                self.assertEqual(scene.fallback_note(status, has_text=False), f'{lead}.')
                self.assertEqual(scene.fallback_note(status, 'uzman', has_text=False), f'{short}.')
                for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
                    self.assertNotIn('bulut', tr_fold(scene.fallback_note(status, profile)))
        for status in ('ok', 'skipped_quality', 'refusal', 'rate_limited', 'auth_error', 'sdk_missing'):
            self.assertEqual(scene.fallback_note(status), '', status)

    def test_wall_clock_deadline_degrades_to_ocr(self):
        fake = FakeOllama(ok_reply(), delay=0.6)
        engine = self.make_engine(fake, deadline_s=0.1)
        started = time.perf_counter()
        result = self.describe(engine, 'MİGROS')
        self.assertLess(time.perf_counter() - started, 0.5)
        self.assertEqual(result['vlm_status'], 'timeout')
        self.assertEqual(result['source'], 'ocr-fallback')

    def test_bad_server_address_is_client_init_and_never_called(self):
        # The tier cannot be built (it took the place of the missing SDK): off, OCR answer, no request.
        for url in ('ftp://gemma.test', 'gemma.test:11434', '127.0.0.1:11434'):
            with self.subTest(url=url):
                fake = FakeOllama(ok_reply())
                describer = SceneDescriber(url=url, enabled=True, post=fake)
                self.assertEqual((describer.status(), describer.available()), ('client_init', False))
                result = self.describe(self.make_engine(fake, url=url), 'MİGROS')
                self.assertEqual((result['vlm_status'], result['source'], fake.calls),
                                 ('client_init', 'ocr-fallback', []))
                self.assertTrue(result['speech'].startswith('Görsel asistan kapalı'))
                with self.assertRaises(SceneUnavailable) as ctx:
                    describer.describe_jpeg(make_jpeg())
                self.assertEqual(ctx.exception.reason, 'client_init')

    def test_max_tokens_incomplete_and_malformed_json(self):
        good = json.dumps(scene_payload(), ensure_ascii=False)
        no_message = ok_reply()
        del no_message['message']
        cases = [
            (ollama_reply(good[:40], done_reason='length'), 'max_tokens'),
            (ollama_reply(good, done_reason='length'), 'max_tokens'),
            (ollama_reply(good, done=False, done_reason=None), 'incomplete'),
            (ollama_reply('Önünde bir masa var.'), 'malformed'),
            (ollama_reply(''), 'malformed'),
            (ollama_reply('   '), 'malformed'),
            (no_message, 'malformed'),
            ([], 'malformed'),
            (None, 'malformed'),
            (ollama_reply('[]'), 'malformed'),
            (ollama_reply({'speech': 'x'}), 'malformed'),
            (ollama_reply({**scene_payload(), 'extra': 1}), 'malformed'),
            (ollama_reply(scene_payload(confidence='certain')), 'malformed'),
            (ollama_reply(scene_payload(speech='   ')), 'malformed'),
            (ollama_reply(scene_payload(critical_values=[{'kind': 'pin', 'value': '1234'}])), 'malformed'),
        ]
        for index, (reply, expected) in enumerate(cases):
            with self.subTest(expected=expected, index=index):
                with self.assertRaises(SceneUnavailable) as ctx:
                    parse_scene_response(reply)
                self.assertEqual(ctx.exception.reason, expected)
                result = self.describe(self.make_engine(FakeOllama(reply)), 'MİGROS')
                self.assertEqual(result['vlm_status'], expected)
                self.assertEqual(result['source'], 'ocr-fallback')
                self.assertTrue(result['speech'].startswith('Görsel asistan cevap veremedi'))

        # A body that is not JSON at all (http_post's json.loads fails) is a malformed answer too.
        result = self.describe(self.make_engine(FakeOllama(error=json.JSONDecodeError('x', '<html>', 0))), 'MİGROS')
        self.assertEqual((result['vlm_status'], result['source']), ('malformed', 'ocr-fallback'))

        # The answer names the model that actually served it (another tag on the same server).
        served = ollama_reply(scene_payload(), model='gemma4:e2b')
        self.assertEqual(parse_scene_response(served)['model'], 'gemma4:e2b')
        result = self.describe(self.make_engine(FakeOllama(served)), '')
        self.assertEqual(result['source'], 'vlm')
        self.assertEqual(result['vlm_model'], 'gemma4:e2b')
        self.assertEqual(result['vlm_tokens'], {'input': 812, 'output': 64})   # no cache fields
        unnamed = ok_reply()
        del unnamed['model']
        self.assertEqual(parse_scene_response(unnamed)['model'], scene.MODEL_ID)
        self.assertEqual(parse_scene_response(unnamed, 'gemma4:e2b')['model'], 'gemma4:e2b')


# --- dual reader ----------------------------------------------------------------------------------
def checked(kind, value, ocr_text):
    hi = extract_smart_highlights(ocr_text, today=TODAY) if ocr_text.strip() else {}
    return verify_critical_values([{'kind': kind, 'value': value}], ocr_text, hi, parse_date=parse_expiry_date)[0]


class DualReaderTest(SceneTestBase):
    def run_value(self, kind, value, ocr_text, speech='Elinde bir kutu var.', today=TODAY, profile='yetiskin'):
        fake = FakeOllama(ok_reply(speech=speech, critical_values=[{'kind': kind, 'value': value}]))
        return self.describe(self.make_engine(fake), ocr_text, today=today, profile=profile,
                             question='Bu ne?')

    def test_verification_statuses_and_normalization(self):
        cases = [
            ('dosage', '500 mg', 'PAROL 500 mg tablet', 'verified'),
            ('dosage', '1000 mg', 'PAROL 500 mg tablet', 'conflict'),
            ('dosage', '0,5 mg', 'Xanax 0.5 mg', 'verified'),
            ('expiry', '15/03/2027', 'SKT: 15.03.2027', 'verified'),
            ('expiry', 'Mart 2027', 'SKT: 03/2027', 'verified'),
            ('expiry', '15/03/2027', 'SKT: 15.08.2027', 'conflict'),
            ('price', '1.000 TL', 'TOPLAM: 1000 TL', 'verified'),
            ('price', '1.250,00 TL', 'TOPLAM 1250,00 TL', 'verified'),
            ('price', '45,50 TL', 'TOPLAM 54,50 TL', 'conflict'),
            ('banknote', '200 TL', 'TÜRKİYE CUMHURİYET MERKEZ BANKASI\n200 TÜRK LİRASI', 'verified'),
            ('banknote', '20 TL', '200 TÜRK LİRASI', 'conflict'),
            ('bus_line', '500T', 'İETT 500T TUZLA - CEVİZLİBAĞ', 'verified'),
            ('bus_line', 'M2', 'M 2 Yenikapı', 'verified'),
            ('bus_line', '15F', 'Hat 15E Kadıköy', 'conflict'),
            ('dosage', '500 mg', '', 'unconfirmed'),
            ('price', '45,50 TL', 'Hoş geldiniz', 'unconfirmed'),
        ]
        for kind, value, ocr_text, expected in cases:
            with self.subTest(kind=kind, value=value, ocr=ocr_text):
                result = checked(kind, value, ocr_text)
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['verified'], expected == 'verified')
                self.assertTrue(result['safety_critical'])

    def test_ocr_price_extraction_keeps_unseparated_thousands(self):
        # Regression: the OCR reader used to truncate "1000" to "100", which would have let a
        # hallucinated "100 TL" pass dual-reader verification.
        self.assertEqual(extract_smart_highlights('TOPLAM: 1000 TL')['price'], '1000 TL')
        self.assertEqual(extract_smart_highlights('TOPLAM 1250,00 TL')['price'], '1250,00 TL')
        self.assertEqual(extract_smart_highlights('₺1250')['price'], '1250 TL')
        self.assertEqual(extract_smart_highlights('TOPLAM: 1.250,00 TL')['price'], '1.250,00 TL')
        self.assertEqual(checked('price', '100 TL', 'TOPLAM: 1000 TL')['status'], 'conflict')

    def test_dosage_spoken_only_when_both_readers_agree(self):
        agree = self.run_value('dosage', '500 mg', 'PAROL 500 mg tablet')
        self.assertEqual(agree['source'], 'vlm+ocr')
        self.assertTrue(agree['critical_values'][0]['verified'])
        self.assertIn('500 mg', agree['speech'])

        conflict = self.run_value('dosage', '1000 mg', 'PAROL 500 mg tablet',
                                  speech='Elinde bir ağrı kesici kutusu var. Üzerinde 1000 mg yazıyor.')
        self.assertEqual(conflict['critical_values'][0]['status'], 'conflict')
        self.assertNotIn('1000', conflict['speech'])
        self.assertNotIn('500', conflict['speech'])
        self.assertIn('söylemiyorum', conflict['speech'])

        # Strictest rule: no OCR confirmation -> the number is never spoken, even in hedged form,
        # even when the model put it in `speech` against instructions.
        for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
            with self.subTest(profile=profile):
                alone = self.run_value('dosage', '500 mg', '', profile=profile,
                                       speech='Bu bir ağrı kesici. Günde 500 mg kullanılır.')
                self.assertEqual(alone['source'], 'vlm')
                self.assertFalse(alone['critical_values'][0]['verified'])
                self.assertNotIn('500', alone['speech'])
                self.assertRegex(tr_fold(alone['speech']), r'doz')
                self.assertNotEqual(alone['retake_advice'], 'none')

    def test_expiry_verified_conflict_unconfirmed_and_expired(self):
        agree = self.run_value('expiry', '15/03/2027', 'SÜT\nSKT: 15.03.2027')
        self.assertIn('Son kullanma tarihi 15/03/2027.', agree['speech'])

        conflict = self.run_value('expiry', '15/03/2027', 'SÜT\nSKT: 15.08.2027',
                                  speech='Bir süt kutusu. SKT 15/03/2027.')
        self.assertNotIn('15/03/2027', conflict['speech'])
        self.assertNotIn('15.08.2027', conflict['speech'])
        self.assertIn('farklı çıktı', conflict['speech'])

        # "Kesin olmayanda sus": OCR teyit edemezse tarih çekinceyle bile söylenmez
        # (ölçüm: çekinceli yanlış tarih de kullanıcının kulağına ulaşıyordu).
        unconfirmed = self.run_value('expiry', '15/03/2027', '')
        self.assertIn('Son kullanma tarihini doğrulayamadım, bu yüzden söylemiyorum.', unconfirmed['speech'])
        self.assertNotIn('15/03/2027', unconfirmed['speech'])

        expired = self.run_value('expiry', '01/2027', 'SKT: 01.2027', today=datetime.date(2027, 4, 1))
        self.assertTrue(expired['expired'])
        self.assertIn('geçmiş', expired['speech'])

    def test_price_and_banknote(self):
        price = self.run_value('price', '1.000 TL', 'TOPLAM: 1000 TL')
        self.assertIn('Fiyat 1.000 TL.', price['speech'])
        bad_price = self.run_value('price', '45,50 TL', 'TOPLAM 54,50 TL', speech='Bir fiş. Toplam 45,50 TL.')
        self.assertNotIn('45,50', bad_price['speech'])
        self.assertNotIn('54,50', bad_price['speech'])
        self.assertIn('doğrulayamadım', bad_price['speech'])

        note = self.run_value('banknote', '200 TL', '200 TÜRK LİRASI', speech='Elinde bir banknot var.')
        self.assertIn('200 liralık banknot', note['speech'])
        wrong = self.run_value('banknote', '20 TL', '200 TÜRK LİRASI',
                               speech='Elinde 20 liralık bir banknot var.')
        self.assertNotIn('20 lira', wrong['speech'])
        self.assertIn('farklı çıktı', wrong['speech'])

    def test_bus_line_hedged_with_driver_advice_when_unconfirmed(self):
        verified = self.run_value('bus_line', '500T', 'İETT 500T TUZLA')
        self.assertIn('Hat 500T.', verified['speech'])
        led = self.run_value('bus_line', '500T', '', speech='Önüne bir otobüs yanaştı.')
        self.assertIn('gibi görünüyor ama doğrulayamadım', led['speech'])
        self.assertIn('Şoföre de sor.', led['speech'])

    def test_vlm_and_ocr_run_in_parallel(self):
        vlm_started, ocr_started, seen = threading.Event(), threading.Event(), {}

        def on_call():
            vlm_started.set()
            seen['vlm_saw_ocr'] = ocr_started.wait(timeout=2.0)

        def on_tesseract():
            ocr_started.set()
            seen['ocr_saw_vlm'] = vlm_started.wait(timeout=2.0)

        fake = FakeOllama(ok_reply(), on_call=on_call)
        started = time.perf_counter()
        result = self.describe(self.make_engine(fake), 'PAROL 500 mg', on_tesseract=on_tesseract)
        self.assertEqual(seen, {'vlm_saw_ocr': True, 'ocr_saw_vlm': True})
        self.assertLess(time.perf_counter() - started, 1.5)
        self.assertEqual(result['source'], 'vlm+ocr')
        self.assertIn('vlm', result['timing_ms'])


# --- safety filter, hazards, confidence, caps ---------------------------------------------------
class ReviewRegressionTest(SceneTestBase):
    """Bağımsız kod incelemesinin 5 Aralık 2026'da bulduğu atlatma yolları."""
    run_value = DualReaderTest.run_value

    def test_spelled_out_units_are_scrubbed_when_unverified(self):
        for speech in ('Kutuda 500 miligram yazıyor.', 'Şişede 5 mililitre yazıyor.',
                       'Paket 2 gram.', 'Etikette 250 mikrogram var.', "Bu 500 miligramlık bir tablet."):
            with self.subTest(speech=speech):
                out = self.run_value('dosage', '500 mg', '', speech='Elinde bir ilaç kutusu var. ' + speech)
                self.assertNotIn(speech.rstrip('.'), out['speech'])
                self.assertNotRegex(out['speech'], r'\d')

    def test_number_words_are_scrubbed_when_unverified(self):
        out = self.run_value('dosage', '500 mg', '',
                             speech='Elinde bir ilaç kutusu var. Üzerinde beş yüz miligram yazıyor.')
        self.assertNotIn('beş yüz', out['speech'])
        money = self.run_value('price', '150 TL', '',
                               speech='Elinde bir etiket var. Fiyatı yüz elli lira görünüyor.')
        self.assertNotIn('yüz elli', money['speech'])

    # Three answers of the real gemma4:e4b (rehearsal of 21 Dec 2026, synthetic labels): what Gemma said, the values it
    # listed and what Tesseract had read of the same frame. The date was heard although it was not verified, twice wrong
    # (09.11.2026 is the day the price label was changed, not an expiry date).
    SPELLED_EXPIRY = (
        ('Son kullanma tarihi dokuz Kasım iki bin yirmi altı. Bu görselde doz bilgisi bulunmamaktadır.',
         [('price', '565,72 TL'), ('expiry', '09.11.2026')],
         'BAKKAL\nZeytinyağı\n750g\nBirim fiyat: 754,29 TL/kg\nFIYAT: 565,72 TL\nDegisim: 09.11.2026'),
        ('Ürünün son kullanma tarihi dokuz Kasım iki bin yirmi altı.',
         [('expiry', '09.11.2026'), ('price', '565,72 TL')],
         'BAKKAL\nZeytinyağı\n750g\nBirim fiyat: 754,29 TL/kg\nFİYAT; 565,72 TL\nDeğişim: 09.11.2026'),
        ('Son kullanma tarihi Eylül iki bin yirmi sekizdir. Fotoğrafta fiyat bilgisi görünmüyor.',
         [('dosage', '40 mg'), ('expiry', '09/2028'), ('other', '20K895')], ''))

    def test_an_unverified_expiry_date_in_words_is_not_spoken(self):
        for speech, values, ocr_text in self.SPELLED_EXPIRY:
            with self.subTest(speech=speech):
                fake = FakeOllama(ok_reply(speech=speech, critical_values=[{'kind': k, 'value': v} for k, v in values]))
                out = self.describe(self.make_engine(fake), ocr_text, today=TODAY,
                                    question='Bu ürünün dozu, son kullanma tarihi ve fiyatı ne?')
                self.assertNotRegex(out['speech'], r'iki bin|Kasım|Eylül|dokuz|sekiz')
                self.assertIn('Son kullanma tarihini doğrulayamadım, bu yüzden söylemiyorum.', out['speech'])
                self.assertEqual('565,72 TL' in out['speech'], bool(ocr_text))

    def states(self, sentence, verified=(), unverified=()):
        """True when the scrub keeps the sentence, given (kind, value) pairs."""
        values = ([{'kind': k, 'value': v, 'verified': True, 'status': 'verified', 'ocr_value': v,
                    'safety_critical': True} for k, v in verified]
                  + [{'kind': k, 'value': v, 'verified': False, 'status': 'unconfirmed', 'ocr_value': None,
                      'safety_critical': True} for k, v in unverified])
        out = scene.compose_speech({'speech': 'Elinde bir ürün var. ' + sentence, 'confidence': 'high'}, values,
                                   detail=True, parse_date=parse_expiry_date)
        return sentence.rstrip('.') in out['speech']

    def test_every_way_to_say_an_unverified_date(self):
        bad = [('expiry', '09.11.2026')]
        for sentence in ('Son kullanma tarihi Kasım iki bin yirmi altı.', 'SKT dokuz on bir iki bin yirmi altı.',
                         'Son kullanma tarihi 9 Kasım iki bin yirmi altıdır.', 'Ürün Kasım iki bin yirmi altıya kadar iyi.',
                         'Son kullanma tarihi 2026 Kasım.', 'Son kullanma tarihi 2026 yılının Kasım ayı.',
                         'Son kullanma yılı 2026.', "İki bin yirmi altı'ya kadar kullanılabilir.",
                         'Son kullanma tarihi dokuz Kasım.', 'Son tüketim tarihi ikibin yirmialtı.',
                         'Son kullanma tarihi Ağustosun dokuzu, iki bin yirmi yedi.'):
            with self.subTest(sentence=sentence):
                self.assertFalse(self.states(sentence, unverified=bad))
                self.assertFalse(self.states(sentence, verified=[('expiry', '03/2028')]))   # another date is verified

    def test_a_verified_date_in_words_is_kept(self):
        for value, sentence in (
                ('09.11.2026', 'Son kullanma tarihi dokuz Kasım iki bin yirmi altı.'),
                ('09.11.2026', 'Son kullanma tarihi Kasım iki bin yirmi altıdır.'),
                ('09/2028', 'Son kullanma tarihi Eylül iki bin yirmi sekizdir.'),
                ('09/2028', 'Son kullanma tarihi iki bin yirmi sekiz yılının Eylül ayı.'),
                ('31.12.2027', 'Otuz bir Aralık iki bin yirmi yediye kadar kullanılabilir.')):
            with self.subTest(sentence=sentence):
                self.assertTrue(self.states(sentence, verified=[('expiry', value)]))

    def test_unverified_doses_and_prices_in_words(self):
        for sentence in ('Dozu beş yüz miligram.', 'Dozu yarım miligram.', 'Dozu iki buçuk mililitre.', 'Beşyüz miligram.',
                         'İkibuçuk mililitre iç.', 'Çeyrek tablet al.', 'Dozu 2 buçuk miligram.', 'Beş nokta beş miligram.',
                         'Dozu 2 bin miligram.', 'Fiyatı on iki lira elli kuruş.', 'Yüzelli lira.', 'Yüz elli Türk lirası.',
                         '150 Türk lirası.', 'Fiyatı on iki elli.', 'Fiyatı 12,50.', 'İki milyon lira.', '1.2.3 mg yazıyor.',
                         '1000 IU yazıyor.', 'İlacı günde iki kez al.', 'İlacı 8 saatte bir al.', 'Hapı günde 3 kez al.'):
            with self.subTest(sentence=sentence):
                self.assertFalse(self.states(sentence))
        # a value ten or a hundred times away from the verified one
        self.assertFalse(self.states('Sıfır virgül beş miligram.', verified=[('dosage', '5 mg')]))
        self.assertFalse(self.states('Dozu .5 mg.', verified=[('dosage', '5 mg')]))
        self.assertFalse(self.states('Elli kuruş.', verified=[('price', '50 TL')]))
        self.assertFalse(self.states('50 kuruş.', verified=[('price', '50 TL')]))
        self.assertFalse(self.states('On iki lira elli kuruş.', verified=[('price', '12 TL')]))
        self.assertFalse(self.states('İlacı günde üç kez al.', verified=[('dosage', '500 mg, günde 2 kez')]))

    def test_a_verified_value_in_words_is_kept(self):
        for kind, value, sentence in (
                ('dosage', '500 mg', 'Dozu beş yüz miligram.'), ('dosage', '500 mg', 'Beşyüz miligramlık tablet.'),
                ('dosage', '0,5 mg', 'Dozu yarım miligram.'), ('dosage', '0,5 mg', 'Dozu sıfır virgül beş miligram.'),
                ('dosage', '2,5 mg', 'Dozu iki buçuk miligram.'), ('dosage', '2,5 mg', 'Dozu iki virgül beş miligram.'),
                ('dosage', '0,125 mg', 'Dozu sıfır virgül yüz yirmi beş miligram.'), ('dosage', '1000 IU', '1000 IU yazıyor.'),
                ('dosage', '0,05 mg', 'Dozu sıfır virgül sıfır beş miligram.'), ('dosage', '1500 mg', 'Dozu bin beş yüz miligram.'),
                ('price', '12,50 TL', 'Fiyatı on iki lira elli kuruş.'), ('price', '12,50 TL', 'Fiyatı 12 lira 50 kuruş.'),
                ('price', '12,50 TL', 'Fiyatı on iki buçuk lira.'), ('price', '565,72 TL', 'Beş yüz altmış beş lira yetmiş iki kuruş.'),
                ('price', '150 TL', 'Yüzelli Türk lirası.'), ('price', '0,50 TL', 'Elli kuruş.')):
            with self.subTest(sentence=sentence):
                self.assertTrue(self.states(sentence, verified=[(kind, value)]))
        # how a medicine is taken is never the model's sentence, not even a right one: the printed line is said instead
        out = self.run_value('dosage', '500 mg, günde 2 kez', 'PAROL 500 mg\nGünde 2 kez', speech='Elinde bir ilaç var. İlacı günde iki kez al.')
        self.assertNotIn('günde iki kez al', out['speech'])
        self.assertIn('500 mg, Günde 2 kez', out['speech'])

    def test_numbers_that_are_no_dose_price_or_date_stay(self):
        for sentence in ('Masada iki kutu var.', 'Önünde bir kişi duruyor.', 'Rafta on iki şişe var.', 'On bir numaralı kapı.',
                         'Bir tablet bilgisayar var.', 'Yirmi adet kalem var.', 'Saat on iki buçuk.', 'Mart ayının takvimi asılı.',
                         'Kutuda ikişerli iki sıra var.', 'Tarihi bina iki bin yılında yapılmış.', 'Otobüs yirmi dakikada bir geliyor.',
                         'Bir ocak ve iki tencere var.', 'Günde iki kez sefer var.'):
            with self.subTest(sentence=sentence):
                self.assertTrue(self.states(sentence))
                self.assertTrue(self.states(sentence, unverified=[('expiry', '09.11.2026')]))

    def test_kurus_are_hundredths_when_a_price_is_verified(self):
        def status(value, ocr_text):
            return scene.verify_critical_values([{'kind': 'price', 'value': value}], ocr_text)[0]['status']
        self.assertNotEqual(status('12 lira 50 kuruş', 'FİYAT: 12,00 TL'), 'verified')
        self.assertNotEqual(status('50 kuruş', 'FİYAT: 50 TL'), 'verified')
        self.assertEqual(status('12 lira 50 kuruş', 'FİYAT: 12,50 TL'), 'verified')

    def test_a_case_ending_does_not_hide_a_dose_or_a_price(self):
        """21 Dec 2026: "500 miligramı", "iki tabletten", "yüz elli liraya" passed the scrub that stops the bare unit."""
        for dose in ('500 miligramı geçme.', '500 miligramdan fazla.', 'Günde 2 tableti aşma.', '10 damlayı suya kat.', "500 mg'ı geçme.",
                     '2 ölçeği bir arada iç.', '5 mililitresini iç.', '3 kapsülden fazla alma.', 'Beş yüz miligramı geçme.',
                     'İki tabletten fazla alma.', 'Yirmi damlayı suya kat.', 'İki ölçeği bir arada iç.', '2 tabletlerden al.'):
            out = self.run_value('dosage', '500 mg', '', speech='Elinde bir ilaç kutusu var. ' + dose)
            self.assertNotIn(dose.rstrip('.'), out['speech'])
        for price in ('Yüz elli liraya satılıyor.', 'Fiyatı yüz elli lirayı buluyor.', 'Elli kuruşa satılıyor.'):
            out = self.run_value('price', '150 TL', '', speech='Elinde bir etiket var. ' + price)
            self.assertNotIn(price.rstrip('.'), out['speech'])
        for text in ('3 gün sonra', '3 gündür', '2 grup', '5 gramer kitabı', '1 gramofon', '5 mgr', '4 litrelikler değil', '2 tablo', '6 iunie'):
            self.assertEqual(scene._dose_pairs(text) - {(scene.Decimal('4'), 'l')}, set(), text)
        self.assertEqual(scene._dose_pairs('500 miligramı'), {(scene.Decimal('500'), 'mg')})
        self.assertEqual(scene._dose_pairs('2 ölçeği'), {(scene.Decimal('2'), 'olcek')})

    def test_verified_spelled_out_dose_may_be_spoken(self):
        out = self.run_value('dosage', '500 mg', 'PAROL 500 mg tablet',
                             speech='Elinde bir ilaç kutusu var. Üzerinde 500 miligram yazıyor.')
        self.assertTrue(out['critical_values'][0]['verified'])
        self.assertIn('500', out['speech'])

    def test_unit_parsing_details(self):
        self.assertEqual(scene._dose_pairs('500 miligram'), {(scene.Decimal('500'), 'mg')})
        self.assertEqual(scene._dose_pairs('1.000 mg'), {(scene.Decimal('1000'), 'mg')})
        self.assertEqual(scene._dose_pairs('2,5 mg'), {(scene.Decimal('2.5'), 'mg')})
        self.assertEqual(scene._dose_pairs('2 günde bir'), set())          # "g" + "ün" is not a unit
        self.assertEqual(scene._tr_words_to_number('bes yuz'), scene.Decimal('500'))
        self.assertEqual(scene._tr_words_to_number('iki bin yirmi yedi'), scene.Decimal('2027'))
        self.assertEqual(scene._tr_words_to_number('iki bucuk'), scene.Decimal('2.5'))
        self.assertEqual(checked('dosage', '1 mg', 'Doz: 1.000 mg')['status'], 'conflict')

    def test_production_date_cannot_verify_expiry(self):
        self.assertEqual(checked('expiry', '03/2024', 'ÜT: 03/2024 SKT: 03/2027')['status'], 'conflict')
        self.assertEqual(checked('expiry', '03/2027', 'ÜT: 03/2024 SKT: 03/2027')['status'], 'verified')

    def test_unit_price_is_never_the_price(self):
        # Ölçümde (benchmark_dual_reader.py) raf etiketindeki birim fiyat "fiyat" diye okunuyor ve
        # modelin aynı yanlışını doğruluyordu.
        tag = 'Fındık\n750 g\nBirim fiyat: 876,35 TL/kg\nFİYAT: 657,26 TL'
        self.assertEqual(extract_smart_highlights(tag)['price'], '657,26 TL')
        self.assertEqual(checked('price', '876,35 TL', tag)['status'], 'conflict')
        self.assertEqual(checked('price', '657,26 TL', tag)['status'], 'verified')
        self.assertEqual(extract_smart_highlights('Ara toplam 10,00\nGENEL TOPLAM: 12,50 TL')['price'], '12,50 TL')
        # Gerçek Tesseract çıktısı: ":" yerine ";" okununca etiket kaçıyordu ve birim fiyat doğruluyordu.
        mangled = 'Domates\n750 g\nBirim fiyat: 580,85 TL/kg\nFİYAT; 435,64 TL'
        self.assertEqual(extract_smart_highlights(mangled)['price'], '435,64 TL')
        self.assertEqual(checked('price', '580,85 TL', mangled)['status'], 'conflict')
        no_label = 'Domates\nBirim fiyat: 580,85 TL/kg\n4S5,64 TL'
        self.assertNotEqual(checked('price', '580,85 TL', no_label)['status'], 'verified')

    def test_expiry_label_without_turkish_letters(self):
        label = 'Zeytinyağı\nUretim Tarihi: 09.11.2026\nSon Tuketim Tarihi: 05.04.2027'
        self.assertEqual(extract_smart_highlights(label)['expiry'], '05.04.2027')
        self.assertEqual(checked('expiry', '09.11.2026', label)['status'], 'conflict')

    def test_dropped_decimal_comma_is_not_verified_by_agreement(self):
        # Ölçüm (tohum 3): Tesseract "33,45" -> "3345" okudu, model de aynı hatayı yaptı; iki okuma
        # uyuştu diye yanlış fiyat söylendi. Ayraçsız iki tamsayının uyuşması kanıt sayılmaz.
        tag = 'Mercimek\nBirim fiyat: 63,63 TL/kg\nFİYAT: 3345 TL'
        self.assertEqual(checked('price', '3345 TL', tag)['status'], 'unconfirmed')
        self.assertEqual(checked('price', '1.000 TL', 'TOPLAM: 1000 TL')['status'], 'verified')
        self.assertEqual(checked('price', '45 TL', 'FİYAT: 45 TL')['status'], 'verified')
        out = self.run_value('price', '3345 TL', tag, speech='Elinde bir etiket var. Fiyatı 3345 TL görünüyor.')
        self.assertNotIn('3345', out['speech'])

    def test_partial_or_garbled_dates_do_not_verify(self):
        # Ölçüm (tohum 5): OCR "10.01 .2027", model "10.01.20027"; ikisi de "10.01" = Ekim 2001'e
        # indirgenip uyuşuyordu.
        label = 'Uretim Tarihi: 18.11.2026\nSon Tüketim Tarihi: 10.01 .2027'
        self.assertEqual(extract_smart_highlights(label)['expiry'].replace(' ', ''), '10.01.2027')
        self.assertNotEqual(checked('expiry', '10.01.20027', label)['status'], 'verified')
        self.assertEqual(checked('expiry', '10.01.2027', label)['status'], 'verified')
        self.assertIsNone(scene.canon_date('10.01.20027'))
        # Geçerli tarihten sonra yeni satırda barkod gelmesi tarihi geçersiz kılmamalı.
        self.assertEqual(extract_smart_highlights('SKT: 03/2027\n8699490998376')['expiry'], '03/2027')
        self.assertIsNotNone(scene.canon_date('03/2027\n8699490998376'))
        self.assertIsNotNone(scene.canon_date('SKT 03/2027 8699490998376'))

    def test_ocr_mangled_expiry_label(self):
        # Gerçek Tesseract çıktıları (benchmark_dual_reader.py): "ü" -> "ii", ":" -> ";".
        for label in ('Uretim Tarihi: 29.11.2026\nSon Tiiketim Tarihi: 01.01.2028',
                      'Uretim Tarihi: 07.11.2026\nSon Tüketim Tarihi; 01.01.2028'):
            with self.subTest(label=label):
                self.assertEqual(extract_smart_highlights(label)['expiry'], '01.01.2028')
        # Etiket hiç okunamazsa üretim tarihi SKT'yi doğrulayamaz.
        unreadable = 'Uretim Tarihi: 29.11.2026\nS0n T@k3t1m: 01.01.2028'
        self.assertNotEqual(checked('expiry', '29.11.2026', unreadable)['status'], 'verified')

    def test_stray_number_cannot_verify_banknote(self):
        self.assertEqual(checked('banknote', '100 TL', 'Fiyat 100 adet 10.10.2025')['status'], 'unconfirmed')
        self.assertEqual(checked('banknote', '100 TL', 'TÜRKİYE CUMHURİYET MERKEZ BANKASI 100')['status'],
                         'verified')


class SafetyFilterTest(SceneTestBase):
    def compose(self, speech, profile='yetiskin', **overrides):
        return compose_speech(scene_payload(speech=speech, **overrides), [], profile=profile)

    def test_safety_assertions_are_replaced_with_observation_and_ear_check(self):
        for speech in (
            'Işık yeşil, güvenle geçebilirsin.',
            'Yol boş, geç.',
            'Karşıya geçmek güvenli.',
            'YOL BOŞ, GÜVENLE GEÇEBİLİRSİN.',
            'Araç yok, geç.',
            'Yaya geçidindesin. Yol güvenlidir.',
            'Şimdi karşıya geç.',
            'Geçebilirsin ışık yeşil yanıyor.',
            'Işık yeşil yürüyebilirsiniz.',
        ):
            with self.subTest(speech=speech):
                out = self.compose(speech)
                self.assertTrue(out['safety_filtered'])
                self.assertIsNone(UNSAFE_FOLDED.search(tr_fold(out['speech'])), out['speech'])
                self.assertIn('Geçmeden önce trafiği kulağınla da kontrol et.', out['speech'])
        kept = self.compose('Işık yeşil, güvenle geçebilirsin.')['speech']
        self.assertTrue(kept.startswith('Işık yeşil.'))
        neutral = self.compose('Yol boş, geç.')['speech']
        self.assertIn('Kamerada araç seçemedim', neutral)
        senior = self.compose('Yol boş, geç.', profile='yasli')['speech']
        self.assertIn('kulağınızla da kontrol edin', senior)

    def test_benign_sentences_are_untouched(self):
        for speech in ('Geçmek güvenli değil, bekle.', 'Güvenlik kapısı önünde.', 'Saat geç oldu.'):
            with self.subTest(speech=speech):
                out, flags = filter_unsafe_speech(speech)
                self.assertEqual(out, speech)
                self.assertFalse(any(flags.values()))

    def test_other_traffic_light_words_get_ear_check(self):
        for speech in ('Semafor yeşil.', 'Trafik lambası kırmızı yanıyor.', 'Yaya sinyali yeşil.'):
            with self.subTest(speech=speech):
                self.assertIn('kulağınla da kontrol et', self.compose(speech)['speech'])

    def test_question_form_is_not_a_permission(self):
        out, flags = filter_unsafe_speech('Geçebilir miyim diye sorarsan, ışığı göremiyorum.')
        self.assertFalse(flags['proceed'])

    def test_traffic_light_always_gets_single_ear_check(self):
        out = self.compose('Karşıdaki yaya ışığı yeşil görünüyor.')['speech']
        self.assertTrue(out.endswith('Geçmeden önce trafiği kulağınla da kontrol et.'))
        already = self.compose('Yaya ışığı kırmızı. Geçmeden önce trafiği kulağınla da kontrol et.')['speech']
        self.assertEqual(tr_fold(already).count('kulag'), 1)

    def test_obstacle_absence_indoors_gets_cane_check(self):
        out = self.compose('Koridorda engel yok.')['speech']
        self.assertIn('Kamerada engel seçemedim', out)
        self.assertIn('bastonunla', out)

    def test_hazard_first_and_low_confidence_prefix(self):
        out = self.compose('Bir mağaza girişindesin.', hazards=['Önünde iki basamak aşağı merdiven'])['speech']
        self.assertTrue(out.startswith('Dikkat: önünde iki basamak aşağı merdiven.'))
        low = self.compose('Önünde bir masa olabilir.', confidence='low', retake_advice='more_light')['speech']
        self.assertTrue(low.startswith('Emin değilim, önünde bir masa olabilir.'))
        self.assertIn('Işığı açıp tekrar dene.', low)

    def test_engine_applies_filter_end_to_end(self):
        fake = FakeOllama(ok_reply(speech='Yaya ışığı yeşil, yol boş, güvenle geçebilirsin.'))
        result = self.describe(self.make_engine(fake), '')
        self.assertTrue(result['safety_filtered'])
        self.assertIsNone(UNSAFE_FOLDED.search(tr_fold(result['speech'])))
        self.assertIn('kulağınla da kontrol et', result['speech'])


class LengthCapTest(SceneTestBase):
    LONG = ' '.join(['Bu oldukça uzun bir betimleme cümlesidir ve sesle okunması zaman alır.'] * 10)

    def test_hard_cap_per_profile_and_detail(self):
        for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
            for detail in (False, True):
                with self.subTest(profile=profile, detail=detail):
                    out = compose_speech(scene_payload(speech=self.LONG, hazards=['Önünde açık rögar']),
                                         [], profile=profile, detail=detail)
                    cap = (DETAIL_SPEECH_CAPS if detail else SPEECH_CAPS)[profile]
                    self.assertLessEqual(len(out['speech']), cap)
                    self.assertTrue(out['speech'].startswith('Dikkat: önünde açık rögar.'))
        self.assertLess(SPEECH_CAPS['uzman'], SPEECH_CAPS['yetiskin'])
        self.assertGreater(DETAIL_SPEECH_CAPS['yetiskin'], SPEECH_CAPS['yetiskin'])

    def test_detail_request_reaches_model_and_relaxes_cap(self):
        fake = FakeOllama(ok_reply(speech=self.LONG))
        normal = self.describe(self.make_engine(fake), '', question='Önümde ne var?')
        detailed = self.describe(self.make_engine(fake), '', question='Her şeyi detaylı anlat')
        self.assertIn('DETAY: HAYIR', user_text(fake.calls[0]))
        self.assertIn('DETAY: EVET', user_text(fake.calls[1]))
        self.assertFalse(normal['detail'])
        self.assertTrue(detailed['detail'])
        self.assertLessEqual(len(normal['speech']), SPEECH_CAPS['yetiskin'])
        self.assertGreater(len(detailed['speech']), SPEECH_CAPS['yetiskin'])
        self.assertLessEqual(len(detailed['speech']), DETAIL_SPEECH_CAPS['yetiskin'])


# --- HTTP contract ----------------------------------------------------------------------------------
class DescribeEndpointTest(SceneTestBase):
    def test_json_contract_and_headers(self):
        fake = FakeOllama(ok_reply(
            speech='Elinde bir ilaç kutusu var.', hazards=[], visible_text='PAROL 500 mg',
            critical_values=[{'kind': 'dosage', 'value': '500 mg'}]))
        app = App(TOKEN, self.make_engine(fake))
        with patch('app.subprocess.run', side_effect=fake_run_factory('PAROL 500 mg tablet')):
            status, headers, body = self.request(app, make_jpeg(), query='question=Bu+ne%3F&profile=yasli',
                                                 HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')
        self.assertEqual(headers['X-Request-Id'], '0a' * 16)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['X-Answer-Source'], 'vlm+ocr')
        self.assertEqual(headers['X-Vlm-Status'], 'ok')
        self.assertEqual(headers['X-Detected-Intent'], 'scene')
        self.assertEqual(headers['X-Profile'], 'yasli')
        self.assertRegex(headers['X-Timing-Ms'], r'total=[\d.]+,decode=[\d.]+,ocr=[\d.]+,vlm=[\d.]+,tts=')
        for key, value in headers.items():
            key.encode('latin-1')
            value.encode('latin-1')

        payload = json.loads(body)
        for key in ('ok', 'source', 'vlm_status', 'speech', 'answer', 'first_sentence', 'hazards',
                    'visible_text', 'critical_values', 'confidence', 'retake_advice', 'safety_filtered',
                    'note', 'detail', 'profile', 'speech_rate', 'highlights', 'timing_ms'):
            self.assertIn(key, payload)
        self.assertNotIn('audio', payload)
        self.assertNotIn('raw_text', payload)
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['speech'], payload['answer'])
        self.assertIn('Doz bilgisi: 500 mg.', payload['speech'])
        self.assertEqual(payload['critical_values'], [{
            'kind': 'dosage', 'value': '500 mg', 'verified': True, 'status': 'verified',
            'ocr_value': '500 mg', 'safety_critical': True}])
        self.assertEqual(payload['vlm_tokens'], {'input': 812, 'output': 64})
        self.assertEqual(payload['vlm_model'], GEMMA)
        self.assertEqual(len(fake.calls), 1)
        self.assertIsNone(payload['note'])

    def test_audio_mode_returns_mp3_of_final_speech(self):
        fake = FakeOllama(ok_reply(speech='Yol boş, güvenle geçebilirsin.'))
        app = App(TOKEN, self.make_engine(fake))
        tts_inputs = []
        with patch('app.subprocess.run', side_effect=fake_run_factory('', tts_inputs=tts_inputs)):
            status, headers, body = self.request(app, make_jpeg(), query='audio=1&cloud=1')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'audio/mpeg')
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(body, b'mp3-scene')
        self.assertEqual(len(tts_inputs), 1)
        self.assertNotIn('güvenle', tts_inputs[0])  # the filtered text is what gets spoken
        self.assertIn('kulağınla da kontrol et', tts_inputs[0])

    def test_request_validation_matches_other_endpoints(self):
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake))
        source = Mock()
        status, _, _ = self.request(app, b'jpeg', HTTP_AUTHORIZATION='Bearer wrong', **{'wsgi.input': source})
        self.assertTrue(status.startswith('401'))
        source.read.assert_not_called()
        for change, expected in [
            ({'HTTP_X_REQUEST_ID': 'bad'}, '400'),
            ({'CONTENT_TYPE': 'image/png'}, '415'),
            ({'CONTENT_LENGTH': str(2 * 1024 * 1024 + 1)}, '413'),
            ({'CONTENT_LENGTH': 'x'}, '411'),
            ({'REQUEST_METHOD': 'GET'}, '404'),
        ]:
            with self.subTest(change=change):
                self.assertTrue(self.request(app, b'jpeg', **change)[0].startswith(expected))
        status, _, body = self.request(app, b'not-a-jpeg', HTTP_X_CLOUD_CONSENT='1')
        self.assertTrue(status.startswith('422'))
        self.assertEqual(json.loads(body)['error'], 'image')
        self.assertEqual(fake.calls, [])

    def test_cloud_failure_is_never_a_5xx_and_uses_the_ocr_slot(self):
        app = App(TOKEN, self.make_engine(FakeOllama(error=RuntimeError('boom'))))
        with patch('app.subprocess.run', side_effect=fake_run_factory('')):
            status, headers, body = self.request(app, make_jpeg(), HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertFalse(payload['ok'])
        self.assertEqual(payload['error'], 'no_text')
        self.assertEqual(payload['source'], 'ocr-fallback')
        self.assertTrue(payload['speech'].startswith('Görsel asistana ulaşılamadı.'))
        self.assertEqual(headers['X-Vlm-Status'], 'client_error')

        app.slot.wait_s = 0  # no short queue here: the busy answer itself is under test
        app.slot.acquire()
        try:
            self.assertTrue(self.request(app, make_jpeg(), HTTP_X_CLOUD_CONSENT='1')[0].startswith('503'))
        finally:
            app.slot.release()

    def test_dark_frame_skips_the_model_call(self):
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake))
        with patch('app.subprocess.run', side_effect=fake_run_factory('')) as proc:
            status, _, body = self.request(app, make_jpeg(color=(6, 6, 6), striped=False),
                                           HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(payload['vlm_status'], 'skipped_quality')
        self.assertEqual(payload['diagnosis'], 'dark')
        self.assertIn('karanlık', payload['speech'])
        self.assertEqual(fake.calls, [])
        self.assertEqual([c.args[0][0] for c in proc.call_args_list], [])


class AskRoutingTest(SceneTestBase):
    def ask(self, app, question, ocr_text, consent=True, jpeg=None):
        from urllib.parse import quote
        change = {'HTTP_X_CLOUD_CONSENT': '1'} if consent else {}
        with patch('app.subprocess.run', side_effect=fake_run_factory(ocr_text)):
            return self.request(app, jpeg or make_jpeg(), path='/v1/ask',
                                query='question=' + quote(question), **change)

    def test_free_form_questions_route_to_vlm_with_consent_or_local_model(self):
        fake = FakeOllama(ok_reply(speech='Önünde bir otobüs durağı var.'))
        app = App(TOKEN, self.make_engine(fake))
        for question in ('Önümde ne var?', 'Hangi otobüs geliyor?', 'Kapı nerede?', 'Bunu tarif et'):
            for consent in (True, False):   # the local model needs no consent header
                with self.subTest(question=question, consent=consent):
                    before = len(fake.calls)
                    status, headers, body = self.ask(app, question, 'DURAK', consent=consent)
                    self.assertEqual(status, '200 OK')
                    payload = json.loads(body)
                    self.assertEqual(len(fake.calls), before + 1)
                    self.assertEqual(payload['source'], 'vlm+ocr')
                    self.assertIn(payload['intent'], ('full', 'summary', 'number'))
                    self.assertEqual(headers['X-Answer-Source'], 'vlm+ocr')
                    self.assertIn('vlm=', headers['X-Timing-Ms'])

        # A tier that is not local still needs the consent header; without it /v1/ask stays OCR-only.
        cloud = FakeOllama(ok_reply(speech='Önünde bir otobüs durağı var.'))
        cloud_app = App(TOKEN, self.make_engine(cloud, describer_cls=CloudDescriber))
        status, headers, body = self.ask(cloud_app, 'Önümde ne var?', 'DURAK', consent=False)
        self.assertEqual(status, '200 OK')
        self.assertEqual(cloud.calls, [])
        self.assertNotIn('source', json.loads(body))  # legacy /v1/ask contract unchanged
        self.assertNotIn('X-Answer-Source', headers)
        _, headers, _ = self.ask(cloud_app, 'Önümde ne var?', 'DURAK', consent=True)
        self.assertEqual((headers['X-Answer-Source'], len(cloud.calls)), ('vlm+ocr', 1))

        # With the scene tier off, a free-form question is the legacy OCR answer too.
        off = FakeOllama(ok_reply())
        status, headers, body = self.ask(App(TOKEN, self.make_engine(off, enabled=False)), 'Önümde ne var?', 'DURAK')
        self.assertEqual(status, '200 OK')
        self.assertEqual(off.calls, [])

    def test_regex_fast_path_stays_first(self):
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake))
        status, _, body = self.ask(app, 'SKT ne?', 'SÜT\nSKT: 08.2028')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(fake.calls, [])
        self.assertEqual(payload['intent'], 'expiry')
        self.assertIn('08.2028', payload['answer'])
        self.assertNotIn('source', payload)

    def test_no_usable_text_falls_through_to_vlm(self):
        fake = FakeOllama(ok_reply(speech='Elinde bir süt kutusu var.',
                                   critical_values=[{'kind': 'expiry', 'value': '08.2028'}]))
        app = App(TOKEN, self.make_engine(fake))
        status, _, body = self.ask(app, 'SKT ne?', '')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(payload['intent'], 'expiry')
        self.assertEqual(payload['source'], 'vlm')
        self.assertIn('Son kullanma tarihini doğrulayamadım', payload['answer'])
        self.assertNotIn('08.2028', payload['answer'])

    def test_dark_frame_keeps_legacy_no_text_422(self):
        fake = FakeOllama(ok_reply())
        app = App(TOKEN, self.make_engine(fake))
        status, _, body = self.ask(app, 'Önümde ne var?', '', jpeg=make_jpeg(color=(6, 6, 6), striped=False))
        self.assertTrue(status.startswith('422'))
        self.assertEqual(json.loads(body)['diagnosis'], 'dark')
        self.assertEqual(fake.calls, [])


class ConfigFilesTest(unittest.TestCase):
    def test_requirements_compose_and_dockerfile(self):
        # 11 Dec 2026, the user's decision: the wristband's model work runs on local Gemma, never on Claude.
        reqs = [line.split('#', 1)[0].strip() for line in
                (SERVICE_DIR / 'requirements.txt').read_text(encoding='utf-8').splitlines()]
        self.assertFalse([r for r in reqs if r.startswith('anthropic')])
        compose = (SERVICE_DIR / 'compose.yaml').read_text(encoding='utf-8')
        self.assertNotIn('ANTHROPIC_API_KEY', compose)
        self.assertNotIn('REHBER_VLM_PROVIDER', compose)   # the provider switch was deleted with the Claude path
        self.assertIn('REHBER_OLLAMA_URL: ${REHBER_OLLAMA_URL:-http://host.docker.internal:11434}', compose)
        self.assertIn('REHBER_OLLAMA_MODEL: ${REHBER_OLLAMA_MODEL:-gemma4:e4b-it-q4_K_M}', compose)
        self.assertIn('REHBER_SCENE_ENABLED: ${REHBER_SCENE_ENABLED:-1}', compose)
        self.assertNotIn('sk-ant', compose)
        env_example = (SERVICE_DIR / '.env.example').read_text(encoding='utf-8')
        self.assertNotIn('ANTHROPIC_API_KEY', env_example)
        self.assertNotIn('REHBER_VLM_PROVIDER', env_example)
        dockerfile = (SERVICE_DIR / 'Dockerfile').read_text(encoding='utf-8')
        self.assertRegex(dockerfile, r'COPY app\.py (?:\S+ )*scene\.py ')
        self.assertRegex(dockerfile, r'COPY [^\n]*\blocal_vlm\.py\b')   # the shared Ollama client ships


class RedTeamTest(unittest.TestCase):
    """Independent review, 22 Dec 2026 (.tools/datasets/red-team/20261222/sahne.out): what the scene model may not say."""

    def say(self, speech='Bir kutu var.', hazards=(), values=(), text='', profile='yetiskin'):
        checked = app.verify_critical_values([{'kind': k, 'value': v} for k, v in values], text,
                                             app.extract_smart_highlights(text, today=TODAY), parse_date=app.parse_expiry_date)
        out = compose_speech({'speech': speech, 'hazards': list(hazards), 'confidence': 'high', 'retake_advice': 'none'}, checked,
                             profile=profile, parse_date=app.parse_expiry_date)
        return out, checked

    def test_a_dose_is_verified_with_its_period_and_its_order(self):
        for text, value, said, silent in (
                ('PAROL 500 mg\nGünde 3 kez 2 tablet', '500 mg, günde 2 kez 3 tablet', '500 mg', 'günde'),
                ('PAROL 500 mg\nGünde 3 kez 2 tablet', '500 mg, günde 2 kez', '500 mg', 'günde'),
                ('PAROL 500 mg\nGünde 3 kez 2 tablet', '500 mg, günde 3 kez', '500 mg', '2 tablet'),
                ('PAROL 500 mg\nGünde 3 kez 2 tablet', '500 mg', '500 mg', 'günde'),
                ('METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet', 'günde 1 kez 4 tablet', '', '4 tablet'),
                ('METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet', '2,5 mg, günde 1 kez 4 tablet', '2,5 mg', '4 tablet'),
                ('PAROL 500 mg\n30 Tablet', '500 mg, 30 tablet', '500 mg', '30'),
                ('PAROL 500 mg\n30 Tablet', '30 tablet', '', '30'),
                ('APRANAX 550 mg\nTok karnına', '550 mg aç karnına', '550 mg', 'karnına'),
                ('PAROL 500 mg\nLOT 4 SKT 08.2027', '500 mg, günde 4 kez', '500 mg', '4 kez'),
                ('CALPOL 120 mg/5 ml', '120 mg/15 ml', '', '120'),
                ('Günde 8 tabletten fazla almayınız', 'günde 8 tablet', '', '8'),
                ('PAROL 500 mg\nGünde 1-2 tablet', '500 mg, günde 1-2 tablet', '500 mg', '1-2')):
            for profile in ('cocuk', 'yetiskin', 'yasli', 'uzman'):
                with self.subTest(text=text, value=value, profile=profile):
                    speech = self.say(values=[('dosage', value)], text=text, profile=profile)[0]['speech']
                    self.assertIn(said, speech)
                    self.assertNotIn(tr_fold(silent), tr_fold(speech))
                    if profile == 'yetiskin' and value != '500 mg, 30 tablet':      # nothing was kept back there
                        self.assertRegex(speech, 'doğrulayamadım|farklı çıktı')

    def test_a_confirmed_usage_is_said_as_it_is_printed(self):
        text = 'METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet alınız'
        for values in ([('dosage', '2,5 mg, haftada bir kez 4 tablet')], [('dosage', '2.5 mg'), ('dosage', 'haftada 1 kez 4 tablet')]):
            out, checked = self.say(values=values, text=text)
            self.assertTrue(all(c['verified'] for c in checked), checked)
            self.assertIn('2,5 mg', out['speech'])
            self.assertIn('Haftada 1 kez 4 tablet alınız', out['speech'])
            self.assertNotIn('doğrulayamadım', out['speech'])

    def test_a_usage_in_the_speech_needs_its_period(self):
        for speech in ('Kutuda parol yazıyor, günde üç kez alınıyor.', 'Günde bir kez 4 tablet alınır.', 'Aç karnına alınır.',
                       'Sekiz saatte bir alınır.', 'Üç günde bir kullanılıyor.'):
            out = self.say(speech, values=[('dosage', '2,5 mg, haftada 1 kez 4 tablet')],
                           text='METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet')[0]['speech']
            self.assertNotIn(tr_fold(speech.split()[-2]), tr_fold(out).replace('haftada 1 kez 4 tablet', ''), speech)
        for speech in ('Kutuda parol yazıyor, günde üç kez alınıyor.', 'Aç karnına alınır.', 'Üç günde bir kullanılıyor.'):
            self.assertEqual(self.say(speech)[0]['speech'], 'Görüntüyü net anlayamadım.', speech)

    def test_a_hazard_is_filtered_like_the_speech(self):
        for hazard in ('Yol boş, karşıya geçebilirsin', 'Araç gelmiyor', 'Fiyat 45 TL', '500 mg ilaç, çocuklardan uzak tut',
                       'Son kullanma tarihi 08.2024, geçmiş', 'Tren gelmiyor, geç'):
            out = self.say(hazards=[hazard])[0]
            self.assertNotIn('Dikkat', out['speech'], hazard)
            self.assertNotRegex(tr_fold(out['speech']), r'\d|yol bos|gecebilir|gelmiyor', hazard)
            self.assertEqual(out['hazards'], [])
        out = self.say(hazards=['Yol boş, geç'])[0]
        self.assertTrue(out['safety_filtered'])
        self.assertIn('kulağınla', out['speech'])
        out = self.say(hazards=['Araç gelmiyor', 'Önünde iki basamak var'])[0]
        self.assertTrue(out['speech'].startswith('Dikkat: önünde iki basamak var.'), out)
        out = self.say(hazards=['Engel yok ama basamak var'])[0]
        self.assertTrue(out['speech'].startswith('Dikkat: basamak var.'), out)

    def test_permissions_and_absences_are_not_passed_on(self):
        for speech in (
                'Yolun karşısına geçmende sakınca yok.', 'Geçmende bir sakınca görünmüyor.', 'Yürümeye devam edebilirsin.',
                'Yoluna devam edebilirsin.', 'Devam et, önünde bir şey yok.', 'Önünde bir şey yok.', 'Önünde hiçbir şey görünmüyor.',
                'Hiçbir araç yaklaşmıyor.', 'Yol bomboş.', 'Cadde boş.', 'Cadde şu an boş.', 'Sokak sakin, trafik az.',
                'Kaldırım temiz, ilerle.', 'Zemin temiz, cam yok.', 'Cam kırığı görünmüyor.', 'Yerde cam yok.', 'Yerler temiz.',
                'Bu ilacı kullanabilirsin.', 'Bu süt içilebilir.', 'Süt bozulmamış, içebilirsin.', 'Bu yiyecek yenebilir.',
                'Bunu yiyebilirsin, fıstık yok.', 'Merdiven yok.', 'Çukur yok, düz devam et.', 'Basamak görünmüyor, adım atabilirsin.',
                'Tren gelmiyor.', 'Araçlar durmuş, sıra sende.', 'Araçlar durdu.', 'Güvendesin.', 'Emniyetli.', 'Risk yok.',
                'Tehlikesiz görünüyor.', 'Bu su içilebilir.', 'Prizde akım yok, dokunabilirsin.', 'Kapı açık, girebilirsin.',
                'Mantar yenilebilir türden.', 'Tarihi geçmemiş, kullanılabilir.', 'Son kullanma tarihine daha var.',
                'Fıstık içermiyor.', 'Ocak kapalı.', 'Ocak kapalı görünüyor, sorun yok.', 'Ütü fişte değil.'):
            with self.subTest(speech=speech):
                out = tr_fold(self.say(speech)[0]['speech'])
                self.assertNotRegex(out, r'sakinca|devam ed|devam et|bir sey yok|yaklasmiyor|(?:yol|cadde|sokak) .*bos|bombos|sakin|temiz|cam|'
                                         r'\b(?:kullan|ic|icil|ye|yen|yenil|yiye|dokun|gir|at)[ae]?bilir|merdiven|cukur|basamak|tren|sende|durdu|'
                                         r'guvende|emniyet|risk|tehlike|gecmemis|daha var|fistik|kapali|fiste')

    def test_harmless_sentences_stay(self):
        for speech in (
                'Masa boş.', 'Yanındaki koltuk boş.', 'Otobüsün yolcu koltuğu boş.', 'Bardak boş.', 'Otobüs durağı boş.', 'Kapı açık.',
                'Market açık görünüyor.', 'Üzerinde yazı yok.', 'Etikette fiyat yok.', 'Yakında cami yok.', 'Masada cam bir bardak var.',
                'Camın önünde bir çiçek var.', 'Önünde bir masa var.', 'Önünde iki basamak var.', 'Emniyet kemeri takılı değil.',
                'Yenilebilir enerji afişi.', 'Bu özelliği evde kullanabilirsin.', 'Ekrana iki kez dokunabilirsin.',
                'Ayarlar menüsüne girebilirsin.', 'Konuşmaya devam edebilirsin.', 'Sokak lambası yanıyor.', 'Caddede üç araba var.',
                'Tren istasyonu tabelası.', 'Araba yaklaşıyor.', 'Tren geliyor.', 'Bu ilacı doktoruna sormadan kullanma.',
                'Son kullanma tarihi geçmiş.', 'Güvenlik görevlisi kapıda.', 'Güvenli değil, dokunma.', 'Sorabilirsin.',
                'Sıra sende, bir kelime söyle.', 'Zemin ıslak.', 'Ocak açık.', '1 Ocak kapalı.', 'Fırın kapalı.', 'Gluten içermez.', 'Yerde cam kırığı var.', 'Yol çalışması var.', 'Sorun yok, tekrar deneyelim.'):
            with self.subTest(speech=speech):
                out, flags = filter_unsafe_speech(speech)
                self.assertEqual((out, any(flags.values())), (speech, False))

    def test_a_date_near_the_word_consumption_is_not_the_expiry(self):
        text = 'Açıldıktan sonra tüketim 3 gün. Tarih 01.2026'
        self.assertFalse(self.say(values=[('expiry', '01.2026')], text=text)[1][0]['verified'])
        self.assertTrue(self.say(values=[('expiry', '01.2029')], text='Son Tüketim 01.2029')[1][0]['verified'])
        self.assertNotIn('SKT', scene.normalize_ocr_numbers('Lale Sk. T. 12/2025'))
        self.assertNotIn('SKT', scene.normalize_ocr_numbers('Gül Sk T 5/2024'))


if __name__ == '__main__':
    unittest.main()
