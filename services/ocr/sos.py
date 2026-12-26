"""Phone-free emergency alerts for REHBER (POST /v1/sos).

The wristband posts a small JSON document (docs/architecture/TELEFONSUZ_AJAN.md §4.3) when the
READ+STOP chord is held, a fall is confirmed or the agent's `sos` action runs. The server
builds the same Turkish text the phone's `EmergencyPlan.compose` sends by SMS and delivers it
through the channels named in REHBER_SOS_NOTIFIERS:

- `log`: one line in the server log (kind and counts only; never numbers, names, the text or
  coordinates). It is a diagnostic aid and never counts as a delivery to a person.
- `webhook`: one HTTPS POST per emergency contact, JSON `{to, text, kind, loc}`, to
  REHBER_SOS_WEBHOOK_URL (an SMS gateway), optional `Authorization: Bearer` token.
- `telegram`: Bot API `sendMessage` to every chat in REHBER_SOS_TELEGRAM_CHAT_IDS.

Same-kind repeats within 60 s are merged and at most five alerts go out per hour, like the
phone. Only the standard library is used for HTTP; the transport is injectable for tests.
"""
import concurrent.futures
import datetime
import json
import logging
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

LOG = logging.getLogger('rehber.sos')

SOS_KINDS = ('sos', 'fall', 'voice')
SOS_STATUSES = ('sent', 'partial', 'failed', 'not_configured', 'rate_limited')
NOTIFIERS = ('log', 'webhook', 'telegram')
MAX_BODY_BYTES = 4096
MAX_CONTACTS = 3
MAX_WIFI = 8
MAX_NAME_BYTES = 32
DEDUPE_WINDOW_S = 60.0
FOLLOW_WINDOW_S = 900.0   # a position the wristband found after its alert still goes out (the device looks for 10 minutes)
HOUR_S = 3600.0
MAX_SENDS_PER_HOUR = 5
STALE_FIX_S = 600
FRESH_FIX_S = 60   # the contacts "have the position" only if it was this new, and not guessed from Wi-Fi
WEBHOOK_TIMEOUT_S = 6.0
TELEGRAM_TIMEOUT_S = 6.0
GEOLOCATE_TIMEOUT_S = 4.0
MAX_RESPONSE_BYTES = 64 * 1024

# Reason lines: `sos` and `fall` are the phone's BRACELET_SOS / FALL_CONFIRMED wording.
REASONS = {
    'sos': 'Bileklikteki acil yardım düğmesine basıldı',
    'fall': 'Bileklik düşme algıladı ve kullanıcı uyarıyı iptal etmedi',
    'voice': 'Kullanıcı bileklikten sesli komutla acil yardım istedi',
}

SPEECH = {
    'sent': 'Acil yardım isteği gönderildi.',
    'duplicate': 'Acil yardım isteği az önce gönderildi.',
    'partial': 'Acil yardım isteği yalnız bazı kişilere gönderilebildi.',
    'failed': 'Acil yardım isteği gönderilemedi. Yakınındakilerden yardım iste.',
    'not_configured': 'Sunucuda acil bildirim kanalı ayarlı değil; istek gönderilemedi.',
    'no_contacts': 'Kayıtlı acil kişi yok; acil istek gönderilemedi.',
    'rate_limited': 'Son bir saatte çok sayıda acil istek gönderildi; yenisi gönderilmedi.',
}

E164_RE = re.compile(r'\+[1-9]\d{6,14}')
_BSSID_RE = re.compile(r'[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}')
_TELEGRAM_CHAT_RE = re.compile(r'-?\d{1,20}|@[A-Za-z][A-Za-z0-9_]{4,31}')
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')

try:
    from zoneinfo import ZoneInfo
    _ISTANBUL = ZoneInfo('Europe/Istanbul')
except Exception:  # noqa: BLE001 - no tz database: Türkiye has been UTC+3 all year since 2016
    _ISTANBUL = datetime.timezone(datetime.timedelta(hours=3), 'TRT')


def istanbul_now(now=None):
    """Aware datetime in Europe/Istanbul (`now` may be an aware datetime or a Unix time)."""
    if isinstance(now, datetime.datetime):
        return now.astimezone(_ISTANBUL)
    stamp = time.time() if now is None else float(now)
    return datetime.datetime.fromtimestamp(stamp, _ISTANBUL)


class SosRequestError(ValueError):
    """The request body broke the §4.3 rules; `status` is the HTTP status (400 or 413)."""
    def __init__(self, reason, status=400):
        super().__init__(reason)
        self.reason = reason
        self.status = status


class TransportError(Exception):
    """A network call failed (no answer, TLS error, timeout, refused redirect)."""


# --- Request validation -------------------------------------------------------------------
def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _parse_loc(raw):
    """A valid position or None: a bad optional field never blocks an alarm (it is dropped)."""
    if not isinstance(raw, dict):
        return None
    lat, lon = raw.get('lat'), raw.get('lon')
    if not (_is_number(lat) and _is_number(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    loc = {'lat': float(lat), 'lon': float(lon)}
    for key, limit in (('acc_m', 1_000_000), ('age_s', 10 * 365 * 86400)):
        value = raw.get(key)
        if _is_number(value) and 0 <= value <= limit:
            loc[key] = int(round(value))
    return loc


def parse_sos_request(body):
    """Parse the /v1/sos JSON (§4.3). Only a body that is not a JSON object, an unknown `kind` or an
    oversized body is refused: every other field is optional for the alarm, so a malformed one is
    dropped (or defaulted) instead of failing a request the wristband would only retry unchanged."""
    if len(body) > MAX_BODY_BYTES:
        raise SosRequestError('length', 413)
    try:
        data = json.loads(body.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as error:
        raise SosRequestError('json') from error
    if not isinstance(data, dict):
        raise SosRequestError('json')
    kind = data.get('kind')
    if kind not in SOS_KINDS:
        raise SosRequestError('kind')

    name = data.get('name', '')
    if not isinstance(name, str):
        name = ''
    name = ' '.join(_CONTROL_RE.sub(' ', name).split())
    while len(name.encode('utf-8')) > MAX_NAME_BYTES:
        name = name[:-1]

    contacts = data.get('contacts', [])
    clean_contacts = []
    for number in contacts if isinstance(contacts, list) else ():
        if isinstance(number, str) and E164_RE.fullmatch(number) and number not in clean_contacts:
            clean_contacts.append(number)
    clean_contacts = clean_contacts[:MAX_CONTACTS]

    battery = data.get('battery_mv')
    if not (isinstance(battery, int) and not isinstance(battery, bool) and 0 <= battery <= 6000):
        battery = None
    usb = data.get('usb', False)
    if not isinstance(usb, bool):
        usb = False

    loc = _parse_loc(data.get('loc')) if data.get('loc') is not None else None

    wifi = data.get('wifi', [])
    clean_wifi = []
    for ap in wifi if isinstance(wifi, list) else ():
        if not isinstance(ap, dict):
            continue
        bssid, rssi = ap.get('bssid'), ap.get('rssi')
        if (isinstance(bssid, str) and _BSSID_RE.fullmatch(bssid)
                and isinstance(rssi, int) and not isinstance(rssi, bool) and -128 <= rssi <= 0):
            clean_wifi.append({'bssid': bssid.lower(), 'rssi': rssi})
    clean_wifi = clean_wifi[:MAX_WIFI]

    return {
        'kind': kind,
        'name': name,
        'contacts': clean_contacts,
        'battery_mv': battery,
        'usb': usb,
        'follow': data.get('follow') is True,   # §4.20: the position found after an alert, not a new alert
        'loc': loc,
        'wifi': clean_wifi,
    }


# --- Message text (mirrors EmergencyPlan.compose on the phone) ----------------------------
def maps_link(lat, lon):
    return f'https://maps.google.com/?q={lat:.6f},{lon:.6f}'


def age_phrase(age_s):
    if age_s is None or age_s < 0:
        return ''
    if age_s < 60:
        return 'az önce'
    minutes = int(age_s // 60)
    if minutes < 60:
        return f'{minutes} dk önce'
    return f'{minutes // 60} sa önce'


def battery_band(battery_mv, usb=False, low=False):
    """Coarse battery wording, the same bands the firmware speaks; None when unknown."""
    if usb:
        return 'kablodan çalışıyor'
    if not battery_mv:
        return None
    if low:
        return 'az, şarj edilmeli'
    if battery_mv >= 3950:
        return 'dolu'
    if battery_mv >= 3750:
        return 'yarıdan fazla'
    if battery_mv >= 3600:
        return 'yarıdan az'
    return 'az, şarj edilmeli'


def compose_message(request, now=None):
    """Turkish alert text: reason line, location line (or `Konum alınamadı.`), battery, time."""
    name = request.get('name') or ''
    if request.get('follow'):   # not a second emergency: the position that was missing from the first message
        found = 'az önceki acil çağrının konumu bulundu'
        lines = [f"EK BİLGİ (REHBER): {f'{name}: {found}' if name else found.capitalize()}. Ulaşamadıysanız 112'yi arayın."]
    else:
        reason = REASONS[request['kind']]
        lead = f'{name}: {reason}' if name else reason
        lines = [f"ACİL DURUM (REHBER): {lead}. Lütfen hemen arayın; ulaşamazsanız 112'yi arayın."]
    loc = request.get('loc')
    if loc:
        notes = []
        acc = loc.get('acc_m')
        if acc:
            notes.append(f'doğruluk yaklaşık {acc} m')
        age = age_phrase(loc.get('age_s'))
        if age:
            notes.append(age)
        if (loc.get('age_s') or 0) > STALE_FIX_S:
            notes.append('eski olabilir')
        if loc.get('source') == 'wifi':
            notes.append("Wi-Fi'den tahmin")
        line = 'Konum: ' + maps_link(loc['lat'], loc['lon'])
        if notes:
            line += ' (' + ', '.join(notes) + ')'
        lines.append(line)
    else:
        lines.append('Konum alınamadı.')
    tail = []
    band = battery_band(request.get('battery_mv'), usb=request.get('usb', False))
    if band:
        tail.append(f'Bileklik pili {band}.' if not request.get('usb') else f'Bileklik {band}.')
    local = istanbul_now(now)
    tail.append(f'Saat {local.hour}:{local.minute:02d}.')
    lines.append(' '.join(tail))
    return '\n'.join(lines)


# --- Transport ------------------------------------------------------------------------------
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401, PLR0913
        return None  # an alert must not be silently forwarded elsewhere (or to plain http)


class UrllibTransport:
    """HTTPS-only JSON client (certificate verification on, redirects refused)."""

    def __init__(self):
        self._opener = urllib.request.build_opener(_NoRedirect())

    def request(self, method, url, payload=None, headers=None, timeout=6.0):
        """Returns (status, parsed JSON or None). Raises TransportError on network failure."""
        if not str(url).lower().startswith('https://'):
            raise TransportError('https_required')
        data = None
        all_headers = {'Accept': 'application/json'}
        all_headers.update(headers or {})
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
            all_headers['Content-Type'] = 'application/json; charset=utf-8'
        req = urllib.request.Request(url, data=data, headers=all_headers, method=method)
        try:
            with self._opener.open(req, timeout=timeout) as resp:
                status, raw = resp.status, resp.read(MAX_RESPONSE_BYTES)
        except urllib.error.HTTPError as error:
            status, raw = error.code, b''
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise TransportError('network') from error
        try:
            parsed = json.loads(raw.decode('utf-8')) if raw else None
        except (UnicodeDecodeError, ValueError):
            parsed = None
        return status, parsed


# --- Notifiers ------------------------------------------------------------------------------
def _env_list(name):
    return [part.strip() for part in str(os.environ.get(name, '')).split(',') if part.strip()]


class SosConfig:
    """Notifier settings; read from the environment unless given explicitly (tests)."""

    def __init__(self, notifiers=None, webhook_url=None, webhook_token=None, telegram_token=None,
                 telegram_chats=None, geolocate=None, google_key=None):
        env = os.environ.get
        names = notifiers if notifiers is not None else _env_list('REHBER_SOS_NOTIFIERS')
        self.notifiers = [n.lower() for n in names if n.lower() in NOTIFIERS]
        self.webhook_url = (webhook_url if webhook_url is not None else env('REHBER_SOS_WEBHOOK_URL', '')).strip()
        self.webhook_token = (webhook_token if webhook_token is not None
                              else env('REHBER_SOS_WEBHOOK_TOKEN', '')).strip()
        self.telegram_token = (telegram_token if telegram_token is not None
                               else env('REHBER_SOS_TELEGRAM_BOT_TOKEN', '')).strip()
        chats = telegram_chats if telegram_chats is not None else _env_list('REHBER_SOS_TELEGRAM_CHAT_IDS')
        self.telegram_chats = [c for c in chats if _TELEGRAM_CHAT_RE.fullmatch(c)]
        self.geolocate = (geolocate if geolocate is not None else env('REHBER_GEOLOCATE', '')).strip().lower()
        self.google_key = (google_key if google_key is not None else env('REHBER_GOOGLE_GEO_KEY', '')).strip()


class SosGate:
    """Per-token dedupe/rate gate kept in RAM (same rules as the phone's EmergencyPlan.Gate).

    Only alerts that reached at least one person are recorded, so a failed attempt never
    blocks the wristband's retries.
    """

    def __init__(self, clock=time.monotonic, state=None):
        self._clock = clock
        self._lock = threading.Lock()
        self._sends = {}   # key -> list of times
        self._last = {}    # (key, kind) -> (time, delivered)
        self._located = {}   # (key, kind) -> time of the alert whose position the contacts already have
        # REHBER_STATE_DB: the hourly limit and the dedupe window survive a server restart.
        self._state = state
        if state is not None:
            self._sends, self._last = state.load_sos()

    def check(self, key, kind, follow=False, located=False):
        """('allow', None) | ('follow', None) | ('duplicate', delivered) | ('rate_limited', None)."""
        now = self._clock()
        with self._lock:
            sends = [t for t in self._sends.get(key, []) if now - t < HOUR_S]
            self._sends[key] = sends
            last = self._last.get((key, kind))
            if follow and last is not None and now - last[0] < FOLLOW_WINDOW_S:
                return ('follow', None) if located and self._located.get((key, kind)) != last[0] else ('duplicate', last[1])
            if last is not None and now - last[0] < DEDUPE_WINDOW_S:
                return 'duplicate', last[1]
            # The hourly cap guards against a pressed-again chord flooding the relatives. A confirmed
            # fall (30 s pre-alarm) or a spoken emergency (5 s countdown) is never held back by it.
            if kind == 'sos' and len(sends) >= MAX_SENDS_PER_HOUR:
                return 'rate_limited', None
            return 'allow', None

    def record(self, key, kind, delivered, located=False, follow=False):
        if delivered <= 0:
            return
        now = self._clock()
        with self._lock:
            if follow:   # neither a new alert for the hourly limit nor a new dedupe window
                self._located[(key, kind)] = self._last[(key, kind)][0]
                return
            self._sends.setdefault(key, []).append(now)
            self._last[(key, kind)] = (now, delivered)
            if located:
                self._located[(key, kind)] = now
            if self._state is not None:
                self._state.record_sos(key, kind, now, delivered)


def _knows_where(loc):
    return bool(loc) and loc.get('source') != 'wifi' and (loc.get('age_s') or 0) <= FRESH_FIX_S


class SosResult:
    def __init__(self, status, delivered, speech, attempted=0):
        self.status = status
        self.delivered = delivered
        self.speech = speech
        self.attempted = attempted

    def as_dict(self):
        return {'status': self.status, 'delivered': self.delivered, 'speech': self.speech}


class SosService:
    """Builds and delivers alerts; injectable transport and clocks for tests."""

    def __init__(self, config=None, transport=None, gate=None, wall_clock=time.time):
        self.config = config or SosConfig()
        self.transport = transport or UrllibTransport()
        self.gate = gate or SosGate()
        self._wall_clock = wall_clock
        self._key_locks = {}
        self._locks_lock = threading.Lock()

    def _key_lock(self, key):
        with self._locks_lock:
            lock = self._key_locks.get(key)
            if lock is None:
                if len(self._key_locks) > 64:
                    self._key_locks.clear()
                lock = self._key_locks[key] = threading.Lock()
            return lock

    def configured(self):
        return any(n in ('webhook', 'telegram') for n in self.config.notifiers)

    # Location ---------------------------------------------------------------------------
    def _geolocate(self, wifi):
        """Google Geolocation API from Wi-Fi access points; None on any failure."""
        if self.config.geolocate != 'google' or not self.config.google_key or len(wifi) < 2:
            return None
        url = ('https://www.googleapis.com/geolocation/v1/geolocate?key='
               + urllib.parse.quote(self.config.google_key, safe=''))
        payload = {'considerIp': False, 'wifiAccessPoints': [
            {'macAddress': ap['bssid'], 'signalStrength': ap['rssi']} for ap in wifi]}
        try:
            status, data = self.transport.request('POST', url, payload, timeout=GEOLOCATE_TIMEOUT_S)
        except TransportError:
            return None
        if status != 200 or not isinstance(data, dict):
            return None
        where = data.get('location')
        if not isinstance(where, dict):
            return None
        lat, lon, acc = where.get('lat'), where.get('lng'), data.get('accuracy')
        if not (_is_number(lat) and _is_number(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            return None
        loc = {'lat': float(lat), 'lon': float(lon), 'age_s': 0, 'source': 'wifi'}
        if _is_number(acc) and acc > 0:
            loc['acc_m'] = int(round(acc))
        return loc

    # Delivery ---------------------------------------------------------------------------
    def _webhook(self, number, text, request):
        url = self.config.webhook_url
        if not url.lower().startswith('https://'):
            return False
        headers = {}
        if self.config.webhook_token:
            headers['Authorization'] = 'Bearer ' + self.config.webhook_token
        loc = request.get('loc')
        payload = {
            'to': number,
            'text': text,
            'kind': request['kind'],
            'loc': ({k: loc[k] for k in ('lat', 'lon', 'acc_m', 'age_s') if k in loc} if loc else None),
        }
        try:
            status, _ = self.transport.request('POST', url, payload, headers, timeout=WEBHOOK_TIMEOUT_S)
        except TransportError:
            return False
        return 200 <= status < 300

    def _telegram(self, chat_id, text):
        token = self.config.telegram_token
        if not token:
            return False
        url = f'https://api.telegram.org/bot{urllib.parse.quote(token, safe=":")}/sendMessage'
        payload = {'chat_id': chat_id, 'text': text, 'disable_web_page_preview': True}
        try:
            status, data = self.transport.request('POST', url, payload, timeout=TELEGRAM_TIMEOUT_S)
        except TransportError:
            return False
        return status == 200 and isinstance(data, dict) and data.get('ok') is True

    def _jobs(self, request, text):
        jobs = []
        if 'webhook' in self.config.notifiers:
            if self.config.webhook_url:
                jobs.extend((self._webhook, (number, text, request)) for number in request['contacts'])
            else:
                jobs.append((lambda: False, ()))  # named but unusable: one failed attempt
        if 'telegram' in self.config.notifiers:
            if self.config.telegram_token and self.config.telegram_chats:
                jobs.extend((self._telegram, (chat, text)) for chat in self.config.telegram_chats)
            else:
                jobs.append((lambda: False, ()))
        return jobs

    def _deliver(self, jobs):
        if not jobs:
            return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(jobs)),
                                                   thread_name_prefix='rehber-sos') as pool:
            futures = [pool.submit(fn, *args) for fn, args in jobs]
            ok = 0
            for future in futures:
                try:
                    ok += 1 if future.result() else 0
                except Exception:  # noqa: BLE001 - a broken channel is a failed delivery
                    pass
        return ok

    def send(self, request, key='default'):
        """Deliver one validated request; never raises. Returns SosResult."""
        with self._key_lock(key):
            verdict, previous = self.gate.check(key, request['kind'], request.get('follow'), _knows_where(request.get('loc')))
            if verdict == 'duplicate':
                return SosResult('sent', int(previous or 0), SPEECH['duplicate'])
            if verdict == 'rate_limited':
                return SosResult('rate_limited', 0, SPEECH['rate_limited'])
            request = {**request, 'follow': verdict == 'follow'}   # after an alert that reached nobody it is a full alert
            if request.get('loc') is None and request.get('wifi'):
                found = self._geolocate(request['wifi'])
                if found is not None:
                    request = {**request, 'loc': found}
            text = compose_message(request, now=self._wall_clock())
            if 'log' in self.config.notifiers:
                LOG.warning('SOS kind=%s contacts=%d location=%s', request['kind'],
                            len(request['contacts']), 'yes' if request.get('loc') else 'no')
            jobs = self._jobs(request, text)
            if not jobs:
                no_contacts = 'webhook' in self.config.notifiers and not request['contacts']
                return SosResult('not_configured', 0, SPEECH['no_contacts' if no_contacts else 'not_configured'])
            delivered = self._deliver(jobs)
            self.gate.record(key, request['kind'], delivered, located=_knows_where(request.get('loc')), follow=verdict == 'follow')
            if delivered == len(jobs):
                status = 'sent'
            elif delivered > 0:
                status = 'partial'
            else:
                status = 'failed'
            return SosResult(status, delivered, SPEECH[status], attempted=len(jobs))
