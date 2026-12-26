"""Google Takvim v3 bağlayıcısı (`Calendar` protokolü), birincil takvim.

- `events`: `events.list` singleEvents=true (yinelenen etkinlikler tek tek), orderBy=startTime, timeMin/timeMax.
- `create`: `events.insert`; `move`: `events.patch` (yalnız başlangıç/bitiş); `delete`: `events.delete`.

Zamanlar saat dilimli datetime'dır; saat dilimsiz verilirse yapılandırmadaki dilim (varsayılan Europe/Istanbul)
kabul edilir. `create`/`move`'a datetime yerine `date` verilirse tüm gün etkinliği olur (bitiş günü dahil değil).
Katılımcılara bildirim gönderilmez (Google'ın varsayılanı).
"""
from __future__ import annotations

import datetime
import re
import urllib.parse

from .base import ConnectorError, Event, EventList, aware, clamp, clean_text, tz_name

API = 'https://www.googleapis.com/calendar/v3/calendars/primary/events'
MAX_EVENTS = 100
_ID_RE = re.compile(r'[A-Za-z0-9_@.-]{1,1024}')


def rfc3339(value):
    return value.isoformat(timespec='seconds')


def parse_when(obj, tz):
    """Google `start`/`end` nesnesi → (saat dilimli datetime, tüm gün mü)."""
    obj = obj or {}
    if obj.get('dateTime'):
        try:
            value = datetime.datetime.fromisoformat(str(obj['dateTime']))
        except ValueError:
            raise ConnectorError('network', 'Calendar returned an invalid time') from None
        if value.tzinfo is None:
            value = value.replace(tzinfo=tz)
        return value.astimezone(tz), False
    if obj.get('date'):
        try:
            day = datetime.date.fromisoformat(str(obj['date']))
        except ValueError:
            raise ConnectorError('network', 'Calendar returned an invalid date') from None
        return datetime.datetime.combine(day, datetime.time(0), tz), True
    raise ConnectorError('network', 'Calendar event without a time')


def event_from(item, tz):
    start, all_day = parse_when(item.get('start'), tz)
    end, _ = parse_when(item.get('end') or item.get('start'), tz)
    return Event(id=str(item.get('id') or ''), title=clean_text(item.get('summary'), 300), start=start, end=end,
                 location=clean_text(item.get('location'), 300), all_day=all_day)


def check_range(start, end, tz):
    """Başlangıç/bitiş denetimi. Döner: (başlangıç, bitiş, tüm gün mü)."""
    start, end = aware(start, tz), aware(end, tz)
    start_day = not isinstance(start, datetime.datetime)
    end_day = not isinstance(end, datetime.datetime)
    if start_day != end_day:
        raise ConnectorError('bad_request', 'start and end must both be dates or both be datetimes')
    if start_day and end <= start:
        end = start + datetime.timedelta(days=1)
    if end <= start:
        raise ConnectorError('bad_request', 'end must be after start')
    return start, end, start_day


def when_body(value, tz, patch=False):
    if isinstance(value, datetime.datetime):
        body = {'dateTime': rfc3339(value), 'timeZone': tz_name(tz)}
        if patch:
            body['date'] = None  # tüm gün etkinliği saatliye dönerken eski `date` silinsin
        return body
    body = {'date': value.isoformat()}
    if patch:
        body.update(dateTime=None, timeZone=None)
    return body


class GoogleCalendar:
    def __init__(self, auth, tz, clock=None):
        self._auth = auth
        self._tz = tz
        self._clock = clock

    def __repr__(self):
        return 'GoogleCalendar(primary)'

    def _json(self, method, url, params=None, body=None):
        return self._auth.json(method, url, params=params, json_body=body, what='Calendar')

    @staticmethod
    def _url(event_id):
        event_id = str(event_id or '')
        if not _ID_RE.fullmatch(event_id):
            raise ConnectorError('bad_request', 'invalid event id')
        return f'{API}/{urllib.parse.quote(event_id, safe="")}'

    def events(self, start, end, limit=20):
        start, end = aware(start, self._tz), aware(end, self._tz)
        if not isinstance(start, datetime.datetime):
            start = datetime.datetime.combine(start, datetime.time(0), self._tz)
        if not isinstance(end, datetime.datetime):
            end = datetime.datetime.combine(end, datetime.time(0), self._tz)
        if end <= start:
            raise ConnectorError('bad_request', 'end must be after start')
        limit = clamp(limit, 1, MAX_EVENTS, 20)
        data = self._json('GET', API, {
            'timeMin': rfc3339(start), 'timeMax': rfc3339(end), 'singleEvents': 'true', 'orderBy': 'startTime',
            'maxResults': limit, 'timeZone': tz_name(self._tz)})
        out = EventList()
        for item in data.get('items') or []:
            if isinstance(item, dict) and item.get('status') == 'cancelled':
                continue
            try:
                if not isinstance(item, dict):
                    raise ConnectorError('network', 'event is not an object')
                out.append(event_from(item, self._tz))
            except ConnectorError:
                out.unread += 1
        out.more = len(out) > limit or bool(data.get('nextPageToken'))
        del out[limit:]
        return out

    def create(self, title, start, end, location=''):
        title = clean_text(title, 300)
        if not title:
            raise ConnectorError('bad_request', 'event title is empty')
        start, end, _all_day = check_range(start, end, self._tz)
        body = {'summary': title, 'start': when_body(start, self._tz), 'end': when_body(end, self._tz)}
        location = clean_text(location, 300)
        if location:
            body['location'] = location
        return event_from(self._json('POST', API, body=body), self._tz)

    def move(self, event_id, start, end):
        url = self._url(event_id)
        start, end, _all_day = check_range(start, end, self._tz)
        body = {'start': when_body(start, self._tz, patch=True), 'end': when_body(end, self._tz, patch=True)}
        return event_from(self._json('PATCH', url, body=body), self._tz)

    def delete(self, event_id):
        self._json('DELETE', self._url(event_id))
