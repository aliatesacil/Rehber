"""v14 pil hesabı: kayıt betikle aynı mı, yeni iki parçanın payı küçük mü, elle yapılan hesapla uyuşuyor mu?"""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('v14_power', ROOT / 'scripts/hardware/v14_power.py')
power = importlib.util.module_from_spec(spec)
spec.loader.exec_module(power)


class PowerTest(unittest.TestCase):
    def test_the_record_is_what_the_script_computes(self):
        self.assertEqual(json.loads(power.OUT.read_text(encoding='utf-8')), power.result())

    def test_against_a_hand_calculation(self):
        r = power.result()
        # 3.24 V x 44 mA / (0.92 x 3.7 V) = 41.9 mA from the cell
        self.assertAlmostEqual(r['beklenen']['uyanik_ma'], 41.9 + 0.95 * 0.95 + 0.08, delta=0.3)
        for case in ('beklenen', 'kotu'):
            day = r[case]
            self.assertAlmostEqual(sum(day['gunluk_mah'].values()), day['toplam_mah'], delta=0.2)
            self.assertAlmostEqual(day['saat'], day['pilden_alinan_mah'] / day['toplam_mah'] * 24, delta=0.1)

    def test_position_and_pulse_cost_little_unless_the_receiver_stays_awake(self):
        r = power.result()
        for case in ('beklenen', 'kotu'):
            day = r[case]['gunluk_mah']
            self.assertLess(day['konum'] + day['nabiz'] + day['alici_uykuda'], 0.05 * r[case]['pilden_alinan_mah'])
        self.assertGreater(r['alici_hep_acik_mah'], 0.7 * r['beklenen']['pilden_alinan_mah'])


if __name__ == '__main__':
    unittest.main()
