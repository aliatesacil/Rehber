"""Phone management: /v1/manage/* and Google's callback (docs/architecture/TELEFONSUZ_AJAN.md §4.15).

16 Dec 2026, night. The user: "Android uygulamasından bağlayıcılar eklenebilsin ve daha fazlası". The phone is not
needed for daily use (§1); these endpoints are settings and management: linking accounts (§4.14), the long-term memory
(§4.13), standing instructions (§4.11), status and forgetting the conversation context. app.py checks the bearer token
(the wristband's own: memory and instructions belong to that token's key) and X-Request-Id; here: the JSON body
(≤ 8 KiB), the operation and the JSON answer. Turkish sentences are for the phone, in the polite form.

- Memory and instructions are per request key; the connectors are server-wide (one personal server).
- Secrets (IMAP / CalDAV passwords) come only in the request body and never go back in an answer, a log line or an
  error. A password is first tried with a real login through the existing connector code, from a private (0700)
  staging folder inside the connector folder; only when that works is it saved the way connect_accounts.py saves it
  (connectors.accounts: 0600 secret file, connectors.json without secrets). A refused login leaves nothing behind.
- Connector operations that reach a service (imap, caldav, weather, revoke, test, google_start) are limited to
  RATE_LIMIT per RATE_WINDOW_S per key: the IMAP test must not become a password-guessing oracle.
- No SSRF through the phone: before any connection to a host the phone named (IMAP / SMTP host, CalDAV URL; and the
  saved ones again before `test`), the name is resolved and refused when ANY address is loopback, private, shared,
  link-local, multicast, reserved or unspecified (IPv4-mapped / NAT64 / 6to4 unwrapped); IMAP only on 993, SMTP 465 /
  587 + STARTTLS, CalDAV only on 443. REHBER_MANAGE_ALLOW_PRIVATE=1 (a personal server on the home network) allows
  loopback, private and shared addresses and other ports; link-local (cloud metadata), multicast, reserved and
  unspecified stay refused. The CalDAV attempt connects to the vetted address itself (`pinned_https`); IMAP and SMTP
  connect by name (imaplib / smtplib verify TLS against it), so a DNS-rebinding window between the check and the
  connection remains there, and later requests of the assistant resolve the saved name again without this check.
- After a write or a revoke the agent's tool router is rebuilt (app.make_router), so the assistant uses the account
  without a restart; which connectors are on is still REHBER_CONNECTORS' decision.
- Google from the phone: with REHBER_PUBLIC_URL (https) and the user's own "Web application" client in the connector
  folder, `google_start` gives the consent address; Google comes back to GET /v1/connectors/google/callback (no
  bearer token; one-time `state`, 10 min, kept in RAM with the PKCE verifier). The query string (the code) is never
  logged; the token never reaches the phone. Otherwise `not_configured` and how to link Google from the computer.
- REHBER_MANAGE=0 turns all of this off (404); on by default.
"""
import collections
import datetime
import html
import http.client as http_client
import importlib
import ipaddress
import json
import logging
import math
import os
import re
import secrets
import socket
import ssl
import stat
import threading
import time
import types
import urllib.parse
import urllib.request
from pathlib import Path

import bridge_settings
import local_vlm
import memory

LOG = logging.getLogger('rehber.manage')

PATHS = ('/v1/manage/status', '/v1/manage/memory', '/v1/manage/instructions', '/v1/manage/connectors',
         '/v1/manage/forget')
CALLBACK_PATH = '/v1/connectors/google/callback'
MAX_BODY_BYTES = 8 * 1024
RATE_LIMIT = 10
RATE_WINDOW_S = 60.0
SERVER_VERSION = 'v1'
SERVICES = ('mail', 'calendar', 'contacts', 'weather')
SERVICE_TR = {'mail': 'e-posta', 'calendar': 'takvim', 'contacts': 'kişiler', 'weather': 'hava durumu'}
WRITE_OPS = frozenset(('imap', 'caldav', 'weather', 'revoke', 'test', 'google_start'))
CONNECTOR_OPS = ('status',) + tuple(sorted(WRITE_OPS))
LIST_OPS = ('list', 'add', 'delete', 'clear')
MAX_TEXT_CHARS = 2000            # the stores give their own 'long' below this
MAX_PASSWORD_CHARS = 256
MAX_URL_CHARS = 1024
MAX_PLACE_CHARS = 80
PROBE_CACHE_S = 30.0
STAGING_MAX_AGE_S = 60.0          # a login attempt takes at most ~10 s; older staging folders are a crash's leftovers
_STAGING_RE = re.compile(r'\.deneme-[0-9a-f]{16}')
IMAP_PORT = 993
SMTP_PORTS = {465: False, 587: True}   # port -> STARTTLS
HTTPS_PORT = 443
_NAT64 = ipaddress.ip_network('64:ff9b::/96')
_THIS_NETWORK = ipaddress.ip_network('0.0.0.0/8')

# Why a host the phone named is not contacted (reason -> sentence).
REFUSED_SPEECH = {
    'private': 'Bu adres sunucunun kendi ağına çıkıyor (yerel ya da özel bir adres); güvenlik için bağlanmıyorum. '
               'Sağlayıcınızın herkese açık sunucu adresini yazın. Ev ağınızdaki kendi sunucunuzsa, sunucuda '
               'REHBER_MANAGE_ALLOW_PRIVATE=1 ayarı gerekir.',
    'forbidden': 'Bu adrese bağlanmıyorum: özel amaçlı bir ağ adresi.',
    'unresolved': 'Sunucu adı bulunamadı. Adresi kontrol edin.',
    'imap_port': 'E-posta için yalnız 993 numaralı kapı (SSL) kullanılabilir.',
    'smtp_port': 'Gönderme için yalnız 465 (SSL) ya da 587 (STARTTLS) numaralı kapı kullanılabilir; 587 STARTTLS ile, '
                 '465 onsuz.',
    'https_port': 'Takvim adresi standart https kapısını (443) kullanmalı.',
}

OK = '200 OK'
BAD = '400 Bad Request'
TOO_MANY = '429 Too Many Requests'

# The callback page: no script, no link, no referrer (its address holds the code), not framed, not cached.
PAGE_HEADERS = (
    ('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
                                "form-action 'none'; frame-ancestors 'none'"),
    ('Referrer-Policy', 'no-referrer'),
    ('X-Frame-Options', 'DENY'),
)
_PAGE_STYLE = ('body{font:1.25rem/1.6 system-ui,sans-serif;max-width:36rem;margin:2rem auto;padding:0 1rem;'
               'color-scheme:light dark}h1{font-size:1.6rem}')

# A connection attempt that did not work (the phone's words; ConnectorError.kind -> sentence).
CONNECT_SPEECH = {
    'auth': 'Giriş reddedildi. Kullanıcı adını ve uygulama şifresini kontrol edin.',
    'network': 'Sunucuya ulaşılamadı. Adresi ve kapı numarasını kontrol edin.',
    'not_found': 'Adres bulunamadı. Adresi kontrol edin.',
    'rate_limited': 'Hizmet şu an çok yoğun. Biraz sonra yeniden deneyin.',
    'bad_request': 'Sunucu bu isteği kabul etmedi. Ayarları kontrol edin.',
    'not_configured': 'Bağlayıcı klasörü kullanılamıyor. Klasör yalnız sahibine açık olmalı.',
    'failed': 'Olmadı. Biraz sonra yeniden deneyin.',
}
TEST_SPEECH = {
    'auth': 'Hesabın izni geçersiz. Bağlantıyı yeniden kurun.',
    'network': 'Hizmete şu an ulaşılamıyor. Biraz sonra yeniden deneyin.',
    'not_found': 'Aranan kayıt bulunamadı.',
    'rate_limited': 'Hizmet şu an çok yoğun. Biraz sonra yeniden deneyin.',
    'bad_request': 'Bu deneme yapılamadı.',
    'not_configured': 'Bu hesap bağlı değil.',
    'failed': 'Olmadı. Biraz sonra yeniden deneyin.',
}
GOOGLE_NOT_READY = "Google'ı telefondan bağlamak için sunucu hazır değil. Google'ı bilgisayardan bağlayabilirsiniz."
COMPUTER_HINT = 'Bilgisayarda: python3 scripts/hardware/connect_accounts.py google --client-secret DOSYA'


def enabled():
    """REHBER_MANAGE: on unless set to 0 / false / no / off."""
    return local_vlm.env_flag('REHBER_MANAGE', True)


# --- Request body -------------------------------------------------------------------------------------------------
class BodyError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status
        self.code = code


def read_json_body(env):
    """The body as a dict: application/json, Content-Length ≤ MAX_BODY_BYTES (an empty body is {})."""
    if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/json':
        raise BodyError('415 Unsupported Media Type', 'json_required')
    raw_length = str(env.get('CONTENT_LENGTH', '') or '').strip()
    try:
        length = int(raw_length) if raw_length else -1
    except ValueError:
        length = -1
    if length < 0:
        raise BodyError('411 Length Required', 'length')
    if length > MAX_BODY_BYTES:
        raise BodyError('413 Payload Too Large', 'too_large')
    if length == 0:
        return {}
    stream = env['wsgi.input']
    chunks, remaining = [], length
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    if remaining:
        raise BodyError(BAD, 'incomplete')
    try:
        body = json.loads(b''.join(chunks).decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError):   # RecursionError: '[' * 8000 fits in 8 KiB
        raise BodyError(BAD, 'bad_json') from None
    if not isinstance(body, dict):
        raise BodyError(BAD, 'bad_json')
    return body


# --- Field checks (FieldError -> 400 {ok: false, error: "bad_field", field}) -------------------------------------
class FieldError(Exception):
    def __init__(self, field):
        super().__init__(field)
        self.field = field


_LABEL_RE = re.compile(r'(?!-)[a-z0-9-]{1,63}(?<!-)')
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')


def _text(body, name, limit, required=True):
    value = body.get(name)
    if value is None and not required:
        return ''
    if not isinstance(value, str) or len(value) > limit:
        raise FieldError(name)
    return value


def clean_host(value, name='host'):
    """A host name or an IPv4 address, nothing else: no scheme, port, path, user or spaces."""
    if not isinstance(value, str):
        raise FieldError(name)
    host = value.strip().lower().rstrip('.')
    if not host or len(host) > 253 or not all(_LABEL_RE.fullmatch(label) for label in host.split('.')):
        raise FieldError(name)
    return host


def clean_port(value, name, default):
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 65535:
        raise FieldError(name)
    return value


def clean_bool(value, name, default=False):
    if value is None:
        return default
    if not isinstance(value, bool):
        raise FieldError(name)
    return value


def clean_user(value, name='user'):
    if not isinstance(value, str):
        raise FieldError(name)
    user = value.strip()
    if not user or len(user) > 254 or _CONTROL_RE.search(user):
        raise FieldError(name)
    return user


def clean_password(value, name='password'):
    """As connect_accounts.py reads one: the first line, stripped; never empty, no line breaks or NUL."""
    if not isinstance(value, str) or len(value) > MAX_PASSWORD_CHARS:
        raise FieldError(name)
    password = value.strip()
    if not password or _CONTROL_RE.search(password):
        raise FieldError(name)
    return password


def clean_https_url(value, name='url'):
    """A plain https:// address (CalDAV): host required; no user info, fragment, spaces or control characters."""
    if not isinstance(value, str):
        raise FieldError(name)
    url = value.strip()
    if not url or len(url) > MAX_URL_CHARS or _CONTROL_RE.search(url) or any(c.isspace() for c in url):
        raise FieldError(name)
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname
        parts.port  # noqa: B018 - an invalid port raises ValueError
    except ValueError:
        raise FieldError(name) from None
    if parts.scheme != 'https' or not host or parts.username or parts.password or parts.fragment:
        raise FieldError(name)
    return url


def clean_place(value, name='place'):
    if not isinstance(value, str):
        raise FieldError(name)
    place = ' '.join(_CONTROL_RE.sub(' ', value).split())
    if not place or len(place) > MAX_PLACE_CHARS:
        raise FieldError(name)
    return place


def mask_account(value):
    """'ali.veli@gmail.com' -> 'a***@gmail.com', 'ben' -> 'b***' (shown on the phone; never the whole name)."""
    text = str(value or '').strip()
    if not text:
        return ''
    if '@' in text:
        local, _, domain = text.rpartition('@')
        return f'{local[:1]}***@{domain}'
    return f'{text[:1]}***'


# --- Where the server may connect for the phone (SSRF guard) -----------------------------------------------------
class Refused(Exception):
    """A host or port the phone named that the server will not contact: 200 {ok: false, error: "bad_field", field,
    reason, speech}."""

    def __init__(self, field, reason):
        super().__init__(field)
        self.field = field
        self.reason = reason
        self.speech = REFUSED_SPEECH['private' if reason == 'private' else reason]


def address_class(text):
    """'public' | 'private' (loopback, private, shared, documentation …: only with REHBER_MANAGE_ALLOW_PRIVATE=1) |
    'forbidden' (link-local, multicast, reserved, unspecified, 0.0.0.0/8, unparsable: never). IPv4-mapped and NAT64
    (64:ff9b::/96) IPv6 addresses are judged by the IPv4 address they reach; a 6to4 / Teredo address by the stricter
    of the IPv4 address it embeds and its own."""
    try:
        addr = ipaddress.ip_address(str(text).split('%', 1)[0])
    except ValueError:
        return 'forbidden'
    if addr.version == 6:
        inner = addr.ipv4_mapped or (ipaddress.IPv4Address(int(addr) & 0xFFFFFFFF) if addr in _NAT64 else None)
        if inner is not None:
            return address_class(str(inner))
        embedded = addr.sixtofour or (addr.teredo[1] if addr.teredo else None)   # Teredo: the client address
        if embedded is not None:
            inner = address_class(str(embedded))
            if inner != 'public':
                return inner
        if addr.is_site_local:
            return 'private'
    elif addr in _THIS_NETWORK:
        return 'forbidden'
    if addr.is_loopback:   # before is_reserved: ::1 is both
        return 'private'
    if addr.is_link_local or addr.is_multicast or addr.is_unspecified or addr.is_reserved:
        return 'forbidden'
    if addr.is_private or not addr.is_global:
        return 'private'
    return 'public'


class _PinnedHTTPSConnection(http_client.HTTPSConnection):
    """HTTPS whose TCP connection goes to a vetted address while TLS (SNI, certificate and host name check) and the
    Host header stay on the host name: no second DNS lookup between the check and the connection."""

    def __init__(self, host, port, address, timeout, context):
        super().__init__(host, port, timeout=timeout, context=context)
        self._address = address

    def connect(self):
        sock = socket.create_connection((self._address, self.port), self.timeout)
        try:
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


def pinned_https(base, host, addresses, connection=_PinnedHTTPSConnection):
    """The connectors' `http(method, url, headers, body, timeout)` gate for ONE vetted host (the CalDAV attempt): only
    https://<host>, TCP to the first vetted address, certificate verified for the name, redirects never followed (a
    3xx comes back as a status, as in base.urllib_http), at most 10 s and base.MAX_RESPONSE_BYTES."""
    def call(method, url, headers=None, body=None, timeout=base.MAX_TIMEOUT_S):
        parts = urllib.parse.urlsplit(str(url))
        if parts.scheme != 'https' or (parts.hostname or '').rstrip('.').lower() != host:
            raise base.ConnectorError('bad_request', 'only the checked address is contacted')
        path = (parts.path or '/') + (f'?{parts.query}' if parts.query else '')
        conn = connection(host, parts.port or HTTPS_PORT, addresses[0],
                          min(float(timeout or base.MAX_TIMEOUT_S), base.MAX_TIMEOUT_S), ssl.create_default_context())
        try:
            conn.request(method, path, body=body, headers=dict(headers or {}))
            resp = conn.getresponse()
            data = resp.read(base.MAX_RESPONSE_BYTES + 1)
            if len(data) > base.MAX_RESPONSE_BYTES:
                raise base.ConnectorError('network', 'response too large')
            return resp.status, {str(k).lower(): str(v) for k, v in resp.getheaders()}, data
        except (OSError, http_client.HTTPException, ValueError) as error:
            raise base.ConnectorError('network', type(error).__name__) from None
        finally:
            conn.close()
    return call


# --- Model check for /v1/manage/status --------------------------------------------------------------------------
def ollama_has_model(url, model, timeout_s=1.5):
    """True when Ollama at `url` answers /api/tags and lists `model` (a short GET; False on any error)."""
    if not str(url).startswith(('http://', 'https://')):
        return False
    try:
        with urllib.request.urlopen(url.rstrip('/') + '/api/tags', timeout=timeout_s) as resp:  # noqa: S310
            data = json.loads(resp.read(256 * 1024).decode('utf-8'))
    except Exception:  # noqa: BLE001 - unreachable, not JSON ...: "not ok"
        return False
    names = {str(item.get('name') or item.get('model') or '') for item in (data.get('models') or [])
             if isinstance(item, dict)} if isinstance(data, dict) else set()
    return model in names or f'{model}:latest' in names


def _status_of(obj):
    status = getattr(obj, 'status', None)
    if obj is None or status is None:
        return 'disabled'
    try:
        return str(status())
    except Exception:  # noqa: BLE001 - a status never fails the status page
        return 'error'


def _connector_modules():
    """The connectors package, loaded by name (as app.make_router does); None where it is not installed."""
    try:
        names = ('accounts', 'base', 'caldav_cal', 'google_oauth', 'imap_mail', 'loader', 'weather')
        return types.SimpleNamespace(**{name: importlib.import_module(f'connectors.{name}') for name in names})
    except ImportError:
        return None


def _page(title, text):
    return ('<!doctype html>\n<html lang="tr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{_PAGE_STYLE}</style></head>'
            f'<body><main><h1>{html.escape(title)}</h1><p>{html.escape(text)}</p></main></body></html>\n'
            ).encode('utf-8')


def _bad_op():
    return BAD, {'ok': False, 'error': 'bad_op'}, ()


class Manager:
    """The §4.15 handlers. `handle(path, key, body)` -> (status, JSON payload, extra headers);
    `callback(query_string)` -> (status, HTML bytes).

    Everything that reaches a service is injectable for tests: `http` (connectors' HTTP gate), `loader`
    (connectors.load_connectors), `imap_factory` / `caldav_factory` / `weather_factory` (the connector classes),
    `consent` (google_oauth.WebConsent), `model_probe(url, model)`, `router_factory()` (app.make_router)."""

    def __init__(self, agent, engine=None, transcriber=None, config_dir=None, public_url=None, router_factory=None,
                 http=None, loader=None, imap_factory=None, caldav_factory=None, weather_factory=None, consent=None,
                 model_probe=None, clock=time.monotonic, wall_clock=None, resolver=None, allow_private=None):
        self.agent = agent
        self.engine = engine
        self.transcriber = transcriber
        self._config_dir = config_dir
        self.public_url = str(os.environ.get('REHBER_PUBLIC_URL', '') if public_url is None else public_url).strip()
        self.router_factory = router_factory
        self.http = http
        self._loader = loader
        self._imap_factory = imap_factory
        self._caldav_factory = caldav_factory
        self._weather_factory = weather_factory
        self._consent = consent
        self.model_probe = model_probe or ollama_has_model
        self.clock = clock
        self.wall_clock = wall_clock
        # SSRF guard: socket.getaddrinfo (tests give a fake); REHBER_MANAGE_ALLOW_PRIVATE=1 lets the phone name a
        # server on the home network (loopback, private, shared addresses and ports other than the standard ones).
        self.resolver = resolver or socket.getaddrinfo
        self.allow_private = (local_vlm.env_flag('REHBER_MANAGE_ALLOW_PRIVATE', False) if allow_private is None
                              else bool(allow_private))
        self.pinned_connection = _PinnedHTTPSConnection
        self._lock = threading.Lock()
        self._write_lock = threading.Lock()   # one connector write (and its staging folder) at a time
        self._attempts = {}                   # key -> deque of clock() times of rate-limited operations
        self._probe = (None, False)           # (clock() of the last check, answer)

    # --- shared -----------------------------------------------------------------------------------------------
    @property
    def config_dir(self):
        if self._config_dir:
            return Path(self._config_dir)
        mods = _connector_modules()
        return mods.base.default_config_dir() if mods is not None else Path(os.path.expanduser(
            os.environ.get('REHBER_CONNECTOR_DIR', '') or '~/.local/share/rehber-baglanti'))

    @property
    def consent(self):
        if self._consent is None:
            mods = _connector_modules()
            if mods is not None:
                self._consent = mods.google_oauth.WebConsent()
        return self._consent

    def _router_connectors(self):
        router = getattr(self.agent, 'router', None)
        return set(getattr(router, 'connectors', None) or ()) if router is not None else set()

    def _reload_router(self):
        """Rebuild the agent's tool router from the connector folder (REHBER_CONNECTORS decides what is on). Called
        with `_write_lock` held, right after the write: overlapping writes cannot install an older configuration
        last. The new router starts without the old one's per-key follow-up state ("ikincisi", the last mail list):
        dropped on purpose, it may point into the account that was just replaced."""
        if self.router_factory is None:
            return
        try:
            self.agent.router = self.router_factory()
        except Exception as exc:  # noqa: BLE001 - the account is saved; the router stays as it was
            LOG.error('bağlayıcılar yeniden yüklenemedi (%s)', type(exc).__name__)

    def _vet(self, host, port, field, required=True):
        """Resolve `host` and refuse it (Refused) when any address may not be contacted; returns the addresses.
        Not `required` (the SMTP name guessed from the IMAP one): a name that does not resolve passes (sending
        would fail anyway), one that resolves is checked like the others. Nothing is connected here."""
        host = str(host or '').rstrip('.').lower()
        addresses = []
        if host:   # getaddrinfo('') is not "no host"
            try:
                infos = self.resolver(host, port, type=socket.SOCK_STREAM)
                addresses = list(dict.fromkeys(str(info[4][0]) for info in infos))
            except (OSError, UnicodeError, ValueError, TypeError, IndexError):
                addresses = []
        if not addresses:
            if not required:
                return []
            raise Refused(field, 'unresolved')
        classes = {address_class(address) for address in addresses}
        if 'forbidden' in classes:
            raise Refused(field, 'forbidden')
        if 'private' in classes and not self.allow_private:
            raise Refused(field, 'private')
        return addresses

    def _mail_ports(self, port, smtp_port, starttls):
        """IMAP only on 993 (implicit TLS) unless REHBER_MANAGE_ALLOW_PRIVATE=1; SMTP 465 without or 587 with
        STARTTLS. Returns the SMTP port (the default follows `starttls`)."""
        if port != IMAP_PORT and not self.allow_private:
            raise Refused('port', 'imap_port')
        smtp_port = smtp_port or (587 if starttls else 465)
        if SMTP_PORTS.get(smtp_port) is not starttls:
            raise Refused('smtp_port', 'smtp_port')
        return smtp_port

    def _allow(self, key):
        """(allowed, seconds to wait): at most RATE_LIMIT rate-limited operations per RATE_WINDOW_S per key."""
        with self._lock:
            now = self.clock()
            for known in [k for k, q in self._attempts.items() if not q or now - q[-1] > RATE_WINDOW_S]:
                del self._attempts[known]
            times = self._attempts.setdefault(key, collections.deque())
            while times and now - times[0] > RATE_WINDOW_S:
                times.popleft()
            if len(times) >= RATE_LIMIT:
                return False, max(1, math.ceil(RATE_WINDOW_S - (now - times[0])))
            times.append(now)
            return True, 0

    # --- dispatch ---------------------------------------------------------------------------------------------
    def handle(self, path, key, body):
        routes = {'/v1/manage/status': self._status, '/v1/manage/memory': self._memory,
                  '/v1/manage/instructions': self._instructions, '/v1/manage/connectors': self._connectors,
                  '/v1/manage/forget': self._forget}
        route = routes.get(path)
        if route is None:
            return '404 Not Found', {'ok': False, 'error': 'endpoint'}, ()
        try:
            return route(key, body)
        except FieldError as error:
            return BAD, {'ok': False, 'error': 'bad_field', 'field': error.field}, ()
        except Exception as exc:  # noqa: BLE001 - never a trace (it could hold what was sent)
            LOG.error('yönetim isteği işlenemedi (%s)', type(exc).__name__)
            return '500 Internal Server Error', {'ok': False, 'error': 'server'}, ()

    # --- status -----------------------------------------------------------------------------------------------
    def _model_ok(self, llm):
        if _status_of(llm) != 'ok':
            return False
        with self._lock:
            at, answer = self._probe
            if at is not None and self.clock() - at < PROBE_CACHE_S:
                return answer
        answer = bool(self.model_probe(str(getattr(llm, 'url', '') or local_vlm.env_url()),
                                       str(getattr(llm, 'model', '') or local_vlm.env_model())))
        with self._lock:
            self._probe = (self.clock(), answer)
        return answer

    def _status(self, key, _body):
        agent = self.agent
        llm = getattr(agent, 'llm', None)
        conversation = getattr(agent, 'conversation', None)
        auto = (getattr(conversation, 'on_expire', None) is not None if conversation is not None
                else local_vlm.env_flag('REHBER_AUTO_MEMORY', False))
        payload = {
            'ok': True,
            'server': {
                'version': SERVER_VERSION,
                'model': str(getattr(llm, 'model', '') or local_vlm.env_model()),
                'model_ok': self._model_ok(llm),
                'stt': _status_of(self.transcriber),
                'scene': _status_of(getattr(self.engine, 'scene', None)),
            },
            'features': {
                'connectors': sorted(self._router_connectors()),
                'desk': getattr(agent, 'desk', None) is not None,
                'auto_memory': bool(auto),
                'live': _status_of(getattr(agent, 'vision', None)) == 'ok',
            },
            'connectors': self._connector_status(_connector_modules()),
            'memory': {'items': agent.memories.count(key)},
            'instructions': {'count': len(agent.instructions.texts(key))},
        }
        return OK, payload, ()

    def _connector_status(self, mods):
        """{service: {configured, backend, account, enabled}}; read from the folder, no network, no secrets."""
        active = self._router_connectors()
        empty = {'configured': False, 'backend': '', 'account': ''}
        if mods is None:
            return {service: dict(empty, enabled=False) for service in SERVICES}
        config_dir = self.config_dir
        report = {row['service']: row for row in mods.loader.status_report(config_dir)}
        try:
            mods.base.check_private_dir(config_dir)
            config = mods.base.load_config(config_dir)
        except mods.base.ConnectorError:
            config = {}
        out = {}
        for service in SERVICES:
            row = report.get(service) or {}
            section = config.get(service) if isinstance(config.get(service), dict) else {}
            backend = str(row.get('backend') or '')
            account = ''
            if backend in ('imap', 'caldav'):
                account = mask_account(section.get('user'))
            elif service == 'weather' and section:
                account = mods.base.clean_text(section.get('place'), MAX_PLACE_CHARS)
            out[service] = {'configured': bool(row.get('ready')), 'backend': backend, 'account': account,
                            'enabled': service in active}
        return out

    # --- memory (§4.13) ----------------------------------------------------------------------------------------
    def _memory_items(self, key):
        return [{'id': item['id'], 'text': item['text'], 'created': int(item['at'])}
                for item in self.agent.memories._list(key)]

    def _memory(self, key, body):
        op = body.get('op')
        if op not in LIST_OPS:
            return _bad_op()
        store = self.agent.memories
        payload = {'ok': True}
        if op == 'add':
            saved, error = store.add(key, _text(body, 'text', MAX_TEXT_CHARS))
            if error is not None:
                payload = {'ok': False, 'error': error, 'speech': memory.error_speech(error, polite=True)}
            else:
                payload['saved'] = saved
        elif op == 'delete':
            item_id = body.get('id')
            if isinstance(item_id, bool) or not isinstance(item_id, int) or item_id < 0:
                raise FieldError('id')
            if store.remove_id(key, item_id) is None:   # only this key's items are looked at
                payload = {'ok': False, 'error': 'not_found', 'speech': 'Bu bilgi hafızada yok.'}
        elif op == 'clear':
            payload['removed'] = store.clear(key)
            self._forget_walk(key)        # as "hafızanı tamamen sil" on the wristband
        payload['items'] = self._memory_items(key)
        return OK, payload, ()

    def _forget_walk(self, key):
        walk = getattr(self.agent, 'walk', None)
        return walk is not None and walk.forget(key)

    # --- standing instructions (§4.11) ------------------------------------------------------------------------
    def _instructions(self, key, body):
        op = body.get('op')
        if op not in LIST_OPS:
            return _bad_op()
        store = self.agent.instructions
        payload = {'ok': True}
        if op == 'add':
            saved, error = store.add(key, _text(body, 'text', MAX_TEXT_CHARS))
            if error is not None:
                payload = {'ok': False, 'error': error,
                           'speech': bridge_settings.INSTRUCTION_ERRORS.get(error, 'Bu talimat kaydedilemedi.')}
            else:
                payload['saved'] = saved
        elif op == 'delete':
            index = body.get('index')
            if isinstance(index, bool) or not isinstance(index, int) or index < 0:
                raise FieldError('index')
            removed = store.remove_index(key, index)   # one step under the store's lock, saved once
            if removed is None:
                payload = {'ok': False, 'error': 'not_found', 'speech': 'Bu sırada bir talimat yok.'}
            else:
                payload['removed'] = removed
        elif op == 'clear':
            payload['removed'] = store.clear(key)
        payload['items'] = store.texts(key)
        return OK, payload, ()

    # --- forget (§4.13: the conversation context, not the long-term memory) -----------------------------------
    def _forget(self, key, body):
        if body.get('what') != 'conversation':
            return _bad_op()
        cleared = self.agent.conversation.clear(key)
        home = self._forget_walk(key)     # where the wearer walks and the saved home, as "unut" on the wristband
        dialogue = getattr(self.agent, 'dialogue', None)
        if dialogue is not None:
            dialogue.forget(key)      # a pending "evet" question goes with its conversation
        router = getattr(self.agent, 'router', None)
        if router is not None:
            try:
                router.forget(key=key)  # "ikincisi" and the last mail list are conversation too
            except Exception:  # noqa: BLE001 - forgetting never fails because of a connector
                pass
        return OK, {'ok': True, 'cleared': cleared,
                    'speech': ('Konuşma geçmişi ve kayıtlı ev silindi.' if home else 'Konuşma geçmişi silindi.') +
                              ' Hatırlamamı istedikleriniz duruyor.'}, ()

    # --- connectors (§4.14) -----------------------------------------------------------------------------------
    def _connectors(self, key, body):
        op = body.get('op')
        if op not in CONNECTOR_OPS:
            return _bad_op()
        mods = _connector_modules()
        if mods is None:
            return OK, {'ok': False, 'error': 'not_configured',
                        'speech': 'Hesap bağlayıcıları bu sunucuda kurulu değil.'}, ()
        if op in WRITE_OPS:
            allowed, wait_s = self._allow(key)
            if not allowed:
                return TOO_MANY, {'ok': False, 'error': 'rate_limited', 'retry_after': wait_s,
                                  'speech': 'Çok sık denendi. Bir dakika sonra yeniden deneyin.'}, \
                    (('Retry-After', str(wait_s)),)
        if op == 'status':
            return OK, {'ok': True, 'connectors': self._connector_status(mods),
                        'google_start': self._google_ready(mods)}, ()
        handler = getattr(self, '_op_' + op)
        try:
            return OK, handler(mods, body), ()
        except Refused as refusal:   # checked before any connection: nothing was contacted
            LOG.info('bağlayıcı adresi reddedildi: %s (%s)', refusal.field, refusal.reason)
            return OK, {'ok': False, 'error': 'bad_field', 'field': refusal.field, 'reason': refusal.reason,
                        'speech': refusal.speech}, ()
        except mods.base.ConnectorError as error:
            speech = (TEST_SPEECH if op == 'test' else CONNECT_SPEECH).get(error.kind, CONNECT_SPEECH['failed'])
            payload = {'ok': False, 'error': error.kind, 'speech': speech}
            if op == 'test':
                payload['tool'] = body.get('tool')
            LOG.info('bağlayıcı işlemi olmadı: %s (%s)', op, error.kind)
            return OK, payload, ()
        except OSError as exc:   # a read-only or missing connector folder (Docker without REHBER_CONNECTOR_DIR)
            LOG.error('bağlayıcı klasörüne yazılamadı (%s)', type(exc).__name__)
            return OK, {'ok': False, 'error': 'storage',
                        'speech': 'Ayar kaydedilemedi: sunucu bağlayıcı klasörüne yazamıyor.'}, ()

    def _tz(self, mods):
        return mods.base.zone(mods.base.load_config(self.config_dir).get('timezone'))

    def _enabled_note(self, service):
        if service in self._router_connectors():
            return ''
        return (f' Asistanın kullanması için sunucuda REHBER_CONNECTORS ayarına {service} eklenmeli.')

    def _try_then_save(self, mods, password_file, password, attempt, save):
        """Try the account from a private staging folder (the connector reads its password file from there), then
        save it for real. Whatever happens the staging folder goes; a failed attempt changes nothing."""
        config_dir = self.config_dir
        with self._write_lock:
            mods.base.ensure_private_dir(config_dir)
            self.sweep_staging()   # a killed process's leftover (it may hold a plaintext password)
            staging = config_dir / f'.deneme-{secrets.token_hex(8)}'
            staging.mkdir(mode=0o700)
            try:
                os.chmod(staging, 0o700)
                mods.base.write_private(staging / password_file, password + '\n')
                result = attempt(staging)
            finally:
                for entry in staging.iterdir():
                    entry.unlink()
                staging.rmdir()
            try:
                save(config_dir)
            finally:   # even a half-done save: the router follows what is on disk
                self._reload_router()
        return result

    def sweep_staging(self, max_age_s=STAGING_MAX_AGE_S):
        """Delete `.deneme-<hex>` staging folders older than `max_age_s` from the connector folder: a crash (kill,
        OOM) between writing the password there and the `finally` leaves one. Symbolic links are never followed.
        Called before every attempt and once at start-up (app.create_app). Returns how many were removed."""
        removed = 0
        try:
            entries = list(os.scandir(self.config_dir))
        except OSError:
            return 0
        now = time.time()
        for entry in entries:
            if not _STAGING_RE.fullmatch(entry.name):
                continue
            try:
                info = entry.stat(follow_symlinks=False)
                if not stat.S_ISDIR(info.st_mode) or now - info.st_mtime < max_age_s:
                    continue
                for inner in os.scandir(entry.path):
                    os.unlink(inner.path)   # a link inside is removed, not followed
                os.rmdir(entry.path)
                removed += 1
            except OSError as exc:
                LOG.warning('eski deneme klasörü silinemedi (%s)', type(exc).__name__)
        if removed:
            LOG.warning('%d eski deneme klasörü silindi', removed)
        return removed

    def _op_imap(self, mods, body):
        host = clean_host(body.get('host'))
        user = clean_user(body.get('user'))
        password = clean_password(body.get('password'))
        port = clean_port(body.get('port'), 'port', 993)
        smtp_host = '' if body.get('smtp_host') in (None, '') else clean_host(body.get('smtp_host'), 'smtp_host')
        smtp_port = clean_port(body.get('smtp_port'), 'smtp_port', None)
        starttls = clean_bool(body.get('starttls'), 'starttls')
        smtp_port = self._mail_ports(port, smtp_port, starttls)
        self._vet(host, port, 'host')
        if smtp_host:
            self._vet(smtp_host, smtp_port, 'smtp_host')
        else:   # ImapMail sends through smtp.<rest of imap.…>, or the IMAP host itself
            self._vet('smtp.' + host[5:] if host.startswith('imap.') else host, smtp_port, 'smtp_host',
                      required=False)
        section = mods.accounts.imap_section(host, user, port, smtp_host, smtp_port, starttls)
        factory = self._imap_factory or mods.imap_mail.ImapMail
        tz = self._tz(mods)
        unread = self._try_then_save(
            mods, mods.imap_mail.PASSWORD_FILE, password,
            lambda folder: factory(folder, section, tz).unread_count(),
            lambda config_dir: mods.accounts.save_imap(config_dir, section, password))
        return {'ok': True, 'service': 'mail', 'backend': 'imap', 'account': mask_account(user), 'unread': unread,
                'enabled': 'mail' in self._router_connectors(),
                'speech': f'E-posta bağlandı. Gelen kutusunda {unread} okunmamış ileti var.'
                          + self._enabled_note('mail')}

    def _op_caldav(self, mods, body):
        url = clean_https_url(body.get('url'))
        user = clean_user(body.get('user'))
        password = clean_password(body.get('password'))
        http = self._caldav_http(mods, url, 'url')
        section = mods.accounts.caldav_section(url, user)
        factory = self._caldav_factory or mods.caldav_cal.CalDavCalendar
        tz = self._tz(mods)

        def attempt(folder):
            start = datetime.datetime.now(tz)
            return len(factory(folder, section, tz, http=http).events(start, start + datetime.timedelta(days=1)))

        events = self._try_then_save(mods, mods.caldav_cal.PASSWORD_FILE, password, attempt,
                                     lambda config_dir: mods.accounts.save_caldav(config_dir, section, password))
        return {'ok': True, 'service': 'calendar', 'backend': 'caldav', 'account': mask_account(user),
                'events': events, 'enabled': 'calendar' in self._router_connectors(),
                'speech': f'Takvim bağlandı. Önümüzdeki 24 saatte {events} etkinlik var.'
                          + self._enabled_note('calendar')}

    def _caldav_http(self, mods, url, field):
        """Check a CalDAV address (port 443 unless REHBER_MANAGE_ALLOW_PRIVATE=1, every resolved address) and give
        the HTTP gate that connects to the checked address only (CalDavCalendar never follows redirects either)."""
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or '').rstrip('.').lower()
        if parts.port not in (None, HTTPS_PORT) and not self.allow_private:
            raise Refused(field, 'https_port')
        addresses = self._vet(host, parts.port or HTTPS_PORT, field)
        return self.http or pinned_https(mods.base, host, addresses, self.pinned_connection)

    def _saved_http(self, mods, tool):
        """Before `test`: the saved IMAP / CalDAV host is checked again (it may be from connect_accounts.py, or its
        name may point elsewhere now). Returns the HTTP gate for the loader."""
        try:
            mods.base.check_private_dir(self.config_dir)
            section = mods.base.load_config(self.config_dir).get(tool)
        except mods.base.ConnectorError:
            section = None
        section = section if isinstance(section, dict) else {}
        backend = str(section.get('backend') or '')
        if tool == 'mail' and backend == 'imap':
            port = mods.base.clamp(section.get('port', IMAP_PORT), 1, 65535, IMAP_PORT)
            if port != IMAP_PORT and not self.allow_private:
                raise Refused('port', 'imap_port')
            self._vet(section.get('host'), port, 'host')
        elif tool == 'calendar' and backend == 'caldav':
            return self._caldav_http(mods, str(section.get('url') or ''), 'url')
        return self.http

    def _op_weather(self, mods, body):
        place = clean_place(body.get('place'))
        factory = self._weather_factory or mods.weather.OpenMeteoWeather
        section = {'place': place}
        note = ''
        try:
            lat, lon = factory(None, {'place': place}, self._tz(mods), http=self.http).geocode()
            section.update(lat=lat, lon=lon)
        except mods.base.ConnectorError as error:
            if error.kind == 'not_found':
                return {'ok': False, 'error': 'not_found',
                        'speech': 'Bu yer bulunamadı. Şehir ya da ilçe adını yeniden yazın.'}
            note = ' Yerin koordinatı şimdi bulunamadı; ilk hava durumu sorusunda yeniden aranacak.'
        with self._write_lock:
            mods.base.ensure_private_dir(self.config_dir)
            mods.accounts.save_weather(self.config_dir, section)
            self._reload_router()
        return {'ok': True, 'service': 'weather', 'backend': 'open-meteo', 'account': place,
                'located': 'lat' in section, 'enabled': 'weather' in self._router_connectors(),
                'speech': f'Hava durumu yeri kaydedildi: {place}.' + note + self._enabled_note('weather')}

    def _op_revoke(self, mods, body):
        name = body.get('name')
        if name not in mods.accounts.WHICH:
            raise FieldError('name')
        with self._write_lock:
            try:
                remote = mods.accounts.revoke(self.config_dir, name, http=self.http)
            finally:
                self._reload_router()
        speech = {
            'google': ('Google bağlantısı kaldırıldı ve belirteç silindi.' if remote else
                       "Belirteç bu sunucudan silindi; Google'a ulaşılamadı. İzni "
                       'myaccount.google.com/permissions adresinden de kaldırın.'),
            'imap': 'E-posta şifresi ve ayarı silindi. Uygulama şifresini e-posta sağlayıcınızda da iptal edin.',
            'caldav': 'Takvim şifresi ve ayarı silindi. Uygulama şifresini takvim sağlayıcınızda da iptal edin.',
            'weather': 'Hava durumu yeri silindi.',
        }[name]
        return {'ok': True, 'name': name, 'speech': speech}

    def _op_test(self, mods, body):
        tool = body.get('tool')
        if tool not in SERVICES:
            raise FieldError('tool')
        loader = self._loader or mods.loader.load_connectors
        connector = loader(self.config_dir, enabled=(tool,), http=self._saved_http(mods, tool)).get(tool)
        if connector is None:
            return {'ok': False, 'tool': tool, 'error': 'not_configured',
                    'speech': f'{SERVICE_TR[tool].capitalize()} hesabı bağlı değil.'}
        tz = self._tz(mods)
        today = mods.base.now(self.wall_clock, tz)
        try:
            if tool == 'mail':
                count = connector.unread_count()
                speech = f'E-posta bağlantısı çalışıyor. Gelen kutusunda {count} okunmamış ileti var.'
            elif tool == 'calendar':
                start = today.replace(hour=0, minute=0, second=0, microsecond=0)
                count = len(connector.events(start, start + datetime.timedelta(days=1)))
                speech = f'Takvim bağlantısı çalışıyor. Bugün {count} etkinlik var.'
            elif tool == 'contacts':
                connector.find('a', limit=1)
                speech = 'Kişiler bağlantısı çalışıyor.'
            else:
                speech = 'Hava durumu bağlantısı çalışıyor. ' + _forecast_speech(
                    connector.forecast(today.date() + datetime.timedelta(days=1)))
        except mods.base.ConnectorError:
            raise
        except Exception as exc:  # noqa: BLE001 - a broken answer from the service is a failed test
            LOG.info('bağlayıcı denemesi olmadı: %s (%s)', tool, type(exc).__name__)
            return {'ok': False, 'tool': tool, 'error': 'failed', 'speech': TEST_SPEECH['failed']}
        return {'ok': True, 'tool': tool, 'speech': speech}

    # --- Google from the phone ----------------------------------------------------------------------------------
    def _google_problem(self, mods):
        """None when google_start can work, else (reason, hint, redirect_uri or '')."""
        try:
            redirect = mods.google_oauth.web_redirect_uri(self.public_url)
        except mods.base.ConnectorError:
            return ('public_url', 'Sunucuda REHBER_PUBLIC_URL herkese açık bir https:// adresi olmalı. '
                    + COMPUTER_HINT, '')
        try:
            mods.base.check_private_dir(self.config_dir)
        except mods.base.ConnectorError:
            return ('folder', 'Bağlayıcı klasörü yalnız sahibine açık olmalı (chmod 700). ' + COMPUTER_HINT, redirect)
        try:
            mods.google_oauth.load_web_client(self.config_dir)
        except mods.base.ConnectorError:
            return ('web_client', "Google Cloud'da 'Web application' türünde bir OAuth istemcisi oluşturun, "
                    f'yönlendirme adresi olarak {redirect} yazın, indirdiğiniz JSON dosyasını bağlayıcı klasörüne '
                    f'{mods.google_oauth.WEB_CLIENT_FILE} adıyla koyun (chmod 600). ' + COMPUTER_HINT, redirect)
        return None

    def _google_ready(self, mods):
        return self._google_problem(mods) is None

    def _op_google_start(self, mods, _body):
        problem = self._google_problem(mods)
        if problem is not None:
            reason, hint, redirect = problem
            payload = {'ok': False, 'error': 'not_configured', 'reason': reason, 'speech': GOOGLE_NOT_READY,
                       'hint': hint}
            if redirect:
                payload['redirect_uri'] = redirect
            return payload
        url, redirect = self.consent.start(self.config_dir, self.public_url)
        return {'ok': True, 'auth_url': url, 'redirect_uri': redirect,
                'expires_in': int(mods.google_oauth.WEB_STATE_TTL_S)}

    def callback(self, query_string):
        """GET /v1/connectors/google/callback?code=&state= (Google's redirect; no bearer token). The query string is
        never logged, not even on failure."""
        mods = _connector_modules()
        refused = ('400 Bad Request', _page('Bağlantı isteği geçersiz',
                                            'Bu bağlantı isteği geçersiz ya da süresi dolmuş. REHBER uygulamasından '
                                            "Google'ı bağlamayı yeniden başlatın."))
        if mods is None or self.consent is None:
            return refused
        try:
            params = urllib.parse.parse_qs(str(query_string or '')[:4096], keep_blank_values=True,
                                           max_num_fields=16)
        except ValueError:
            return refused
        state = (params.get('state') or [''])[0]
        if not state or len(state) > 256:
            return refused
        try:
            pending = self.consent.take(state)
        except mods.base.ConnectorError:
            LOG.warning('Google geri dönüşü reddedildi (state)')
            return refused
        if params.get('error'):
            LOG.info('Google izni verilmedi')
            return OK, _page('Google izni verilmedi', 'Google izni verilmedi. REHBER uygulamasına dönüp isterseniz '
                                                      'yeniden deneyebilirsiniz.')
        code = (params.get('code') or [''])[0]
        if not code:
            LOG.warning('Google geri dönüşü reddedildi (kod yok)')
            return refused
        config_dir = self.config_dir
        try:
            with self._write_lock:
                record = self.consent.complete(config_dir, pending, code, http=self.http, clock=self.wall_clock)
                try:
                    connected, _missing = mods.accounts.apply_google_grant(config_dir, record.get('scope', ''))
                finally:
                    self._reload_router()
        except mods.base.ConnectorError as error:
            LOG.warning('Google belirteci alınamadı (%s)', error.kind)
            return '502 Bad Gateway', _page('Google bağlantısı tamamlanamadı',
                                            "Google'dan izin alınamadı. REHBER uygulamasından yeniden deneyin.")
        except Exception as exc:  # noqa: BLE001 - never a trace: the request line holds the code
            LOG.error('Google geri dönüşü işlenemedi (%s)', type(exc).__name__)
            return '500 Internal Server Error', _page('Google bağlantısı tamamlanamadı',
                                                      'Sunucuda bir hata oldu. REHBER uygulamasından yeniden deneyin.')
        LOG.info('Google telefondan bağlandı (%d hizmet)', len(connected))
        names = ', '.join(SERVICE_TR[s] for s in connected) or 'hiçbiri'
        return OK, _page('Google hesabı bağlandı', f'Google hesabı bağlandı ({names}); REHBER uygulamasına '
                                                   'dönebilirsiniz.')


def _forecast_speech(forecast):
    """Weather.forecast() -> one sentence for tomorrow (numbers in digits: the phone shows and reads them)."""
    forecast = forecast if isinstance(forecast, dict) else {}
    place = ' '.join(str(forecast.get('place') or '').split())[:MAX_PLACE_CHARS]
    summary = ' '.join(str(forecast.get('summary_tr') or '').split())[:80]
    tmin, tmax = forecast.get('tmin'), forecast.get('tmax')
    text = 'Yarın' + (f' {place}' if place else '') + (f': {summary}' if summary else '')
    if isinstance(tmin, (int, float)) and isinstance(tmax, (int, float)):
        text += f', en düşük {round(tmin)}, en yüksek {round(tmax)} derece'
    return text + '.'
