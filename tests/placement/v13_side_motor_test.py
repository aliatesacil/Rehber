"""v13'ün sağ yan motoru (hardware/v13-modullu/yon-motoru.json): sığıyor mu, açılışta dönmez mi, su yolu kapalı mı, bedel gizlenmiyor mu?"""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_cost as cost  # noqa: E402
import v13_module_fit as fit  # noqa: E402
import v13_side_motor as side  # noqa: E402

NOTE = ROOT / 'hardware/v13-modullu/YON_TITRESIMI.md'


class SideMotor(unittest.TestCase):
    def setUp(self):
        self.y = side.load()
        self.note = NOTE.read_text(encoding='utf-8')

    def changed(self, *path, value):
        y = copy.deepcopy(self.y)
        node = y
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        return side.errors(y, with_cad=False)

    def assertReported(self, words, *path, value):
        found = self.changed(*path, value=value)
        self.assertTrue(any(words in e for e in found), (words, found))

    def test_the_add_on_passes_every_check_of_the_watch(self):
        self.assertEqual(side.errors(self.y), [])

    def test_the_main_layout_is_untouched(self):
        d = fit.load()
        self.assertNotIn('yan_kart', d['parcalar'])
        self.assertNotIn(3, [b['gpio'] for b in d['bacaklar'].values()])
        side.merged(self.y, d)
        self.assertEqual(d, fit.load())

    def test_the_two_motors_sit_on_opposite_sides(self):
        self.assertEqual(self.y['elektrik']['bacak'], {'gpio': 3, 'ped': 'D2', 'etkin': 'yuksek'})
        turned = fit.load()
        turned['parcalar']['motor']['kose'][1] = 3.0                # başparmak yarısı: ikisi aynı yanda kalır
        self.assertTrue(any('aynı yanda' in e for e in side.place_errors(self.y, turned, side.station.load())))

    def test_there_is_no_room_for_a_second_motor_in_the_case(self):
        d = fit.load()
        self.assertIsNone(side.spare_place(d, (10.0, 10.0, 3.0)))
        self.assertIsNotNone(side.spare_place(d, (3.0, 3.0, 2.0)))      # arama bir yer bulabiliyor
        del d['parcalar']['motor']
        self.assertIsNotNone(side.spare_place(d, (10.0, 10.0, 3.0)))    # ilk motorun kendi yeri

    def test_the_motor_cannot_start_by_itself(self):
        v = side.electric(self.y)
        self.assertLess(v['acilis_v'], 0.01)
        self.assertGreater(v['sd_direnci_takiliysa_v'], 1.0)          # bu yüzden D2 lehimden önce ölçülür
        self.assertReported('kendiliğinden', 'elektrik', 'r_toprak_ohm', value=1e7)
        self.assertReported('çekili', 'elektrik', 'sd_cekme_takili', value=True)
        self.assertReported('tam açılmıyor', 'elektrik', 'r_baz_ohm', value=10000)
        self.assertReported('birden', 'elektrik', 'ikisi_birden', value=True)
        self.assertIn('R11', self.note)

    def test_broken_designs_are_reported(self):
        self.assertReported('yan_kart / işlemci kartı', 'kart', 'kose', value=[33.0, 12.9, 8.6])
        self.assertReported('kayışa çok yakın', 'gecis', 'z', value=5.5)
        self.assertReported('kulağının', 'gecis', 'x', value=[37.5, 40.5])
        self.assertReported('birbirine', 'gecis', 'x', value=[27.0, 29.0])
        self.assertReported('bandı', 'kapsul', 'kapak', value=[23.0, 11.6, 1.0])
        self.assertReported('kayış kapsülden', 'kapsul', 'kayis', value=[22.0, 4.0])
        self.assertReported('kablo kapsülün', 'dis_kablo', 'cap', value=3.0)
        self.assertReported('iki motorun arası', 'yer', 'bilek_cevresi_mm', value=[100, 200])
        self.assertReported('ray', 'kapsul', 'en', value=32.0)
        self.assertReported('deliklerin önünde bitmiyor', 'kablolar', 'yon_motor', 'yol', value=[[33.2, 14.0, 10.3], [28.5, 14.0, 10.3], [28.5, 30.0, 10.3]])
        self.assertReported('isi_anahtari ile çakışıyor', 'kablolar', 'yon_motor', 'yol', value=[[33.2, 14.0, 9.6], [28.5, 14.0, 9.6], [28.5, 1.7, 9.6], [28.5, 1.4, 9.4]])
        self.assertReported('D2', 'kablolar', 'yon_d2', 'yol', value=[[44.0, 15.0, 2.1], [44.0, 15.0, 3.4], [48.0, 16.96, 3.4]])

    def test_the_drawing_is_current_and_its_own_breaks_are_caught(self):
        self.assertEqual(side.cad_errors(self.y), [])
        moved = copy.deepcopy(self.y)
        moved['kapsul']['boy'] = 16.0
        self.assertIn('eski', side.cad_errors(moved)[0])
        r = side.result()
        self.assertTrue(side.cad_errors(self.y, {**r, 'motor_boslugu_mm3': {'kapali': [], 'epoksisiz': []}}))
        self.assertTrue(side.cad_errors(self.y, {**r, 'cakisma_mm3': {**r['cakisma_mm3'], 'kart': 1.0}}))

    def test_the_sizes_in_the_drawing_file_are_those_of_the_record(self):
        text = side.SCAD.read_text(encoding='utf-8')
        for name, value in side.defines(self.y).items():
            found = re.search(rf'\b{name} = ([^;]+);', text)
            self.assertTrue(found, name)
            self.assertEqual(json.loads(found[1]), value, name)

    def test_the_price_is_a_separate_option_and_the_limit_is_not_hidden(self):
        base = cost.load()
        self.assertFalse([r for r in base['kalemler'] if 'kapsül' in r['ad'].lower()])
        self.assertLess(side.money(self.y, 'aletler_var')['yuksek'], cost.LIMIT)
        for way in ('ucretli', 'kendimiz'):
            self.assertGreater(side.money(self.y, way)['yuksek'], cost.LIMIT)
        self.assertGreater(side.money(self.y, 'kendimiz')['yuksek'] - sum(x for _, x in side.savings(base)), cost.LIMIT)
        for way in ('ucretli', 'aletler_var', 'kendimiz', 'ikisi'):
            for v in (*side.extra_tl(self.y, way).values(), *side.money(self.y, way).values()):
                self.assertIn(cost.tl(v).split()[0], self.note, way)
        for _, v in side.savings(base):
            self.assertIn(cost.tl(v), self.note)
        self.assertAlmostEqual(cost.total(base, options=(side.OPTION,))['yuksek'], side.money(self.y)['yuksek'], places=1)
        self.assertReported('seçeneği', 'iscilik', 'fiyat', value=100.0)

    def test_the_bench_rule_cannot_be_passed_by_guessing(self):
        t = self.y['deney']
        self.assertLess(side.tail(t['deneme'], t['en_az_dogru'], 0.5), 1e-6)
        self.assertAlmostEqual(side.lower_bound(40, 36), 0.786, places=2)
        self.assertAlmostEqual(side.lower_bound(40, 40), 0.05 ** (1 / 40), places=3)
        for seed in range(20):
            row = side.order(seed, t['deneme'])
            self.assertEqual(row.count('sol'), t['deneme'] // 2)
            self.assertFalse([i for i in range(len(row) - 3) if len(set(row[i:i + 4])) == 1])

    def test_the_note_claims_nothing_that_was_not_done(self):
        for word in ('IP67 dayanım', 'ölçtük', 'denendi ve'):
            self.assertNotIn(word, self.note)
        for word in ('IPX7', 'yapılmadı', 'Varsayım', 'YOL_TARIFI.md', 'GPIO3', 'DA7280'):
            self.assertIn(word, self.note)
        watch = (ROOT / 'hardware/v13-modullu/README.md').read_text(encoding='utf-8')
        for way in ('ucretli', 'aletler_var'):
            self.assertIn(cost.tl(side.money(self.y, way)['yuksek']).split()[0], watch)
        for readme in ('v13-modullu', 'v14-anakart'):
            text = (ROOT / 'hardware' / readme / 'README.md').read_text(encoding='utf-8')
            self.assertIn('YON_TITRESIMI.md', text)
            self.assertNotIn('Yol tarifi, karşıya geçme ve yön için kullanılmaz', text)


if __name__ == '__main__':
    unittest.main()
