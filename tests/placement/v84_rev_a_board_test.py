"""Rev A yerleşim ve iz denemesi: kayıtlı kart, ölçüm okuyucusu ve iz çekici. KiCad gerekmez."""
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'hardware')]
import v84_electronics_budget as budget  # noqa: E402
import v84_rev_a_board as board  # noqa: E402
import v84_rev_a_measure as measure  # noqa: E402

PCB = board.TRIAL / 'rev-a-deneme.kicad_pcb'


def strip(*tracks, vias=()):
    """İki ucunda ped olan küçük sahte kart: ped A.1 (0, 0), ped B.1 (10, 0)."""
    pad = lambda ref, x: {'ref': ref, 'no': '1', 'net': 'N', 'layer': 'F.Cu', 'at': (x, 0.0), 'w': 0.4, 'h': 0.4, 'rot': 0.0, 'poly': []}
    return {'pads': [pad('A', 0.0), pad('B', 10.0)], 'vias': list(vias), 'zones': [],
            'tracks': [{'net': 'N', 'layer': layer, 'w': w, 'a': a, 'b': b} for layer, w, a, b in tracks]}


class Recorded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = measure.read(PCB)
        cls.record = json.loads((board.TRIAL / 'sonuc.json').read_text(encoding='utf-8'))
        cls.g = budget.geometry()
        cls.place = board.load(cls.g, board.TRIAL / 'yerlesim.json')

    def test_record_belongs_to_this_board(self):
        self.assertEqual(hashlib.sha256(PCB.read_bytes()).hexdigest(), self.record['kart_sha256'])
        self.assertEqual(json.loads(json.dumps(measure.measure(PCB))), self.record['saklanan_kart'])

    def test_netlist_is_the_schematic(self):
        """Her bacak karttadır ve şemadaki hatta bağlıdır; fazladan bağlı ped yoktur."""
        want = {(ref, no): net for ref, part in board.load_design().items() for no, net in part['pins'].items() if net}
        self.assertEqual({(p['ref'], p['no']): p['net'] for p in self.data['pads']}, want)

    def test_everything_is_connected_and_apart(self):
        self.assertEqual(measure.unconnected(self.data), {})
        self.assertGreaterEqual(measure.closest(self.data)[0], board.CLEAR)
        self.assertEqual({(z['layer'], z['net']): z['dolu'] for z in self.data['zones']},
                         {('In1.Cu', board.GND): True, **{('In4.Cu', n): True for n in (board.PLANE_3V2, *board.SPLIT)}})
        spots = [v['at'] for v in self.data['vias']]                    # delikler arası en az 0,2 mm (delik çapı 0,15)
        self.assertGreaterEqual(min(math.dist(a, b) for i, a in enumerate(spots) for b in spots[:i]), 0.349)

    def test_peak_current_goes_through_the_plane(self):
        """Ağır pedler en az istenen sayıda geçişle, en çok 1,2 mm ötede düzleme iner; işlemci en kötü izinli anda 3,0 V'un üstünde kalır."""
        self.assertEqual(measure.weak(self.data, board.HEAVY), [])
        far = copy.deepcopy(self.data)                                  # U2'nin pil bacağının yanında tek geçiş kalsın
        pad = next(p for p in far['pads'] if (p['ref'], p['no']) == ('U2', '8'))
        near = [v for v in far['vias'] if v['net'] == pad['net'] and measure.inside(pad, v['at'], 1.2)]
        far['vias'] = [v for v in far['vias'] if v not in near[1:]]
        self.assertEqual(measure.weak(far, board.HEAVY), ['U2.8'])
        order = [z['oncelik'] for z in self.data['zones'] if z['layer'] == 'In4.Cu']
        self.assertEqual(len(set(order)), len(order))                   # eşit öncelikte sınır koşudan koşuya değişiyordu
        supply = self.record['saklanan_kart']['besleme_dusumu']
        self.assertGreater(supply['izlerle_en_dusuk_v'], 3.03)
        shared = [r for r in supply['yollar'] if 'hoparlör' in r['yol']]
        self.assertTrue(shared and shared[0]['dusum_mv'] > 0)           # hoparlörün akımı da aynı bakırdan geçer
        margin = 1000 * (supply['butce_en_dusuk_v'] - supply['sinir_v'])
        self.assertLess(max(r['dusum_mv'] for r in self.record['tohumlar']), margin)    # hiçbir tohum payı bitirmez

    def test_cutoff_table_does_not_promise_too_much(self):
        """Anahtarın 0,60 Ω'u 3,6 V içindir; pil boşken giriş daha düşük, direnç daha yüksektir (veri sayfasındaki iki noktadan uzatma)."""
        self.assertAlmostEqual(measure.switch_ohm(3.6), 0.600, places=6)
        self.assertAlmostEqual(measure.switch_ohm(5.0), 0.465, places=6)
        self.assertAlmostEqual(measure.switch_ohm(3.42), 0.623, places=3)
        supply = self.record['saklanan_kart']['besleme_dusumu']
        table = {r['kesme_v']: r for r in supply['kesme']}
        self.assertEqual(table[budget.RULES['pil_v']]['yalniz_bakir_v'], supply['izlerle_en_dusuk_v'])
        for row in table.values():
            self.assertGreater(row['yalniz_bakir_v'], row['anahtar_dusuk_gerilimde_v'])
            self.assertGreater(row['anahtar_dusuk_gerilimde_v'], row['ayrica_60_derece_v'])
            self.assertGreater(row['ayrica_60_derece_v'], supply['sinir_v'])

    def test_complete_seeds_are_counted_by_every_rule(self):
        """Eksiksiz: çekilmemiş bağlantı, zayıf ped, uzun şarj halkası, KiCad hatası ve ince köprü yok; anten hattı kurala uyuyor. Kalanlar gizlenmez, sayılır."""
        self.assertEqual(len(self.record['tohumlar']), board.RECORD['tohum_sayisi'])
        self.assertEqual((self.record['kurallar_mm']['en_dar_bag_mm'], self.record['kurallar_mm']['anten_hatti_en_cok_mm']), (0.095, 7.0))
        clean = [r['tohum'] for r in self.record['tohumlar'] if not board.errors(r)]
        self.assertEqual(len(clean), self.record['eksiksiz_tohum'])
        self.assertIn(self.record['saklanan_tohum'], clean)

    def test_every_rule_is_counted_alone(self):
        good = {'cekilmemis': 0, 'zayif_ped': [], 'uzun_halka': {}, 'sicaklik_hatti_mm': 3.2, 'drc': {'warning:lib_footprint_issues': 4},
                'anten': {'katman': ['F.Cu'], 'gecis': 0, 'alti_topraksiz_orani': 0.0, 'uzunluk_mm': {'ANT': 3.0, 'ANT_CONN': 4.0}}}
        self.assertEqual(board.errors(good), 0)
        for change in ({'cekilmemis': 1}, {'zayif_ped': ['U2.9']}, {'uzun_halka': {'C204': 6.1}}, {'sicaklik_hatti_mm': 21.3}, {'drc': {'error:clearance': 1}}, {'drc': {'warning:connection_width': 1}}):
            self.assertEqual(board.errors({**good, **change}), 1, change)
        for change in ({'katman': ['B.Cu', 'F.Cu']}, {'gecis': 1}, {'alti_topraksiz_orani': 0.02}, {'uzunluk_mm': {'ANT': 3.0, 'ANT_CONN': 4.1}}):
            self.assertEqual(board.errors({**good, 'anten': {**good['anten'], **change}}), 1, change)

    def test_saved_board_has_the_shortest_sensitive_lines(self):
        """Eksiksiz kartların düşümü birbirine yakın; yalnız düşüme bakan seçim hassas hatları uzun bırakmıştı."""
        clean = [r for r in self.record['tohumlar'] if not board.errors(r)]
        best = min(clean, key=lambda r: (r['hassas_hat_mm'], r['dusum_mv']))
        self.assertEqual(self.record['saklanan_tohum'], best['tohum'])
        self.assertEqual(measure.sensitive(self.data, board.load_design()), best['hassas_hat_mm'])

    def test_a_lone_copper_disc_is_not_the_plane(self):
        """Yabancı düzlemin içinden geçen geçişin çevresinde 0,07 mm²'lik bir halka dolar; akım oradan gitmez."""
        square = lambda s: [(-s, -s), (s, -s), (s, s), (-s, s)]
        data = {'pads': [{'ref': 'U1', 'no': '46', 'net': 'N', 'layer': 'F.Cu', 'at': (0.0, 0.0), 'w': 0.2, 'h': 0.65, 'rot': 0.0, 'poly': []}],
                'vias': [{'net': 'N', 'at': (0.0, 0.0), 'd': 0.3, 'hole': 0.15}], 'tracks': []}
        plane = lambda s: {**data, 'zones': [{'net': 'N', 'layer': 'In4.Cu', 'dolu': True, 'oncelik': 0, 'alan': [square(s)]}]}
        self.assertEqual(measure.weak(plane(0.13), {('U1', '46'): 1}), ['U1.46'])
        self.assertEqual(measure.weak(plane(5.0), {('U1', '46'): 1}), [])

    def test_processor_supply_pins_reach_the_plane(self):
        """46. bacak VSYS parçasının üstünde kalmıştı: kendi 10 µF kondansatörüne bakır boyunca 23 mm."""
        self.assertEqual({k: board.HEAVY.get(k) for k in (('U1', '46'), ('C100', '1'))}, {('U1', '46'): 1, ('C100', '1'): 1})
        self.assertEqual(measure.weak(self.data, board.HEAVY), [])
        self.assertLess(measure.copper_path(self.data, ('C100', '1'), ('U1', '46')), 5.0)

    def test_battery_temperature_lines_stay_short(self):
        """Şarjı sıcakta kesen ölçüm: 142 numaralı kartta 21 mm dolaşıp şarj bobininin hattına paralel gidiyordu."""
        row = next(r for r in self.record['tohumlar'] if r['tohum'] == self.record['saklanan_tohum'])
        self.assertAlmostEqual(measure.length(self.data, 'BAT_NTC') + measure.length(self.data, 'TS_BIAS'), row['sicaklik_hatti_mm'], delta=0.01)
        self.assertLess(row['sicaklik_hatti_mm'], board.NTC_MAX)

    def test_layout_rules_that_were_fixed(self):
        """Bağımsız incelemenin bulduğu üç yer: bakır boyunca ölçülür, düz çizgiyle değil (BQ25628 §11.1; Espressif EPAD ≥ 9 geçiş)."""
        path = lambda a, b: measure.copper_path(self.data, tuple(a.split('.')), tuple(b.split('.')))
        self.assertLess(path('C207.1', 'U2.17') + path('C207.2', 'U2.15'), 1.5)          # PMID halkası
        self.assertLess(path('C204.1', 'U2.18'), 1.5)                                     # VBUS kondansatörü
        self.assertEqual(measure.long_loops(self.data), {})
        self.assertEqual(set(measure.long_loops(self.data, dict.fromkeys(measure.LOOPS, 0.0))), {'C204', 'C207', 'C211'})
        self.assertEqual(measure.LIMITS, {'C207': 1.5, 'C204': 1.5, 'C211': 2.5})
        pad = next(p for p in self.data['pads'] if (p['ref'], p['no']) == ('U1', '57'))
        self.assertGreaterEqual(sum(v['net'] == 'GND' and measure.inside(pad, v['at'], 0.0) for v in self.data['vias']), 9)

    def test_antenna_line_follows_the_rule(self):
        """Espressif: anten hattı dış katmanda, geçişsiz, altı kesintisiz toprak. Bütün kayıtlı tohumlarda sınanır, yalnız saklananda değil."""
        line = measure.antenna(self.data, board.RF_NETS)
        self.assertEqual((line['katman'], line['gecis'], line['iz_mm'], line['alti_topraksiz_orani']), (['F.Cu'], 0, [board.RF_WIDTH], 0.0))
        self.assertLessEqual(sum(line['uzunluk_mm'].values()), board.RF_MAX)
        for row in self.record['tohumlar']:
            self.assertEqual((row['anten']['katman'], row['anten']['gecis'], row['anten']['alti_topraksiz_orani']), (['F.Cu'], 0, 0.0), row['tohum'])

    def test_hooks_of_the_body_have_room(self):
        """Kartı gövdede tutan kanca, dayanak ve baskıların yerinde parça yok (kart-tutucu-denemesi)."""
        sys.path.insert(0, str(ROOT / 'scripts' / 'mechanical'))
        import v84_board_holder as holder
        self.assertEqual(holder.crowded(), [])

    def test_real_paths_are_recorded(self):
        """Kayıt, hâlâ uzun olan yolları da yazar; belgedeki sayılar buradan gelir."""
        rows = self.record['saklanan_kart']['bakir_yolu_mm']
        self.assertEqual(rows, json.loads(json.dumps(measure.paths(self.data))))
        for name in ('C207.1-U2.17', 'C207.2-U2.15', 'C200.1-U2.17', 'C204.1-U2.18', 'C211.2-U3.1', 'C201.1-U2.9', 'Y1.3-U1.53', 'C109.1-Y1.3', 'C108.1-Y1.1', 'L101.1-U1.1'):
            self.assertTrue(0 < rows[name] < 20, name)

    def test_every_capacitor_is_measured_along_copper(self):
        """Yalnız adı yazılı birkaçı ölçülürken C100'ün 23 mm'lik yolu görünmedi. C103 (açılış gecikmesi) hızlı değildir, sınıra girmez."""
        rows = self.record['saklanan_kart']['kondansator_bakir_yolu_mm']
        self.assertEqual(set(rows), set(board.NEAR))
        self.assertLess(max(v for ref, v in rows.items() if ref != 'C103'), 6.5)

    def test_charge_springs_have_their_real_room(self):
        """Yay, üreticinin çizimindeki boyda ve kendi yerindedir; hiçbir parça, körük, kart kenarı ya da taban ona değmez."""
        g, springs = self.g, budget.springs(self.g)
        p, zones = g['pcb'], budget.zones(g)
        self.assertEqual([s['bacak'] for s in springs], ['1', '2', '3'])
        for s, (x_out, y_out) in zip(springs, g['pogo']):
            x0, y0, x1, y1 = s['govde']
            self.assertEqual((round(x1 - x0, 3), round(y1 - y0, 3)), (budget.SPRING['boy'], budget.SPRING['en']))
            self.assertAlmostEqual(min(s['degme'][0] - x0, x1 - s['degme'][0]), budget.SPRING['degme'])
            for size, r in budget.R_I.items():                          # gömülü ped bileğin yayına diktir: iç ucu dışa kayar
                x = math.tan(math.asin(x_out / r)) * (r + p['z0'] - budget.SPRING['calisma'])
                self.assertLess(math.dist(s['degme'], (x, y_out)), 0.2, (s['bacak'], size))
                self.assertGreater(min(p['z0'] - budget.floor_z(g, x, r) for x in (x0, x1)), budget.SPRING['govde_z'] + budget.CLEAR_Z, size)
            self.assertGreaterEqual(min(x0 + p['x'], p['x'] - x1, y0 - p['y0'], p['y1'] - y1), board.EDGE)
            self.assertFalse([z for z in zones if budget.overlap(s['govde'], z[:4]) > 1e-6], s['bacak'])
            yards = {ref: (c['cx'] - c['w'] / 2, c['cy'] - c['h'] / 2, c['cx'] + c['w'] / 2, c['cy'] + c['h'] / 2) for ref, (c, _) in self.place.items() if c['yuz'] == 'B'}
            yards.update({q['bacak']: q['avlu'] for q in springs if q is not s})
            self.assertEqual([ref for ref, r in yards.items() if budget.overlap(s['avlu'], r) > 1e-3], [], s['bacak'])
            pads = sorted((q['at'][0] - board.OX, board.OY - q['at'][1], q['w'], q['h']) for q in self.data['pads'] if (q['ref'], q['no']) == ('J1', s['bacak']))
            want = sorted(((a + c) / 2, (b + d) / 2, c - a, d - b) for a, b, c, d in s['pedler'])
            self.assertEqual([[round(v, 2) for v in q] for q in pads], [[round(v, 2) for v in q] for q in want])

    def test_body_rules_notice_a_part_under_a_spring(self):
        for ref in ('C117', 'R102'):
            place = copy.deepcopy(self.place)
            place[ref][0].update({'yuz': 'B', 'cx': 6.5, 'cy': 4.4})
            self.assertTrue(any('şarj yayı' in e for e in board.check(self.g, None, place)), ref)

    def test_placement_keeps_the_body_rules(self):
        self.assertEqual(board.check(self.g, None, self.place), [])
        self.assertEqual(set(self.place), set(board.load_design()) - {'J1'})

    def test_board_is_the_recorded_placement(self):
        """Simetrik iki bacaklı parçalarda pedlerin ortası avlunun ortasıdır."""
        for ref, (slot, _) in self.place.items():
            pads = [p['at'] for p in self.data['pads'] if p['ref'] == ref]
            if ref[0] in 'RC' and len(pads) == 2:
                x, y = (sum(p[k] for p in pads) / 2 for k in (0, 1))
                self.assertAlmostEqual(x - board.OX, slot['cx'], delta=0.011, msg=ref)
                self.assertAlmostEqual(board.OY - y, slot['cy'], delta=0.011, msg=ref)

    def test_body_rules_notice_a_bad_move(self):
        for ref, change, word in (('C100', {'yuz': 'F', 'cx': 0.0, 'cy': 25.0}, 'FPC payında'), ('U1', {'cx': -4.3}, 'kenar'), ('L1', {'yuz': 'B', 'cx': 0.0, 'cy': 13.5}, 'nabız')):
            place = copy.deepcopy(self.place)
            place[ref][0].update(change)
            self.assertTrue(any(word in e for e in board.check(self.g, None, place)), ref)

    def test_reader_notices_a_broken_board(self):
        cut = copy.deepcopy(self.data)
        cut['tracks'] = [t for t in cut['tracks'] if t['net'] != 'CAM_PCLK']
        self.assertEqual(measure.unconnected(cut), {'CAM_PCLK': 1})
        near = copy.deepcopy(self.data)
        other = next(v for v in near['vias'] if v['net'] != near['vias'][0]['net'])
        other['at'] = near['vias'][0]['at']
        self.assertLess(measure.closest(near)[0], board.CLEAR)


class Resistance(unittest.TestCase):
    def ohm(self, data):
        return measure.resistance(data, 'N', [('A', '1')], [('B', '1')])

    def test_single_strip(self):
        # 10 mm × 0,2 mm × 35 µm bakır = 24,6 mΩ
        self.assertAlmostEqual(self.ohm(strip(('F.Cu', 0.2, (0.0, 0.0), (10.0, 0.0)))), 0.02457, places=5)

    def test_parallel_and_inner_layer(self):
        one = self.ohm(strip(('F.Cu', 0.2, (0.0, 0.0), (10.0, 0.0))))
        loop = strip(('F.Cu', 0.2, (0.0, 0.0), (10.0, 0.0)), ('F.Cu', 0.2, (0.0, 0.0), (0.0, 1.0)), ('F.Cu', 0.2, (0.0, 1.0), (10.0, 1.0)), ('F.Cu', 0.2, (10.0, 1.0), (10.0, 0.0)))
        self.assertAlmostEqual(self.ohm(loop), one * 12 / 22, places=6)    # 10 mm ile 12 mm yan yana
        twice = strip(('F.Cu', 0.2, (0.0, 0.0), (10.0, 0.0)), ('F.Cu', 0.2, (0.0, 0.0), (5.0, 0.0)), ('F.Cu', 0.2, (10.0, 0.0), (5.0, 0.0)))
        self.assertAlmostEqual(self.ohm(twice), one, places=6)              # üst üste çizilen iz tek bakırdır
        vias = [{'net': 'N', 'at': (x, 0.0), 'd': 0.3, 'hole': 0.15} for x in (0.0, 10.0)]
        # iç katman bakırı yarı kalınlıkta: 49,14 mΩ; iki geçişin her biri 1,62 mΩ
        self.assertAlmostEqual(self.ohm(strip(('In2.Cu', 0.2, (0.0, 0.0), (10.0, 0.0)), vias=vias)), 0.05239, places=5)

    def test_shifted_tracks_are_not_counted_twice(self):
        """0,05 mm kaymış iki 0,3 mm iz tek 0,35 mm bakırdır; iki ayrı iz sayılırsa direnç yarıya yakın görünür."""
        want = measure.RHO * 10e-3 / (0.35e-3 * 35e-6)
        both = strip(('F.Cu', 0.3, (0.0, 0.0), (10.0, 0.0)), ('F.Cu', 0.3, (0.0, 0.05), (10.0, 0.05)))
        self.assertAlmostEqual(self.ohm(both) / want, 1.0, delta=0.02)
        inside = strip(('F.Cu', 0.3, (0.0, 0.0), (10.0, 0.0)), ('F.Cu', 0.1, (0.0, 0.05), (10.0, 0.05)))
        self.assertAlmostEqual(self.ohm(inside) / (measure.RHO * 10e-3 / (0.3e-3 * 35e-6)), 1.0, delta=0.02)
        apart = strip(('F.Cu', 0.1, (0.0, -0.1), (10.0, -0.1)), ('F.Cu', 0.1, (0.0, 0.1), (10.0, 0.1)))
        self.assertAlmostEqual(self.ohm(apart) / (measure.RHO * 10e-3 / (0.2e-3 * 35e-6)), 1.0, delta=0.02)

    def test_two_loads_share_the_first_part_of_the_road(self):
        fork = strip(('F.Cu', 0.2, (0.0, 0.0), (10.0, 0.0)), ('F.Cu', 0.2, (4.0, 0.0), (4.0, 7.0)))
        fork['pads'].append({**fork['pads'][0], 'ref': 'C', 'at': (4.0, 7.0)})
        self.assertAlmostEqual(measure.common(fork, 'N', ('A', '1'), ('B', '1'), ('C', '1')), 0.4 * 0.02457, places=5)

    def test_track_crossing_a_pad_without_ending_in_it(self):
        self.assertEqual(measure.unconnected(strip(('F.Cu', 0.1, (-1.0, 0.0), (11.0, 0.0)))), {})
        self.assertEqual(measure.unconnected(strip(('F.Cu', 0.1, (-1.0, 0.0), (9.0, 0.0)))), {'N': 1})


def sheet(*areas, a=(12.5, 15.0), b=(17.5, 15.0)):
    """İç katmanda bakır alan(lar) ve iki geçiş; pedler geçişlerin üstünde."""
    data = strip(vias=[{'net': 'N', 'at': p, 'd': 0.3, 'hole': 0.15} for p in (a, b)])
    data['pads'][0]['at'], data['pads'][1]['at'] = a, b
    data['zones'] = [{'net': 'N', 'layer': 'In4.Cu', 'dolu': True, 'alan': [list(p) for p in areas]}]
    return data


class Sheet(unittest.TestCase):
    BARREL = 2 * 1.622e-3                               # iki geçişin kaplaması

    def ohm(self, data):
        return measure.resistance(data, 'N', [('A', '1')], [('B', '1')]) - self.BARREL

    def test_wide_sheet_follows_the_formula(self):
        """Geniş levhada iki delik arası: ρ/(π·t) · ln(uzaklık / delik yarıçapı). Delik ızgaranın neresine düşerse düşsün direnç az gösterilmez."""
        square = [(5.0, 5.0), (25.0, 5.0), (25.0, 25.0), (5.0, 25.0)]
        want = measure.RHO / (math.pi * measure.INNER) * math.log(5.0 / 0.075)
        for shift in (0.0, 0.025, 0.05, 0.075):
            a, b = (12.5 + shift, 15.0 + shift), (17.5 + shift, 15.0 + shift)
            ratio = self.ohm(sheet(square, a=a, b=b)) / want
            self.assertTrue(1.0 <= ratio <= 1.35, (shift, ratio))

    def test_narrow_strip_counts_squares(self):
        """Dar şeritte kare sayısı, artı akımın iki deliğe daralması."""
        band = [(12.4, 14.75), (17.6, 14.75), (17.6, 15.25), (12.4, 15.25)]
        want = measure.RHO / measure.INNER * (4.5 / 0.5 + 2 / (2 * math.pi) * math.log(0.25 / 0.075))
        self.assertAlmostEqual(self.ohm(sheet(band)) / want, 1.0, delta=0.12)

    def test_hole_in_the_sheet_costs(self):
        """KiCad deliği dış çizgiye ince bir yarıkla bağlar; yarık bakırı kesmez, delik keser."""
        band = [(12.0, 14.0), (18.0, 14.0), (18.0, 16.0), (12.0, 16.0)]
        holed = [(12.0, 14.0), (15.0, 14.0), (15.0, 14.4), (14.0, 14.4), (14.0, 15.6), (16.0, 15.6), (16.0, 14.4), (15.0, 14.4), (15.0, 14.0), (18.0, 14.0), (18.0, 16.0), (12.0, 16.0)]
        self.assertGreater(self.ohm(sheet(holed)), 1.4 * self.ohm(sheet(band)))
        self.assertEqual(measure.unconnected(sheet(holed)), {})

    def test_split_sheet_is_not_connected(self):
        left, right = [(12.0, 14.0), (14.9, 14.0), (14.9, 16.0), (12.0, 16.0)], [(15.1, 14.0), (18.0, 14.0), (18.0, 16.0), (15.1, 16.0)]
        self.assertEqual(measure.unconnected(sheet(left, right)), {'N': 1})
        self.assertEqual(measure.unconnected(sheet(left)), {'N': 1})


@unittest.skipUnless(shutil.which('g++'), 'g++ yok')
class Router(unittest.TestCase):
    W = 61

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.exe = board.build_router(cls.tmp.name)

    def solve(self, nets, wall=(), owner=None):
        """nets: [(katman, x, y)] listeleri; wall: her katmanda kapalı hücreler; owner(x, y): düzlemin orada kimin olduğu.

        {hat: (çekilemeyen, yollar)}; owner verilirse hatlar bölünmüş düzleme iner ve geçişler de döner."""
        w, layers, reach = self.W, 4, 4.05
        maps = [[0] * (w * w) for _ in range(2 * layers + 1)]
        for m in maps:
            for x, y in wall:
                m[y * w + x] = -1
        out = [struct.pack('<5if', w, w, layers, len(nets), 2, 10.0), struct.pack('<9f', *([reach] * 9))]
        out += [struct.pack(f'<{w * w}h', *m) for m in maps]
        out.append(struct.pack(f'<{w * w}h', *(owner(x, y) if owner else 0 for y in range(w) for x in range(w))))
        for ends in nets:
            out.append(struct.pack('<4i', 0, 2 if owner else 0, 0, len(ends)))
            for layer, x, y, *more in ends:             # more: aynı pedin öbür hücreleri
                cells = [(x, y), *more]
                out.append(struct.pack(f'<{3 + len(cells)}i', layer, int(bool(owner)), len(cells), *(b * w + a for a, b in cells)))
        src, dst = Path(self.tmp.name) / 'a', Path(self.tmp.name) / 'b'
        src.write_bytes(b''.join(out))
        subprocess.run([str(self.exe), str(src), str(dst), '60', '1'], check=True, capture_output=True)
        found, net = {}, 0
        for line in dst.read_text().splitlines():
            word, *rest = line.split()
            if word == 'hat':
                net = int(rest[0])
                found[net] = (int(rest[1]), []) if not owner else (int(rest[1]), [], [])
            elif word == 'yol':
                found[net][1].append([tuple(map(int, s.split(','))) for s in rest])
            elif word == 'gecis' and owner:
                found[net][2].append(tuple(map(int, rest[0].split(','))))
        return found

    def test_crossing_nets_change_layer(self):
        found = self.solve([[(0, 5, 30), (0, 55, 30)], [(0, 30, 5), (0, 30, 55)]])
        self.assertEqual([found[n][0] for n in (1, 2)], [0, 0])
        a, b = ([c for path in found[n][1] for c in path] for n in (1, 2))
        self.assertTrue(all(p[0] != q[0] or (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 >= 16 for p in a for q in b))
        self.assertGreater(len({p[0] for p in a + b}), 1)

    def test_one_lane_carries_one_net(self):
        """Bütün katmanlarda tek izlik geçit: iki hattan biri çekilmemiş sayılır, üst üste çizilmez."""
        wall = [(x, y) for x in range(28, 33) for y in range(self.W) if not 29 <= y <= 31]
        nets = [[(0, 5, y), (0, 55, y)] for y in (10, 20, 30, 40, 50)]
        found = self.solve(nets, wall=wall)
        self.assertEqual(sum(f for f, _ in found.values()), 1)          # 4 katman, 5 hat
        cells = [(n, c) for n, (_, paths) in found.items() for path in paths for c in path]
        self.assertTrue(all(p[0] != q[0] or (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 >= 16 for m, p in cells for n, q in cells if m < n))

    def test_track_starts_from_the_allowed_part_of_a_pad(self):
        """Pedin bir köşesi komşu pede fazla yakınsa iz oradan değil, pedin uygun hücresinden çıkar."""
        found = self.solve([[(0, 30, 30, (30, 31)), (0, 30, 5)]], wall=[(30, 30)])
        self.assertEqual(found[1][0], 0)
        self.assertNotIn((0, 30, 30), found[1][1][0])

    def test_split_plane_is_entered_only_in_its_own_part(self):
        found = self.solve([[(0, 10, 30)], [(3, 50, 30)]], owner=lambda x, y: 1 if x >= 40 else 2 if x <= 20 else 0)
        self.assertEqual([found[n][0] for n in (1, 2)], [0, 0])
        self.assertGreaterEqual(found[1][2][-1][0], 40)
        self.assertLessEqual(found[2][2][-1][0], 20)
        twice = self.solve([[(0, 10, 30), (0, 10, 30)]], owner=lambda x, y: 1)[1][2]
        self.assertEqual(len(twice), 2)                                 # ağır akım: aynı pedden iki ayrı geçiş
        self.assertGreaterEqual(math.dist(*twice), 7)
        found = self.solve([[(0, 10, 30)]], owner=lambda x, y: 0)
        self.assertEqual(found[1][0], 1)                                # düzlemde payı yok: çekilmemiş sayılır

    def test_walled_pad_is_reported_not_drawn(self):
        ring = [(x, y) for x in range(25, 36) for y in range(25, 36) if max(abs(x - 30), abs(y - 30)) >= 4]
        found = self.solve([[(0, 30, 30), (0, 55, 30)]], wall=ring)
        self.assertEqual(found[1], (1, []))


class CopperPath(unittest.TestCase):
    """Kondansatörün yakınlığı düz çizgiyle değil, akımın gerçekten gittiği bakırla ölçülür."""
    PAD = {'w': 0.4, 'h': 0.4, 'rot': 0.0, 'poly': []}

    def board(self, tracks=(), vias=(), zones=()):
        pads = [{'ref': 'C1', 'no': '1', 'net': 'N', 'layer': 'F.Cu', 'at': (0.0, 0.0), **self.PAD}, {'ref': 'U1', 'no': '7', 'net': 'N', 'layer': 'F.Cu', 'at': (1.0, 0.0), **self.PAD}]
        return {'pads': pads, 'tracks': [{'net': 'N', 'layer': layer, 'w': 0.1, 'a': a, 'b': b} for layer, a, b in tracks],
                'vias': [{'net': 'N', 'at': at, 'd': 0.3, 'hole': 0.15} for at in vias], 'zones': list(zones)}

    def path(self, **kw):
        return measure.copper_path(self.board(**kw), ('C1', '1'), ('U1', '7'))

    def test_detour_counts_in_full(self):
        self.assertAlmostEqual(self.path(tracks=[('F.Cu', (0, 0), (0, 3)), ('F.Cu', (0, 3), (1, 3)), ('F.Cu', (1, 3), (1, 0))]), 7.0, delta=1e-6)

    def test_joins_in_the_middle_of_a_track(self):
        """İz, başka bir izin ortasına bağlanabilir; kısa yol seçilir."""
        self.assertAlmostEqual(self.path(tracks=[('F.Cu', (0, 0), (0, 3)), ('F.Cu', (0, 1), (1, 1)), ('F.Cu', (1, 3), (1, 0))]), 3.0, delta=1e-6)

    def test_track_crossing_a_pad_touches_it(self):
        """İz pedin üstünden geçip ucu dışarıda bitebilir; C104 bu yüzden dört tohumda "kopuk" görünmüştü."""
        self.assertAlmostEqual(self.path(tracks=[('F.Cu', (-1, 0), (1, 0))]), 1.0, delta=1e-6)
        self.assertAlmostEqual(self.path(tracks=[('F.Cu', (-1, 0.1), (1, 0.1)), ('F.Cu', (1, 0.1), (1, 0))]), 1.2, delta=1e-6)
        self.assertEqual(self.path(tracks=[('F.Cu', (-1, 2), (1, 2)), ('F.Cu', (1, 2), (1, 0))]), math.inf)

    def test_plane_is_a_straight_line_between_vias(self):
        plane = {'net': 'N', 'layer': 'In1.Cu', 'dolu': True, 'oncelik': 0, 'alan': [[(-9, -9), (9, -9), (9, 9), (-9, 9)]]}
        tracks = [('F.Cu', (0, 0), (0, 2)), ('F.Cu', (1, 0), (1, 2))]
        self.assertAlmostEqual(self.path(tracks=tracks, vias=[(0, 2), (1, 2)], zones=[plane]), 5.0, delta=1e-6)
        self.assertEqual(self.path(tracks=tracks, vias=[(0, 2), (1, 2)]), math.inf)                    # düzlem yoksa bağ da yok

    def test_layers_meet_only_at_vias(self):
        crossing = [('F.Cu', (0, 0), (0, 2)), ('B.Cu', (0, 2), (1, 2)), ('F.Cu', (1, 2), (1, 0))]
        self.assertEqual(self.path(tracks=crossing), math.inf)
        self.assertAlmostEqual(self.path(tracks=crossing, vias=[(0, 2), (1, 2)]), 5.0, delta=1e-6)


class Stitches(unittest.TestCase):
    """İşlemcinin toprak pedine sonradan eklenen geçişler (Espressif: en az 9)."""
    def board(self):
        big = {'ref': 'U1', 'no': '57', 'net': 'GND', 'layer': 'F.Cu', 'at': (0.0, 0.0), 'w': 5.0, 'h': 5.0, 'rot': 0.0, 'poly': []}
        under = {'ref': 'C9', 'no': '1', 'net': 'N', 'layer': 'B.Cu', 'at': (1.0, 1.0), 'w': 1.0, 'h': 0.6, 'rot': 0.0, 'poly': []}
        return {'pads': [big, under], 'zones': [], 'vias': [{'net': 'GND', 'at': (-2.0, -2.0), 'd': 0.3, 'hole': 0.15}],
                'tracks': [{'net': 'N', 'layer': 'In2.Cu', 'w': 0.1, 'a': (-3.0, 0.0), 'b': (3.0, 0.0)}]}

    def test_points_keep_the_clearance(self):
        data = self.board()
        points = measure.stitches(data, ('U1', '57'))
        self.assertGreaterEqual(len(points), 12)
        for i, q in enumerate(points):
            self.assertTrue(abs(q[0]) <= 2.35 and abs(q[1]) <= 2.35, q)                       # geçiş pedin içinde kalır
            self.assertGreaterEqual(abs(q[1]), 0.05 + board.CLEAR + board.VIA_D / 2 - 1e-9)      # iç katmandaki yabancı iz
            dx, dy = max(abs(q[0] - 1.0) - 0.5, 0), max(abs(q[1] - 1.0) - 0.3, 0)
            self.assertGreaterEqual(math.hypot(dx, dy), board.CLEAR + board.VIA_D / 2 - 1e-9)    # öbür yüzdeki yabancı ped
            for other in [*points[:i], (-2.0, -2.0)]:
                self.assertGreaterEqual(math.dist(q, other), 0.8 - 1e-9)

    def test_no_room_means_no_via(self):
        data = self.board()
        data['tracks'] = [{'net': 'N', 'layer': 'In3.Cu', 'w': 0.1, 'a': (-3.0, y / 5), 'b': (3.0, y / 5)} for y in range(-15, 16)]
        self.assertEqual(measure.stitches(data, ('U1', '57')), [])


if __name__ == '__main__':
    unittest.main()
