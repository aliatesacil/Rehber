"""Modüllü saatin maliyeti (hardware/v13-modullu): toplam gerçekten 15.000 TL'nin altında mı, hiçbir gider saklanmış mı?"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_cost as cost  # noqa: E402


class Cost(unittest.TestCase):
    def setUp(self):
        self.data = cost.load()

    def note(self):
        return (ROOT / 'hardware' / 'v13-modullu' / 'README.md').read_text(encoding='utf-8')

    def test_every_way_of_building_it_stays_under_the_limit_even_in_the_high_case(self):
        # kullanıcının şartı: istasyonuyla birlikte 15.000 TL'nin altı. Aşılırsa bu test gevşetilmez, kalem düşürülür.
        for way in ('ucretli', 'kendimiz', 'aletler_var'):
            t = cost.total(self.data, way)
            self.assertLess(t['beklenen'], t['yuksek'])
            self.assertLess(t['yuksek'], 15000, way)

    def test_the_shops_minimum_basket_is_not_hidden(self):
        t, note = cost.total(self.data, options=('seeed_sepeti',)), self.note()
        self.assertLess(t['beklenen'], 15000)
        self.assertGreater(t['yuksek'], 15000)
        for value in t.values():
            self.assertIn(cost.tl(value).split()[0], note)
        self.assertIn('en az 100 $', note.split('## Neden')[0])     # ilk paragrafta da yazar

    def test_building_it_ourselves_swaps_labour_for_tools(self):
        paid, own = cost.total(self.data), cost.total(self.data, way='kendimiz')
        labour = sum(cost.line(r) for r in self.data['kalemler'] if r['grup'] == 'iscilik')
        swap = (self.data['alet_seti']['fiyat'] - labour) * (1 + self.data['beklenmedik_gider'])
        self.assertAlmostEqual(own['beklenen'] - paid['beklenen'], swap)

    def test_buying_tools_and_labour_together_is_reported_not_hidden(self):
        both = cost.total(self.data, way='ikisi')
        self.assertGreater(both['yuksek'], cost.total(self.data)['yuksek'])
        self.assertIn('ikisi', cost.report(self.data))

    def test_the_written_note_quotes_the_computed_totals(self):
        note = self.note()
        for way in ('ucretli', 'kendimiz', 'aletler_var', 'ikisi'):
            t = cost.total(self.data, way)
            self.assertIn(cost.tl(t['yuksek']).split()[0], note)
        self.assertIn(cost.tl(cost.total(self.data)['beklenen']), note)

    def test_the_rated_membrane_is_an_option_with_its_price(self):
        plain, rated = cost.total(self.data), cost.total(self.data, options=('gore_zar',))
        extra = self.data['secenekler']['gore_zar']['fiyat'] * (1 + self.data['beklenmedik_gider'])
        self.assertAlmostEqual(rated['beklenen'] - plain['beklenen'], extra)
        self.assertLess(rated['beklenen'], 15000)
        self.assertIn('GORE', cost.report(self.data))

    def test_the_pocket_modem_is_an_option_and_its_worst_case_is_not_hidden(self):
        t = cost.total(self.data, options=('cep_modemi',))
        self.assertLess(t['beklenen'], 15000)
        self.assertGreater(t['yuksek'], 15000)
        note = self.note()
        for value in t.values():
            self.assertIn(cost.tl(value).split()[0], note)
        self.assertIn('aylık', self.data['secenekler']['cep_modemi']['not'])

    def test_the_station_print_is_paid_by_its_drawn_weight(self):
        import v13_station
        row = next(r for r in self.data['kalemler'] if r['grup'] == 'istasyon' and 'baskı' in r['ad'])
        self.assertGreaterEqual(row['fiyat'], v13_station.print_g() * self.data['baski_tl_g'])

    def test_vat_is_added_only_where_the_shop_price_excludes_it(self):
        base = {'adet': 2, 'fiyat': 100.0, 'kdv_dahil': False, 'dayanak': 'magaza'}
        self.assertAlmostEqual(cost.line(base), 240.0)
        self.assertAlmostEqual(cost.line({**base, 'kdv_dahil': True}), 200.0)

    def test_no_expense_group_is_left_out(self):
        groups = {r['grup'] for r in self.data['kalemler']}
        self.assertEqual(groups, {'elektronik', 'govde', 'kucuk', 'kargo', 'iscilik', 'su', 'istasyon'})
        self.assertGreaterEqual(self.data['beklenmedik_gider'], 0.15)

    def test_every_shop_must_have_a_shipping_line(self):
        self.assertEqual(cost.problems(self.data), [])
        bad = copy.deepcopy(self.data)
        bad['kalemler'] = [r for r in bad['kalemler'] if r['grup'] != 'kargo']
        self.assertTrue(any('kargo' in p for p in cost.problems(bad)))

    def test_shop_prices_need_a_link_date_and_stock(self):
        for key in ('adres', 'okundu', 'stok'):
            bad = copy.deepcopy(self.data)
            row = next(r for r in bad['kalemler'] if r['dayanak'] == 'magaza')
            row[key] = ''
            self.assertTrue(cost.problems(bad), key)

    def test_a_part_that_is_out_of_stock_is_refused(self):
        bad = copy.deepcopy(self.data)
        next(r for r in bad['kalemler'] if r['dayanak'] == 'magaza')['stok'] = 'yok'
        self.assertTrue(any('stok' in p for p in cost.problems(bad)))

    def test_the_order_list_is_the_one_in_the_cost_record(self):
        text = cost.ORDER.read_text(encoding='utf-8')
        self.assertEqual(cost.order_text(self.data, text), text)              # eskiyse: v13_module_cost.py --siparis
        self.assertIn('2.348,28 | 2.348,28 |', text)
        for r in self.data['kalemler']:
            if r['grup'] != 'kargo':
                self.assertIn(r['ad'], text)

    def test_nothing_unmeasured_or_unpriced_is_in_the_first_order(self):
        first = [r for r in self.data['kalemler'] if r['sira'] == 1 and r['grup'] != 'kargo']
        self.assertTrue(all(r['dayanak'] == 'magaza' and r['stok'] == 'var' for r in first))
        for word in ('reçine', 'Deneme baskısı', 'Kayış'):                    # parça ölçülmeden yaptırılmaz
            self.assertTrue(all(r['sira'] == 3 for r in self.data['kalemler'] if word in r['ad']), word)
        bad = copy.deepcopy(self.data)
        next(r for r in bad['kalemler'] if 'İnce tel' in r['ad'])['sira'] = 1
        self.assertTrue(any('ilk siparişte' in p for p in cost.problems(bad)))

    def test_enough_thermal_switches_are_bought_for_one_to_pass(self):
        # 35–45 °C arasında eşit olasılıkla açan parçanın 37–43 °C sınavını geçme payı 0,6'dır.
        n = next(r for r in self.data['kalemler'] if 'KSD9700' in r['ad'])['adet']
        self.assertGreater(1 - 0.4 ** n, 0.9)

    def test_estimates_carry_a_wider_high_case(self):
        for r in self.data['kalemler']:
            if r['dayanak'] == 'tahmin':
                self.assertGreaterEqual(r['fiyat_yuksek'], 1.3 * r['fiyat'], r['ad'])


if __name__ == '__main__':
    unittest.main()
