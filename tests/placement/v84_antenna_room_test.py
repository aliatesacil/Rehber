"""Antenin gövdedeki yeri: hücreleme, uzaklık ve kablo yolu hesabının kendisi, sonra kayıt."""
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'hardware'), str(ROOT / 'scripts' / 'mechanical')]
import v84_antenna_room as room  # noqa: E402

GRID = room.Grid((0.0, 0.0, 0.0), (60, 50, 40))


def cube(a, b):
    import trimesh
    m = trimesh.creation.box(extents=np.subtract(b, a))
    m.apply_translation(np.add(a, b) / 2)
    return np.asarray(m.triangles, float)


class Voxels(unittest.TestCase):
    def test_mesh_and_box_fill_the_same_cells(self):
        a, b = (1.0, 0.5, 0.7), (4.0, 3.5, 2.7)
        solid = room.fill(cube(a, b), GRID)
        self.assertAlmostEqual(solid.sum() * room.STEP ** 3, 18.0, delta=0.01)
        self.assertTrue((solid == room.block([*a, *b], GRID)).all())

    def test_hollow_mesh_stays_hollow(self):
        outer, inner = cube((1, 1, 1), (5, 4, 3)), cube((2, 2, 1.5), (4, 3, 2.5))
        self.assertAlmostEqual(room.fill(np.concatenate([outer, inner]), GRID).sum() * room.STEP ** 3, 22.0, delta=0.01)

    def test_distance_is_straight_line_and_clipped(self):
        solid = np.zeros(GRID.shape, bool)
        solid[10, 10, 10] = True
        d = room.distance(solid, 2.0)
        self.assertAlmostEqual(float(d[13, 14, 10]), 0.5, places=5)
        self.assertAlmostEqual(float(d[12, 13, 16]), 0.7, places=5)
        self.assertEqual(float(d[50, 40, 30]), 2.0)


class Ceiling(unittest.TestCase):
    def test_largest_rectangle(self):
        m = np.zeros((40, 30), bool)
        m[5:25, 10:20] = True
        m[0:3, 0:30] = True
        self.assertEqual(room.rectangle(m), (5, 10, 25, 20))
        self.assertIsNone(room.rectangle(np.zeros((4, 4), bool)))

    def test_best_place_is_the_middle_of_the_clear_area(self):
        far = np.zeros((60, 50), float)
        x, y = np.indices(far.shape)
        far = 3.0 - 0.1 * np.maximum(abs(x - 30), abs(y - 25))
        got = room.place(far, (1.0, 0.6), GRID)
        self.assertAlmostEqual(got['metale_mm'], 2.5, delta=0.11)
        self.assertAlmostEqual((got['alan'][0] + got['alan'][2]) / 2, 3.0, delta=0.11)
        self.assertIsNone(room.place(np.zeros((60, 50)), (1.0, 0.6), GRID))
        held = room.place(far, (1.0, 0.6), GRID, over=[0.5, 0.5, 0.9, 0.9])
        self.assertLess(held['metale_mm'], got['metale_mm'])
        self.assertTrue(held['alan'][0] <= 0.5 and held['alan'][1] <= 0.5 and held['alan'][2] >= 0.9 and held['alan'][3] >= 0.9)


class Cable(unittest.TestCase):
    def test_curve_keeps_its_radius(self):
        p = room.curve((0.0, 10.0, 1.0), 3.0, 90.0, 5.0, 4.0, 3.0)
        length = np.linalg.norm(np.diff(p, axis=0), axis=1)
        self.assertAlmostEqual(length.sum(), 3 + 5 * math.pi / 2 + 4, delta=0.4)
        self.assertGreater(room.tightest(p), 4.8)
        self.assertLess(room.tightest(p), 5.05)
        self.assertAlmostEqual(p[-1][2], 3.0, places=6)

    def test_wall_blocks_the_way(self):
        ceiling = np.full(GRID.shape[:2], 3.5)
        clear = np.full(GRID.shape, 2.0)
        ask = dict(start=(3.0, 4.6, 2.2), ceiling=ceiling, od=0.81, radius=2.0, grid=GRID)
        ends = room.ways(clear, **ask)
        self.assertGreater(len(ends), 0)
        for end in ends:
            points = room.curve(ask['start'], *end[5:], 3.5 - 0.405 - 0.1)
            self.assertGreaterEqual(room.tightest(points), 2.0)
            self.assertAlmostEqual(points[-1][0], end[0], places=6)
            self.assertAlmostEqual(points[-1][1], end[1], places=6)
        wall = clear.copy()
        wall[:, 40:43, :] = 0.0
        self.assertEqual(len(room.ways(wall, **ask)), 0)

    def test_cable_must_enter_from_the_edge(self):
        area = [1.0, 1.0, 3.0, 2.0]
        ends = np.array([[2.0, 2.1, 0.0, -1.0], [2.0, 2.1, 0.0, 1.0], [2.0, 1.5, 0.0, -1.0], [0.9, 1.5, 1.0, 0.0], [0.9, 0.2, 1.0, 0.0]])
        self.assertEqual(room.arrives(ends, area).tolist(), [True, False, False, True, False])

    def test_reachable_place_is_worse_or_equal(self):
        x, y = np.indices((60, 50))
        far = 3.0 - 0.1 * np.maximum(abs(x - 30), abs(y - 25))
        end = np.array([[1.0, 2.5, 1.0, 0.0, 9.0, 0, 0, 0, 0]])
        got = room.reachable(far, (1.0, 0.6), end, least=0.1, grid=GRID)
        self.assertLess(got['metale_mm'], room.place(far, (1.0, 0.6), GRID)['metale_mm'])
        self.assertEqual(got['kablo_mm'], 9.0)
        self.assertIsNone(room.reachable(far, (1.0, 0.6), np.empty((0, 9)), least=0.1, grid=GRID))


class Board(unittest.TestCase):
    def test_cable_leaves_the_plug(self):
        x0, y0, z0, x1, y1, z1 = room.boxes()['J5']
        x, y, z = room.start_point([x0, y0, z0, x1, y1, z1])
        self.assertAlmostEqual(x, (x0 + x1) / 2)
        self.assertAlmostEqual(y, y0)
        self.assertAlmostEqual(z, 3.4 + 0.65)

    def test_gap_beside_a_straight_cable(self):
        """Yuvarlak kablo: köşeye uzaklık çaprazdır, önünde olmayan parça sayılmaz."""
        parts = {'yan': [1.0, -2.0, 0.0, 2.0, -1.0, 5.0], 'kose': [0.6, -2.0, 0.0, 2.0, -1.0, 0.2], 'ic': [-1.0, -2.0, 0.0, 1.0, -1.0, 5.0], 'uzak': [0.0, -9.0, 0.0, 1.0, -8.0, 5.0], 'arka': [0.0, 1.0, 0.0, 1.0, 2.0, 5.0]}
        got = room.beside((0.0, 0.0, 1.0), 0.8, parts, length=3.0)
        self.assertEqual({k: round(v, 3) for k, v in got.items()}, {'yan': 0.6, 'kose': 0.6, 'ic': -0.4})

    def test_cable_has_room_beside_the_processor(self):
        """Takılı fişten düz çıkan 3 mm'de her parça en az 0,3 mm uzakta. Parça taşınınca README'deki sayılar da değişmeli."""
        parts = room.bodies()
        gaps = room.beside(room.start_point(room.boxes()['J5']), 0.81, {k: b for k, b in parts.items() if k not in ('J5', 'kart')})
        self.assertGreaterEqual(min(gaps.values()), 0.3)
        self.assertEqual({k: round(v, 2) for k, v in gaps.items() if v < 0.5}, {'L101': 0.39, 'C111': 0.39, 'U1': 0.32})

    def test_bodies_are_inside_the_measured_boxes(self):
        boxes, bodies = room.boxes(), room.bodies()
        self.assertEqual(set(boxes), set(bodies))
        for ref, b in bodies.items():
            self.assertTrue(all(b[i] >= boxes[ref][i] - 1e-4 and b[i + 3] <= boxes[ref][i + 3] + 1e-4 for i in range(3)), ref)
        self.assertEqual([round(v, 2) for v in bodies['U1'][:2] + bodies['U1'][3:5]], [-6.1, 8.3, 0.9, 15.3])


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(room.RESULT.read_text(encoding='utf-8'))

    def test_record_belongs_to_todays_drawing(self):
        self.assertEqual(room.stale(self.data), [])

    def test_every_size_and_antenna_is_there(self):
        self.assertEqual(set(self.data['bedenler']), set(room.budget.R_I))
        for s in self.data['bedenler'].values():
            self.assertEqual(set(s['antenler']), set(room.ANTENNAS))

    def test_verdict_follows_the_numbers(self):
        for name in room.ANTENNAS:
            least = min((s['antenler'][name] or {'metale_mm': 0.0})['metale_mm'] for s in self.data['bedenler'].values())
            self.assertEqual(self.data['ozet'][name]['en_az_metale_mm'], least)
            self.assertEqual(self.data['ozet'][name]['g2_3mm'], least >= room.RULE)

    def test_probe_moved_the_answer(self):
        s = self.data['sinama']
        self.assertLess(s['metal_eklenince_mm'], s['once_mm'] - 0.5)
        self.assertGreater(s['duvarsiz_yol'], 0)
        self.assertEqual(s['duvarla_yol'], 0)


if __name__ == '__main__':
    unittest.main()
