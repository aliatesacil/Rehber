"""Rev A kart denemesinin v84 gövdesiyle çakışma ölçümü: kutular, paylaştırma ve kaydın güncelliği. OpenSCAD gerekmez.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/v84_rev_a_body_test.py
"""
import copy
import json
import math
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'hardware')]
import v84_electronics_budget as budget  # noqa: E402
import v84_rev_a_board as board  # noqa: E402
import v84_rev_a_body as body  # noqa: E402

# SCAD'de komşu olmayan modüller: çizim yardımcıları, boşluklar, ölçüm bölgeleri ve başka modülün içinde duranlar
NOT_NEIGHBOURS = set('''at_arc at_ref axis_cyl section2d slice outer_hull skin_body strap_recess strap_guard side_frame cam_frame facet_cut
    facet_cavity_limit cam_opening shutter_groove rrect_c window_pocket fov_cone led_opening led_dif2d led_diffuser_pocket
    optical_baffle_keepout pcb top_ics bottom_ics grille2d speaker_seat mic_seats vent_seat disc_pockets island_open island_flush
    key_frame key_rrect band key_prism key_openings pod_outer cavity shell lip_band vent_grooves proximal_orientation_cue inner_seats
    optic_pockets disc_pockets_floor speaker_grille mic_ports vent_port seal_parts rigid_shell bodies_A maket_body'''.split())


SPRINGS = {'J1.1', 'J1.2', 'J1.3'}


def faces(box):
    """Kutunun 12 üçgeni, dışa dönük."""
    x0, y0, z0, x1, y1, z1 = box
    p = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return np.array([p[[q[0], q[i], q[i + 1]]] for q in quads for i in (1, 2)])


class Boxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boxes = body.boxes()
        cls.rows = {r['ref']: r for r in json.loads(body.PLACED.read_text(encoding='utf-8'))['parcalar']}

    def test_every_part_has_one_box(self):
        self.assertEqual(len(self.rows), 112)
        self.assertEqual(set(self.boxes), set(self.rows) | SPRINGS | {'kart', 'M1'})
        self.assertEqual(set(self.rows) | {'J1'}, set(board.load_design()))    # J1: üç yay

    def test_box_sits_inside_the_placed_courtyard(self):
        """Kart dosyasından okunan kutu, yerlesim.json'daki avlunun içinde ve ortasına yakındır."""
        for ref, row in self.rows.items():
            x0, y0, z0, x1, y1, z1 = self.boxes[ref]['kutu']
            self.assertLessEqual(max(row['x'] - row['w'] / 2 - x0, x1 - row['x'] - row['w'] / 2,
                                     row['y'] - row['h'] / 2 - y0, y1 - row['y'] - row['h'] / 2), 1e-3, ref)
            self.assertLess(math.hypot((x0 + x1) / 2 - row['x'], (y0 + y1) / 2 - row['y']), 0.9, ref)
            self.assertEqual((z0, z1)[row['yuz'] == 'B'], {'F': 3.4, 'B': 2.6}[row['yuz']], ref)

    def test_known_sizes(self):
        """Elle bilinen ölçüler: dönüş, yüz ve ped payı doğru mu?"""
        for ref, want in {'L1': (3.35, 3.65, 1.2), 'J4': (13.7, 4.0, 1.2), 'U8': (2.0, 2.0, 0.7), 'U9': (2.9, 3.6, 1.45), 'LS1': (5.5, 12.0, 3.0), 'MK1': (2.65, 3.5, 1.1),
                          'TP1': (1.0, 1.0, 0.05), 'kart': (16.6, 24.4, 0.8), 'J1.1': (3.5, 1.5, 1.15), 'J1.2': (3.5, 1.5, 1.15), 'J1.3': (3.5, 1.5, 1.15), 'M1': (7.1, 7.1, 2.1)}.items():
            b = self.boxes[ref]['kutu']
            for i, v in enumerate(want):
                self.assertAlmostEqual(b[i + 3] - b[i], v, places=3, msg=ref)
        size = lambda ref: [round(self.boxes[ref]['kutu'][i + 3] - self.boxes[ref]['kutu'][i], 2) for i in (0, 1)]
        for ref in ('C100', 'C200', 'C201', 'C203'):                            # 0603: uzun kenar yerleşimdeki yönde
            self.assertEqual(size(ref), [2.45, 0.95] if self.rows[ref]['w'] > self.rows[ref]['h'] else [0.95, 2.45], ref)
        self.assertGreaterEqual(size('U1')[0], 7.0)                             # gövde 7 × 7, bacak pedleri biraz dışarı taşar
        self.assertLess(size('U1')[0], self.rows['U1']['w'])
        low = self.boxes['J5']['kutu']
        self.assertAlmostEqual(self.rows['J5']['y'] + self.rows['J5']['h'] / 2 - low[4], 0.325, places=2)
        self.assertAlmostEqual(low[4] - low[1], 4.25, places=2)                 # konnektör ve kablo çıkışı

    def test_board_is_the_drawn_board(self):
        p = budget.geometry()['pcb']
        self.assertEqual(self.boxes['kart']['kutu'], [-p['x'], p['y0'], p['z0'], p['x'], p['y1'], round(p['z0'] + p['t'], 4)])

    def test_height_is_not_below_the_chosen_part(self):
        """Seçilen parçanın belgedeki en çok yüksekliği kutudan büyük olamaz."""
        chosen = json.loads((budget.OUT / 'parca-secimi.json').read_text(encoding='utf-8'))['parcalar'].values()
        for part in chosen:
            for ref in part['ref'] if 'yukseklik_en_cok_mm' in part else ():
                b = self.boxes[ref]['kutu']
                self.assertGreaterEqual(b[5] - b[2] + 1e-6, part['yukseklik_en_cok_mm'], ref)

    def test_parts_do_not_touch_each_other(self):
        items = {ref: b['kutu'] for ref, b in self.boxes.items()}
        self.assertEqual(body.between(items), [])
        items['R100'] = items['L1']
        self.assertIn(('L1', 'R100'), [(a, b) for a, b, _ in body.between(items)])
        self.assertIn(('L1', 'kart'), [(a, b) for a, b, _ in body.between({**items, 'L1': [v - 0.1 for v in items['L1']]})])


class Sharing(unittest.TestCase):
    ITEMS = {'A': [0, 0, 0, 2, 2, 1], 'B': [3, 0, 0, 4, 1, 1], 'C': [1, 1, 0, 3.5, 3, 1]}    # C, A ve B'ye girer

    def shifted(self, *cuts):
        where = {ref: (dx, dy) for dx, dy, group in body.layout(self.ITEMS) for ref in group}
        return np.concatenate([faces([v + (*where[ref], 0)[i % 3] for i, v in enumerate(box)]) for ref, box in cuts])

    def test_overlapping_boxes_are_measured_apart(self):
        groups = body.spread(self.ITEMS)
        self.assertEqual(sorted(map(sorted, groups)), [['A', 'B'], ['C']])

    def test_volume_goes_to_its_own_box(self):
        got = body.share(self.shifted(('A', [0, 0, 0, 1, 1, 0.5]), ('B', [3, 0, 0, 4, 1, 1]), ('C', [1, 1, 0, 1.5, 2, 1])), self.ITEMS)
        self.assertEqual({k: round(v, 6) for k, v in got.items()}, {'A': 0.5, 'B': 1.0, 'C': 0.5})

    def test_open_or_stray_surface_is_an_error(self):
        whole = self.shifted(('A', [0, 0, 0, 1, 1, 0.5]))
        with self.assertRaises(RuntimeError):
            body.share(whole[2:], self.ITEMS)
        with self.assertRaises(RuntimeError):
            body.share(whole + 12.0, self.ITEMS)


class Neighbours(unittest.TestCase):
    def test_every_solid_in_the_body_is_a_neighbour(self):
        """SCAD'e yeni bir parça eklenirse ya komşu olur ya da neden olmadığı yazılır."""
        modules = set(re.findall(r'^\s*module (\w+)\(', budget.SCAD.read_text(encoding='utf-8'), re.M))
        used = set(re.findall(r'(\w+)\(', ' '.join(code for code, _ in body.SHAPES.values())))
        self.assertEqual(modules - used, NOT_NEIGHBOURS)
        self.assertLessEqual(used, modules)
        self.assertLessEqual(set(re.findall(r'(\w+)\(', body.flex.BODY)) - {'rigid_shell'}, used)

    def test_microphones_and_motor_come_from_the_drawing(self):
        around = body.neighbours()
        self.assertEqual(around['mikrofonlar'].count('cube([2.65, 3.5, 1.1])'), 2)
        self.assertIn('cylinder(d = 7.0, h = 2.0)', around['titresim_motoru'])
        self.assertEqual(set(around), set(body.SHAPES) | {'mikrofonlar', 'titresim_motoru', 'kamera_esnek_devresi'})


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(body.RESULT.read_text(encoding='utf-8'))

    def test_record_is_current(self):
        self.assertEqual(body.stale(self.record), [])

    def test_stale_record_is_noticed(self):
        for change in (lambda r: r['girdi'].update(govde_sha256='0'), lambda r: r['kutular']['U1']['kutu'].__setitem__(0, -9.0),
                       lambda r: r['bedenler']['XL'].pop('piller'), lambda r: r['sinama'].pop(),
                       lambda r: r['cakismalar'].append({'beden': 'M', 'parca': 'U1', 'komsu': 'piller', 'mm3': 1.0}) or r.update(sonuc='ÇAKIŞMA YOK')):
            old = copy.deepcopy(self.record)
            change(old)
            self.assertNotEqual(body.stale(old), [])

    def test_all_sizes_and_neighbours_are_measured(self):
        self.assertEqual(list(self.record['bedenler']), ['3XS', 'XXS', 'XS', 'S', 'M', 'L', 'XL'])
        for size, row in self.record['bedenler'].items():
            self.assertEqual(set(row), set(body.neighbours()), size)
        self.assertEqual(self.record['parca_sayisi'], 115)                      # 112 parça ve üç yay
        self.assertEqual(set(self.record['kutular']), set(body.boxes()))

    def test_totals_match_the_collision_list(self):
        """Tablodaki sıfırdan büyük her hacim çakışma listesinde parça adıyla durur."""
        for size, row in self.record['bedenler'].items():
            for name, volume in row.items():
                hits = [c for c in self.record['cakismalar'] if (c['beden'], c['komsu']) == (size, name)]
                self.assertAlmostEqual(sum(c['mm3'] for c in hits), volume['parcalar_mm3'] + volume['kart_mm3'], delta=0.002, msg=(size, name))
                self.assertFalse(any((c['parca'], name) in body.SAME for c in hits))

    def test_same_part_overlaps_are_listed_apart(self):
        """Gövdedeki hoparlör ve mikrofonlar kartınkiyle aynı yerde: kesişim, parçanın bütün hacmidir."""
        for size in budget.R_I:
            same = {r['parca']: r['mm3'] for r in self.record['ayni_parca_hacimleri'] if r['beden'] == size}
            self.assertAlmostEqual(same['LS1'], 5.5 * 12.0 * 3.0, delta=0.05)
            for ref in ('MK1', 'MK2'):
                self.assertAlmostEqual(same[ref], 2.65 * 3.5 * 1.1, delta=0.01)

    def test_flex_tail_overlaps_only_the_mouth(self):
        """J4 kutusunun ağızdan ileri uzanan 0,35 mm'si × uç genişliği × takviye kalınlığı; fazlası çakışma olurdu."""
        conn, box = body.flex.board_connector(), body.boxes()['J4']['kutu']
        want = (box[4] - conn['agiz_y']) * body.flex.TAIL_W * body.flex.STIFF_T
        for row in self.record['ayni_parca_hacimleri']:
            if row['parca'] == 'J4':
                self.assertAlmostEqual(row['mm3'], want, delta=0.03)

    def test_places_closer_than_the_rule_are_explained(self):
        for pair, row in self.record['payli_kesisimler_mm3'].items():
            self.assertEqual(row['neden'], body.CLOSE.get(tuple(pair.split(' / '))), pair)

    def test_board_probe_pushes_into_the_board(self):
        """"Karta batık" sınaması parçayı bulunduğu yüzden karta iter; parça yüz değiştirince boşa kaymasın."""
        row = next(p for p in body.probes() if 'karta 0,30 mm batık' in p[0])
        box, card = body.probe_items(row[2], row[3])[row[2]], body.boxes()['kart']['kutu']
        self.assertAlmostEqual(min(box[5], card[5]) - max(box[2], card[2]), 0.30, delta=0.001)

    def test_notes_can_be_refreshed_without_measuring_again(self):
        """Yalnız açıklama metni değiştiyse ölçüm aynı girdilere aittir; girdi değiştiyse metin tazelenemez."""
        old = copy.deepcopy(self.record)
        old['cizimde_yok'] = ['eski not']
        self.assertEqual(body.stale(old), ['cizimde_yok'])
        self.assertEqual(body.refresh(old), self.record)
        for change in (lambda r: r['girdi'].update(olcum_sha256='0'), lambda r: r['kutular'].pop('U1'), lambda r: r['sinama'].pop()):
            bad = copy.deepcopy(old)
            change(bad)
            with self.assertRaises(ValueError):
                body.refresh(bad)

    def test_unmeasured_things_are_named(self):
        text = ' '.join(self.record['cizimde_yok'])
        for word in ('nRF9151', 'eSIM', 'kartı gövdede tutan', 'basılı tuş', 'mahremiyet kapağı'):
            self.assertIn(word, text)

    def test_missed_probe_spoils_the_verdict(self):
        """Bilerek bozulan bir yer bulunmadıysa ölçüme güvenilmez: sonuç "çakışma yok" diyemez."""
        good = json.loads(json.dumps(self.record))
        for p in good['sinama']:
            p['bulunan_mm3'] = {p['parca']: p['beklenen_mm3'] or 1.0}
        self.assertTrue(body.verdict(good).startswith('ÇAKIŞMA YOK'))
        for broken in ({}, {'U9': 1.0}, {good['sinama'][0]['parca']: good['sinama'][0]['beklenen_mm3'] / 2}):
            data = json.loads(json.dumps(good))
            data['sinama'][0]['bulunan_mm3'] = broken
            self.assertTrue(body.verdict(data).startswith('ÖLÇÜM GEÇERSİZ'), broken)
        self.assertTrue(body.verdict({**good, 'sinama': []}).startswith('ÖLÇÜM GEÇERSİZ'))

    def test_measurement_catches_a_collision(self):
        """OpenSCAD ile bilerek bozulan yerler: her biri bulunur, doğru parçaya yazılır, bilinen hacim tutar."""
        self.assertGreaterEqual(len(self.record['sinama']), 5)
        for row in self.record['sinama']:
            self.assertEqual(list(row['bulunan_mm3']), [row['parca']], row['ne'])
            self.assertGreater(row['bulunan_mm3'][row['parca']], 0.0, row['ne'])
            if row['beklenen_mm3'] is not None:
                self.assertAlmostEqual(row['bulunan_mm3'][row['parca']], row['beklenen_mm3'], delta=0.005, msg=row['ne'])
        self.assertGreaterEqual(sum(row['beklenen_mm3'] is not None for row in self.record['sinama']), 2)


if __name__ == '__main__':
    unittest.main()
