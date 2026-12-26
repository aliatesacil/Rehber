"""Phone-free SOS (/v1/sos): strict request validation, the phone's EmergencyPlan message text,
webhook/Telegram delivery, Wi-Fi geolocation, dedupe and hourly rate limit, and the WSGI
contract. No network: every HTTP call goes through a fake transport."""
import datetime
import io
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
import sos  # noqa: E402
from app import App, EngineError  # noqa: E402
from sos import (  # noqa: E402
    SosConfig,
    SosGate,
    SosRequestError,
    SosService,
    TransportError,
    UrllibTransport,
    compose_message,
    parse_sos_request,
)

TOKEN = 'd4' * 32
REQUEST_ID = '0c' * 16
NOW = datetime.datetime(2026, 12, 7, 6, 5, tzinfo=datetime.timezone.utc)  # 9:05 in İstanbul
CONTRACT_BODY = {
    'kind': 'sos', 'name': 'Ayşe', 'contacts': ['+905321112233'], 'battery_mv': 3820, 'usb': False,
    'profile': 'yasli', 'loc': {'lat': 41.0123456, 'lon': 28.9765432, 'acc_m': 25, 'age_s': 12},
    'wifi': [{'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': -61}],
}


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


class FakeTransport:
    """Answers by URL prefix; `fail` makes matching URLs raise or return an error status."""
    def __init__(self, responses=None, fail=()):
        self.responses = responses or {}
        self.fail = fail
        self.calls = []
        self._lock = threading.Lock()

    def request(self, method, url, payload=None, headers=None, timeout=6.0):
        with self._lock:
            self.calls.append({'method': method, 'url': url, 'payload': payload, 'headers': headers or {},
                               'timeout': timeout})
        for needle in self.fail:
            if needle in url or (payload and needle == payload.get('to')) or \
                    (payload and needle == payload.get('chat_id')):
                raise TransportError('down')
        for prefix, answer in self.responses.items():
            if url.startswith(prefix):
                return answer
        return 200, {'ok': True}


def body(**overrides):
    data = json.loads(json.dumps(CONTRACT_BODY))
    data.update(overrides)
    return json.dumps(data, ensure_ascii=False).encode('utf-8')


def make_service(transport=None, clock=None, **config):
    config.setdefault('notifiers', ['webhook', 'telegram'])
    config.setdefault('webhook_url', 'https://sms.example.org/send')
    config.setdefault('webhook_token', 'gateway-secret')
    config.setdefault('telegram_token', '123:ABC')
    config.setdefault('telegram_chats', ['-1001234', '987654'])
    config.setdefault('geolocate', '')
    config.setdefault('google_key', '')
    return SosService(config=SosConfig(**config), transport=transport or FakeTransport(),
                      gate=SosGate(clock=clock or FakeClock()), wall_clock=lambda: NOW)


class RequestValidationTest(unittest.TestCase):
    def test_contract_and_firmware_bodies(self):
        request = parse_sos_request(body(extra_field={'ignored': True}))
        self.assertEqual(request['kind'], 'sos')
        self.assertEqual(request['name'], 'Ayşe')
        self.assertEqual(request['contacts'], ['+905321112233'])
        self.assertEqual(request['loc'], {'lat': 41.0123456, 'lon': 28.9765432, 'acc_m': 25, 'age_s': 12})
        self.assertEqual(request['wifi'], [{'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': -61}])
        firmware = (b'{"kind":"fall","name":"","contacts":["+905321112233","+4930123456"],"battery_mv":0,'
                    b'"usb":true,"profile":"yetiskin"}')
        request = parse_sos_request(firmware)
        self.assertEqual((request['kind'], request['name'], request['usb'], request['loc']), ('fall', '', True, None))
        self.assertEqual(parse_sos_request(b'{"kind":"voice"}')['contacts'], [])

    def test_invalid_bodies(self):
        cases = [
            (b'not json', 'json'), (b'[1,2]', 'json'), (b'\xff\xfe', 'json'),
            (body(kind='panic'), 'kind'), (json.dumps({'name': 'x'}).encode(), 'kind'),
        ]
        for raw, reason in cases:
            with self.subTest(reason=reason, raw=raw[:40]):
                with self.assertRaises(SosRequestError) as ctx:
                    parse_sos_request(raw)
                self.assertEqual((ctx.exception.reason, ctx.exception.status), (reason, 400))
        with self.assertRaises(SosRequestError) as ctx:
            parse_sos_request(body(name='x' * 10) + b' ' * 4096)
        self.assertEqual((ctx.exception.reason, ctx.exception.status), ('length', 413))

    def test_bad_optional_fields_never_block_the_alarm(self):
        # The wristband would only retry the same body: a malformed optional field is dropped instead.
        good = '+905321112233'
        req = parse_sos_request(body(contacts=[good, '05321112233', 905321112233, '+0532111', good, '+905321112234',
                                               '+905321112235', '+905321112236']))
        self.assertEqual(req['contacts'], [good, '+905321112234', '+905321112235'])
        self.assertEqual(parse_sos_request(body(contacts='+905321112233'))['contacts'], [])
        self.assertEqual(parse_sos_request(body(name=5))['name'], '')
        self.assertEqual(len(parse_sos_request(body(name='Ş' * 17))['name'].encode('utf-8')), 32)
        for bad in (-1, '3800', True):
            self.assertIsNone(parse_sos_request(body(battery_mv=bad))['battery_mv'])
        self.assertFalse(parse_sos_request(body(usb='yes'))['usb'])
        for loc in ({'lat': 91, 'lon': 0}, {'lat': True, 'lon': 0}, {'lat': 1}, '41,28'):
            self.assertIsNone(parse_sos_request(body(loc=loc))['loc'])
        self.assertEqual(parse_sos_request(body(loc={'lat': 1, 'lon': 2, 'acc_m': -5}))['loc'], {'lat': 1.0, 'lon': 2.0})
        ap = {'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': -50}
        self.assertEqual(len(parse_sos_request(body(wifi=[ap] * 9))['wifi']), 8)
        self.assertEqual(parse_sos_request(body(wifi=[{'bssid': 'aabbccddeeff', 'rssi': -50}, ap,
                                                      {'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': 10}]))['wifi'], [ap])
        self.assertEqual(parse_sos_request(body(wifi=[{'bssid': 'AA:BB:CC:DD:EE:FF', 'rssi': -128}]))['wifi'],
                         [{'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': -128}])   # the firmware's floor
        self.assertEqual(parse_sos_request(body(wifi={'bssid': 'x'}))['wifi'], [])
        self.assertEqual(parse_sos_request(body(profile=7))['kind'], 'sos')


class MessageTest(unittest.TestCase):
    def test_phone_wording_with_name_location_battery_and_time(self):
        text = compose_message(parse_sos_request(body()), now=NOW)
        self.assertEqual(text, (
            "ACİL DURUM (REHBER): Ayşe: Bileklikteki acil yardım düğmesine basıldı. "
            "Lütfen hemen arayın; ulaşamazsanız 112'yi arayın.\n"
            "Konum: https://maps.google.com/?q=41.012346,28.976543 (doğruluk yaklaşık 25 m, az önce)\n"
            "Bileklik pili yarıdan fazla. Saat 9:05."))

    def test_reasons_missing_location_stale_fix_and_usb(self):
        text = compose_message(parse_sos_request(body(kind='fall', name='', loc=None, usb=True)), now=NOW)
        self.assertTrue(text.startswith('ACİL DURUM (REHBER): Bileklik düşme algıladı ve kullanıcı uyarıyı '
                                        'iptal etmedi. Lütfen hemen arayın'))
        self.assertIn('\nKonum alınamadı.\n', text)
        self.assertTrue(text.endswith('Bileklik kablodan çalışıyor. Saat 9:05.'))
        text = compose_message(parse_sos_request(body(kind='voice', loc={'lat': -1.5, 'lon': 2.25, 'age_s': 900},
                                                      battery_mv=3500)), now=NOW)
        self.assertIn('sesli komutla acil yardım istedi', text)
        self.assertIn('?q=-1.500000,2.250000 (15 dk önce, eski olabilir)', text)
        self.assertIn('Bileklik pili az, şarj edilmeli.', text)
        text = compose_message(parse_sos_request(body(battery_mv=None, loc={'lat': 1, 'lon': 2, 'age_s': 7300})),
                               now=NOW)
        self.assertIn('(2 sa önce, eski olabilir)', text)
        self.assertTrue(text.endswith('\nSaat 9:05.'))
        self.assertEqual(sos.istanbul_now(NOW).hour, 9)


class DeliveryTest(unittest.TestCase):
    def test_webhook_and_telegram_all_delivered(self):
        transport = FakeTransport()
        service = make_service(transport)
        request = parse_sos_request(body(contacts=['+905321112233', '+905551112233']))
        result = service.send(request, key='k')
        self.assertEqual((result.status, result.delivered), ('sent', 4))
        self.assertEqual(result.speech, 'Acil yardım isteği gönderildi.')
        hooks = [c for c in transport.calls if c['url'] == 'https://sms.example.org/send']
        self.assertEqual(sorted(c['payload']['to'] for c in hooks), ['+905321112233', '+905551112233'])
        hook = hooks[0]
        self.assertEqual(set(hook['payload']), {'to', 'text', 'kind', 'loc'})
        self.assertEqual(hook['payload']['kind'], 'sos')
        self.assertEqual(hook['payload']['loc'], {'lat': 41.0123456, 'lon': 28.9765432, 'acc_m': 25, 'age_s': 12})
        self.assertTrue(hook['payload']['text'].startswith('ACİL DURUM (REHBER): Ayşe:'))
        self.assertEqual(hook['headers'], {'Authorization': 'Bearer gateway-secret'})
        self.assertEqual(hook['timeout'], 6.0)
        grams = [c for c in transport.calls if 'api.telegram.org' in c['url']]
        self.assertEqual(grams[0]['url'], 'https://api.telegram.org/bot123:ABC/sendMessage')
        self.assertEqual(sorted(c['payload']['chat_id'] for c in grams), ['-1001234', '987654'])
        self.assertIs(grams[0]['payload']['disable_web_page_preview'], True)

    def test_partial_failed_and_error_statuses(self):
        service = make_service(FakeTransport(fail=('+905551112233',)))
        result = service.send(parse_sos_request(body(contacts=['+905321112233', '+905551112233'])), key='k')
        self.assertEqual((result.status, result.delivered), ('partial', 3))
        self.assertIn('bazı kişilere', result.speech)

        service = make_service(FakeTransport(responses={'https://sms.example.org': (500, None),
                                                        'https://api.telegram.org': (200, {'ok': False})}))
        result = service.send(parse_sos_request(body()), key='k')
        self.assertEqual((result.status, result.delivered), ('failed', 0))
        self.assertTrue(result.speech.startswith('Acil yardım isteği gönderilemedi.'))

        insecure = make_service(notifiers=['webhook'], webhook_url='http://sms.example.org/send')
        result = insecure.send(parse_sos_request(body()), key='k')
        self.assertEqual(result.status, 'failed')
        self.assertEqual(insecure.transport.calls, [])
        broken = make_service(notifiers=['telegram'], telegram_token='')
        self.assertEqual(broken.send(parse_sos_request(body()), key='k').status, 'failed')

    def test_not_configured_and_log_only(self):
        result = make_service(notifiers=[]).send(parse_sos_request(body()), key='k')
        self.assertEqual((result.status, result.delivered), ('not_configured', 0))
        self.assertIn('ayarlı değil', result.speech)
        result = make_service(notifiers=['webhook']).send(parse_sos_request(body(contacts=[])), key='k')
        self.assertEqual(result.status, 'not_configured')
        self.assertEqual(result.speech, 'Kayıtlı acil kişi yok; acil istek gönderilemedi.')
        with self.assertLogs('rehber.sos', 'WARNING') as logs:
            result = make_service(notifiers=['log', 'bogus']).send(parse_sos_request(body()), key='k')
        self.assertEqual(result.status, 'not_configured')  # a log line reaches no person
        output = '\n'.join(logs.output)
        self.assertIn('kind=sos contacts=1 location=yes', output)
        for secret in ('+90', '5321112233', '41.01', '28.97', 'Ayşe', 'maps.google'):
            self.assertNotIn(secret, output)

    def test_env_config(self):
        env = {
            'REHBER_SOS_NOTIFIERS': 'webhook, TELEGRAM,log,sms', 'REHBER_SOS_WEBHOOK_URL': 'https://gw.example/sos',
            'REHBER_SOS_WEBHOOK_TOKEN': 't0k', 'REHBER_SOS_TELEGRAM_BOT_TOKEN': '1:x',
            'REHBER_SOS_TELEGRAM_CHAT_IDS': '-100, 42 ,bad id,@grup_adi', 'REHBER_GEOLOCATE': 'Google',
            'REHBER_GOOGLE_GEO_KEY': 'k',
        }
        with patch.dict('os.environ', env):
            config = SosConfig()
        self.assertEqual(config.notifiers, ['webhook', 'telegram', 'log'])
        self.assertEqual(config.telegram_chats, ['-100', '42', '@grup_adi'])
        self.assertEqual((config.webhook_url, config.webhook_token, config.geolocate), ('https://gw.example/sos', 't0k',
                                                                                        'google'))
        with patch.dict('os.environ', {'REHBER_SOS_NOTIFIERS': ''}):
            self.assertEqual(SosConfig().notifiers, [])

    def test_https_only_transport(self):
        with self.assertRaises(TransportError):
            UrllibTransport().request('POST', 'http://example.org/x', {'a': 1})
        with self.assertRaises(TransportError):
            UrllibTransport().request('GET', 'file:///etc/passwd')


class GeolocationTest(unittest.TestCase):
    def test_wifi_location_used_only_when_loc_missing(self):
        transport = FakeTransport(responses={'https://www.googleapis.com/geolocation/v1/geolocate': (
            200, {'location': {'lat': 41.1, 'lng': 29.05}, 'accuracy': 38.4})})
        service = make_service(transport, notifiers=['webhook'], geolocate='google', google_key='gkey/1')
        wifi = [{'bssid': 'aa:bb:cc:dd:ee:ff', 'rssi': -61}, {'bssid': '11:22:33:44:55:66', 'rssi': -70}]
        service.send(parse_sos_request(body(loc=None, wifi=wifi)), key='k')
        geo = transport.calls[0]
        self.assertEqual(geo['url'], 'https://www.googleapis.com/geolocation/v1/geolocate?key=gkey%2F1')
        self.assertEqual(geo['payload'], {'considerIp': False, 'wifiAccessPoints': [
            {'macAddress': 'aa:bb:cc:dd:ee:ff', 'signalStrength': -61},
            {'macAddress': '11:22:33:44:55:66', 'signalStrength': -70}]})
        self.assertEqual(geo['timeout'], 4.0)
        text = transport.calls[1]['payload']['text']
        self.assertIn("Konum: https://maps.google.com/?q=41.100000,29.050000 (doğruluk yaklaşık 38 m, az önce, "
                      "Wi-Fi'den tahmin)", text)
        self.assertEqual(transport.calls[1]['payload']['loc'], {'lat': 41.1, 'lon': 29.05, 'acc_m': 38, 'age_s': 0})

        transport = FakeTransport()
        make_service(transport, notifiers=['webhook'], geolocate='google', google_key='k').send(
            parse_sos_request(body(wifi=wifi)), key='k')
        self.assertFalse(any('googleapis' in c['url'] for c in transport.calls))  # device location wins

        for responses in ({'https://www.googleapis.com': (404, {'error': {}})},
                          {'https://www.googleapis.com': (200, {'location': {'lat': 'x'}})}):
            transport = FakeTransport(responses=responses)
            make_service(transport, notifiers=['webhook'], geolocate='google', google_key='k').send(
                parse_sos_request(body(loc=None, wifi=wifi)), key='k')
            self.assertIn('Konum alınamadı.', transport.calls[-1]['payload']['text'])

        transport = FakeTransport()
        make_service(transport, notifiers=['webhook'], geolocate='', google_key='k').send(
            parse_sos_request(body(loc=None, wifi=wifi)), key='k')
        self.assertEqual(len(transport.calls), 1)  # geolocation off: no Google call


class RateLimitTest(unittest.TestCase):
    def test_same_kind_dedupe_and_hourly_limit(self):
        clock = FakeClock()
        transport = FakeTransport()
        service = make_service(transport, clock=clock, notifiers=['webhook'])
        request = parse_sos_request(body())
        first = service.send(request, key='k')
        self.assertEqual((first.status, first.delivered), ('sent', 1))
        clock.now += 59
        again = service.send(request, key='k')
        self.assertEqual((again.status, again.delivered, again.speech),
                         ('sent', 1, 'Acil yardım isteği az önce gönderildi.'))
        self.assertEqual(len(transport.calls), 1)
        fall = service.send(parse_sos_request(body(kind='fall')), key='k')  # another kind goes out
        self.assertEqual(fall.status, 'sent')
        self.assertEqual(service.send(request, key='other-token').status, 'sent')
        for _ in range(3):
            clock.now += 61
            self.assertEqual(service.send(request, key='k').status, 'sent')
        clock.now += 61
        limited = service.send(request, key='k')  # sixth chord alert within the hour for this token
        self.assertEqual((limited.status, limited.delivered), ('rate_limited', 0))
        self.assertIn('Son bir saatte', limited.speech)
        # a confirmed fall or a spoken emergency is never held back by the hourly cap
        clock.now += 61
        self.assertEqual(service.send(parse_sos_request(body(kind='fall')), key='k').status, 'sent')
        self.assertEqual(service.send(parse_sos_request(body(kind='voice')), key='k').status, 'sent')
        clock.now += 3600
        self.assertEqual(service.send(request, key='k').status, 'sent')

    def test_failed_attempts_do_not_block_retries(self):
        clock = FakeClock()
        transport = FakeTransport(fail=('+905321112233',))
        service = make_service(transport, clock=clock, notifiers=['webhook'])
        request = parse_sos_request(body())
        self.assertEqual(service.send(request, key='k').status, 'failed')
        clock.now += 20
        transport.fail = ()
        self.assertEqual(service.send(request, key='k').status, 'sent')
        self.assertEqual(len(transport.calls), 2)


# --- WSGI -------------------------------------------------------------------------------------
class FakeEngine:
    def __init__(self):
        self.spoken = []
        self.fail = False

    def speak(self, text, speech_rate=165):
        if self.fail:
            raise EngineError()
        self.spoken.append((text, speech_rate))
        return b'mp3:' + text.encode('utf-8')


class SosHttpTest(unittest.TestCase):
    def setUp(self):
        self.engine = FakeEngine()
        self.transport = FakeTransport()
        self.service = make_service(self.transport)
        self.app = App(TOKEN, self.engine, sos_service=self.service)

    def call(self, payload, content_type='application/json', length=None, **env_over):
        env = {
            'PATH_INFO': '/v1/sos', 'REQUEST_METHOD': 'POST', 'HTTP_AUTHORIZATION': 'Bearer ' + TOKEN,
            'HTTP_X_REQUEST_ID': REQUEST_ID, 'CONTENT_TYPE': content_type,
            'CONTENT_LENGTH': str(len(payload) if length is None else length), 'wsgi.input': io.BytesIO(payload),
        }
        env.update(env_over)
        captured = []
        data = b''.join(self.app(env, lambda status, headers: captured.extend([status, dict(headers)])))
        return captured[0], captured[1], data

    def test_audio_reply_with_status_headers(self):
        status, headers, data = self.call(body(), HTTP_X_PROFILE='senior')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'audio/mpeg')
        self.assertEqual(headers['X-Audio-Format'], 'mp3_16000_mono')
        self.assertEqual(headers['X-Request-Id'], REQUEST_ID)
        self.assertEqual((headers['X-Sos-Status'], headers['X-Sos-Delivered']), ('sent', '3'))
        self.assertEqual(data, 'mp3:Acil yardım isteği gönderildi.'.encode('utf-8'))
        self.assertEqual(self.engine.spoken[-1][1], 140)
        status, headers, data = self.call(body(), HTTP_ACCEPT='application/json')
        self.assertEqual(json.loads(data), {'status': 'sent', 'delivered': 3,
                                            'speech': 'Acil yardım isteği az önce gönderildi.'})
        self.assertEqual(headers['X-Sos-Status'], 'sent')

    def test_errors(self):
        cases = [
            ({'HTTP_AUTHORIZATION': 'Bearer nope'}, body(), 'application/json', None, '401 Unauthorized'),
            ({'HTTP_X_REQUEST_ID': 'short'}, body(), 'application/json', None, '400 Bad Request'),
            ({}, body(), 'text/plain', None, '415 Unsupported Media Type'),
            ({}, b'x' * 5000, 'application/json', None, '413 Payload Too Large'),
            ({}, b'', 'application/json', None, '400 Bad Request'),
            ({}, body(), 'application/json', 'abc', '400 Bad Request'),
            ({}, body(), 'application/json', 3000, '400 Bad Request'),
            ({}, body(kind='x'), 'application/json; charset=utf-8', None, '400 Bad Request'),
        ]
        for env_over, payload, ctype, length, expected in cases:
            with self.subTest(expected=expected, ctype=ctype, length=length):
                status, headers, data = self.call(payload, ctype, length, **env_over)
                self.assertEqual(status, expected)
                self.assertNotIn('X-Sos-Status', headers)
        self.assertEqual(self.transport.calls, [])

    def test_tts_failure_still_reports_status(self):
        self.engine.fail = True
        status, headers, data = self.call(body())
        self.assertEqual((status, data, headers['X-Sos-Status']), ('200 OK', b'', 'sent'))

    def test_never_blocked_by_busy_slots(self):
        self.app.slot.acquire()
        self.app._agent_slot.acquire()
        try:
            status, headers, _ = self.call(body())
        finally:
            self.app.slot.release()
            self.app._agent_slot.release()
        self.assertEqual((status, headers['X-Sos-Status']), ('200 OK', 'sent'))


if __name__ == '__main__':
    unittest.main()
