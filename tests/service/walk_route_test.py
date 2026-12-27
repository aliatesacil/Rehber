#!/usr/bin/env python3
"""Titreşimle yol tarifinin sunucu tarafı (docs/architecture/YOL_TARIFI.md §3): cümleler, yolun biçimi, paket, harita
servislerinin arızaları, mahremiyet. Ağ yok: harita cevapları sahte ya da kayıtlı.

Kayıtlı yol: Taksim Meydanı'ndan Galatasaray'a, Valhalla'nın 27 Aralık 2026'daki gerçek cevabı (herkese açık iki yer;
veri © OpenStreetMap katkıda bulunanlar, ODbL). Bilekliğin sınaması (tests/poc/walk_guide_test.cpp) ondan yapılan paketi
okur; paketi yeniden yazmak: python tests/service/walk_route_test.py --yaz"""
import ast
import hashlib
import io
import json
import logging
import math
import os
import random
import re
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'services/ocr'), str(ROOT / 'tests/service')]

import agent as agent_module  # noqa: E402
import agent_test  # noqa: E402
import manage  # noqa: E402
import walk_maps  # noqa: E402
import walk_path  # noqa: E402
import walk_route  # noqa: E402
import walk_words  # noqa: E402
from agent import match_intent, parse_device_state  # noqa: E402
from agent_test import make_agent, make_ctx  # noqa: E402
from sos import TransportError, UrllibTransport  # noqa: E402
from state_store import StateStore  # noqa: E402
from walk_path import ARRIVE, BACK, LEFT, RIGHT, SHAPE  # noqa: E402

RECORDED = ROOT / 'tests/service/fixtures/valhalla_taksim_galatasaray.json'
PACKET, POINTS = ROOT / 'tests/poc/fixtures/rota_ornek.rbn', ROOT / 'tests/poc/fixtures/rota_ornek.json'
TAKSIM = (41.036944, 28.985833)
IDLE, WALKING = parse_device_state('bat=3900;nav=0'), parse_device_state('bat=3900;nav=1')
RID, TOKEN = 'ab' * 16, hashlib.sha256(b'yol tarifi denemesi').hexdigest()


def tearDownModule():
    agent_test.ollama_fakes.assert_no_real_model_reached()


def recorded():
    return json.loads(RECORDED.read_text(encoding='utf-8'))


def golden():
    """(packet, the JSON beside it) of the recorded route."""
    way = walk_maps.parse_valhalla(recorded())
    route, metres = walk_path.build(way.points, way.turns)
    packet = walk_path.pack(route, metres)
    rows = [[round(lat * 1e7), round(lon * 1e7), kind] for lat, lon, kind in route]
    return packet, {
        'aciklama': 'rota_ornek.rbn paketinin içeriği: Taksim Meydanı - Galatasaray, Valhalla, 27 Aralık 2026. '
                    'Veri © OpenStreetMap katkıda bulunanlar (ODbL).',
        'uzunluk_m': metres, 'nokta': len(route), 'bayt': len(packet),
        'donus': {'sol': sum(r[2] == LEFT for r in rows), 'sag': sum(r[2] == RIGHT for r in rows),
                  'geri': sum(r[2] == BACK for r in rows)},
        'noktalar_enlemE7_boylamE7_tur': rows}


def encode(points):
    """[(lat, lon)] -> polyline, precision 6."""
    out, last = [], (0, 0)
    for point in points:
        now = tuple(round(v * 1e6) for v in point)
        for delta in (now[0] - last[0], now[1] - last[1]):
            value = ~(delta << 1) if delta < 0 else delta << 1
            while value >= 0x20:
                out.append(chr((0x20 | value & 0x1f) + 63))
                value >>= 5
            out.append(chr(value + 63))
        last = now
    return ''.join(out)


def around(xy, start=TAKSIM):
    """Metres east / north of `start` -> (lat, lon)."""
    cos = math.cos(math.radians(start[0]))
    return [(start[0] + y / walk_path.M_PER_DEG, start[1] + x / walk_path.M_PER_DEG / cos) for x, y in xy]


def kinds(xy, turns=()):
    route, metres = walk_path.build(around(xy), turns)
    walk_path.unpack(walk_path.pack(route, metres))
    return [p[2] for p in route]


def valhalla(xy, types=(), stairs=0, ferry=False):
    """An answer of the routing service: `types` [(maneuver type, index)]."""
    points = around(xy)
    length = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
    steps = [{'type': 1, 'begin_shape_index': 0}] + [{'type': t, 'begin_shape_index': i} for t, i in types] + \
        [{'type': 40, 'begin_shape_index': 1}] * stairs + ([{'type': 28, 'begin_shape_index': 1}] if ferry else [])
    return {'trip': {'status': 0, 'summary': {'length': length / 1000, 'time': length / 1.3, 'has_ferry': ferry},
                     'legs': [{'shape': encode(points), 'maneuvers': steps + [{'type': 4, 'begin_shape_index': len(points) - 1}]}]}}


def osrm(xy, turns=(), mode='walking'):
    points = around(xy)
    step = [{'mode': mode, 'maneuver': {'type': 'depart', 'location': points[0][::-1]}}]
    step += [{'mode': mode, 'maneuver': {'type': 'turn', 'modifier': side, 'location': points[i][::-1]}} for i, side in turns]
    step += [{'mode': mode, 'maneuver': {'type': 'arrive', 'location': points[-1][::-1]}}]
    length = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
    return {'code': 'Ok', 'routes': [{'geometry': encode(points), 'distance': length, 'duration': length / 1.3, 'legs': [{'steps': step}]}]}


def photon(*places):
    """places: (name, metres east, metres north, key, value, other properties)."""
    out = []
    for name, x, y, key, value, more in places:
        lat, lon = around([(x, y)])[0]
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]}, 'properties': {
            'osm_key': key, 'osm_value': value, 'name': name, 'state': 'İstanbul', 'country': 'Türkiye', **more}})
    return {'type': 'FeatureCollection', 'features': out}


SQUARE = ('Taksim Meydanı', -100, 200, 'place', 'square', {'city': 'Beyoğlu', 'district': 'Gümüşsuyu'})
CORNER = [(0, 0), (0, 200), (-100, 200)]


class FakeMaps:
    """The transport of walk_maps.Maps: canned answers by service, every request kept."""

    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def service(self, url):
        host = urllib.parse.urlsplit(url).hostname
        return {'photon.komoot.io': 'photon', 'nominatim.openstreetmap.org': 'nominatim', 'valhalla1.openstreetmap.de': 'valhalla',
                'routing.openstreetmap.de': 'osrm'}.get(host, host)

    def request(self, method, url, payload=None, headers=None, timeout=6.0):
        name = self.service(url)
        self.calls.append({'service': name, 'method': method, 'url': url, 'payload': payload, 'headers': dict(headers or {}),
                           'timeout': timeout})
        answer = self.answers.get(name, TransportError('network'))
        if callable(answer):
            answer = answer(url, payload)
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, tuple) else (200, answer)

    def asked(self):
        return [c['service'] for c in self.calls]


class Clock:
    """A clock that sleeping moves."""

    def __init__(self):
        self.now, self.slept = 1000.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def guide_with(clock=None, state=None, **answers):
    clock = clock or Clock()
    fake = FakeMaps(**answers)
    return walk_route.Guide(walk_maps.Maps(fake, clock=clock, sleep=clock.sleep), state=state, clock=clock,
                            extract=lambda text: ''), fake, clock


def goal(text):
    kind, found = walk_words.understand(text)
    assert kind == 'go', (text, kind)
    return found


# --- §3.1 the sentences -------------------------------------------------------------------------------------
GO = (   # said -> the name that is looked for; the category's word; 'Ev'
    ("Beni Taksim Meydanı'na götür.", 'Taksim Meydanı'),
    ('beni taksim meydanına götür', 'Taksim Meydanı'),
    ('Beni Taksim Meydanı na götür', 'Taksim Meydanı'),
    ('taksim meydanına nasıl giderim', 'Taksim Meydanı'),
    ('Rehber, beni Taksim\'e götür, lütfen.', 'Taksim'),
    ('beni götür taksime', 'Taksim'),
    ('nasıl giderim taksime', 'Taksim'),
    ("Kadıköy'e yol tarifi", 'Kadıköy'),
    ('beni kadıköye götür', 'Kadıköy'),
    ('aksaraya nasıl giderim', 'Aksaray'),
    ('galatasaray lisesine yol tarifi ver', 'Galatasaray Lisesi'),
    ('beni istiklal caddesine götürebilir misin', 'İstiklal Caddesi'),
    ('beni istiklal caddesi 159 numaraya götür', 'İstiklal Caddesi 159'),
    ('beni moda sahiline götür', 'Moda Sahili'),
    ("galata kulesinin yolunu göster", 'Galata Kulesi'),
    ('taksim meydanı için yol tarifi', 'Taksim Meydanı'),
    ('üsküdara nasıl gidebilirim', 'Üsküdar'),
    ('aydına götür', 'Aydın'),
    ('en yakın migrosa götür', 'Migros'),
    ("Beşiktaş'a gidelim", 'Beşiktaş'),
    ('kadıköy iskelesine gitmek istiyorum', 'Kadıköy İskelesi'),
    ('en kısa yoldan taksime götür', 'Taksim'),
    ('en yakın eczaneye götür', 'eczane'),
    ('eczaneye nasıl giderim', 'eczane'),
    ('nöbetçi eczaneye götür', 'eczane'),
    ('en yakın durağa götür', 'durak'),
    ('otobüs durağına nasıl giderim', 'durak'),
    ('metroya götür', 'metro'),
    ('markete gitmek istiyorum', 'market'),
    ('beni hastaneye götürür müsün', 'hastane'),
    ("en yakın ATM'ye götür", 'bankamatik'),
    ('beni en yakın bankamatiğe götür', 'bankamatik'),
    ('camiye götür', 'cami'),
    ('parka götür', 'park'),
    ("ptt'ye nasıl gidilir", 'postane'),
    ('tuvalete götür', 'tuvalet'),
    ('polis karakoluna götür', 'karakol'),
    ('okula nasıl giderim', 'okul'),
    ('eve götür', 'Ev'), ('Beni eve götür.', 'Ev'), ('evime nasıl giderim', 'Ev'),
)
OTHER = (
    ('stop', ('yolu bitir', 'Yönlendirmeyi kapat.', 'yol tarifini durdur', 'navigasyonu kapat')),
    ('resume', ('yola devam et', 'yol tarifine devam et')),
    ('turn', ('sıradaki dönüş ne', 'sonraki dönüş nerede')),
    ('left', ('yolum ne kadar kaldı', 'kaç metre yol kaldı')),
    ('arrived', ('Vardım', 'vardım.')),
    ('home_save', ('Burayı ev olarak kaydet', 'burayı evim olarak kaydet', 'bu konumu ev olarak kaydet')),
    ('home_drop', ('Ev adresimi sil', 'evimi unut')),
    ('where', ('beni bir yere götür', 'yol tarifi ver', 'beni götür', 'sokağa götür')),
    ('person', ('annemin evine götür', "Ayşe'nin evine götür")),
    ('ride', ('otobüsle taksime nasıl giderim',)),
    ('unclear', ('şu köşedeki migros var ya oraya beni götürür müsün', 'beni taksime götür sonra da kadıköye')),
    ('about', ('yol tarifi nasıl çalışır',)),
)
NOT_A_ROUTE = (
    "Taksim'e gittim mi dün?", 'Bu ilaç mideye gider mi?', 'Beni eve götürme', 'beni taksime götürdü', 'yarın beni doktora götür',
    'çocuğu okula götürdüm', 'bunu mutfağa götür', 'bu otobüs taksime gider mi', 'istanbuldan ankaraya nasıl gidilir',
    'başarıya nasıl ulaşılır', 'konsere gitmek istiyorum', 'eve gittim', 'cennete nasıl gidilir', 'yolu kapattılar',
    'yola devam edebilir miyim', 'yol açık mı', 'yolda ne var', 'Beni eve götür dedi', 'Bu kapı nereye gider', 'evde süt var mı',
    'ne kadar kaldı', 'sağa mı sola mı', 'taksi çağır', 'kek tarifi ver', 'ev adresim ne', 'adresim ne', 'neredeyim',
    'Karşıya geçebilir miyim?', 'yola çıkıyorum', 'geri al', 'dur', 'bitir', 'imdat', 'beni kurtar')


class SentenceTest(unittest.TestCase):
    def test_places(self):
        self.assertGreaterEqual(len(GO) + len(NOT_A_ROUTE), 40)
        for text, name in GO:
            with self.subTest(text=text):
                intent, params = match_intent(text, IDLE)
                self.assertEqual((intent, params['kind']), ('nav', 'go'))
                self.assertEqual(params['goal'].label, name)

    def test_the_other_sentences(self):
        for kind, texts in OTHER:
            for text in texts:
                with self.subTest(text=text):
                    intent, params = match_intent(text, IDLE)
                    self.assertEqual((intent, params['kind']), ('nav', kind))

    def test_what_does_not_start_a_route(self):
        for text in NOT_A_ROUTE:
            with self.subTest(text=text):
                self.assertNotEqual((match_intent(text, IDLE) or ('',))[0], 'nav')

    def test_short_questions_only_count_while_walking(self):
        for text, kind in (('ne kadar kaldı', 'left'), ('kaç metre kaldı', 'left'), ('ne tarafa döneceğim', 'turn'), ('sağa mı sola mı', 'turn')):
            self.assertEqual(match_intent(text, WALKING), ('nav', {'kind': kind, 'goal': None}), text)
            self.assertNotEqual((match_intent(text, IDLE) or ('',))[0], 'nav', text)

    def test_help_and_crossing_come_first(self):
        self.assertEqual(match_intent('imdat beni hastaneye götür', IDLE)[0], 'sos')
        self.assertEqual(match_intent('beni karşıya götür', IDLE), ('crossing', {}))
        self.assertEqual(match_intent('Yarım saat sonra eve gitmemi hatırlat', IDLE)[0], 'remind')

    def test_the_older_commands_keep_their_words(self):
        for text, intent in (('neredeyim', 'location'), ('durdur', 'stop'), ('etrafımı tarif et', 'describe'), ('sesi kapat', 'volume')):
            self.assertEqual((match_intent(text, IDLE) or ('',))[0], intent, text)

    def test_a_watch_that_knows_no_routes_is_never_told_to_arrive(self):
        self.assertNotEqual((match_intent('Vardım', {}) or ('',))[0], 'nav')

    def test_second_guess_only_where_the_ending_is_unclear(self):
        self.assertEqual(goal('taksim meydanına götür').names, ('Taksim Meydanı',))   # one request, not two
        self.assertEqual(goal('hataya götür').names, ('Hatay', 'Hata'))

    def test_the_model_can_only_pick_words_that_were_said(self):
        text = 'şu köşedeki migros var ya oraya beni götürür müsün'
        self.assertEqual(walk_words.said_place('Migros', text).label, 'Migros')
        self.assertIsNone(walk_words.said_place('Ankara Kalesi', text))
        self.assertIsNone(walk_words.said_place('', text))
        self.assertEqual(walk_words.said_place('eczane', 'bizim oradaki eczaneye hani, oraya götür').kind, 'category')

    def test_endings_and_distances(self):
        for name, said in (('Taksim Meydanı', "Taksim Meydanı'na"), ('Moda', "Moda'ya"), ('Taksim', "Taksim'e"), ('Şişli', "Şişli'ye"),
                           ('Galata Köprüsü', "Galata Köprüsü'ne"), ('Kabataş', "Kabataş'a"), ('Şok', "Şok'a"), ('Durak 5', None)):
            self.assertEqual(walk_words.dative(name), said)
        for m, said in ((4, 'birkaç metre'), (42, '40 metre'), (853, '850 metre'), (999, '1 kilometre'), (1259, '1 kilometre 300 metre'),
                        (12300, '12 kilometre')):
            self.assertEqual(walk_words.metres(m), said)


# --- §3.3 the path ------------------------------------------------------------------------------------------
class PathTest(unittest.TestCase):
    def test_the_side_comes_from_the_drawing(self):
        self.assertEqual(kinds([(0, 0), (0, 100), (-100, 100)], [(1, 'left')]), [SHAPE, LEFT, ARRIVE])
        self.assertEqual(kinds([(0, 0), (0, 100), (100, 100)], [(1, 'right')]), [SHAPE, RIGHT, ARRIVE])
        self.assertEqual(kinds([(0, 0), (0, 100), (100, 100)], [(1, 'left')]), [SHAPE, RIGHT, ARRIVE])   # the angle wins

    def test_every_direction_of_the_compass(self):
        for degrees in range(0, 360, 15):
            a = math.radians(degrees)
            at = (100 * math.sin(a), 100 * math.cos(a))
            for side, kind in ((-90, LEFT), (90, RIGHT)):
                b = a + math.radians(side)
                self.assertEqual(kinds([(0, 0), at, (at[0] + 80 * math.sin(b), at[1] + 80 * math.cos(b))], [(1, None)])[1], kind)

    def test_a_small_angle_is_no_turn(self):
        self.assertNotIn(RIGHT, kinds([(0, 0), (0, 100), (36, 200)], [(1, 'right')]))   # 20 degrees

    def test_turns_too_near_to_tell_apart(self):
        self.assertEqual(set(kinds([(0, 0), (0, 100), (8, 100), (8, 200)], [(1, 'right'), (2, 'left')])), {SHAPE, ARRIVE})
        two_lefts = kinds([(0, 0), (0, 100), (-10, 100), (-10, 0)], [(1, 'left'), (2, 'left')])
        self.assertEqual([k for k in two_lefts if k not in (SHAPE, ARRIVE)], [LEFT])
        far = kinds([(0, 0), (0, 100), (15, 100), (15, 200)], [(1, 'right'), (2, 'left')])
        self.assertEqual(far, [SHAPE, RIGHT, LEFT, ARRIVE])

    def test_a_bend_the_service_does_not_announce(self):
        self.assertEqual(kinds([(0, 0), (0, 100), (100, 100)]), [SHAPE, RIGHT, ARRIVE])
        arc = [(0, 0), (0, 50)] + [(10 - 10 * math.cos(math.radians(d)), 50 + 10 * math.sin(math.radians(d))) for d in range(15, 91, 15)] + [(80, 60)]
        self.assertEqual([k for k in kinds(arc) if k in walk_path.TURNS], [RIGHT])

    def test_one_corner_is_one_turn(self):
        """The service names the corner a few metres before the path bends."""
        for before in (2, 5, 8, 11, 14):
            turns = [k for k in kinds([(0, 0), (0, 100 - before), (0, 100), (-90, 100)], [(1, 'left')]) if k in walk_path.TURNS]
            self.assertEqual(turns, [LEFT], before)

    def test_a_soft_curve_and_a_wobbling_line_are_no_turns(self):
        curve = [(64 - 64 * math.cos(math.radians(d)), 64 * math.sin(math.radians(d))) for d in range(0, 91, 9)]   # 90 degrees in 100 m
        self.assertEqual(set(kinds(curve)), {SHAPE, ARRIVE})
        wobble = [(0.8 * math.sin(i * 1.7), i * 3.0) for i in range(60)]
        self.assertEqual(kinds(wobble), [SHAPE, ARRIVE])

    def test_back_the_way_one_came(self):
        self.assertEqual(kinds([(0, 0), (0, 100), (0.3, 100), (0.3, 2)], [(1, 'left')]), [SHAPE, BACK, ARRIVE])

    def test_a_long_winding_path_fits(self):
        rng = random.Random(4)
        xy, heading = [(0.0, 0.0)], 0.0
        for _ in range(1500):
            heading += rng.uniform(-0.5, 0.5)
            xy.append((xy[-1][0] + 3.2 * math.sin(heading), xy[-1][1] + 3.2 * math.cos(heading)))
        route, metres = walk_path.build(around(xy), [(i, None) for i in range(20, 1480, 20)])
        self.assertLessEqual(len(route), walk_path.MAX_POINTS)
        self.assertEqual(walk_path.unpack(walk_path.pack(route, metres))[1], metres)
        self.assertGreater(sum(p[2] in walk_path.TURNS for p in route), 10)   # simplified harder, but the turns stay

    def test_a_long_straight_piece_is_split(self):
        route, metres = walk_path.build(around([(0, 0), (0, 4500)]), [])
        self.assertEqual((len(route), metres), (4, 4500))
        walk_path.pack(route, metres)

    def test_no_path(self):
        for points in ([], around([(0, 0)]), around([(0, 0), (0.2, 0.2)])):
            with self.assertRaises(walk_path.PathError):
                walk_path.build(points, [])

    def test_streets_with_corners(self):
        """Random street walks, a third of the turns not announced: every corner once, on its side."""
        cos, corners = math.cos(math.radians(TAKSIM[0])), 0
        for seed in range(120):
            r = random.Random(seed)
            x = y = s = 0.0
            heading, xy, told, truth = r.uniform(0, 360), [(0.0, 0.0)], [], []
            for _ in range(r.randint(3, 14)):
                d = r.uniform(30, 150)
                x, y, s = x + d * math.sin(math.radians(heading)), y + d * math.cos(math.radians(heading)), s + d
                xy.append((x + r.gauss(0, 0.4), y + r.gauss(0, 0.4)))
                turn = r.choice((-90, 90, -70, 70, 110, -110, 0, 10))
                heading += turn
                if abs(turn) > 60:
                    truth.append(RIGHT if turn > 0 else LEFT)
                    if r.random() < 0.67:
                        told.append((len(xy) - 1, r.choice(('left', 'right', None))))
            if truth and abs(turn) > 60:
                truth.pop()      # the last one is the end of the path
            route, metres = walk_path.build([(TAKSIM[0] + b / walk_path.M_PER_DEG, TAKSIM[1] + a / walk_path.M_PER_DEG / cos) for a, b in xy],
                                            [t for t in told if t[0] < len(xy) - 1])
            self.assertEqual([p[2] for p in route if p[2] in walk_path.TURNS], truth, seed)
            corners += len(truth)
        self.assertGreater(corners, 500)


class PacketTest(unittest.TestCase):
    def setUp(self):
        self.route, self.metres = walk_path.build(around(CORNER), [(1, 'left')])
        self.packet = walk_path.pack(self.route, self.metres)

    def test_there_and_back(self):
        self.assertEqual(len(self.packet), 16 + 9 * 3)
        self.assertEqual(self.packet[:12], b'RBN1\x03\x00\x00\x00\x2c\x01\x00\x00')
        route, metres = walk_path.unpack(self.packet)
        self.assertEqual((metres, [p[2] for p in route]), (300, [SHAPE, LEFT, ARRIVE]))
        for a, b in zip(route, self.route):
            self.assertLess(walk_path.distance_m(a, b), 0.02)

    def test_a_damaged_packet_is_no_route(self):
        for i in range(len(self.packet)):
            broken = bytearray(self.packet)
            broken[i] ^= 0x10
            with self.assertRaises(walk_path.PathError):
                walk_path.unpack(bytes(broken))
        for end in (0, 5, 15, len(self.packet) - 1):
            with self.assertRaises(walk_path.PathError):
                walk_path.unpack(self.packet[:end])

    def test_what_the_watch_would_refuse_is_not_packed(self):
        a, b, c = self.route
        for route, metres in (([a], 300), ([a, b], 300), ([b, c], 300), ([a, c, c], 300), ([a, b, c], 0), ([a, b, c], 10001),
                              ([a] * 256 + [c], 300)):
            with self.assertRaises(walk_path.PathError):
                walk_path.pack(route, metres)

    def test_polyline(self):
        points = around([(0, 0), (12.5, -40), (-300, 900)])
        for a, b in zip(points, walk_path.decode_polyline(encode(points))):
            self.assertLess(walk_path.distance_m(a, b), 0.1)
        for bad in ('_', '\x01\x02', '~' * 40, 'ğ', '?'):
            with self.assertRaises(walk_path.PathError):
                walk_path.decode_polyline(bad)


class RecordedRouteTest(unittest.TestCase):
    """The real answer of Valhalla for Taksim Meydanı - Galatasaray."""

    def setUp(self):
        self.way = walk_maps.parse_valhalla(recorded())
        self.route, self.metres = walk_path.build(self.way.points, self.way.turns)

    def test_the_turns_agree_with_the_street_names(self):
        self.assertEqual((self.metres, self.way.stairs), (1259, 1))
        turns = [p[2] for p in self.route if p[2] in walk_path.TURNS]
        # Valhalla: left, (bend it does not announce), right after the stairs into Taksim Caddesi, left Ana Çeşmesi, [slight
        # left], left Balo, right Nevizade, left Sahne, right Avrupa Pasajı, left Hamalbaşı
        self.assertEqual(turns, [LEFT, LEFT, RIGHT, LEFT, LEFT, RIGHT, LEFT, RIGHT, LEFT])

    def test_the_unannounced_bend_is_there_once(self):
        points, where = walk_path._clean(self.way.points)
        line = walk_path._Line(points)
        corners = walk_path._corners(line, [(line.at[where[i]], 0) for i, _ in self.way.turns])
        silent = [c for c in corners if not c.announced]      # the path bends left at 160 m and 178 m: one curve, one turn
        self.assertEqual([round(c.middle) for c in silent], [178])
        self.assertLess(silent[0].turn, -45)

    def test_every_side_is_the_side_of_the_drawing(self):
        line = walk_path._Line([p[:2] for p in self.route])
        for i, p in enumerate(self.route):
            if p[2] in (LEFT, RIGHT) and abs(line.bend(i)) > 45:
                self.assertEqual(p[2] == RIGHT, line.bend(i) > 0)

    def test_the_files_the_watch_test_reads(self):
        packet, listing = golden()
        self.assertEqual(PACKET.read_bytes(), packet, 'yeniden yaz: python tests/service/walk_route_test.py --yaz')
        self.assertEqual(json.loads(POINTS.read_text(encoding='utf-8')), listing)
        route, metres = walk_path.unpack(packet)
        self.assertEqual([[round(a * 1e7), round(b * 1e7), k] for a, b, k in route], listing['noktalar_enlemE7_boylamE7_tur'])
        self.assertEqual((metres, len(packet)), (listing['uzunluk_m'], listing['bayt']))


# --- §3.4 the map services ----------------------------------------------------------------------------------
class ServicesTest(unittest.TestCase):
    def route(self, text, again=False, accuracy=8.0, **answers):
        guide, fake, clock = guide_with(**answers)
        guide._set('k', goal(text))
        return guide.route('k', *TAKSIM, accuracy, again), fake, clock

    def test_a_named_place(self):
        got, fake, _ = self.route('beni taksim meydanına götür', photon=photon(SQUARE), valhalla=valhalla(CORNER, [(15, 1)]))
        self.assertEqual((got.status, got.name, got.distance), ('ok', 'Taksim Meydanı', 300))
        self.assertEqual(got.speech, 'Taksim Meydanı, Beyoğlu. 300 metre. Kaldırım boyunca yürümeye başla; yönünü yürüyünce '
                                     'anlarım. Yanlış yerse dur tuşuna bas. Karşıya geçerken bana güvenme.')
        self.assertEqual([p[2] for p in walk_path.unpack(got.packet)[0]], [SHAPE, LEFT, ARRIVE])
        self.assertEqual(fake.asked(), ['photon', 'valhalla'])

    def test_no_word_ever_says_that_it_is_safe(self):
        spoken = ''
        for name in ('walk_route', 'walk_words'):
            tree = ast.parse((ROOT / f'services/ocr/{name}.py').read_text(encoding='utf-8'))
            notes = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}      # docstrings
            spoken += ' '.join(n.value.lower() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in notes)
        for word in ('şimdi geç', 'geçebilirsin', 'karşıya geç ', 'karşıya geç.', 'yol boş', 'güvenli', 'yeşil'):
            self.assertNotIn(word, spoken)
        self.assertIn('karşıya geçerken bana güvenme', spoken)

    def test_the_nearest_of_a_kind_is_asked_by_distance(self):
        far = ('Eczane.', 3000, 0, 'amenity', 'pharmacy', {})
        near = ('Itır Eczanesi', -100, 200, 'amenity', 'pharmacy', {'street': 'Sıraselviler Caddesi'})
        got, fake, _ = self.route('en yakın eczaneye götür', photon=photon(far, near), valhalla=valhalla(CORNER))
        self.assertTrue(got.speech.startswith('En yakın eczane: Itır Eczanesi, Sıraselviler Caddesi. 300 metre. Açık mı, bilmiyorum.'))
        url = urllib.parse.urlsplit(fake.calls[0]['url'])
        self.assertEqual((url.path, urllib.parse.parse_qs(url.query)['osm_tag']), ('/reverse', ['amenity:pharmacy']))

    def test_a_mosque_is_not_a_church(self):
        got, _, _ = self.route('camiye götür', photon=photon(('Aya Triada Kilisesi', 20, 60, 'amenity', 'place_of_worship', {}),
                                                              ('Taksim Camii', -100, 200, 'amenity', 'place_of_worship', {})),
                               valhalla=valhalla(CORNER))
        self.assertEqual(got.name, 'Taksim Camii')

    def test_photon_down_nominatim_finds_it(self):
        lat, lon = around([(-100, 200)])[0]
        for down in (TransportError('network'), (503, None), (429, None)):
            got, fake, _ = self.route('taksim meydanına götür', photon=down, valhalla=valhalla(CORNER), nominatim=[
                {'lat': str(lat), 'lon': str(lon), 'name': 'Taksim Meydanı', 'category': 'place', 'type': 'square',
                 'address': {'town': 'Beyoğlu', 'province': 'İstanbul'}}])
            self.assertEqual((got.status, got.name), ('ok', 'Taksim Meydanı'))
            self.assertIn('Taksim Meydanı, Beyoğlu.', got.speech)
            self.assertEqual(fake.asked(), ['photon', 'nominatim', 'valhalla'])

    def test_valhalla_down_osrm_draws_it(self):
        for down in (TransportError('network'), (502, None), {'trip': 'x'}, None, {'trip': {'status': 0, 'legs': [{}]}}):
            got, fake, _ = self.route('taksim meydanına götür', photon=photon(SQUARE), valhalla=down, osrm=osrm(CORNER, [(1, 'left')]))
            self.assertEqual((got.status, [p[2] for p in got.route]), ('ok', [SHAPE, LEFT, ARRIVE]))
            self.assertEqual(fake.asked(), ['photon', 'valhalla', 'osrm'])

    def test_everything_down(self):
        got, fake, _ = self.route('taksim meydanına götür')
        self.assertEqual((got.status, got.packet), ('unavailable', b''))
        self.assertEqual(got.speech, 'Harita servisi şu an cevap vermiyor. Birazdan yeniden dene.')
        got, _, _ = self.route('taksim meydanına götür', photon=photon(SQUARE))
        self.assertEqual(got.status, 'unavailable')

    def test_a_place_nobody_knows(self):
        got, _, _ = self.route('zırtapoz meydanına götür', photon=photon(SQUARE), nominatim=[])
        self.assertEqual((got.status, got.speech), ('not_found', 'Bu adda bir yer bulamadım. Semtini ya da sokağını da söyle.'))
        got, _, _ = self.route('eczaneye götür', photon=photon(), nominatim=[])
        self.assertEqual((got.status, got.speech), ('not_found', 'Yakında eczane bulamadım.'))

    def test_photon_answers_with_anything_but_only_the_place_that_was_said_counts(self):
        school = ('Galatasaray Lisesi', 100, 100, 'amenity', 'school', {'city': 'Beyoğlu'})
        got, _, _ = self.route('galatasaray hastanesine götür', photon=photon(school), nominatim=[])
        self.assertEqual(got.status, 'not_found')
        station = ('Taksim', -100, 200, 'railway', 'station', {})
        got, _, _ = self.route('taksim metrosuna götür', photon=photon(school, station), valhalla=valhalla(CORNER))
        self.assertEqual(got.name, 'Taksim')
        number = ('İstiklal Caddesi', 10, 100, 'highway', 'pedestrian', {'housenumber': '12'})
        got, _, _ = self.route('istiklal caddesi 159 numaraya götür', photon=photon(number), nominatim=[])
        self.assertEqual(got.status, 'not_found')

    def test_the_far_namesake_is_told_not_taken(self):
        far = ('Atatürk Parkı', 0, 340000, 'leisure', 'park', {'city': 'Çankaya'})
        got, fake, _ = self.route('atatürk parkına götür', photon=photon(far), nominatim=[])
        self.assertEqual((got.status, got.packet), ('too_far', b''))
        self.assertIn('Atatürk Parkı, Çankaya 340 kilometre uzakta.', got.speech)
        self.assertNotIn('valhalla', fake.asked())
        near = ('Atatürk Parkı', -100, 200, 'leisure', 'park', {'city': 'Beyoğlu'})
        got, _, _ = self.route('atatürk parkına götür', photon=photon(far, near), valhalla=valhalla(CORNER))
        self.assertEqual(got.status, 'ok')

    def test_another_place_nearby_does_not_replace_the_one_that_was_said(self):
        """Live on 27 December 2026: the pier in Kadıköy is 6 km away; the nearer pier whose name has more words in it won."""
        real = ('Kadıköy İskelesi', 5000, -4000, 'building', 'transportation', {'city': 'Kadıköy'})
        other = ('Kabataş - Kadıköy Motor İskelesi', -100, 200, 'amenity', 'ferry_terminal', {'city': 'Beyoğlu'})
        got, fake, _ = self.route('kadıköy iskelesine götür', photon=photon(other, real), nominatim=[])
        self.assertEqual((got.status, got.packet), ('too_far', b''))
        self.assertTrue(got.speech.startswith('Kadıköy İskelesi, Kadıköy '), got.speech)
        elsewhere = (*real[:1], 90000, 0, *real[3:])                       # ... but a namesake in another city does not hide it
        got, _, _ = self.route('kadıköy iskelesine götür', photon=photon(other, elsewhere), nominatim=[], valhalla=valhalla(CORNER))
        self.assertEqual((got.status, got.name), ('ok', other[0]))

    def test_of_the_far_places_the_one_that_was_said_is_named(self):
        real = ('Ankara Kalesi', 0, 350000, 'historic', 'castle', {'city': 'Altındağ/Ankara', 'state': 'Ankara'})
        nearer = ('Gavur Kalesi', 0, 346000, 'tourism', 'attraction', {'street': 'Gölbaşı Ankara Yolu', 'city': 'Haymana', 'state': 'Ankara'})
        got, _, _ = self.route('ankara kalesine götür', photon=photon(nearer, real), nominatim=[])
        self.assertTrue(got.speech.startswith('Ankara Kalesi, Altındağ 350 kilometre uzakta.'), got.speech)

    def test_a_street_is_no_museum_and_a_district_is_no_name(self):
        street = ('Galata Sokağı', -100, 200, 'highway', 'residential', {'city': 'Beyoğlu'})
        self.assertEqual(self.route('galata müzesine götür', photon=photon(street), nominatim=[])[0].status, 'not_found')
        bazaar = ('Akmar Çarşısı', -100, 200, 'shop', 'mall', {'city': 'Kadıköy'})
        self.assertEqual(self.route('kadıköy çarşısına götür', photon=photon(bazaar), nominatim=[])[0].status, 'not_found')

    def test_a_way_too_long_or_by_ship(self):
        long = [(0, 0), (0, 2600), (-100, 2600), (-100, 200)]
        got, _, _ = self.route('taksim meydanına götür', photon=photon(SQUARE), valhalla=valhalla(long))
        self.assertEqual((got.status, got.packet), ('too_far', b''))
        self.assertIn('En çok 5 kilometrelik', got.speech)
        for answers in ({'valhalla': valhalla(CORNER, ferry=True)}, {'valhalla': (400, None), 'osrm': osrm(CORNER, mode='ferry')}):
            got, _, _ = self.route('taksim meydanına götür', photon=photon(SQUARE), **answers)
            self.assertEqual(got.status, 'no_route')
            self.assertIn('vapur', got.speech)

    def test_the_service_knows_no_way(self):
        got, _, _ = self.route('taksim meydanına götür', photon=photon(SQUARE), valhalla=(400, None))
        self.assertEqual((got.status, got.speech), ('no_route', 'Taksim Meydanı, Beyoğlu için yürüyüş yolu bulamadım.'))

    def test_already_there(self):
        got, fake, _ = self.route('taksim meydanına götür', photon=photon((*SQUARE[:1], 3, 4, *SQUARE[3:])))
        self.assertEqual((got.status, got.speech), ('no_route', 'Taksim Meydanı hemen yanında.'))

    def test_a_vague_position(self):
        got, fake, _ = self.route('taksim meydanına götür', accuracy=900.0)
        self.assertEqual((got.status, fake.calls), ('no_location', []))

    def test_stairs_and_the_end_before_the_place(self):
        square = (*SQUARE[:1], -300, 200, *SQUARE[3:])
        got, _, _ = self.route('taksim meydanına götür', photon=photon(square), valhalla=valhalla(CORNER, stairs=2))
        self.assertIn('Yolda 2 merdiven var.', got.speech)
        self.assertIn('Yol, oraya 200 metre kala bitiyor.', got.speech)

    def test_again_keeps_the_place_and_says_little(self):
        guide, fake, _ = guide_with(photon=photon(SQUARE), valhalla=valhalla(CORNER))
        guide._set('k', goal('taksim meydanına götür'))
        guide.route('k', *TAKSIM, 8.0)
        got = guide.route('k', *TAKSIM, 8.0, again=True)
        self.assertEqual((got.status, got.speech), ('ok', 'Yeni yol buldum.'))
        self.assertEqual(fake.asked(), ['photon', 'valhalla', 'valhalla'])   # the place is not looked up a second time

    def test_one_request_a_second_and_six_seconds(self):
        guide, fake, clock = guide_with(photon=photon(SQUARE), valhalla=valhalla(CORNER))
        guide._set('k', goal('taksim meydanına götür'))
        for _ in range(3):
            guide.route('k', *TAKSIM, 8.0, again=True)
        self.assertEqual(clock.slept, [1.0, 1.0])       # three routes, one second between them; the search was asked once
        self.assertLessEqual(max(c['timeout'] for c in fake.calls), 6.0)

    def test_slow_services_end_before_the_watch_gives_up(self):
        clock = Clock()

        def slow(url, payload):
            clock.now += 6.0
            return TransportError('timeout')
        guide, fake, _ = guide_with(clock, photon=slow, nominatim=slow, valhalla=slow, osrm=slow)
        trip = guide._set('k', goal('hataya götür'))
        start = clock.now
        self.assertEqual(guide.route('k', *TAKSIM, 8.0).status, 'unavailable')
        trip.place = walk_maps.Place('X', '', '', *around([(0, 300)])[0], [], [])
        self.assertEqual(guide.route('k', *TAKSIM, 8.0).status, 'unavailable')
        self.assertLess(clock.now - start, 2 * 21)

    def test_an_answer_that_is_nonsense(self):
        for bad in ([], {}, 'x', 5, {'features': [{'properties': None}, 7, {'geometry': {'coordinates': ['a', 'b']}, 'properties': {'name': 'Taksim Meydanı'}}]}):
            got, _, _ = self.route('taksim meydanına götür', photon=(200, bad), nominatim=(200, bad))
            self.assertEqual(got.status, 'not_found', bad)

    def test_a_name_from_the_map_is_only_spoken(self):
        odd = ('Taksim Meydanı <b>\r\nX-Evil: 1</b> (eski)', -100, 200, 'place', 'square', {})
        got, _, _ = self.route('taksim meydanına götür', photon=photon(odd), valhalla=valhalla(CORNER))
        self.assertNotRegex(got.speech, r'[<>\r\n()]')

    def test_a_server_of_ones_own(self):
        with mock.patch.dict(os.environ, {'REHBER_NAV_VALHALLA_URL': 'http://127.0.0.1:8002/', 'REHBER_NAV_PHOTON_URL': 'https://harita.example/p'}):
            fake = FakeMaps(**{'127.0.0.1': valhalla(CORNER), 'harita.example': photon(SQUARE)})
            maps = walk_maps.Maps(fake, clock=Clock(), sleep=lambda s: None)
        place = maps.find(goal('taksim meydanına götür'), *TAKSIM, maps.deadline())[0]
        maps.walk(TAKSIM, (place.lat, place.lon), maps.deadline())
        self.assertEqual([c['url'].split('?')[0] for c in fake.calls], ['https://harita.example/p/api/', 'http://127.0.0.1:8002/route'])

    def test_plain_http_only_at_home(self):
        with mock.patch.dict(os.environ, {'REHBER_NAV_OSRM_URL': 'http://harita.example'}), self.assertLogs('rehber.nav', 'WARNING'):
            self.assertEqual(walk_maps.Maps(FakeMaps()).osrm, 'https://routing.openstreetmap.de/routed-foot')
        with self.assertRaises(TransportError):
            UrllibTransport().request('GET', 'http://127.0.0.1:9/')            # the other users of it stay https only
        with self.assertRaises(TransportError):
            walk_maps.Maps().transport.request('GET', 'http://example.com/')


# --- §3.1 with the agent ------------------------------------------------------------------------------------
class AgentCase(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.agent = make_agent()
        self.guide, self.maps, _ = guide_with(self.clock, photon=photon(SQUARE), valhalla=valhalla(CORNER, [(15, 1)]))
        self.agent.walk = self.guide

    def say(self, text, state=IDLE, **more):
        return self.agent.respond(text, make_ctx(state=state, **more))

    @staticmethod
    def at(x, y, text='nav=1', age=2, accuracy=6):
        lat, lon = around([(x, y)])[0]
        return parse_device_state(f'{text};loc={lat:.6f},{lon:.6f},{accuracy};lage={age}')


class AgentTest(AgentCase):
    def test_the_whole_walk(self):
        reply = self.say("Beni Taksim Meydanı'na götür")
        self.assertEqual((reply.speech, reply.actions), ('Taksim Meydanı için yol arıyorum.', [('nav', 'start')]))
        self.assertEqual(reply.actions_header(), 'nav=start')
        self.assertEqual(self.guide.route('k', *TAKSIM, 8.0).status, 'ok')
        self.assertEqual(self.say('sıradaki dönüş ne', self.at(1, 160)).speech, '40 metre sonra sola.')
        self.assertEqual(self.say('ne kadar kaldı', self.at(1, 160)).speech, '140 metre kaldı. 40 metre sonra sola.')
        self.assertEqual(self.say('sıradaki dönüş ne', self.at(-40, 200)).speech, 'Başka dönüş yok. 60 metre sonra varıyorsun.')
        reply = self.say('Vardım')
        self.assertEqual((reply.speech, reply.actions), ("Taksim Meydanı'na geldin. Kapı yakınında olmalı.", []))

    def test_questions_without_an_answer(self):
        self.say("Beni Taksim Meydanı'na götür")
        self.assertEqual(self.say('sıradaki dönüş ne', IDLE).speech, 'Şu an yol göstermiyorum.')
        self.assertEqual(self.say('sıradaki dönüş ne', WALKING).speech, 'Yolu henüz bulamadım.')
        self.guide.route('k', *TAKSIM, 8.0)
        for state in (WALKING, self.at(0, 100, age=90), self.at(0, 100, accuracy=150)):
            self.assertEqual(self.say('sıradaki dönüş ne', state).speech, 'Konumunu şu an iyi bilmiyorum.')
        self.assertEqual(self.say('sıradaki dönüş ne', self.at(200, 100)).speech, 'Yolun dışında görünüyorsun.')

    def test_stop_and_go_on(self):
        self.assertEqual(self.say('yola devam et').actions, [])
        self.say("Beni Taksim Meydanı'na götür")
        self.guide.route('k', *TAKSIM, 8.0)
        reply = self.say('yolu bitir', WALKING)
        self.assertEqual((reply.intent, reply.actions), ('nav', [('nav', 'stop')]))
        reply = self.say('yola devam et')
        self.assertEqual((reply.speech, reply.actions), ('Taksim Meydanı için yeniden yol arıyorum.', [('nav', 'start')]))
        self.guide.route('k', *TAKSIM, 8.0)
        self.assertEqual(self.maps.asked().count('photon'), 1)          # the same place, not another search

    def test_the_place_is_kept_for_three_hours(self):
        self.say("Beni Taksim Meydanı'na götür")
        self.clock.now += 3 * 3600 - 1
        self.assertIsNotNone(self.guide.trip('k'))
        self.clock.now += 2
        self.assertEqual(self.guide.route('k', *TAKSIM, 8.0).status, 'no_dest')
        self.assertEqual(self.guide._trips, {})

    def test_everyone_has_their_own_place(self):
        self.say("Beni Taksim Meydanı'na götür")
        self.assertEqual(self.guide.route('other', *TAKSIM, 8.0).status, 'no_dest')

    def test_a_watch_without_routes(self):
        for state in ({}, parse_device_state('bat=3900')):
            reply = self.say("Beni Taksim Meydanı'na götür", state)
            self.assertEqual((reply.speech, reply.actions), ('Bu bileklik yol tarifini bilmiyor; önce yazılımı güncellenmeli.', []))
        self.assertIsNone(self.guide.trip('k'))

    def test_switched_off(self):
        self.agent.walk = walk_route.Guide(on=False)
        for text in ("Beni Taksim Meydanı'na götür", 'eve götür', 'burayı ev olarak kaydet', 'sıradaki dönüş ne'):
            reply = self.say(text)
            self.assertEqual((reply.speech, reply.actions), ('Yol tarifi bu sunucuda açık değil.', []), text)
        self.agent.walk = None
        self.assertEqual(self.say('eve götür').speech, 'Yol tarifi bu sunucuda açık değil.')

    def test_home(self):
        self.assertIn("'Burayı ev olarak kaydet'", self.say('eve götür').speech)
        for state in (IDLE, self.at(0, 0, 'nav=0', age=600), self.at(0, 0, 'nav=0', accuracy=300)):
            self.assertIn('kaydetmedim', self.say('burayı ev olarak kaydet', state).speech)
        self.assertIsNone(self.guide.homes.get('k'))
        self.assertEqual(self.say('burayı ev olarak kaydet', parse_device_state('nav=0;gps=2')).actions, [('locate', None)])
        self.assertIn('Burayı ev olarak kaydettim.', self.say('burayı ev olarak kaydet', self.at(-100, 200, 'nav=0')).speech)
        reply = self.say('eve götür')
        self.assertEqual((reply.speech, reply.actions), ('Ev için yol arıyorum.', [('nav', 'start')]))
        got = self.guide.route('k', *TAKSIM, 8.0)
        self.assertTrue(got.speech.startswith('Ev. 300 metre. '))
        self.assertEqual(self.maps.asked(), ['valhalla'])                # nobody is asked where the home is
        self.assertEqual(self.say('vardım', IDLE).speech, 'Eve geldin. Kapı yakınında olmalı.')
        self.assertEqual(self.say('ev adresimi sil').speech, 'Kayıtlı evi sildim.')
        self.assertIsNone(self.guide.trip('k'))
        self.assertEqual(self.say('ev adresimi sil').speech, 'Kayıtlı ev yok.')

    def test_a_home_is_not_overwritten_by_a_mumble(self):
        reply = self.say('burayı ev olarak kaydet', self.at(0, 0, 'nav=0'), heard_logprob=-0.9)
        self.assertEqual(reply.intent, 'confirm_nav')
        self.assertIsNone(self.guide.homes.get('k'))
        self.say('evet', self.at(0, 0, 'nav=0'), heard_logprob=-0.1)
        self.assertIsNotNone(self.guide.homes.get('k'))

    def test_vardim_may_be_a_misheard_yardim(self):
        self.say("Beni Taksim Meydanı'na götür")
        self.guide.route('k', *TAKSIM, 8.0)
        reply = self.say('Vardım', self.at(0, 0), heard_logprob=-0.2)       # spoken, 220 m away from the place
        self.assertEqual((reply.intent, reply.speech), ('confirm_sos', 'Acil yardım mı istiyorsun? Evet ya da hayır de.'))
        self.agent.dialogue.forget('k')
        self.assertIn('geldin', self.say('Vardım', self.at(-90, 200), heard_logprob=-0.2).speech)

    def test_forget_takes_the_home_and_the_place(self):
        for words in ('her şeyi unut', 'hafızanı tamamen sil'):
            self.guide.homes.save('k', *TAKSIM)
            self.say("Beni Taksim Meydanı'na götür")
            self.assertIn('kayıtlı evi', self.say(words, WALKING).speech.lower())
            reply = self.say('evet', WALKING, heard_logprob=-0.1, voice=True)
            self.assertRegex(reply.speech, 'ayıtlı ev (de )?silindi')
            self.assertIsNone(self.guide.homes.get('k'), words)
            self.assertIsNone(self.guide.trip('k'), words)

    def test_the_phone_forgets_it_too(self):
        manager = manage.Manager.__new__(manage.Manager) if hasattr(manage, 'Manager') else None
        if manager is None:
            self.skipTest('manage.Manager yok')
        manager.agent = self.agent
        self.guide.homes.save('k', *TAKSIM)
        _, payload, _ = manager._forget('k', {'what': 'conversation'})
        self.assertIn('kayıtlı ev silindi', payload['speech'])
        self.assertIsNone(self.guide.homes.get('k'))

    def test_polite(self):
        self.say("Beni Taksim Meydanı'na götür", profile='yasli')
        speech = self.guide.route('k', *TAKSIM, 8.0, polite=True).speech
        self.assertIn('yürümeye başlayın', speech)
        self.assertIn('bana güvenmeyin', speech)
        self.assertIn('geldiniz', self.say('vardım', profile='yasli').speech)

    def test_the_model_never_starts_a_route(self):
        self.assertIn('nav', agent_module.NOT_FOR_LLM)
        self.assertNotIn('nav', agent_module.LLM_ACTIONS)

    def test_the_model_only_names_the_place(self):
        asked = []
        self.guide._extract = lambda text: asked.append(text) or 'Migros'
        text = 'şu köşedeki migros var ya oraya beni götürür müsün'
        self.assertIn('Nereye gitmek istiyorsun?', self.say(text).speech)      # the model is switched off here
        speech, actions = self.guide.answer('unclear', None, text, make_ctx(state=IDLE), model_allowed=True)
        self.assertEqual((speech, actions, asked), ('Migros için yol arıyorum.', [('nav', 'start')], [text]))
        self.guide._extract = lambda text: 'Ankara Kalesi'
        self.assertEqual(self.guide.answer('unclear', None, text, make_ctx(state=IDLE), model_allowed=True)[1], [])

    def test_two_commands_in_one_breath(self):
        reply = self.say("Sesi aç ve beni eczaneye götür")
        self.assertEqual({name for name, _ in reply.actions}, {'volume', 'nav'})

    def test_persons_and_vehicles_are_not_looked_up(self):
        for text in ("Ayşe'nin evine götür", 'annemin evine götür', 'otobüsle taksime nasıl giderim'):
            self.assertEqual(self.say(text).actions, [], text)
        self.assertEqual(self.maps.calls, [])


class HomeOnDiskTest(unittest.TestCase):
    def test_it_outlives_a_restart_until_it_is_deleted(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'rehber.db'
            store = StateStore(path)
            walk_route.Homes(store).save('k', *TAKSIM)
            store.close()
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            store = StateStore(path)
            homes = walk_route.Homes(store)
            self.assertEqual(homes.get('k'), TAKSIM)
            self.assertIsNone(homes.get('other'))
            self.assertTrue(homes.drop('k'))
            store.close()
            store = StateStore(path)
            self.assertIsNone(walk_route.Homes(store).get('k'))
            store.close()


# --- §3.2 the endpoint, in the real service ------------------------------------------------------------------
class EndpointTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.dict(os.environ, {'REHBER_TOKEN': TOKEN, 'REHBER_NAV': '1', 'REHBER_STATE_DB': '', 'REHBER_SCENE_ENABLED': '0',
                                                       'REHBER_AGENT_LLM': '0', 'REHBER_GLASS_VLM': '0', 'REHBER_WARMUP': '0', 'REHBER_STT_ENGINE': 'none',
                                                       'REHBER_SOS_NOTIFIERS': 'log', 'REHBER_CONNECTORS': '', 'REHBER_DEVICE_TOKENS_FILE': '',
                                                       'REHBER_METRICS_FILE': '', 'REHBER_LINE_MODEL': ''}))
        import service
        self.service = service

    def app(self, **answers):
        application = self.service.create_app()
        guide = application.agent.walk
        clock = Clock()
        if guide.on:
            guide.maps = walk_maps.Maps(FakeMaps(**answers), clock=clock, sleep=clock.sleep)
        application.engine = type('E', (), {'speak': lambda self, text, speech_rate=165: b'MP3:' + text.encode()})()
        return application

    @staticmethod
    def call(application, path=walk_route.PATH, method='POST', token=TOKEN, **headers):
        env = {'PATH_INFO': path, 'REQUEST_METHOD': method, 'wsgi.input': io.BytesIO(), 'CONTENT_LENGTH': '0', 'REMOTE_ADDR': '127.0.0.1',
               'HTTP_AUTHORIZATION': f'Bearer {token}', 'HTTP_X_REQUEST_ID': RID, 'HTTP_X_NAV_LOC': '41.036944,28.985833,8',
               'HTTP_X_NAV_MODE': 'new'}
        env.update({f'HTTP_{k.upper()}': v for k, v in headers.items()})
        env = {k: v for k, v in env.items() if v is not None}
        got = {}
        body = b''.join(application(env, lambda status, head, exc=None: got.update(status=status, head=dict(head))))
        return got['status'], got['head'], body

    def ask(self, application, text, state='nav=0'):
        status, head, body = self.call(application, '/v1/agent', x_agent_text=urllib.parse.quote(text), x_device_state=state)
        self.assertTrue(status.startswith('200'), (status, body))
        return head

    def test_the_sentence_and_then_the_route(self):
        application = self.app(photon=photon(SQUARE), valhalla=valhalla(CORNER, [(15, 1)]))
        self.assertEqual(self.ask(application, "Beni Taksim Meydanı'na götür")['X-Agent-Actions'], 'nav=start')
        status, head, body = self.call(application)
        self.assertEqual((status, head['Content-Type'], head['X-Nav-Status'], head['X-Audio-Format'], head['X-Request-Id']),
                         ('200 OK', 'application/vnd.rehber.nav', 'ok', 'mp3_16000_mono', RID))
        size = int(head['X-Nav-Route'])
        route, metres = walk_path.unpack(body[:size])
        self.assertEqual((metres, [p[2] for p in route]), (300, [SHAPE, LEFT, ARRIVE]))
        self.assertTrue(body[size:].startswith('MP3:Taksim Meydanı, Beyoğlu. '.encode()))
        self.assertEqual(int(head['Content-Length']), len(body))
        _, head, body = self.call(application, accept='application/json', x_nav_mode='again')
        got = json.loads(body)
        self.assertEqual((got['status'], got['speech'], got['name'], got['distance_m'], [p[2] for p in got['points']]),
                         ('ok', 'Yeni yol buldum.', 'Taksim Meydanı', 300, [0, 1, 4]))
        self.assertGreater(got['duration_s'], 100)

    def test_a_saved_home_reaches_the_state_file_and_a_destination_does_not(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'REHBER_STATE_DB': str(Path(folder) / 'rehber.db')}):
            application = self.app(photon=photon(SQUARE), valhalla=valhalla(CORNER))
            self.ask(application, 'burayı ev olarak kaydet', 'nav=0;loc=41.012345,28.912345,5;lage=1')
            self.ask(application, "Beni Taksim Meydanı'na götür")
            self.call(application)
            application.agent.reminders.state.close()
            again = self.app()
            self.assertEqual(again.agent.walk.homes.get(again.token_key), (41.012345, 28.912345))
            self.assertEqual(self.call(again)[1]['X-Nav-Status'], 'no_dest')
            again.agent.reminders.state.close()
            on_disk = b''.join(p.read_bytes() for p in Path(folder).iterdir())
            self.assertNotIn('Taksim'.encode(), on_disk)

    def test_failures_are_spoken_and_never_a_5xx(self):
        application = self.app()
        status, head, body = self.call(application)
        self.assertEqual((status, head['X-Nav-Status'], head['X-Nav-Route']), ('200 OK', 'no_dest', '0'))
        self.assertTrue(body.startswith(b'MP3:Nereye'))
        self.ask(application, "Beni Taksim Meydanı'na götür")
        with self.assertLogs('rehber.nav', 'WARNING'):
            status, head, body = self.call(application)
        self.assertEqual((status, head['X-Nav-Status'], head['X-Nav-Route']), ('200 OK', 'unavailable', '0'))
        with mock.patch.object(application.agent.walk, '_route', side_effect=RuntimeError('41.036944')), self.assertLogs('rehber.nav') as log:
            status, head, _ = self.call(application)
        self.assertEqual((status, head['X-Nav-Status']), ('200 OK', 'unavailable'))
        self.assertNotIn('41.0', str(log.output))

    def test_no_voice_still_gives_the_route(self):
        application = self.app(photon=photon(SQUARE), valhalla=valhalla(CORNER))
        self.ask(application, "Beni Taksim Meydanı'na götür")
        application.engine = object()
        with self.assertLogs('rehber.nav', 'ERROR'):
            status, head, body = self.call(application)
        self.assertEqual((status, head['X-Nav-Status'], int(head['X-Nav-Route'])), ('200 OK', 'ok', len(body)))
        self.assertNotIn('X-Audio-Format', head)

    def test_broken_requests(self):
        application = self.app()
        for headers in ({'x_nav_loc': None}, {'x_nav_loc': ''}, {'x_nav_loc': '41.0,29.0'}, {'x_nav_loc': '41.0,29.0,-3'}, {'x_nav_loc': '95.0,29.0,5'},
                        {'x_nav_loc': '41.0,190.0,5'}, {'x_nav_loc': 'nan,29.0,5'}, {'x_nav_mode': 'x'}, {'x_request_id': 'x'}):
            self.assertTrue(self.call(application, **headers)[0].startswith('400'), headers)
        self.assertTrue(self.call(application, token='yanlis')[0].startswith('401'))
        self.assertTrue(self.call(application, method='GET')[0].startswith('404'))
        self.assertEqual(self.call(application, '/health', 'GET')[0], '200 OK')

    def test_switched_off(self):
        for value in ('', '0'):
            with mock.patch.dict(os.environ, {'REHBER_NAV': value}):
                application = self.app()
            status, _, body = self.call(application)
            self.assertEqual((status[:3], json.loads(body)), ('503', {'error': 'nav_disabled'}))
            self.assertTrue(self.call(application, token='yanlis')[0].startswith('401'))
            self.assertNotIn('X-Agent-Actions', {k for k, v in self.ask(application, 'eczaneye götür').items() if v})

    def test_only_the_position_and_the_place_leave_and_nothing_is_logged(self):
        records = []

        class Keep(logging.Handler):
            def emit(self, record):
                records.append(self.format(record))
        handler, root = Keep(logging.DEBUG), logging.getLogger()
        level = root.level
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        try:
            application = self.app(photon=photon(SQUARE), valhalla=(503, None), osrm=osrm(CORNER))
            self.ask(application, "Beni Taksim Meydanı'na götür")
            self.call(application)
            self.ask(application, 'burayı ev olarak kaydet', 'nav=1;loc=41.012345,28.912345,5;lage=1')
            self.ask(application, 'eve götür')
            self.call(application, x_nav_loc='41.012345,28.913345,5')
            self.ask(application, 'Vardım')
            fake = application.agent.walk.maps.transport
        finally:
            root.removeHandler(handler)
            root.setLevel(level)
        text = '\n'.join(records)
        self.assertIn('valhalla', text)                          # the failure itself is reported ...
        for private in ('41.0', '28.9', 'Taksim', 'taksim', 'Beyoğlu', 'komoot', TOKEN):
            self.assertNotIn(private, text)                      # ... without where or to what
        self.assertGreaterEqual(len(fake.calls), 5)
        for call in fake.calls:
            self.assertEqual(call['headers'], {'User-Agent': 'REHBER-sunucu/1.0'})
            sent = json.dumps([call['url'], call['payload']])
            for private in (TOKEN, RID, 'blind', 'ev', application.token_key):
                self.assertNotIn(private, sent.replace('level', '').replace('elevator', '').replace('overview', ''))
        keys = {k for c in fake.calls if c['service'] == 'photon' for k in urllib.parse.parse_qs(urllib.parse.urlsplit(c['url']).query)}
        self.assertEqual(keys, {'q', 'lat', 'lon', 'limit'})
        self.assertEqual({k for c in fake.calls if c['payload'] for k in c['payload']}, {'locations', 'costing', 'costing_options', 'directions_options'})

    def test_the_station_server_opens_it_and_the_fair_does_not(self):
        sys.path.insert(0, str(ROOT / 'scripts/hardware'))
        import run_server
        self.assertEqual(run_server.environment({}, TOKEN, Path('/yok'))['REHBER_NAV'], '1')
        self.assertEqual(run_server.environment({'REHBER_NAV': '0'}, TOKEN, Path('/yok'))['REHBER_NAV'], '0')
        self.assertEqual(run_server.environment(run_server.fair({'REHBER_NAV': '1'}), TOKEN, Path('/yok'))['REHBER_NAV'], '0')


if __name__ == '__main__':
    if '--yaz' in sys.argv:
        data, about = golden()
        PACKET.parent.mkdir(exist_ok=True)
        PACKET.write_bytes(data)
        POINTS.write_text(json.dumps(about, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(PACKET, len(data), 'bayt,', about['nokta'], 'nokta')
    else:
        unittest.main()
