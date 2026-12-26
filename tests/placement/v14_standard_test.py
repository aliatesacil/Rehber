"""v14'ün ölçüleri: kayıt bugünkü kartın mı, üretici sınırı aşılıyor mu, belge kayıttaki sayıları mı söylüyor?"""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_standard as standard  # noqa: E402

DATA = json.loads(standard.OUT.read_text(encoding='utf-8'))


class StandardTest(unittest.TestCase):
    def test_the_record_is_of_todays_boards_and_inside_the_vendors_limits(self):
        for name, path in standard.BOARDS.items():
            self.assertEqual(DATA['kartlar'][name]['kart_sha256'], hashlib.sha256(path.read_bytes()).hexdigest(), name)
        self.assertEqual(standard.faults(DATA), [])
        thin = json.loads(json.dumps(DATA))
        thin['kartlar']['nabiz']['gecis_halka_mm'] = 0.04
        thin['kartlar']['ana']['maske_iz_mm'] = 0.089       # what the Gerbers of 26 December had beside U3 before its margin was cut
        self.assertEqual(len(standard.faults(thin)), 2)

    def test_screw_holes_stencil_and_poured_copper_are_in_the_record(self):
        main = DATA['kartlar']['ana']
        self.assertGreaterEqual(main['vida_deligi_mm'], standard.VENDOR['vida_deligi_mm'])
        self.assertAlmostEqual(main['kalip_orani']['U11'], 0.25 / 4 / standard.STENCIL, places=3)       # round, 0.25 mm: d / 4t
        self.assertEqual({r for r, v in main['kalip_orani'].items() if v < standard.RATIO}, {'U4', 'U11'})
        self.assertLess(main['bakir_kenar_mm'], 0.3)        # the pour is nearer to the edge (0.295) than any track (0.308)

    def test_the_heat_formula_by_hand(self):
        # 1.1 A in 0.20 mm of 35 um: 10.85 square mils; 1.1 / (0.048 * 10.85 ** 0.725) = 4.07; 4.07 ** (1 / 0.44) = 24
        self.assertAlmostEqual(standard.heat(1.1, 'F.Cu', 0.2), 24.3, delta=0.2)
        self.assertGreater(standard.heat(1.1, 'In2.Cu', 0.2), standard.heat(1.1, 'F.Cu', 0.2))
        self.assertAlmostEqual(standard.heat(1.1, 'delik', 0.3), 30.2, delta=0.3)
        self.assertLess(DATA['isinma'][0]['artis_c'], 35)

    def test_the_document_says_what_was_measured_and_does_not_claim_conformity(self):
        page = (standard.schematic.BASE / 'STANDART_DENETIMI.md').read_text(encoding='utf-8')
        tr = lambda v: str(v).replace('.', ',')
        main = DATA['kartlar']['ana']
        for key in ('iz_mm', 'bosluk_mm', 'gecis_halka_mm', 'delik_iz_mm', 'ped_ped_mm', 'maske_koprusu_mm', 'maske_iz_mm', 'bakir_kenar_mm', 'vida_deligi_mm', 'yazi_cizgi_mm', 'qfn_komsu_mm', 'qfn_1mm_yakin'):
            self.assertIn(tr(main[key]), page, key)
        self.assertIn(tr(DATA['kartlar']['nabiz']['bakir_kenar_mm']), page)
        order = (standard.schematic.BASE / 'uretim/SIPARIS.md').read_text(encoding='utf-8')
        for ref, v in main['kalip_orani'].items():
            self.assertIn(tr(v), page, ref)
            self.assertTrue(v >= standard.RATIO or tr(v) in order, ref)
        for row in DATA['isinma'][:4]:
            self.assertIn(tr(row['artis_c']), page, row)
        self.assertNotIn('IPC uyumlu', page)
        self.assertIn('okunmadı', page)


if __name__ == '__main__':
    unittest.main()
