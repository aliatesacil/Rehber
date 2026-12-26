"""Bağlayıcıların ortak parçaları (TELEFONSUZ_AJAN.md §4.14).

Burada: hata türü (`ConnectorError`), veri sınıfları (`MailMessage`, `MailQuery`, `Event`, `Contact`), protokoller
(`Mail`, `Calendar`, `Contacts`, `Weather`), tek HTTP kapısı (`urllib_http`), HTTP durum kodu → hata türü eşlemesi,
yapılandırma dosyası (`connectors.json`) ve 0600 gizli dosyalar.

Ağ disiplini: her HTTP çağrısı `http(method, url, headers, body, timeout) -> (status, headers, body)` biçimindeki
tek bir işlevden geçer; testler sahtesini verir. Zaman aşımı en çok 10 s, yönlendirme izlenmez (Authorization başlığı
başka bir sunucuya taşınmasın), yalnız https (kullanıcının kendi makinesindeki 127.0.0.1 / localhost için http de olur).

Gizlilik: parola ve belirteçler yalnız yapılandırma klasöründeki 0600 dosyalarda durur (klasör 0700);
`connectors.json`'a yazılmaz. Bellekte `Secret` içinde tutulur: `repr`/`str`, hata iletileri ve günlük satırları
onları hiç göstermez. Var olan bir klasörün izni değiştirilmez: grup/diğerlerine açıksa kullanılmaz.
"""
from __future__ import annotations

import contextlib
import datetime
import email.utils
import http.client
import json
import logging
import os
import re
import secrets
import stat
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable

LOG = logging.getLogger('rehber.connectors')

KINDS = ('not_configured', 'auth', 'network', 'not_found', 'rate_limited', 'bad_request')
SERVICES = ('mail', 'calendar', 'contacts', 'weather')
SHOP = 'shop'      # shop_order.py (§4.18): a browser on this computer, not an account; set up and loaded apart
MAX_TIMEOUT_S = 10.0
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_SECRET_BYTES = 64 * 1024
CONFIG_NAME = 'connectors.json'
DEFAULT_DIR = '~/.local/share/rehber-baglanti'
ENV_DIR = 'REHBER_CONNECTOR_DIR'
ENV_ENABLED = 'REHBER_CONNECTORS'
DEFAULT_TZ = 'Europe/Istanbul'
LOOPBACK_HOSTS = ('127.0.0.1', 'localhost', '::1')

# Bileklikte söylenecek tek cümle (hata türüne göre); ayrıntı (`message`) yalnız günlük ve uçbirim içindir.
SPEECH = {
    'not_configured': 'Bu hesap bağlı değil. Bağlantıyı bilgisayardan kurmak gerekiyor.',
    'auth': 'Hesabın izni geçersiz. Bağlantıyı bilgisayardan yeniden kurmak gerekiyor.',
    'network': 'Hizmete şu an ulaşılamıyor. Biraz sonra yeniden dene.',
    'not_found': 'Aradığın kayıt bulunamadı.',
    'rate_limited': 'Hizmet şu an çok yoğun. Biraz sonra yeniden dene.',
    'bad_request': 'Bu istek yapılamadı.',
}

_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]+')
_ADDR_RE = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+")
_SECRET_KEY_RE = re.compile(r'pass|secret|token|credential|api_?key', re.I)


class ConnectorError(Exception):
    """Bağlayıcı hatası. `kind` ∈ KINDS; `message` kısa ve gizli bilgi taşımaz (adres, parola, belirteç yok)."""

    def __init__(self, kind, message=''):
        if kind not in KINDS:
            raise ValueError(f'unknown connector error kind: {kind!r}')
        self.kind = kind
        self.message = _CONTROL_RE.sub(' ', str(message or '')).strip()[:200]
        super().__init__(f'{kind}: {self.message}' if self.message else kind)

    @property
    def speech(self):
        """Kullanıcıya söylenecek Türkçe cümle."""
        return SPEECH[self.kind]

    def __reduce__(self):
        return (ConnectorError, (self.kind, self.message))


class Secret:
    """Parola ya da belirteç: yazdırılınca, günlüğe ya da `repr`'e düşünce görünmez."""

    __slots__ = ('_value',)

    def __init__(self, value):
        self._value = str(value or '')

    def reveal(self):
        return self._value

    def __bool__(self):
        return bool(self._value)

    def __repr__(self):
        return 'Secret(<gizli>)'

    __str__ = __repr__

    def __reduce__(self):  # pickle ile diske ya da başka sürece taşınmasın
        raise TypeError('Secret cannot be pickled')


# --- Veri sınıfları ve protokoller ----------------------------------------------------------------------
@dataclass
class MailMessage:
    id: str
    sender_name: str
    sender_addr: str
    subject: str
    date: datetime.datetime
    snippet: str
    unread: bool


@dataclass
class MailQuery:
    unread_only: bool = False
    from_text: str = ''
    text: str = ''
    limit: int = 5


@dataclass
class Event:
    id: str
    title: str
    start: datetime.datetime
    end: datetime.datetime
    location: str = ''
    all_day: bool = False


class EventList(list):
    """Events in order. `unread`: how many are there but could not be read (silence would sound like a free day);
    `more`: the calendar has more than were asked for."""
    unread = 0
    more = False


@dataclass
class Contact:
    name: str
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)


@runtime_checkable
class Mail(Protocol):
    def unread_count(self) -> int: ...

    def list(self, query: MailQuery) -> list[MailMessage]: ...

    def get_body(self, msg_id: str) -> str: ...

    def send(self, to_addr: str, subject: str, body: str, reply_to_id: str | None = None) -> str: ...

    def archive(self, msg_id: str) -> None: ...

    def trash(self, msg_id: str) -> None: ...

    def mark_read(self, msg_id: str) -> None: ...


@runtime_checkable
class Calendar(Protocol):
    def events(self, start: datetime.datetime, end: datetime.datetime, limit: int = 20) -> list[Event]: ...

    def create(self, title: str, start: datetime.datetime, end: datetime.datetime, location: str = '') -> Event: ...

    def move(self, event_id: str, start: datetime.datetime, end: datetime.datetime) -> Event: ...

    def delete(self, event_id: str) -> None: ...


@runtime_checkable
class Contacts(Protocol):
    def find(self, name: str, limit: int = 5) -> list[Contact]: ...


@runtime_checkable
class Weather(Protocol):
    def forecast(self, day: datetime.date) -> dict: ...


# --- HTTP ---------------------------------------------------------------------------------------------
def check_url(url):
    """Yalnız https; http yalnız kullanıcının kendi makinesi (127.0.0.1, localhost, ::1) için."""
    try:
        parts = urllib.parse.urlsplit(str(url))
        host = parts.hostname
    except ValueError:
        host = None
        parts = None
    if parts is not None and host and parts.scheme == 'https':
        return
    if parts is not None and parts.scheme == 'http' and host in LOOPBACK_HOSTS:
        return
    raise ConnectorError('bad_request', 'only https addresses are allowed')


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: PLR0913
        return None  # Authorization başlığı başka bir adrese gitmesin: 3xx çağırana döner


_OPENER = None
_OPENER_LOCK = threading.Lock()


def _opener():
    global _OPENER
    with _OPENER_LOCK:
        if _OPENER is None:
            _OPENER = urllib.request.build_opener(_NoRedirect())
        return _OPENER


def _read_capped(resp):
    data = resp.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ConnectorError('network', 'response too large')
    return data


def _lower_headers(headers):
    if headers is None:
        return {}
    return {str(k).lower(): str(v) for k, v in headers.items()}


def urllib_http(method, url, headers=None, body=None, timeout=MAX_TIMEOUT_S):
    """Gerçek HTTP (standart kütüphane). Döner: (durum kodu, küçük harfli başlıklar, gövde baytları).

    Ağ hatası `ConnectorError('network')` olur; 4xx/5xx durum olarak döner (eşlemeyi çağıran yapar)."""
    check_url(url)
    req = urllib.request.Request(str(url), data=body, headers=dict(headers or {}), method=method)
    timeout = min(float(timeout or MAX_TIMEOUT_S), MAX_TIMEOUT_S)
    try:
        with _opener().open(req, timeout=timeout) as resp:
            return resp.status, _lower_headers(resp.headers), _read_capped(resp)
    except urllib.error.HTTPError as error:
        try:
            data = _read_capped(error)
        except (OSError, http.client.HTTPException, ConnectorError):
            data = b''
        finally:
            error.close()
        return error.code, _lower_headers(error.headers), data
    except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError) as error:
        # URL ya da başlık iletiye konmaz: sorgu dizgisinde kullanıcının arama sözü olabilir.
        raise ConnectorError('network', type(error).__name__) from None


def status_kind(status):
    """HTTP durum kodu → hata türü: 401/403 auth, 404/410 not_found, 429 rate_limited, 5xx/3xx network."""
    status = int(status)
    if status in (401, 403):
        return 'auth'
    if status in (404, 410):
        return 'not_found'
    if status == 429:
        return 'rate_limited'
    if status >= 500 or status < 200 or 300 <= status < 400:
        return 'network'
    return 'bad_request'


def raise_for_status(status, what=''):
    if 200 <= int(status) < 300:
        return
    raise ConnectorError(status_kind(status), f'{what} HTTP {int(status)}'.strip())


def parse_json(data, what=''):
    if not data:
        return {}
    try:
        value = json.loads(data.decode('utf-8') if isinstance(data, bytes) else data)
    except (UnicodeDecodeError, ValueError):
        raise ConnectorError('network', f'{what} invalid JSON'.strip()) from None
    if not isinstance(value, dict):
        raise ConnectorError('network', f'{what} unexpected JSON'.strip())
    return value


def query_url(url, params=None):
    if not params:
        return url
    return f'{url}?{urllib.parse.urlencode(params, doseq=True, quote_via=urllib.parse.quote)}'


# --- Klasör, gizli dosyalar, yapılandırma ---------------------------------------------------------------
def default_config_dir(env=None):
    env = os.environ if env is None else env
    value = str(env.get(ENV_DIR, '') or '').strip()
    return Path(os.path.expanduser(value or DEFAULT_DIR))


def enabled_from_env(env=None):
    """REHBER_CONNECTORS → açılması istenen bağlayıcılar (boş = hiçbiri)."""
    env = os.environ if env is None else env
    return parse_enabled(env.get(ENV_ENABLED, ''))


def parse_enabled(enabled):
    if enabled is None:
        return ()
    if isinstance(enabled, str):
        enabled = enabled.split(',')
    wanted = {str(name).strip().lower() for name in enabled}
    return tuple(name for name in (*SERVICES, SHOP) if name in wanted)


def check_private_dir(path):
    """Var olan klasör yalnız sahibine açık olmalı (grup/diğerlerine hiçbir izin yok); değilse `not_configured`.

    Başkasının yazabildiği klasörde gizli dosyalar değiştirilebilir. Var olan bir klasörün izni burada hiç değiştirilmez
    (REHBER_CONNECTOR_DIR ortak bir klasörü gösteriyor olabilir)."""
    path = Path(path)
    try:
        info = os.stat(path)
    except FileNotFoundError:
        return False
    except OSError:
        raise ConnectorError('not_configured', 'connector folder cannot be read') from None
    if not stat.S_ISDIR(info.st_mode):
        raise ConnectorError('not_configured', 'connector folder is not a directory')
    if stat.S_IMODE(info.st_mode) & 0o077:
        raise ConnectorError('not_configured', 'connector folder must be private to its owner (chmod 700) '
                                               'or point REHBER_CONNECTOR_DIR at a new folder')
    return True


def ensure_private_dir(path):
    """Klasör yoksa 0700 kurar; varsa yalnız denetler (grup/diğerlerine açıksa `not_configured`, chmod yapılmaz)."""
    path = Path(path)
    if check_private_dir(path):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)  # üst klasörler varsayılan izinle (ör. ~/.local/share)
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:  # aynı anda başkası kurdu: yine denetle
        check_private_dir(path)
        return path
    os.chmod(path, 0o700)  # yalnız az önce kurduğumuz klasör (umask ne olursa olsun 0700)
    return path


def write_private(path, data):
    """Dosyayı atomik olarak 0600 yazar (geçici dosya + os.replace); klasör 0700."""
    path = Path(path)
    ensure_private_dir(path.parent)
    if isinstance(data, str):
        data = data.encode('utf-8')
    tmp = path.with_name(f'.{path.name}.{secrets.token_hex(4)}.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
    return path


def read_private(path, max_bytes=MAX_SECRET_BYTES):
    """Gizli dosyayı okur. Yoksa, düzenli dosya değilse ya da başkaları okuyabiliyorsa `not_configured`."""
    path = Path(path)
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        raise ConnectorError('not_configured', f'{path.name} missing') from None
    except OSError:
        raise ConnectorError('not_configured', f'{path.name} unreadable') from None
    if not stat.S_ISREG(info.st_mode):
        raise ConnectorError('not_configured', f'{path.name} is not a regular file')
    if stat.S_IMODE(info.st_mode) & 0o077:
        raise ConnectorError('not_configured', f'{path.name}: permissions too open (chmod 600)')
    try:
        with open(path, 'rb') as handle:
            data = handle.read(max_bytes + 1)
    except OSError:
        raise ConnectorError('not_configured', f'{path.name} unreadable') from None
    if len(data) > max_bytes:
        raise ConnectorError('not_configured', f'{path.name} too large')
    return data


def read_password(path):
    """Uygulama şifresi dosyası: ilk satır, sondaki satır sonu atılır."""
    text = read_private(path).decode('utf-8', 'replace')
    value = text.splitlines()[0] if text.splitlines() else ''
    if not value.strip():
        raise ConnectorError('not_configured', f'{Path(path).name} is empty')
    return Secret(value.rstrip('\r\n'))


def remove_private(path):
    with contextlib.suppress(FileNotFoundError):
        os.unlink(path)


_CONFIG_LOCK = threading.Lock()


def load_config(config_dir):
    """connectors.json → dict. Yoksa ya da bozuksa {} (bozukluk günlüğe yalnız tür olarak yazılır)."""
    path = Path(config_dir) / CONFIG_NAME
    try:
        raw = path.read_text(encoding='utf-8')
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError) as error:
        LOG.warning('connectors.json okunamadı (%s)', type(error).__name__)
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        LOG.warning('connectors.json bozuk; bağlayıcılar kapalı')
        return {}
    return data if isinstance(data, dict) else {}


def check_no_secrets(value, where='connectors.json'):
    """connectors.json'a parola/belirteç alanı yazılmasın."""
    if isinstance(value, dict):
        for key, item in value.items():
            if _SECRET_KEY_RE.search(str(key)):
                raise ValueError(f'{where}: secrets do not belong here ({key})')
            check_no_secrets(item, where)
    elif isinstance(value, list):
        for item in value:
            check_no_secrets(item, where)


def save_config(config_dir, config):
    check_no_secrets(config)
    text = json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    with _CONFIG_LOCK:
        write_private(Path(config_dir) / CONFIG_NAME, text)


def update_config(config_dir, section, values=None, remove=False, merge=True):
    """Tek bölümü günceller (oku-değiştir-yaz, kilitli). `merge=False` bölümü baştan yazar, `remove=True` siler."""
    with _CONFIG_LOCK:
        config = load_config(config_dir)
        if remove:
            config.pop(section, None)
        elif merge and isinstance(values, dict) and isinstance(config.get(section), dict):
            config[section].update(values)
        else:
            config[section] = values
        check_no_secrets(config)
        text = json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
        write_private(Path(config_dir) / CONFIG_NAME, text)
    return config


# --- Zaman ----------------------------------------------------------------------------------------------
def zone(name=None):
    """IANA saat dilimi; tz veritabanı yoksa İstanbul için sabit UTC+3 (2016'dan beri yıl boyu), diğerinde UTC."""
    name = str(name or DEFAULT_TZ)
    try:
        from zoneinfo import ZoneInfo  # noqa: PLC0415
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 - ZoneInfoNotFoundError, ValueError, tzdata yok
        if name == DEFAULT_TZ:
            return datetime.timezone(datetime.timedelta(hours=3), 'TRT')
        return datetime.timezone.utc


def tz_name(tz):
    return getattr(tz, 'key', None) or (DEFAULT_TZ if str(tz) == 'TRT' else 'UTC')


def epoch(clock=None):
    """`clock()` Unix saniyesi (time.time gibi) ya da saat dilimli datetime dönebilir."""
    value = (clock or time.time)()
    if isinstance(value, datetime.datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=datetime.timezone.utc)
        return value.timestamp()
    return float(value)


def now(clock=None, tz=datetime.timezone.utc):
    return datetime.datetime.fromtimestamp(epoch(clock), tz)


def aware(value, tz):
    """Saat dilimsiz datetime yapılandırmadaki dilime bağlanır; date olduğu gibi kalır."""
    if isinstance(value, datetime.datetime):
        return value.replace(tzinfo=tz) if value.tzinfo is None else value
    if isinstance(value, datetime.date):
        return value
    raise ConnectorError('bad_request', 'date or datetime expected')


# --- Metin ve adres -------------------------------------------------------------------------------------
def clean_text(value, limit=200):
    """Başlık ya da arama sözü: denetim karakterleri boşluk olur, uzunluk sınırlanır."""
    text = _CONTROL_RE.sub(' ', str(value or ''))
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def clean_address(value):
    """Tek alıcı adresi ("Ad <a@b.c>" ya da "a@b.c"). Birden çok adres, satır sonu, geçersiz biçim: bad_request."""
    raw = str(value or '')
    text = raw.strip()
    if not text or len(text) > 320 or re.search(r'[\r\n\x00]', raw):
        raise ConnectorError('bad_request', 'invalid recipient address')
    pairs = email.utils.getaddresses([text])
    if len(pairs) != 1:
        raise ConnectorError('bad_request', 'exactly one recipient expected')
    name, addr = pairs[0]
    if not _ADDR_RE.fullmatch(addr or ''):
        raise ConnectorError('bad_request', 'invalid recipient address')
    name = clean_text(name, 120).replace('"', '').replace('\\', '').strip()
    return f'"{name}" <{addr}>' if name else addr  # Türkçe ad olduğu gibi; başlıkta EmailMessage kodlar


def clamp(value, low, high, default):
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return max(low, min(high, number))
