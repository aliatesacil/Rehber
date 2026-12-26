"""v14 anakartının bacakları yazılıma doğru geçiyor mu? (scripts/hardware/v14_pins.py -> firmware/poc/AnaKart14Pins.h)

Beklenen numaraların hepsi hardware/v14-anakart'tan okunur: yerleşim bitince değişecekler, burada numara yazılmaz.
KiCad gerekmez. Kart üretilmedi; hareket algılayıcısının eksen tablosu kartta denenmedi."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_pins as pins  # noqa: E402

MAP = json.loads(pins.PINMAP.read_text(encoding='utf-8'))
DESIGN = json.loads(pins.DESIGN.read_text(encoding='utf-8'))


def placed(turn=0, face='F', **pin):
    now = {name: item['gpio'] for name, item in MAP['sinyaller'].items()}
    return {'bacaklar': {**now, **pin}, 'parcalar': [{'ref': 'U1', 'yuz': 'F', 'x': 1, 'y': 1, 'donus': 90},
                                                     {'ref': 'U9', 'yuz': face, 'x': 1, 'y': 1, 'donus': turn}]}


def moved(name, gpio):
    out = copy.deepcopy(MAP)
    out['sinyaller'][name]['gpio'] = gpio
    return out


class Header(unittest.TestCase):
    def test_every_net_has_the_number_of_the_pin_map(self):
        text = pins.header(MAP, 0)
        found = {k: int(v) for k, v in re.findall(r'constexpr uint8_t (\w+) = (\d+);', text)}
        want = {name: item['gpio'] for name, item in MAP['sinyaller'].items()}
        want.update({name: MAP['sabit'][item['hat']] for name, item in MAP['ortak'].items()})
        self.assertEqual(found, want)
        reserved = re.search(r'RESERVED\[\] = \{([\d, ]+)\}', text)[1]
        self.assertEqual({int(p) for p in reserved.split(',')}, {*MAP['sabit'].values(), 35, 36, 37})

    def test_it_says_not_to_edit_it(self):
        self.assertIn('ELLE DEĞİŞTİRME', pins.header(MAP, 0))

    def test_the_header_in_the_repo_is_not_out_of_date(self):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(pins.main(['--check']), 0, said.getvalue())

    def test_check_never_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'baslik.h'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pins.main(['--check', '--out', str(path)]), 1)
                self.assertFalse(path.exists())
                path.write_text('eski', encoding='utf-8')
                self.assertEqual(pins.main(['--check', '--out', str(path)]), 1)
                self.assertEqual(path.read_text(encoding='utf-8'), 'eski')
                self.assertEqual(pins.main(['--out', str(path)]), 0)
                self.assertEqual(pins.main(['--check', '--out', str(path)]), 0)


class Rules(unittest.TestCase):
    def test_a_pin_outside_its_rule_or_used_twice_stops_it(self):
        for bad in (moved('KEY_READ_N', 35), moved('CELL', 41), moved('LIGHT', MAP['sabit']['USB_DM']),
                    moved('KEY_STOP_N', MAP['sinyaller']['KEY_READ_N']['gpio'])):
            with self.assertRaises(ValueError):
                pins.verify(bad, DESIGN, None)

    def test_the_drawn_module_must_have_the_same_nets(self):
        pins.verify(MAP, DESIGN, None)
        bad = copy.deepcopy(DESIGN)
        nets = next(p for p in bad if p['ref'] == 'U1')['pins']
        a, b = (next(k for k, v in nets.items() if v == name) for name in ('LIGHT', 'AMP_SD'))
        nets[a], nets[b] = nets[b], nets[a]
        with self.assertRaisesRegex(ValueError, 'design.json'):
            pins.verify(MAP, bad, None)
        bad = copy.deepcopy(DESIGN)
        next(p for p in bad if p['ref'] == 'U1')['pins'][a] = None      # bağlanması unutulmuş bir hat
        with self.assertRaisesRegex(ValueError, 'LIGHT'):
            pins.verify(MAP, bad, None)

    def test_a_placement_drawn_with_other_pins_stops_it(self):
        pins.verify(MAP, DESIGN, placed())
        with self.assertRaisesRegex(ValueError, 'yerlesim.json.*CELL'):
            pins.verify(MAP, DESIGN, placed(CELL=MAP['sinyaller']['CELL']['gpio'] + 1))


class Turn(unittest.TestCase):
    def test_without_a_placement_the_sensor_is_not_turned(self):
        self.assertEqual(pins.turn(None), 0)

    def test_unturned_the_table_is_the_one_of_the_drawing(self):
        # saat X = -yonga Y, saat Y = +yonga X, saat Z = +yonga Z
        self.assertEqual(pins.axes(0), [[0, -1, 0], [1, 0, 0], [0, 0, 1]])

    def test_each_quarter_turn_follows_the_chip(self):
        # KiCad saat yönünün tersine döndürür: yonganın +X'i sağdan (ele) yukarıya (başparmaktan uzağa) geçer.
        hand, away, out = (0, 1, 0), (-1, 0, 0), (0, 0, 1)
        flip = lambda v: tuple(-c for c in v)  # noqa: E731
        ways = {0: (hand, away), 90: (away, flip(hand)), 180: (flip(hand), flip(away)), 270: (flip(away), hand)}
        for angle, (x, y) in ways.items():
            table = pins.axes(angle)
            self.assertEqual([tuple(row[i] for row in table) for i in range(3)], [x, y, out], angle)
            self.assertIn(f'IMU_TURN = {angle};', pins.header(MAP, angle))
            for row in table:
                self.assertIn('{' + ', '.join(map(str, row)) + '}', pins.header(MAP, angle))

    def test_the_turn_comes_from_the_placement(self):
        for angle in (0, 90, 180, 270):
            self.assertEqual(pins.turn(placed(angle)), angle)
        self.assertEqual(pins.turn(placed(-90)), 270)
        self.assertEqual(pins.turn(placed(360.0)), 0)

    def test_a_slanted_missing_or_upside_down_sensor_stops_it(self):
        for bad in (placed(45), placed(0, 'B'), {'bacaklar': {}, 'parcalar': []}):
            with self.assertRaises(ValueError):
                pins.turn(bad)


if __name__ == '__main__':
    unittest.main()
