"""Yol tarifinin ücretsiz harita servisleri (docs/architecture/YOL_TARIFI.md §3.4): yer arama Photon, olmazsa Nominatim;
yaya yolu Valhalla, olmazsa OSRM. Hepsi anahtarsız, veri © OpenStreetMap katkıda bulunanlar (ODbL).

Bu servislere yalnız konum ve aranan yer gider: ad, belirteç, cihaz numarası, istek kimliği ve kullanıcının görme engelli
olduğu gitmez. (Valhalla'nın "blind" yürüyüş türü bu yüzden kullanılmaz.) Konum, yer adı ve adres satırı günlüğe yazılmaz."""
import difflib
import ipaddress
import logging
import math
import os
import re
import threading
import time
import urllib.parse

import walk_path
from scene import tr_fold
from sos import TransportError, UrllibTransport
from walk_words import CATEGORIES, GENERIC

LOG = logging.getLogger('rehber.nav')
TIMEOUT_S = 6.0
TOTAL_S = 20.0                   # all map calls of one route together: the wristband waits 30 s for the answer
MIN_GAP_S = 1.0                  # the public servers' rule: at most one request a second
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_SHAPE_POINTS = 20000
MAX_WALK_M = 5000
SAME_CITY_M = 60000
SEARCH_LIMIT = 10
_TURN_TYPES = {9: 'right', 10: 'right', 11: 'right', 14: 'left', 15: 'left', 16: 'left', 12: 'right', 13: 'left',
               18: 'right', 20: 'right', 23: 'right', 19: 'left', 21: 'left', 24: 'left'}
_FERRY_TYPES = (28, 29)


class ServiceDown(Exception):
    """A map service gave no usable answer; the message is the service's name only."""


class NoWay(Exception):
    """The service answered: there is no walking route. `ferry`: only with a ship."""

    def __init__(self, ferry=False):
        super().__init__('ferry' if ferry else 'none')
        self.ferry = ferry


class TooLong(Exception):
    def __init__(self, metres):
        super().__init__('too_long')
        self.metres = metres


class Place:
    __slots__ = ('name', 'area', 'street', 'lat', 'lon', 'words', 'own', 'tag', 'distance', 'grade')

    def __init__(self, name, area, street, lat, lon, words, own, tag=''):
        self.name, self.area, self.street, self.lat, self.lon = name, area, street, lat, lon
        self.words, self.own = words, own      # folded words of the whole address / of the name and the street
        self.tag, self.distance, self.grade = tag, 0.0, 0     # OSM key:value; rank(): 0 = exactly the name that was said

    def __repr__(self):
        return '<Place>'


class Way:
    """A drawn route: the shape, the announced turns and what the summary mentions."""

    def __init__(self, points, turns, seconds, stairs=0, lifts=0):
        self.points, self.turns, self.seconds, self.stairs, self.lifts = points, turns, seconds, stairs, lifts


class Deadline:
    def __init__(self, seconds=TOTAL_S, clock=time.monotonic):
        self._clock, self._end = clock, clock() + seconds

    def left(self):
        return self._end - self._clock()


class _Pace:
    """At most one request a second to one service; a caller waits for its turn, or is told there is no time for it."""

    def __init__(self, gap=MIN_GAP_S, clock=time.monotonic, sleep=time.sleep):
        self._gap, self._clock, self._sleep, self._lock, self._next = gap, clock, sleep, threading.Lock(), None

    def take(self, budget):
        with self._lock:
            now = self._clock()
            start = now if self._next is None else max(now, self._next)
            if start - now > max(0.0, budget):
                return False
            self._next = start + self._gap
        if start > now:
            self._sleep(start - now)
        return True


def _own_network(url):
    """Plain http only to a server of one's own: this computer, the home network or a compose service name."""
    host = urllib.parse.urlsplit(url).hostname or ''
    try:
        address = ipaddress.ip_address(host)
        return address.is_loopback or address.is_private
    except ValueError:
        return host == 'localhost' or (bool(host) and '.' not in host) or host == 'host.docker.internal'


def _base(name, default):
    url = (os.environ.get(name, '') or default).strip().rstrip('/')
    if not (url.startswith('https://') or (url.startswith('http://') and _own_network(url))):
        LOG.warning('%s geçersiz (https:// ya da kendi ağındaki http:// olmalı); varsayılan servis kullanılıyor', name)
        return default
    return url


class Maps:
    def __init__(self, transport=None, clock=time.monotonic, sleep=time.sleep):
        self.transport = transport or UrllibTransport(max_bytes=MAX_RESPONSE_BYTES, plain_http=_own_network)
        self.photon = _base('REHBER_NAV_PHOTON_URL', 'https://photon.komoot.io')
        self.nominatim = _base('REHBER_NAV_NOMINATIM_URL', 'https://nominatim.openstreetmap.org')
        self.valhalla = _base('REHBER_NAV_VALHALLA_URL', 'https://valhalla1.openstreetmap.de')
        self.osrm = _base('REHBER_NAV_OSRM_URL', 'https://routing.openstreetmap.de/routed-foot')
        self.user_agent = (os.environ.get('REHBER_GEOCODER_UA', '') or 'REHBER-sunucu/1.0').strip()
        self._clock = clock
        self._pace = {name: _Pace(clock=clock, sleep=sleep) for name in ('photon', 'nominatim', 'valhalla', 'osrm')}

    def deadline(self):
        return Deadline(clock=self._clock)

    def _ask(self, service, method, url, deadline, payload=None):
        """(status, JSON) of a service; ServiceDown when it cannot be reached in time. Never logs the address."""
        if not self._pace[service].take(min(deadline.left() - 1.0, TIMEOUT_S)) or deadline.left() < 0.5:
            LOG.warning('harita servisine sıra gelmedi (%s)', service)
            raise ServiceDown(service)
        try:
            status, data = self.transport.request(method, url, payload, headers={'User-Agent': self.user_agent},
                                                  timeout=min(TIMEOUT_S, deadline.left()))
        except TransportError:
            LOG.warning('harita servisine ulaşılamadı (%s)', service)
            raise ServiceDown(service) from None
        if status == 429 or status >= 500 or status in (401, 403, 404):
            LOG.warning('harita servisi cevap vermedi (%s, %d)', service, status)
            raise ServiceDown(service)
        return status, data

    # --- Places -------------------------------------------------------------------------------
    def find(self, goal, lat, lon, deadline):
        """[Place], the best first, for a Goal of walk_words; [] when the services know none. ServiceDown when none of
        them answered. A far place comes back too: the caller says that it is far."""
        return self._nearest(goal, lat, lon, deadline) if goal.kind == 'category' else self._named(goal, lat, lon, deadline)

    def _named(self, goal, lat, lon, deadline):
        found, answered = [], False
        for name in goal.names[:3]:
            query = urllib.parse.urlencode({'q': name, 'lat': f'{lat:.6f}', 'lon': f'{lon:.6f}', 'limit': SEARCH_LIMIT})
            try:
                _, data = self._ask('photon', 'GET', f'{self.photon}/api/?{query}', deadline)
            except ServiceDown:
                break
            answered = True
            found += rank(name, _photon(data), lat, lon, goal.nearest)
            found.sort(key=_order)
            if found and found[0].distance <= MAX_WALK_M:
                return found
        for name in goal.names[:1]:
            query = urllib.parse.urlencode({'q': name, 'format': 'jsonv2', 'limit': SEARCH_LIMIT, 'accept-language': 'tr',
                                            'addressdetails': 1, 'viewbox': _box(lat, lon)})
            try:
                _, data = self._ask('nominatim', 'GET', f'{self.nominatim}/search?{query}', deadline)
            except ServiceDown:
                break
            answered = True
            found += rank(name, _nominatim(data), lat, lon, goal.nearest)
        if not answered:
            raise ServiceDown('search')
        return sorted(found, key=_order)

    def _nearest(self, goal, lat, lon, deadline):
        """The nearest place of a kind. Photon's search ranks by name (a pharmacy 9 km away came first, 27 Dec 2026), its
        reverse lookup by distance."""
        def fit(places):
            for p in places:
                p.distance = walk_path.distance_m((lat, lon), (p.lat, p.lon))
            if goal.must:
                places = [p for p in places if any(must in tr_fold(p.name) for must in goal.must)]
            return sorted((p for p in places if p.distance <= MAX_WALK_M), key=lambda p: p.distance)
        answered = False
        query = urllib.parse.urlencode([('lat', f'{lat:.6f}'), ('lon', f'{lon:.6f}'), ('radius', MAX_WALK_M // 1000),
                                        ('limit', 30 if goal.must else 5)] + [('osm_tag', tag) for tag in goal.tags])
        try:
            _, data = self._ask('photon', 'GET', f'{self.photon}/reverse?{query}', deadline)
            answered = True
            places = fit(_photon(data))
            if places:
                return places
        except ServiceDown:
            pass
        for tag in goal.tags[:2]:
            query = urllib.parse.urlencode({'q': '[{}={}]'.format(*tag.split(':')), 'format': 'jsonv2', 'limit': 20,
                                            'accept-language': 'tr', 'addressdetails': 1, 'viewbox': _box(lat, lon), 'bounded': 1})
            try:
                _, data = self._ask('nominatim', 'GET', f'{self.nominatim}/search?{query}', deadline)
            except ServiceDown:
                break
            answered = True
            places = fit(_nominatim(data))
            if places:
                return places
        if not answered:
            raise ServiceDown('search')
        return []

    # --- The way ------------------------------------------------------------------------------
    def walk(self, start, end, deadline):
        """Way from start to end, both (lat, lon). NoWay, TooLong or ServiceDown."""
        refused = None
        for name, ask in (('valhalla', self._valhalla), ('osrm', self._osrm)):
            try:
                return ask(start, end, deadline)
            except NoWay as error:
                if error.ferry:
                    raise
                refused = error
            except ServiceDown:
                pass
            except (walk_path.PathError, KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError):
                LOG.warning('harita servisinin cevabı anlaşılamadı (%s)', name)
        if refused is not None:
            raise refused
        raise ServiceDown('route')

    def _valhalla(self, start, end, deadline):
        # Without the filter a position on Taksim Meydanı was put into the metro passage below it, with a lift on the way.
        spots = [{'lat': round(lat, 6), 'lon': round(lon, 6), 'search_filter': {'exclude_tunnel': True}} for lat, lon in (start, end)]
        payload = {'locations': spots, 'costing': 'pedestrian',
                   'costing_options': {'pedestrian': {'use_ferry': 0, 'step_penalty': 30, 'elevator_penalty': 120}},
                   'directions_options': {'language': 'tr-TR', 'units': 'kilometers'}}
        status, data = self._ask('valhalla', 'POST', f'{self.valhalla}/route', deadline, payload)
        if status != 200:
            raise NoWay()
        return parse_valhalla(data)

    def _osrm(self, start, end, deadline):
        spots = ';'.join(f'{lon:.6f},{lat:.6f}' for lat, lon in (start, end))
        status, data = self._ask('osrm', 'GET', f'{self.osrm}/route/v1/foot/{spots}?steps=true&geometries=polyline6&overview=full',
                                 deadline)
        if status != 200:
            raise NoWay()
        return parse_osrm(data)


def _box(lat, lon):
    up = MAX_WALK_M / walk_path.M_PER_DEG
    side = up / max(0.1, math.cos(math.radians(lat)))
    return f'{lon - side:.6f},{lat + up:.6f},{lon + side:.6f},{lat - up:.6f}'


def _checked(way, metres):
    if not 2 <= len(way.points) <= MAX_SHAPE_POINTS:
        raise walk_path.PathError('shape')
    if metres > MAX_WALK_M:
        raise TooLong(metres)
    return way


def parse_valhalla(data):
    trip = data['trip']
    if trip.get('status') != 0 or len(trip['legs']) != 1:
        raise walk_path.PathError('trip')
    steps = trip['legs'][0]['maneuvers']
    if trip['summary'].get('has_ferry') or any(m['type'] in _FERRY_TYPES or m.get('travel_mode', 'pedestrian') != 'pedestrian'
                                               for m in steps):
        raise NoWay(ferry=True)
    points = walk_path.decode_polyline(trip['legs'][0]['shape'])
    turns = [(int(m['begin_shape_index']), _TURN_TYPES[m['type']]) for m in steps if m['type'] in _TURN_TYPES]
    return _checked(Way(points, turns, int(trip['summary']['time']), stairs=sum(m['type'] == 40 for m in steps),
                        lifts=sum(m['type'] == 39 for m in steps)), float(trip['summary']['length']) * 1000.0)


def parse_osrm(data):
    if data.get('code') != 'Ok':
        raise NoWay()
    route = data['routes'][0]
    points = walk_path.decode_polyline(route['geometry'])
    turns, at = [], 0
    for step in (s for leg in route['legs'] for s in leg['steps']):
        if step.get('mode') == 'ferry':
            raise NoWay(ferry=True)
        kind, said = step['maneuver']['type'], str(step['maneuver'].get('modifier', ''))
        lon, lat = step['maneuver']['location']
        at = min(range(at, len(points)), key=lambda i: walk_path.distance_m(points[i], (lat, lon)))
        if kind not in ('depart', 'arrive') and said != 'straight':
            turns.append((at, 'left' if 'left' in said else 'right' if 'right' in said else None))
    return _checked(Way(points, turns, int(route['duration'])), float(route['distance']))


# --- Reading the search answers ---------------------------------------------------------------
def spoken(value, limit=60):
    """A name of the map as it may be spoken: one line, no control characters, no brackets."""
    text = re.sub(r'\([^)]*\)|[\x00-\x1f\x7f<>{}\[\]|\\]', ' ', str(value)) if isinstance(value, str) else ''
    return ' '.join(text.split())[:limit].strip(' .,;:')


def _fold_words(*values):
    return [w for v in values if isinstance(v, str) for w in re.sub('[^a-z0-9]+', ' ', tr_fold(v)).split()]


def _place(name, number, street, areas, state, lat, lon, tag):
    name, street, number = spoken(name), spoken(street), spoken(number, 10)
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon) and abs(lat) <= 85 and abs(lon) <= 180):
        return None
    address = f'{street} {number}'.strip()
    areas = [a for a in map(spoken, areas) if a]
    title = name or address or next(iter(areas), '')
    if not title:
        return None
    # "Taksim Meydanı, Beyoğlu": the district says more than the city the wearer is in
    area = next((a for a in areas if tr_fold(a) not in (tr_fold(state or ''), tr_fold(title))), '')
    return Place(title, area.split('/')[0].strip(), '' if tr_fold(street) == tr_fold(title) else street, lat, lon,
                 _fold_words(name, street, number, state, *areas), _fold_words(name, street, number), tag)


def _photon(data):
    out = []
    for item in (data.get('features') if isinstance(data, dict) else None) or []:
        try:
            p, (lon, lat) = item['properties'], item['geometry']['coordinates'][:2]
            state = p.get('state') if isinstance(p.get('state'), str) else ''
            place = _place(p.get('name'), p.get('housenumber'), p.get('street'),
                           [p.get('city'), p.get('county'), p.get('district'), p.get('locality')], state, lat, lon,
                           f"{p.get('osm_key')}:{p.get('osm_value')}")
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if place is not None:
            out.append(place)
    return out


def _nominatim(data):
    out = []
    for item in data if isinstance(data, list) else []:
        try:
            a = item.get('address') or {}
            state = a.get('province') or a.get('state') or a.get('city') or ''
            place = _place(item.get('name'), a.get('house_number'), a.get('road') or a.get('pedestrian') or a.get('square'),
                           [a.get('town'), a.get('city_district'), a.get('suburb'), a.get('neighbourhood'), a.get('city')],
                           state if isinstance(state, str) else '', item['lat'], item['lon'], f"{item.get('category')}:{item.get('type')}")
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if place is not None:
            out.append(place)
    return out


_STREETS = ('highway:', 'place:square')


# Words that say what a place is, not which one: "Kadıköy Çarşısı" is not any "... Çarşısı" that stands in Kadıköy.
_KINDS = GENERIC | frozenset('kale kalesi kule kulesi saray sarayi carsi carsisi sahil sahili hamam hamami karakol karakolu belediye '
                             'belediyesi universite universitesi kutuphane kutuphanesi postane postanesi kilise kilisesi'.split())


def _is_a(word, tag):
    """Is a place of this OSM tag what a generic word calls it: "metrosu", "caddesi", "hastanesi"?"""
    kind = CATEGORIES.get(word) or CATEGORIES.get(re.sub(r'(?:s[iu]|[iu])$', '', word)) or CATEGORIES.get(word[:-2] + 'k')
    if kind:
        return tag in kind['tags']
    return word.startswith(('cad', 'sok', 'sk', 'bulvar', 'meydan')) and tag.startswith(_STREETS) and tag != 'highway:bus_stop'


def _like(a, b):
    """The same word, with another ending ("meydan" / "meydani") or one letter misheard."""
    if a == b:
        return True
    short = min(len(a), len(b))
    if short >= 4 and abs(len(a) - len(b)) <= 3 and a[:short - 1] == b[:short - 1]:
        return True
    return short >= 5 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.84


def rank(name, places, lat, lon, nearest=False):
    """The places that really carry the name that was said, the best first; the rest is dropped, so that a wrong place is
    never announced as the right one. Photon is glad to answer with anything."""
    asked = _fold_words(name)
    out = []
    for place in places:
        place.distance = walk_path.distance_m((lat, lon), (place.lat, place.lon))
        hit = [w for w in asked if any(_like(w, p) for p in place.words)]
        special = [w for w in asked if w not in _KINDS]
        if any(not any(_like(w, p) for p in place.words) for w in special if w.isdigit()):
            continue
        whole = len(hit) == len(asked)
        # the word that says which one must be in the name or the street, not only in the district around it
        if not any(any(_like(w, p) for p in place.own) for w in (special or asked)):
            continue
        same = _fold_words(place.name)
        if whole and len(same) == len(asked) and all(any(_like(w, p) for p in same) for w in asked):
            grade = 0
        elif whole:
            grade = 1
        elif special and all(w in hit or w not in special and _is_a(w, place.tag) for w in asked):
            grade = 2                           # "Taksim Metrosu": the station that is only called "Taksim"
        else:
            continue
        place.grade = 0 if nearest and grade < 2 else grade
        out.append(place)
    return sorted(out, key=_order)


def _order(place):
    """The place of exactly that name first, also when it is too far to walk but in the same city: with "Kadıköy İskelesi" 6 km
    away, the pier "Kabataş - Kadıköy" round the corner is another place (live, 27 Dec 2026), and "too far" is the true answer."""
    near = place.distance <= MAX_WALK_M
    first = 0 if near and place.grade == 0 else 1 if place.grade == 0 and place.distance <= SAME_CITY_M else 2 if near else 3
    return first, place.grade, place.distance
