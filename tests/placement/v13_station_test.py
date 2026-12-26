"""Modüllü saatin şarj istasyonu (hardware/v13-modullu/istasyon.json): saat görmeden, tek elle, tuşa basmadan oturuyor mu?"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402
import v13_station as station  # noqa: E402


class Station(unittest.TestCase):
    def setUp(self):
        self.ist, self.dizme = station.load(), fit.load()

    def errors(self, ist=None, dizme=None):
        return station.errors(ist or self.ist, dizme or self.dizme)

    def changed(self, name, value):
        ist = copy.deepcopy(self.ist)
        ist['olcu_mm'][name] = value
        return self.errors(ist=ist)

    def test_the_design_passes(self):
        self.assertEqual(self.errors(), [])

    def test_the_drawing_is_current_closed_and_free_of_collisions(self):
        self.assertEqual(station.cad_errors(self.ist, self.dizme), [])
        self.assertTrue(station.cad_errors({**self.ist, 'olcu_mm': {**self.ist['olcu_mm'], 'taban_x': 70.0}}, self.dizme))

    def test_the_station_follows_the_connector_of_the_watch(self):
        moved = copy.deepcopy(self.dizme)
        moved['parcalar']['sarj']['kose'][1] -= 1.0
        a, b = station.docked(self.dizme), station.docked(moved)
        self.assertAlmostEqual(a['konnektor_yz'][0] - b['konnektor_yz'][0], 1.0)

    def test_a_connector_that_does_not_reach_the_end_wall_is_reported(self):
        moved = copy.deepcopy(self.dizme)
        moved['parcalar']['sarj']['kose'][0] -= 1.0
        self.assertTrue(any('sarj' in e for e in self.errors(dizme=moved)))

    def test_a_front_rail_over_a_key_is_reported(self):
        self.assertTrue(any('tus_dur' in e for e in self.changed('on_tirnak_konnektor_yani', 14.0)))

    def test_a_front_rail_over_the_camera_is_reported(self):
        self.assertTrue(any('kamera' in e for e in self.changed('on_tirnak_kamera_yani', 6.0)))
        self.assertTrue(any('kamera' in e for e in self.changed('on_tirnak_kamera_yani', 3.0)))      # sürgülü kapaktan önceki ölçü

    def test_walls_that_reach_the_strap_are_reported(self):
        self.assertTrue(any('kayış' in e for e in self.changed('ray_yuksekligi', 19.0)))

    def test_a_guide_too_wide_for_a_small_wrist_loop_is_reported(self):
        self.assertTrue(any('kılavuz' in e for e in self.changed('kilavuz_eni', 44.0)))

    def test_the_reset_magnet_must_stay_away_from_a_docked_watch(self):
        self.assertTrue(any('sıfırlama' in e for e in self.changed('miknatis_z', 45.0)))

    def test_spring_pins_must_be_pressed_but_not_crushed(self):
        self.assertTrue(any('yaylı uç' in e for e in self.changed('konnektor_gomme', 0.95)))
        self.assertTrue(any('yaylı uç' in e for e in self.changed('konnektor_gomme', 0.0)))

    def test_a_light_station_is_reported(self):
        ist = copy.deepcopy(self.ist)
        ist['dolgu_g_cm3'] = 0.3
        self.assertTrue(any('hafif' in e for e in self.errors(ist=ist)))

    def test_the_magnet_pull_is_marked_as_unmeasured(self):
        self.assertIn('ölçülmedi', station.report(self.ist, self.dizme))


if __name__ == '__main__':
    unittest.main()
