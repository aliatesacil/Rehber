"""Google OAuth 2.0 (yüklü uygulama): PKCE + yerel geri dönüş adresi, tek belirteç Gmail + Takvim + Kişiler için.

Kullanıcı Google Cloud'da kendi projesinde "Masaüstü uygulaması" türünde bir OAuth istemcisi açar ve indirdiği
`client_secret*.json` dosyasını `connect_accounts.py google --client-secret DOSYA` ile verir. Dosya yapılandırma
klasörüne 0600 kopyalanır (`google_client.json`). Onay kullanıcının kendi tarayıcısında olur: program 127.0.0.1 üstünde
rastgele bir kapıda tek seferlik bir HTTP sunucusu açar, Google oraya `?code=&state=` ile döner; `state` tutmazsa
istek reddedilir. Kod PKCE doğrulayıcısıyla (S256) belirtece çevrilir ve `google_token.json` (0600) olarak saklanır.

Adresler sabittir: istemci dosyasındaki `auth_uri` / `token_uri` kullanılmaz (değiştirilmiş bir dosya kodu ya da
belirteci başka bir yere gönderemesin). Erişim belirteci süresi dolmadan 60 s önce yenilenir; 401 gelirse bir kez
yenilenip yeniden denenir. `revoke` belirteci Google'da iptal eder ve yerel dosyayı siler.

Belirteçler hiçbir zaman yazdırılmaz, günlüğe ve hata iletisine konmaz (`Secret`). Yetkilendirme kodu da: geri
dönüş sunucusu istek satırını günlüğe yazmaz.

Telefondan bağlama (TELEFONSUZ_AJAN.md §4.15, `WebConsent`): kullanıcının "Web application" türündeki kendi istemcisi
(`client_secret_web.json`, ya da üst anahtarı "web" olan bir `client_secret*.json`, 0600) ve sunucunun herkese açık
https adresi (`REHBER_PUBLIC_URL`) gerekir; Google `<REHBER_PUBLIC_URL>/v1/connectors/google/callback` adresine döner.
`state` tek kullanımlıktır ve 10 dk geçerlidir; PKCE doğrulayıcısıyla birlikte yalnız RAM'de durur. Belirteç aynı
`google_token.json`'a yazılır (`"client": "web"` ile), böylece `GoogleAuth` yenilemede web istemcisini kullanır.
Yükleme akışı (127.0.0.1 geri dönüşü) olduğu gibi kalır.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import secrets
import socketserver
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from .base import (
    LOG,
    ConnectorError,
    Secret,
    epoch,
    parse_json,
    query_url,
    raise_for_status,
    read_private,
    remove_private,
    status_kind,
    urllib_http,
    write_private,
)

AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN_URL = 'https://oauth2.googleapis.com/token'
REVOKE_URL = 'https://oauth2.googleapis.com/revoke'

GMAIL_READONLY = 'https://www.googleapis.com/auth/gmail.readonly'
GMAIL_SEND = 'https://www.googleapis.com/auth/gmail.send'
GMAIL_MODIFY = 'https://www.googleapis.com/auth/gmail.modify'
CALENDAR_EVENTS = 'https://www.googleapis.com/auth/calendar.events'
CONTACTS_READONLY = 'https://www.googleapis.com/auth/contacts.readonly'
SCOPES = (GMAIL_READONLY, GMAIL_SEND, GMAIL_MODIFY, CALENDAR_EVENTS, CONTACTS_READONLY)

# Bir bağlayıcının çalışması için verilmiş olması gereken izinler (herhangi biri yeter).
SERVICE_SCOPES = {
    'mail': (GMAIL_READONLY, GMAIL_MODIFY),
    'calendar': (CALENDAR_EVENTS,),
    'contacts': (CONTACTS_READONLY,),
}

CLIENT_FILE = 'google_client.json'
TOKEN_FILE = 'google_token.json'
WEB_CLIENT_FILE = 'client_secret_web.json'
CALLBACK_PATH = '/v1/connectors/google/callback'
WEB_STATE_TTL_S = 600
WEB_MAX_PENDING = 8
REFRESH_MARGIN_S = 60
HTTP_TIMEOUT_S = 10
CONSENT_TIMEOUT_S = 300
FORBIDDEN_PORTS = (8090,)  # masa köprüsünün kapısı: geri dönüş sunucusu oraya oturmaz

_RATE_REASONS = {'rateLimitExceeded', 'userRateLimitExceeded', 'RESOURCE_EXHAUSTED', 'quotaExceeded',
                 'RATE_LIMIT_EXCEEDED', 'dailyLimitExceeded'}
_DISABLED_REASONS = {'accessNotConfigured', 'SERVICE_DISABLED'}
_SCOPE_REASONS = {'insufficientPermissions', 'ACCESS_TOKEN_SCOPE_INSUFFICIENT'}


# --- PKCE ------------------------------------------------------------------------------------------------
def code_challenge(verifier):
    """RFC 7636 S256: BASE64URL(SHA256(ASCII(verifier))), dolgu yok."""
    digest = hashlib.sha256(str(verifier).encode('ascii')).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b'=').decode('ascii')


def pkce_pair():
    """(doğrulayıcı, meydan okuma). Doğrulayıcı 64 karakter, [A-Za-z0-9-_] (RFC 7636: 43–128)."""
    verifier = secrets.token_urlsafe(48)
    return verifier, code_challenge(verifier)


# --- İstemci dosyası -------------------------------------------------------------------------------------
def parse_client(data):
    """client_secret*.json → {'client_id', 'client_secret': Secret}. Yalnız "installed" (Masaüstü) türü."""
    try:
        doc = json.loads(data.decode('utf-8') if isinstance(data, bytes) else data)
    except (UnicodeDecodeError, ValueError):
        raise ConnectorError('not_configured', 'Google client file is not valid JSON') from None
    if not isinstance(doc, dict):
        raise ConnectorError('not_configured', 'Google client file is not valid JSON')
    if 'installed' not in doc:
        if 'web' in doc:
            raise ConnectorError('not_configured', 'Google client must be of type "Desktop app" (installed), not web')
        raise ConnectorError('not_configured', 'Google client file has no "installed" section')
    section = doc['installed']
    client_id = str(section.get('client_id') or '').strip() if isinstance(section, dict) else ''
    if not client_id.endswith('.apps.googleusercontent.com'):
        raise ConnectorError('not_configured', 'Google client file has no valid client_id')
    return {'client_id': client_id, 'client_secret': Secret(str(section.get('client_secret') or '').strip())}


def load_client(config_dir):
    return parse_client(read_private(Path(config_dir) / CLIENT_FILE))


def parse_web_client(data):
    """client_secret*.json → {'client_id', 'client_secret': Secret}. Yalnız "web" (Web application) türü."""
    try:
        doc = json.loads(data.decode('utf-8') if isinstance(data, bytes) else data)
    except (UnicodeDecodeError, ValueError):
        raise ConnectorError('not_configured', 'Google web client file is not valid JSON') from None
    section = doc.get('web') if isinstance(doc, dict) else None
    if not isinstance(section, dict):
        raise ConnectorError('not_configured', 'Google client file has no "web" section (Web application client)')
    client_id = str(section.get('client_id') or '').strip()
    if not client_id.endswith('.apps.googleusercontent.com'):
        raise ConnectorError('not_configured', 'Google web client file has no valid client_id')
    secret = str(section.get('client_secret') or '').strip()
    if not secret:
        raise ConnectorError('not_configured', 'Google web client file has no client_secret')
    return {'client_id': client_id, 'client_secret': Secret(secret)}


def load_web_client(config_dir):
    """`client_secret_web.json`; yoksa klasördeki üst anahtarı "web" olan ilk `client_secret*.json` (ada göre).
    Dosya 0600 olmalı (read_private); bulunamazsa `not_configured`."""
    config_dir = Path(config_dir)
    first = config_dir / WEB_CLIENT_FILE
    if first.exists() or first.is_symlink():
        return parse_web_client(read_private(first))
    try:
        candidates = sorted(p for p in config_dir.glob('client_secret*.json') if p.name != WEB_CLIENT_FILE)
    except OSError:
        candidates = []
    for path in candidates:
        try:
            return parse_web_client(read_private(path))
        except ConnectorError:
            continue
    raise ConnectorError('not_configured', f'{WEB_CLIENT_FILE} missing (Web application OAuth client)')


def web_redirect_uri(public_url):
    """REHBER_PUBLIC_URL → Google'ın döneceği adres. Yalnız https; kullanıcı bilgisi, sorgu ve parça yok."""
    raw = str(public_url or '').strip()
    try:
        parts = urllib.parse.urlsplit(raw)
        host = parts.hostname
        parts.port  # noqa: B018 - geçersiz kapı ValueError verir
    except ValueError:
        raise ConnectorError('not_configured', 'REHBER_PUBLIC_URL is not a valid address') from None
    if parts.scheme != 'https' or not host:
        raise ConnectorError('not_configured', 'REHBER_PUBLIC_URL must be an https:// address')
    if parts.username or parts.password or parts.query or parts.fragment or any(c.isspace() for c in raw):
        raise ConnectorError('not_configured', 'REHBER_PUBLIC_URL must be a plain https:// address')
    return raw.rstrip('/') + CALLBACK_PATH


class WebConsent:
    """Telefondan Google onayı (§4.15). `start` → Google onay adresi; `finish(state, code)` → belirteç kaydı.

    Bekleyen her onay {state: doğrulayıcı, geri dönüş adresi, istemci, zaman} yalnız RAM'de; `state` tek kullanımlık
    (ilk geri dönüşte silinir, başarısız olsa da), `ttl_s` sonra geçersiz, en çok `max_pending` bekleyen (en eskisi
    düşer). Kod, doğrulayıcı ve belirteç hiçbir iletiye ve günlüğe girmez."""

    def __init__(self, ttl_s=WEB_STATE_TTL_S, max_pending=WEB_MAX_PENDING, clock=time.monotonic):
        self.ttl_s = float(ttl_s)
        self.max_pending = int(max_pending)
        self.clock = clock
        self._lock = threading.Lock()
        self._pending = {}

    def __len__(self):
        with self._lock:
            return len(self._pending)

    def _sweep(self, now_s):
        for state in [s for s, item in self._pending.items() if now_s - item['at'] > self.ttl_s]:
            del self._pending[state]

    def start(self, config_dir, public_url, scopes=SCOPES):
        """Döner: (onay adresi, geri dönüş adresi). Adres yoksa ya da web istemcisi yoksa `not_configured`."""
        redirect_uri = web_redirect_uri(public_url)
        client = load_web_client(config_dir)
        verifier, challenge = pkce_pair()
        state = secrets.token_urlsafe(32)
        with self._lock:
            now_s = self.clock()
            self._sweep(now_s)
            while len(self._pending) >= self.max_pending:
                oldest = min(self._pending, key=lambda s: self._pending[s]['at'])
                del self._pending[oldest]
            self._pending[state] = {'verifier': verifier, 'redirect_uri': redirect_uri, 'client': client,
                                    'at': now_s}
        return authorization_url(client['client_id'], redirect_uri, challenge, state, scopes), redirect_uri

    def take(self, state):
        """Bekleyen onayı alır ve siler (tek kullanımlık). Bilinmeyen, kullanılmış ya da süresi dolmuş: `auth`."""
        state = str(state or '')
        with self._lock:
            now_s = self.clock()
            found = None
            for known in list(self._pending):
                if secrets.compare_digest(known.encode('ascii'), state.encode('utf-8', 'replace')):
                    found = self._pending.pop(known)
                    break
            self._sweep(now_s)
        if found is None:
            raise ConnectorError('auth', 'unknown or used consent state')
        if now_s - found['at'] > self.ttl_s:
            raise ConnectorError('auth', 'consent state expired')
        return found

    def finish(self, config_dir, state, code, http=None, clock=None):
        """Geri dönüş: `state` denetlenir, kod PKCE ile belirtece çevrilir ve `google_token.json`'a (0600) yazılır.
        Döner: belirteç kaydı."""
        return self.complete(config_dir, self.take(state), code, http=http, clock=clock)

    @staticmethod
    def complete(config_dir, pending, code, http=None, clock=None):
        """`take`'in verdiği bekleyen onay + Google'ın kodu → belirteç (`"client": "web"`), `google_token.json`."""
        code = str(code or '')
        if not code or len(code) > 2048 or any(c.isspace() or not c.isprintable() for c in code):
            raise ConnectorError('bad_request', 'no authorization code')
        record = exchange_code(pending['client'], code, pending['verifier'], pending['redirect_uri'], http=http,
                               clock=clock)
        record['client'] = 'web'
        save_token(config_dir, record)
        return record


def install_client_file(source, config_dir):
    """Kullanıcının indirdiği istemci dosyasını denetleyip yapılandırma klasörüne 0600 kopyalar."""
    try:
        data = Path(source).expanduser().read_bytes()
    except OSError:
        raise ConnectorError('not_configured', 'Google client file cannot be read') from None
    parse_client(data)
    return write_private(Path(config_dir) / CLIENT_FILE, data)


# --- Belirteç dosyası ------------------------------------------------------------------------------------
def _token_record(doc, previous=None, now_s=0.0):
    access = str(doc.get('access_token') or '')
    if not access:
        raise ConnectorError('auth', 'Google returned no access token')
    refresh = str(doc.get('refresh_token') or '') or (previous or {}).get('refresh_token', '')
    try:
        expires_in = max(0, int(doc.get('expires_in', 3600)))
    except (TypeError, ValueError):
        expires_in = 3600
    scope = str(doc.get('scope') or (previous or {}).get('scope', ''))
    return {'access_token': access, 'refresh_token': refresh, 'expires_at': int(now_s + expires_in),
            'scope': scope, 'token_type': str(doc.get('token_type') or 'Bearer')}


def save_token(config_dir, record):
    return write_private(Path(config_dir) / TOKEN_FILE, json.dumps(record, indent=2) + '\n')


def load_token(config_dir):
    try:
        doc = json.loads(read_private(Path(config_dir) / TOKEN_FILE).decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        raise ConnectorError('not_configured', 'Google token file is damaged') from None
    if not isinstance(doc, dict) or not (doc.get('refresh_token') or doc.get('access_token')):
        raise ConnectorError('not_configured', 'Google token file is damaged')
    return doc


def granted_scopes(config_dir):
    try:
        return set(str(load_token(config_dir).get('scope', '')).split())
    except ConnectorError:
        return set()


def _form(fields):
    return urllib.parse.urlencode(fields).encode('ascii')


def _token_post(http, fields):
    status, _headers, data = http('POST', TOKEN_URL, {'Content-Type': 'application/x-www-form-urlencoded',
                                                      'Accept': 'application/json'}, _form(fields), HTTP_TIMEOUT_S)
    if status == 400 or status == 401:
        reason = ''
        try:
            reason = str(parse_json(data).get('error', ''))
        except ConnectorError:
            pass
        if reason in ('invalid_grant', 'invalid_client', 'unauthorized_client', ''):
            raise ConnectorError('auth', f'Google token request refused ({reason or status}); '
                                         'run connect_accounts.py google again')
        raise ConnectorError('bad_request', f'Google token request refused ({reason})')
    raise_for_status(status, 'Google token')
    return parse_json(data, 'Google token')


def exchange_code(client, code, verifier, redirect_uri, http=None, clock=None):
    """Yetkilendirme kodu + PKCE doğrulayıcısı → belirteç kaydı (dict)."""
    http = http or urllib_http
    fields = {'code': code, 'client_id': client['client_id'], 'redirect_uri': redirect_uri,
              'grant_type': 'authorization_code', 'code_verifier': verifier}
    if client['client_secret']:
        fields['client_secret'] = client['client_secret'].reveal()
    record = _token_record(_token_post(http, fields), now_s=epoch(clock))
    if not record['refresh_token']:
        raise ConnectorError('auth', 'Google returned no refresh token; remove the app at '
                                     'myaccount.google.com/permissions and connect again')
    return record


# --- Yerel geri dönüş sunucusu ----------------------------------------------------------------------------
_PAGE = ('<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>{title}</title></head>'
         '<body><h1>{title}</h1><p>{text}</p></body></html>')


class _Handler(BaseHTTPRequestHandler):
    server_version = 'rehber-baglanti'
    sys_version = ''
    timeout = 5  # tarayıcının boş bıraktığı ön bağlantı (preconnect) bekleme döngüsünü kilitlemesin

    def log_message(self, format, *args):  # noqa: A002 - istek satırında yetkilendirme kodu var: yazılmaz
        return

    def _page(self, status, title, text):
        body = _PAGE.format(title=html.escape(title), text=html.escape(text)).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        parts = urllib.parse.urlsplit(self.path)
        if parts.path != '/':
            self._page(404, 'Bulunamadı', 'Bu adres kullanılmıyor.')
            return
        query = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
        state = (query.get('state') or [''])[0]
        if not secrets.compare_digest(state.encode('utf-8', 'replace'), self.server.expected_state.encode('ascii')):
            self.server.refused += 1
            self._page(400, 'Geçersiz istek', 'Bu istek bu bağlantı denemesine ait değil; reddedildi.')
            return
        if query.get('error'):
            self.server.result = ('error', str(query['error'][0])[:64])
            self._page(200, 'İzin verilmedi', 'Google izni verilmedi. Uçbirime dönebilirsin.')
            return
        code = (query.get('code') or [''])[0]
        if not code:
            self._page(400, 'Geçersiz istek', 'Kod yok.')
            return
        self.server.result = ('code', code)
        self._page(200, 'Bağlantı tamam', 'Google hesabı bağlandı. Bu sekmeyi kapatıp uçbirime dönebilirsin.')


class _Server(socketserver.TCPServer):
    allow_reuse_address = False

    def __init__(self, expected_state):
        self.expected_state = expected_state
        self.result = None
        self.refused = 0
        super().__init__(('127.0.0.1', 0), _Handler)

    def handle_error(self, request, client_address):  # yığın izi yazdırma (yol yetkilendirme kodunu taşır)
        LOG.warning('OAuth geri dönüş isteği işlenemedi')


class LoopbackReceiver:
    """127.0.0.1 üstünde rastgele kapıda tek seferlik geri dönüş sunucusu. `wait()` → yetkilendirme kodu."""

    def __init__(self, state=None):
        self.state = state or secrets.token_urlsafe(24)
        server = None
        for _ in range(5):
            server = _Server(self.state)
            if server.server_address[1] not in FORBIDDEN_PORTS:
                break
            server.server_close()
            server = None
        if server is None:
            raise ConnectorError('network', 'no free loopback port')
        self._server = server
        self.port = server.server_address[1]
        self.redirect_uri = f'http://127.0.0.1:{self.port}'

    @property
    def refused(self):
        return self._server.refused

    def wait(self, timeout=CONSENT_TIMEOUT_S, clock=time.monotonic):
        deadline = clock() + timeout
        self._server.timeout = 0.5
        while self._server.result is None:
            if clock() >= deadline:
                raise ConnectorError('auth', 'no answer from the browser in time')
            self._server.handle_request()
        kind, value = self._server.result
        if kind == 'error':
            raise ConnectorError('auth', f'consent not given ({value})')
        return value

    def close(self):
        self._server.server_close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def authorization_url(client_id, redirect_uri, challenge, state, scopes=SCOPES):
    return query_url(AUTH_URL, {
        'client_id': client_id, 'redirect_uri': redirect_uri, 'response_type': 'code',
        'scope': ' '.join(scopes), 'code_challenge': challenge, 'code_challenge_method': 'S256',
        'state': state, 'access_type': 'offline', 'prompt': 'consent',
    })


def run_consent_flow(config_dir, http=None, open_browser=None, timeout=CONSENT_TIMEOUT_S, out=None, clock=None,
                     scopes=SCOPES):
    """Kullanıcının tarayıcısında onay → belirteç `google_token.json` (0600). Döner: belirteç kaydı.

    `open_browser(url)` varsayılan olarak webbrowser.open; testler sahtesini verir."""
    client = load_client(config_dir)
    verifier, challenge = pkce_pair()
    with LoopbackReceiver() as receiver:
        url = authorization_url(client['client_id'], receiver.redirect_uri, challenge, receiver.state, scopes)
        if out is not None:
            out.write('Tarayıcıda Google onay sayfası açılıyor. Açılmazsa bu adresi tarayıcına yapıştır:\n')
            out.write(url + '\n')
            if hasattr(out, 'flush'):
                out.flush()
        opener = webbrowser.open if open_browser is None else open_browser
        try:
            opener(url)
        except Exception:  # noqa: BLE001 - tarayıcı açılamazsa kullanıcı adresi kendisi açar
            LOG.info('tarayıcı açılamadı; adres uçbirimde')
        code = receiver.wait(timeout)
        record = exchange_code(client, code, verifier, receiver.redirect_uri, http=http, clock=clock)
    save_token(config_dir, record)
    return record


# --- Yetkili istekler ------------------------------------------------------------------------------------
def google_error(status, data, what):
    """Google hata gövdesi → ConnectorError: kota → rate_limited, API kapalı → not_configured, eksik izin → auth."""
    reasons = set()
    try:
        error = json.loads(data.decode('utf-8')).get('error') if data else None
    except (UnicodeDecodeError, ValueError, AttributeError):
        error = None
    if isinstance(error, dict):
        reasons.add(str(error.get('status') or ''))
        for item in (error.get('errors') or []) + (error.get('details') or []):
            if isinstance(item, dict):
                reasons.add(str(item.get('reason') or ''))
    if status in (403, 429) and reasons & _RATE_REASONS:
        return ConnectorError('rate_limited', f'{what} HTTP {status} quota')
    if status == 403 and reasons & _DISABLED_REASONS:
        return ConnectorError('not_configured', f'{what}: API is not enabled in the Google Cloud project')
    if status == 403 and reasons & _SCOPE_REASONS:
        return ConnectorError('auth', f'{what}: permission not granted; run connect_accounts.py google again')
    return ConnectorError(status_kind(status), f'{what} HTTP {status}')


class GoogleAuth:
    """Tek Google belirteci (Gmail + Takvim + Kişiler). İş parçacığı güvenli; yenilenen belirteç diske yazılır."""

    def __init__(self, config_dir, http=None, clock=None):
        self._dir = Path(config_dir)
        self._http = http or urllib_http
        self._clock = clock
        self._lock = threading.Lock()
        try:  # telefondan (§4.15) alınan belirteç web istemcisiyle yenilenir
            self._web = load_token(self._dir).get('client') == 'web'
        except ConnectorError:
            self._web = False
        self._client = load_web_client(self._dir) if self._web else load_client(self._dir)
        doc = load_token(self._dir)
        if not doc.get('refresh_token'):
            raise ConnectorError('not_configured', 'Google token has no refresh token')
        self._access = Secret(doc.get('access_token') or '')
        self._refresh_token = Secret(doc.get('refresh_token') or '')
        try:
            self._expires_at = float(doc.get('expires_at') or 0)
        except (TypeError, ValueError):
            self._expires_at = 0.0
        self.scopes = frozenset(str(doc.get('scope') or '').split())
        self._save_warned = False

    def __repr__(self):
        return f'GoogleAuth(dir={str(self._dir)!r}, scopes={len(self.scopes)})'

    def allows(self, service):
        return any(scope in self.scopes for scope in SERVICE_SCOPES.get(service, ()))

    def _refresh(self):
        fields = {'grant_type': 'refresh_token', 'refresh_token': self._refresh_token.reveal(),
                  'client_id': self._client['client_id']}
        if self._client['client_secret']:
            fields['client_secret'] = self._client['client_secret'].reveal()
        now_s = epoch(self._clock)
        previous = {'refresh_token': self._refresh_token.reveal(), 'scope': ' '.join(sorted(self.scopes))}
        record = _token_record(_token_post(self._http, fields), previous, now_s)
        if self._web:
            record['client'] = 'web'
        self._access = Secret(record['access_token'])
        self._refresh_token = Secret(record['refresh_token'])
        self._expires_at = float(record['expires_at'])
        if record['scope']:
            self.scopes = frozenset(record['scope'].split())
        try:
            save_token(self._dir, record)
        except OSError:
            if not self._save_warned:  # salt okunur klasör: bellekte yenilenmiş belirteçle sürer
                LOG.warning('yenilenen Google belirteci diske yazılamadı')
                self._save_warned = True

    def access_token(self, force=False):
        with self._lock:
            if force or not self._access or epoch(self._clock) >= self._expires_at - REFRESH_MARGIN_S:
                self._refresh()
            return self._access.reveal()

    def request(self, method, url, params=None, json_body=None, what='Google'):
        """Yetkili istek; 401'de belirteç bir kez yenilenip yeniden denenir. Döner: (durum, başlıklar, gövde)."""
        full = query_url(url, params)
        body = None
        headers = {'Accept': 'application/json'}
        if json_body is not None:
            body = json.dumps(json_body, ensure_ascii=False).encode('utf-8')
            headers['Content-Type'] = 'application/json; charset=utf-8'
        for attempt in (0, 1):
            token = self.access_token(force=attempt == 1)
            status, response_headers, data = self._http(
                method, full, dict(headers, Authorization=f'Bearer {token}'), body, HTTP_TIMEOUT_S)
            if status == 401 and attempt == 0:
                continue
            return status, response_headers, data
        return status, response_headers, data

    def json(self, method, url, params=None, json_body=None, what='Google'):
        status, _headers, data = self.request(method, url, params, json_body, what)
        if not 200 <= status < 300:
            raise google_error(status, data, what)
        return parse_json(data, what) if status != 204 else {}


def revoke(config_dir, http=None):
    """Google'da belirteci iptal eder ve yerel belirteç dosyasını siler. Döner: Google'da iptal edildi mi.

    Ağ hatasında da yerel dosya silinir; kullanıcı izni myaccount.google.com/permissions'tan kaldırabilir."""
    http = http or urllib_http
    path = Path(config_dir) / TOKEN_FILE
    try:
        doc = load_token(config_dir)
    except ConnectorError:
        remove_private(path)
        return False
    token = str(doc.get('refresh_token') or doc.get('access_token') or '')
    revoked = False
    try:
        status, _headers, _data = http('POST', REVOKE_URL, {'Content-Type': 'application/x-www-form-urlencoded'},
                                       _form({'token': token}), HTTP_TIMEOUT_S)
        revoked = status == 200 or status == 400  # 400 invalid_token: zaten geçersiz
    except ConnectorError:
        revoked = False
    finally:
        remove_private(path)
    return revoked
