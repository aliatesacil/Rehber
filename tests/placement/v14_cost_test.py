"""v14 bedel hesabı: elle yapılan toplam, kaydın güncelliği, 15.000 TL sınırının saklanmaması."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_cost as cost  # noqa: E402


class CostTest(unittest.TestCase):
    BOM = {'kartlar': {'ana': {'cesit': 10, 'xray': ['U1'], 'parca_bedeli_usd': 5.0}, 'nabiz': {'cesit': 2, 'xray': [], 'parca_bedeli_usd': 4.0}}}

    def test_a_small_order_by_hand(self):
        plain = cost.order(self.BOM, 2, 1, pulse=False, gps=False)
        self.assertAlmostEqual(sum(plain.values()), 51.06 + 1.728 + 15.5 + 3.32 + 10.0)
        # the receiver is soldered by hand: one per watch; the pulse board is a second design on the same panel
        self.assertAlmostEqual(sum(cost.order(self.BOM, 2, 1).values()) - sum(plain.values()), 9.9 + 16.54 + 25.75 + 3.10 + 8.0)
        self.assertAlmostEqual(cost.order_tl({'x': 100.0})[1], 3831.37 + 100 * 51.51 * 1.3 * 1.2)

    def test_the_fixed_part_of_an_order_is_paid_once(self):
        two, four = (sum(cost.order(self.BOM, n, n).values()) for n in (2, 4))
        self.assertAlmostEqual(four - two, 2 * (0.864 + 1.66 + 5.0 + 9.9 + 4.0))

    def test_the_print_quote_adds_up_and_is_not_counted(self):
        q = cost.BASKI
        self.assertAlmostEqual(sum(q['beyaz_usd'].values()), 13.15)                 # the page's own total for five watches
        self.assertAlmostEqual(q['siyah_kabuk_toplam_usd'], 13.15 - 1.92 - 3.54 + 7.08 + 9.24)
        self.assertIn('hesaba katılmadı', q['not'])
        self.assertEqual(cost.result()['baski_teklifi'], q)

    def test_five_assembled_boards_use_the_price_the_factory_showed(self):
        bom = json.loads((cost.BASE / 'bom.json').read_text(encoding='utf-8'))
        shown = sum(cost.TEKLIF['dizgi_usd'].values())
        self.assertAlmostEqual(shown, 298.78)                                       # the page's own subtotal and total
        self.assertAlmostEqual(shown + cost.TEKLIF['kart_usd'], 360.62)
        self.assertAlmostEqual(sum(cost.order(bom, 5, 5).values()), shown + 16.54 + 5 * 9.90)
        guess = sum(cost.estimate(bom, 5, 5).values())
        self.assertGreater(guess, shown + 16.54 + 5 * 9.90)                         # the estimate used for two boards errs on the dear side
        self.assertLess(guess, 1.15 * (shown + 16.54 + 5 * 9.90))

    def test_xray_gets_cheaper_only_after_the_tenth_part(self):
        self.assertAlmostEqual(cost.xray(10), 16.6)
        self.assertAlmostEqual(cost.xray(50), 16.6 + 40 * 0.83)

    def test_shared_costs_are_divided_and_the_test_body_is_made_once(self):
        one, five = cost.rest(cost.v13.load(), 1)[0], cost.rest(cost.v13.load(), 5)[0]
        rows = cost.v13.load()['kalemler'] + cost.EK           # a list: the four freight rows share one name
        body, = [cost.v13.line(r, vat=cost.KDV) for r in rows if r['ad'].startswith(cost.GOVDE)]
        shared = sum(cost.v13.line(r, vat=cost.KDV) for r in rows if r['grup'] == 'kargo' or r['ad'].startswith(cost.BIR_KEZ))
        self.assertAlmostEqual(one - five, 0.8 * shared + 0.4 * body, places=3)

    def test_parts_on_the_card_are_not_paid_twice(self):
        names = [r['ad'] for r in cost.v13.load()['kalemler']]
        self.assertTrue(all(any(n.startswith(y) for n in names) for y in cost.YERINE))

    def test_the_record_is_current_and_says_when_the_limit_is_passed(self):
        r = cost.result()
        self.assertEqual(json.loads(cost.OUT.read_text(encoding='utf-8')), json.loads(json.dumps(r)))
        both = r['secenekler']['konum ve nabız']['saat_tl']
        self.assertEqual(list(both), ['tek saat', 'iki saat, saat başına', 'beş saat, saat başına'])
        one, two, five = (both[k]['beklenen'] for k in both)
        self.assertGreater(one, two)
        self.assertGreater(two, 1.2 * cost.LIMIT)               # a small order stays far above the limit, and the record says so
        self.assertLess(five, 1.1 * cost.LIMIT)                 # the goal: not much above it

    def test_assembling_it_yourself_saves_exactly_the_paid_labour(self):
        r, d = cost.result(), cost.v13.load()
        paid, own = r['secenekler']['konum ve nabız']['saat_tl'], r['montaji_ekip_yaparsa_saat_tl']
        labour = sum(cost.v13.line(x, vat=cost.KDV) for x in d['kalemler'] if x['grup'] == 'iscilik')
        self.assertGreater(labour, 0)
        for how in paid:
            self.assertAlmostEqual(paid[how]['beklenen'] - own[how]['beklenen'], labour * (1 + d['beklenmedik_gider']), delta=1)
        five = own['beş saat, saat başına']
        self.assertLess(five['beklenen'], cost.LIMIT)
        self.assertGreater(five['yuksek'], cost.LIMIT)          # still not a promise: the high estimate passes the limit
        self.assertIn(f"≈{round(five['beklenen'], -2):,} TL".replace(',', '.'), (ROOT / 'hardware/v14-anakart/README.md').read_text(encoding='utf-8'))

    def test_the_documents_quote_the_recorded_price(self):
        saat = cost.result()['secenekler']['konum ve nabız']['saat_tl']
        five, one = (f"{round(saat[k]['beklenen'], -2):,}".replace(',', '.') for k in ('beş saat, saat başına', 'tek saat'))
        for name in ('hardware/v14-anakart/README.md', 'CHANGELOG.md', 'docs/architecture/FINAL_URUN.md'):
            text = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn(f'≈{five} TL', text, name)
            self.assertIn(f'≈{one} TL', text, name)


if __name__ == '__main__':
    unittest.main()
