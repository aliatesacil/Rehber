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
phone. A request may carry the number of its event (`id`): the wristband repeats an unanswered
alert once a minute for half an hour. One that was delivered is answered "sent" again without a
second message (only a position that was missing from it still goes out). A channel that took the
message and did not answer may have delivered it: it is asked again every ten minutes, not every
time, and the wristband hears "failed" meanwhile. `announce()` tells the wristband that this server
knows the numbers. Only the standard library is used for HTTP; the transport is injectable for tests.
"""
import concurrent.futures
import contextlib
import datetime
import http.client
import json
import logging
import math
import os
import re
import sqlite3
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
EVENT_WINDOW_S = HOUR_S   # after its last repeat: the wristband repeats one event for 33 minutes, and starts anew at most 3 times
EVENT_MAX_S = 6 * HOUR_S   # ... and after the alert itself, whatever keeps repeating it
MAX_EVENTS = 32   # per wristband
UNSURE_RETRY_S = 600.0   # a channel that took the message and did not answer
UNSURE_QUICK_S, UNSURE_QUICK_FOR_S = 15.0, 60.0   # ... but while the alert is new, the wristband's quick tries (20 s apart) all count
ID_HEADER = 'X-Sos-Id'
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
    """A network call failed (no connection, TLS error, refused redirect)."""


class OutcomeUnknown(TransportError):
    """The request went out whole and no answer came: the other side may have done what it asks."""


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


_EVENT_RE = re.compile(r'[0-9A-Za-z_-]{1,32}')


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

    event = data.get('id')
    if not (isinstance(event, str) and _EVENT_RE.fullmatch(event)):
        event = None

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
        'id': event,   # the same for every try of one alarm; None: an older wristband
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
    """HTTPS-only JSON client (certificate verification on, redirects refused). `max_bytes`: the longest answer that is
    read; `plain_http(url)`: which http:// addresses are allowed too (walk_maps.py: a map server of one's own; default none)."""

    def __init__(self, max_bytes=MAX_RESPONSE_BYTES, plain_http=None):
        self._opener = urllib.request.build_opener(_NoRedirect())
        self._max_bytes, self._plain_http = max_bytes, plain_http

    def request(self, method, url, payload=None, headers=None, timeout=6.0):
        """Returns (status, parsed JSON or None). Raises OutcomeUnknown when the request went out and no status came back,
        TransportError for every other network failure."""
        if not str(url).lower().startswith('https://') and not (self._plain_http and str(url).startswith('http://') and
                                                                self._plain_http(url)):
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
                status, raw = resp.status, b''
                with contextlib.suppress(OSError, http.client.HTTPException):   # the status alone is an answer
                    raw = resp.read(self._max_bytes)
        except urllib.error.HTTPError as error:
            status, raw = error.code, b''
        except (urllib.error.URLError, http.client.InvalidURL, ValueError) as error:   # urllib wraps what fails up to the last byte sent
            raise TransportError('network') from error
        except (OSError, http.client.HTTPException) as error:
            raise OutcomeUnknown('no_answer') from error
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


NOWHERE, SOMEWHERE, FRESH = 0, 1, 2   # what a message says about the place


def _place(loc):
    """FRESH: the contacts "have the position". An old one or a guess from Wi-Fi still beats none."""
    if not loc:
        return NOWHERE
    return FRESH if loc.get('source') != 'wifi' and (loc.get('age_s') or 0) <= FRESH_FIX_S else SOMEWHERE


class _Alert:
    """One alert: when it was delivered (or first tried), when it was last asked for, how many people have it, what they know
    of the place, and the channels that did not say what became of it ({name: time})."""
    __slots__ = ('kind', 'at', 'seen', 'delivered', 'place', 'unsure')

    def __init__(self, kind, at, seen=None, delivered=0, place=NOWHERE, unsure=None):
        self.kind, self.at, self.seen, self.delivered, self.place = kind, at, at if seen is None else seen, delivered, place
        self.unsure = unsure or {}


class SosGate:
    """Per-token dedupe/rate gate kept in RAM (same rules as the phone's EmergencyPlan.Gate).

    Only alerts that reached at least one person block a repeat, so a failed attempt never
    blocks the wristband's retries.
    """

    def __init__(self, clock=time.monotonic, state=None):
        self._clock = clock
        self._lock = threading.Lock()
        self._sends = {}   # key -> list of times
        self._last = {}    # (key, kind) -> _Alert: the last one that was delivered
        self._events = {}  # key -> {event: _Alert}; two numbers can be one alert (the 60 s rule)
        # REHBER_STATE_DB: the hourly limit, the dedupe window and the numbered alerts survive a server restart.
        self._state = state
        if state is not None:
            self._sends, last = state.load_sos()
            self._last = {(key, kind): _Alert(kind, at, delivered=delivered) for (key, kind), (at, delivered) in last.items()}
            for key, items in state.load_sos_events().items():
                self._events[key] = {event: _Alert(*rest) for event, *rest in items}
                for alert in self._events[key].values():
                    last = self._last.get((key, alert.kind))
                    if last is not None and alert.delivered and abs(alert.at - last.at) < 1.0:
                        self._last[(key, alert.kind)] = alert

    def _store(self, write, *args):
        """An alert never waits for the state file: with a full disk it counts in RAM, until a restart."""
        try:
            write(*args)
        except (sqlite3.Error, OSError) as error:
            LOG.error('SOS state not written: %s', type(error).__name__)

    def _save(self, key):
        events = self._events[key]
        while len(events) > MAX_EVENTS:
            del events[min(events, key=lambda event: events[event].seen)]
        if self._state is not None:
            self._store(self._state.save_sos_events, key,
                        [(event, a.kind, a.at, a.seen, a.delivered, a.place, a.unsure) for event, a in events.items()])

    def _known(self, key, event, now):
        events = self._events[key] = {name: a for name, a in self._events.get(key, {}).items()
                                      if now - a.seen < EVENT_WINDOW_S and now - a.at < EVENT_MAX_S}
        return events.get(event) if event else None

    def check(self, key, kind, follow=False, place=NOWHERE, event=None):
        """('allow', None) | ('follow', delivered) | ('duplicate', delivered) | ('rate_limited', None). follow: the alert has
        arrived, its position has not."""
        now = self._clock()
        with self._lock:
            sends = [t for t in self._sends.get(key, []) if now - t < HOUR_S]
            self._sends[key] = sends
            alert = self._known(key, event, now)
            last = self._last.get((key, kind))
            if alert is None or not alert.delivered:
                if follow and last is not None and now - last.at < FOLLOW_WINDOW_S:
                    return ('follow' if place == FRESH and last.place != FRESH else 'duplicate'), last.delivered
                alert = None
                if last is not None and now - last.at < DEDUPE_WINDOW_S:
                    if not event:
                        return 'duplicate', last.delivered
                    alert = self._events[key][event] = last   # said to be sent with that one: its own repeats are too
            if alert is not None:
                alert.seen = now
                self._save(key)
                return ('follow' if place > alert.place else 'duplicate'), alert.delivered
            # The hourly cap guards against a pressed-again chord flooding the relatives. A confirmed
            # fall (30 s pre-alarm) or a spoken emergency (5 s countdown) is never held back by it.
            if kind == 'sos' and len(sends) >= MAX_SENDS_PER_HOUR:
                return 'rate_limited', None
            return 'allow', None

    def held(self, key, event):
        """The channels of a numbered alert that may have delivered it a moment ago."""
        now = self._clock()
        with self._lock:
            alert = self._events.get(key, {}).get(event)
            if alert is None:
                return set()
            wait = lambda at: UNSURE_QUICK_S if at - alert.at < UNSURE_QUICK_FOR_S else UNSURE_RETRY_S
            return {name for name, at in alert.unsure.items() if now - at < wait(at)}

    def record(self, key, kind, delivered, place=NOWHERE, follow=False, event=None, tried=(), unsure=()):
        """`tried`, `unsure`: names of the channels that were asked and of those among them that did not answer."""
        now = self._clock()
        with self._lock:
            events = self._events.setdefault(key, {})
            alert = events.get(event) or (self._last[(key, kind)] if follow else _Alert(kind, now))
            if delivered > 0:
                alert.place = max(alert.place, place)
            if delivered > 0 and not follow:   # a position is neither a new alert for the hourly limit nor a new dedupe window
                alert.at, alert.delivered = now, delivered
                self._sends.setdefault(key, []).append(now)
                self._last[(key, kind)] = alert
                if self._state is not None:
                    self._store(self._state.record_sos, key, kind, now, delivered)
            if not event:
                return
            alert.unsure = {name: at for name, at in alert.unsure.items() if name not in tried} | dict.fromkeys(unsure, now)
            if alert.delivered or alert.unsure:
                alert.seen = now
                events[event] = alert
                self._save(key)
            else:
                events.pop(event, None)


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
        """Can any channel reach a person? A channel that is named but has no address or key cannot."""
        c = self.config
        return bool('webhook' in c.notifiers and c.webhook_url.lower().startswith('https://')
                    or 'telegram' in c.notifiers and c.telegram_token and c.telegram_chats)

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
        if request.get('id'):   # the same for every try of one message, so that the gateway can drop a second one
            payload['id'] = request['id'] + ('-loc' if request.get('follow') else '')
        try:
            status, _ = self.transport.request('POST', url, payload, headers, timeout=WEBHOOK_TIMEOUT_S)
        except OutcomeUnknown:
            raise
        except TransportError:
            return False
        if status == 504:   # the gateway's own proxy gave up waiting: the message may be on its way
            raise OutcomeUnknown('gateway_timeout')
        return 200 <= status < 300

    def _telegram(self, chat_id, text):
        token = self.config.telegram_token
        if not token:
            return False
        url = f'https://api.telegram.org/bot{urllib.parse.quote(token, safe=":")}/sendMessage'
        payload = {'chat_id': chat_id, 'text': text, 'disable_web_page_preview': True}
        try:
            status, data = self.transport.request('POST', url, payload, timeout=TELEGRAM_TIMEOUT_S)
        except OutcomeUnknown:
            raise
        except TransportError:
            return False
        if status == 504 or status == 200 and not isinstance(data, dict):
            raise OutcomeUnknown('no_answer')
        return status == 200 and data.get('ok') is True

    def _jobs(self, request):
        """[(name, call(text, request))], one per person. The names stay the same over the tries of one alert."""
        jobs, sort = [], 'loc-' if request['follow'] else ''
        if 'webhook' in self.config.notifiers:
            if self.config.webhook_url:
                jobs.extend((f'{sort}webhook{n}', lambda text, request, number=number: self._webhook(number, text, request))
                            for n, number in enumerate(request['contacts']))
            else:
                jobs.append(('webhook', lambda text, request: False))  # named but unusable: one failed attempt
        if 'telegram' in self.config.notifiers:
            if self.config.telegram_token and self.config.telegram_chats:
                jobs.extend((f'{sort}telegram{n}', lambda text, request, chat=chat: self._telegram(chat, text))
                            for n, chat in enumerate(self.config.telegram_chats))
            else:
                jobs.append(('telegram', lambda text, request: False))
        return jobs

    def _deliver(self, jobs, text, request):
        """(how many people have it, the names of the jobs whose outcome is unknown)"""
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(jobs)),
                                                   thread_name_prefix='rehber-sos') as pool:
            futures = [(name, pool.submit(call, text, request)) for name, call in jobs]
            ok, unsure = 0, []
            for name, future in futures:
                try:
                    ok += 1 if future.result() else 0
                except OutcomeUnknown:
                    unsure.append(name)
                except Exception:  # noqa: BLE001 - a broken channel is a failed delivery
                    pass
        return ok, unsure

    def send(self, request, key='default'):
        """Deliver one validated request; never raises. Returns SosResult."""
        event = request.get('id')
        with self._key_lock(key):
            verdict, previous = self.gate.check(key, request['kind'], request.get('follow'), _place(request.get('loc')), event=event)
            if verdict == 'duplicate':
                return SosResult('sent', int(previous or 0), SPEECH['duplicate'])
            if verdict == 'rate_limited':
                return SosResult('rate_limited', 0, SPEECH['rate_limited'])
            repeated = verdict == 'follow' and not request.get('follow')   # a repeat of the alert that brings its position
            request = {**request, 'follow': verdict == 'follow'}   # after an alert that reached nobody it is a full alert
            result = self._send(request, key, event)
            # The alert itself has arrived, whatever becomes of the position: the wristband must hear that.
            return SosResult('sent', int(previous or 0), SPEECH['duplicate']) if repeated else result

    def _send(self, request, key, event):
        jobs = self._jobs(request)
        held = self.gate.held(key, event)
        due = [job for job in jobs if job[0] not in held]
        if jobs and not due:
            return SosResult('failed', 0, SPEECH['failed'])
        if request.get('loc') is None and request.get('wifi'):
            found = self._geolocate(request['wifi'])
            if found is not None:
                request = {**request, 'loc': found}
        text = compose_message(request, now=self._wall_clock())
        if 'log' in self.config.notifiers:
            LOG.warning('SOS kind=%s contacts=%d location=%s', request['kind'],
                        len(request['contacts']), 'yes' if request.get('loc') else 'no')
        if not jobs:
            no_contacts = 'webhook' in self.config.notifiers and not request['contacts']
            return SosResult('not_configured', 0, SPEECH['no_contacts' if no_contacts else 'not_configured'])
        delivered, unsure = self._deliver(due, text, request)
        self.gate.record(key, request['kind'], delivered, _place(request.get('loc')), follow=request['follow'], event=event,
                         tried=[name for name, _ in due], unsure=unsure)
        if delivered == len(jobs):
            status = 'sent'
        elif delivered > 0:
            status = 'partial'
        else:
            status = 'failed'
        return SosResult(status, delivered, SPEECH[status], attempted=len(due))


def announce(application):
    """Every reply says that this server tells the tries of one alert apart by their number. The wristband repeats an alert for
    half an hour only to a server that said so: an older one would send each repeat as a new alert."""
    plain = application._dispatch

    def dispatch(env, start_response):
        def answer(status, headers, *error):
            return start_response(status, [*headers, (ID_HEADER, '1')], *error)
        return plain(env, answer)
    application._dispatch = dispatch
    return application
