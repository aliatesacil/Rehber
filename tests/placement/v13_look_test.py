"""Dönen bakış denemesi (hardware/v13-modullu/bakis.json): ayna çıkıntısız dönüyor, iki yön de açık, bedel gizlenmiyor mu?"""
import copy
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_look as look  # noqa: E402
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402


class Look(unittest.TestCase):
    def setUp(self):
        self.b = look.load()

    def changed(self, *path, value):
        b = copy.deepcopy(self.b)
        node = b
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        return look.errors(b)

    def assertReported(self, words, *path, value):
        self.assertTrue(any(words in e for e in self.changed(*path, value=value)), (words, self.changed(*path, value=value)))

    def test_the_trial_passes_and_nothing_sticks_out(self):
        self.assertEqual(look.errors(self.b), [])
        d = look.layout(self.b)
        self.assertFalse([n for n, p in d['parcalar'].items() if p.get('kapaktan_cikar')])
        self.assertAlmostEqual(look.outer(d)[2], 13.4)

    def test_the_main_layout_is_untouched(self):
        self.assertIn('kamera', fit.load()['parcalar'])
        self.assertEqual(fit.load()['ic_mm'][0], 55.4)

    def test_every_ray_of_the_lens_hits_the_mirror_and_leaves_through_the_window(self):
        d = look.layout(self.b)
        o, (r, tv, _), cz = look.mirror(self.b, d), look.lens(self.b), self.b['ayna']['eksen_z_mm']
        (s0, z0), (s1, z1) = o['asagi']
        lid = d['ic_mm'][2] + d['kapak_mm']
        for start in (-r, 0, r):
            for slope in (-tv, 0, tv):
                s = (start + cz - z0 + s0) / (1 - slope)          # the ray z = cz + start + slope s meets the mirror
                self.assertTrue(s0 < s < s1, (start, slope))
                z = z0 + s - s0
                out = s + slope * (lid - z)                        # a 45 degree mirror swaps the two directions
                self.assertTrue(o['ust'][0] < out < o['ust'][1], (start, slope))
                self.assertTrue(o['on'][0] < cz + start + slope * o['duvar_dis'] < o['on'][1])

    def test_the_mirror_turns_about_one_point(self):
        o = look.mirror(self.b, look.layout(self.b))
        for before, after in zip(o['asagi'], o['yatik']):
            for a, b in zip(look._turn(before, o['pim'], -45), after):
                self.assertAlmostEqual(a, b, places=6)
        self.assertLess(o['pim'][0], o['duvar_ic'])

    def test_the_arms_of_the_mirror_stay_out_of_the_picture(self):
        # 23 Dec 2026: the first drawing had them beside the glass, in the upper corners of the road picture
        d = look.layout(self.b)
        o, (r, _, th), box = look.mirror(self.b, d), look.lens(self.b), d['parcalar']['ayna']
        inner = box['boyut'][0] / 2 - self.b['ayna']['kol_mm']
        self.assertGreater(inner, r + th * o['pim'][0])
        self.assertGreater(inner, o['ayna_mm'][1] / 2)

    def test_broken_designs_are_reported(self):
        self.assertReported('öne bakışın', 'ayna', 'kalinlik_mm', value=1.6)
        self.assertReported('kameraya', 'ayna', 'yatik_baslangic_mm', value=-0.5)
        self.assertReported('kapağa', 'ayna', 'yatik_z_mm', value=10.1)
        self.assertReported('ön pencere', 'ayna', 'eksen_z_mm', value=4.4)
        self.assertReported('yapışma bandı', 'ayna', 'merkez_x_mm', value=61.0)
        self.assertReported('silikon zar', 'dizme_degisikligi', 'parcalar', 'tus_dur', value={'kose': [43.0, 26.2, 3.5]})
        self.assertReported('bobin zayıf', 'surucu', 'tutma_g', value=6.0)
        self.assertReported('ısınır', 'surucu', 'tutma_s', value=20)
        self.assertReported('sıfırlama', 'surucu', 'miknatis_merkezi_mm', value=[25.0, 33.3, 8.2])
        self.assertReported('bant', 'pencere', 'bant_mm', value=0.5)
        self.assertReported('AYNA', 'surucu', 'gpio', value=9)

    def test_focus_covers_the_road_and_a_menu_in_the_hand(self):
        (road, far), (near, reach) = look.focus(self.b)
        self.assertLess(road, 1000)
        self.assertEqual(far, math.inf)
        self.assertLess(near, 300)
        self.assertGreater(reach, 390)
        without = {**self.b, 'yakin_cami_diyoptri': 0.001}
        self.assertGreater(look.focus(without)[1][0], 700)      # without the close-up lens a menu at 30 cm is blurred
        wide, tall, px = look.page(self.b, 325)
        self.assertGreater(wide, 297)
        self.assertGreater(tall, 210)
        self.assertGreater(px, 16)

    def test_the_price_is_told_as_it_is(self):
        m, base = look.money(self.b), cost.total(cost.load())
        self.assertGreater(m['beklenen'], base['beklenen'])
        self.assertLess(m['beklenen'], cost.LIMIT)
        self.assertGreater(m['yuksek'], cost.LIMIT)              # the dearest case is over the limit: README says so
        text = (ROOT / 'hardware/v13-modullu/BAKIS.md').read_text(encoding='utf-8')
        for value in m.values():
            self.assertIn(cost.tl(value), text)
        self.assertIn('sınırı aşar', text)


if __name__ == '__main__':
    unittest.main()
