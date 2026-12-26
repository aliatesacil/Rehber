"""Kartı gövdede tutan kanca, dayanak ve baskıların denemesi: kuvvet dengesi, sapma zinciri, montaj hareketi ve kayıt."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts' / 'mechanical'), str(ROOT / 'scripts' / 'hardware')]
import v84_board_holder as holder  # noqa: E402
import v84_electronics_budget as budget  # noqa: E402


class Balance(unittest.TestCase):
    def test_a_lever_is_solved_exactly(self):
        """Ortadan 1 N yukarı itilen çubuğu iki uçtaki kanca yarı yarıya tutar; kanca yalnız bir yandaysa denge yoktur."""
        down = [('a', (0.0, 0.0), -1), ('b', (10.0, 0.0), -1)]
        self.assertAlmostEqual(holder.balance([((5.0, 0.0), 1.0)], down)['a'], 0.5, places=6)
        self.assertIsNone(holder.balance([((5.0, 0.0), 1.0)], down[:1]))
        self.assertIsNone(holder.balance([((5.0, 0.0), 1.0)], [('a', (0.0, 0.0), 1), ('b', (10.0, 0.0), 1)]))     # yanlış yönde temas tutmaz

    def test_board_is_held_without_the_speaker(self):
        """Yaylar 0,39-1,00 N, botlar 0-0,50 N: hoparlör sayılmadan da her birleşimde denge var."""
        rows = holder.cases(speaker=False)
        self.assertEqual(len(rows), 2 ** 5)
        self.assertEqual([r['yuk'] for r in rows if r['kuvvet'] is None], [])

    def test_posts_and_rests_are_needed(self):
        """Hoparlör sayılmayınca baskısız ya da dayanaksız her yük taşınmaz: ikisi de süs değildir."""
        for kind in ('baski', 'dayanak'):
            rows = holder.cases(speaker=False, without=(kind,))
            self.assertTrue(any(r['kuvvet'] is None for r in rows), kind)


class Strength(unittest.TestCase):
    def test_hook_bending(self):
        """1 N, 1,4 mm kol, 1 × 1 mm kesit: 6·1·1,4 = 8,4 MPa."""
        self.assertAlmostEqual(holder.hook_stress(1.0, [0.0, 1.4, 1.0, 2.4]), 8.4, places=6)

    def test_hooks_stay_well_below_yield(self):
        """Polikarbonatın akması ≈60 MPa (varsayım); en kötü birleşimde yarısından az."""
        for mpa in holder.calculated()['kanca_gerilmesi_mpa']:
            self.assertLess(mpa, 30.0)


class Chain(unittest.TestCase):
    def test_hook_on_the_base_beats_a_post_on_the_lid(self):
        base, lid = holder.chain('taban'), holder.chain('kapak')
        self.assertLess(base['rss_mm'], holder.SPRING_ROOM)
        self.assertLess(base['en_kotu_mm'], lid['en_kotu_mm'])
        self.assertAlmostEqual(base['rss_mm'], math.sqrt(sum(v * v for v in base['paylar_mm'].values())), places=3)

    def test_worst_case_is_not_hidden(self):
        """En kötü durum yayın payını aşıyorsa kayıtta öyle yazar."""
        c = holder.chain('taban')
        self.assertEqual(c['en_kotu_sigar'], c['en_kotu_mm'] <= holder.SPRING_ROOM)

    def test_gaps_hardly_lift_the_springs(self):
        """Hoparlör yerindeyken yaylar hizasında kart kalkamaz; hoparlör hiç tutmasa da baskının 0,1 mm'lik boşluğundan az kalkar."""
        self.assertLess(max(holder.play(True)), 0.01)
        alone = holder.play(False)
        self.assertGreater(max(alone), 0.0)
        self.assertLess(max(alone), holder.POST_GAP)


class Room(unittest.TestCase):
    def test_a_part_under_a_hook_is_reported(self):
        boxes = {'X1': [-7.6, 2.0, 3.4, -7.0, 2.6, 3.9], 'X2': [0.0, 10.0, 3.4, 1.0, 11.0, 3.9]}
        self.assertIn('X1', {r for r, _ in holder.crowded(boxes)})
        self.assertNotIn('X2', {r for r, _ in holder.crowded(boxes)})

    def test_far_side_parts_do_not_count(self):
        """Alt yüzdeki parça üst yüzdeki kancaya engel değildir."""
        self.assertEqual(holder.crowded({'X1': [-7.6, 1.6, 1.6, -7.0, 2.2, 2.6]}), [])

    def test_slot_is_wider_than_the_thickest_board(self):
        for name, gap in holder.slots().items():
            self.assertGreaterEqual(gap, budget.geometry()['pcb']['t'] * 1.10, name)


class Assembly(unittest.TestCase):
    def test_path_ends_at_home_and_starts_clear_of_the_hooks(self):
        first, last = holder.POSES[0], holder.POSES[-1]
        hook = max(k[3] for k in holder.AREAS['KANCALAR'])
        self.assertGreater(budget.geometry()['pcb']['y0'] + first[1], hook)
        self.assertEqual(tuple(last), (0.0, 0.0, 0.0))

    def test_turning_keeps_the_pivot(self):
        p = holder.moved((0.0, holder.PIVOT[0], holder.PIVOT[1]), (5.0, 0.0, 0.0))
        self.assertAlmostEqual(p[1], holder.PIVOT[0])
        self.assertAlmostEqual(p[2], holder.PIVOT[1])
        far = holder.moved((0.0, holder.PIVOT[0] + 10, holder.PIVOT[1]), (5.0, 0.0, 0.0))
        self.assertGreater(far[2], holder.PIVOT[1])                                  # kameraya bakan uç kalkar

    def test_board_top_passes_under_the_hooks(self):
        g = budget.geometry()['pcb']
        for pose in holder.POSES:
            for k in holder.AREAS['KANCALAR']:
                for y in (k[1], k[3]):
                    if y < g['y0'] + pose[1]:
                        continue                                                     # kartın kenarı henüz kancaya gelmedi
                    self.assertLessEqual(holder.top_at(y, pose), g['z0'] + g['t'] + 1e-9, (pose, y))


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(holder.RESULT.read_text(encoding='utf-8'))

    def test_record_belongs_to_todays_drawings(self):
        self.assertEqual(holder.stale(self.record), [])
        old = copy.deepcopy(self.record)
        old['girdi']['tutucu_sha256'] = '0'
        self.assertEqual(holder.stale(old), ['tutucu_sha256'])

    def test_new_layout_needs_only_the_assembly_again(self):
        old = copy.deepcopy(self.record)
        old['girdi']['kart_sha256'] = '0'
        seen = []
        new = holder.board_again(old, lambda size: seen.append(size) or 0.0)
        self.assertEqual((sorted(seen), holder.stale(new)), (sorted(budget.R_I), []))
        old['girdi']['govde_sha256'] = '0'
        with self.assertRaises(ValueError):
            holder.board_again(old, lambda size: 0.0)

    def test_nothing_collides_in_any_size(self):
        self.assertEqual(list(self.record['bedenler']), list(budget.R_I))
        for size, row in self.record['bedenler'].items():
            self.assertEqual(row['cakisma_mm3'], {name: 0.0 for name in holder.CHECKS}, size)
            self.assertTrue(row['taban']['kapali'] and row['kapak']['kapali'], size)
            self.assertEqual(row['taban']['govde_sayisi'], 1, size)
            self.assertEqual(row['kapak']['govde_sayisi'], 1, size)

    def test_board_can_be_put_in(self):
        for size, row in self.record['bedenler'].items():
            self.assertEqual(row['montaj_mm3'], 0.0, size)

    def test_broken_on_purpose_is_caught(self):
        for size, row in self.record['bedenler'].items():
            self.assertGreater(row['sinama']['kanca_alcak_mm3'], 0.05, size)
            self.assertGreater(row['sinama']['egmeden_montaj_mm3'], 0.05, size)

    def test_layout_leaves_room(self):
        self.assertEqual(self.record['engelleyen_parcalar'], [list(r) for r in holder.crowded()])


if __name__ == '__main__':
    unittest.main()
