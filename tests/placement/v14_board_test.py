"""v14 kartının kayıtları bugünkü çizime mi ait, çizim bitmiş mi? KiCad gerekmez: denetimin kendisi `v14_board.py --record` ile koşulur."""
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_measure as measure  # noqa: E402

BASE = ROOT / 'hardware' / 'v14-anakart'
MAIN, WRIST = BASE / 'kicad' / 'rehber-v14.kicad_pcb', BASE / 'kicad-nabiz' / 'rehber-v14-nabiz.kicad_pcb'
# Kendi koyduğumuz yol sınırını aşan beş yer; README'de yazılıdır. Yenisi çıkarsa ya da biri uzarsa test düşer.
KNOWN_LONG = {'C4.2–U3.8': 3.9, 'C5.1–U3.6': 2.9, 'C5.2–U3.8': 3.2, 'C53.1–U10.8': 5.8, 'C52.1–U10.8': 6.7}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class BoardTest(unittest.TestCase):
    def test_kicad_found_no_error_on_exactly_these_files(self):
        for board, record in ((MAIN, 'sonuc.json'), (WRIST, 'sonuc-nabiz.json')):
            r = read(BASE / record)
            self.assertEqual((r['kart_sha256'], r['cekilmemis']), (digest(board), 0))
            self.assertEqual([k for k in r['bulgular'] if k.startswith('error')], [])

    def test_the_second_measurement_agrees(self):
        r = read(BASE / 'bakir.json')
        self.assertEqual((r['kart_sha256'], r['kopuk_hatlar']), (digest(MAIN), {}))
        self.assertGreaterEqual(r['en_dar_bosluk_mm'], 0.12)
        self.assertLessEqual(r['pilden_ceviriciye_dusum_mv'], measure.DROP_MV)
        self.assertEqual({k for k, v in r['sinirini_asan'].items() if v['mm'] > KNOWN_LONG.get(k, 0)}, set())

    def test_the_board_stands_where_the_placement_says(self):
        text = MAIN.read_text(encoding='utf-8')
        found = {}
        for block in text.split('\n\t(footprint ')[1:]:
            x, y = map(float, re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)', block).groups())
            found[re.search(r'"Reference" "([^"]+)"', block).group(1)] = (round(x - 100, 3), round(140 - y, 3))
        wanted = {r['ref']: (r['x'], r['y']) for r in read(BASE / 'yerlesim.json')['parcalar']}
        self.assertEqual({k: found.get(k) for k in wanted}, wanted)

    def test_a_track_through_a_long_narrow_pad_counts_as_joined(self):
        pad = {'net': 'A', 'layer': 'F.Cu', 'at': (0.0, 0.0), 'w': 1.45, 'h': 0.30, 'rot': 0.0}
        cut = measure.through_pads({'net': 'A', 'layer': 'F.Cu', 'w': 0.2, 'a': (1.5, 0.8), 'b': (0.45, -0.25)}, [pad])
        self.assertEqual(len(cut), 2)
        x, y = cut[0]['b']
        self.assertTrue(abs(x) <= 0.725 and abs(y) <= 0.15, (x, y))


if __name__ == '__main__':
    unittest.main()
