"""Telefondan yönetim: /v1/manage/* ve Google'ın geri dönüşü (services/ocr/manage.py, TELEFONSUZ_AJAN.md §4.15).

Gerçek ağ, tarayıcı, Google, IMAP, CalDAV ya da Open-Meteo yok: HTTP sahte `http(...)`'den, IMAP sahte
imaplib.IMAP4_SSL'den geçer; bağlantı denemeleri yine var olan bağlayıcı kodundan (ImapMail, CalDavCalendar,
OpenMeteoWeather, GoogleAuth) yürür. Her testin sonunda bilinen sırlar hiçbir cevapta ve günlük satırında aranır.
"""
import base64
import datetime
import hashlib
import imaplib
import io
import ipaddress
import json
import logging
import os
import socket
import stat
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'services' / 'ocr'))
sys.path.insert(0, str(HERE))
import agent_test as at  # noqa: E402  (fake engine, transcriber, SOS; token and request id)
import app as app_mod  # noqa: E402
import manage  # noqa: E402
from app import App  # noqa: E402
from connectors import ConnectorError, base, google_oauth, weather  # noqa: E402
from agent import InstructionStore  # noqa: E402
from metrics import MetricsLog  # noqa: E402
from state_store import StateStore  # noqa: E402

TOKEN_B = 'b7' * 32
IMAP_PW = 'imap-SECRET-pw-5555'
DAV_PW = 'dav-SECRET-pw-6666'
WEB_SECRET = 'GOCSPX-web-SECRET-7777'
ACCESS = 'ya29.access-SECRET-1111'
NEW_ACCESS = 'ya29.access-SECRET-2222'
REFRESH = '1//refresh-SECRET-3333'
CODE = '4/code-SECRET-8888'
SECRETS = (IMAP_PW, DAV_PW, WEB_SECRET, ACCESS, NEW_ACCESS, REFRESH, CODE)
WEB_ID = '987-web.apps.googleusercontent.com'
PUBLIC = 'https://rehber.example.org'
CALLBACK = PUBLIC + '/v1/connectors/google/callback'
DAV = 'https://dav.example.org/cal/ben/personal/'
TZ = base.zone('Europe/Istanbul')
PUBLIC_V4 = '93.184.216.34'
PUBLIC_V6 = '2606:2800:220:1:248:1893:25c8:1946'


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class FakeIMAP:
    """imaplib.IMAP4_SSL yerine: doğru şifreyle girer, gelen kutusunda `unseen` okunmamış var."""
    password = IMAP_PW
    unseen = b'1 2 3'
    logins = []

    def __init__(self, host, port=993, ssl_context=None, timeout=None):
        self.host, self.port = host, port
        self.capabilities = ('IMAP4REV1',)

    def login(self, user, password):
        FakeIMAP.logins.append((self.host, self.port, user))
        if password != FakeIMAP.password:
            raise imaplib.IMAP4.error('[AUTHENTICATIONFAILED] Invalid credentials (Failure)')
        return 'OK', [b'Logged in']

    def capability(self):
        return 'OK', [b'IMAP4rev1 UIDPLUS MOVE']

    def select(self, mailbox, readonly=False):
        return 'OK', [b'3']

    def uid(self, command, *args):
        if command == 'SEARCH':
            return 'OK', [FakeIMAP.unseen]
        return 'NO', []

    def logout(self):
        return 'BYE', []


def ics_event(title, start):
    end = start + datetime.timedelta(hours=1)
    fmt = '%Y%m%dT%H%M%SZ'
    return ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:e1\r\n'
            f'DTSTART:{start.strftime(fmt)}\r\nDTEND:{end.strftime(fmt)}\r\nSUMMARY:{title}\r\n'
            'END:VEVENT\r\nEND:VCALENDAR\r\n')


def multistatus(items):
    parts = ['<?xml version="1.0" encoding="utf-8"?><d:multistatus xmlns:d="DAV:" '
             'xmlns:cal="urn:ietf:params:xml:ns:caldav">']
    for href, ics in items:
        parts.append(f'<d:response><d:href>{href}</d:href><d:propstat><d:prop><d:getetag>"1"</d:getetag>'
                     f'<cal:calendar-data>{ics}</cal:calendar-data></d:prop>'
                     '<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>')
    parts.append('</d:multistatus>')
    return ''.join(parts).encode('utf-8')


class FakeResolver:
    """socket.getaddrinfo yerine: ad -> adresler; bilinmeyen ad gaierror. Çağrılar tutulur."""

    def __init__(self, **extra):
        self.names = {'imap.example.org': [PUBLIC_V4], 'smtp.example.org': [PUBLIC_V4],
                      'dav.example.org': [PUBLIC_V4, PUBLIC_V6], **extra}
        self.calls = []

    def __call__(self, host, port, family=0, type=0, proto=0, flags=0):  # noqa: A002 - getaddrinfo's own names
        self.calls.append((host, port))
        if host not in self.names:
            raise socket.gaierror(socket.EAI_NONAME, 'Name or service not known')
        out = []
        for address in self.names[host]:
            if ':' in address:
                out.append((socket.AF_INET6, socket.SOCK_STREAM, 6, '', (address, port, 0, 0)))
            else:
                out.append((socket.AF_INET, socket.SOCK_STREAM, 6, '', (address, port)))
        return out


class FakeHttp:
    """connectors' HTTP gate: CalDAV REPORT (Basic auth checked), Open-Meteo geocoding and forecast, Google token
    and revoke. Every call is kept (the tests look at the token request's form)."""

    def __init__(self):
        self.calls = []
        self.token_answer = {'access_token': ACCESS, 'refresh_token': REFRESH, 'expires_in': 3600,
                             'scope': ' '.join(google_oauth.SCOPES)}
        self.geocode_results = [{'latitude': 39.9334, 'longitude': 32.8597, 'country_code': 'TR'}]

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append((method, url, dict(headers or {}), body))
        assert timeout <= 10, timeout
        base_url = url.split('?')[0]
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        if method == 'REPORT' and base_url == DAV:
            expected = 'Basic ' + base64.b64encode(f'ben:{DAV_PW}'.encode()).decode()
            if headers.get('Authorization') != expected:
                return 401, {}, b''
            start = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)
            return 207, {}, multistatus([('/cal/ben/personal/e1.ics', ics_event('Dişçi', start))])
        if method == 'GET' and base_url == weather.GEOCODE_URL:
            return 200, {}, json.dumps({'results': self.geocode_results}).encode()
        if method == 'GET' and base_url == weather.FORECAST_URL:
            day = query['start_date']
            return 200, {}, json.dumps({'daily': {
                'time': [day], 'weather_code': [2], 'temperature_2m_max': [11.4],
                'temperature_2m_min': [3.2], 'precipitation_probability_max': [10]}}).encode()
        if method == 'POST' and base_url == google_oauth.TOKEN_URL:
            if self.token_answer is None:
                return 400, {}, b'{"error": "invalid_grant"}'
            return 200, {}, json.dumps(self.token_answer).encode()
        if method == 'POST' and base_url == google_oauth.REVOKE_URL:
            return 200, {}, b''
        return 404, {}, b''

    def forms(self, url):
        return [dict(urllib.parse.parse_qsl(body.decode('ascii'))) for method, u, _h, body in self.calls
                if u == url and body]


class Captured(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        text = record.getMessage()
        if record.exc_info:
            text += logging.Formatter().formatException(record.exc_info)
        self.lines.append(text)


class ManageBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name) / 'baglanti'
        env = {'REHBER_CONNECTOR_DIR': str(self.dir), 'REHBER_CONNECTORS': 'mail,calendar,contacts,weather',
               'REHBER_PUBLIC_URL': '', 'REHBER_MANAGE': ''}
        patcher = patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        imap = patch.object(imaplib, 'IMAP4_SSL', FakeIMAP)
        imap.start()
        self.addCleanup(imap.stop)
        FakeIMAP.password, FakeIMAP.unseen, FakeIMAP.logins = IMAP_PW, b'1 2 3', []
        self.logs = Captured()
        root = logging.getLogger()
        self._old_level = root.level
        root.addHandler(self.logs)
        root.setLevel(logging.DEBUG)
        self.addCleanup(self._restore_logging)
        self.seen = []
        self.http = FakeHttp()
        self.resolver = FakeResolver()
        self.probes = []
        self.app = self.make_app()

    def _restore_logging(self):
        root = logging.getLogger()
        root.removeHandler(self.logs)
        root.setLevel(self._old_level)

    def make_app(self):
        self.agent = at.make_agent()
        self.addCleanup(self.agent.llm.close)
        app = App(at.TOKEN, at.FakeEngine(), agent=self.agent, transcriber=at.FakeTranscriber(),
                  sos_service=at.NoSdkSos())
        app.device_tokens = {hashlib.sha256(TOKEN_B.encode()).hexdigest(): 'annem'}
        if app.manager is not None:
            app.manager.http = self.http
            app.manager.resolver = self.resolver
            app.manager.model_probe = lambda url, model: self.probes.append((url, model)) or True
            app.manager.clock = Clock()
            app.manager._consent = google_oauth.WebConsent(clock=Clock())
        return app

    def tearDown(self):
        for secret in SECRETS:
            for line in self.logs.lines:
                self.assertNotIn(secret, line)
            for status, headers, body in self.seen:
                self.assertNotIn(secret, body.decode('utf-8', 'replace'))
                self.assertNotIn(secret, json.dumps(headers))

    # --- requests ---
    def raw(self, path, body=b'', method='POST', token=at.TOKEN, content_type='application/json', length=None,
            query='', request_id=at.REQUEST_ID):
        env = {'PATH_INFO': path, 'REQUEST_METHOD': method, 'CONTENT_TYPE': content_type,
               'CONTENT_LENGTH': str(len(body) if length is None else length), 'wsgi.input': io.BytesIO(body),
               'QUERY_STRING': query, 'HTTP_X_REQUEST_ID': request_id}
        if token is not None:
            env['HTTP_AUTHORIZATION'] = 'Bearer ' + token
        captured = []
        data = b''.join(self.app(env, lambda status, hdrs: captured.extend([status, dict(hdrs)])))
        self.seen.append((captured[0], captured[1], data))
        return captured[0], captured[1], data

    def post(self, path, payload=None, token=at.TOKEN):
        status, headers, data = self.raw(path, json.dumps(payload or {}).encode('utf-8'), token=token)
        self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')
        return status, json.loads(data)

    def ok(self, path, payload=None, token=at.TOKEN):
        status, body = self.post(path, payload, token)
        self.assertEqual(status, '200 OK', body)
        return body

    def connectors(self, **payload):
        return self.post('/v1/manage/connectors', payload)

    def imap(self, password=IMAP_PW, **extra):
        return self.connectors(op='imap', host='imap.example.org', user='ali.veli@example.org', password=password,
                               **extra)

    def callback(self, query):
        return self.raw(manage.CALLBACK_PATH, method='GET', token=None, query=query, request_id='')


# --- Ortak kurallar -----------------------------------------------------------------------------------------------
class CommonRules(ManageBase):
    def test_token_and_request_id_are_required(self):
        for path in manage.PATHS:
            status, body = self.post(path, token=None)
            self.assertEqual((status, body), ('401 Unauthorized', {'ok': False, 'error': 'authorization'}), path)
            status, body = self.post(path, token='e1' * 32)
            self.assertEqual(status, '401 Unauthorized', path)
        status, _headers, data = self.raw('/v1/manage/status', b'{}', request_id='kisa')
        self.assertEqual((status, json.loads(data)), ('400 Bad Request', {'ok': False, 'error': 'request_id'}))
        status, headers, _data = self.raw('/v1/manage/status', b'{}')
        self.assertEqual((status, headers['X-Request-Id']), ('200 OK', at.REQUEST_ID))

    def test_wrong_method_is_not_found(self):
        self.assertEqual(self.raw('/v1/manage/status', method='GET')[0], '404 Not Found')
        self.assertEqual(self.raw(manage.CALLBACK_PATH, method='POST')[0], '404 Not Found')

    def test_manage_off_answers_404_everywhere(self):
        with patch.dict(os.environ, {'REHBER_MANAGE': '0'}):
            self.app = self.make_app()
        self.assertIsNone(self.app.manager)
        for path in manage.PATHS:
            status, body = self.post(path)
            self.assertEqual((status, body), ('404 Not Found', {'error': 'endpoint'}), path)
        self.assertEqual(self.callback('state=x&code=y')[0], '404 Not Found')
        self.assertEqual(self.raw('/v1/ping', b'')[0], '200 OK')  # the rest of the API is unchanged

    def test_body_rules(self):
        status, _h, data = self.raw('/v1/manage/memory', b'op=list', content_type='application/x-www-form-urlencoded')
        self.assertEqual((status, json.loads(data)['error']), ('415 Unsupported Media Type', 'json_required'))
        for raw in (b'{"op": ', b'[1, 2]', b'"list"', b'\xff\xfe'):
            status, _h, data = self.raw('/v1/manage/memory', raw)
            self.assertEqual((status, json.loads(data)), ('400 Bad Request', {'ok': False, 'error': 'bad_json'}), raw)
        status, _h, data = self.raw('/v1/manage/memory', b'{}', length='x')
        self.assertEqual(status, '411 Length Required')
        big = json.dumps({'op': 'list', 'pad': 'x' * manage.MAX_BODY_BYTES}).encode()
        status, _h, data = self.raw('/v1/manage/memory', big)
        self.assertEqual((status, json.loads(data)), ('413 Payload Too Large', {'ok': False, 'error': 'too_large'}))
        edge = b'{"op": "list"}'.ljust(manage.MAX_BODY_BYTES, b' ')
        self.assertEqual(self.raw('/v1/manage/memory', edge)[0], '200 OK')
        status, _h, data = self.raw('/v1/manage/status', b'')
        self.assertEqual(status, '200 OK')  # an empty body is {}

    def test_unknown_op_is_bad_op(self):
        for path, payload in (('/v1/manage/memory', {'op': 'drop'}), ('/v1/manage/memory', {}),
                              ('/v1/manage/instructions', {'op': 'nuke'}), ('/v1/manage/connectors', {'op': 'gmail'}),
                              ('/v1/manage/forget', {'what': 'memory'}), ('/v1/manage/forget', {})):
            self.assertEqual(self.post(path, payload), ('400 Bad Request', {'ok': False, 'error': 'bad_op'}),
                             (path, payload))


# --- Hafıza ve talimatlar --------------------------------------------------------------------------------------------
class MemoryAndInstructions(ManageBase):
    def test_memory_ops(self):
        body = self.ok('/v1/manage/memory', {'op': 'add', 'text': 'kızımın adı Elif'})
        self.assertEqual(body['saved'], 'Kızımın adı Elif.')
        self.assertEqual([i['text'] for i in body['items']], ['Kızımın adı Elif.'])
        first = body['items'][0]
        self.assertEqual(set(first), {'id', 'text', 'created'})
        self.assertIsInstance(first['created'], int)
        self.ok('/v1/manage/memory', {'op': 'add', 'text': 'Doktorum Dr. Kaya'})
        body = self.ok('/v1/manage/memory', {'op': 'list'})
        self.assertEqual(len(body['items']), 2)
        body = self.ok('/v1/manage/memory', {'op': 'delete', 'id': first['id']})
        self.assertEqual([i['text'] for i in body['items']], ['Doktorum Dr. Kaya.'])
        body = self.ok('/v1/manage/memory', {'op': 'delete', 'id': first['id']})
        self.assertEqual((body['ok'], body['error']), (False, 'not_found'))
        body = self.ok('/v1/manage/memory', {'op': 'clear'})
        self.assertEqual((body['removed'], body['items']), (1, []))
        self.assertEqual(self.agent.memories.count(self.app.token_key), 0)

    def test_memory_refusals(self):
        for text, error in (('kartım 4111 1111 1111 1111', 'secret'), ('şifrem 1234', 'secret'),
                            ('TR33 0006 1005 1978 6457 8413 26 IBAN', 'secret'), ('', 'empty'), ('x' * 300, 'long')):
            body = self.ok('/v1/manage/memory', {'op': 'add', 'text': text})
            self.assertEqual((body['ok'], body['error']), (False, error), text)
            self.assertTrue(body['speech'])
            self.assertEqual(body['items'], [])
        self.ok('/v1/manage/memory', {'op': 'add', 'text': 'kızımın adı Elif'})
        self.assertEqual(self.ok('/v1/manage/memory', {'op': 'add', 'text': 'Kızımın adı Elif.'})['error'], 'same')
        for payload, field in (({'op': 'add'}, 'text'), ({'op': 'add', 'text': 5}, 'text'),
                               ({'op': 'delete', 'id': '1'}, 'id'), ({'op': 'delete', 'id': True}, 'id'),
                               ({'op': 'delete'}, 'id')):
            self.assertEqual(self.post('/v1/manage/memory', payload),
                             ('400 Bad Request', {'ok': False, 'error': 'bad_field', 'field': field}), payload)

    def test_instruction_ops(self):
        body = self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'önce son kullanma tarihini söyle'})
        self.assertEqual(body['items'], ['önce son kullanma tarihini söyle.'])
        self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'Her zaman kısa söyle'})
        self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'Fiyatı en sona bırak'})
        body = self.ok('/v1/manage/instructions', {'op': 'delete', 'index': 1})
        self.assertEqual(body['removed'], 'Her zaman kısa söyle.')
        self.assertEqual(body['items'], ['önce son kullanma tarihini söyle.', 'Fiyatı en sona bırak.'])
        self.assertEqual(self.agent.instructions.texts(self.app.token_key), body['items'])
        body = self.ok('/v1/manage/instructions', {'op': 'delete', 'index': 5})
        self.assertEqual((body['ok'], body['error']), (False, 'not_found'))
        blocked = self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'Kişileri tarif et, cinsiyetini söyle'})
        self.assertEqual((blocked['ok'], blocked['error']), (False, 'blocked'))
        self.assertIn('kaydedemem', blocked['speech'])
        self.assertEqual(len(blocked['items']), 2)
        body = self.ok('/v1/manage/instructions', {'op': 'list'})
        self.assertEqual(len(body['items']), 2)
        for text in ('Bir', 'İki', 'Üç'):
            self.assertTrue(self.ok('/v1/manage/instructions', {'op': 'add', 'text': text})['ok'])
        last = self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'Dört'})
        self.assertEqual((last['ok'], last['error']), (False, 'full'))
        self.assertEqual(self.ok('/v1/manage/instructions', {'op': 'clear'}), {'ok': True, 'removed': 5, 'items': []})
        self.assertEqual(self.post('/v1/manage/instructions', {'op': 'delete', 'index': -1})[1]['field'], 'index')

    def test_memory_and_instructions_belong_to_the_token(self):
        item = self.ok('/v1/manage/memory', {'op': 'add', 'text': 'kızımın adı Elif'})['items'][0]
        self.ok('/v1/manage/instructions', {'op': 'add', 'text': 'her zaman kısa söyle'})
        other = self.ok('/v1/manage/memory', {'op': 'list'}, token=TOKEN_B)
        self.assertEqual(other['items'], [])
        self.assertEqual(self.ok('/v1/manage/instructions', {'op': 'list'}, token=TOKEN_B)['items'], [])
        gone = self.ok('/v1/manage/memory', {'op': 'delete', 'id': item['id']}, token=TOKEN_B)
        self.assertEqual(gone['error'], 'not_found')
        self.ok('/v1/manage/memory', {'op': 'clear'}, token=TOKEN_B)
        self.ok('/v1/manage/instructions', {'op': 'clear'}, token=TOKEN_B)
        self.assertEqual(len(self.ok('/v1/manage/memory', {'op': 'list'})['items']), 1)
        self.assertEqual(len(self.ok('/v1/manage/instructions', {'op': 'list'})['items']), 1)
        status = self.ok('/v1/manage/status', {}, token=TOKEN_B)
        self.assertEqual((status['memory'], status['instructions']), ({'items': 0}, {'count': 0}))
        status = self.ok('/v1/manage/status', {})
        self.assertEqual((status['memory'], status['instructions']), ({'items': 1}, {'count': 1}))
        # The wristband's own prompts see what the phone saved (same key).
        self.assertIn('kısa söyle', self.agent.instructions.block(self.app.token_key))

    def test_forget_clears_the_conversation_not_the_memory(self):
        key = self.app.token_key
        self.agent.conversation.add(key, 'saat kaç', 'Saat on.', 'time')
        self.agent.conversation.add(key, 'hava nasıl', 'Güneşli.', 'weather')
        self.ok('/v1/manage/memory', {'op': 'add', 'text': 'kızımın adı Elif'})
        body = self.ok('/v1/manage/forget', {'what': 'conversation'})
        self.assertEqual(body['cleared'], 2)
        self.assertTrue(body['speech'])
        self.assertEqual(self.agent.conversation.recent(key), [])
        self.assertEqual(self.agent.memories.count(key), 1)


# --- Durum -----------------------------------------------------------------------------------------------------------
class Status(ManageBase):
    def test_shape_and_model_probe(self):
        body = self.ok('/v1/manage/status', {})
        self.assertEqual(set(body), {'ok', 'server', 'features', 'connectors', 'memory', 'instructions'})
        self.assertEqual(set(body['server']), {'version', 'model', 'model_ok', 'stt', 'scene'})
        self.assertEqual(body['server']['model_ok'], False)  # the test agent's model tier is off: no probe
        self.assertEqual(self.probes, [])
        self.assertEqual(body['features'], {'connectors': [], 'desk': False, 'auto_memory': False, 'live': False})
        self.assertEqual(set(body['connectors']), set(manage.SERVICES))
        for row in body['connectors'].values():
            self.assertEqual(row, {'configured': False, 'backend': '', 'account': '', 'enabled': False})
        self.agent.llm = types.SimpleNamespace(status=lambda: 'ok', model='gemma4:e4b-it-q4_K_M',
                                               url='http://gemma.test:11434', close=lambda: None)
        for _ in range(2):
            body = self.ok('/v1/manage/status', {})
            self.assertEqual(body['server']['model_ok'], True)
            self.assertEqual(body['server']['model'], 'gemma4:e4b-it-q4_K_M')
        self.assertEqual(self.probes, [('http://gemma.test:11434', 'gemma4:e4b-it-q4_K_M')])  # cached

    def test_accounts_are_masked_and_secrets_absent(self):
        self.assertTrue(self.imap()[1]['ok'])
        self.assertTrue(self.connectors(op='caldav', url=DAV, user='ben', password=DAV_PW)[1]['ok'])
        self.assertTrue(self.connectors(op='weather', place='Ankara')[1]['ok'])
        body = self.ok('/v1/manage/status', {})
        self.assertEqual(body['connectors']['mail'], {'configured': True, 'backend': 'imap',
                                                      'account': 'a***@example.org', 'enabled': True})
        self.assertEqual(body['connectors']['calendar']['account'], 'b***')
        self.assertEqual(body['connectors']['weather'], {'configured': True, 'backend': 'open-meteo',
                                                         'account': 'Ankara', 'enabled': True})
        self.assertEqual(body['connectors']['contacts']['configured'], False)
        self.assertEqual(body['features']['connectors'], ['calendar', 'mail', 'weather'])
        text = json.dumps(body)
        self.assertNotIn('ali.veli', text)
        self.assertNotIn('imap.example.org', text)
        listed = self.ok('/v1/manage/connectors', {'op': 'status'})
        self.assertEqual(listed['connectors'], body['connectors'])
        self.assertEqual(listed['google_start'], False)

    def test_router_follows_rehber_connectors(self):
        with patch.dict(os.environ, {'REHBER_CONNECTORS': 'weather'}):
            body = self.imap()[1]
        self.assertTrue(body['ok'])
        self.assertFalse(body['enabled'])
        self.assertIn('REHBER_CONNECTORS', body['speech'])
        self.assertIsNone(self.agent.router)


# --- Bağlayıcı yazma --------------------------------------------------------------------------------------------------
class ConnectorWrites(ManageBase):
    def staging_left(self):
        return [p.name for p in self.dir.iterdir() if p.name.startswith('.deneme')] if self.dir.exists() else []

    def test_imap_is_tried_then_saved_like_the_cli(self):
        self.assertIsNone(self.agent.router)
        status, body = self.imap(smtp_port=587, starttls=True)
        self.assertEqual(status, '200 OK')
        self.assertEqual(body, {'ok': True, 'service': 'mail', 'backend': 'imap', 'account': 'a***@example.org',
                                'unread': 3, 'enabled': True,
                                'speech': 'E-posta bağlandı. Gelen kutusunda 3 okunmamış ileti var.'})
        self.assertEqual(FakeIMAP.logins, [('imap.example.org', 993, 'ali.veli@example.org')])
        self.assertEqual(mode(self.dir), 0o700)
        self.assertEqual((self.dir / 'imap_password').read_text(), IMAP_PW + '\n')
        self.assertEqual(mode(self.dir / 'imap_password'), 0o600)
        self.assertEqual(mode(self.dir / 'connectors.json'), 0o600)
        self.assertNotIn(IMAP_PW, (self.dir / 'connectors.json').read_text())
        config = base.load_config(self.dir)
        self.assertEqual(config['mail'], {'backend': 'imap', 'host': 'imap.example.org', 'port': 993,
                                          'user': 'ali.veli@example.org', 'smtp_host': '', 'smtp_port': 587,
                                          'smtp_security': 'starttls'})
        self.assertEqual(config['timezone'], 'Europe/Istanbul')
        self.assertEqual(self.staging_left(), [])
        # The router was rebuilt: the assistant uses the account without a restart.
        self.assertIsNotNone(self.agent.router)
        self.assertEqual(sorted(self.agent.router.connectors), ['mail'])
        self.assertEqual(self.agent.router.connectors['mail'].host, 'imap.example.org')

    def test_refused_login_saves_nothing_and_keeps_the_old_password(self):
        status, body = self.imap(password='yanlis-sifre')
        self.assertEqual((status, body['ok'], body['error']), ('200 OK', False, 'auth'))
        self.assertIn('şifre', body['speech'])
        self.assertFalse((self.dir / 'imap_password').exists())
        self.assertNotIn('mail', base.load_config(self.dir))
        self.assertEqual(self.staging_left(), [])
        self.assertIsNone(self.agent.router)
        self.assertTrue(self.imap()[1]['ok'])
        FakeIMAP.password = 'baska-SECRET-9999'
        self.assertEqual(self.imap(password='baska-SECRET-0000')[1]['error'], 'auth')
        self.assertEqual((self.dir / 'imap_password').read_text(), IMAP_PW + '\n')
        self.assertEqual(self.staging_left(), [])

    def test_imap_field_checks(self):
        for extra, field in (({'host': 'imaps://imap.example.org'}, 'host'), ({'host': 'imap.example.org:993'}, 'host'),
                             ({'host': 'imap example.org'}, 'host'), ({'host': ''}, 'host'), ({'host': 5}, 'host'),
                             ({'host': 'imap.example.org/x'}, 'host'), ({'host': '-imap.example.org'}, 'host'),
                             ({'port': 0}, 'port'), ({'port': 70000}, 'port'), ({'port': '993'}, 'port'),
                             ({'port': True}, 'port'), ({'smtp_port': 65536}, 'smtp_port'),
                             ({'smtp_host': 'smtp://x'}, 'smtp_host'), ({'starttls': 'yes'}, 'starttls'),
                             ({'password': ''}, 'password'), ({'password': 'a\nb'}, 'password'),
                             ({'password': 'x' * 300}, 'password'), ({'user': ''}, 'user'),
                             ({'user': 'a\x00b'}, 'user')):
            payload = {'op': 'imap', 'host': 'imap.example.org', 'user': 'ben', 'password': IMAP_PW, **extra}
            self.assertEqual(self.post('/v1/manage/connectors', payload),
                             ('400 Bad Request', {'ok': False, 'error': 'bad_field', 'field': field}), extra)
            self.app.manager.clock.t += 61   # keep under the rate limit
        self.assertEqual(FakeIMAP.logins, [])
        self.assertFalse(self.dir.exists())

    def test_caldav_write_and_checks(self):
        status, body = self.connectors(op='caldav', url=DAV, user='ben', password=DAV_PW)
        self.assertEqual(body, {'ok': True, 'service': 'calendar', 'backend': 'caldav', 'account': 'b***',
                                'events': 1, 'enabled': True,
                                'speech': 'Takvim bağlandı. Önümüzdeki 24 saatte 1 etkinlik var.'})
        self.assertEqual((self.dir / 'caldav_password').read_text(), DAV_PW + '\n')
        self.assertEqual(mode(self.dir / 'caldav_password'), 0o600)
        self.assertEqual(base.load_config(self.dir)['calendar'], {'backend': 'caldav', 'url': DAV, 'user': 'ben'})
        self.assertEqual(sorted(self.agent.router.connectors), ['calendar'])
        self.assertEqual(self.connectors(op='caldav', url=DAV, user='ben', password='yanlis')[1]['error'], 'auth')
        self.assertEqual((self.dir / 'caldav_password').read_text(), DAV_PW + '\n')
        for url in ('http://dav.example.org/cal/', 'http://127.0.0.1:8080/dav/', 'https://ben:pw@dav.example.org/',
                    'https://dav.example.org/#x', 'ftp://dav.example.org/', 'https://dav.example.org:99999/', 'dav'):
            self.assertEqual(self.post('/v1/manage/connectors', {'op': 'caldav', 'url': url, 'user': 'ben',
                                                                 'password': DAV_PW})[1]['field'], 'url', url)
        self.assertEqual(self.staging_left(), [])

    def test_weather_place(self):
        body = self.connectors(op='weather', place='  Ankara ')[1]
        self.assertEqual(body['speech'], 'Hava durumu yeri kaydedildi: Ankara.')
        self.assertEqual((body['located'], body['account'], body['enabled']), (True, 'Ankara', True))
        self.assertEqual(base.load_config(self.dir)['weather'], {'place': 'Ankara', 'lat': 39.9334, 'lon': 32.8597})
        geocodes = [c for c in self.http.calls if c[1].startswith(weather.GEOCODE_URL)]
        self.assertEqual(len(geocodes), 1)
        self.http.geocode_results = []
        body = self.connectors(op='weather', place='Yokköy')[1]
        self.assertEqual((body['ok'], body['error']), (False, 'not_found'))
        self.assertEqual(base.load_config(self.dir)['weather']['place'], 'Ankara')
        self.assertEqual(self.post('/v1/manage/connectors', {'op': 'weather', 'place': ''})[1]['field'], 'place')
        self.assertEqual(self.post('/v1/manage/connectors', {'op': 'weather', 'place': 'x' * 81})[1]['field'],
                         'place')

    def test_revoke(self):
        self.imap()
        self.connectors(op='weather', place='Ankara')
        self.assertEqual(sorted(self.agent.router.connectors), ['mail', 'weather'])
        body = self.connectors(op='revoke', name='imap')[1]
        self.assertEqual((body['ok'], body['name']), (True, 'imap'))
        self.assertFalse((self.dir / 'imap_password').exists())
        self.assertNotIn('mail', base.load_config(self.dir))
        self.assertEqual(sorted(self.agent.router.connectors), ['weather'])
        self.connectors(op='revoke', name='weather')
        self.assertIsNone(self.agent.router)
        self.assertEqual(self.post('/v1/manage/connectors', {'op': 'revoke', 'name': 'gmail'})[1]['field'], 'name')

    def test_storage_error_is_said_not_raised(self):
        with patch.object(base, 'ensure_private_dir', side_effect=PermissionError('salt okunur')):
            body = self.imap()[1]
        self.assertEqual((body['ok'], body['error']), (False, 'storage'))


# --- Bağlayıcı denemesi ----------------------------------------------------------------------------------------------
class FakeMail:
    def __init__(self, count=4, error=None):
        self.count, self.error = count, error

    def unread_count(self):
        if self.error:
            raise self.error
        return self.count


class FakeCalendar:
    def __init__(self, error=None):
        self.error = error
        self.ranges = []

    def events(self, start, end, limit=20):
        self.ranges.append((start, end))
        if self.error:
            raise self.error
        return [object(), object()]


class ConnectorTest(ManageBase):
    def use(self, **found):
        calls = []

        def loader(config_dir, enabled=(), http=None):
            calls.append((Path(config_dir), tuple(enabled), http))
            return {name: found[name] for name in enabled if name in found}
        self.app.manager._loader = loader
        return calls

    def test_harmless_reads_with_fakes(self):
        calendar = FakeCalendar()
        calls = self.use(mail=FakeMail(4), calendar=calendar)
        self.assertEqual(self.connectors(op='test', tool='mail')[1], {
            'ok': True, 'tool': 'mail',
            'speech': 'E-posta bağlantısı çalışıyor. Gelen kutusunda 4 okunmamış ileti var.'})
        body = self.connectors(op='test', tool='calendar')[1]
        self.assertEqual(body['speech'], 'Takvim bağlantısı çalışıyor. Bugün 2 etkinlik var.')
        start, end = calendar.ranges[0]
        self.assertEqual((start.hour, start.minute, end - start), (0, 0, datetime.timedelta(days=1)))
        self.assertEqual(calls[0], (self.dir, ('mail',), self.http))
        body = self.connectors(op='test', tool='contacts')[1]
        self.assertEqual((body['ok'], body['error']), (False, 'not_configured'))
        self.assertEqual(self.post('/v1/manage/connectors', {'op': 'test', 'tool': 'sms'})[1]['field'], 'tool')

    def test_failures_are_spoken(self):
        self.use(mail=FakeMail(error=ConnectorError('auth', 'IMAP login refused')),
                 calendar=FakeCalendar(error=RuntimeError('bozuk cevap')))
        body = self.connectors(op='test', tool='mail')[1]
        self.assertEqual(body, {'ok': False, 'error': 'auth', 'tool': 'mail',
                                'speech': 'Hesabın izni geçersiz. Bağlantıyı yeniden kurun.'})
        body = self.connectors(op='test', tool='calendar')[1]
        self.assertEqual((body['ok'], body['error']), (False, 'failed'))

    def test_real_loader_after_writes(self):
        self.imap()
        FakeIMAP.unseen = b'7'
        body = self.connectors(op='test', tool='mail')[1]
        self.assertEqual(body['speech'], 'E-posta bağlantısı çalışıyor. Gelen kutusunda 1 okunmamış ileti var.')
        self.connectors(op='weather', place='Ankara')
        body = self.connectors(op='test', tool='weather')[1]
        self.assertEqual(body['speech'], 'Hava durumu bağlantısı çalışıyor. Yarın Ankara: parçalı bulutlu, '
                                         'en düşük 3, en yüksek 11 derece.')
        tomorrow = (datetime.datetime.now(TZ) + datetime.timedelta(days=1)).date().isoformat()
        forecast = [c for c in self.http.calls if c[1].startswith(weather.FORECAST_URL)][-1]
        self.assertIn(f'start_date={tomorrow}', forecast[1])

    def test_rate_limit_per_key(self):
        self.use(mail=FakeMail(1))
        for _ in range(manage.RATE_LIMIT):
            self.assertTrue(self.connectors(op='test', tool='mail')[1]['ok'])
        status, headers, data = self.raw('/v1/manage/connectors', b'{"op": "imap"}')
        body = json.loads(data)
        self.assertEqual((status, body['error']), ('429 Too Many Requests', 'rate_limited'))
        self.assertEqual(headers['Retry-After'], str(body['retry_after']))
        self.assertEqual(body['retry_after'], 60)
        self.assertEqual(self.connectors(op='status')[0], '200 OK')   # reading the state is not limited
        self.assertTrue(self.ok('/v1/manage/connectors', {'op': 'test', 'tool': 'mail'}, token=TOKEN_B)['ok'])
        self.app.manager.clock.t += manage.RATE_WINDOW_S + 1
        self.assertTrue(self.connectors(op='test', tool='mail')[1]['ok'])
        # Every password attempt counts, a wrong one too: at most RATE_LIMIT logins a minute.
        self.app.manager.clock.t += manage.RATE_WINDOW_S + 1
        for _ in range(manage.RATE_LIMIT + 3):
            self.imap(password='tahmin-1')
        self.assertEqual(len(FakeIMAP.logins), manage.RATE_LIMIT)


# --- Google telefondan ------------------------------------------------------------------------------------------------
WEB_DOC = {'web': {'client_id': WEB_ID, 'project_id': 'rehber', 'client_secret': WEB_SECRET,
                   'auth_uri': 'https://evil.example/auth', 'token_uri': 'https://evil.example/token',
                   'redirect_uris': [CALLBACK]}}


class GooglePhone(ManageBase):
    def ready(self, name=google_oauth.WEB_CLIENT_FILE):
        self.app.manager.public_url = PUBLIC
        base.ensure_private_dir(self.dir)
        base.write_private(self.dir / name, json.dumps(WEB_DOC))

    def start(self):
        body = self.connectors(op='google_start')[1]
        self.assertTrue(body['ok'], body)
        return body, dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(body['auth_url']).query))

    def test_not_configured_cases(self):
        body = self.connectors(op='google_start')[1]
        self.assertEqual((body['ok'], body['error'], body['reason']), (False, 'not_configured', 'public_url'))
        self.assertIn('connect_accounts.py', body['hint'])
        self.assertTrue(body['speech'])
        for url in ('http://rehber.example.org', 'rehber.example.org', 'https://', 'https://a:b@rehber.example.org',
                    'https://rehber.example.org/?x=1'):
            self.app.manager.public_url = url
            self.assertEqual(self.connectors(op='google_start')[1]['reason'], 'public_url', url)
            self.app.manager.clock.t += 61
        self.app.manager.public_url = PUBLIC + '/'
        body = self.connectors(op='google_start')[1]
        self.assertEqual((body['reason'], body['redirect_uri']), ('web_client', CALLBACK))
        self.assertIn(CALLBACK, body['hint'])
        base.ensure_private_dir(self.dir)
        base.write_private(self.dir / google_oauth.CLIENT_FILE,
                           json.dumps({'installed': {'client_id': WEB_ID, 'client_secret': 'x'}}))
        self.assertEqual(self.connectors(op='google_start')[1]['reason'], 'web_client')
        (self.dir / google_oauth.WEB_CLIENT_FILE).write_text(json.dumps(WEB_DOC))
        os.chmod(self.dir / google_oauth.WEB_CLIENT_FILE, 0o644)   # readable by others: refused
        self.assertEqual(self.connectors(op='google_start')[1]['reason'], 'web_client')
        self.assertEqual(len(self.app.manager.consent), 0)

    def test_start_gives_a_pkce_consent_address(self):
        self.ready()
        self.assertTrue(self.ok('/v1/manage/connectors', {'op': 'status'})['google_start'])
        body, query = self.start()
        self.assertEqual(set(body), {'ok', 'auth_url', 'redirect_uri', 'expires_in'})
        self.assertTrue(body['auth_url'].startswith(google_oauth.AUTH_URL + '?'))
        self.assertEqual((body['redirect_uri'], body['expires_in']), (CALLBACK, 600))
        self.assertEqual(query['redirect_uri'], CALLBACK)
        self.assertEqual(query['client_id'], WEB_ID)
        self.assertEqual((query['code_challenge_method'], query['access_type'], query['prompt'],
                          query['response_type']), ('S256', 'offline', 'consent', 'code'))
        self.assertEqual(len(query['code_challenge']), 43)
        self.assertGreaterEqual(len(query['state']), 40)
        self.assertEqual(set(query['scope'].split()), set(google_oauth.SCOPES))
        self.assertNotIn('evil', body['auth_url'])
        self.assertNotIn(query['state'], self.start()[1]['state'])   # a new state each time

    def test_callback_saves_the_token_once(self):
        self.ready()
        _body, query = self.start()
        status, headers, page = self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE,
                                                                      'scope': ' '.join(google_oauth.SCOPES)}))
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'text/html; charset=utf-8')
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Cache-Control'], 'no-store')
        text = page.decode('utf-8')
        self.assertIn('Google hesabı bağlandı', text)
        self.assertIn('REHBER uygulamasına dönebilirsiniz', text)
        self.assertIn('lang="tr"', text)
        self.assertNotIn('<script', text)
        self.assertNotIn('<a ', text)
        form = self.http.forms(google_oauth.TOKEN_URL)[0]
        self.assertEqual(form['grant_type'], 'authorization_code')
        self.assertEqual((form['code'], form['client_id'], form['client_secret'], form['redirect_uri']),
                         (CODE, WEB_ID, WEB_SECRET, CALLBACK))
        self.assertEqual(google_oauth.code_challenge(form['code_verifier']), query['code_challenge'])
        token = json.loads((self.dir / google_oauth.TOKEN_FILE).read_text())
        self.assertEqual((token['refresh_token'], token['client']), (REFRESH, 'web'))
        self.assertEqual(mode(self.dir / google_oauth.TOKEN_FILE), 0o600)
        config = base.load_config(self.dir)
        self.assertEqual({config[s]['backend'] for s in ('mail', 'calendar', 'contacts')}, {'google'})
        self.assertEqual(sorted(self.agent.router.connectors), ['calendar', 'contacts', 'mail'])
        status = self.ok('/v1/manage/status', {})
        self.assertEqual(status['connectors']['mail'], {'configured': True, 'backend': 'google', 'account': '',
                                                        'enabled': True})
        # The same state again (a reload, a replay): refused, Google is not asked again.
        status, _headers, page = self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))
        self.assertEqual(status, '400 Bad Request')
        self.assertIn('geçersiz', page.decode('utf-8'))
        self.assertEqual(len(self.http.forms(google_oauth.TOKEN_URL)), 1)
        # GoogleAuth refreshes with the web client and keeps the mark.
        self.http.token_answer = {'access_token': NEW_ACCESS, 'expires_in': 3600}
        auth = google_oauth.GoogleAuth(self.dir, http=self.http)
        self.assertEqual(auth.access_token(force=True), NEW_ACCESS)
        form = self.http.forms(google_oauth.TOKEN_URL)[-1]
        self.assertEqual((form['grant_type'], form['client_id'], form['client_secret']),
                         ('refresh_token', WEB_ID, WEB_SECRET))
        token = json.loads((self.dir / google_oauth.TOKEN_FILE).read_text())
        self.assertEqual((token['access_token'], token['refresh_token'], token['client']), (NEW_ACCESS, REFRESH, 'web'))
        # Revoking from the phone.
        body = self.connectors(op='revoke', name='google')[1]
        self.assertEqual(body['speech'], 'Google bağlantısı kaldırıldı ve belirteç silindi.')
        self.assertFalse((self.dir / google_oauth.TOKEN_FILE).exists())
        self.assertIsNone(self.agent.router)

    def test_a_client_secret_file_with_a_web_key_is_found(self):
        self.ready(name='client_secret_987-web.apps.googleusercontent.com.json')
        self.assertTrue(self.start()[0]['ok'])

    def test_expired_mismatched_and_denied(self):
        self.ready()
        _body, query = self.start()
        for bad in ({'state': 'baska-bir-state', 'code': CODE}, {'code': CODE}, {'state': '', 'code': CODE},
                    {'state': query['state'] + 'x', 'code': CODE}):
            status, _headers, page = self.callback(urllib.parse.urlencode(bad))
            self.assertEqual(status, '400 Bad Request', bad)
        self.assertEqual(self.http.forms(google_oauth.TOKEN_URL), [])
        self.assertEqual(len(self.app.manager.consent), 1)   # a wrong state does not use up the right one
        self.app.manager.consent.clock.t += google_oauth.WEB_STATE_TTL_S + 1
        status, _headers, _page = self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))
        self.assertEqual(status, '400 Bad Request')
        self.assertEqual(self.http.forms(google_oauth.TOKEN_URL), [])
        _body, query = self.start()
        status, _headers, page = self.callback(urllib.parse.urlencode({'state': query['state'],
                                                                       'error': 'access_denied'}))
        self.assertEqual(status, '200 OK')
        self.assertIn('izni verilmedi', page.decode('utf-8'))
        status, _headers, _page = self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))
        self.assertEqual(status, '400 Bad Request')
        _body, query = self.start()
        self.http.token_answer = None   # Google refuses the code
        status, _headers, page = self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))
        self.assertEqual(status, '502 Bad Gateway')
        self.assertFalse((self.dir / google_oauth.TOKEN_FILE).exists())
        self.assertIsNone(self.agent.router)

    def test_query_string_never_logged(self):
        self.ready()
        metrics = Path(self._tmp.name) / 'metrics.jsonl'
        self.app.metrics = MetricsLog(metrics)
        _body, query = self.start()
        good = urllib.parse.urlencode({'state': query['state'], 'code': CODE})
        self.assertEqual(self.callback(good)[0], '200 OK')
        self.assertEqual(self.callback(good)[0], '400 Bad Request')
        self.http.token_answer = None
        _body, query = self.start()
        self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))
        self.assertTrue(self.logs.lines)
        for line in self.logs.lines + metrics.read_text().splitlines():
            self.assertNotIn(CODE, line)
            self.assertNotIn(urllib.parse.quote(CODE, safe=''), line)
            self.assertNotIn(query['state'], line)
        rows = [json.loads(line) for line in metrics.read_text().splitlines()]
        self.assertIn(manage.CALLBACK_PATH, {row['path'] for row in rows})


# --- SSRF: telefonun verdiği adlar ----------------------------------------------------------------------------------
FORBIDDEN = ('169.254.169.254', 'fe80::1', '224.0.0.1', 'ff02::1', '240.0.0.1', '255.255.255.255', '0.0.0.0', '::',
             '0.1.2.3', '::ffff:169.254.169.254', '2002:a9fe:a9fe::1')
PRIVATE = ('127.0.0.1', '::1', '10.0.0.5', '172.16.3.4', '192.168.1.10', 'fd00::1', '100.64.0.1', '192.0.2.1',
           'fec0::1', '::ffff:127.0.0.1', '::ffff:10.0.0.1', '64:ff9b::a00:1', '2002:7f00:1::1')


class FakeResponse:
    def __init__(self, status, body):
        self.status, self._body = status, body

    def getheaders(self):
        return [('Content-Type', 'application/xml')]

    def read(self, limit):
        return self._body[:limit]


class FakeConnection:
    """_PinnedHTTPSConnection yerine: nereye bağlanılacağını tutar, CalDAV REPORT'a cevap verir."""
    made = []

    def __init__(self, host, port, address, timeout, context):
        FakeConnection.made.append((host, port, address))
        self.context = context

    def request(self, method, path, body=None, headers=None):
        self.auth = (headers or {}).get('Authorization')

    def getresponse(self):
        if self.auth != 'Basic ' + base64.b64encode(f'ben:{DAV_PW}'.encode()).decode():
            return FakeResponse(401, b'')
        return FakeResponse(207, multistatus([]))

    def close(self):
        pass


class SsrfGuard(ManageBase):
    def setUp(self):
        super().setUp()
        limit = patch.object(manage, 'RATE_LIMIT', 10 ** 6)
        limit.start()
        self.addCleanup(limit.stop)

    def nothing_contacted(self):
        self.assertEqual(FakeIMAP.logins, [])
        self.assertEqual([c for c in self.http.calls if c[0] == 'REPORT'], [])
        self.assertFalse((self.dir / 'imap_password').exists())
        self.assertFalse((self.dir / 'caldav_password').exists())
        self.assertNotIn('mail', base.load_config(self.dir))
        self.assertNotIn('calendar', base.load_config(self.dir))

    def refused(self, payload, field, reason):
        status, body = self.post('/v1/manage/connectors', payload)
        self.assertEqual(status, '200 OK', payload)
        self.assertEqual((body['ok'], body['error'], body['field'], body['reason']),
                         (False, 'bad_field', field, reason), payload)
        self.assertTrue(body['speech'])
        return body

    def imap_payload(self, **extra):
        return {'op': 'imap', 'host': 'imap.example.org', 'user': 'ben@example.org', 'password': IMAP_PW, **extra}

    def caldav_payload(self, url):
        return {'op': 'caldav', 'url': url, 'user': 'ben', 'password': DAV_PW}

    def test_public_hosts_are_resolved_then_used(self):
        self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload(smtp_host='smtp.example.org'))[1]['ok'])
        self.assertIn(('imap.example.org', 993), self.resolver.calls)
        self.assertIn(('smtp.example.org', 465), self.resolver.calls)
        self.assertTrue(self.post('/v1/manage/connectors', self.caldav_payload(DAV))[1]['ok'])
        self.assertIn(('dav.example.org', 443), self.resolver.calls)

    def test_every_forbidden_and_private_class_is_refused_everywhere(self):
        for address in FORBIDDEN + PRIVATE:
            reason = 'forbidden' if address in FORBIDDEN else 'private'
            self.resolver.names['evil.example.org'] = [address]
            self.refused(self.imap_payload(host='evil.example.org'), 'host', reason)
            self.refused(self.imap_payload(smtp_host='evil.example.org'), 'smtp_host', reason)
            self.refused(self.caldav_payload('https://evil.example.org/dav/'), 'url', reason)
            self.refused(self.caldav_payload('https://EVIL.example.org./dav/'), 'url', reason)   # normalised
        self.nothing_contacted()
        self.assertFalse([line for line in self.logs.lines if 'evil' in line])   # the log names field and reason only

    def test_ip_literals_and_the_guessed_smtp_host(self):
        for host in ('127.0.0.1', '10.1.2.3', '169.254.169.254'):
            self.resolver.names[host] = [host]
            self.refused(self.imap_payload(host=host), 'host', 'forbidden' if host.startswith('169') else 'private')
        # No smtp_host: ImapMail sends through smtp.<…>, which is checked too.
        self.resolver.names['imap.evil.example.org'] = [PUBLIC_V4]
        self.resolver.names['smtp.evil.example.org'] = ['10.0.0.9']
        self.refused(self.imap_payload(host='imap.evil.example.org'), 'smtp_host', 'private')
        self.nothing_contacted()
        # A guessed name that does not resolve is not a reason to refuse (sending would just fail).
        self.resolver.names['imap.yalniz.example.org'] = [PUBLIC_V4]
        self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload(host='imap.yalniz.example.org'))[1]['ok'])

    def test_one_private_address_among_public_ones_is_enough(self):
        self.resolver.names['mixed.example.org'] = [PUBLIC_V4, PUBLIC_V6, '10.0.0.1']
        self.refused(self.imap_payload(host='mixed.example.org'), 'host', 'private')
        self.refused(self.caldav_payload('https://mixed.example.org/dav/'), 'url', 'private')
        self.resolver.names['mixed.example.org'] = [PUBLIC_V4, '169.254.169.254', '192.168.1.1']
        self.refused(self.imap_payload(smtp_host='mixed.example.org'), 'smtp_host', 'forbidden')
        self.nothing_contacted()

    def test_unresolved_names_are_refused(self):
        self.refused(self.imap_payload(host='yok.example.org'), 'host', 'unresolved')
        self.refused(self.imap_payload(smtp_host='yok.example.org'), 'smtp_host', 'unresolved')
        self.refused(self.caldav_payload('https://yok.example.org/dav/'), 'url', 'unresolved')
        self.resolver.names['bos.example.org'] = []
        self.refused(self.imap_payload(host='bos.example.org'), 'host', 'unresolved')
        self.nothing_contacted()

    def test_opt_in_allows_the_home_network_only(self):
        self.app.manager.allow_private = True
        for address in ('192.168.1.10', '127.0.0.1', 'fd00::1', '100.64.0.1'):
            self.resolver.names['ev.local.example'] = [address]
            self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload(host='ev.local.example'))[1]['ok'],
                            address)
        self.assertEqual(len(FakeIMAP.logins), 4)
        for address in ('169.254.169.254', '224.0.0.1', '0.0.0.0', 'fe80::1', '::ffff:169.254.169.254'):
            self.resolver.names['ev.local.example'] = [address]
            self.refused(self.imap_payload(host='ev.local.example'), 'host', 'forbidden')
        self.assertEqual(len(FakeIMAP.logins), 4)

    def test_opt_in_comes_from_the_environment(self):
        self.assertFalse(self.app.manager.allow_private)
        with patch.dict(os.environ, {'REHBER_MANAGE_ALLOW_PRIVATE': '1'}):
            self.app = self.make_app()
        self.assertTrue(self.app.manager.allow_private)

    def test_ports(self):
        self.refused(self.imap_payload(port=143), 'port', 'imap_port')
        self.refused(self.imap_payload(port=8090), 'port', 'imap_port')
        self.refused(self.imap_payload(smtp_port=25), 'smtp_port', 'smtp_port')
        self.refused(self.imap_payload(smtp_port=587), 'smtp_port', 'smtp_port')            # 587 needs STARTTLS
        self.refused(self.imap_payload(smtp_port=465, starttls=True), 'smtp_port', 'smtp_port')
        self.refused(self.caldav_payload('https://dav.example.org:8443/cal/'), 'url', 'https_port')
        self.refused(self.caldav_payload('https://dav.example.org:8090/cal/'), 'url', 'https_port')
        self.nothing_contacted()
        self.assertEqual(self.resolver.calls, [])   # a refused port is not even looked up
        self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload(starttls=True))[1]['ok'])
        self.assertEqual(base.load_config(self.dir)['mail']['smtp_port'], 587)
        explicit = 'https://dav.example.org:443/cal/ben/personal/'   # an explicit 443 passes the port check
        self.assertEqual(self.post('/v1/manage/connectors', self.caldav_payload(explicit))[1]['error'], 'not_found')
        self.assertEqual([c[1] for c in self.http.calls if c[0] == 'REPORT'], [explicit])
        self.app.manager.allow_private = True
        self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload(port=143))[1]['ok'])
        self.assertEqual(FakeIMAP.logins[-1], ('imap.example.org', 143, 'ben@example.org'))
        self.refused(self.imap_payload(smtp_port=25), 'smtp_port', 'smtp_port')   # SMTP stays 465 / 587
        self.post('/v1/manage/connectors', self.caldav_payload('https://dav.example.org:8443/cal/'))
        self.assertIn(('dav.example.org', 8443), self.resolver.calls)

    def test_test_op_checks_the_saved_host_again(self):
        self.assertTrue(self.post('/v1/manage/connectors', self.imap_payload())[1]['ok'])
        self.assertTrue(self.post('/v1/manage/connectors', self.caldav_payload(DAV))[1]['ok'])
        logins, reports = len(FakeIMAP.logins), len(self.http.calls)
        self.resolver.names['imap.example.org'] = ['127.0.0.1']   # the name points home now (DNS rebinding)
        self.resolver.names['dav.example.org'] = ['10.0.0.7']
        self.refused({'op': 'test', 'tool': 'mail'}, 'host', 'private')
        self.refused({'op': 'test', 'tool': 'calendar'}, 'url', 'private')
        self.assertEqual((len(FakeIMAP.logins), len(self.http.calls)), (logins, reports))

    def test_caldav_attempt_connects_to_the_checked_address(self):
        FakeConnection.made = []
        self.app.manager.http = None
        self.app.manager.pinned_connection = FakeConnection
        body = self.post('/v1/manage/connectors', self.caldav_payload(DAV))[1]
        self.assertTrue(body['ok'], body)
        self.assertEqual(FakeConnection.made, [('dav.example.org', 443, PUBLIC_V4)])
        self.assertEqual(self.connectors(op='caldav', url=DAV, user='ben', password='yanlis')[1]['error'], 'auth')


class FakeSocket:
    def __init__(self, response):
        self.sent = b''
        self._response = response

    def sendall(self, data):
        self.sent += data

    def makefile(self, mode='rb', *args, **kwargs):
        return io.BytesIO(self._response)

    def close(self):
        pass


class FakeContext:
    def __init__(self, response):
        self.response = response
        self.server_hostname = None
        self.socket = None

    def wrap_socket(self, sock, server_hostname=None):
        self.server_hostname = server_hostname
        self.socket = FakeSocket(self.response)
        return self.socket


class PinnedHttps(unittest.TestCase):
    """manage.pinned_https / _PinnedHTTPSConnection without a network: TCP goes to the vetted IP, TLS and Host stay
    on the name, a redirect is returned, not followed."""

    def run_one(self, url, response, addresses=(PUBLIC_V4,)):
        connected = []
        contexts = []

        def create_connection(address, timeout=None, source_address=None):
            connected.append((address, timeout))
            return object()

        def make_context(*args, **kwargs):
            contexts.append(FakeContext(response))
            return contexts[-1]
        with patch.object(manage.socket, 'create_connection', create_connection), \
                patch.object(manage.ssl, 'create_default_context', make_context):
            call = manage.pinned_https(base, 'dav.example.org', list(addresses))
            result = call('REPORT', url, {'Depth': '1'}, b'<x/>', 30)
        return result, connected, contexts

    def test_connects_to_the_address_with_the_name_for_tls(self):
        response = b'HTTP/1.1 207 Multi-Status\r\nContent-Length: 4\r\nX-A: b\r\n\r\nabcd'
        (status, headers, data), connected, contexts = self.run_one(DAV + '?x=1', response)
        self.assertEqual((status, data, headers['x-a']), (207, b'abcd', 'b'))
        self.assertEqual(connected, [((PUBLIC_V4, 443), 10.0)])
        self.assertEqual(contexts[0].server_hostname, 'dav.example.org')
        sent = contexts[0].socket.sent.decode('latin-1')
        self.assertTrue(sent.startswith('REPORT /cal/ben/personal/?x=1 HTTP/1.1\r\n'), sent)
        self.assertIn('Host: dav.example.org\r\n', sent)

    def test_redirect_is_not_followed_and_other_hosts_are_refused(self):
        response = b'HTTP/1.1 302 Found\r\nLocation: http://169.254.169.254/\r\nContent-Length: 0\r\n\r\n'
        (status, headers, _data), connected, _contexts = self.run_one(DAV, response)
        self.assertEqual((status, len(connected)), (302, 1))
        for url in ('https://evil.example.org/', 'http://dav.example.org/'):
            with self.assertRaises(ConnectorError) as caught:
                self.run_one(url, b'')
            self.assertEqual(caught.exception.kind, 'bad_request')

    def test_address_classes(self):
        for address in FORBIDDEN:
            self.assertEqual(manage.address_class(address), 'forbidden', address)
        for address in PRIVATE:
            self.assertEqual(manage.address_class(address), 'private', address)
        for address in (PUBLIC_V4, PUBLIC_V6, '8.8.8.8', '::ffff:93.184.216.34', '64:ff9b::5db8:d822',
                        PUBLIC_V6 + '%eth0'):
            self.assertEqual(manage.address_class(address), 'public', address)
        self.assertEqual(manage.address_class('fe80::1%eth0'), 'forbidden')
        self.assertEqual(manage.address_class('bir-ad'), 'forbidden')


# --- İkinci inceleme: atomik silme, yeniden yükleme sırası, iç içe JSON, kalan deneme klasörü, 6to4/Teredo ----------
class CountingState:
    """StateStore'u sarar, save_instructions çağrılarını sayar."""

    def __init__(self, state):
        self.state = state
        self.saves = []

    def load_instructions(self):
        return self.state.load_instructions()

    def save_instructions(self, key, texts):
        self.saves.append((key, list(texts)))
        self.state.save_instructions(key, texts)


class InstructionRemoveIndex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = StateStore(Path(tmp.name) / 'rehber.db')
        self.addCleanup(self.db.close)
        self.state = CountingState(self.db)
        self.store = InstructionStore(state=self.state)

    def test_one_step_one_save_others_unchanged(self):
        for text in ('Önce tarihi söyle', 'Kısa söyle', 'Fiyatı en sona bırak'):
            self.store.add('k', text)
        self.store.add('baska', 'Yavaş konuş')
        self.state.saves.clear()
        self.assertEqual(self.store.remove_index('k', 1), 'Kısa söyle.')
        self.assertEqual(self.state.saves, [('k', ['Önce tarihi söyle.', 'Fiyatı en sona bırak.'])])
        self.assertEqual(self.store.texts('k'), ['Önce tarihi söyle.', 'Fiyatı en sona bırak.'])
        self.assertEqual(self.db.load_instructions()['k'], ['Önce tarihi söyle.', 'Fiyatı en sona bırak.'])
        self.assertEqual(self.store.texts('baska'), ['Yavaş konuş.'])
        for bad in (5, -1, True, '0', None):
            self.assertIsNone(self.store.remove_index('k', bad), bad)
        self.assertIsNone(self.store.remove_index('yok', 0))
        self.assertEqual(len(self.state.saves), 1)
        self.store.remove_index('k', 0)
        self.store.remove_index('k', 0)
        self.assertEqual(self.store.texts('k'), [])
        self.assertNotIn('k', self.db.load_instructions())

    def test_items_are_not_checked_again(self):
        # An item the checks would change or refuse today (longer than the limit, kept from an older version)
        # survives a neighbour's deletion as it is; clear() + add() used to drop it.
        long_item = 'Uzun ' + 'x' * 200 + '.'
        self.store._items['k'] = ['Bir.', long_item, 'Üç.']
        self.assertEqual(self.store.remove_index('k', 0), 'Bir.')
        self.assertEqual(self.store.texts('k'), [long_item, 'Üç.'])

    def test_concurrent_adds_and_deletes_keep_every_survivor(self):
        for i in range(5):
            self.store.add('k', f'Talimat {i}')
        start = threading.Barrier(3)

        def remove():
            start.wait()
            self.store.remove_index('k', 0)

        def add():
            start.wait()
            self.store.add('k', 'Yeni talimat')
        threads = [threading.Thread(target=remove), threading.Thread(target=remove), threading.Thread(target=add)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(5)
        texts = self.store.texts('k')
        self.assertEqual(texts, ['Talimat 2.', 'Talimat 3.', 'Talimat 4.', 'Yeni talimat.']
                         if 'Yeni talimat.' in texts else ['Talimat 2.', 'Talimat 3.', 'Talimat 4.'])
        self.assertEqual(self.db.load_instructions()['k'], texts)   # disk == RAM: saves kept their order


class Hardening(ManageBase):
    def test_instruction_delete_through_the_api_is_one_step(self):
        key = self.app.token_key
        long_item = 'Uzun ' + 'x' * 200 + '.'
        self.agent.instructions._items[key] = ['Bir.', long_item, 'Üç.']
        calls = []
        original = self.agent.instructions.remove_index
        self.agent.instructions.remove_index = lambda k, i: calls.append((k, i)) or original(k, i)
        body = self.ok('/v1/manage/instructions', {'op': 'delete', 'index': 0})
        self.assertEqual((body['removed'], body['items']), ('Bir.', [long_item, 'Üç.']))
        self.assertEqual(calls, [(key, 0)])
        self.assertEqual(self.ok('/v1/manage/instructions', {'op': 'delete', 'index': 2})['error'], 'not_found')

    def test_router_is_rebuilt_while_the_write_lock_is_held(self):
        manager = self.app.manager
        seen = []
        build = manager.router_factory
        manager.router_factory = lambda: seen.append(manager._write_lock.locked()) or build()
        self.assertTrue(self.imap()[1]['ok'])
        self.assertTrue(self.connectors(op='weather', place='Ankara')[1]['ok'])
        self.assertTrue(self.connectors(op='revoke', name='imap')[1]['ok'])
        manager.public_url = PUBLIC
        base.write_private(self.dir / google_oauth.WEB_CLIENT_FILE, json.dumps(WEB_DOC))
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(
            self.connectors(op='google_start')[1]['auth_url']).query))
        self.assertEqual(self.callback(urllib.parse.urlencode({'state': query['state'], 'code': CODE}))[0], '200 OK')
        self.assertEqual(seen, [True, True, True, True])

    def test_overlapping_writes_install_the_last_configuration(self):
        # Two writes: the first one's router build is slow. With the build inside the write lock the second write
        # waits, so the router that stays is built from the newer configuration.
        manager = self.app.manager
        build = manager.router_factory
        first_building = threading.Event()
        release = threading.Event()
        calls = []

        def slow():
            calls.append(threading.current_thread().name)
            if len(calls) == 1:
                first_building.set()
                release.wait(5)
            return build()
        manager.router_factory = slow
        one = threading.Thread(target=lambda: self.connectors(op='weather', place='Ankara'), name='bir')
        one.start()
        self.assertTrue(first_building.wait(5))
        two = threading.Thread(target=lambda: self.connectors(op='revoke', name='weather'), name='iki')
        two.start()
        two.join(0.3)
        self.assertTrue(two.is_alive())   # waits for the lock, does not overtake
        release.set()
        one.join(5)
        two.join(5)
        self.assertEqual(calls, ['bir', 'iki'])
        self.assertIsNone(self.agent.router)   # the revoke is the newer state

    def test_deeply_nested_json_is_bad_json(self):
        for raw in (b'[' * 8000, b'{"a":' * 1600, b'{"op": ' + b'[' * 8000 + b'}'):
            raw = raw[:manage.MAX_BODY_BYTES]
            status, headers, data = self.raw('/v1/manage/memory', raw)
            self.assertEqual((status, json.loads(data)), ('400 Bad Request', {'ok': False, 'error': 'bad_json'}))
            self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')

    def make_staging(self, name, age_s, password=IMAP_PW):
        folder = self.dir / name
        folder.mkdir(mode=0o700)
        (folder / 'imap_password').write_text(password + '\n')
        when = time.time() - age_s
        os.utime(folder, (when, when))
        return folder

    def test_stale_staging_folders_are_removed_before_an_attempt(self):
        base.ensure_private_dir(self.dir)
        old = self.make_staging('.deneme-0123456789abcdef', 3600)
        fresh = self.make_staging('.deneme-fedcba9876543210', 0)
        other = self.make_staging('.deneme-kendi-klasorum', 3600)
        target = Path(self._tmp.name) / 'hedef'
        target.mkdir()
        (target / 'dokunma').write_text('x')
        link = self.dir / '.deneme-00112233445566aa'
        link.symlink_to(target)
        os.utime(link, (time.time() - 3600,) * 2, follow_symlinks=False)
        self.assertTrue(self.imap()[1]['ok'])
        self.assertFalse(old.exists())
        self.assertTrue((fresh / 'imap_password').exists())   # may belong to an attempt still running elsewhere
        self.assertTrue(other.exists())                        # not our name
        self.assertTrue((target / 'dokunma').exists())         # a link is not followed
        self.assertTrue(link.is_symlink())

    def test_stale_staging_folders_are_removed_at_start_up(self):
        base.ensure_private_dir(self.dir)
        old = self.make_staging('.deneme-0123456789abcdef', 3600)
        env = {'REHBER_TOKEN': at.TOKEN, 'REHBER_STATE_DB': '', 'REHBER_CONNECTORS': ''}
        with patch.dict(os.environ, env):
            application = app_mod.create_app()
        self.addCleanup(application.agent.llm.close)
        self.assertFalse(old.exists())
        self.assertTrue(any('eski deneme' in line for line in self.logs.lines))

    def test_6to4_and_teredo_are_judged_by_the_embedded_address(self):
        teredo_private = '2001:0:4136:e378:8000:63bf:3f57:fefe'   # Teredo client 192.168.1.1
        sixtofour_private = '2002:a00:1::1'                       # 6to4 of 10.0.0.1
        teredo_metadata = '2001:0:4136:e378:8000:63bf:5601:5601'  # client 169.254.169.254 (inverted bits)
        self.assertEqual(ipaddress.ip_address(teredo_metadata).teredo[1], ipaddress.ip_address('169.254.169.254'))
        # Python tables that call these prefixes global (older releases did) must not make them public.
        with patch.object(ipaddress.IPv6Address, 'is_private', property(lambda self: False)), \
                patch.object(ipaddress.IPv6Address, 'is_global', property(lambda self: True)):
            self.assertEqual(manage.address_class(teredo_private), 'private')
            self.assertEqual(manage.address_class(sixtofour_private), 'private')
            self.assertEqual(manage.address_class(teredo_metadata), 'forbidden')
            self.assertEqual(manage.address_class('2002:5db8:d822::1'), 'public')   # 6to4 of a public address
        self.resolver.names['tunel.example.org'] = [sixtofour_private]
        status, body = self.connectors(op='imap', host='tunel.example.org', user='ben', password=IMAP_PW)
        self.assertEqual((body['field'], body['reason']), ('host', 'private'))


class CliStillWrites(ManageBase):
    """connect_accounts.py and the phone write the same files (shared connectors.accounts)."""

    def test_same_config_from_both(self):
        import importlib.util  # noqa: PLC0415
        spec = importlib.util.spec_from_file_location('connect_accounts',
                                                      HERE.parents[1] / 'scripts/hardware/connect_accounts.py')
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        source = Path(self._tmp.name) / 'sifre.txt'
        source.write_text(IMAP_PW + '\n')
        os.chmod(source, 0o600)
        cli_dir = Path(self._tmp.name) / 'cli'
        out = io.StringIO()
        code = cli.main(['--dir', str(cli_dir), 'imap', '--host', 'imap.example.org', '--user',
                         'ali.veli@example.org', '--password-file', str(source)], out=out)
        self.assertEqual(code, 0, out.getvalue())
        self.assertTrue(self.imap()[1]['ok'])
        self.assertEqual(base.load_config(cli_dir), base.load_config(self.dir))
        self.assertEqual((cli_dir / 'imap_password').read_bytes(), (self.dir / 'imap_password').read_bytes())


if __name__ == '__main__':
    unittest.main()
