"""En küçük CalDAV istemcisi (`Calendar` protokolü): Nextcloud, Radicale, Fastmail, iCloud … (urllib, Basic kimlik).

- `events`: REPORT calendar-query (VEVENT time-range, Depth: 1, sunucudan yinelenenleri açması `expand` ile istenir).
- `create`: yeni UID ile `<uid>.ics` PUT (If-None-Match: *). Zamanlar UTC yazılır (VTIMEZONE gerekmez).
- `move`: GET → yalnız DTSTART/DTEND değişir (DURATION atılır, SEQUENCE artar) → PUT (If-Match: ETag).
- `delete`: DELETE.

Etkinlik kimliği sunucudaki `href`'tir. Yinelenen bir etkinliğin tek tekrarı `href#RECURRENCE-ID` kimliğini alır; onu
taşımak ya da silmek bütün diziyi etkileyeceği için reddedilir (`bad_request`): takvim uygulamasından yapılmalı.
`href` yapılandırılmış takvim adresinin altında olmalıdır (başka bir sunucuya kimlik bilgisi gitmesin).

Küçük ICS ayrıştırıcı/yazıcı: satır katlama (75 bayt, UTF-8 karakteri bölünmez) ve açma, metin kaçışları
(\\\\ \\; \\, \\n), DTSTART/DTEND: tarih (VALUE=DATE), UTC (Z), TZID'li yerel saat, dilimsiz (yapılandırmadaki dilim).
"""
from __future__ import annotations

import base64
import datetime
import re
import urllib.parse
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from .base import (
    ConnectorError,
    Event,
    EventList,
    aware,
    check_url,
    clamp,
    clean_text,
    epoch,
    raise_for_status,
    read_password,
    urllib_http,
    zone,
)
from .gcal import check_range

PASSWORD_FILE = 'caldav_password'
TIMEOUT_S = 10
MAX_EVENTS = 100
NS = {'d': 'DAV:', 'c': 'urn:ietf:params:xml:ns:caldav'}
PRODID = '-//REHBER//Bileklik Asistani//TR'
_DURATION_RE = re.compile(r'([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$')
# Outlook/Exchange bazen Windows saat dilimi adı yazar.
_WINDOWS_TZ = {
    'turkey standard time': 'Europe/Istanbul', 'gtb standard time': 'Europe/Bucharest',
    'w. europe standard time': 'Europe/Berlin', 'gmt standard time': 'Europe/London',
    'utc': 'UTC', 'coordinated universal time': 'UTC',
}


# --- ICS -------------------------------------------------------------------------------------------------
def unfold(text):
    """Katlanmış satırları açar (CRLF ya da LF + boşluk/sekme)."""
    out = []
    for line in re.split(r'\r\n|\n|\r', str(text or '')):
        if line[:1] in (' ', '\t') and out:
            out[-1] += line[1:]
        elif line:
            out.append(line)
    return out


def fold(line, limit=75):
    """Satırı 75 baytlık parçalara katlar; UTF-8 karakteri bölünmez, devam satırı tek boşlukla başlar."""
    if len(line.encode('utf-8')) <= limit:
        return line
    parts, current, size = [], '', 0
    for char in line:
        width = len(char.encode('utf-8'))
        room = limit if not parts else limit - 1
        if size + width > room:
            parts.append(current)
            current, size = char, width
        else:
            current += char
            size += width
    parts.append(current)
    return '\r\n '.join(parts)


def escape_text(value):
    text = str(value or '').replace('\r\n', '\n').replace('\r', '\n')
    return text.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def unescape_text(value):
    return re.sub(r'\\([\\;,nN])', lambda m: '\n' if m.group(1) in 'nN' else m.group(1), str(value or ''))


def parse_line(line):
    """İçerik satırı → (AD, {PARAM: değer}, değer). Tırnaklı parametre değerindeki ':' ve ';' korunur."""
    name_end = None
    in_quote = False
    for index, char in enumerate(line):
        if char == '"':
            in_quote = not in_quote
        elif char == ':' and not in_quote:
            name_end = index
            break
    if name_end is None:
        return line.upper(), {}, ''
    head, value = line[:name_end], line[name_end + 1:]
    pieces, current, in_quote = [], '', False
    for char in head:
        if char == '"':
            in_quote = not in_quote
            current += char
        elif char == ';' and not in_quote:
            pieces.append(current)
            current = ''
        else:
            current += char
    pieces.append(current)
    params = {}
    for piece in pieces[1:]:
        key, _, raw = piece.partition('=')
        params[key.strip().upper()] = raw.strip().strip('"')
    return pieces[0].strip().upper(), params, value


def parse_vevents(text):
    """ICS metni → VEVENT listesi; her biri {AD: (parametreler, değer)} (ilk değer). VALARM içi atlanır."""
    events, stack, current = [], [], None
    for line in unfold(text):
        name, params, value = parse_line(line)
        if name == 'BEGIN':
            stack.append(value.strip().upper())
            if stack[-1] == 'VEVENT':
                current = {}
            continue
        if name == 'END':
            ended = stack.pop() if stack else ''
            if ended == 'VEVENT' and current is not None:
                events.append(current)
                current = None
            continue
        if current is not None and stack and stack[-1] == 'VEVENT':
            current.setdefault(name, (params, value))
    return events


def _tz_of(tzid, default):
    """TZID → saat dilimi: IANA adı, Windows adı ya da "/mozilla.org/…/Europe/Istanbul" gibi önekli ad."""
    tzid = str(tzid or '').strip()
    if not tzid:
        return default
    names = [_WINDOWS_TZ.get(tzid.lower(), tzid)]
    parts = [part for part in tzid.split('/') if part]
    if len(parts) > 2:
        names.append('/'.join(parts[-2:]))
    for name in names:
        candidate = zone(name)
        if getattr(candidate, 'key', None) == name:
            return candidate
    return default


def parse_time(prop, tz):
    """DTSTART/DTEND → (datetime ya da date, tüm gün mü)."""
    params, value = prop
    value = value.strip()
    if params.get('VALUE', '').upper() == 'DATE' or re.fullmatch(r'\d{8}', value):
        try:
            return datetime.datetime.strptime(value[:8], '%Y%m%d').date(), True
        except ValueError:
            raise ConnectorError('network', 'calendar returned an invalid date') from None
    match = re.fullmatch(r'(\d{8}T\d{6})(Z?)', value)
    if not match:
        raise ConnectorError('network', 'calendar returned an invalid time')
    naive = datetime.datetime.strptime(match.group(1), '%Y%m%dT%H%M%S')
    if match.group(2):
        return naive.replace(tzinfo=datetime.timezone.utc), False
    return naive.replace(tzinfo=_tz_of(params.get('TZID'), tz)), False


def parse_duration(value):
    match = _DURATION_RE.match(str(value or '').strip())
    if not match:
        return None
    sign, weeks, days, hours, minutes, seconds = match.groups()
    delta = datetime.timedelta(weeks=int(weeks or 0), days=int(days or 0), hours=int(hours or 0),
                               minutes=int(minutes or 0), seconds=int(seconds or 0))
    return -delta if sign == '-' else delta


def _as_datetime(value, tz):
    if isinstance(value, datetime.datetime):
        return value.astimezone(tz)
    return datetime.datetime.combine(value, datetime.time(0), tz)


def vevent_times(vevent, tz):
    """VEVENT → (başlangıç, bitiş, tüm gün mü); bitiş yoksa DURATION, o da yoksa tüm günde +1 gün."""
    if 'DTSTART' not in vevent:
        raise ConnectorError('network', 'calendar event without DTSTART')
    start, all_day = parse_time(vevent['DTSTART'], tz)
    if 'DTEND' in vevent:
        end, _ = parse_time(vevent['DTEND'], tz)
    elif 'DURATION' in vevent and parse_duration(vevent['DURATION'][1]) is not None:
        end = start + parse_duration(vevent['DURATION'][1])
    else:
        end = start + datetime.timedelta(days=1) if all_day else start
    return _as_datetime(start, tz), _as_datetime(end, tz), all_day


def format_time(name, value):
    if isinstance(value, datetime.datetime):
        utc = value.astimezone(datetime.timezone.utc)
        return f'{name}:{utc.strftime("%Y%m%dT%H%M%SZ")}'
    return f'{name};VALUE=DATE:{value.strftime("%Y%m%d")}'


def _stamp(clock):
    return datetime.datetime.fromtimestamp(epoch(clock), datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def build_calendar(uid, title, start, end, location='', clock=None):
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', f'PRODID:{PRODID}', 'CALSCALE:GREGORIAN', 'BEGIN:VEVENT',
             f'UID:{uid}', f'DTSTAMP:{_stamp(clock)}', format_time('DTSTART', start), format_time('DTEND', end),
             f'SUMMARY:{escape_text(title)}']
    if location:
        lines.append(f'LOCATION:{escape_text(location)}')
    lines += ['END:VEVENT', 'END:VCALENDAR']
    return '\r\n'.join(fold(line) for line in lines) + '\r\n'


def retime_calendar(text, start, end, clock=None):
    """Var olan takvim nesnesinde yalnız ilk VEVENT'in zamanını değiştirir; öteki satırlar olduğu gibi kalır."""
    lines = unfold(text)
    out, depth, in_event, seen_event, sequence, insert_at = [], [], False, 0, None, None
    for line in lines:
        name, _params, value = parse_line(line)
        if name == 'BEGIN':
            depth.append(value.strip().upper())
            out.append(line)
            if depth[-1] == 'VEVENT':
                seen_event += 1
                in_event = seen_event == 1
                if in_event:
                    insert_at = len(out)  # yeni zaman satırları VALARM'dan önce, özelliklerin başına
            continue
        if name == 'END':
            ended = depth.pop() if depth else ''
            if ended == 'VEVENT' and in_event:
                out[insert_at:insert_at] = [
                    format_time('DTSTART', start), format_time('DTEND', end), f'SEQUENCE:{(sequence or 0) + 1}',
                    f'DTSTAMP:{_stamp(clock)}', f'LAST-MODIFIED:{_stamp(clock)}']
                in_event = False
            out.append(line)
            continue
        if in_event and depth and depth[-1] == 'VEVENT':
            if name in ('RRULE', 'RDATE', 'RECURRENCE-ID'):
                raise ConnectorError('bad_request', 'recurring event; change it in the calendar app')
            if name == 'SEQUENCE':
                sequence = clamp(value, 0, 10 ** 6, 0)
                continue
            if name in ('DTSTART', 'DTEND', 'DURATION', 'DTSTAMP', 'LAST-MODIFIED'):
                continue
        out.append(line)
    if seen_event != 1:
        raise ConnectorError('bad_request', 'recurring event; change it in the calendar app')
    return '\r\n'.join(fold(line) for line in out) + '\r\n'


# --- WebDAV -------------------------------------------------------------------------------------------------
def _utc(value):
    return value.astimezone(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def report_body(start, end):
    s, e = _utc(start), _utc(end)
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">'
        f'<d:prop><d:getetag/><c:calendar-data><c:expand start="{s}" end="{e}"/></c:calendar-data></d:prop>'
        '<c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT">'
        f'<c:time-range start="{s}" end="{e}"/>'
        '</c:comp-filter></c:comp-filter></c:filter></c:calendar-query>').encode('utf-8')


def parse_multistatus(data):
    """207 Multi-Status → [(href, calendar-data metni)].

    Yalnız UTF-8 kabul edilir: UTF-8 olarak çözülemeyen, NUL içeren (BOM'suz UTF-16) ya da başka bir kodlama bildiren
    gövde ayrıştırılmadan reddedilir; böylece DTD/ENTITY denetimi kodlama değiştirilerek atlatılamaz. DTD/ENTITY
    bildirimli XML reddedilir (defusedxml yok: yalnız standart kütüphane; dış varlık ve "billion laughs" girişimlerine
    karşı). Python'un expat'ı dış varlıkları zaten çözmez."""
    data = data or b''
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        raise ConnectorError('network', 'CalDAV XML is not UTF-8') from None
    if '\x00' in text:
        raise ConnectorError('network', 'CalDAV XML is not UTF-8')
    declared = re.match(r'\ufeff?\s*<\?xml[^>]*?\bencoding\s*=\s*["\']([^"\']*)["\']', text)
    if declared and declared.group(1).strip().lower() not in ('utf-8', 'utf8'):
        raise ConnectorError('network', 'CalDAV XML declares a non-UTF-8 encoding')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)', text, re.I):
        raise ConnectorError('network', 'CalDAV XML with a DTD refused')
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        raise ConnectorError('network', 'CalDAV returned invalid XML') from None
    out = []
    for response in root.findall('d:response', NS):
        href = (response.findtext('d:href', default='', namespaces=NS) or '').strip()
        for propstat in response.findall('d:propstat', NS):
            status = propstat.findtext('d:status', default='', namespaces=NS) or ''
            if status and ' 200 ' not in f'{status} ':
                continue
            text = propstat.findtext('d:prop/c:calendar-data', default='', namespaces=NS) or ''
            if href and text.strip():
                out.append((href, text))
    return out


class CalDavCalendar:
    def __init__(self, config_dir, settings, tz, http=None, clock=None):
        settings = settings or {}
        url = str(settings.get('url') or '').strip()
        user = clean_text(settings.get('user'), 254)
        if not url or not user:
            raise ConnectorError('not_configured', 'CalDAV url or user missing')
        if not url.endswith('/'):
            url += '/'
        check_url(url)
        self.url = url
        self.user = user
        self._base = urllib.parse.urlsplit(url)
        self._password = read_password(Path(config_dir) / PASSWORD_FILE)
        self._tz = tz
        self._http = http or urllib_http
        self._clock = clock

    def __repr__(self):
        return f'CalDavCalendar(host={self._base.hostname!r})'

    def _headers(self, extra=None):
        pair = f'{self.user}:{self._password.reveal()}'.encode('utf-8')
        headers = {'Authorization': 'Basic ' + base64.b64encode(pair).decode('ascii')}
        headers.update(extra or {})
        return headers

    def _call(self, method, url, body=None, extra=None):
        return self._http(method, url, self._headers(extra), body, TIMEOUT_S)

    def _event_url(self, event_id):
        event_id = str(event_id or '')
        if '#' in event_id:
            raise ConnectorError('bad_request', 'recurring event; change it in the calendar app')
        if not event_id or len(event_id) > 1024 or re.search(r'[\s?]', event_id):
            raise ConnectorError('bad_request', 'invalid event id')
        url = urllib.parse.urljoin(self.url, event_id)
        parts = urllib.parse.urlsplit(url)
        if (parts.scheme, parts.netloc) != (self._base.scheme, self._base.netloc) \
                or not parts.path.startswith(self._base.path) or parts.path == self._base.path or parts.query:
            raise ConnectorError('bad_request', 'event is not in the configured calendar')
        return url

    def _event_id(self, href):
        return urllib.parse.urlsplit(urllib.parse.urljoin(self.url, href)).path

    def _event(self, event_id, vevent):
        start, end, all_day = vevent_times(vevent, self._tz)
        return Event(id=event_id, title=clean_text(unescape_text(vevent.get('SUMMARY', ({}, ''))[1]), 300),
                     start=start, end=end, location=clean_text(unescape_text(vevent.get('LOCATION', ({}, ''))[1]), 300),
                     all_day=all_day)

    def events(self, start, end, limit=20):
        start, end = aware(start, self._tz), aware(end, self._tz)
        start, end = _as_datetime(start, self._tz), _as_datetime(end, self._tz)
        if end <= start:
            raise ConnectorError('bad_request', 'end must be after start')
        limit = clamp(limit, 1, MAX_EVENTS, 20)
        status, _headers, data = self._call('REPORT', self.url, report_body(start, end), {
            'Depth': '1', 'Content-Type': 'application/xml; charset=utf-8'})
        raise_for_status(status, 'CalDAV')
        out = EventList()
        for href, text in parse_multistatus(data):
            event_id = self._event_id(href)
            vevents = parse_vevents(text)
            out.unread += not vevents        # only events were asked for: this one is broken
            for vevent in vevents:
                if vevent.get('STATUS', ({}, ''))[1].strip().upper() == 'CANCELLED':
                    continue
                try:
                    event = self._event(event_id, vevent)
                except ConnectorError:
                    out.unread += 1
                    continue
                if 'RECURRENCE-ID' in vevent or 'RRULE' in vevent:
                    event.id = f'{event_id}#{vevent.get("RECURRENCE-ID", ({}, "series"))[1].strip()}'
                overlaps = event.end > start and event.start < end
                if overlaps or (event.start == event.end and start <= event.start < end):
                    out.append(event)
        out.sort(key=lambda event: (event.start, event.title))
        out.more = len(out) > limit
        del out[limit:]
        return out

    def create(self, title, start, end, location=''):
        title = clean_text(title, 300)
        if not title:
            raise ConnectorError('bad_request', 'event title is empty')
        start, end, all_day = check_range(start, end, self._tz)
        location = clean_text(location, 300)
        uid = f'{uuid.uuid4()}@rehber'
        url = urllib.parse.urljoin(self.url, f'{uid.partition("@")[0]}.ics')
        body = build_calendar(uid, title, start, end, location, self._clock).encode('utf-8')
        status, _headers, _data = self._call('PUT', url, body, {
            'Content-Type': 'text/calendar; charset=utf-8', 'If-None-Match': '*'})
        raise_for_status(status, 'CalDAV')
        return Event(id=urllib.parse.urlsplit(url).path, title=title, start=_as_datetime(start, self._tz),
                     end=_as_datetime(end, self._tz), location=location, all_day=all_day)

    def move(self, event_id, start, end):
        url = self._event_url(event_id)
        start, end, _all_day = check_range(start, end, self._tz)
        status, headers, data = self._call('GET', url)
        raise_for_status(status, 'CalDAV')
        text = data.decode('utf-8', 'replace')
        updated = retime_calendar(text, start, end, self._clock)
        extra = {'Content-Type': 'text/calendar; charset=utf-8'}
        if headers.get('etag'):
            extra['If-Match'] = headers['etag']
        status, _headers, _data = self._call('PUT', url, updated.encode('utf-8'), extra)
        if status == 412:
            raise ConnectorError('bad_request', 'event changed meanwhile; try again')
        raise_for_status(status, 'CalDAV')
        vevents = parse_vevents(updated)
        return self._event(urllib.parse.urlsplit(url).path, vevents[0])

    def delete(self, event_id):
        status, _headers, _data = self._call('DELETE', self._event_url(event_id))
        raise_for_status(status, 'CalDAV')
