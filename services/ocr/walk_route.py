"""Dışarıda titreşimle yol tarifi, sunucu tarafı (docs/architecture/YOL_TARIFI.md §3).

"Beni Taksim Meydanı'na götür" sözünden hedefi hatırlar, bileklik konumunu yollayınca (POST /v1/nav/route) yeri ve yaya
yolunu ücretsiz haritalardan alır (walk_maps.py), yolu tek pakette verir (walk_path.py). Yolu bileklik kendisi izler.

Hedef ve son yol belirteç başına yalnız RAM'dedir, en çok 3 saat. Kaydedilen ev `REHBER_STATE_DB` varsa oraya da yazılır;
"ev adresimi sil", "unut" ve "hafızanı tamamen sil" siler. Konum, yer adı ve ev günlüğe yazılmaz. `REHBER_NAV=1` açar.

Hiçbir söz "şimdi geç" ya da "yol güvenli" demez: trafiği ne harita ne sunucu görür."""
import json
import logging
import re
import threading
import time

import local_vlm
import walk_maps
import walk_path
import walk_words
from walk_words import dative, metres

LOG = logging.getLogger('rehber.nav')
PATH = '/v1/nav/route'
CONTENT_TYPE = 'application/vnd.rehber.nav'
KEEP_S = 3 * 3600.0
WORST_ACCURACY_M = 200.0         # a wider guess than this is no place to start from
HOME_ACCURACY_M = 50.0
HOME_AGE_S = 120
FRESH_S = 30                     # "sıradaki dönüş ne": an older position is somewhere else by now
HERE_M = 12.0
END_GAP_M = 75.0
OFF = 'Yol tarifi bu sunucuda açık değil.'

_LOC_RE = re.compile(r'(-?\d{1,2}\.\d{1,8}),(-?\d{1,3}\.\d{1,8}),(\d{1,6}(?:\.\d{1,3})?)')
_SIDE = {walk_path.LEFT: 'sola', walk_path.RIGHT: 'sağa', walk_path.BACK: 'geri dön'}


def _form(polite, sen, siz):
    return siz if polite else sen


class _Trip:
    """Where one wristband goes. `place` once the map knew it, `route` the way that was sent last."""

    def __init__(self, goal, at):
        self.goal, self.at = goal, at
        self.place = self.route = None

    def name(self):
        if self.goal.kind == 'home':
            return 'Ev'
        return self.place.name if self.place is not None else self.goal.label


class Homes:
    """The saved home of each wristband: a point on the map, kept until its owner deletes it."""

    def __init__(self, state=None):
        self.state, self._lock = state, threading.Lock()
        self._homes = dict(state.load_homes()) if state is not None else {}

    def get(self, key):
        with self._lock:
            return self._homes.get(key)

    def save(self, key, lat, lon):
        with self._lock:
            self._homes[key] = (lat, lon)
            if self.state is not None:
                self.state.save_home(key, lat, lon)

    def drop(self, key):
        with self._lock:
            had = self._homes.pop(key, None) is not None
            if self.state is not None:
                had = self.state.delete_home(key) or had
            return had


class Result:
    """The answer to one route request."""

    def __init__(self, status, speech, name='', packet=b'', route=(), distance=0, seconds=0):
        self.status, self.speech, self.name, self.packet = status, speech, name, packet
        self.route, self.distance, self.seconds = route, distance, seconds


class Guide:
    """What the server knows about everyone's way. `on` False: the words are answered with OFF, a saved home can still be
    deleted."""

    def __init__(self, maps=None, state=None, on=True, clock=time.monotonic, extract=None):
        self.on, self.homes = on, Homes(state)
        self.maps = maps if maps is not None else (walk_maps.Maps() if on else None)
        self._clock, self._lock, self._trips = clock, threading.Lock(), {}
        self._extract = extract          # (text) -> the place name in it, from the local model; None: asked when needed
        self._slots = threading.BoundedSemaphore(2)

    # --- Memory ---------------------------------------------------------------------------------
    def trip(self, key):
        now = self._clock()
        with self._lock:
            for old in [k for k, t in self._trips.items() if now - t.at >= KEEP_S]:
                del self._trips[old]
            return self._trips.get(key)

    def _set(self, key, goal):
        trip = _Trip(goal, self._clock())
        self.trip(key)                   # drops what is too old
        with self._lock:
            self._trips[key] = trip
        return trip

    def forget(self, key):
        """"Unut": the way, where it went and the home. True when a home was saved."""
        with self._lock:
            self._trips.pop(key, None)
        return self.homes.drop(key)

    # --- What the user says (§3.1) ----------------------------------------------------------------
    def answer(self, kind, goal, text, ctx, model_allowed=False):
        """(speech, actions) for a sentence that walk_words.understand() placed here."""
        polite, able = ctx.profile == 'yasli', 'nav' in ctx.state
        if kind in ('stop', 'arrived', 'home_drop'):      # also when it was switched off meanwhile
            return getattr(self, '_' + kind)(ctx, polite)
        if not self.on:
            return OFF, []
        if kind in ('turn', 'left', 'home_save', 'home_ask'):
            return getattr(self, '_' + kind)(ctx, polite)
        if kind == 'ride':
            return _form(polite, "Yalnız yürüyüş yolu çiziyorum; otobüs ve metroyu bilmiyorum. Yürümek için 'Beni Taksim Meydanı'na "
                                 "götür' gibi söyle.",
                         "Yalnız yürüyüş yolu çiziyorum; otobüs ve metroyu bilmiyorum. Yürümek için 'Beni Taksim Meydanı'na "
                         "götür' gibi söyleyin."), []
        if not able:
            return 'Bu bileklik yol tarifini bilmiyor; önce yazılımı güncellenmeli.', []
        if kind == 'person':
            return _form(polite, 'Kişilerin adresini bilmiyorum. Yerin adını ya da sokağını söyle.',
                         'Kişilerin adresini bilmiyorum. Yerin adını ya da sokağını söyleyin.'), []
        if kind == 'about':
            return _form(polite, "Dışarıda 'Beni eczaneye götür' ya da 'Beni Taksim Meydanı'na götür' de. Dönüşe yaklaşınca o yandan "
                                 "titrerim. Karşıya geçişi söylemem; 'Yolu bitir' durdurur.",
                         "Dışarıda 'Beni eczaneye götür' ya da 'Beni Taksim Meydanı'na götür' deyin. Dönüşe yaklaşınca o yandan "
                         "titrerim. Karşıya geçişi söylemem; 'Yolu bitir' durdurur."), []
        if kind == 'resume':
            trip = self.trip(ctx.key)
            if trip is None:
                return _form(polite, "Son gidilecek yeri bilmiyorum. 'Beni eczaneye götür' gibi söyle.",
                             "Son gidilecek yeri bilmiyorum. 'Beni eczaneye götür' gibi söyleyin."), []
            trip.at = self._clock()      # asked for again by its owner
            return f'{trip.name()} için yeniden yol arıyorum.', [('nav', 'start')]
        if kind == 'unclear':
            goal = self._from_model(text) if model_allowed else None
        if goal is None:
            return _form(polite, "Nereye gitmek istiyorsun? 'Beni eczaneye götür' ya da 'Beni Taksim Meydanı'na götür' gibi söyle.",
                         "Nereye gitmek istiyorsunuz? 'Beni eczaneye götür' ya da 'Beni Taksim Meydanı'na götür' gibi "
                         "söyleyin."), []
        if goal.kind == 'home':
            home = self.homes.get(ctx.key)
            if home is None:
                return _form(polite, "Evinin yerini bilmiyorum. Evinin önündeyken 'Burayı ev olarak kaydet' de.",
                             "Evinizin yerini bilmiyorum. Evinizin önündeyken 'Burayı ev olarak kaydet' deyin."), []
            self._set(ctx.key, goal).place = walk_maps.Place('Ev', '', '', home[0], home[1], [], [])
            return 'Ev için yol arıyorum.', [('nav', 'start')]
        self._set(ctx.key, goal)
        if goal.kind == 'category':
            note = 'Nöbetçi olanı bilmiyorum. ' if goal.on_duty else ''
            return f'{note}En yakın {goal.label} için yol arıyorum.', [('nav', 'start')]
        return f'{goal.label} için yol arıyorum.', [('nav', 'start')]

    def _from_model(self, text):
        """The place in a sentence the patterns could not take apart: the local model picks the name, nothing else, and only
        words that were said count."""
        try:
            if self._extract is not None:
                name = self._extract(text)
            else:
                raw = local_vlm.json_caller(timeout_s=10.0, num_predict=60)(walk_words.EXTRACT_PROMPT.format(text[:300]),
                                                                              schema=walk_words.EXTRACT_SCHEMA)
                name = json.loads(raw).get('yer')
        except Exception as error:  # noqa: BLE001 - without the model the user is asked
            LOG.warning('yer adı modelden alınamadı (%s)', type(error).__name__)
            return None
        return walk_words.said_place(name, text) if isinstance(name, str) else None

    def _stop(self, ctx, polite):
        trip = self.trip(ctx.key)
        if trip is not None:
            trip.route = None            # the place stays: "yola devam et"
        actions = [('nav', 'stop')] if 'nav' in ctx.state else []
        if not ctx.state.get('nav'):
            return 'Şu an yol göstermiyorum.', actions
        return _form(polite, "Yol tarifi bitti. 'Yola devam et' dersen yeniden başlarım.",
                     "Yol tarifi bitti. 'Yola devam et' derseniz yeniden başlarım."), actions

    def _arrived(self, ctx, polite):
        trip = self.trip(ctx.key)
        if trip is None or trip.place is None:
            return 'Şu an yol göstermiyorum.', []
        trip.route = None
        if trip.goal.kind == 'home':
            return _form(polite, 'Eve geldin. Kapı yakınında olmalı.', 'Eve geldiniz. Kapı yakınınızda olmalı.'), []
        to = dative(trip.name())
        came = _form(polite, 'geldin', 'geldiniz')
        return (f'{to} {came}.' if to else f'{came.capitalize()}: {trip.name()}.') + \
            _form(polite, ' Kapı yakınında olmalı.', ' Kapı yakınınızda olmalı.'), []

    def at_the_end(self, ctx):
        """Is the wearer, as far as their position says, where the way ends?"""
        trip, loc = self.trip(ctx.key), ctx.state.get('loc')
        return bool(trip and trip.place and loc and
                    walk_path.distance_m((loc['lat'], loc['lon']), (trip.place.lat, trip.place.lon)) <= 100.0)

    def _ahead(self, ctx, polite):
        """(what lies ahead, None) or (None, why it cannot be said)."""
        trip = self.trip(ctx.key)
        if not ctx.state.get('nav'):
            return None, 'Şu an yol göstermiyorum.'
        if trip is None or trip.route is None:
            return None, 'Yolu henüz bulamadım.'
        loc = ctx.state.get('loc')
        if not loc or (ctx.state.get('lage') or 0) > FRESH_S or (loc.get('acc_m') or 0) > 60:
            return None, _form(polite, 'Konumunu şu an iyi bilmiyorum.', 'Konumunuzu şu an iyi bilmiyorum.')
        place = walk_path.ahead(trip.route, loc['lat'], loc['lon'])
        if place['off'] > 40.0 + (loc.get('acc_m') or 0) / 2:
            return None, _form(polite, 'Yolun dışında görünüyorsun.', 'Yolun dışında görünüyorsunuz.')
        return place, None

    def _turn(self, ctx, polite):
        place, why = self._ahead(ctx, polite)
        if place is None:
            return why, []
        if place['turn'] == walk_path.ARRIVE:
            return f"Başka dönüş yok. {metres(place['left']).capitalize()} sonra " + _form(polite, 'varıyorsun.', 'varıyorsunuz.'), []
        return f"{metres(place['turn_m']).capitalize()} sonra {_SIDE[place['turn']]}.", []

    def _left(self, ctx, polite):
        place, why = self._ahead(ctx, polite)
        if place is None:
            return why, []
        speech = f"{metres(place['left']).capitalize()} kaldı."
        if place['turn'] != walk_path.ARRIVE:
            speech += f" {metres(place['turn_m']).capitalize()} sonra {_SIDE[place['turn']]}."
        return speech, []

    # --- Home -------------------------------------------------------------------------------------
    def _home_save(self, ctx, polite):
        loc = ctx.state.get('loc')
        accuracy = (loc or {}).get('acc_m')
        if not loc or (ctx.state.get('lage') or 0) > HOME_AGE_S:
            if not loc and ctx.state.get('receiver'):   # it sleeps until it is asked; "Neredeyim?" wakes it
                return _form(polite, "Konumunu arıyorum. Açık havada dur; bulunca yeniden 'Burayı ev olarak kaydet' de.",
                             "Konumunuzu arıyorum. Açık havada durun; bulunca yeniden 'Burayı ev olarak kaydet' deyin."), \
                    [('locate', None)]
            return _form(polite, 'Konumunu şu an bilmiyorum, kaydetmedim. Açık havada yeniden dene.',
                         'Konumunuzu şu an bilmiyorum, kaydetmedim. Açık havada yeniden deneyin.'), []
        if accuracy and accuracy > HOME_ACCURACY_M:
            return _form(polite, 'Konum çok belirsiz, kaydetmedim. Açık havada biraz bekleyip yeniden dene.',
                         'Konum çok belirsiz, kaydetmedim. Açık havada biraz bekleyip yeniden deneyin.'), []
        self.homes.save(ctx.key, loc['lat'], loc['lon'])
        return _form(polite, "Burayı ev olarak kaydettim. 'Eve götür' dersen yol ararım; 'Ev adresimi sil' siler.",
                     "Burayı ev olarak kaydettim. 'Eve götür' derseniz yol ararım; 'Ev adresimi sil' siler."), []

    def _home_drop(self, ctx, polite):
        trip = self.trip(ctx.key)
        if trip is not None and trip.goal.kind == 'home':
            with self._lock:
                self._trips.pop(ctx.key, None)
        return ('Kayıtlı evi sildim.' if self.homes.drop(ctx.key) else 'Kayıtlı ev yok.'), []

    def _home_ask(self, ctx, polite):
        if self.homes.get(ctx.key):
            return _form(polite, "Evin kayıtlı. 'Ev adresimi sil' dersen silerim.", "Eviniz kayıtlı. 'Ev adresimi sil' derseniz silerim."), []
        return _form(polite, "Kayıtlı ev yok. Evinin önündeyken 'Burayı ev olarak kaydet' de.",
                     "Kayıtlı ev yok. Evinizin önündeyken 'Burayı ev olarak kaydet' deyin."), []

    # --- The route (§3.2) ---------------------------------------------------------------------------
    def route(self, key, lat, lon, accuracy, again=False, polite=False):
        """Result; never raises for a map service that is down."""
        trip = self.trip(key)
        if trip is None:
            return Result('no_dest', _form(polite, "Nereye gideceğini bilmiyorum. 'Beni eczaneye götür' gibi söyle.",
                                           "Nereye gideceğinizi bilmiyorum. 'Beni eczaneye götür' gibi söyleyin."))
        if accuracy > WORST_ACCURACY_M or (lat == 0 and lon == 0):
            return Result('no_location', _form(polite, 'Konumun çok belirsiz. Açık havada biraz bekleyip yeniden dene.',
                                               'Konumunuz çok belirsiz. Açık havada biraz bekleyip yeniden deneyin.'))
        down = Result('unavailable', _form(polite, 'Harita servisi şu an cevap vermiyor. Birazdan yeniden dene.',
                                           'Harita servisi şu an cevap vermiyor. Birazdan yeniden deneyin.'))
        if not self._slots.acquire(timeout=5.0):
            return down
        try:
            return self._route(trip, lat, lon, again, polite)
        except walk_maps.ServiceDown:
            return down
        except Exception as error:  # noqa: BLE001 - its text could hold a place or a position
            LOG.error('yol çizilemedi (%s)', type(error).__name__)
            return Result('unavailable', _form(polite, 'Yolu şu an çizemedim. Birazdan yeniden dene.',
                                               'Yolu şu an çizemedim. Birazdan yeniden deneyin.'))
        finally:
            self._slots.release()

    def _route(self, trip, lat, lon, again, polite):
        deadline, here, goal = self.maps.deadline(), (lat, lon), trip.goal
        place = trip.place
        if place is None:
            found = self.maps.find(goal, lat, lon, deadline)
            if not found:
                return Result('not_found', f'Yakında {goal.label} bulamadım.' if goal.kind == 'category' else
                              _form(polite, 'Bu adda bir yer bulamadım. Semtini ya da sokağını da söyle.',
                                    'Bu adda bir yer bulamadım. Semtini ya da sokağını da söyleyin.'))
            place = found[0]
        name = 'Ev' if goal.kind == 'home' else place.name
        far = walk_path.distance_m(here, (place.lat, place.lon))
        limit = f'En çok {walk_maps.MAX_WALK_M // 1000} kilometrelik yürüyüş yolu çiziyorum.'
        if far > walk_maps.MAX_WALK_M:
            return Result('too_far', f'{_title(name, place)} {metres(far)} uzakta. {limit}', name)
        trip.place = place
        if far < HERE_M:
            return Result('no_route', f'{name} hemen yanında.' if not polite else f'{name} hemen yanınızda.', name)
        try:
            way = self.maps.walk(here, (place.lat, place.lon), deadline)
        except walk_maps.TooLong as error:
            return Result('too_far', f'{_title(name, place)} için yol {metres(error.metres)}. {limit}', name)
        except walk_maps.NoWay as error:
            return Result('no_route', f'{_title(name, place)}: yol vapur istiyor, yürüyerek gidilemiyor.' if error.ferry else
                          f'{_title(name, place)} için yürüyüş yolu bulamadım.', name)
        try:
            route, total = walk_path.build(way.points, way.turns)
            packet = walk_path.pack(route, total)
        except walk_path.PathError:
            return Result('no_route', f'{_title(name, place)} için yürüyüş yolu bulamadım.', name)
        if total > walk_maps.MAX_WALK_M:
            return Result('too_far', f'{_title(name, place)} için yol {metres(total)}. {limit}', name)
        trip.route = route
        speech = 'Yeni yol buldum.' if again else self._summary(goal, name, place, way, route, total, polite)
        return Result('ok', speech, name, packet, route, total, way.seconds)

    @staticmethod
    def _summary(goal, name, place, way, route, total, polite):
        """What is said when the way begins: which place it is, how far, what is on it. It asks the wearer to walk along the
        pavement, because only walking shows which way they face; it never asks them to cross."""
        if goal.kind == 'category':
            kind = goal.label
            named = walk_words.tr_fold(name) not in (walk_words.tr_fold(kind), '')
            speech = f'En yakın {kind}' + (f': {name}' if named else '') + (f', {place.street}' if place.street else '') + '.'
        else:
            speech = _title(name, place) + '.'
        speech += f' {metres(total).capitalize()}.'
        if way.stairs:
            speech += ' Yolda merdiven var.' if way.stairs == 1 else f' Yolda {way.stairs} merdiven var.'
        if way.lifts:
            speech += ' Yolda asansör var.'
        gap = walk_path.distance_m(route[-1][:2], (place.lat, place.lon))
        if gap > END_GAP_M:
            speech += f' Yol, oraya {metres(gap)} kala bitiyor.'
        if goal.kind == 'category' and goal.label in walk_words.CLOSES:
            speech += ' Açık mı, bilmiyorum.'
        return speech + _form(
            polite, ' Kaldırım boyunca yürümeye başla; yönünü yürüyünce anlarım. Yanlış yerse dur tuşuna bas. '
                    'Karşıya geçerken bana güvenme.',
            ' Kaldırım boyunca yürümeye başlayın; yönünüzü yürüyünce anlarım. Yanlış yerse dur tuşuna basın. '
            'Karşıya geçerken bana güvenmeyin.')


def _title(name, place):
    return f'{name}, {place.area}' if place.area else name


# --- The endpoint ---------------------------------------------------------------------------------
def install(application, maps=None, on=None, **more):
    """app.App learns POST /v1/nav/route and the agent the words of §3.1; the reading code of app.py is not touched."""
    on = local_vlm.env_flag('REHBER_NAV', False) if on is None else on
    agent = application.agent
    agent.walk = guide = Guide(maps, state=getattr(getattr(agent, 'reminders', None), 'state', None), on=on, **more)
    plain = application._dispatch

    def dispatch(env, start_response):
        if env.get('PATH_INFO') != PATH:
            return plain(env, start_response)

        def respond(status, body=b'', kind='application/json; charset=utf-8', extra=()):
            start_response(status, [('Content-Type', kind), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                                    ('X-Content-Type-Options', 'nosniff'), *extra])
            return [body]

        def error(status, reason, extra=()):
            return respond(status, json.dumps({'error': reason}).encode(), extra=extra)
        if env.get('REQUEST_METHOD') != 'POST':
            return error('404 Not Found', 'endpoint')
        key = application._authorize(env.get('HTTP_AUTHORIZATION', '').encode('utf-8'))
        if key is None:
            return error('401 Unauthorized', 'authorization')
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        if not re.fullmatch('[a-f0-9]{32}', request_id):
            return error('400 Bad Request', 'request_id')
        echo = [('X-Request-Id', request_id)]
        if not guide.on:
            return error('503 Service Unavailable', 'nav_disabled', echo)
        loc = _LOC_RE.fullmatch(env.get('HTTP_X_NAV_LOC', '').strip())
        if not loc or abs(float(loc[1])) > 85 or abs(float(loc[2])) > 180:
            return error('400 Bad Request', 'nav_loc', echo)
        mode = env.get('HTTP_X_NAV_MODE', 'new').strip()
        if mode not in ('new', 'again'):
            return error('400 Bad Request', 'nav_mode', echo)
        application._request.key = key
        profile, rate = application._voice_params(env)
        got = guide.route(key, float(loc[1]), float(loc[2]), float(loc[3]), mode == 'again', profile == 'yasli')
        if 'application/json' in env.get('HTTP_ACCEPT', ''):
            return respond('200 OK', json.dumps(
                {'status': got.status, 'speech': got.speech, 'name': got.name, 'distance_m': got.distance, 'duration_s': got.seconds,
                 'points': [[round(lat, 7), round(lon, 7), kind] for lat, lon, kind in got.route]}, ensure_ascii=False).encode(),
                extra=echo + [('X-Nav-Status', got.status)])
        try:
            audio = application._speak(got.speech, rate)
        except Exception as failed:  # noqa: BLE001 - the route is worth more than its words
            LOG.error('yolun sözü seslendirilemedi (%s)', type(failed).__name__)
            audio = b''
        extra = echo + [('X-Nav-Status', got.status), ('X-Nav-Route', str(len(got.packet)))]
        if audio:
            extra.append(('X-Audio-Format', 'mp3_16000_mono'))
        return respond('200 OK', got.packet + audio, CONTENT_TYPE, extra)
    application._dispatch = dispatch
    return application
