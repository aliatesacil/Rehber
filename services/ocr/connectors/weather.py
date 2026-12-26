"""Hava durumu: Open-Meteo tahmin API'si (anahtarsız) (`Weather` protokolü).

Yapılandırma: `{"weather": {"place": "Ankara", "lat": 39.93, "lon": 32.86}}`. Koordinat varsa yalnız koordinat gider
(iki ondalığa yuvarlanmış, ~1 km; kullanıcının tam konumu değil, ayarladığı şehir). Yalnız yer adı varsa Open-Meteo
geocoding bir kez çağrılır (Türkiye sonuçları önce), bulunan koordinat `connectors.json`'a yazılır; klasör salt okunursa
bellekte tutulur. Tahmin günlük değerlerdir: WMO hava kodu → kısa Türkçe özet, en düşük/en yüksek sıcaklık, en yüksek
yağış olasılığı. Bugünden 15 gün sonrasına kadar; dışı `bad_request` (ağa gidilmez). Aynı gün 30 dk önbellekte.
"""
from __future__ import annotations

import datetime
import threading

from .base import (
    LOG,
    ConnectorError,
    clean_text,
    epoch,
    now,
    parse_json,
    query_url,
    raise_for_status,
    tz_name,
    update_config,
    urllib_http,
)

FORECAST_URL = 'https://api.open-meteo.com/v1/forecast'
GEOCODE_URL = 'https://geocoding-api.open-meteo.com/v1/search'
TIMEOUT_S = 10
MAX_DAYS_AHEAD = 15
CACHE_S = 1800
DAILY = 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max'

# WMO hava kodları (Open-Meteo belgesi) → söylenecek kısa özet.
WMO_TR = {
    0: 'açık', 1: 'çoğunlukla açık', 2: 'parçalı bulutlu', 3: 'kapalı',
    45: 'sisli', 48: 'kırağılı sisli',
    51: 'hafif çiseli', 53: 'çiseli', 55: 'yoğun çiseli',
    56: 'hafif dondurucu çiseli', 57: 'dondurucu çiseli',
    61: 'hafif yağmurlu', 63: 'yağmurlu', 65: 'şiddetli yağmurlu',
    66: 'hafif dondurucu yağmurlu', 67: 'dondurucu yağmurlu',
    71: 'hafif karlı', 73: 'karlı', 75: 'yoğun karlı', 77: 'kar taneli',
    80: 'hafif sağanak yağışlı', 81: 'sağanak yağışlı', 82: 'şiddetli sağanak yağışlı',
    85: 'hafif kar sağanaklı', 86: 'yoğun kar sağanaklı',
    95: 'gök gürültülü sağanaklı', 96: 'gök gürültülü ve hafif dolulu', 99: 'gök gürültülü ve dolulu',
}


def summary_tr(code):
    try:
        return WMO_TR.get(int(code), '')
    except (TypeError, ValueError):
        return ''


def _coord(value, low, high):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if low <= number <= high else None


def _first(daily, keys, index):
    for key in keys:
        values = daily.get(key)
        if isinstance(values, list) and index < len(values) and values[index] is not None:
            return values[index]
    return None


class OpenMeteoWeather:
    def __init__(self, config_dir, settings, tz, http=None, clock=None):
        settings = settings or {}
        self.place = clean_text(settings.get('place'), 80)
        self._lat = _coord(settings.get('lat'), -90, 90)
        self._lon = _coord(settings.get('lon'), -180, 180)
        if (self._lat is None or self._lon is None) and not self.place:
            raise ConnectorError('not_configured', 'weather place or coordinates missing')
        self._dir = config_dir
        self._tz = tz
        self._http = http or urllib_http
        self._clock = clock
        self._lock = threading.Lock()
        self._cache = {}

    def __repr__(self):
        return f'OpenMeteoWeather(place={self.place!r})'

    def _get(self, url, params, what):
        status, _headers, data = self._http('GET', query_url(url, params), {'Accept': 'application/json'}, None,
                                            TIMEOUT_S)
        raise_for_status(status, what)
        return parse_json(data, what)

    def geocode(self):
        """Yer adı → (enlem, boylam); Türkiye sonuçları önce. Bulunan koordinat yapılandırmaya yazılır."""
        if not self.place:
            raise ConnectorError('not_configured', 'weather place missing')
        data = self._get(GEOCODE_URL, {'name': self.place, 'count': 5, 'language': 'tr', 'format': 'json'},
                         'Open-Meteo geocoding')
        results = [item for item in data.get('results') or [] if isinstance(item, dict)]
        results.sort(key=lambda item: str(item.get('country_code', '')).upper() != 'TR')
        for item in results:
            lat, lon = _coord(item.get('latitude'), -90, 90), _coord(item.get('longitude'), -180, 180)
            if lat is not None and lon is not None:
                return round(lat, 4), round(lon, 4)
        raise ConnectorError('not_found', 'place not found')

    def coordinates(self):
        with self._lock:
            if self._lat is None or self._lon is None:
                self._lat, self._lon = self.geocode()
                if self._dir is not None:
                    try:
                        update_config(self._dir, 'weather', {'lat': self._lat, 'lon': self._lon})
                    except (OSError, ValueError):
                        LOG.warning('hava durumu koordinatı yapılandırmaya yazılamadı; bellekte tutuluyor')
            return self._lat, self._lon

    def forecast(self, day):
        if isinstance(day, datetime.datetime):
            day = (day if day.tzinfo else day.replace(tzinfo=self._tz)).astimezone(self._tz).date()
        if not isinstance(day, datetime.date):
            raise ConnectorError('bad_request', 'date expected')
        today = now(self._clock, self._tz).date()
        if day < today or day > today + datetime.timedelta(days=MAX_DAYS_AHEAD):
            raise ConnectorError('bad_request', 'day outside the forecast range')
        stamp = epoch(self._clock)
        cached = self._cache.get(day)
        if cached and stamp - cached[0] < CACHE_S:
            return dict(cached[1])
        lat, lon = self.coordinates()
        data = self._get(FORECAST_URL, {
            'latitude': f'{lat:.2f}', 'longitude': f'{lon:.2f}', 'daily': DAILY, 'timezone': tz_name(self._tz),
            'start_date': day.isoformat(), 'end_date': day.isoformat()}, 'Open-Meteo')
        daily = data.get('daily') if isinstance(data.get('daily'), dict) else {}
        days = [str(item) for item in daily.get('time') or []]
        if day.isoformat() not in days:
            raise ConnectorError('not_found', 'no forecast for that day')
        index = days.index(day.isoformat())
        tmin = _first(daily, ('temperature_2m_min',), index)
        tmax = _first(daily, ('temperature_2m_max',), index)
        prob = _first(daily, ('precipitation_probability_max',), index)
        result = {
            'summary_tr': summary_tr(_first(daily, ('weather_code', 'weathercode'), index)),
            'tmin': round(float(tmin)) if tmin is not None else None,
            'tmax': round(float(tmax)) if tmax is not None else None,
            'precip_prob': int(round(float(prob))) if prob is not None else None,
            'place': self.place,
        }
        self._cache[day] = (stamp, result)
        return dict(result)
