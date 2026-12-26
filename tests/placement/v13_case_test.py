"""v13 saatinin kasası ve kamera kapağı (hardware/v13-modullu/kasa): kayıt güncel mi, bozuk ölçü yakalanıyor mu? OpenSCAD gerekmez."""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_case as case  # noqa: E402
import v13_module_cost as cost  # noqa: E402


class CaseTest(unittest.TestCase):
    def setUp(self):
        self.d, self.su, self.ist, self.r = case.fit.load(), case.water.load(), case.station.load(), case.result()

    def reported(self, words, **changes):
        d = copy.deepcopy(self.d)
        d['kasa']['olcu'].update(changes)
        found = case.design_errors(d, self.su, self.ist)
        self.assertTrue(any(words in e for e in found), (changes, found))

    # ---- kayıt
    def test_the_drawn_case_has_no_open_error(self):
        self.assertEqual(case.errors(self.r, self.d, self.su, self.ist), [])

    def test_the_record_belongs_to_these_sizes(self):
        self.assertEqual(case.SIZES.read_text(encoding='utf-8'), case.sizes(self.d))
        for change in (lambda d: d['kasa']['olcu'].update(surgu_yol=11.7), lambda d: d['parcalar']['pil']['boyut'].__setitem__(2, 5.7), lambda d: d.update(duvar_mm=2.1)):
            d = copy.deepcopy(self.d)
            change(d)
            self.assertEqual(case.cad_errors(self.r, d, self.ist), ['katı model eski: v13_case.py --cad ile yeniden üretin'])

    def test_nothing_overlaps_and_every_probe_was_run(self):
        self.assertEqual(set(self.r['cakisma_mm3']), set(case.PROBES) | set(case.DOCKED))
        self.assertEqual({v for v in self.r['cakisma_mm3'].values()}, {0.0})
        for name in ('kabuk_parca', 'istasyon_yolu', 'gorus_kapali'):
            bad = copy.deepcopy(self.r)
            bad['cakisma_mm3'][name] = 0.2
            self.assertTrue(any(name in e for e in case.cad_errors(bad, self.d, self.ist)))

    def test_the_camera_cover_cannot_come_off_in_any_direction(self):
        self.assertEqual(set(self.r['tutma_mm3']), set(case.HOLDS))
        self.assertGreater(min(self.r['tutma_mm3'].values()), 0)
        bad = copy.deepcopy(self.r)
        bad['tutma_mm3']['tutar_yukari'] = 0.0
        self.assertTrue(any('tutan bir şey yok' in e for e in case.cad_errors(bad, self.d, self.ist)))

    def test_the_inside_is_a_closed_space(self):
        self.assertTrue(self.r['su_yolu']['kapali'])
        self.assertTrue(any('su yolu' in e for e in case.cad_errors({**self.r, 'su_yolu': {'kapali': False}}, self.d, self.ist)))

    def test_the_checks_caught_every_deliberate_mistake(self):
        self.assertGreaterEqual(len(self.r['bilincli_bozma']), 15)
        self.assertEqual(set(self.r['bilincli_bozma']), set(case.BREAKS))
        self.assertTrue(all(b['yakalandi'] for b in self.r['bilincli_bozma'].values()))

    def test_a_thin_wall_or_an_open_body_is_reported(self):
        bad = copy.deepcopy(self.r)
        bad['parcalar']['ust-kabuk']['en_ince_mm'].append([0.6, [5.0, 5.0, 11.0]])
        self.assertTrue(any('0.6 mm duvar' in e for e in case.cad_errors(bad, self.d, self.ist)))
        bad['parcalar']['arka-kapak']['kapali_ag'] = False
        self.assertTrue(any('kapalı tek gövde değil' in e for e in case.cad_errors(bad, self.d, self.ist)))

    def test_every_printed_part_was_sliced(self):
        self.assertEqual(set(self.r['dilimleme']), set(case.RESIN) | set(case.PETG))
        for n in self.r['dilimleme']:
            self.assertTrue((case.STL / f'{n}.stl').exists())

    # ---- tuşlar
    def test_read_is_a_hollow_with_a_dot_and_stop_a_raised_bar(self):
        k = case.case(self.d)
        self.assertGreater(k['oku_cukur'], 0)
        self.assertGreater(k['dur_kabarik'], 0)
        self.reported('OKU noktası', oku_nokta=[3.0, 0.6])
        self.reported('DUR çubuğu', dur_cubuk=[0.9, 3.0, 0.6])
        self.reported('elle ayrılmaz', oku_cukur=0.0)

    def test_a_board_that_would_come_loose_under_a_hard_press_is_reported(self):
        walls = copy.deepcopy(case.case(self.d)['tus_duvarlari'])
        walls[3][2] = walls[3][0] + 1.0
        walls[2][2] = walls[2][0] + 2.8
        self.reported('zorlamada', tus_duvarlari=walls)

    # ---- kamera kapağı
    def test_the_open_cover_is_out_of_the_picture_and_the_closed_one_hides_it(self):
        self.reported('açıkken', surgu_yol=8.6)
        self.reported('kapalıyken', surgu_kapali_on=52.0)
        self.reported('durdurucu', surgu_yol=13.5)

    def test_the_cover_neither_slides_by_itself_nor_needs_strength(self):
        c = case.cover(self.d)
        self.assertTrue(case.EASY_N[0] <= c['itme_n'] <= case.EASY_N[1])
        self.assertGreater(c['kendi_agirliginin_kati'], 100)          # sallanan kolda da yerinde durur
        self.reported('N ile oynuyor', dil=[8.4, 4, 0.6])
        self.reported('N ile oynuyor', dil=[8.4, 6, 1.2])
        self.reported('esniyor', dil_burnu=[0.9, 0.6, 40, 3])
        self.reported('tırnağı', surgu_tirnak=[5.6, 1.3])

    def test_the_force_range_counts_the_tongue_and_the_plastic_too(self):
        # 26 Aralık 2026: aralık yalnız oyunu sayıyordu; dilin kalınlığı ve E katılınca 6,5 N ve %1,6 çıkıyordu.
        h, k, c = self.d['kasa']['surgu_hesabi'], case.case(self.d), case.cover(self.d)
        arm, reach = k['dil'][0] - k['dil_burnu'][0], k['dil_burnu'][1] + k['surgu_bosluk']
        thick = k['dil'][2] + h['dil_payi_mm']
        self.assertAlmostEqual(c['gerinim'], 1.5 * thick * reach / arm ** 2)
        self.assertLessEqual(c['gerinim'], h['en_cok_gerinim'])
        self.assertLessEqual(c['itme_en_cok_n'], case.EASY_N[1])      # bastırırken de tek parmak yeter
        self.assertLess(h['e_en_az_mpa'], h['e_mpa'])
        self.assertLess(c['itme_en_az_n'], c['itme_n'])
        self.reported('N ile oynuyor', dil=[8.0, 7.0, 0.8])            # önceki dil
        self.reported('esniyor', dil=[8.0, 7.0, 0.8])

    def test_one_of_the_four_covers_fits_whatever_the_two_prints_do(self):
        h, series = self.d['kasa']['surgu_hesabi'], case.case(self.d)['tirnak_serisi']
        self.assertEqual(h['baski_payi_mm'], [0.2, 0.2])              # kapak ve sırt ayrı basılır; v14_case.py ile aynı kural
        self.assertEqual(len(series), 4)
        rows = case.cover_choice(self.d)
        self.assertLessEqual(rows[0]['pay'], -0.4 + 1e-9)
        self.assertGreaterEqual(rows[-1]['pay'], 0.4 - 1e-9)
        self.assertTrue(all(r['kapak'] for r in rows))
        self.assertGreaterEqual(min(r['oyun'] for r in rows), h['kayma_payi_mm'] - 1e-9)
        self.assertGreaterEqual(min(r['esneme'] for r in rows), 0.25)
        for old in ([1.3], [0.85, 0.95, 1.05]):
            self.reported('kapak', tirnak_serisi=old)
        layer = 0.2                                                    # ayak izi: dilimleyicinin katmanı
        k = case.case(self.d)
        for t in series:
            height = self.d['kasa']['olcu']['surgu_et'] + case.cover(self.d)['sirt_ustu_z'] - self.d['ic_mm'][2] - self.d['kapak_mm'] - t
            self.assertAlmostEqual(height / layer, round(height / layer), places=6)
        self.assertEqual(set(self.r['kapaklar']), {'1', '2', '3', '4'})
        self.assertEqual([p['nokta'] for p in self.r['kapaklar'].values()], [1, 2, 3, 4])      # katı modelden sayıldı
        bad = copy.deepcopy(self.r)
        bad['kapaklar']['4']['nokta'] = 0
        self.assertTrue(any('nokta' in e for e in case.cad_errors(bad, self.d, self.ist)))
        self.assertIn(k['surgu_tirnak'][1], series)

    def test_the_tongue_still_holds_when_the_cover_is_lifted(self):
        # 26 Aralık 2026: ilk çizimde yukarı oyun 0,3, burun 0,3 mm idi; kapak kalkınca dil hiç esnemeden kayıyordu.
        c = case.cover(self.d)
        k = case.case(self.d)
        self.assertAlmostEqual(c['esneme_mm'], k['dil_burnu'][1] + k['surgu_bosluk'] - c['oyun_mm'])
        self.assertGreater(c['en_az_esneme_mm'], 0)                   # en gevşek baskıda
        self.reported('dil onu tutmaz', dil_burnu=[0.9, 0.1, 40, 3])
        self.reported('dil onu tutmaz', sirt_boyun_h=1.6)
        self.reported('yerine oturmaz', dil_cukuru=0.2)
        bad = copy.deepcopy(self.r)
        bad['tutma_mm3']['tutar_dil'] = 0.005
        self.assertTrue(any('tutar_dil' in e for e in case.cad_errors(bad, self.d, self.ist)))

    def test_only_a_closed_cover_uncovers_the_ribs(self):
        self.reported('elle ayrılmaz', tirtik=[30, 40, 5, 0.8, 0.4, 2.4])
        self.reported('elle ayrılmaz', tirtik=[27.6, 35.7, 5, 0.8, 0.1, 2.4])
        self.reported('tırtığa takılır', tirtik=[27.6, 35.7, 5, 0.8, 0.4, 1.2])

    def test_a_microphone_hole_that_is_not_over_the_microphone_is_reported(self):
        self.reported('mikrofon', mikrofon=[46.6, 17.0])
        self.reported('mikrofon', mikrofon=[43.6, 14.0])

    def test_the_document_gives_the_height_of_the_light(self):
        led, top = self.d['parcalar']['led'], self.d['ic_mm'][2] + self.d['kapak_mm']
        words = f"{led['kose'][2] + led['boyut'][2] - top:.1f} mm".replace('.', ',')
        self.assertIn(words, led['olcu'])
        self.assertIn(f'{words} çıkan LED', self.readme())

    def test_the_document_says_who_picks_the_cover_and_which_wires_have_no_drawn_way(self):
        text = self.readme()
        self.assertIn('ekip montajda', text.split('#### Hangi kapak takılır?')[1].split('\n### ')[0])
        cables = text.split('### Kablolar')[1].split('\n### ')[0]
        self.assertNotIn('D0–D6), ', cables)
        for words in ('D0', 'D1', 'D3', 'D4', 'D5', 'D6', 'Çizilmeyenler', f"{len(self.d['kablolar']) - 2} kablo ya da tel demeti"):
            self.assertIn(words, cables)

    def test_the_cover_has_no_sharp_edge(self):
        self.assertEqual(set(self.r['keskin_kenar_mm']), {'kapak 1', 'kapak 2', 'kapak 3', 'kapak 4', 'kapak-durdurucu'})
        bad = copy.deepcopy(self.r)
        bad['keskin_kenar_mm']['kapak-durdurucu'] = 43.0
        self.assertTrue(any('keskin kenar' in e for e in case.cad_errors(bad, self.d, self.ist)))

    def test_the_cover_has_no_magnet(self):
        self.assertNotIn('mıknatıs', ' '.join(r['ad'] for r in cost.load()['kalemler'] if 'kapağı' in r['ad']))
        self.assertIn('mıknatıs yok', self.readme())

    # ---- hareket sensörü
    def test_the_drawn_sensor_direction_is_the_one_the_program_uses(self):
        y = self.d['kasa']['ivme_yonu']
        config = (ROOT / 'firmware/esp32/RehberPoc/Config.h').read_text(encoding='utf-8')
        value = lambda name: int(re.search(rf'#define {name} (-?\d+)', config).group(1))  # noqa: E731
        self.assertEqual('XYZ'[value('REHBER_IMU_TOF_AXIS')], y['ele_dogru_cip_ekseni'])
        self.assertEqual(value('REHBER_IMU_TOF_SIGN'), y['isaret'])
        board = (ROOT / 'firmware/poc/XiaoS3Board.h').read_text(encoding='utf-8')
        self.assertIn('IMU_TO_HAND[3]={0,1,0},IMU_OUT_OF_LID[3]={0,0,1}', board)
        self.assertIn('kartta denenmedi', self.readme())

    def test_a_sensor_turned_round_is_reported(self):
        d = copy.deepcopy(self.d)
        d['kasa']['ivme_yonu']['isaret'] = -1
        self.assertTrue(any('sensörünün yönü' in e for e in case.design_errors(d, self.su, self.ist)))
        self.reported('dirseğe', ivme_delikleri=[[35.55, 32.8], [51.05, 32.8]])
        self.reported('kartın dışında', ivme_delikleri=[[31.0, 21.2], [46.5, 21.2]])

    def test_the_strap_and_the_sensor_pins_have_room(self):
        self.reported('kayışa', kulak_ara=22.2)
        self.reported('kayışa', kulak_ara=25.0)
        self.reported('pimi deliğe', ivme_pimi=[1.45, 2.6])
        self.reported('halka', mercek_halkasi=0.2)
        self.reported('kanalı derin', kanal_derinligi=0.8)

    # ---- su, istasyon, pil
    def test_the_water_record_may_not_claim_more_glue_than_is_drawn(self):
        for name in ('ek_yeri', 'kamera', 'tus_oku', 'mikrofon'):
            su = copy.deepcopy(self.su)
            su['acikliklar'][name]['bant_mm'] = 3.0
            self.assertTrue(any(name in e and 'çizimde' in e for e in case.design_errors(self.d, su, self.ist)), name)

    def test_the_station_knows_the_whole_ridge_with_the_cover_at_both_ends(self):
        c, seen, wall = case.cover(self.d), case.station.docked(self.d)['cikinti'], self.d['duvar_mm']
        length = self.r['parcalar']['ust-kabuk']['boy_mm'][0]
        self.assertLessEqual(seen['y'][0], c['y'][0] + wall + 1e-9)
        self.assertGreaterEqual(seen['z'][1], length - wall - c['x_acik'][0] - 1e-9)
        self.assertLessEqual(seen['z'][0], length - wall - c['x_kapali'][1] + 1e-9)

    # ---- bedel ve belge
    def test_the_prints_are_paid_by_their_drawn_size(self):
        d = cost.load()
        price = lambda name: next(r['fiyat'] for r in d['kalemler'] if r['ad'].startswith(name))  # noqa: E731
        resin = sum(self.r['parcalar'][n]['hacim_cm3'] for n in case.RESIN) * (1 + d['recine_destek_payi']) * d['recine_tl_ml']
        grams = lambda names: sum(self.r['dilimleme'][n]['gram'] for n in names) * d['baski_tl_g']  # noqa: E731
        self.assertGreaterEqual(price('Su geçirmez reçine gövde'), resin)
        spare = 3 * self.r['dilimleme']['kamera-kapagi-seti']['gram'] / 4 * d['baski_tl_g']       # dört kapağın üçü denemedir
        self.assertGreaterEqual(price('Deneme baskısı'), grams(case.RESIN))
        self.assertGreaterEqual(price('Kamera kapağı'), grams(case.PETG) - spare)
        self.assertGreaterEqual(price('Deneme baskısı') + price('Kamera kapağı'), grams(case.RESIN) + grams(case.PETG))

    def readme(self):
        return (case.CASE.parent / 'README.md').read_text(encoding='utf-8')

    def test_the_documents_give_these_sizes_and_do_not_say_it_was_made(self):
        o, text = case.fit.outer(self.d), self.readme()
        size = f"{o['uzunluk']:.1f} × {o['genislik']:.1f} × {o['kalinlik']:.1f} mm".replace('.', ',')
        for words in (size, f"{o['kamera_ustu']:.1f} mm".replace('.', ','), 'hiçbiri basılmadı', 'parça gelince doğrulanacak'):
            self.assertIn(words, text)
        self.assertIn('basılmadı', self.r['durum'])
        self.assertNotIn('kasa çizilmedi', text)
        c = case.cover(self.d)
        for n in (c['itme_n'], c['itme_en_az_n'], c['itme_en_cok_n']):
            self.assertIn(f'{n:.1f}'.replace('.', ','), text.split('### Kamera kapağı')[1].split('\n### ')[0])
        self.assertIn(f'{len(case.BREAKS)} bilinçli bozmayla', text)

    def test_the_heat_and_magnet_warnings_stay_in_the_document(self):
        text = self.readme()
        for words in ('gözetim', 'Hücrenin belgesi hâlâ yok', '40 °C', 'kobaltsız', '15 cm', 'magnets-cell-phones-and-smart-watches', 'Hedef IPX7', 'toz deneyi'):
            self.assertIn(words, text)
        for words in ('kendi sınırımız', 'çözülmedi', '77,9 °C', '25 °C', '2,1 mm geride', 'fenerle'):
            self.assertIn(words, text)
        self.assertNotIn('deriye değil dış kapağa', text)
        self.assertNotRegex(text.splitlines()[0], 'su geçirmez')
        self.assertNotIn('Hedef IP67', text)
        self.assertNotRegex(text, r'[Gg]ece istasyonda durması|her gece istasyona')

    def test_unmeasured_sizes_are_listed_for_the_caliper(self):
        self.assertGreaterEqual(len(self.d['kasa']['kumpas']), 5)
        self.assertIn('varsayım', json.dumps(self.d['kasa']['surgu_hesabi'], ensure_ascii=False))


if __name__ == '__main__':
    unittest.main()
