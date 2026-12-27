"""Phone-free SOS (/v1/sos): strict request validation, the phone's EmergencyPlan message text,
webhook/Telegram delivery, Wi-Fi geolocation, dedupe and hourly rate limit, and the WSGI
contract. No network: every HTTP call goes through a fake transport."""
import contextlib
import datetime
import http.client
import io
import json
import secrets
import socket
import sys
import tempfile
import threading
import types
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

SERVICE_DIR = Path(__file__).resolve().parents[2] / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
import sos  # noqa: E402
from app import App, EngineError  # noqa: E402
from sos import (  # noqa: E402
    OutcomeUnknown,
    SosConfig,
    SosGate,
    SosRequestError,
    SosService,
    TransportError,
    UrllibTransport,
    compose_message,
    parse_sos_request,
)
from state_store import StateStore  # noqa: E402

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
    """Answers by URL prefix; `fail` makes matching URLs raise or return an error status; `silent` ones take the message and
    never answer."""
    def __init__(self, responses=None, fail=(), silent=()):
        self.responses = responses or {}
        self.fail = fail
        self.silent = silent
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
        for needle in self.silent:
            if needle in url or (payload and needle in (payload.get('to'), payload.get('chat_id'))):
                raise OutcomeUnknown('no_answer')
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


class ConfiguredTest(unittest.TestCase):
    def test_a_channel_that_cannot_reach_a_person_does_not_count(self):
        for config, ready in (
                ({}, False), ({'notifiers': ['log']}, False), ({'notifiers': ['webhook']}, False),
                ({'notifiers': ['webhook'], 'webhook_url': 'http://sms.example'}, False),
                ({'notifiers': ['webhook'], 'webhook_url': 'https://sms.example'}, True),
                ({'notifiers': ['telegram'], 'telegram_token': 't'}, False),
                ({'notifiers': ['telegram'], 'telegram_chats': ['1']}, False),
                ({'notifiers': ['telegram'], 'telegram_token': 't', 'telegram_chats': ['1']}, True)):
            with self.subTest(config=config), patch.dict('os.environ', clear=True):
                self.assertIs(SosService(config=SosConfig(**config), transport=FakeTransport()).configured(), ready)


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


class EventTest(unittest.TestCase):
    """The wristband goes on once a minute for half an hour (§4.3): an answer lost on the way must not cost the contacts a
    second message, and an alert that reached nobody is tried again."""

    def setUp(self):
        self.clock = FakeClock()
        self.transport = FakeTransport()
        self.service = make_service(self.transport, clock=self.clock, notifiers=['webhook'])

    def send(self, key='k', **fields):
        return self.service.send(parse_sos_request(body(**fields)), key=key)

    def test_only_a_plain_id_is_taken_and_a_bad_one_never_stops_the_alarm(self):
        self.assertEqual(parse_sos_request(body(id='3fa2c1'))['id'], '3fa2c1')
        self.assertIsNone(parse_sos_request(body())['id'])
        for bad in ('', 'x' * 33, 'a b', 'ş', 'a#b', '3fa2c1\n', 7, None, ['3fa2c1'], {'a': 1}, True):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_sos_request(body(id=bad))['id'])
                self.assertEqual(self.send(key=repr(bad), id=bad).status, 'sent')

    def test_a_delivered_event_is_never_sent_twice(self):
        self.assertEqual(self.send(id='3fa2c1').status, 'sent')
        for minutes in (1.1, 5, 14, 16, 39.9):
            self.clock.now = 1000 + 60 * minutes
            again = self.send(id='3fa2c1')
            self.assertEqual((again.status, again.delivered), ('sent', 1), minutes)
        self.assertEqual(len(self.transport.calls), 1)
        self.assertEqual(self.send(id='77aa01').status, 'sent')            # another press is another event
        self.assertEqual(self.send(key='other', id='3fa2c1').status, 'sent')   # and so is the same number of another wristband
        self.assertEqual(len(self.transport.calls), 3)

    def test_an_event_that_reached_nobody_is_tried_again_each_time(self):
        self.transport.fail = ('+905321112233',)
        for _ in range(30):
            self.assertEqual(self.send(id='3fa2c1').status, 'failed')
            self.clock.now += 60
        self.transport.fail = ()
        self.assertEqual(self.send(id='3fa2c1').status, 'sent')
        self.clock.now += 61
        self.assertEqual(self.send(id='3fa2c1').status, 'sent')
        self.assertEqual(len(self.transport.calls), 31)

    def test_a_second_event_merged_into_the_first_stays_merged(self):
        self.send(id='3fa2c1')
        self.clock.now += 30
        self.assertEqual(self.send(id='77aa01').speech, 'Acil yardım isteği az önce gönderildi.')   # the 60 s rule, as today
        self.clock.now += 300                                                                        # its answer was lost
        self.assertEqual(self.send(id='77aa01').status, 'sent')
        self.assertEqual(len(self.transport.calls), 1)

    def test_the_hourly_limit_does_not_hide_a_delivered_event(self):
        for n in range(5):
            self.assertEqual(self.send(id=f'event{n}').status, 'sent')
            self.clock.now += 61
        self.assertEqual(self.send(id='event5').status, 'rate_limited')
        self.assertEqual(self.send(id='event3').status, 'sent')
        self.assertEqual(len(self.transport.calls), 5)

    def test_a_position_found_later_still_goes_out_once(self):
        self.send(id='3fa2c1', loc=None, wifi=[])
        self.clock.now += 120
        found = {'lat': 41.0, 'lon': 29.0, 'acc_m': 9, 'age_s': 1}
        self.send(id='3fa2c1', loc=found, follow=True)
        self.send(id='3fa2c1', loc=found, follow=True)
        self.assertEqual(len(self.transport.calls), 2)
        self.assertIn('41.0', self.transport.calls[1]['payload']['text'])

    def test_it_outlives_a_restart_of_the_server(self):
        with tempfile.TemporaryDirectory() as folder:
            wall = FakeClock(1.8e9)
            for boot, now in enumerate((1000.0, 5.0)):   # the monotonic clock starts anew
                clock = FakeClock(now)
                state = StateStore(Path(folder) / 'rehber.db', wall_clock=wall, mono_clock=clock)
                self.service.gate = SosGate(clock=clock, state=state)
                self.assertEqual(self.send(id='3fa2c1').status, 'sent')
                wall.now += 39 * 60
                state.close()
            self.assertEqual(len(self.transport.calls), 1)
            clock = FakeClock(9.0)
            wall.now -= 39 * 60 + 39 * 60 - 30             # half a minute after the first one: the rule without a number, too
            state = StateStore(Path(folder) / 'rehber.db', wall_clock=wall, mono_clock=clock)
            self.service.gate = SosGate(clock=clock, state=state)
            self.assertEqual(self.send().speech, 'Acil yardım isteği az önce gönderildi.')
            state.close()


    def test_it_is_forgotten_an_hour_after_its_last_repeat_and_at_the_latest_after_six(self):
        self.send(id='3fa2c1')
        self.clock.now += 3601
        self.send(id='3fa2c1')                         # an hour later somebody wants help again
        self.assertEqual(len(self.transport.calls), 2)
        for _ in range(5 * 60 // 50):                  # repeated all the time: one event, also after more than an hour
            self.clock.now += 50 * 60
            self.send(id='3fa2c1')
        self.assertEqual(len(self.transport.calls), 2)
        for _ in range(3):                             # but not for ever
            self.clock.now += 50 * 60
            self.send(id='3fa2c1')
        self.assertEqual(len(self.transport.calls), 3)

    def test_a_merged_event_and_a_repeat_outlive_a_restart_too(self):
        with self.stored() as boot:
            self.send(id='3fa2c1')
            self.clock.now += 30
            self.send(id='77aa01')                     # merged with it by the 60 s rule
            boot(minutes=20)
            self.send(id='77aa01')
            self.assertEqual(len(self.transport.calls), 1)
            boot(minutes=50)                           # 70 minutes after the alert, 50 after the last repeat
            self.send(id='77aa01')
            self.assertEqual(len(self.transport.calls), 1)
            boot(minutes=0)                            # and a repeat is no new alert: the rule without a number has long ended
            self.send()
            self.assertEqual(len(self.transport.calls), 2)
            boot(minutes=0.5)                          # the last of several alerts counts after a restart
            self.assertEqual(self.send().speech, 'Acil yardım isteği az önce gönderildi.')
            self.assertEqual(len(self.transport.calls), 2)

    def test_the_list_of_events_has_an_end(self):
        with self.stored() as boot:
            for n in range(40):
                self.clock.now += 61
                self.send(kind='fall', id=f'e{n}')
            self.assertLessEqual(len(self.service.gate._events['k']), sos.MAX_EVENTS)
            boot(minutes=0)
            self.assertLessEqual(len(self.service.gate._events['k']), sos.MAX_EVENTS)
            self.assertEqual(len(self.transport.calls), 40)
            self.clock.now += 61
            self.send(kind='fall', id='e39')           # the newest are the ones that are kept
            self.assertEqual(len(self.transport.calls), 40)

    @contextlib.contextmanager
    def stored(self):
        """The gate with a state file; the yielded function restarts the server `minutes` later."""
        with tempfile.TemporaryDirectory() as folder:
            wall, states = FakeClock(1.8e9), []

            def boot(minutes):
                passed = self.clock.now - start[0] if start else 0
                wall.now += passed + 60 * minutes
                if states:
                    states[-1].close()
                self.clock = FakeClock(5000.0 - 1000 * len(states))      # the monotonic clock starts anew
                start[:] = [self.clock.now]
                states.append(StateStore(Path(folder) / 'rehber.db', wall_clock=lambda: wall.now + self.clock.now - start[0],
                                         mono_clock=self.clock))
                self.service.gate = SosGate(clock=self.clock, state=states[-1])
            start = []
            boot(0)
            yield boot
            states[-1].close()

    # ---- a position that was found after the alert -------------------------------------------------------------------
    def test_a_repeat_that_brings_the_position_sends_it_after_the_alert(self):
        """The first message arrived, its answer did not; the receiver finds the place and Wi-Fi is back much later."""
        self.send(id='3fa2c1', loc=None, wifi=[])
        place = {'lat': 41.0, 'lon': 29.0, 'acc_m': 9}
        self.clock.now += 20 * 60
        again = self.send(id='3fa2c1', loc={**place, 'age_s': 700})             # no longer fresh, but they have none
        self.assertEqual((again.status, again.delivered), ('sent', 1))
        self.assertEqual(len(self.transport.calls), 2)
        self.assertTrue(self.transport.calls[1]['payload']['text'].startswith('EK BİLGİ (REHBER)'))
        self.assertIn('Konum: https://', self.transport.calls[1]['payload']['text'])
        self.assertNotEqual(self.transport.calls[1]['payload']['id'], self.transport.calls[0]['payload']['id'])   # not a copy of it
        for age in (760, 30, 90):                                                # a better one once more, then no more
            self.clock.now += 60
            self.assertEqual(self.send(id='3fa2c1', loc={**place, 'age_s': age}).status, 'sent')
        self.assertEqual(len(self.transport.calls), 3)
        self.assertEqual(self.send(id='3fa2c1', loc={**place, 'age_s': 1}, follow=True).status, 'sent')
        self.assertEqual(len(self.transport.calls), 3)

    def test_a_position_that_does_not_get_through_changes_nothing_for_the_alert(self):
        self.send(id='3fa2c1', loc=None, wifi=[])
        self.clock.now += 120
        self.transport.fail = ('+905321112233',)
        for _ in range(2):
            again = self.send(id='3fa2c1')
            self.assertEqual((again.status, again.delivered), ('sent', 1))      # the alert has arrived, and the watch must know
        self.transport.fail, self.transport.silent = (), ('+905321112233',)
        for _ in range(3):
            self.clock.now += 60
            self.assertEqual(self.send(id='3fa2c1').status, 'sent')
        self.assertEqual(len(self.transport.calls), 1 + 2 + 1)                   # it may have it: not every minute again
        self.assertEqual(self.send(id='3fa2c1', contacts=[]).status, 'sent')

    def test_the_position_also_goes_to_the_one_who_may_have_the_alert(self):
        people = {'id': '3fa2c1', 'contacts': ['+905321112233', '+905321112234']}
        self.transport.silent = ('+905321112233',)
        self.assertEqual(self.send(**people, loc=None, wifi=[]).status, 'partial')
        self.transport.silent = ()
        self.clock.now += 60
        self.send(**people)
        self.assertEqual([c['payload']['to'][-1] for c in self.transport.calls], ['3', '4', '3', '4'])

    def test_without_a_number_only_a_fresh_position_follows(self):
        self.send(loc=None, wifi=[])
        self.clock.now += 70
        for age in (120, 61):
            self.send(loc={'lat': 41.0, 'lon': 29.0, 'age_s': age}, follow=True)
        self.assertEqual(len(self.transport.calls), 1)
        self.send(loc={'lat': 41.0, 'lon': 29.0, 'age_s': 60}, follow=True)
        self.assertEqual(len(self.transport.calls), 2)

    # ---- a gateway that takes the message and does not answer in time ------------------------------------------------
    def half_an_hour(self, **fields):
        """What the wristband does: four tries, then one a minute. The answers it gets."""
        out = []
        for step in [0] + [20] * 3 + [60] * 29:
            self.clock.now += step
            out.append(self.send(**fields).status)
        return out

    def test_a_silent_gateway_is_not_asked_every_minute(self):
        people = ['+905321112233', '+905321112234', '+905321112235']
        self.transport.silent = ('sms.example.org',)
        self.assertEqual(self.half_an_hour(id='3fa2c1', contacts=people), ['failed'] * 33)     # never "sent": nobody knows
        self.assertLessEqual(len(self.transport.calls), 6 * 3)                                 # the quick tries, then one in 10 minutes
        self.assertGreaterEqual(len(self.transport.calls), 5 * 3)
        self.assertEqual({c['payload']['id'] for c in self.transport.calls}, {'3fa2c1'})       # the gateway can tell them apart
        self.transport.silent = ()
        self.clock.now += 600
        self.assertEqual(self.send(id='3fa2c1', contacts=people).status, 'sent')

    def test_a_gateway_that_is_silent_for_a_moment_costs_seconds_not_minutes(self):
        """It lost the first message. The wristband asks again after 20 s, and that try must reach the people."""
        self.transport.silent = ('sms.example.org',)
        self.assertEqual(self.send(id='3fa2c1').status, 'failed')
        self.transport.silent = ()
        self.clock.now += 20
        self.assertEqual(self.send(id='3fa2c1').status, 'sent')

    def test_a_gateway_time_out_leaves_the_outcome_open(self):
        self.transport.responses = {'https://sms': (504, None)}
        self.assertEqual(self.half_an_hour(id='3fa2c1'), ['failed'] * 33)
        self.assertLessEqual(len(self.transport.calls), 7)

    def test_a_state_file_that_cannot_be_written_does_not_repeat_the_message(self):
        """A full disk: the alert goes out, once, and the wristband hears it."""
        with self.stored():
            store = self.service.gate._state
            store._db.execute('PRAGMA query_only = 1')
            with self.assertLogs('rehber.sos', 'ERROR'):
                self.assertEqual(self.half_an_hour(id='3fa2c1'), ['sent'] * 33)
            self.assertEqual(len(self.transport.calls), 1)
            store._db.execute('PRAGMA query_only = 0')
            self.clock.now += 60
            self.assertEqual(self.send(id='b2').status, 'sent')                  # and it is written again when there is room
            self.assertIn('b2', [row[0] for row in store.load_sos_events()['k']])

    def test_a_clear_failure_is_tried_again_each_time(self):
        for answer in (404, 500, 503):
            self.transport.responses, before = {'https://sms': (answer, None)}, len(self.transport.calls)
            self.assertEqual(self.half_an_hour(id=f'e{answer}'), ['failed'] * 33)
            self.assertEqual(len(self.transport.calls) - before, 33)

    def test_a_channel_that_breaks_is_a_clear_failure(self):
        with patch.object(self.transport, 'request', side_effect=RuntimeError) as request:
            for _ in range(3):
                self.assertEqual(self.send(id='3fa2c1').status, 'failed')
        self.assertEqual(request.call_count, 3)

    def test_without_a_number_a_silent_gateway_is_asked_as_before(self):
        self.transport.silent = ('sms.example.org',)
        self.assertEqual(self.half_an_hour(), ['failed'] * 33)
        self.assertEqual(len(self.transport.calls), 33)
        self.assertNotIn('id', self.transport.calls[0]['payload'])

    def test_each_channel_and_person_is_looked_at_alone(self):
        self.service = make_service(self.transport, clock=self.clock, telegram_chats=['987654'])
        self.transport.silent, self.transport.fail = ('+905321112233',), ('+905321112234', '987654')
        people = {'id': '3fa2c1', 'contacts': ['+905321112233', '+905321112234']}
        for _ in range(3):
            self.assertEqual(self.send(**people).status, 'failed')
            self.clock.now += 60
        asked = [c['payload'].get('to') or c['payload']['chat_id'] for c in self.transport.calls]
        self.assertEqual([asked.count(who) for who in ('+905321112233', '+905321112234', '987654')], [2, 3, 3])
        self.transport.fail = ('+905321112234',)
        result = self.send(**people)                                             # one channel reaches somebody: the event is over
        self.assertEqual((result.status, result.delivered), ('partial', 1))
        before = len(self.transport.calls)
        self.clock.now += 700
        self.assertEqual(self.send(**people).status, 'sent')
        self.assertEqual(len(self.transport.calls), before)

    def test_an_unknown_outcome_outlives_a_restart(self):
        self.transport.silent = ('sms.example.org',)
        with self.stored() as boot:
            self.send(id='3fa2c1')
            boot(minutes=2)
            self.send(id='3fa2c1')
            self.assertEqual(len(self.transport.calls), 2)                       # the first one was a quick try
            boot(minutes=5)
            self.assertEqual(self.send(id='3fa2c1').status, 'failed')
            self.assertEqual(len(self.transport.calls), 2)
            self.assertEqual(self.service.gate._sends.get('k', []), [])          # it does not use up the hourly limit
            boot(minutes=6)
            self.send(id='3fa2c1')
            self.assertEqual(len(self.transport.calls), 3)

    def test_a_server_clock_that_went_back_does_not_silence_a_new_alert(self):
        """Restarted before the network set its clock: what is kept lies in the future, and must not hold anything back."""
        for back in (2, 60, 24 * 60):
            for fields in ({'id': 'b2'}, {}):
                with self.subTest(back=back, **fields), self.stored() as boot:
                    self.assertEqual(self.send(id='a1').status, 'sent')
                    boot(minutes=-back)
                    before = len(self.transport.calls)
                    self.assertEqual(self.send(**fields).status, 'sent')
                    self.assertEqual(len(self.transport.calls), before + 1)

    def test_telegram_without_a_readable_answer_is_unknown_too(self):
        self.service = make_service(self.transport, clock=self.clock, notifiers=['telegram'], telegram_chats=['987654'])
        for status in (200, 504):
            self.transport.responses, before = {'https://api.telegram.org': (status, None)}, len(self.transport.calls)
            for _ in range(3):
                self.assertEqual(self.send(id=f'e{status}').status, 'failed')
                self.clock.now += 60
            self.assertEqual(len(self.transport.calls) - before, 2)


class RealTransportTest(unittest.TestCase):
    """UrllibTransport against a socket on this computer: which failures leave open whether the message was taken?"""

    def ask(self, behave, timeout=0.3):
        class Plain(urllib.request.HTTPSHandler):       # the https path of urllib, without the certificate
            def https_open(self, req):
                return self.do_open(http.client.HTTPConnection, req)
        with socket.create_server(('127.0.0.1', 0)) as listener:
            port, taken, over = listener.getsockname()[1], [], threading.Event()

            def serve():
                with contextlib.suppress(OSError), listener.accept()[0] as peer:
                    data = b''
                    while b'"text"' not in data:
                        data += peer.recv(4096)
                    taken.append(data)
                    behave(peer, over)
            thread = threading.Thread(target=serve)
            if behave is None:
                listener.close()
            else:
                thread.start()
            transport = UrllibTransport()
            transport._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), Plain())
            try:
                return transport.request('POST', f'https://127.0.0.1:{port}/sms', {'text': 'x'}, timeout=timeout)
            finally:
                over.set()
                if behave is not None:
                    thread.join(5)
                    self.assertEqual(len(taken), 1)

    def test_taken_and_no_answer_is_unknown(self):
        for behave in (lambda peer, over: over.wait(5), lambda peer, over: None,
                       lambda peer, over: peer.sendall(b'garbage\r\n\r\n')):
            with self.assertRaises(OutcomeUnknown):
                self.ask(behave)

    def test_no_connection_is_a_clear_failure(self):
        with self.assertRaises(TransportError) as caught:
            self.ask(None)
        self.assertNotIsInstance(caught.exception, OutcomeUnknown)
        with self.assertRaises(TransportError) as caught:
            UrllibTransport().request('POST', 'https://a b/', {'text': 'x'})
        self.assertNotIsInstance(caught.exception, OutcomeUnknown)

    def test_a_status_counts_even_when_the_rest_is_lost(self):
        self.assertEqual(self.ask(lambda peer, over: peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 90\r\n\r\n{'))[0], 200)
        self.assertEqual(self.ask(lambda peer, over: (peer.sendall(b'HTTP/1.1 202 A\r\nContent-Length: 9\r\n\r\n'), over.wait(5)))[0], 202)
        self.assertEqual(self.ask(lambda peer, over: peer.sendall(b'HTTP/1.1 503 No\r\nContent-Length: 0\r\n\r\n')), (503, None))


class StartWarningTest(unittest.TestCase):
    """service.create_app() (Docker, gunicorn): nobody would hear the alarm, and the log says so; run_server.py says it itself."""

    def warned(self, main, **config):
        import service   # noqa: PLC0415
        with patch.dict(sys.modules, {'__main__': main}), self.assertNoLogs('rehber.sos', 'WARNING') if not config.pop('expect') \
                else self.assertLogs('rehber.sos', 'WARNING') as logs:
            service.warn_without_sos(make_service(**config))
        return logs

    def test_the_log_says_once_that_no_channel_is_set_up(self):
        plain, starter = types.ModuleType('__main__'), types.ModuleType('__main__')
        starter.sos_notice = lambda configured, sergi: ''
        logs = self.warned(plain, expect=True, notifiers=['log'])
        self.assertEqual(len(logs.output), 1)
        self.assertIn('REHBER_SOS_NOTIFIERS', logs.output[0])
        self.warned(plain, expect=False)
        self.warned(starter, expect=False, notifiers=[])

    def test_create_app_asks_the_service_it_serves(self):
        import service   # noqa: PLC0415
        application = types.SimpleNamespace(sos=make_service(notifiers=[]), _dispatch=lambda env, start: start('200 OK', [('A', 'b')]))
        with patch.dict('os.environ', {'REHBER_TOKEN': secrets.token_hex(32)}), patch.object(service.app, 'create_app', lambda: application), \
                patch.object(service.second_look, 'install', lambda a: a), patch.object(service.menu, 'install', lambda a: a), \
                patch.object(service.cut_frame, 'install', lambda a: a), patch.object(service.asked, 'install', lambda a: a), \
                patch.object(service.firmware_update, 'install', lambda a: a), patch.object(service.walk_route, 'install', lambda a: a), \
                patch.object(service.token_guard, 'install', lambda a: a), self.assertLogs('rehber.sos', 'WARNING'):
            self.assertIs(service.create_app(), application)
        self.assertEqual(application._dispatch({}, lambda status, headers: (status, headers)),
                         ('200 OK', [('A', 'b'), ('X-Sos-Id', '1')]))      # the wristband repeats for half an hour only then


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
