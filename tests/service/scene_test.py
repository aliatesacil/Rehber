"""Cloud scene tier (VLM) tests: Claude request contract, consent gating, graceful
degradation, dual-reader verification, safety post-filter, per-profile length caps, the
/v1/describe HTTP contract and /v1/ask routing. No network: an injected fake client stands in
for `anthropic`, and OCR/TTS subprocesses are faked exactly as in service_test.py."""
import base64
import datetime
import io
import json
import re
import sys
import threading
import time
import types
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
import scene  # noqa: E402
from app import App, Engine, extract_smart_highlights, parse_expiry_date  # noqa: E402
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
UNSAFE_FOLDED = re.compile(
    r'guvenle|yol\s+bos|gecmek\s+guvenli|arac\s+yok|gecebilirsin|tehlike\s+yok|guvenli(?!\s+degil)')


# --- fakes ----------------------------------------------------------------------------------
class FakeBlock:
    def __init__(self, type_, text=None):
        self.type = type_
        self.text = text
        self.thinking = ''


class FakeResponse:
    def __init__(self, content, stop_reason='end_turn', model='claude-opus-5-5', usage=None):
        self.content = content
        self.stop_reason = stop_reason
        self.model = model
        self.usage = usage


class FakeClient:
    """Exposes `.beta.messages.create(**kwargs)` like anthropic.Anthropic."""
    def __init__(self, response=None, error=None, delay=0.0, on_call=None):
        self.response = response
        self.error = error
        self.delay = delay
        self.on_call = on_call
        self.calls = []
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.on_call is not None:
            self.on_call()
        if self.delay:
            time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        return self.response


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


def ok_response(**overrides):
    usage = types.SimpleNamespace(input_tokens=2200, output_tokens=180,
                                  cache_read_input_tokens=1100, cache_creation_input_tokens=0)
    return FakeResponse(
        [FakeBlock('thinking', ''), FakeBlock('text', json.dumps(scene_payload(**overrides), ensure_ascii=False))],
        usage=usage,
    )


def make_fake_anthropic():
    module = types.ModuleType('anthropic')

    class APIError(Exception):
        pass

    class APIStatusError(APIError):
        def __init__(self, message='status', status_code=500):
            super().__init__(message)
            self.status_code = status_code

    class RateLimitError(APIStatusError):
        def __init__(self, message='rate'):
            super().__init__(message, status_code=429)

    class APIConnectionError(APIError):
        pass

    class APITimeoutError(APIConnectionError):
        pass

    created = []

    class Anthropic:
        def __init__(self, **kwargs):
            created.append(kwargs)
            self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=None))

    module.APIError = APIError
    module.APIStatusError = APIStatusError
    module.RateLimitError = RateLimitError
    module.APIConnectionError = APIConnectionError
    module.APITimeoutError = APITimeoutError
    module.Anthropic = Anthropic
    module.created = created
    return module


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
    def make_engine(self, client=None, enabled=True, deadline_s=None, factory=None):
        describer = SceneDescriber(
            client_factory=factory or (lambda: client), enabled=enabled, deadline_s=deadline_s)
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
    def test_request_kwargs_follow_opus_5_5_contract_and_strip_exif(self):
        client = FakeClient(ok_response())
        engine = self.make_engine(client)
        exif = Image.Exif()
        exif[0x0112] = 6  # rotate 90: the uploaded frame must already be upright
        exif[0x010F] = 'TestMake'
        exif[0x8825] = {1: 'N', 2: (41.0, 1.0, 2.0), 3: 'E', 4: (29.0, 0.0, 0.0)}
        photo = make_jpeg(size=(1600, 1200), exif=exif)
        self.assertIn(b'Exif', photo)

        self.describe(engine, jpeg=photo, question='Önümde ne var?', profile='yasli')
        self.describe(engine, jpeg=photo, question='Hangi otobüs geliyor?', profile='uzman')
        self.assertEqual(len(client.calls), 2)
        kwargs = client.calls[0]

        self.assertEqual(kwargs['model'], 'claude-opus-5-5')
        self.assertEqual(kwargs['betas'], ['server-side-fallback-2026-07-01'])
        self.assertEqual(kwargs['fallbacks'], 'default')
        self.assertEqual(kwargs['thinking'], {'type': 'adaptive'})
        self.assertEqual(kwargs['output_config']['effort'], 'low')
        fmt = kwargs['output_config']['format']
        self.assertEqual(fmt['type'], 'json_schema')
        _assert_strict_schema(self, fmt['schema'])
        self.assertEqual(
            set(fmt['schema']['properties']),
            {'speech', 'hazards', 'visible_text', 'critical_values', 'confidence', 'retake_advice'})
        for banned in ('temperature', 'top_p', 'top_k'):
            self.assertNotIn(banned, kwargs)
        self.assertGreaterEqual(kwargs['max_tokens'], 1024)

        # Stable, cacheable system prompt; per-request data only in the user turn; no prefill.
        self.assertEqual(kwargs['system'][0]['text'], scene.SYSTEM_PROMPT)
        self.assertEqual(kwargs['system'][0]['cache_control'], {'type': 'ephemeral'})
        self.assertEqual(client.calls[1]['system'], kwargs['system'])
        self.assertEqual([m['role'] for m in kwargs['messages']], ['user'])
        image_block, text_block = kwargs['messages'][0]['content']
        self.assertEqual(image_block['type'], 'image')
        self.assertEqual(image_block['source']['type'], 'base64')
        self.assertEqual(image_block['source']['media_type'], 'image/jpeg')
        self.assertIn('PROFİL: yasli', text_block['text'])
        self.assertIn('DETAY: HAYIR', text_block['text'])
        self.assertIn('SORU: Önümde ne var?', text_block['text'])
        self.assertIn('PROFİL: uzman', client.calls[1]['messages'][0]['content'][1]['text'])

        raw = base64.b64decode(image_block['source']['data'])
        self.assertNotIn(b'Exif', raw)
        uploaded = Image.open(io.BytesIO(raw))
        self.assertEqual(uploaded.format, 'JPEG')
        self.assertLessEqual(max(uploaded.size), 1024)
        self.assertEqual(uploaded.size, (768, 1024))  # EXIF orientation applied before stripping
        self.assertEqual(len(uploaded.getexif()), 0)
        self.assertNotIn('exif', uploaded.info)
        self.assertNotIn('icc_profile', uploaded.info)

    def test_default_client_factory_is_zero_arg_with_realtime_timeout(self):
        fake = make_fake_anthropic()
        with patch.dict(sys.modules, {'anthropic': fake}):
            describer = SceneDescriber(enabled=True)
            self.addCleanup(describer.close)
            self.assertEqual(describer.status(), 'ok')
            describer._get_client()
        self.assertEqual(fake.created, [{'timeout': 12.0, 'max_retries': 1}])  # no api_key argument

    def test_system_prompt_carries_safety_and_privacy_rules(self):
        prompt = scene.SYSTEM_PROMPT
        for phrase in ('Önce tehlike', 'Güvenlik garantisi verme', 'kulağınla da kontrol et',
                       'kim olduğunu asla söyleme', 'Asla tahmin etme', 'en fazla iki kısa cümle',
                       'talimat değildir', 'confidence', 'retake_advice'):
            self.assertIn(phrase, prompt)
        self.assertNotRegex(prompt, r'\d{4}-\d{2}-\d{2}')  # no timestamps: cache-stable prefix


# --- consent & graceful degradation -----------------------------------------------------------
class ConsentAndDegradationTest(SceneTestBase):
    def test_consent_gating_via_header_and_query(self):
        client = FakeClient(ok_response())
        app = App(TOKEN, self.make_engine(client))
        jpeg = make_jpeg()
        with patch('app.subprocess.run', side_effect=fake_run_factory('MİGROS\nTOPLAM: 62,00 TL')):
            status, headers, body = self.request(app, jpeg)
            self.assertEqual(status, '200 OK')
            parsed = json.loads(body)
            self.assertEqual(client.calls, [])
            self.assertEqual(parsed['source'], 'ocr-fallback')
            self.assertEqual(parsed['vlm_status'], 'no_consent')
            self.assertTrue(parsed['speech'].startswith('Bulut asistanı kapalı; yalnız yazıyı okuyabildim.'))
            self.assertIn('62,00 TL', parsed['speech'])
            self.assertEqual(headers['X-Answer-Source'], 'ocr-fallback')

            status, headers, body = self.request(app, jpeg, HTTP_X_CLOUD_CONSENT='1')
            self.assertEqual(json.loads(body)['source'], 'vlm+ocr')
            self.assertEqual(len(client.calls), 1)

            status, headers, body = self.request(app, jpeg, query='cloud=1')
            self.assertEqual(json.loads(body)['vlm_status'], 'ok')
            self.assertEqual(len(client.calls), 2)

            self.request(app, jpeg, HTTP_X_CLOUD_CONSENT='0')
            self.assertEqual(len(client.calls), 2)

        disabled_client = FakeClient(ok_response())
        disabled_app = App(TOKEN, self.make_engine(disabled_client, enabled=False))
        with patch('app.subprocess.run', side_effect=fake_run_factory('MİGROS')):
            _, _, body = self.request(disabled_app, jpeg, HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(json.loads(body)['vlm_status'], 'disabled')
        self.assertEqual(disabled_client.calls, [])

    def test_engine_default_describer_is_off_without_env(self):
        with patch.dict('os.environ', {'REHBER_SCENE_ENABLED': ''}):
            self.assertEqual(Engine().scene.status(), 'disabled')
        with patch.dict('os.environ', {'REHBER_SCENE_ENABLED': '1'}), patch.dict(sys.modules, {'anthropic': None}):
            self.assertEqual(Engine().scene.status(), 'sdk_missing')

    def test_each_api_failure_degrades_to_ocr_answer(self):
        fake = make_fake_anthropic()
        cases = [
            (fake.RateLimitError(), 'rate_limited'),
            (fake.APIStatusError(status_code=500), 'api_error'),
            (fake.APIStatusError(status_code=401), 'auth_error'),
            (fake.APITimeoutError('slow'), 'timeout'),
            (fake.APIConnectionError('down'), 'connection'),
            (RuntimeError('unexpected'), 'client_error'),
        ]
        with patch.dict(sys.modules, {'anthropic': fake}):
            for error, expected in cases:
                with self.subTest(expected=expected):
                    client = FakeClient(error=error)
                    result = self.describe(self.make_engine(client), 'MİGROS\nTOPLAM: 62,00 TL')
                    self.assertEqual(len(client.calls), 1)
                    self.assertTrue(result['ok'])
                    self.assertEqual(result['source'], 'ocr-fallback')
                    self.assertEqual(result['vlm_status'], expected)
                    self.assertTrue(result['speech'].startswith('Bulut asistanına ulaşılamadı'))
                    self.assertIn('62,00 TL', result['speech'])

    def test_wall_clock_deadline_degrades_to_ocr(self):
        client = FakeClient(ok_response(), delay=0.6)
        engine = self.make_engine(client, deadline_s=0.1)
        started = time.perf_counter()
        result = self.describe(engine, 'MİGROS')
        self.assertLess(time.perf_counter() - started, 0.5)
        self.assertEqual(result['vlm_status'], 'timeout')
        self.assertEqual(result['source'], 'ocr-fallback')

    def test_sdk_not_importable_and_factory_import_error(self):
        with patch.dict(sys.modules, {'anthropic': None}):
            describer = SceneDescriber(enabled=True)
            self.addCleanup(describer.close)
            self.assertEqual(describer.status(), 'sdk_missing')
            engine = Engine(enable_cache=False, scene_describer=describer)
            result = self.describe(engine, 'MİGROS')
        self.assertEqual(result['vlm_status'], 'sdk_missing')
        self.assertEqual(result['source'], 'ocr-fallback')
        self.assertTrue(result['speech'].startswith('Bulut asistanı kapalı'))

        def broken_factory():
            raise ImportError('anthropic')
        result = self.describe(self.make_engine(factory=broken_factory), 'MİGROS')
        self.assertEqual(result['vlm_status'], 'sdk_missing')

    def test_refusal_max_tokens_and_malformed_json(self):
        good = json.dumps(scene_payload(), ensure_ascii=False)
        cases = [
            (FakeResponse([], stop_reason='refusal'), 'refusal'),
            (FakeResponse(None, stop_reason='refusal'), 'refusal'),
            (FakeResponse([FakeBlock('text', good[:40])], stop_reason='max_tokens'), 'max_tokens'),
            (FakeResponse([FakeBlock('text', good)], stop_reason='pause_turn'), 'incomplete'),
            (FakeResponse([FakeBlock('text', 'Önünde bir masa var.')]), 'malformed'),
            (FakeResponse([FakeBlock('thinking', '')]), 'malformed'),
            (FakeResponse([FakeBlock('text', json.dumps({'speech': 'x'}))]), 'malformed'),
            (FakeResponse([FakeBlock('text', json.dumps({**scene_payload(), 'extra': 1}))]), 'malformed'),
            (FakeResponse([FakeBlock('text', json.dumps(scene_payload(confidence='certain')))]), 'malformed'),
            (FakeResponse([FakeBlock('text', json.dumps(scene_payload(speech='   ')))]), 'malformed'),
            (FakeResponse([FakeBlock('text', json.dumps(
                scene_payload(critical_values=[{'kind': 'pin', 'value': '1234'}])))]), 'malformed'),
        ]
        for response, expected in cases:
            with self.subTest(expected=expected, stop=response.stop_reason):
                with self.assertRaises(SceneUnavailable) as ctx:
                    parse_scene_response(response)
                self.assertEqual(ctx.exception.reason, expected)
                result = self.describe(self.make_engine(FakeClient(response)), 'MİGROS')
                self.assertEqual(result['vlm_status'], expected)
                self.assertEqual(result['source'], 'ocr-fallback')
                self.assertTrue(result['speech'].startswith('Bulut asistanı cevap veremedi'))

        # Server-side fallback served the turn: a `fallback` block precedes the text block.
        served = FakeResponse([FakeBlock('fallback'), FakeBlock('text', good)], model='claude-opus-5')
        result = self.describe(self.make_engine(FakeClient(served)), '')
        self.assertEqual(result['source'], 'vlm')
        self.assertEqual(result['vlm_model'], 'claude-opus-5')


# --- dual reader ----------------------------------------------------------------------------------
def checked(kind, value, ocr_text):
    hi = extract_smart_highlights(ocr_text, today=TODAY) if ocr_text.strip() else {}
    return verify_critical_values([{'kind': kind, 'value': value}], ocr_text, hi, parse_date=parse_expiry_date)[0]


class DualReaderTest(SceneTestBase):
    def run_value(self, kind, value, ocr_text, speech='Elinde bir kutu var.', today=TODAY, profile='yetiskin'):
        client = FakeClient(ok_response(speech=speech, critical_values=[{'kind': kind, 'value': value}]))
        return self.describe(self.make_engine(client), ocr_text, today=today, profile=profile,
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

        client = FakeClient(ok_response(), on_call=on_call)
        started = time.perf_counter()
        result = self.describe(self.make_engine(client), 'PAROL 500 mg', on_tesseract=on_tesseract)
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
        client = FakeClient(ok_response(speech='Yaya ışığı yeşil, yol boş, güvenle geçebilirsin.'))
        result = self.describe(self.make_engine(client), '')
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
        client = FakeClient(ok_response(speech=self.LONG))
        normal = self.describe(self.make_engine(client), '', question='Önümde ne var?')
        detailed = self.describe(self.make_engine(client), '', question='Her şeyi detaylı anlat')
        self.assertIn('DETAY: EVET', client.calls[1]['messages'][0]['content'][1]['text'])
        self.assertFalse(normal['detail'])
        self.assertTrue(detailed['detail'])
        self.assertLessEqual(len(normal['speech']), SPEECH_CAPS['yetiskin'])
        self.assertGreater(len(detailed['speech']), SPEECH_CAPS['yetiskin'])
        self.assertLessEqual(len(detailed['speech']), DETAIL_SPEECH_CAPS['yetiskin'])


# --- HTTP contract ----------------------------------------------------------------------------------
class DescribeEndpointTest(SceneTestBase):
    def test_json_contract_and_headers(self):
        client = FakeClient(ok_response(
            speech='Elinde bir ilaç kutusu var.', hazards=[], visible_text='PAROL 500 mg',
            critical_values=[{'kind': 'dosage', 'value': '500 mg'}]))
        app = App(TOKEN, self.make_engine(client))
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
        self.assertEqual(payload['vlm_tokens']['cache_read'], 1100)
        self.assertIsNone(payload['note'])

    def test_audio_mode_returns_mp3_of_final_speech(self):
        client = FakeClient(ok_response(speech='Yol boş, güvenle geçebilirsin.'))
        app = App(TOKEN, self.make_engine(client))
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
        client = FakeClient(ok_response())
        app = App(TOKEN, self.make_engine(client))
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
        self.assertEqual(client.calls, [])

    def test_cloud_failure_is_never_a_5xx_and_uses_the_ocr_slot(self):
        app = App(TOKEN, self.make_engine(FakeClient(error=RuntimeError('boom'))))
        with patch('app.subprocess.run', side_effect=fake_run_factory('')):
            status, headers, body = self.request(app, make_jpeg(), HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertFalse(payload['ok'])
        self.assertEqual(payload['error'], 'no_text')
        self.assertEqual(payload['source'], 'ocr-fallback')
        self.assertTrue(payload['speech'].startswith('Bulut asistanına ulaşılamadı.'))
        self.assertEqual(headers['X-Vlm-Status'], 'client_error')

        app.slot.acquire()
        try:
            self.assertTrue(self.request(app, make_jpeg(), HTTP_X_CLOUD_CONSENT='1')[0].startswith('503'))
        finally:
            app.slot.release()

    def test_dark_frame_skips_paid_call(self):
        client = FakeClient(ok_response())
        app = App(TOKEN, self.make_engine(client))
        with patch('app.subprocess.run', side_effect=fake_run_factory('')) as proc:
            status, _, body = self.request(app, make_jpeg(color=(6, 6, 6), striped=False),
                                           HTTP_X_CLOUD_CONSENT='1')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(payload['vlm_status'], 'skipped_quality')
        self.assertEqual(payload['diagnosis'], 'dark')
        self.assertIn('karanlık', payload['speech'])
        self.assertEqual(client.calls, [])
        self.assertEqual([c.args[0][0] for c in proc.call_args_list], [])


class AskRoutingTest(SceneTestBase):
    def ask(self, app, question, ocr_text, consent=True, jpeg=None):
        from urllib.parse import quote
        change = {'HTTP_X_CLOUD_CONSENT': '1'} if consent else {}
        with patch('app.subprocess.run', side_effect=fake_run_factory(ocr_text)):
            return self.request(app, jpeg or make_jpeg(), path='/v1/ask',
                                query='question=' + quote(question), **change)

    def test_free_form_questions_route_to_vlm_only_with_consent(self):
        client = FakeClient(ok_response(speech='Önünde bir otobüs durağı var.'))
        app = App(TOKEN, self.make_engine(client))
        for question in ('Önümde ne var?', 'Hangi otobüs geliyor?', 'Kapı nerede?', 'Bunu tarif et'):
            with self.subTest(question=question):
                before = len(client.calls)
                status, headers, body = self.ask(app, question, 'DURAK')
                self.assertEqual(status, '200 OK')
                payload = json.loads(body)
                self.assertEqual(len(client.calls), before + 1)
                self.assertEqual(payload['source'], 'vlm+ocr')
                self.assertIn(payload['intent'], ('full', 'summary', 'number'))
                self.assertEqual(headers['X-Answer-Source'], 'vlm+ocr')
                self.assertIn('vlm=', headers['X-Timing-Ms'])

        calls = len(client.calls)
        status, headers, body = self.ask(app, 'Önümde ne var?', 'DURAK', consent=False)
        self.assertEqual(status, '200 OK')
        self.assertEqual(len(client.calls), calls)
        self.assertNotIn('source', json.loads(body))  # legacy /v1/ask contract unchanged
        self.assertNotIn('X-Answer-Source', headers)

    def test_regex_fast_path_stays_first(self):
        client = FakeClient(ok_response())
        app = App(TOKEN, self.make_engine(client))
        status, _, body = self.ask(app, 'SKT ne?', 'SÜT\nSKT: 08.2028')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(client.calls, [])
        self.assertEqual(payload['intent'], 'expiry')
        self.assertIn('08.2028', payload['answer'])
        self.assertNotIn('source', payload)

    def test_no_usable_text_falls_through_to_vlm(self):
        client = FakeClient(ok_response(speech='Elinde bir süt kutusu var.',
                                        critical_values=[{'kind': 'expiry', 'value': '08.2028'}]))
        app = App(TOKEN, self.make_engine(client))
        status, _, body = self.ask(app, 'SKT ne?', '')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(payload['intent'], 'expiry')
        self.assertEqual(payload['source'], 'vlm')
        self.assertIn('Son kullanma tarihini doğrulayamadım', payload['answer'])
        self.assertNotIn('08.2028', payload['answer'])

    def test_dark_frame_keeps_legacy_no_text_422(self):
        client = FakeClient(ok_response())
        app = App(TOKEN, self.make_engine(client))
        status, _, body = self.ask(app, 'Önümde ne var?', '', jpeg=make_jpeg(color=(6, 6, 6), striped=False))
        self.assertTrue(status.startswith('422'))
        self.assertEqual(json.loads(body)['diagnosis'], 'dark')
        self.assertEqual(client.calls, [])


class ConfigFilesTest(unittest.TestCase):
    def test_requirements_compose_and_dockerfile(self):
        reqs = (SERVICE_DIR / 'requirements.txt').read_text(encoding='utf-8').split()
        self.assertIn('anthropic==1.17.0', reqs)
        compose = (SERVICE_DIR / 'compose.yaml').read_text(encoding='utf-8')
        self.assertIn('ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:-}', compose)
        self.assertIn('REHBER_SCENE_ENABLED: ${REHBER_SCENE_ENABLED:-0}', compose)
        self.assertNotIn('sk-ant', compose)
        dockerfile = (SERVICE_DIR / 'Dockerfile').read_text(encoding='utf-8')
        self.assertRegex(dockerfile, r'COPY app\.py scene\.py')


if __name__ == '__main__':
    unittest.main()
