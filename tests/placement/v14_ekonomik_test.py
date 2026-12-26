"""v14'ün ucuz sürümü: hangi parçalar çıkıyor, bedel elle tutuyor mu, 10.000 TL'nin koşulları saklanıyor mu, üretim dosyaları doğru mu?"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_case as case  # noqa: E402
import v14_cost as cost  # noqa: E402
import v14_ekonomik as eko  # noqa: E402
import v14_release as release  # noqa: E402

BOM = json.loads((cost.BASE / 'bom.json').read_text(encoding='utf-8'))
DESIGN = json.loads((cost.BASE / 'kicad/design.json').read_text(encoding='utf-8'))


class PartsTest(unittest.TestCase):
    def test_only_the_position_and_pulse_circuits_stay_empty(self):
        out = eko.left_out(gps=False, pulse=False)
        self.assertEqual(out, {p['ref'] for p in DESIGN if p['sheet'] == 'konum_nabiz'})
        self.assertEqual(eko.left_out(gps=True, pulse=True), set())
        self.assertEqual(eko.left_out(gps=True, pulse=False), {'F1', 'Q3', 'J9'})

    def test_every_wire_between_an_empty_place_and_the_rest_was_looked_at(self):
        """A new wire into the empty circuits must stop here until somebody has thought about what floats."""
        out = eko.left_out(gps=False, pulse=False)
        ends = {}
        for p in DESIGN:
            for net in filter(None, p['pins'].values()):
                ends.setdefault(net, [set(), set()])[p['ref'] not in out].add(p['ref'])
        shared = {net for net, (gone, kept) in ends.items() if gone and kept}
        self.assertEqual(shared, set(eko.CHECKED))
        self.assertTrue(all(eko.CHECKED.values()))

    def test_the_card_that_is_left(self):
        full, small = BOM['kartlar']['ana'], eko.card(BOM, gps=False, pulse=False)
        self.assertEqual((full['cesit'], small['cesit']), (44, 32))          # 8 kinds of the receiver, 2 of the pulse wire, 2 joined
        self.assertEqual(small['xray'], [r for r in full['xray'] if r not in ('FL1', 'U11')])
        refs = {r for s in small['satirlar'] for r in s['yerler']}
        self.assertEqual({r for s in full['satirlar'] for r in s['yerler']} - refs, eko.left_out(False, False) - {'U10', 'J9', 'C56'})
        self.assertAlmostEqual(small['parca_bedeli_usd'], sum(s['usd'] * len(s['yerler']) for s in small['satirlar']), places=3)
        self.assertEqual(eko.card(BOM, gps=True, pulse=True, join=False)['cesit'], 44)

    def test_joined_kinds_fit_the_same_place_and_are_no_weaker(self):
        known = {s['lcsc']: s for s in BOM['kartlar']['ana']['satirlar']}
        for old, new in eko.JOIN.items():
            self.assertEqual(known[old]['kilif'], known[new]['kilif'])
        self.assertEqual((known['C19702']['deger'], known[eko.JOIN['C19702']]['deger']), ('10uF 10V', '10uF 25V'))
        self.assertEqual((known['C25879']['deger'], known[eko.JOIN['C25879']]['deger']), ('2.2k', '4.7k'))
        # 4.7k is only right while no wire goes to the back cover: 0.8473 * 4700 * C < 300 ns
        self.assertLess(0.8473 * 4700 * 75e-12, 300e-9)
        self.assertIn('C25879', {s['lcsc'] for s in eko.card(BOM, gps=False, pulse=True)['satirlar']})


class CostTest(unittest.TestCase):
    def test_what_is_outside_the_card_by_hand(self):
        d = cost.v13.load()
        price = {r['ad'][:12]: r for r in d['kalemler'] + cost.EK}
        self.assertEqual(price['Nötr silikon']['fiyat_yuksek'], 350.0)
        paid, shared = eko.outside(d, 5, gps=False, pulse=False, own=False, packs=False)[0], eko.outside(d, 5, gps=False, pulse=False, own=False, packs=True)[0]
        self.assertAlmostEqual(paid, cost.rest(d, 5)[0] - 100.0)             # the receiver's copper strip is not bought
        # nine packs, each bought once at its dear price; the wire's price is read from a shop and moves by kuruş
        wire = price['Bağlantı kab']['fiyat']
        self.assertAlmostEqual(wire, 51, delta=5)
        once = [('Tuş, LED, transistör', 250.0), ('Bağlantı kablosu', wire * d['varsayilan_yuksek_carpan']), ('Nötr silikon', 350.0), ('Epoksi', 300.0), ('Su geçirmez yapışkanlı', 150.0),
                ('Şeffaf pencereler', 150.0), ('Hava geçiren', 700.0), ('Nabız penceresi', 400.0)]
        usual = 100 + wire + 200 + 150 + 60 + 50 + 300 + 200
        self.assertAlmostEqual(paid - shared, usual - sum(p for _, p in once) / 5, places=2)
        self.assertAlmostEqual(paid - eko.outside(d, 5, gps=False, pulse=False, own=True, packs=False)[0], 2000.0)

    def test_the_first_step_is_the_recorded_price_and_every_step_is_cheaper(self):
        steps = eko.result()['basamaklar']
        self.assertEqual(steps[0]['saat_tl'], cost.result()['secenekler']['konum ve nabız']['saat_tl']['beş saat, saat başına'])
        prices = [s['saat_tl']['beklenen'] for s in steps]
        self.assertEqual(prices, sorted(prices, reverse=True))
        self.assertTrue(all(s['fark'] for s in steps[1:]))

    def test_ten_thousand_is_reached_only_under_the_stated_conditions(self):
        r = eko.result()
        last = r['basamaklar'][-1]['saat_tl']
        self.assertLess(last['beklenen'], eko.TARGET)
        self.assertGreater(last['yuksek'], eko.TARGET)                       # not a promise
        self.assertGreater(r['az_yapilirsa_saat_tl']['tek saat']['beklenen'], 2 * eko.TARGET)
        self.assertGreater(last['beklenen'] + min(r['geri_eklenirse_tl'].values()), eko.TARGET)     # neither of the two fits under the target
        self.assertGreater(last['beklenen'] + r['kamera_kuryeyle_gelirse_tl']['musavirli'], eko.TARGET)
        self.assertEqual(r['bes_saatin_toplami_tl'], 5 * last['beklenen'])

    def test_the_courier_camera_by_hand(self):
        goods = (5 * 10 + 22.23) * 51.51 * 1.2
        own = goods + 1605.80 + 2800
        self.assertAlmostEqual(eko.courier_camera()['musavirsiz'], (own / 5 - 1237 * 1.2) * 1.2, delta=1)
        self.assertAlmostEqual(eko.courier_camera()['musavirli'], ((own + 3984) / 5 - 1237 * 1.2) * 1.2, delta=1)

    def test_time_is_the_longest_chain_and_guesses_are_marked(self):
        t = eko.schedule()
        self.assertEqual(t['bugunku_sira_gun'], [28 + 21 + 7, 40 + 28 + 10])
        self.assertEqual(t['hizli_sira_gun'], [3 + 21 + 4, 7 + 28 + 7])
        self.assertTrue(all(s['dayanak'] in ('okundu', 'tahmin') and s['nerede'] for s in t['isler'].values()))
        self.assertGreater(min(t['hizli_sira_gun']), 10)                     # 4 January is ten days away

    def test_the_record_is_current_and_the_documents_quote_it(self):
        r = eko.result()
        self.assertEqual(json.loads(eko.OUT.read_text(encoding='utf-8')), json.loads(json.dumps(r)))
        dots = lambda v: f'{round(v, -2):,}'.replace(',', '.')
        page = (eko.HOME / 'README.md').read_text(encoding='utf-8')
        for s in r['basamaklar']:
            self.assertIn(f"≈{dots(s['saat_tl']['beklenen'])} TL", page, s['ad'])
        last = r['basamaklar'][-1]['saat_tl']
        self.assertIn(f"{dots(last['dusuk'])}–{dots(last['yuksek'])}", page)
        self.assertIn(f"≈{dots(r['bes_saatin_toplami_tl'])} TL", page)
        for v in [*r['geri_eklenirse_tl'].values(), *r['kamera_kuryeyle_gelirse_tl'].values()]:
            self.assertIn(f'+{dots(v)} TL', page)
        for name in ('hardware/v14-anakart/README.md', 'CHANGELOG.md'):
            self.assertIn(f"≈{dots(last['beklenen'])} TL", (ROOT / name).read_text(encoding='utf-8'), name)


class FilesTest(unittest.TestCase):
    def test_the_folder_is_complete_and_built_from_the_current_design(self):
        bad, summary = eko.check()
        self.assertEqual(bad, [])
        self.assertEqual((summary['parca_cesidi'], summary['baski_dosyasi'], summary['panel_mm']), (32, 6, (70.0, 70.0)))
        self.assertEqual(summary['dizilen_parca'], 90 - len(eko.left_out(False, False) - {'U10', 'J9', 'C56'}))

    def test_the_main_card_is_the_same_card(self):
        """Same copper as the checked one: nothing has to be routed or reviewed again."""
        small = release.read_zip(eko.FOLDER / 'kart-gerber.zip')
        for name in ('F_Cu', 'B_Cu', 'F_Mask', 'F_Paste'):
            spots = release.flashes(next(d for n, d in small.items() if release.layer(n) == name).decode())
            self.assertEqual(release.missing(release.design('ana')['ped'][name], spots), [], name)

    def test_a_receiver_part_left_in_the_list_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'u'
            shutil.copytree(eko.FOLDER, folder)
            for name in ('parca-listesi.csv', 'parca-konumlari.csv'):
                path = folder / name
                path.write_text(path.read_text(encoding='utf-8') + (release.OUT / name).read_text(encoding='utf-8').split('FL1')[0].splitlines()[-1] + 'FL1' +
                                (release.OUT / name).read_text(encoding='utf-8').split('FL1', 1)[1].splitlines()[0] + '\n', encoding='utf-8')
            self.assertTrue(any('FL1' in b for b in eko.audit(folder)[0]))

    def test_the_back_cover_without_a_window_is_one_closed_body_that_clears_everything(self):
        r = eko.cover()
        self.assertEqual(eko.cover_errors(r), [])
        self.assertEqual(set(r['cakisma_mm3']), {'probe_shell', 'probe_parts'})
        bad = json.loads(json.dumps(r))
        bad['cakisma_mm3']['probe_parts'] = 0.5
        self.assertTrue(eko.cover_errors(bad))
        self.assertGreater(r['hacim_cm3'], case.result()['parcalar']['arka-kapak']['hacim_cm3'] - 0.2)
        with_window, plain = (case.result()['parcalar']['arka-kapak']['boy_mm'][2], r['boy_mm'][2])
        self.assertAlmostEqual(with_window - plain, case.S['RING'], places=2)     # the ring round the window is gone

    def test_the_solid_filter_drops_exactly_the_pulse_parts(self):
        """kapak.scad leaves out the last three bodies of PARTS; they must be the pulse board's."""
        self.assertEqual([b for _, *b in case.contents()[-3:]], [[lo, hi] for _, lo, hi in case.CHIPS.values()])
        self.assertTrue(re.search(r'len\(PARTS\) - 4', (eko.HOME / 'kapak.scad').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
