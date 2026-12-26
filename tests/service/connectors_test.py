"""Hesap bağlayıcıları (services/ocr/connectors, TELEFONSUZ_AJAN.md §4.14) ve kurulum aracı
(scripts/hardware/connect_accounts.py).

Gerçek ağ, gerçek tarayıcı ve gerçek hesap yok: her HTTP çağrısı sahte `http(...)`'den, IMAP/SMTP sahte
imaplib/smtplib sınıflarından geçer. Tek istisna OAuth geri dönüş sunucusu testidir: o da yalnız 127.0.0.1'deki
rastgele kapıya (8090 değil) bağlanır.
"""
import base64
import datetime
import email
import email.policy
import importlib.util
import io
import json
import logging
import os
import quopri
import smtplib
import stat
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SERVICE_DIR = ROOT / 'services/ocr'
sys.path.insert(0, str(SERVICE_DIR))
import connectors  # noqa: E402
from connectors import (  # noqa: E402
    base,
    caldav_cal,
    gcal,
    gcontacts,
    gmail,
    google_oauth,
    imap_mail,
    loader,
    mailtext,
    weather,
)
from connectors import ConnectorError, MailQuery  # noqa: E402

_spec = importlib.util.spec_from_file_location('connect_accounts', ROOT / 'scripts/hardware/connect_accounts.py')
connect_accounts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(connect_accounts)

IMAP = imap_mail.imaplib
TZ = base.zone('Europe/Istanbul')
UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 12, 16, 7, 0, tzinfo=UTC)  # İstanbul 10:00
ACCESS = 'ya29.access-SECRET-1111'
NEW_ACCESS = 'ya29.access-SECRET-2222'
REFRESH = '1//refresh-SECRET-3333'
CLIENT_SECRET = 'GOCSPX-client-SECRET-4444'
IMAP_PW = 'imap-SECRET-pw-5555'
DAV_PW = 'dav-SECRET-pw-6666'
SECRETS = (ACCESS, NEW_ACCESS, REFRESH, CLIENT_SECRET, IMAP_PW, DAV_PW)
CLIENT_ID = '1234-abc.apps.googleusercontent.com'
CLIENT_DOC = {'installed': {'client_id': CLIENT_ID, 'project_id': 'rehber', 'client_secret': CLIENT_SECRET,
                            'auth_uri': 'https://evil.example/auth', 'token_uri': 'https://evil.example/token',
                            'redirect_uris': ['http://localhost']}}
GMAIL = 'https://gmail.googleapis.com/gmail/v1/users/me'
CAL = 'https://www.googleapis.com/calendar/v3/calendars/primary/events'
PEOPLE = 'https://people.googleapis.com/v1/people:searchContacts'
DAV = 'https://dav.example.org/cal/ben/personal/'


class Clock:
    def __init__(self, when=NOW):
        self.t = when.timestamp()

    def __call__(self):
        return self.t


class Call:
    def __init__(self, method, url, headers, body, timeout):
        self.method, self.url, self.headers, self.body, self.timeout = method, url, headers, body, timeout

    @property
    def base(self):
        return self.url.split('?')[0]

    @property
    def query(self):
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.url).query, keep_blank_values=True)

    def json(self):
        return json.loads(self.body.decode('utf-8'))

    def form(self):
        return dict(urllib.parse.parse_qsl(self.body.decode('ascii')))


class FakeHttp:
    """Adres (sorgu dizgisi hariç) ve yönteme göre cevap verir; `once` cevaplar bir kez kullanılır."""

    def __init__(self):
        self.routes = []
        self.calls = []

    def add(self, method, url, status=200, body=b'', headers=None, once=False):
        self.routes.append({'method': method, 'url': url, 'status': status, 'body': body,
                            'headers': headers or {}, 'once': once})
        return self

    def __call__(self, method, url, headers, body, timeout):
        call = Call(method, url, dict(headers or {}), body, timeout)
        self.calls.append(call)
        assert timeout <= 10, timeout
        for route in self.routes:
            if route['method'] == method and route['url'] in (call.base, '*'):
                if route['once']:
                    self.routes.remove(route)
                answer = route['body']
                if callable(answer):
                    answer = answer(call)
                if isinstance(answer, BaseException):
                    raise answer
                if isinstance(answer, (dict, list)):
                    answer = json.dumps(answer, ensure_ascii=False).encode('utf-8')
                elif isinstance(answer, str):
                    answer = answer.encode('utf-8')
                return route['status'], {k.lower(): v for k, v in route['headers'].items()}, answer
        raise AssertionError(f'unexpected request {method} {call.base}')

    def find(self, method, url):
        return [call for call in self.calls if call.method == method and call.base == url]


def b64url(data):
    return base64.urlsafe_b64encode(data).decode('ascii').rstrip('=')


def write_google(config_dir, scope=' '.join(google_oauth.SCOPES), expires_at=None):
    base.write_private(Path(config_dir) / google_oauth.CLIENT_FILE, json.dumps(CLIENT_DOC))
    base.write_private(Path(config_dir) / google_oauth.TOKEN_FILE, json.dumps({
        'access_token': ACCESS, 'refresh_token': REFRESH, 'scope': scope, 'token_type': 'Bearer',
        'expires_at': NOW.timestamp() + 3600 if expires_at is None else expires_at}))


def google_auth(config_dir, http, **kwargs):
    write_google(config_dir, **kwargs)
    return google_oauth.GoogleAuth(config_dir, http=http, clock=Clock())


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name) / 'baglanti'
        self.addCleanup(self._tmp.cleanup)


def mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


# --- Ortak parçalar ------------------------------------------------------------------------------------
class ErrorMapping(unittest.TestCase):
    def test_status_kinds(self):
        expected = {401: 'auth', 403: 'auth', 404: 'not_found', 410: 'not_found', 429: 'rate_limited',
                    500: 'network', 502: 'network', 503: 'network', 302: 'network', 400: 'bad_request',
                    409: 'bad_request', 422: 'bad_request'}
        for status, kind in expected.items():
            self.assertEqual(base.status_kind(status), kind, status)
            with self.assertRaises(ConnectorError) as caught:
                base.raise_for_status(status, 'Test')
            self.assertEqual(caught.exception.kind, kind)
        base.raise_for_status(204)

    def test_error_kind_is_checked_and_speech_is_turkish(self):
        with self.assertRaises(ValueError):
            ConnectorError('boom')
        error = ConnectorError('auth', 'Gmail HTTP 401\nsecond line')
        self.assertEqual(str(error), 'auth: Gmail HTTP 401 second line')
        self.assertIn('yeniden kurmak', error.speech)
        self.assertEqual(set(base.SPEECH), set(connectors.KINDS))

    def test_urllib_http_maps_network_failures_and_clamps_timeout(self):
        seen = {}

        class Opener:
            def __init__(self, exc):
                self.exc = exc

            def open(self, req, timeout):
                seen['timeout'] = timeout
                seen['url'] = req.full_url
                raise self.exc

        with patch.object(base, '_opener', lambda: Opener(urllib.error.URLError('down'))):
            with self.assertRaises(ConnectorError) as caught:
                base.urllib_http('GET', 'https://example.org/x?q=gizli-arama', {}, None, 60)
        self.assertEqual(caught.exception.kind, 'network')
        self.assertNotIn('gizli-arama', str(caught.exception))
        self.assertEqual(seen['timeout'], 10.0)
        with patch.object(base, '_opener', lambda: Opener(TimeoutError('slow'))):
            with self.assertRaises(ConnectorError) as caught:
                base.urllib_http('GET', 'https://example.org/', {}, None, 5)
        self.assertEqual(caught.exception.kind, 'network')
        self.assertEqual(seen['timeout'], 5.0)
        error = urllib.error.HTTPError('https://example.org/', 404, 'Not Found', {'X-A': '1'}, io.BytesIO(b'{"e":1}'))
        with patch.object(base, '_opener', lambda: Opener(error)):
            status, headers, body = base.urllib_http('GET', 'https://example.org/', {}, None, 5)
        self.assertEqual((status, headers, body), (404, {'x-a': '1'}, b'{"e":1}'))

    def test_only_https_or_loopback(self):
        for url in ('http://example.org/', 'ftp://example.org/', 'file:///etc/passwd', 'https:///nohost', ''):
            with self.assertRaises(ConnectorError) as caught:
                base.urllib_http('GET', url, {}, None, 5)
            self.assertEqual(caught.exception.kind, 'bad_request', url)
        base.check_url('http://127.0.0.1:5232/ben/')
        base.check_url('https://dav.example.org/')

    def test_redirects_are_not_followed(self):
        handler = base._NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, 'Found', {}, 'https://elsewhere.example/'))

    def test_clean_address(self):
        self.assertEqual(base.clean_address(' ali@example.org '), 'ali@example.org')
        self.assertEqual(base.clean_address('Ayşe Yılmaz <ayse@example.org>'), '"Ayşe Yılmaz" <ayse@example.org>')
        for bad in ('', 'ali', 'ali@', 'a@b.com, c@d.com', 'a@b.com\nBcc: x@y.com', 'a@b.com\r\n', 'x' * 400):
            with self.assertRaises(ConnectorError, msg=bad) as caught:
                base.clean_address(bad)
            self.assertEqual(caught.exception.kind, 'bad_request')

    def test_secret_never_shows(self):
        secret = base.Secret(IMAP_PW)
        self.assertNotIn(IMAP_PW, repr(secret) + str(secret) + f'{secret}' + repr([secret]))
        self.assertEqual(secret.reveal(), IMAP_PW)
        import pickle
        with self.assertRaises(TypeError):
            pickle.dumps(secret)

    def test_enabled_parsing(self):
        self.assertEqual(base.parse_enabled('weather, MAIL ,x'), ('mail', 'weather'))
        self.assertEqual(base.enabled_from_env({'REHBER_CONNECTORS': ''}), ())
        self.assertEqual(base.enabled_from_env({'REHBER_CONNECTORS': 'mail,calendar,contacts,weather'}),
                         base.SERVICES)
        self.assertEqual(base.default_config_dir({'REHBER_CONNECTOR_DIR': '/srv/b'}), Path('/srv/b'))
        self.assertEqual(base.default_config_dir({}), Path(os.path.expanduser('~/.local/share/rehber-baglanti')))


class SecretFiles(TempDirTest):
    def test_private_write_is_0600_in_a_0700_dir(self):
        path = base.write_private(self.dir / 'imap_password', IMAP_PW + '\n')
        self.assertEqual(mode(path), 0o600)
        self.assertEqual(mode(self.dir), 0o700)
        self.assertEqual(base.read_password(path).reveal(), IMAP_PW)
        self.assertEqual([p.name for p in self.dir.iterdir()], ['imap_password'])  # geçici dosya kalmadı

    def test_existing_shared_folder_is_refused_not_chmodded(self):
        self.dir.mkdir(mode=0o755)
        os.chmod(self.dir, 0o755)
        with self.assertRaises(ConnectorError) as caught:
            base.write_private(self.dir / 'x', 'y')
        self.assertEqual(caught.exception.kind, 'not_configured')
        self.assertIn('private', str(caught.exception))
        self.assertEqual(mode(self.dir), 0o755)  # başkasının klasörüne dokunulmadı
        self.assertEqual(list(self.dir.iterdir()), [])
        os.chmod(self.dir, 0o700)
        base.write_private(self.dir / 'x', 'y')
        self.assertEqual(mode(self.dir), 0o700)
        plain_file = Path(self._tmp.name) / 'dosya'
        plain_file.write_text('x')
        with self.assertRaises(ConnectorError):
            base.ensure_private_dir(plain_file)

    def test_new_folder_is_0700_whatever_the_umask(self):
        old = os.umask(0)
        try:
            base.write_private(self.dir / 'derin' / 'x', 'y')
        finally:
            os.umask(old)
        self.assertEqual(mode(self.dir / 'derin'), 0o700)
        self.assertEqual(mode(self.dir / 'derin' / 'x'), 0o600)

    def test_loading_from_a_shared_folder_is_refused(self):
        base.save_config(self.dir, {'weather': {'place': 'Ankara', 'lat': 39.9, 'lon': 32.8}})
        os.chmod(self.dir, 0o750)
        with self.assertLogs('rehber.connectors', 'WARNING'):
            self.assertEqual(connectors.load_connectors(self.dir, http=FakeHttp()), {})
        rows = connectors.status_report(self.dir)
        self.assertFalse(any(row['ready'] for row in rows))
        self.assertIn('private', rows[0]['detail'])
        out = io.StringIO()
        connect_accounts.main(['--dir', str(self.dir), 'status'], out=out)
        self.assertIn('başkalarına açık', out.getvalue())
        self.assertEqual(mode(self.dir), 0o750)
        os.chmod(self.dir, 0o700)
        self.assertEqual(list(connectors.load_connectors(self.dir, http=FakeHttp())), ['weather'])

    def test_readable_by_others_or_symlink_is_refused(self):
        path = self.dir / 'caldav_password'
        base.write_private(path, DAV_PW)
        os.chmod(path, 0o644)
        with self.assertRaises(ConnectorError) as caught:
            base.read_private(path)
        self.assertEqual(caught.exception.kind, 'not_configured')
        self.assertIn('chmod 600', str(caught.exception))
        self.assertNotIn(DAV_PW, str(caught.exception))
        os.chmod(path, 0o600)
        link = self.dir / 'link'
        link.symlink_to(path)
        with self.assertRaises(ConnectorError):
            base.read_private(link)
        with self.assertRaises(ConnectorError) as caught:
            base.read_private(self.dir / 'missing')
        self.assertEqual(caught.exception.kind, 'not_configured')

    def test_config_refuses_secrets_and_is_private(self):
        with self.assertRaises(ValueError):
            base.save_config(self.dir, {'mail': {'backend': 'imap', 'password': 'x'}})
        with self.assertRaises(ValueError):
            base.update_config(self.dir, 'calendar', {'url': 'https://a/', 'api_key': 'x'})
        base.save_config(self.dir, {'weather': {'place': 'Ankara'}})
        self.assertEqual(mode(self.dir / 'connectors.json'), 0o600)
        base.update_config(self.dir, 'weather', {'lat': 39.9, 'lon': 32.8})
        self.assertEqual(base.load_config(self.dir)['weather'], {'place': 'Ankara', 'lat': 39.9, 'lon': 32.8})
        base.update_config(self.dir, 'weather', {'place': 'İzmir'}, merge=False)
        self.assertEqual(base.load_config(self.dir)['weather'], {'place': 'İzmir'})
        base.update_config(self.dir, 'weather', remove=True)
        self.assertEqual(base.load_config(self.dir), {})


# --- Yükleme ---------------------------------------------------------------------------------------------
class Loading(TempDirTest):
    def test_missing_dir_or_nothing_enabled(self):
        self.assertEqual(connectors.load_connectors(self.dir / 'yok'), {})
        base.save_config(self.dir, {'weather': {'place': 'Ankara', 'lat': 39.9, 'lon': 32.8}})
        self.assertEqual(connectors.load_connectors(self.dir, enabled=()), {})
        self.assertEqual(connectors.load_connectors(self.dir, enabled=''), {})

    def test_default_dir_comes_from_environment(self):
        base.save_config(self.dir, {'weather': {'place': 'Ankara', 'lat': 39.9, 'lon': 32.8}})
        with patch.dict(os.environ, {'REHBER_CONNECTOR_DIR': str(self.dir)}):
            self.assertEqual(list(connectors.load_connectors(http=FakeHttp())), ['weather'])

    def test_partial_config_gives_only_configured_connectors(self):
        base.save_config(self.dir, {
            'mail': {'backend': 'imap', 'host': 'imap.example.org', 'user': 'ben@example.org'},  # şifre dosyası yok
            'calendar': {'backend': 'caldav', 'url': DAV},  # kullanıcı yok
            'contacts': {'backend': 'google'},  # belirteç yok
            'weather': {'place': 'Ankara', 'lat': 39.93, 'lon': 32.86},
        })
        with self.assertLogs('rehber.connectors', 'INFO') as logs:
            found = connectors.load_connectors(self.dir, http=FakeHttp(), clock=Clock())
        self.assertEqual(list(found), ['weather'])
        self.assertIsInstance(found['weather'], connectors.Weather)
        self.assertTrue(any('mail' in line and 'not_configured' in line for line in logs.output))

    def test_every_backend_and_enabled_filter(self):
        write_google(self.dir)
        base.write_private(self.dir / 'imap_password', IMAP_PW)
        base.save_config(self.dir, {
            'mail': {'backend': 'imap', 'host': 'imap.example.org', 'user': 'ben@example.org'},
            'calendar': {'backend': 'google'}, 'contacts': {'backend': 'google'},
            'weather': {'place': 'Ankara', 'lat': 39.93, 'lon': 32.86}, 'timezone': 'Europe/Istanbul'})
        found = connectors.load_connectors(self.dir, http=FakeHttp(), clock=Clock())
        self.assertEqual(sorted(found), ['calendar', 'contacts', 'mail', 'weather'])
        self.assertIsInstance(found['mail'], imap_mail.ImapMail)
        self.assertIsInstance(found['calendar'], gcal.GoogleCalendar)
        for key, protocol in (('mail', connectors.Mail), ('calendar', connectors.Calendar),
                              ('contacts', connectors.Contacts), ('weather', connectors.Weather)):
            self.assertIsInstance(found[key], protocol)
        self.assertEqual(sorted(connectors.load_connectors(self.dir, enabled='mail,weather', http=FakeHttp())),
                         ['mail', 'weather'])
        base.update_config(self.dir, 'mail', {'backend': 'google'}, merge=False)
        base.write_private(self.dir / 'caldav_password', DAV_PW)
        base.update_config(self.dir, 'calendar', {'backend': 'caldav', 'url': DAV, 'user': 'ben'}, merge=False)
        found = connectors.load_connectors(self.dir, http=FakeHttp())
        self.assertIsInstance(found['mail'], gmail.GmailMail)
        self.assertIsInstance(found['calendar'], caldav_cal.CalDavCalendar)

    def test_google_scopes_limit_connectors(self):
        write_google(self.dir, scope=google_oauth.CALENDAR_EVENTS)
        base.save_config(self.dir, {'mail': {'backend': 'google'}, 'calendar': {'backend': 'google'},
                                    'contacts': {'backend': 'google'}})
        self.assertEqual(list(connectors.load_connectors(self.dir, http=FakeHttp())), ['calendar'])

    def test_unknown_backend_and_damaged_json(self):
        base.save_config(self.dir, {'mail': {'backend': 'pop3'}, 'calendar': 'google'})
        self.assertEqual(connectors.load_connectors(self.dir, http=FakeHttp()), {})
        (self.dir / 'connectors.json').write_text('{"mail": {"backend": "imap", "x": ' + IMAP_PW)
        with self.assertLogs('rehber.connectors', 'WARNING') as logs:
            self.assertEqual(connectors.load_connectors(self.dir, http=FakeHttp()), {})
        self.assertNotIn(IMAP_PW, '\n'.join(logs.output))

    def test_secrets_never_in_repr_str_errors_or_logs(self):
        write_google(self.dir, expires_at=0)
        base.write_private(self.dir / 'imap_password', IMAP_PW)
        base.write_private(self.dir / 'caldav_password', DAV_PW)
        base.save_config(self.dir, {
            'mail': {'backend': 'imap', 'host': 'imap.example.org', 'user': 'ben@example.org'},
            'calendar': {'backend': 'caldav', 'url': DAV, 'user': 'ben'}, 'contacts': {'backend': 'google'},
            'weather': {'place': 'Ankara', 'lat': 39.93, 'lon': 32.86}})
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 400, {'error': 'invalid_grant'})
        http.add('REPORT', DAV, 401, 'Unauthorized')
        records = []

        class Keep(logging.Handler):
            def emit(self, record):
                records.append(self.format(record))

        handler = Keep(logging.DEBUG)
        root = logging.getLogger()
        root.addHandler(handler)
        old = root.level
        root.setLevel(logging.DEBUG)
        try:
            found = connectors.load_connectors(self.dir, http=http, clock=Clock())
            seen = [repr(found), str(found)] + [repr(vars(c)) for c in found.values()]
            seen.append(repr(found['contacts']._auth.__dict__))
            with self.assertRaises(ConnectorError) as caught:
                found['contacts'].find('Ayşe')
            seen.append(str(caught.exception))
            self.assertEqual(caught.exception.kind, 'auth')
            with self.assertRaises(ConnectorError) as caught:
                found['calendar'].events(NOW, NOW + datetime.timedelta(days=1))
            seen.append(str(caught.exception))
            self.assertEqual(caught.exception.kind, 'auth')
            with patch.object(IMAP, 'IMAP4_SSL', FakeIMAP), use_server(FakeImapServer(password='başka')):
                with self.assertRaises(ConnectorError) as caught:
                    found['mail'].unread_count()
            seen.append(str(caught.exception))
            self.assertEqual(caught.exception.kind, 'auth')
            seen.extend(str(row) for row in connectors.status_report(self.dir))
        finally:
            root.removeHandler(handler)
            root.setLevel(old)
        blob = '\n'.join(seen + records)
        for secret in SECRETS:
            self.assertNotIn(secret, blob)
        self.assertNotIn('connectors.json', ''.join(p.name for p in self.dir.iterdir() if p.name.startswith('.')))


# --- Google OAuth ----------------------------------------------------------------------------------------
class OAuth(TempDirTest):
    def test_pkce_rfc7636_vector_and_pairs(self):
        self.assertEqual(google_oauth.code_challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),
                         'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM')
        verifier, challenge = google_oauth.pkce_pair()
        self.assertTrue(43 <= len(verifier) <= 128)
        self.assertRegex(verifier, r'^[A-Za-z0-9_-]+$')
        self.assertEqual(challenge, google_oauth.code_challenge(verifier))
        self.assertNotIn('=', challenge)
        self.assertNotEqual(google_oauth.pkce_pair()[0], verifier)

    def test_client_file_must_be_installed_type(self):
        source = Path(self._tmp.name) / 'client_secret_web.json'
        source.write_text(json.dumps({'web': CLIENT_DOC['installed']}))
        with self.assertRaises(ConnectorError) as caught:
            google_oauth.install_client_file(source, self.dir)
        self.assertIn('Desktop', str(caught.exception))
        source.write_text(json.dumps(CLIENT_DOC))
        path = google_oauth.install_client_file(source, self.dir)
        self.assertEqual(mode(path), 0o600)
        self.assertEqual(mode(self.dir), 0o700)
        client = google_oauth.load_client(self.dir)
        self.assertEqual(client['client_id'], CLIENT_ID)
        self.assertNotIn(CLIENT_SECRET, repr(client))

    def _browser(self, visits, statuses, threads):
        """Sahte tarayıcı: Google'ın yapacağı gibi geri dönüş adresine `visits` sırasıyla gider."""
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        seen = {}

        def browser(url):
            query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
            seen.update(query, url=url)
            self.assertNotEqual(urllib.parse.urlsplit(query['redirect_uri']).port, 8090)

            def visit():
                for make in visits:
                    target = query['redirect_uri'] + '/?' + urllib.parse.urlencode(make(query))
                    try:
                        with opener.open(target, timeout=5) as resp:
                            statuses.append((resp.status, resp.read().decode('utf-8')))
                    except urllib.error.HTTPError as error:
                        statuses.append((error.code, error.read().decode('utf-8')))
                        error.close()

            thread = threading.Thread(target=visit)
            thread.start()
            threads.append(thread)
        return browser, seen

    def test_loopback_flow_refuses_wrong_state_then_saves_token(self):
        write_google(self.dir)
        os.unlink(self.dir / google_oauth.TOKEN_FILE)
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 200, {
            'access_token': ACCESS, 'refresh_token': REFRESH, 'expires_in': 3599, 'token_type': 'Bearer',
            'scope': ' '.join(google_oauth.SCOPES)})
        statuses, threads = [], []
        browser, seen = self._browser([
            lambda q: {'code': 'SALDIRGAN-KODU', 'state': 'yanlis-durum'},
            lambda q: {'code': 'GERCEK-KOD', 'state': q['state'], 'scope': ' '.join(google_oauth.SCOPES)},
        ], statuses, threads)
        out = io.StringIO()
        record = google_oauth.run_consent_flow(self.dir, http=http, open_browser=browser, timeout=20, out=out,
                                               clock=Clock())
        for thread in threads:
            thread.join(5)
        self.assertEqual([s for s, _ in statuses], [400, 200])
        self.assertIn('reddedildi', statuses[0][1])
        self.assertIn('Bağlantı tamam', statuses[1][1])
        self.assertTrue(seen['url'].startswith(google_oauth.AUTH_URL + '?'))
        self.assertEqual(seen['client_id'], CLIENT_ID)
        self.assertEqual(seen['code_challenge_method'], 'S256')
        self.assertEqual(seen['access_type'], 'offline')
        self.assertEqual(set(seen['scope'].split()), set(google_oauth.SCOPES))
        self.assertRegex(seen['redirect_uri'], r'^http://127\.0\.0\.1:\d+$')
        (token_call,) = http.calls
        self.assertEqual(token_call.url, google_oauth.TOKEN_URL)  # istemci dosyasındaki token_uri değil
        form = token_call.form()
        self.assertEqual(form['code'], 'GERCEK-KOD')
        self.assertEqual(form['grant_type'], 'authorization_code')
        self.assertEqual(form['redirect_uri'], seen['redirect_uri'])
        self.assertEqual(google_oauth.code_challenge(form['code_verifier']), seen['code_challenge'])
        self.assertEqual(form['client_secret'], CLIENT_SECRET)
        self.assertEqual(record['expires_at'], int(NOW.timestamp()) + 3599)
        token_path = self.dir / google_oauth.TOKEN_FILE
        self.assertEqual(mode(token_path), 0o600)
        self.assertEqual(mode(self.dir), 0o700)
        self.assertEqual(json.loads(token_path.read_text())['refresh_token'], REFRESH)
        self.assertNotIn(ACCESS, out.getvalue())
        self.assertNotIn('GERCEK-KOD', out.getvalue())

    def test_other_paths_and_missing_code_do_not_finish_the_flow(self):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        statuses = []
        with google_oauth.LoopbackReceiver() as receiver:
            def visit():
                for path in ('/favicon.ico', f'/?state={receiver.state}', f'/?code=K&state={receiver.state}'):
                    try:
                        with opener.open(receiver.redirect_uri + path, timeout=5) as resp:
                            statuses.append(resp.status)
                    except urllib.error.HTTPError as error:
                        statuses.append(error.code)
                        error.close()
            thread = threading.Thread(target=visit)
            thread.start()
            self.assertEqual(receiver.wait(timeout=20), 'K')
            thread.join(5)
        self.assertEqual(statuses, [404, 400, 200])

    def test_denied_consent_and_missing_refresh_token(self):
        write_google(self.dir)
        statuses, threads = [], []
        browser, _seen = self._browser([lambda q: {'error': 'access_denied', 'state': q['state']}], statuses,
                                       threads)
        with self.assertRaises(ConnectorError) as caught:
            google_oauth.run_consent_flow(self.dir, http=FakeHttp(), open_browser=browser, timeout=20)
        for thread in threads:
            thread.join(5)
        self.assertEqual(caught.exception.kind, 'auth')
        self.assertIn('access_denied', str(caught.exception))
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 200, {'access_token': ACCESS, 'expires_in': 3600})
        with self.assertRaises(ConnectorError) as caught:
            google_oauth.exchange_code(google_oauth.load_client(self.dir), 'k', 'v' * 43, 'http://127.0.0.1:1', http)
        self.assertEqual(caught.exception.kind, 'auth')

    def test_receiver_times_out_without_answer(self):
        ticks = iter([0.0, 0.1, 999.0])
        with google_oauth.LoopbackReceiver() as receiver:
            with self.assertRaises(ConnectorError) as caught:
                receiver.wait(timeout=1, clock=lambda: next(ticks))
        self.assertEqual(caught.exception.kind, 'auth')

    def test_refresh_on_expiry_saves_new_token(self):
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 200, {
            'access_token': NEW_ACCESS, 'expires_in': 3600, 'token_type': 'Bearer'})
        http.add('GET', f'{GMAIL}/labels/INBOX', 200, {'messagesUnread': 4})
        auth = google_auth(self.dir, http, expires_at=NOW.timestamp() + 30)  # 60 s payından az kaldı
        self.assertEqual(gmail.GmailMail(auth, TZ).unread_count(), 4)
        refresh_call, api_call = http.calls
        self.assertEqual(refresh_call.form()['grant_type'], 'refresh_token')
        self.assertEqual(refresh_call.form()['refresh_token'], REFRESH)
        self.assertEqual(api_call.headers['Authorization'], f'Bearer {NEW_ACCESS}')
        saved = json.loads((self.dir / google_oauth.TOKEN_FILE).read_text())
        self.assertEqual((saved['access_token'], saved['refresh_token']), (NEW_ACCESS, REFRESH))
        self.assertEqual(saved['scope'], ' '.join(sorted(google_oauth.SCOPES)))
        self.assertEqual(mode(self.dir / google_oauth.TOKEN_FILE), 0o600)

    def test_401_refreshes_once_and_retries(self):
        http = FakeHttp().add('GET', f'{GMAIL}/labels/INBOX', 401, {'error': {'code': 401}}, once=True)
        http.add('POST', google_oauth.TOKEN_URL, 200, {'access_token': NEW_ACCESS, 'expires_in': 3600})
        http.add('GET', f'{GMAIL}/labels/INBOX', 200, {'messagesUnread': 1})
        auth = google_auth(self.dir, http)
        self.assertEqual(gmail.GmailMail(auth, TZ).unread_count(), 1)
        self.assertEqual([c.method for c in http.calls], ['GET', 'POST', 'GET'])
        http = FakeHttp().add('GET', f'{GMAIL}/labels/INBOX', 401, {})
        http.add('POST', google_oauth.TOKEN_URL, 200, {'access_token': NEW_ACCESS, 'expires_in': 3600})
        with self.assertRaises(ConnectorError) as caught:
            gmail.GmailMail(google_auth(self.dir, http), TZ).unread_count()
        self.assertEqual(caught.exception.kind, 'auth')
        self.assertEqual(len(http.find('GET', f'{GMAIL}/labels/INBOX')), 2)

    def test_refused_refresh_is_auth_without_secrets(self):
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 400, {'error': 'invalid_grant'})
        auth = google_auth(self.dir, http, expires_at=0)
        with self.assertRaises(ConnectorError) as caught:
            auth.access_token()
        self.assertEqual(caught.exception.kind, 'auth')
        self.assertIn('connect_accounts.py google', str(caught.exception))
        for secret in SECRETS:
            self.assertNotIn(secret, str(caught.exception) + repr(auth))

    def test_revoke_posts_token_in_body_and_deletes_it(self):
        write_google(self.dir)
        http = FakeHttp().add('POST', google_oauth.REVOKE_URL, 200, b'')
        self.assertTrue(google_oauth.revoke(self.dir, http))
        (call,) = http.calls
        self.assertEqual(call.url, google_oauth.REVOKE_URL)  # belirteç adreste değil, gövdede
        self.assertEqual(call.form(), {'token': REFRESH})
        self.assertFalse((self.dir / google_oauth.TOKEN_FILE).exists())
        write_google(self.dir)
        http = FakeHttp().add('POST', google_oauth.REVOKE_URL, 200, ConnectorError('network', 'down'))
        self.assertFalse(google_oauth.revoke(self.dir, http))
        self.assertFalse((self.dir / google_oauth.TOKEN_FILE).exists())

    def test_google_error_reasons(self):
        def body(reason, status=''):
            return json.dumps({'error': {'code': 403, 'status': status, 'errors': [{'reason': reason}]}}).encode()
        self.assertEqual(google_oauth.google_error(403, body('rateLimitExceeded'), 'Gmail').kind, 'rate_limited')
        self.assertEqual(google_oauth.google_error(429, b'', 'Gmail').kind, 'rate_limited')
        disabled = google_oauth.google_error(403, body('accessNotConfigured'), 'Contacts')
        self.assertEqual(disabled.kind, 'not_configured')
        self.assertIn('not enabled', str(disabled))
        self.assertEqual(google_oauth.google_error(403, body('', 'PERMISSION_DENIED'), 'Gmail').kind, 'auth')
        self.assertEqual(google_oauth.google_error(403, body('insufficientPermissions'), 'Gmail').kind, 'auth')
        self.assertEqual(google_oauth.google_error(404, b'not json', 'Gmail').kind, 'not_found')
        self.assertEqual(google_oauth.google_error(503, b'', 'Gmail').kind, 'network')


# --- Gmail -----------------------------------------------------------------------------------------------
def gmail_meta(msg_id, sender, subject, labels, snippet='', minutes_ago=5, extra=None):
    headers = [{'name': 'From', 'value': sender}, {'name': 'Subject', 'value': subject},
               {'name': 'Date', 'value': 'Wed, 16 Dec 2026 09:00:00 +0300'}] + (extra or [])
    return {'id': msg_id, 'threadId': f't-{msg_id}', 'labelIds': labels, 'snippet': snippet,
            'internalDate': str(int((NOW.timestamp() - minutes_ago * 60) * 1000)), 'payload': {'headers': headers}}


class Gmail(TempDirTest):
    def mail(self, http):
        return gmail.GmailMail(google_auth(self.dir, http), TZ, Clock())

    def test_unread_count_and_list_with_turkish_headers(self):
        http = FakeHttp().add('GET', f'{GMAIL}/labels/INBOX', 200, {'id': 'INBOX', 'messagesUnread': 7})
        http.add('GET', f'{GMAIL}/messages', 200, {'messages': [{'id': 'm1'}, {'id': 'm2'}, {'id': 'm3'}]})
        http.add('GET', f'{GMAIL}/messages/m1', 200, gmail_meta(
            'm1', '=?UTF-8?B?QWxpIFZlbGk=?= <ali@example.org>', '=?UTF-8?Q?Toplant=C4=B1_yar=C4=B1n?=',
            ['INBOX', 'UNREAD'], 'Ali&#39;nin notu: saat &quot;üç&quot;'))
        http.add('GET', f'{GMAIL}/messages/m2', 404, {'error': {'code': 404}})  # arada silinmiş
        http.add('GET', f'{GMAIL}/messages/m3', 200, gmail_meta(
            'm3', 'Ayşe Yılmaz <ayse@example.org>', 'İlaç', ['INBOX'], minutes_ago=60))
        mail = self.mail(http)
        self.assertEqual(mail.unread_count(), 7)
        found = mail.list(MailQuery(limit=5))
        self.assertEqual([m.id for m in found], ['m1', 'm3'])
        first = found[0]
        self.assertEqual((first.sender_name, first.sender_addr), ('Ali Veli', 'ali@example.org'))
        self.assertEqual(first.subject, 'Toplantı yarın')
        self.assertEqual(first.snippet, 'Ali\'nin notu: saat "üç"')
        self.assertTrue(first.unread)
        self.assertFalse(found[1].unread)
        self.assertEqual(found[1].sender_name, 'Ayşe Yılmaz')
        self.assertEqual(first.date, NOW.astimezone(TZ) - datetime.timedelta(minutes=5))
        self.assertEqual(first.date.utcoffset(), datetime.timedelta(hours=3))
        (listing,) = http.find('GET', f'{GMAIL}/messages')
        self.assertEqual(listing.query, {'maxResults': ['5'], 'labelIds': ['INBOX'], 'fields': ['messages/id']})
        meta_call = http.find('GET', f'{GMAIL}/messages/m1')[0]
        self.assertEqual(meta_call.query['format'], ['metadata'])
        self.assertEqual(meta_call.query['fields'], [gmail.META_FIELDS])
        self.assertEqual(meta_call.query['metadataHeaders'], ['From', 'Subject', 'Date'])
        self.assertEqual(meta_call.headers['Authorization'], f'Bearer {ACCESS}')

    def test_query_building(self):
        self.assertEqual(gmail.build_query(MailQuery()), ('', ['INBOX']))
        self.assertEqual(gmail.build_query(MailQuery(unread_only=True)), ('is:unread', ['INBOX']))
        self.assertEqual(gmail.build_query(MailQuery(from_text='Ali Veli', text='fatura')),
                         ('from:"Ali Veli" fatura -in:sent', []))
        q, labels = gmail.build_query(MailQuery(unread_only=True, from_text='Ali") OR (x', text='-kötü "elektrik" f'))
        self.assertEqual(q, 'is:unread from:"Ali OR x" elektrik f -in:sent')
        self.assertEqual(labels, [])
        http = FakeHttp().add('GET', f'{GMAIL}/messages', 200, {'resultSizeEstimate': 0})
        self.assertEqual(self.mail(http).list(MailQuery(text='fatura', limit=99)), [])
        self.assertEqual(http.calls[0].query['maxResults'], ['10'])
        self.assertEqual(http.calls[0].query['q'], ['fatura -in:sent'])

    def test_metadata_calls_never_exceed_the_limit(self):
        http = FakeHttp().add('GET', f'{GMAIL}/messages', 200, {'messages': [{'id': f'm{i}'} for i in range(8)]})
        for i in range(8):
            http.add('GET', f'{GMAIL}/messages/m{i}', 200, gmail_meta(f'm{i}', 'A <a@b.org>', 'Konu', ['INBOX']))
        found = self.mail(http).list(MailQuery(limit=3))
        self.assertEqual([m.id for m in found], ['m0', 'm1', 'm2'])
        self.assertEqual(len(http.calls), 1 + 3)  # liste + en çok `limit` ayrıntı
        http.calls.clear()
        self.assertEqual(len(self.mail(http).list()), 5)  # varsayılan 5
        self.assertEqual(len(http.calls), 1 + 5)
        self.assertTrue(all(call.timeout <= 10 for call in http.calls))

    def test_search_skips_drafts_and_invisible_filler(self):
        http = FakeHttp().add('GET', f'{GMAIL}/messages', 200, {'messages': [{'id': 'd1'}, {'id': 'm1'}]})
        http.add('GET', f'{GMAIL}/messages/d1', 200,
                 gmail_meta('d1', 'Ben <ben@gmail.com>', 'Taslak fatura', ['DRAFT']))
        http.add('GET', f'{GMAIL}/messages/m1', 200, gmail_meta(
            'm1', 'Banka <b@example.org>', 'Fatura', ['CATEGORY_UPDATES'], 'Ekstreniz\u200c\u034f hazır\u00ad'))
        found = self.mail(http).list(MailQuery(text='fatura'))
        self.assertEqual([m.id for m in found], ['m1'])
        self.assertEqual(found[0].snippet, 'Ekstreniz hazır')

    def _full(self, payload):
        return {'id': 'm1', 'threadId': 't1', 'payload': payload}

    def test_body_prefers_plain_text_and_trims_quotes(self):
        plain = ('Merhaba Ayşe,\nYarın saat üçte görüşelim. Çiçekleri unutma.\n\n'
                 '16 Ara 2026 Çar, 10:00 tarihinde Ayşe Yılmaz <ayse@example.org> şunu yazdı:\n'
                 '> Ne zaman buluşalım?\n')
        payload = {'mimeType': 'multipart/mixed', 'parts': [
            {'mimeType': 'multipart/alternative', 'parts': [
                {'mimeType': 'text/plain', 'headers': [{'name': 'Content-Type', 'value': 'text/plain; charset=UTF-8'},
                                                       {'name': 'Content-Transfer-Encoding', 'value': 'base64'}],
                 'body': {'data': b64url(plain.encode('utf-8'))}},
                {'mimeType': 'text/html', 'headers': [{'name': 'Content-Type', 'value': 'text/html; charset=UTF-8'}],
                 'body': {'data': b64url('<p>HTML sürüm</p>'.encode())}}]},
            {'mimeType': 'text/plain', 'filename': 'ek.txt', 'body': {'attachmentId': 'att1'}}]}
        http = FakeHttp().add('GET', f'{GMAIL}/messages/m1', 200, self._full(payload))
        body = self.mail(http).get_body('m1')
        self.assertEqual(body, 'Merhaba Ayşe,\nYarın saat üçte görüşelim. Çiçekleri unutma.')
        self.assertEqual(http.calls[0].query, {'format': ['full']})

    def test_body_charsets_quoted_printable_and_html(self):
        latin5 = 'Fatura tutarı 250 lira. Son ödeme günü cuma.'.encode('iso-8859-9')
        qp_left = quopri.encodestring('Şimdi gönderiyorum, ılık süt içme.\n'.encode('utf-8') * 3)
        html = ('<html><head><style>p{color:red}</style></head><body><p>Görüşme&nbsp;<b>yarın</b></p>'
                '<script>alert(1)</script><div>Saat 15.00</div>'
                '<div class="gmail_quote">Önceki ileti<blockquote>eski metin</blockquote></div></body></html>')
        cases = [
            ({'mimeType': 'text/plain',
              'headers': [{'name': 'Content-Type', 'value': 'text/plain; charset="iso-8859-9"'}],
              'body': {'data': b64url(latin5)}}, 'Fatura tutarı 250 lira. Son ödeme günü cuma.'),
            ({'mimeType': 'text/plain', 'headers': [
                {'name': 'Content-Type', 'value': 'text/plain; charset=utf-8'},
                {'name': 'Content-Transfer-Encoding', 'value': 'quoted-printable'}],
              'body': {'data': b64url(qp_left)}}, ('Şimdi gönderiyorum, ılık süt içme.\n' * 3).strip()),
            ({'mimeType': 'text/plain', 'headers': [
                {'name': 'Content-Type', 'value': 'text/plain; charset=utf-8'},
                {'name': 'Content-Transfer-Encoding', 'value': 'quoted-printable'}],
              'body': {'data': b64url('İndirim = %50, ödeme 2=2'.encode('utf-8'))}}, 'İndirim = %50, ödeme 2=2'),
            ({'mimeType': 'text/html', 'body': {'data': b64url(html.encode('utf-8'))}}, 'Görüşme yarın\n\nSaat 15.00'),
            ({'mimeType': 'text/plain', 'headers': [{'name': 'Content-Type', 'value': 'text/plain; charset=bogus-9'}],
              'body': {'data': b64url('Doğru metin'.encode('cp1254'))}}, 'Doğru metin'),
        ]
        for payload, expected in cases:
            http = FakeHttp().add('GET', f'{GMAIL}/messages/m1', 200, self._full(payload))
            self.assertEqual(self.mail(http).get_body('m1'), expected)

    def test_large_text_part_from_attachment_and_length_limit(self):
        long_text = ('Uzun bir rapor satırı ğüşiöç. ' * 2000).strip()
        payload = {'mimeType': 'text/plain',
                   'headers': [{'name': 'Content-Type', 'value': 'text/plain; charset=utf-8'}],
                   'body': {'attachmentId': 'big1', 'size': len(long_text)}}
        http = FakeHttp().add('GET', f'{GMAIL}/messages/m1', 200, self._full(payload))
        http.add('GET', f'{GMAIL}/messages/m1/attachments/big1', 200, {'data': b64url(long_text.encode())})
        body = self.mail(http).get_body('m1')
        self.assertLessEqual(len(body), 20000)
        self.assertTrue(body.endswith('…'))
        self.assertTrue(body.startswith('Uzun bir rapor satırı ğüşiöç.'))

    def test_send_new_and_reply(self):
        http = FakeHttp().add('GET', f'{GMAIL}/profile', 200, {'emailAddress': 'ben@gmail.com'})
        http.add('POST', f'{GMAIL}/messages/send', 200, {'id': 'sent1', 'threadId': 't9'})
        http.add('GET', f'{GMAIL}/messages/m7', 200, gmail_meta('m7', 'Ali <ali@example.org>', 'Yarınki toplantı',
                                                                ['INBOX'], extra=[
            {'name': 'Message-ID', 'value': '<orig-7@example.org>'},
            {'name': 'References', 'value': '<root@example.org> <mid@example.org>'}]))
        mail = self.mail(http)
        self.assertEqual(mail.send('Ayşe Yılmaz <ayse@example.org>', 'Gecikme', 'Yarın gelemiyorum, üzgünüm.'),
                         'sent1')
        sent = email.message_from_bytes(base64.urlsafe_b64decode(http.find('POST', f'{GMAIL}/messages/send')[0]
                                                                  .json()['raw']), policy=email.policy.default)
        self.assertEqual(sent['To'], 'Ayşe Yılmaz <ayse@example.org>')
        self.assertEqual(sent['From'], 'ben@gmail.com')
        self.assertEqual(sent['Subject'], 'Gecikme')
        self.assertEqual(sent.get_content().strip(), 'Yarın gelemiyorum, üzgünüm.')
        self.assertIsNone(sent['In-Reply-To'])
        self.assertEqual(mail.send('ali@example.org', '', 'Tamam, geliyorum.', reply_to_id='m7'), 'sent1')
        payload = http.find('POST', f'{GMAIL}/messages/send')[1].json()
        self.assertEqual(payload['threadId'], 't-m7')
        reply = email.message_from_bytes(base64.urlsafe_b64decode(payload['raw']), policy=email.policy.default)
        self.assertEqual(reply['In-Reply-To'], '<orig-7@example.org>')
        self.assertEqual(reply['References'], '<root@example.org> <mid@example.org> <orig-7@example.org>')
        self.assertEqual(reply['Subject'], 'Re: Yarınki toplantı')
        self.assertEqual(len(http.find('GET', f'{GMAIL}/profile')), 1)  # gönderen adresi bir kez sorulur

    def test_send_refuses_bad_input_before_any_request(self):
        http = FakeHttp()
        mail = self.mail(http)
        for to in ('a@b.com, c@d.com', 'a@b.com\r\nBcc: x@evil.example', 'kimse'):
            with self.assertRaises(ConnectorError) as caught:
                mail.send(to, 'Konu', 'Metin')
            self.assertEqual(caught.exception.kind, 'bad_request')
        with self.assertRaises(ConnectorError):
            mail.send('a@b.com', 'Konu', '   ')
        for bad_id in ('../labels', 'a/b', '', 'x' * 200):
            with self.assertRaises(ConnectorError) as caught:
                mail.archive(bad_id)
            self.assertEqual(caught.exception.kind, 'bad_request')
        self.assertEqual(http.calls, [])

    def test_header_injection_in_subject_is_flattened(self):
        http = FakeHttp().add('GET', f'{GMAIL}/profile', 200, {'emailAddress': 'ben@gmail.com'})
        http.add('POST', f'{GMAIL}/messages/send', 200, {'id': 's'})
        self.mail(http).send('ali@example.org', 'Merhaba\r\nBcc: x@evil.example', 'Metin')
        sent = email.message_from_bytes(base64.urlsafe_b64decode(http.calls[-1].json()['raw']),
                                        policy=email.policy.default)
        self.assertIsNone(sent['Bcc'])
        self.assertEqual(sent['Subject'], 'Merhaba Bcc: x@evil.example')

    def test_archive_mark_read_trash(self):
        http = FakeHttp().add('POST', f'{GMAIL}/messages/m1/modify', 200, {'id': 'm1'})
        http.add('POST', f'{GMAIL}/messages/m1/trash', 200, {'id': 'm1'})
        mail = self.mail(http)
        mail.archive('m1')
        mail.mark_read('m1')
        mail.trash('m1')
        modify = http.find('POST', f'{GMAIL}/messages/m1/modify')
        self.assertEqual([c.json() for c in modify], [{'removeLabelIds': ['INBOX']}, {'removeLabelIds': ['UNREAD']}])
        self.assertEqual(len(http.find('POST', f'{GMAIL}/messages/m1/trash')), 1)

    def test_error_mapping_through_gmail(self):
        cases = [(403, {'error': {'errors': [{'reason': 'userRateLimitExceeded'}]}}, 'rate_limited'),
                 (403, {'error': {'status': 'PERMISSION_DENIED', 'details': [{'reason': 'SERVICE_DISABLED'}]}},
                  'not_configured'),
                 (404, {'error': {'code': 404}}, 'not_found'), (500, b'', 'network'), (429, b'', 'rate_limited'),
                 (400, {'error': {'code': 400}}, 'bad_request'),
                 (200, ConnectorError('network', 'URLError'), 'network')]
        for status, body, kind in cases:
            http = FakeHttp().add('POST', f'{GMAIL}/messages/m1/trash', status, body)
            with self.assertRaises(ConnectorError, msg=str(status)) as caught:
                self.mail(http).trash('m1')
            self.assertEqual(caught.exception.kind, kind)


# --- Google Takvim ve Kişiler -----------------------------------------------------------------------------
class GoogleCalendarTest(TempDirTest):
    def cal(self, http):
        return gcal.GoogleCalendar(google_auth(self.dir, http), TZ, Clock())

    def test_events_request_and_parsing(self):
        http = FakeHttp().add('GET', CAL, 200, {'items': [
            {'id': 'e1', 'summary': 'Dişçi', 'location': 'Kızılay', 'start': {'dateTime': '2026-12-17T15:00:00+03:00'},
             'end': {'dateTime': '2026-12-17T16:00:00+03:00'}},
            {'id': 'e2', 'status': 'cancelled', 'start': {'dateTime': '2026-12-17T17:00:00Z'}},
            {'id': 'e3', 'summary': 'Annemin doğum günü', 'start': {'date': '2026-12-18'},
             'end': {'date': '2026-12-19'}},
            {'id': 'e4_20261217T120000Z', 'start': {'dateTime': '2026-12-17T12:00:00Z'},
             'end': {'dateTime': '2026-12-17T12:30:00Z'}},
        ]})
        start = datetime.datetime(2026, 12, 17, tzinfo=TZ)
        found = self.cal(http).events(start, start + datetime.timedelta(days=2), limit=10)
        self.assertEqual([e.id for e in found], ['e1', 'e3', 'e4_20261217T120000Z'])
        self.assertEqual(found[0].start, datetime.datetime(2026, 12, 17, 15, 0, tzinfo=TZ))
        self.assertEqual(found[0].location, 'Kızılay')
        self.assertTrue(found[1].all_day)
        self.assertEqual(found[1].start, datetime.datetime(2026, 12, 18, tzinfo=TZ))
        self.assertEqual(found[1].end, datetime.datetime(2026, 12, 19, tzinfo=TZ))
        self.assertEqual(found[2].start.hour, 15)  # 12:00Z → İstanbul 15:00
        self.assertEqual(found[2].title, '')
        query = http.calls[0].query
        self.assertEqual(query['timeMin'], ['2026-12-17T00:00:00+03:00'])
        self.assertEqual(query['timeMax'], ['2026-12-19T00:00:00+03:00'])
        self.assertEqual((query['singleEvents'], query['orderBy'], query['maxResults']),
                         (['true'], ['startTime'], ['10']))
        self.assertIn('%2B03%3A00', http.calls[0].url)  # '+' boşluğa dönüşmesin

    def test_an_event_that_cannot_be_read_is_counted(self):
        """An empty list would be heard as "takviminde bir şey yok"."""
        http = FakeHttp().add('GET', CAL, 200, {'items': [{'id': 'e1', 'summary': 'Dişçi', 'start': {'dateTime': 'yarın'}, 'end': {}}, 'bozuk']})
        start = datetime.datetime(2026, 12, 17, tzinfo=TZ)
        found = self.cal(http).events(start, start + datetime.timedelta(days=1))
        self.assertEqual((list(found), found.unread, found.more), ([], 2, False))
        http = FakeHttp().add('GET', CAL, 200, {'nextPageToken': 'x', 'items': [
            {'id': 'e1', 'start': {'dateTime': '2026-12-17T15:00:00+03:00'}, 'end': {'dateTime': '2026-12-17T16:00:00+03:00'}}]})
        found = self.cal(http).events(start, start + datetime.timedelta(days=1), limit=1)
        self.assertEqual((len(found), found.unread, found.more), (1, 0, True))

    def test_create_move_delete(self):
        created = {'id': 'new1', 'summary': 'Dişçi randevusu', 'start': {'dateTime': '2026-12-18T15:00:00+03:00'},
                   'end': {'dateTime': '2026-12-18T16:00:00+03:00'}, 'location': 'Çankaya'}
        http = FakeHttp().add('POST', CAL, 200, created)
        http.add('PATCH', f'{CAL}/new1', 200, dict(created, start={'dateTime': '2026-12-19T10:00:00+03:00'},
                                                   end={'dateTime': '2026-12-19T11:00:00+03:00'}))
        http.add('DELETE', f'{CAL}/new1', 204, b'')
        cal = self.cal(http)
        event = cal.create('Dişçi randevusu', datetime.datetime(2026, 12, 18, 15), datetime.datetime(2026, 12, 18, 16),
                           'Çankaya')
        self.assertEqual(event.id, 'new1')
        self.assertEqual(http.calls[-1].json(), {
            'summary': 'Dişçi randevusu', 'location': 'Çankaya',
            'start': {'dateTime': '2026-12-18T15:00:00+03:00', 'timeZone': 'Europe/Istanbul'},
            'end': {'dateTime': '2026-12-18T16:00:00+03:00', 'timeZone': 'Europe/Istanbul'}})
        moved = cal.move('new1', datetime.datetime(2026, 12, 19, 7, tzinfo=UTC),
                         datetime.datetime(2026, 12, 19, 8, tzinfo=UTC))
        self.assertEqual(moved.start, datetime.datetime(2026, 12, 19, 10, tzinfo=TZ))
        self.assertEqual(http.calls[-1].json()['start'],
                         {'dateTime': '2026-12-19T07:00:00+00:00', 'timeZone': 'Europe/Istanbul', 'date': None})
        cal.delete('new1')
        self.assertEqual(http.calls[-1].method, 'DELETE')
        http.add('POST', CAL, 200, {'id': 'd1', 'summary': 'Bayram', 'start': {'date': '2026-12-20'},
                                    'end': {'date': '2026-12-21'}})
        http.routes = http.routes[-1:]
        day = cal.create('Bayram', datetime.date(2026, 12, 20), datetime.date(2026, 12, 20))
        self.assertTrue(day.all_day)
        self.assertEqual(http.calls[-1].json()['start'], {'date': '2026-12-20'})
        self.assertEqual(http.calls[-1].json()['end'], {'date': '2026-12-21'})

    def test_bad_input_and_errors(self):
        http = FakeHttp().add('DELETE', f'{CAL}/gone', 410, {'error': {'code': 410}})
        cal = self.cal(http)
        start = datetime.datetime(2026, 12, 18, 15, tzinfo=TZ)
        for args in (('', start, start + datetime.timedelta(hours=1)), ('X', start, start),
                     ('X', start, datetime.date(2026, 12, 19))):
            with self.assertRaises(ConnectorError) as caught:
                cal.create(*args)
            self.assertEqual(caught.exception.kind, 'bad_request')
        with self.assertRaises(ConnectorError) as caught:
            cal.delete('../../users/me')
        self.assertEqual(caught.exception.kind, 'bad_request')
        with self.assertRaises(ConnectorError) as caught:
            cal.delete('gone')
        self.assertEqual(caught.exception.kind, 'not_found')


class GoogleContactsTest(TempDirTest):
    def test_warm_up_then_retry_once_on_empty_first_result(self):
        answers = [{}, {}, {'results': [{'person': {
            'names': [{'displayName': 'Ayşe Yılmaz'}],
            'emailAddresses': [{'value': 'ayse@example.org'}, {'value': 'ayse@example.org'}],
            'phoneNumbers': [{'value': '0532 111 22 33', 'canonicalForm': '+905321112233'}]}},
            {'person': {'names': [{'givenName': 'Ayşe', 'familyName': 'Kaya'}], 'phoneNumbers': [{'value': '0312 1'}]}},
            {'person': {}}]}, {'results': [{'person': {'names': [{'displayName': 'Ali'}]}}]}]
        http = FakeHttp().add('GET', PEOPLE, 200, lambda call: answers.pop(0))
        sleeps = []
        contacts = gcontacts.GoogleContacts(google_auth(self.dir, http), sleep=sleeps.append)
        found = contacts.find('Ayşe')
        self.assertEqual([c.name for c in found], ['Ayşe Yılmaz', 'Ayşe Kaya'])
        self.assertEqual(found[0].emails, ['ayse@example.org'])
        self.assertEqual(found[0].phones, ['+905321112233'])
        self.assertEqual([c.query['query'] for c in http.calls], [[''], ['Ayşe'], ['Ayşe']])
        self.assertEqual(http.calls[0].query['readMask'], ['names,emailAddresses,phoneNumbers'])
        self.assertEqual(sleeps, [gcontacts.WARM_WAIT_S])
        self.assertEqual([c.name for c in contacts.find('Ali')], ['Ali'])
        self.assertEqual(len(http.calls), 4)  # ısıtma bir kez; sonraki arama doğrudan

    def test_empty_result_is_not_an_error(self):
        http = FakeHttp().add('GET', PEOPLE, 200, {})
        contacts = gcontacts.GoogleContacts(google_auth(self.dir, http), sleep=lambda s: None)
        self.assertEqual(contacts.find('Kimse'), [])
        self.assertEqual(contacts.find('Yine kimse'), [])
        self.assertEqual(len(http.calls), 4)
        with self.assertRaises(ConnectorError):
            contacts.find('  ')


# --- IMAP/SMTP ------------------------------------------------------------------------------------------
def raw_message(sender, subject, body, *, charset='utf-8', cte='quoted-printable', html=None, msgid='<m@x>',
                date='Wed, 16 Dec 2026 08:30:00 +0300', extra=''):
    data = body.encode(charset)
    encoded = quopri.encodestring(data).decode('ascii') if cte == 'quoted-printable' else \
        base64.encodebytes(data).decode('ascii')
    head = (f'From: {sender}\r\nTo: ben@example.org\r\nSubject: {subject}\r\nDate: {date}\r\n'
            f'Message-ID: {msgid}\r\nMIME-Version: 1.0\r\n{extra}')
    if html is None:
        return (head + f'Content-Type: text/plain; charset={charset}\r\nContent-Transfer-Encoding: {cte}\r\n\r\n'
                + encoded).encode('utf-8')
    html_b64 = base64.encodebytes(html.encode('utf-8')).decode('ascii')
    return (head + 'Content-Type: multipart/alternative; boundary="sinir"\r\n\r\n--sinir\r\n'
            f'Content-Type: text/plain; charset={charset}\r\nContent-Transfer-Encoding: {cte}\r\n\r\n{encoded}\r\n'
            '--sinir\r\nContent-Type: text/html; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\n'
            f'{html_b64}\r\n--sinir--\r\n').encode('utf-8')  # başlıkta kodlanmamış 8 bit (Şirketi)


def _unquote(name):
    name = str(name)
    if name.startswith('"') and name.endswith('"'):
        name = name[1:-1].replace('\\"', '"').replace('\\\\', '\\')
    return name


class FakeImapServer:
    def __init__(self, messages=(), caps=('IMAP4rev1', 'MOVE', 'UIDPLUS'), password=IMAP_PW,
                 folders=('INBOX', 'Archive', '&AMcA9g-p Kutusu'), special=None):
        self.password = password
        self.caps = caps
        self.boxes = {name: {} for name in folders}
        self.special = special or {'&AMcA9g-p Kutusu': '\\Trash'}
        for uid, (raw, flags) in enumerate(messages, start=10):
            self.boxes['INBOX'][uid] = {'raw': raw, 'flags': set(flags)}
        self.log = []
        self.connections = []
        self.logouts = 0
        self.appended = []


_SERVER = {'current': None}


class use_server:
    def __init__(self, server):
        self.server = server

    def __enter__(self):
        _SERVER['current'] = self.server
        return self.server

    def __exit__(self, *exc):
        _SERVER['current'] = None


class FakeIMAP:
    """imaplib.IMAP4_SSL yerine: komutları kaydeder, `literal` davranışını taklit eder."""

    def __init__(self, host, port=993, *, ssl_context=None, timeout=None):
        self.srv = _SERVER['current']
        self.srv.connections.append({'host': host, 'port': port, 'ssl': ssl_context, 'timeout': timeout})
        self.literal = None
        self.capabilities = ('IMAP4REV1', 'AUTH=PLAIN')
        self.box = None
        self.readonly = True

    def login(self, user, password):
        if password != self.srv.password:
            raise IMAP.IMAP4.error('[AUTHENTICATIONFAILED] Invalid credentials (Failure)')
        return 'OK', [b'LOGIN completed']

    def capability(self):
        return 'OK', [' '.join(self.srv.caps).encode()]

    def select(self, mailbox='INBOX', readonly=False):
        name = _unquote(mailbox)
        if name not in self.srv.boxes:
            return 'NO', [b'Mailbox does not exist']
        self.box, self.readonly = name, readonly
        self.srv.log.append(('SELECT', name, readonly))
        return 'OK', [str(len(self.srv.boxes[name])).encode()]

    def status(self, mailbox, names):
        box = self.srv.boxes.get(_unquote(mailbox))
        if box is None:
            return 'NO', [b'no']
        unseen = sum(1 for m in box.values() if '\\Seen' not in m['flags'])
        return 'OK', [f'{mailbox} (UNSEEN {unseen})'.encode()]

    def list(self, directory='""', pattern='*'):
        lines = []
        for name in self.srv.boxes:
            flags = '\\HasNoChildren' + (' ' + self.srv.special[name] if name in self.srv.special else '')
            lines.append(f'({flags}) "/" "{name}"'.encode())
        return 'OK', lines

    def _match(self, message, args, literal):
        msg = email.message_from_bytes(message['raw'])
        tokens = list(args)
        while tokens:
            token = tokens.pop(0).upper()
            if token == 'CHARSET':
                tokens.pop(0)
            elif token == 'UNSEEN' and '\\Seen' in message['flags']:
                return False
            elif token == 'UNDELETED' and '\\Deleted' in message['flags']:
                return False
            elif token == 'UNKEYWORD' and tokens.pop(0) in message['flags']:
                return False
            elif token == 'FROM':
                if literal.decode().casefold() not in mailtext.decode_header_value(msg['From']).casefold():
                    return False
            elif token == 'TEXT':
                haystack = mailtext.decode_header_value(msg['Subject']) + ' ' + mailtext.message_text(msg)
                if literal.decode().casefold() not in haystack.casefold():
                    return False
        return True

    def uid(self, command, *args):
        command = command.upper()
        literal, self.literal = self.literal, None
        self.srv.log.append((command, args, literal))
        box = self.srv.boxes[self.box]
        if command == 'SEARCH':
            hits = [uid for uid, m in sorted(box.items()) if self._match(m, args, literal)]
            return 'OK', [' '.join(str(u) for u in hits).encode()]
        uid = int(args[0])
        if command == 'FETCH':
            message = box.get(uid)
            if message is None:
                return 'OK', [None]
            flags = ' '.join(sorted(message['flags']))
            spec = args[1]
            head = f'1 (UID {uid} FLAGS ({flags}) INTERNALDATE "16-Dec-2026 09:00:00 +0300"'
            if spec == '(FLAGS)':
                return 'OK', [f'1 (UID {uid} FLAGS ({flags}))'.encode()]
            if 'HEADER.FIELDS' in spec:
                data = message['raw'].split(b'\r\n\r\n')[0] + b'\r\n\r\n'
                return 'OK', [(f'1 (UID {uid} BODY[HEADER.FIELDS (MESSAGE-ID)] {{{len(data)}}}'.encode(), data), b')']
            assert not self.readonly or 'PEEK' in spec
            size = int(spec.split('<0.')[1].split('>')[0])
            data = message['raw'][:size]
            return 'OK', [(f'{head} BODY[]<0> {{{len(data)}}}'.encode(), data), b')']
        assert not self.readonly, f'{command} on a read-only mailbox'
        if command == 'STORE':
            if uid in box:
                box[uid]['flags'].update(args[2].strip('()').split())
            return 'OK', [b'done']
        if command in ('MOVE', 'COPY'):
            target = _unquote(args[1])
            if target not in self.srv.boxes:
                return 'NO', [b'[TRYCREATE] Mailbox does not exist']
            message = box.pop(uid) if command == 'MOVE' else dict(box[uid], flags=set(box[uid]['flags']))
            self.srv.boxes[target][len(self.srv.boxes[target]) + 1] = message
            return 'OK', [b'done']
        if command == 'EXPUNGE':
            if '\\Deleted' in box.get(uid, {}).get('flags', ()):
                box.pop(uid)
            return 'OK', [b'done']
        raise AssertionError(command)

    def expunge(self):
        self.srv.log.append(('EXPUNGE-ALL',))
        box = self.srv.boxes[self.box]
        for uid in [u for u, m in box.items() if '\\Deleted' in m['flags']]:
            box.pop(uid)
        return 'OK', [b'done']

    def append(self, mailbox, flags, date_time, message):
        self.srv.appended.append((_unquote(mailbox), flags, message))
        return 'OK', [b'done']

    def logout(self):
        self.srv.logouts += 1
        return 'BYE', [b'bye']


class FakeSMTP:
    instances = []

    def __init__(self, host='', port=0, local_hostname=None, *, timeout=None, context=None, source_address=None):
        self.host, self.port, self.timeout, self.context = host, port, timeout, context
        self.sent, self.calls = [], []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.calls.append('quit')

    def ehlo(self, name=''):
        self.calls.append('ehlo')

    def starttls(self, context=None):
        self.calls.append('starttls')

    def login(self, user, password):
        if password != IMAP_PW:
            raise smtplib.SMTPAuthenticationError(535, b'5.7.8 Username and Password not accepted')
        self.calls.append(('login', user))

    def send_message(self, msg):
        self.sent.append(msg)
        return {}


QP_BODY = 'İlacını saat dokuzda içmeyi unutma.\nSevgiler,\nAyşe\n\n-- \nAyşe Yılmaz\nEczacı\n'
B64_BODY = ('Fatura tutarı 250 lira. Son ödeme günü cuma.\n\n'
            'On Tue, Dec 15, 2026 at 10:00 AM Ben <ben@example.org> wrote:\n> Fatura geldi mi?\n')


def sample_messages():
    return [
        (raw_message('=?utf-8?q?Ay=C5=9Fe_Y=C4=B1lmaz?= <ayse@example.org>', '=?utf-8?b?xLBsYcOnIHNhYXRp?=',
                     QP_BODY, msgid='<ilac@example.org>'), ()),
        (raw_message('Elektrik Şirketi <fatura@example.org>', 'Fatura', B64_BODY, charset='windows-1254',
                     cte='base64', html='<p>HTML</p>', msgid='<fatura@example.org>',
                     extra='References: <onceki@example.org>\r\n'), ('\\Seen',)),
        (raw_message('Ali <ali@example.org>', 'Selam', 'Görüşürüz.\n'), ('\\Seen', '$Archived')),
    ]


class ImapTest(TempDirTest):
    def setUp(self):
        super().setUp()
        base.write_private(self.dir / 'imap_password', IMAP_PW + '\n')
        FakeSMTP.instances = []
        self.patches = [patch.object(IMAP, 'IMAP4_SSL', FakeIMAP),
                        patch.object(imap_mail.smtplib, 'SMTP_SSL', FakeSMTP),
                        patch.object(imap_mail.smtplib, 'SMTP', FakeSMTP)]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def mail(self, **settings):
        values = {'backend': 'imap', 'host': 'imap.example.org', 'user': 'ben@example.org'}
        values.update(settings)
        return imap_mail.ImapMail(self.dir, values, TZ, Clock())

    def test_unread_count_and_list(self):
        with use_server(FakeImapServer(sample_messages())) as srv:
            mail = self.mail()
            self.assertEqual(mail.unread_count(), 1)
            found = mail.list(MailQuery(limit=5))
        self.assertEqual([m.id for m in found], ['12', '11', '10'])
        ilac, fatura = found[2], found[1]
        self.assertEqual((ilac.sender_name, ilac.sender_addr), ('Ayşe Yılmaz', 'ayse@example.org'))
        self.assertEqual(ilac.subject, 'İlaç saati')
        self.assertTrue(ilac.unread)
        self.assertEqual(ilac.snippet, 'İlacını saat dokuzda içmeyi unutma. Sevgiler, Ayşe')
        self.assertEqual(ilac.date, datetime.datetime(2026, 12, 16, 8, 30, tzinfo=TZ))
        self.assertFalse(fatura.unread)
        self.assertEqual(fatura.snippet, 'Fatura tutarı 250 lira. Son ödeme günü cuma.')
        conn = srv.connections[0]
        self.assertEqual((conn['host'], conn['port'], conn['timeout']), ('imap.example.org', 993, 10))
        self.assertIsNotNone(conn['ssl'])
        self.assertEqual(srv.logouts, 2)
        self.assertIn(('SELECT', 'INBOX', True), srv.log)

    def test_search_uses_utf8_literals_and_intersects(self):
        with use_server(FakeImapServer(sample_messages())) as srv:
            found = self.mail().list(MailQuery(from_text='ayşe', text='ilacını dokuzda', unread_only=True))
            self.assertEqual([m.id for m in found], ['10'])
            searches = [entry for entry in srv.log if entry[0] == 'SEARCH']
            self.assertEqual([(args, literal) for _c, args, literal in searches], [
                (('CHARSET', 'UTF-8', 'UNDELETED', 'UNSEEN', 'FROM'), 'ayşe'.encode()),
                (('CHARSET', 'UTF-8', 'UNDELETED', 'UNSEEN', 'TEXT'), 'lacını'.encode()),  # "İlacını" da bulunsun
                (('CHARSET', 'UTF-8', 'UNDELETED', 'UNSEEN', 'TEXT'), 'dokuzda'.encode())])
            self.assertEqual(self.mail().list(MailQuery(from_text='kimse')), [])
            self.assertEqual([m.id for m in self.mail(archive_folder='').list(MailQuery())], ['11', '10'])
            last_search = [entry for entry in srv.log if entry[0] == 'SEARCH'][-1]
            self.assertEqual(last_search[1], ('UNDELETED', 'UNKEYWORD', '$Archived'))

    def test_get_body_decodes_and_trims(self):
        with use_server(FakeImapServer(sample_messages())):
            mail = self.mail()
            self.assertEqual(mail.get_body('10'), 'İlacını saat dokuzda içmeyi unutma.\nSevgiler,\nAyşe')
            self.assertEqual(mail.get_body('11'), 'Fatura tutarı 250 lira. Son ödeme günü cuma.')
            with self.assertRaises(ConnectorError) as caught:
                mail.get_body('99')
            self.assertEqual(caught.exception.kind, 'not_found')
            with self.assertRaises(ConnectorError) as caught:
                mail.get_body('1 2')
            self.assertEqual(caught.exception.kind, 'bad_request')

    def test_send_and_reply_over_smtp_ssl(self):
        with use_server(FakeImapServer(sample_messages())):
            mail = self.mail()
            sent_id = mail.send('ali@example.org', 'Yarın', 'Yarın gelemiyorum, kusura bakma.')
            reply_id = mail.send('fatura@example.org', '', 'Ödedim, teşekkürler.', reply_to_id='11')
        first, second = FakeSMTP.instances
        self.assertEqual((first.host, first.port, first.timeout), ('smtp.example.org', 465, 10))
        self.assertIsNotNone(first.context)
        self.assertEqual(first.calls, [('login', 'ben@example.org'), 'quit'])
        msg = first.sent[0]
        self.assertEqual(sent_id, msg['Message-ID'])
        parsed = email.message_from_bytes(mailtext.message_bytes(msg), policy=email.policy.default)
        self.assertEqual(parsed['From'], 'ben@example.org')
        self.assertEqual(parsed['Subject'], 'Yarın')
        self.assertEqual(parsed.get_content().strip(), 'Yarın gelemiyorum, kusura bakma.')
        reply = second.sent[0]
        self.assertEqual(reply_id, reply['Message-ID'])
        self.assertEqual(reply['In-Reply-To'], '<fatura@example.org>')
        self.assertEqual(reply['References'], '<onceki@example.org> <fatura@example.org>')
        self.assertEqual(reply['Subject'], 'Re: Fatura')

    def test_starttls_sent_folder_and_auth_failure(self):
        with use_server(FakeImapServer(sample_messages(), folders=('INBOX', 'Sent'))) as srv:
            mail = self.mail(smtp_security='starttls', smtp_port=587, smtp_host='mail.example.org',
                             sent_folder='Sent')
            mail.send('ali@example.org', 'Konu', 'Metin')
            client = FakeSMTP.instances[-1]
            self.assertEqual((client.host, client.port), ('mail.example.org', 587))
            self.assertEqual(client.calls[:3], ['ehlo', 'starttls', 'ehlo'])
            self.assertEqual(srv.appended[0][:2], ('Sent', '(\\Seen)'))
            srv.password = 'değişti'
            with self.assertRaises(ConnectorError) as caught:
                mail.unread_count()
            self.assertEqual(caught.exception.kind, 'auth')
            self.assertNotIn(IMAP_PW, str(caught.exception))
        base.write_private(self.dir / 'imap_password', 'yanlis\n')
        with use_server(FakeImapServer()):
            with self.assertRaises(ConnectorError) as caught:
                self.mail().send('ali@example.org', 'Konu', 'Metin')
        self.assertEqual(caught.exception.kind, 'auth')

    def test_archive_trash_mark_read_with_move(self):
        with use_server(FakeImapServer(sample_messages())) as srv:
            mail = self.mail()
            mail.mark_read('10')
            self.assertIn('\\Seen', srv.boxes['INBOX'][10]['flags'])
            mail.archive('10')
            self.assertNotIn(10, srv.boxes['INBOX'])
            self.assertEqual(len(srv.boxes['Archive']), 1)
            mail.trash('11')  # \Trash özel klasörü: "Çöp Kutusu" (değiştirilmiş UTF-7)
            self.assertEqual(len(srv.boxes['&AMcA9g-p Kutusu']), 1)
            self.assertIn(('MOVE', ('11', '"&AMcA9g-p Kutusu"'), None), srv.log)
            self.assertIn(('SELECT', 'INBOX', False), srv.log)
            with self.assertRaises(ConnectorError) as caught:
                mail.archive('10')
            self.assertEqual(caught.exception.kind, 'not_found')
            with self.assertRaises(ConnectorError) as caught:
                self.mail(trash_folder='Yok').trash('12')
            self.assertEqual(caught.exception.kind, 'not_found')

    def test_without_move_or_uidplus_nothing_is_expunged(self):
        messages = sample_messages()
        messages[2] = (messages[2][0], ('\\Deleted',))  # kullanıcının başka istemcide sildiği, henüz silinmemiş ileti
        with use_server(FakeImapServer(messages, caps=('IMAP4rev1',))) as srv:
            mail = self.mail(trash_folder='Çöp Kutusu')
            mail.trash('10')
            self.assertEqual(len(srv.boxes['&AMcA9g-p Kutusu']), 1)  # kopyalandı
            self.assertEqual(srv.boxes['INBOX'][10]['flags'], {'\\Seen', '\\Deleted'})  # yalnız bu UID işaretlendi
            self.assertEqual(srv.boxes['INBOX'][12]['flags'], {'\\Deleted'})  # öteki ileti kalıcı silinmedi
            self.assertEqual(sorted(srv.boxes['INBOX']), [10, 11, 12])
            commands = [entry[0] for entry in srv.log]
            self.assertNotIn('EXPUNGE-ALL', commands)
            self.assertNotIn('EXPUNGE', commands)
            self.assertEqual(commands[-3:], ['FETCH', 'COPY', 'STORE'])
            self.assertEqual(srv.log[-1][1], ('10', '+FLAGS', '(\\Seen \\Deleted)'))
            self.assertEqual([m.id for m in mail.list(MailQuery())], ['11'])  # silinmek üzere işaretliler görünmez
            self.assertEqual(mail.unread_count(), 0)
            self.mail(archive_folder='').archive('11')
            self.assertEqual(srv.boxes['INBOX'][11]['flags'], {'\\Seen', '$Archived'})

    def test_uidplus_expunges_only_that_uid_and_move_is_preferred(self):
        messages = sample_messages()
        messages[2] = (messages[2][0], ('\\Deleted',))
        with use_server(FakeImapServer(messages, caps=('IMAP4rev1', 'UIDPLUS'))) as srv:
            self.mail().trash('10')
            self.assertEqual(srv.log[-1][:2], ('EXPUNGE', ('10',)))
            self.assertEqual(sorted(srv.boxes['INBOX']), [11, 12])  # 12 (\\Deleted) yerinde
            self.assertNotIn('EXPUNGE-ALL', [entry[0] for entry in srv.log])
        with use_server(FakeImapServer(sample_messages(), caps=('IMAP4rev1', 'MOVE'))) as srv:
            self.mail().trash('10')
            self.assertEqual([entry[0] for entry in srv.log][-2:], ['FETCH', 'MOVE'])

    def test_unreachable_server_and_folder_encoding(self):
        def refuse(*args, **kwargs):
            raise OSError('connection refused')
        with patch.object(IMAP, 'IMAP4_SSL', refuse):
            with self.assertRaises(ConnectorError) as caught:
                self.mail().unread_count()
        self.assertEqual(caught.exception.kind, 'network')
        self.assertEqual(imap_mail.imap_utf7('~peter/mail/台北/日本語'), '~peter/mail/&U,BTFw-/&ZeVnLIqe-')
        self.assertEqual(imap_mail.imap_utf7('Çöp & Arşiv'), '&AMcA9g-p &- Ar&AV8-iv')
        self.assertEqual(imap_mail.quote_mailbox('a"b\\c'), '"a\\"b\\\\c"')

    def test_missing_password_file(self):
        os.unlink(self.dir / 'imap_password')
        with self.assertRaises(ConnectorError) as caught:
            self.mail()
        self.assertEqual(caught.exception.kind, 'not_configured')


# --- CalDAV ----------------------------------------------------------------------------------------------
ICS_LOCAL = ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//TR\r\nBEGIN:VTIMEZONE\r\nTZID:Europe/Istanbul\r\n'
             'BEGIN:STANDARD\r\nDTSTART:19700101T000000\r\nTZOFFSETFROM:+0300\r\nTZOFFSETTO:+0300\r\n'
             'END:STANDARD\r\nEND:VTIMEZONE\r\nBEGIN:VEVENT\r\nUID:e1@x\r\nSEQUENCE:2\r\n'
             'DTSTART;TZID=Europe/Istanbul:20261217T150000\r\nDTEND;TZID="Europe/Istanbul":20261217T160000\r\n'
             'SUMMARY:Dişçi\\, kontrol\\; dolgu\r\nLOCATION:Kızılay Mahallesi Atatürk Bulvarı No: 12 Çankaya An\r\n'
             ' kara Türkiye\r\nDESCRIPTION;ALTREP="http://x.example/a:b":Not\\nikinci satır\r\n'
             'BEGIN:VALARM\r\nACTION:DISPLAY\r\nSUMMARY:Alarm özeti\r\nTRIGGER:-PT15M\r\nEND:VALARM\r\n'
             'END:VEVENT\r\nEND:VCALENDAR\r\n')
ICS_UTC = ('BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nUID:e2@x\nDTSTART:20261217T070000Z\nDURATION:PT30M\n'
           'SUMMARY:Sabah toplantısı\nEND:VEVENT\nEND:VCALENDAR\n')
ICS_DAY = ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:e3@x\r\nDTSTART;VALUE=DATE:20261217\r\n'
           'DTEND;VALUE=DATE:20261218\r\nSUMMARY:Annemin doğum günü\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n')
ICS_RECUR = ('BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:e4@x\r\nRECURRENCE-ID:20261217T090000Z\r\n'
             'DTSTART:20261217T090000Z\r\nDTEND:20261217T093000Z\r\nSUMMARY:Haftalık ilaç\r\nEND:VEVENT\r\n'
             'END:VCALENDAR\r\n')
ICS_CANCELLED = ICS_UTC.replace('UID:e2@x', 'UID:e5@x\nSTATUS:CANCELLED')


def multistatus(items):
    parts = ['<?xml version="1.0" encoding="utf-8"?><d:multistatus xmlns:d="DAV:" '
             'xmlns:cal="urn:ietf:params:xml:ns:caldav">']
    for href, ics in items:
        escaped = ics.replace('&', '&amp;').replace('<', '&lt;')
        parts.append(f'<d:response><d:href>{href}</d:href><d:propstat><d:prop><d:getetag>"1"</d:getetag>'
                     f'<cal:calendar-data>{escaped}</cal:calendar-data></d:prop>'
                     '<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>')
    parts.append('</d:multistatus>')
    return ''.join(parts).encode('utf-8')


class CalDavTest(TempDirTest):
    def test_an_event_that_cannot_be_read_is_counted(self):
        broken = ICS_UTC.replace('DTSTART', 'X-START')
        http = FakeHttp().add('REPORT', DAV, 207, multistatus([('/cal/ben/personal/e1.ics', broken), ('/cal/ben/personal/e2.ics', 'BEGIN:VCALENDAR'),
                                                              ('/cal/ben/personal/e3.ics', ICS_UTC)]))
        start = datetime.datetime(2026, 12, 1, tzinfo=TZ)
        found = self.cal(http).events(start, start + datetime.timedelta(days=60))
        self.assertEqual((len(found), found.unread, found.more), (1, 2, False))

    def setUp(self):
        super().setUp()
        base.write_private(self.dir / 'caldav_password', DAV_PW + '\n')

    def cal(self, http, url=DAV):
        return caldav_cal.CalDavCalendar(self.dir, {'url': url, 'user': 'ben'}, TZ, http, Clock())

    def test_report_and_parse(self):
        http = FakeHttp().add('REPORT', DAV, 207, multistatus([
            ('/cal/ben/personal/e1.ics', ICS_LOCAL), ('/cal/ben/personal/e2.ics', ICS_UTC),
            ('/cal/ben/personal/e3.ics', ICS_DAY), ('/cal/ben/personal/e4.ics', ICS_RECUR),
            ('/cal/ben/personal/e5.ics', ICS_CANCELLED)]))
        start = datetime.datetime(2026, 12, 17, tzinfo=TZ)
        found = self.cal(http).events(start, start + datetime.timedelta(days=1))
        self.assertEqual([e.title for e in found],
                         ['Annemin doğum günü', 'Sabah toplantısı', 'Haftalık ilaç', 'Dişçi, kontrol; dolgu'])
        day, utc, recur, local = found
        self.assertTrue(day.all_day)
        self.assertEqual((day.start, day.end), (start, start + datetime.timedelta(days=1)))
        self.assertEqual(utc.start, datetime.datetime(2026, 12, 17, 10, 0, tzinfo=TZ))
        self.assertEqual(utc.end - utc.start, datetime.timedelta(minutes=30))
        self.assertEqual(local.start, datetime.datetime(2026, 12, 17, 15, 0, tzinfo=TZ))
        self.assertEqual(local.location, 'Kızılay Mahallesi Atatürk Bulvarı No: 12 Çankaya Ankara Türkiye')
        self.assertEqual(local.id, '/cal/ben/personal/e1.ics')
        self.assertEqual(recur.id, '/cal/ben/personal/e4.ics#20261217T090000Z')
        (call,) = http.calls
        self.assertEqual(call.headers['Depth'], '1')
        self.assertEqual(call.headers['Authorization'],
                         'Basic ' + base64.b64encode(f'ben:{DAV_PW}'.encode()).decode())
        self.assertIn(b'<c:time-range start="20261216T210000Z" end="20261217T210000Z"/>', call.body)
        self.assertIn(b'<c:expand', call.body)

    def test_create_puts_folded_escaped_utc_ics(self):
        created = []

        def put(call):
            created.append(call)
            return b''
        cal = self.cal(FakeHttp().add('PUT', '*', 201, put))
        title = 'Dişçi randevusu, kontrol; ' + 'çok uzun açıklama ' * 6
        event = cal.create(title, datetime.datetime(2026, 12, 18, 15, 0), datetime.datetime(2026, 12, 18, 16, 0),
                           'Çankaya\nAnkara')
        (call,) = created
        self.assertTrue(call.url.startswith(DAV))
        self.assertTrue(call.url.endswith('.ics'))
        self.assertEqual(call.headers['If-None-Match'], '*')
        self.assertEqual(event.id, urllib.parse.urlsplit(call.url).path)
        text = call.body.decode('utf-8')
        for line in text.split('\r\n'):
            self.assertLessEqual(len(line.encode('utf-8')), 75)
        self.assertIn('DTSTART:20261218T120000Z', text)
        self.assertIn('DTEND:20261218T130000Z', text)
        (vevent,) = caldav_cal.parse_vevents(text)
        self.assertEqual(caldav_cal.unescape_text(vevent['SUMMARY'][1]), title.strip()[:300].strip())
        self.assertEqual(caldav_cal.unescape_text(vevent['LOCATION'][1]), 'Çankaya Ankara')
        self.assertEqual(event.start, datetime.datetime(2026, 12, 18, 15, tzinfo=TZ))

    def test_move_keeps_other_properties_and_uses_etag(self):
        http = FakeHttp().add('GET', f'https://dav.example.org/cal/ben/personal/e1.ics', 200, ICS_LOCAL,
                              {'ETag': '"etag-7"'})
        http.add('PUT', 'https://dav.example.org/cal/ben/personal/e1.ics', 204, b'')
        moved = self.cal(http).move('/cal/ben/personal/e1.ics', datetime.datetime(2026, 12, 19, 10, tzinfo=TZ),
                                    datetime.datetime(2026, 12, 19, 11, tzinfo=TZ))
        put = http.calls[-1]
        self.assertEqual(put.headers['If-Match'], '"etag-7"')
        text = put.body.decode('utf-8')
        self.assertIn('DTSTART:20261219T070000Z', text)
        self.assertNotIn('20261217T150000', text)
        self.assertIn('SEQUENCE:3', text)
        self.assertIn('Kızılay', text)
        self.assertIn('BEGIN:VALARM', text)
        self.assertIn('BEGIN:VTIMEZONE', text)
        self.assertLess(text.index('DTSTART:20261219T070000Z'), text.index('BEGIN:VALARM'))  # özellikler alarmdan önce
        self.assertEqual(text.count('DTSTART:'), 2)  # VEVENT + VTIMEZONE'daki STANDARD
        self.assertEqual(moved.title, 'Dişçi, kontrol; dolgu')
        self.assertEqual(moved.start, datetime.datetime(2026, 12, 19, 10, tzinfo=TZ))
        http = FakeHttp().add('GET', 'https://dav.example.org/cal/ben/personal/e1.ics', 200, ICS_LOCAL)
        http.add('PUT', 'https://dav.example.org/cal/ben/personal/e1.ics', 412, b'')
        with self.assertRaises(ConnectorError) as caught:
            self.cal(http).move('e1.ics', datetime.datetime(2026, 12, 19, 10, tzinfo=TZ),
                                datetime.datetime(2026, 12, 19, 11, tzinfo=TZ))
        self.assertEqual(caught.exception.kind, 'bad_request')

    def test_recurring_and_foreign_ids_are_refused(self):
        http = FakeHttp().add('GET', 'https://dav.example.org/cal/ben/personal/r.ics', 200,
                              ICS_UTC.replace('DURATION:PT30M', 'RRULE:FREQ=WEEKLY'))
        cal = self.cal(http)
        when = (datetime.datetime(2026, 12, 19, 10, tzinfo=TZ), datetime.datetime(2026, 12, 19, 11, tzinfo=TZ))
        for event_id in ('/cal/ben/personal/e4.ics#20261217T090000Z', 'https://evil.example/cal/ben/personal/x.ics',
                         '/cal/ben/other/x.ics', '../../other/x.ics', '/cal/ben/personal/', 'x.ics?a=b', ''):
            with self.assertRaises(ConnectorError, msg=event_id) as caught:
                cal.delete(event_id)
            self.assertEqual(caught.exception.kind, 'bad_request')
        with self.assertRaises(ConnectorError) as caught:
            cal.move('r.ics', *when)
        self.assertEqual(caught.exception.kind, 'bad_request')
        self.assertEqual([c.method for c in http.calls], ['GET'])

    def test_delete_and_errors(self):
        http = FakeHttp().add('DELETE', 'https://dav.example.org/cal/ben/personal/e1.ics', 204, b'')
        http.add('DELETE', 'https://dav.example.org/cal/ben/personal/gone.ics', 404, b'')
        cal = self.cal(http)
        cal.delete('/cal/ben/personal/e1.ics')
        with self.assertRaises(ConnectorError) as caught:
            cal.delete('gone.ics')
        self.assertEqual(caught.exception.kind, 'not_found')
        evil = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><d:multistatus xmlns:d="DAV:"/>'
        utf16 = evil.decode().replace('?>', ' encoding="utf-16"?>', 1)
        for body in (utf16.encode('utf-16'), utf16.encode('utf-16-le'), utf16.encode('utf-16-be'),
                     b'<?xml version="1.0" encoding="iso-8859-9"?><d:multistatus xmlns:d="DAV:"/>',
                     b'<?xml version="1.0" encoding=\'windows-1254\'?><d:multistatus xmlns:d="DAV:"/>',
                     '<d:multistatus xmlns:d="DAV:"><d:href>\u015f</d:href></d:multistatus>'.encode('iso-8859-9')):
            with patch.object(caldav_cal.ET, 'fromstring', side_effect=AssertionError('parsed')):
                with self.assertRaises(ConnectorError, msg=body[:40]) as caught:
                    caldav_cal.parse_multistatus(body)
            self.assertEqual(caught.exception.kind, 'network')
        ok = '\ufeff<?xml version="1.0" encoding="UTF-8"?>'.encode('utf-8') + multistatus([('/a.ics', ICS_DAY)])[38:]
        self.assertEqual(caldav_cal.parse_multistatus(ok)[0][0], '/a.ics')
        http.add('REPORT', DAV, 207, evil)
        with self.assertRaises(ConnectorError) as caught:
            cal.events(NOW, NOW + datetime.timedelta(days=1))
        self.assertEqual(caught.exception.kind, 'network')
        with self.assertRaises(ConnectorError) as caught:
            self.cal(http, url='http://dav.example.org/cal/')
        self.assertEqual(caught.exception.kind, 'bad_request')

    def test_ics_helpers(self):
        self.assertEqual(caldav_cal.escape_text('a,b;c\\d\ne'), 'a\\,b\\;c\\\\d\\ne')
        self.assertEqual(caldav_cal.unescape_text('a\\,b\\;c\\\\d\\ne\\Nf'), 'a,b;c\\d\ne\nf')
        long_line = 'SUMMARY:' + 'ğüşıöç' * 30
        folded = caldav_cal.fold(long_line)
        self.assertTrue(all(len(part.encode()) <= 75 for part in folded.split('\r\n')))
        self.assertEqual(caldav_cal.unfold(folded), [long_line])
        self.assertEqual(caldav_cal.parse_line('DESCRIPTION;ALTREP="http://x/a:b;c":Metin: iki'),
                         ('DESCRIPTION', {'ALTREP': 'http://x/a:b;c'}, 'Metin: iki'))
        self.assertEqual(caldav_cal.parse_duration('P1DT2H'), datetime.timedelta(days=1, hours=2))
        self.assertEqual(caldav_cal.parse_duration('-PT15M'), -datetime.timedelta(minutes=15))
        windows = caldav_cal.parse_time(({'TZID': 'Turkey Standard Time'}, '20261217T150000'), UTC)[0]
        self.assertEqual(windows.utcoffset(), datetime.timedelta(hours=3))
        floating = caldav_cal.parse_time(({}, '20261217T150000'), TZ)[0]
        self.assertEqual(floating, datetime.datetime(2026, 12, 17, 15, tzinfo=TZ))
        mozilla = caldav_cal.parse_time(({'TZID': '/mozilla.org/20050126_1/Europe/Istanbul'}, '20261217T150000'),
                                        UTC)[0]
        self.assertEqual(mozilla.utcoffset(), datetime.timedelta(hours=3))
        unknown = caldav_cal.parse_time(({'TZID': 'Mars/Olympus'}, '20261217T150000'), TZ)[0]
        self.assertEqual(unknown.tzinfo, TZ)


# --- Hava durumu ----------------------------------------------------------------------------------------
FORECAST = {'latitude': 39.93, 'longitude': 32.86, 'daily': {
    'time': ['2026-12-17'], 'weather_code': [61], 'temperature_2m_max': [9.6], 'temperature_2m_min': [1.4],
    'precipitation_probability_max': [70]}}


class WeatherTest(TempDirTest):
    def test_forecast_with_coordinates(self):
        http = FakeHttp().add('GET', weather.FORECAST_URL, 200, FORECAST)
        found = weather.OpenMeteoWeather(self.dir, {'place': 'Ankara', 'lat': 39.92573, 'lon': 32.86651}, TZ,
                                         http, Clock())
        result = found.forecast(datetime.date(2026, 12, 17))
        self.assertEqual(result, {'summary_tr': 'hafif yağmurlu', 'tmin': 1, 'tmax': 10, 'precip_prob': 70,
                                  'place': 'Ankara'})
        query = http.calls[0].query
        self.assertEqual((query['latitude'], query['longitude']), (['39.93'], ['32.87']))
        self.assertEqual(query['timezone'], ['Europe/Istanbul'])
        self.assertEqual((query['start_date'], query['end_date']), (['2026-12-17'], ['2026-12-17']))
        self.assertIn('weather_code', query['daily'][0])
        found.forecast(datetime.date(2026, 12, 17))
        self.assertEqual(len(http.calls), 1)  # 30 dk önbellek

    def test_place_only_geocodes_once_and_caches_in_config(self):
        base.save_config(self.dir, {'weather': {'place': 'Kars'}, 'timezone': 'Europe/Istanbul'})
        http = FakeHttp().add('GET', weather.GEOCODE_URL, 200, {'results': [
            {'name': 'Kars', 'latitude': 44.1, 'longitude': -103.0, 'country_code': 'US'},
            {'name': 'Kars', 'latitude': 40.60201, 'longitude': 43.09502, 'country_code': 'TR'}]})
        http.add('GET', weather.FORECAST_URL, 200, lambda call: dict(FORECAST, daily=dict(
            FORECAST['daily'], time=[call.query['start_date'][0]], weather_code=[73])))
        found = connectors.load_connectors(self.dir, enabled=('weather',), http=http, clock=Clock())['weather']
        self.assertEqual(found.forecast(datetime.date(2026, 12, 17))['summary_tr'], 'karlı')
        self.assertEqual(found.forecast(datetime.date(2026, 12, 18))['place'], 'Kars')
        self.assertEqual(len(http.find('GET', weather.GEOCODE_URL)), 1)
        self.assertEqual(http.calls[0].query['name'], ['Kars'])
        self.assertEqual(http.find('GET', weather.FORECAST_URL)[0].query['latitude'], ['40.60'])
        saved = base.load_config(self.dir)['weather']
        self.assertEqual((saved['lat'], saved['lon']), (40.602, 43.095))
        again = connectors.load_connectors(self.dir, enabled='weather', http=http, clock=Clock())['weather']
        again.forecast(datetime.date(2026, 12, 19))
        self.assertEqual(len(http.find('GET', weather.GEOCODE_URL)), 1)

    def test_range_errors_and_codes(self):
        http = FakeHttp().add('GET', weather.FORECAST_URL, 400, {'error': True, 'reason': 'bad'})
        found = weather.OpenMeteoWeather(None, {'place': 'Ankara', 'lat': 39.9, 'lon': 32.8}, TZ, http, Clock())
        for day in (datetime.date(2026, 12, 15), datetime.date(2027, 1, 1)):
            with self.assertRaises(ConnectorError) as caught:
                found.forecast(day)
            self.assertEqual(caught.exception.kind, 'bad_request')
        self.assertEqual(http.calls, [])
        with self.assertRaises(ConnectorError) as caught:
            found.forecast(datetime.date(2026, 12, 31))
        self.assertEqual(caught.exception.kind, 'bad_request')
        http = FakeHttp().add('GET', weather.GEOCODE_URL, 200, {'generationtime_ms': 0.1})
        with self.assertRaises(ConnectorError) as caught:
            weather.OpenMeteoWeather(None, {'place': 'Yokköy'}, TZ, http, Clock()).forecast(datetime.date(2026, 12, 17))
        self.assertEqual(caught.exception.kind, 'not_found')
        self.assertEqual(weather.summary_tr(0), 'açık')
        self.assertEqual(weather.summary_tr(2), 'parçalı bulutlu')
        self.assertEqual(weather.summary_tr(95), 'gök gürültülü sağanaklı')
        self.assertEqual(weather.summary_tr(42), '')
        self.assertEqual(weather.summary_tr(None), '')
        with self.assertRaises(ConnectorError):
            weather.OpenMeteoWeather(None, {}, TZ, http, Clock())


# --- E-posta metni --------------------------------------------------------------------------------------
class MailText(unittest.TestCase):
    def test_trim_rules(self):
        cases = [
            ('Tamam.\n\n-----Original Message-----\nFrom: Ali\nSent: dün\n', 'Tamam.'),
            ('Olur.\n\n________________________________\nKimden: Ali <a@b.c>\nGönderildi: Salı\n', 'Olur.'),
            ('Geliyorum.\n\nFrom: Ali <a@b.c>\nDate: Tue\nSubject: x\n\neski', 'Geliyorum.'),
            ('Selam\n\niPhone\'umdan gönderildi', 'Selam'),
            ('Bak:\n\n---------- Forwarded message ---------\nFrom: Banka <b@c.d>\nDate: Tue\n\nHesap özeti',
             'Bak:\n\n---------- Forwarded message ---------\nFrom: Banka <b@c.d>\nDate: Tue\n\nHesap özeti'),
            ('> yalnız alıntı\n> başka', '> yalnız alıntı\n> başka'),
            ('On a sunny day we went out.\nHe wrote: hello', 'On a sunny day we went out.\nHe wrote: hello'),
        ]
        for text, expected in cases:
            self.assertEqual(mailtext.trim_reply(text), expected, text)

    def test_header_and_html_helpers(self):
        self.assertEqual(mailtext.decode_header_value('=?iso-8859-9?q?=DE=FEk?= ve =?utf-8?b?xLA=?='), 'Şşk ve İ')
        self.assertEqual(mailtext.decode_header_value('=?bogus?q?x?='), 'x')
        self.assertEqual(imap_mail.search_word('İsmail'), 'smail')
        self.assertEqual(imap_mail.search_word('ılık'), 'lık')
        self.assertEqual(imap_mail.search_word('iş'), 'iş')
        self.assertEqual(mailtext.sender_of('"Yılmaz, Ayşe" <ayse@example.org>'), ('Yılmaz, Ayşe', 'ayse@example.org'))
        raw = 'Subject: Gülü\r\n\r\nx'.encode('utf-8')
        self.assertEqual(mailtext.decode_header_value(email.message_from_bytes(raw)['Subject']), 'Gülü')
        self.assertEqual(mailtext.html_to_text('<blockquote>yalnız alıntı</blockquote>'), 'yalnız alıntı')
        self.assertEqual(mailtext.html_to_text('<head><title>x</title><body>Merhaba<br>dünya'), 'Merhaba\ndünya')


# --- Kurulum aracı (connect_accounts.py) --------------------------------------------------------------------
class SetupCli(TempDirTest):
    def run_cli(self, *argv, **kwargs):
        out = io.StringIO()
        code = connect_accounts.main(['--dir', str(self.dir), *argv], out=out, **kwargs)
        return code, out.getvalue()

    def test_imap_without_check_stores_secret_separately(self):
        source = Path(self._tmp.name) / 'sifre.txt'
        source.write_text(IMAP_PW + '\nikinci satır\n')
        os.chmod(source, 0o644)
        code, out = self.run_cli('imap', '--host', 'imap.yandex.com', '--user', 'ben@yandex.com', '--password-file',
                                 str(source), '--archive-folder', '', '--no-check')
        self.assertEqual(code, 0)
        self.assertNotIn(IMAP_PW, out)
        self.assertIn('başkalarınca okunabilir', out)
        self.assertEqual((self.dir / 'imap_password').read_text(), IMAP_PW + '\n')
        self.assertEqual(mode(self.dir / 'imap_password'), 0o600)
        config = base.load_config(self.dir)
        self.assertNotIn(IMAP_PW, (self.dir / 'connectors.json').read_text())
        self.assertEqual(config['mail'], {'backend': 'imap', 'host': 'imap.yandex.com', 'port': 993,
                                          'user': 'ben@yandex.com', 'smtp_host': '', 'smtp_port': 465,
                                          'smtp_security': 'ssl', 'archive_folder': ''})
        self.assertEqual(config['timezone'], 'Europe/Istanbul')

    def test_imap_check_prompts_for_password(self):
        asked = []
        with patch.object(IMAP, 'IMAP4_SSL', FakeIMAP), use_server(FakeImapServer(sample_messages())):
            code, out = self.run_cli('imap', '--host', 'imap.example.org', '--user', 'ben@example.org',
                                     ask_secret=lambda prompt: asked.append(prompt) or IMAP_PW)
        self.assertEqual(code, 0)
        self.assertEqual(len(asked), 1)
        self.assertIn('1 okunmamış', out)
        self.assertNotIn(IMAP_PW, out)

    def test_caldav_weather_status_and_revoke(self):
        source = Path(self._tmp.name) / 'dav.txt'
        source.write_text(DAV_PW)
        os.chmod(source, 0o600)
        http = FakeHttp().add('REPORT', DAV, 207, multistatus([('/cal/ben/personal/e2.ics', ICS_UTC)]))
        code, out = self.run_cli('caldav', '--url', DAV, '--user', 'ben', '--password-file', str(source), http=http)
        self.assertEqual(code, 0, out)
        self.assertIn('Bağlantı denendi', out)
        code, out = self.run_cli('weather', '--place', 'Ankara', '--lat', '39.93', '--lon', '32.86')
        self.assertEqual(code, 0)
        code, out = self.run_cli('status')
        self.assertIn('takvim: hazır (caldav)', out)
        self.assertIn('hava durumu: hazır (open-meteo)', out)
        self.assertIn('e-posta: bağlı değil', out)
        self.assertIn('REHBER_CONNECTORS=calendar,weather', out)
        self.assertIn('izin 700', out)
        for secret in SECRETS:
            self.assertNotIn(secret, out)
        code, out = self.run_cli('revoke', 'caldav')
        self.assertFalse((self.dir / 'caldav_password').exists())
        self.assertNotIn('calendar', base.load_config(self.dir))
        code, out = self.run_cli('caldav', '--url', 'http://dav.example.org/', '--user', 'ben', '--password-file',
                                 str(source))
        self.assertEqual(code, 1)
        self.assertIn('Olmadı', out)

    def test_google_consent_and_revoke(self):
        source = Path(self._tmp.name) / 'client_secret_123.json'
        source.write_text(json.dumps(CLIENT_DOC))
        http = FakeHttp().add('POST', google_oauth.TOKEN_URL, 200, {
            'access_token': ACCESS, 'refresh_token': REFRESH, 'expires_in': 3600,
            'scope': ' '.join(s for s in google_oauth.SCOPES if s != google_oauth.CONTACTS_READONLY)})
        http.add('POST', google_oauth.REVOKE_URL, 200, b'')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        threads = []

        def browser(url):
            query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))

            def visit():
                target = query['redirect_uri'] + '/?' + urllib.parse.urlencode({'code': 'K', 'state': query['state']})
                with opener.open(target, timeout=5) as resp:
                    resp.read()
            thread = threading.Thread(target=visit)
            thread.start()
            threads.append(thread)

        code, out = self.run_cli('google', '--client-secret', str(source), http=http, open_browser=browser)
        for thread in threads:
            thread.join(5)
        self.assertEqual(code, 0, out)
        self.assertIn('Google bağlandı: e-posta, takvim.', out)
        self.assertIn('kişiler', out)
        config = base.load_config(self.dir)
        self.assertEqual((config['mail'], config['calendar']), ({'backend': 'google'}, {'backend': 'google'}))
        self.assertNotIn('contacts', config)
        for secret in SECRETS:
            self.assertNotIn(secret, out)
            self.assertNotIn(secret, (self.dir / 'connectors.json').read_text())
        self.assertEqual(sorted(connectors.load_connectors(self.dir, http=FakeHttp())), ['calendar', 'mail'])
        code, out = self.run_cli('revoke', 'google', '--forget-client', http=http)
        self.assertIn('iptal edildi', out)
        self.assertEqual(base.load_config(self.dir), {'timezone': 'Europe/Istanbul'})
        self.assertFalse((self.dir / google_oauth.TOKEN_FILE).exists())
        self.assertFalse((self.dir / google_oauth.CLIENT_FILE).exists())


if __name__ == '__main__':
    unittest.main()
