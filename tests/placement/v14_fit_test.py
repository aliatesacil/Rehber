"""v14 saatin yer denetimi: kayıt bugünkü çizimle aynı mı, denetim gerçekten çakışmayı yakalıyor mu?"""
import json
import re
import sys
import unittest
from pathlib import Path

from shapely import affinity

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_fit as fit  # noqa: E402


class FitTest(unittest.TestCase):
    def test_everything_has_room_and_the_record_is_current(self):
        r = fit.result()
        self.assertEqual((r['disari_tasan'], r['fazla_yakin']), ([], []))
        self.assertEqual(json.loads(fit.OUT.read_text(encoding='utf-8')), json.loads(json.dumps(r)))
        self.assertGreaterEqual(r['pilin_ustundeki_bosluk_mm'], 0.5)       # a cell swells with age

    def test_the_card_is_the_one_that_was_routed(self):
        text = (ROOT / 'scripts/hardware/v14_board.py').read_text(encoding='utf-8')
        outline = [tuple(p[:2]) for p in eval(re.search(r'^OUTLINE = (\[.*?\])$', text, re.M).group(1))]    # noqa: S307 - our own file
        holes = [tuple(h[1:]) for h in eval(re.search(r'^HOLES = (\[.*?\])', text, re.M).group(1))]          # noqa: S307
        self.assertEqual((outline, holes), (fit.OUTLINE, fit.HOLES))
        place = {r['ref']: (r['x'], r['y']) for r in json.loads((fit.BASE / 'yerlesim.json').read_text(encoding='utf-8'))['parcalar']}
        self.assertEqual((place['SW1'], place['SW2']), (fit.KEYS['OKU'], fit.KEYS['DUR']))
        x0, y0, x1, y1 = fit.parts()['konum alıcısı'][0].bounds
        self.assertEqual(place['U10'], ((x0 + x1) / 2, (y0 + y1) / 2))

    def test_the_check_sees_a_part_that_does_not_fit(self):
        rows = fit.parts()
        shape, lo, hi = rows['titreşim motoru']
        moved = {**rows, 'titreşim motoru': (affinity.translate(shape, 6, 0), lo, hi)}
        self.assertLess(fit.gaps(moved)[0][0], 0)
        self.assertEqual(fit.outside({**rows, 'pil': (affinity.translate(rows['pil'][0], -8, 0), 0.0, 5.4)}), ['pil'])

    def test_the_thermistor_is_on_the_cell_and_not_on_its_protection_board(self):
        """26 December, independent review: the first place (x 37.9) is where the pack's board and leads are, about 4 mm in Jauch's drawing."""
        (cell, low, high), (chip, z0, z1) = fit.parts()['pil'], fit.parts()['pil ısı ölçeri']
        self.assertEqual(chip.distance(cell), 0)
        self.assertEqual(chip.intersection(cell).area, 0)
        self.assertLess(chip.bounds[2], cell.bounds[2] - 5)
        self.assertTrue(low < z0 and z1 < high)
        ribs = (fit.BASE / 'kasa/kasa.scad').read_text(encoding='utf-8')
        self.assertIn('cube([PACK[2] - PACK[0] - 6, 1, 2])', ribs)       # the rib along that side is 2 mm tall: the chip sits above it
        self.assertGreater(z0, 2.0)

    def test_the_camera_box_by_hand(self):
        shape, (lo, hi) = fit.camera()
        self.assertAlmostEqual(hi - lo, 8.5 * 0.7660 + 5.5 * 0.6428, places=2)
        self.assertAlmostEqual(shape.area, 8.5 * (8.5 * 0.6428 + 5.5 * 0.7660), places=1)


if __name__ == '__main__':
    unittest.main()
