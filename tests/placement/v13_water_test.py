"""Modüllü saatin su dayanımı (hardware/v13-modullu/su.json): her açıklık kapalı mı, su basıncı bir şeyi eziyor mu?"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402
import v13_water as water  # noqa: E402


class Water(unittest.TestCase):
    def setUp(self):
        self.su, self.dizme = water.load(), fit.load()

    def errors(self, su=None, dizme=None):
        return water.errors(su or self.su, dizme or self.dizme)

    def test_the_design_passes(self):
        self.assertEqual(self.errors(), [])

    def test_every_part_that_reaches_outside_needs_a_closure(self):
        for name in list(self.su['acikliklar']):
            bad = copy.deepcopy(self.su)
            del bad['acikliklar'][name]
            self.assertTrue(any(name in e for e in self.errors(bad)), name)

    def test_an_open_usb_port_is_refused(self):
        bad = copy.deepcopy(self.dizme)
        bad['parcalar']['xiao']['disariya'] = True
        self.assertTrue(any('xiao' in e for e in self.errors(dizme=bad)))

    def test_a_narrow_glue_band_is_refused(self):
        bad = copy.deepcopy(self.su)
        bad['acikliklar']['kamera']['bant_mm'] = 0.5
        self.assertTrue(any('kamera' in e and 'bant' in e for e in self.errors(bad)))

    def test_a_thin_lid_would_press_on_the_parts(self):
        thin = copy.deepcopy(self.dizme)
        thin['kapak_mm'] = 1.0
        self.assertTrue(any('kapak' in e for e in self.errors(dizme=thin)))

    def test_the_back_cover_sags_too(self):
        # 26 Aralık 2026: pil arka kapakta yatıyor; o da içe çöker. Yalnız üst kapağı saymak payı yarıya indiriyordu.
        near = copy.deepcopy(self.dizme)
        near['parcalar']['hoparlor']['kose'][2] = near['parcalar']['pil']['boyut'][2] + 0.6
        self.assertTrue(any(e.startswith('pil: hoparlor') for e in self.errors(dizme=near)))
        self.assertFalse(any(e.startswith('pil: hoparlor') for e in water.errors(self.su, near, back_sag=False)))

    def test_sagging_covers_must_not_crush_a_cable(self):
        self.assertGreaterEqual(min(water.cable_errors(self.dizme, 2000).values()), 0)
        low = copy.deepcopy(self.dizme)                             # 26 Aralık 2026'daki ilk iç yükseklik
        low['ic_mm'][2] = 10.7
        for p in low['parcalar'].values():
            if p.get('kapaga_yapisik'):
                p['kose'][2] -= 0.2
        self.assertTrue(any('anten kablosu' in e and 'ezilir' in e for e in self.errors(dizme=low)))

    def test_a_speaker_glued_to_the_lid_must_not_reach_the_battery(self):
        low = copy.deepcopy(self.dizme)
        low['parcalar']['hoparlor']['kose'][2] = 5.6
        self.assertTrue(any(e.startswith('pil') for e in self.errors(dizme=low)))

    def test_water_must_not_press_a_key(self):
        soft = copy.deepcopy(self.su)
        soft['acikliklar']['tus_oku']['basma_kuvveti_n'] = 0.8
        self.assertTrue(any('tus_oku' in e for e in self.errors(soft)))

    def test_a_wide_sound_hole_lets_the_film_touch_the_speaker(self):
        wide = copy.deepcopy(self.su)
        wide['acikliklar']['hoparlor']['delik_capi_mm'] = 11
        self.assertTrue(any('hoparlor' in e for e in self.errors(wide)))

    def test_cold_water_loads_more_than_the_standard_dip(self):
        load = water.loads()
        self.assertGreater(load['ice'], 9.7)
        self.assertGreater(load['disa'], 20)

    def test_the_result_never_claims_a_rating(self):
        text = water.report(self.su, self.dizme)
        self.assertIn('ancak deney geçince', text)
        self.assertNotIn('IP67', text)
        self.assertTrue(self.su['hedef'].startswith('IPX7'))
        self.assertIn('toz kabini', self.su['toz'])


if __name__ == '__main__':
    unittest.main()
