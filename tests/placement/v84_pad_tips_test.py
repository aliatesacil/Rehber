"""Şarj pedi uçlarının düz kesimi (gövde denemesi): hesap, çizim ile bütçenin uyumu ve kaydın güncelliği. OpenSCAD gerekmez.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/v84_pad_tips_test.py
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'hardware'), str(ROOT / 'scripts' / 'mechanical')]
import v84_electronics_budget as budget  # noqa: E402
import v84_pad_tips as tips  # noqa: E402


class Geometry(unittest.TestCase):
    def test_every_contact_sees_the_same_gap(self):
        """Kart altı ile ped ucu arası her bedende, üç temasta da yayın çalışma boyudur."""
        for size, r in budget.R_I.items():
            for x in (-5.0, 0.0, 5.0):
                self.assertAlmostEqual(tips.gap(x, r), budget.SPRING['calisma'], delta=1e-9, msg=size)

    def test_old_tips_do_not(self):
        self.assertGreater(tips.old_gap(5.0, budget.R_I['3XS']), 1.70)          # yayın en uzun çalışma boyu
        self.assertAlmostEqual(tips.old_gap(0.0, 44.0), 1.60, delta=1e-9)

    def test_contact_lands_well_inside_the_tip(self):
        """Yayın değme noktası her bedende ucun kenarından en az 0,4 mm içeride."""
        for size, r in budget.R_I.items():
            for s, x in zip(budget.springs(budget.geometry()), (-5.0, 0.0, 5.0)):
                cx, cy = tips.tip_centre(x, r)
                self.assertGreater(tips.STEM_D / 2 - math.dist((cx, cy), s['degme']), 0.4, (size, x))
                self.assertGreater(math.dist(s['degme'], tips.ISLAND) - tips.TRIM_R, 0.4, (size, x))      # pahlanan kenara da

    def test_drawing_uses_the_budget_values(self):
        """Deneme çizimindeki yay kutuları, uç yüksekliği ve gövde çapı bütçe ve ana çizimle aynı."""
        text = tips.TRIAL.read_text(encoding='utf-8')
        self.assertEqual(tips.scad_value(text, 'PED_UCU_Z'), round(budget.geometry()['pcb']['z0'] - budget.SPRING['calisma'], 3))
        self.assertEqual(tips.scad_value(text, 'YAY_KUTULARI'), [list(s['govde']) for s in budget.springs(budget.geometry())])
        self.assertEqual(tips.STEM_D, tips.scad_value(budget.SCAD.read_text(encoding='utf-8'), 'PAD_STEM_D'))
        self.assertIn('include <../hissedilmez84.scad>', text)


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(tips.RESULT.read_text(encoding='utf-8'))

    def test_record_is_current(self):
        self.assertEqual(tips.stale(self.record), [])

    def test_stale_record_is_noticed(self):
        for change in (lambda r: r['girdi'].update(govde_sha256='0'), lambda r: r['girdi'].update(deneme_sha256='0'),
                       lambda r: r['bedenler'].pop('XL'), lambda r: r['bedenler']['M']['prob_mm3'].pop('4')):
            old = copy.deepcopy(self.record)
            change(old)
            self.assertNotEqual(tips.stale(old), [])

    def test_new_layout_needs_only_the_board_part_again(self):
        """Kart yerleşimi değişince gövde probları geçerli kalır; gövde ya da deneme çizimi değişince her şey yeniden ölçülür."""
        old = copy.deepcopy(self.record)
        old['girdi']['kart_sha256'] = '0'
        self.assertEqual(tips.stale(old), ['kart_sha256'])
        seen = []
        new = tips.board_again(old, lambda size: seen.append(size) or self.record['bedenler'][size]['kart_parcalari_mm3'])
        self.assertEqual((seen, tips.stale(new)), (list(budget.R_I), []))
        old['girdi']['govde_sha256'] = '0'
        with self.assertRaises(ValueError):
            tips.board_again(old, lambda size: {})

    def test_nothing_collides(self):
        self.assertEqual(list(self.record['bedenler']), list(budget.R_I))
        for size, row in self.record['bedenler'].items():
            self.assertEqual(set(row['prob_mm3']), {'4', '5', '20'}, size)
            self.assertLessEqual(max(row['prob_mm3'].values()), 5e-4, size)
            self.assertEqual(row['kart_parcalari_mm3'], {}, size)

    def test_pads_are_whole_and_keep_their_outside(self):
        for size, row in self.record['bedenler'].items():
            self.assertEqual((row['ped']['govde_sayisi'], row['ped']['kapali']), (3, True), size)
            self.assertEqual((row['taban']['govde_sayisi'], row['taban']['kapali']), (1, True), size)
            self.assertLessEqual(row['eski_pedden_eksilen_mm3'], 5e-4, size)     # yalnız içeri doğru uzar; dış yüz aynı
            for z in row['ped']['uc_z_mm']:
                self.assertAlmostEqual(z, 1.05, delta=0.002, msg=size)

    def test_raised_tip_keeps_the_rule_to_the_seal_band(self):
        """Tabanın üstüne çıkan ped, nabız körüğünün yapışma bandına 0,2 mm'den fazla yaklaşmaz (pahsız 0,00 mm kalıyordu)."""
        for size, row in self.record['bedenler'].items():
            self.assertGreaterEqual(row['uc_ile_koruk_bandi_mm'], budget.CLEAR_Z - 1e-3, size)

    def test_measurement_would_see_a_collision(self):
        """Bilerek bozulan uçlar: 0,20 mm uzun ped yaya girer (alan × 0,20); 0,20 mm alçak yay da aynı hacmi verir."""
        cut = 0.6 ** 2 * math.acos(0.4 / 0.6) - 0.4 * math.sqrt(0.6 ** 2 - 0.4 ** 2)       # orta ucun pahı: 0,2 mm yüksek daire parçası
        for size, row in self.record['bedenler'].items():
            want = (3 * math.pi * 0.6 ** 2 - cut) * 0.20
            for key in ('uzun_ped_mm3', 'alcak_yay_mm3'):
                self.assertAlmostEqual(row['sinama'][key], want, delta=0.04, msg=(size, key))


if __name__ == '__main__':
    unittest.main()
