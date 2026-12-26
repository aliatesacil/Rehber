#!/usr/bin/env python3
"""v13'ün arka kapağının levha hesabı: bilinen çözüme oturuyor mu, kayıt bugünkü çizime mi ait, tutmayan cep çizilmemiş mi? Hesap deney değildir."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402
import v13_plate as plate  # noqa: E402
import v13_water as water  # noqa: E402


class PlateTest(unittest.TestCase):
    def setUp(self):
        self.d, self.su = fit.load(), water.load()
        self.r = json.loads(plate.OUT.read_text(encoding='utf-8'))

    def test_a_plain_plate_gives_the_known_series(self):
        a, b, t, q = 55.4, 36.0, 1.6, 0.0157
        p = plate.plate(a, b, t, (), 14)
        rigid, sag, mx, my = t ** 3 / (12 * (1 - plate.NU ** 2)), 0.0, 0.0, 0.0
        for m in range(1, 60, 2):                                                             # Navier'in çift sinüs dizisi, ortada
            for n in range(1, 60, 2):
                k = 16 * q / (math.pi ** 6 * m * n * ((m / a) ** 2 + (n / b) ** 2) ** 2) * (-1) ** ((m + n) // 2 - 1)
                sag += k / rigid
                mx += k * math.pi ** 2 * ((m / a) ** 2 + plate.NU * (n / b) ** 2)
                my += k * math.pi ** 2 * ((n / b) ** 2 + plate.NU * (m / a) ** 2)
        c = p.press((0, 0, a, b, q))
        self.assertAlmostEqual(p.sag(c, a / 2, b / 2) / sag, 1, delta=0.002)
        self.assertAlmostEqual(p.stress(c, a / 2, b / 2) / (6 * max(mx, my) / t ** 2), 1, delta=0.01)
        self.assertAlmostEqual(p.stress(p.press((0, 0, a, b, 2 * q)), 20, 10), 2 * p.stress(c, 20, 10), places=9)

    def test_a_pocket_weakens_the_plate_where_it_is(self):
        full = plate.plate(55.4, 36.0, 0.8, (), 10)
        cut = plate.plate(55.4, 36.0, 1.6, ((0, 0, 55.4, 36.0, 0.8),), 10)                      # her yeri oyulan kapak, ince kapaktır
        load = (0, 0, 55.4, 36.0, 0.0157)
        self.assertAlmostEqual(full.sag(full.press(load), 20, 10), cut.sag(cut.press(load), 20, 10), places=6)
        box, sags = plate.cuts()['yer'], []
        for deep in (0.0, 0.5, 0.8):
            p = plate.back(plate.with_pocket(self.d, box, deep), 14)
            sags.append(p.worst(p.press(load), 4.0)[:2])
        self.assertEqual(sags, sorted(sags))

    def test_the_record_belongs_to_this_drawing_and_has_no_error(self):
        self.assertEqual(plate.errors(self.r, self.d, self.su), [])
        other = copy.deepcopy(self.d)
        other['taban_mm'] = 1.5
        self.assertTrue(plate.errors(self.r, other, self.su))
        for wet, name in ((True, 'su'), (False, 'parmak')):
            q = self.r['bugunku'][name]
            again = plate.case(self.d, self.su, self.su['govde']['e_mpa'], wet, q['parmak'], 18)     # daha kısa diziyle, kaydedilen en kötü yerde
            self.assertAlmostEqual(again['gerilme_mpa'] / q['gerilme_mpa'], 1, delta=0.1)
            self.assertAlmostEqual(again['cokme_mm'], q['cokme_mm'], delta=0.02)

    def test_a_weak_or_soft_resin_is_refused(self):
        strong = copy.deepcopy(self.su)
        strong['recineler'][-1]['uygun'] = True                                                # ELEGOO Standard'a "uygun" denirse
        record = {**self.r, 'imza': plate.fingerprint(self.d, strong, plate.cuts())}
        self.assertTrue(any('ELEGOO' in e for e in plate.errors(record, self.d, strong)))
        weak = copy.deepcopy(self.su)
        weak['govde']['egilme_dayanimi_mpa'] = 30
        record = {**self.r, 'imza': plate.fingerprint(self.d, weak, plate.cuts())}
        self.assertTrue(any('üçte biri' in e for e in plate.errors(record, self.d, weak)))

    def test_a_pocket_that_does_not_hold_is_not_drawn(self):
        self.assertTrue(all(not q['tutuyor'] for q in self.r['hava_cebi']['0.8'].values()))
        self.assertTrue(self.r['hava_cebi']['0.5']['Formlabs BioMed Clear']['tutuyor'])
        self.assertNotIn('hava_cebi', self.d['kasa']['olcu'])
        self.assertNotIn('HAVA_CEBI', (ROOT / 'hardware/v13-modullu/kasa/olcu.scad').read_text(encoding='utf-8'))

    def test_the_water_check_counts_the_back_cover_with_its_channel(self):
        # v13_water.closing_mm düz levhanın ilk sinüsünü %10 büyütür: kanalın açtığı fazladan çökmeden az olmamalı
        e, p = self.su['govde']['e_mpa'], plate.back(self.d, 18)
        c = p.press((0, 0, *self.d['ic_mm'][:2], water.loads()['ice'] / 1000))
        for x in range(8, 50, 6):
            for y in range(6, 32, 5):
                self.assertGreaterEqual(1.1 * water.lid_sag_mm(self.d, e, x, y, plate='taban_mm') + 0.012, p.sag(c, x, y) / e, (x, y))

    def test_the_documents_tell_the_resin_and_the_limits(self):
        base = water.DATA.parent
        text, now = (base / 'README.md').read_text(encoding='utf-8'), self.r['bugunku']
        tr = lambda v, n: f'{v:.{n}f}'.replace('.', ',').replace('-', '−')                     # noqa: E731
        for name in ('su', 'parmak', 'su_ve_parmak'):
            q = now[name]
            self.assertIn(f"{tr(q['cokme_mm'], 2)} mm | {tr(q['gerilme_mpa'], 1)} MPa", text)
            self.assertIn(f"{tr(q['en_dar_mm'], 2)} mm", text)
        money = next(r for r in json.loads((base / 'maliyet.json').read_text(encoding='utf-8'))['kalemler'] if 'reçine gövde' in r['ad'])
        for where in (text, money['not']):
            for words in ('2,0 GPa', '74 MPa', 'ELEGOO Standard gibi 0,7 GPa', 'ISO 10993-5'):
                self.assertIn(words, where)
        self.assertEqual((self.su['govde']['e_mpa'], self.su['govde']['egilme_dayanimi_mpa']), (2000, 74))
        for r in self.su['recineler']:
            self.assertIn(r['belge'], text)
        self.assertIn('**Hava cebi çizilmedi.**', text)
        self.assertIn('gönderilmedi', text)


if __name__ == '__main__':
    unittest.main()
