"""Modüllü saatin dizilişi (hardware/v13-modullu/dizme.json): parçalar sığıyor mu, bacak ve pil yetiyor mu?"""
import copy
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v13_module_fit as fit  # noqa: E402


class Fit(unittest.TestCase):
    def setUp(self):
        self.data = fit.load()

    def test_every_part_is_inside_and_none_overlap(self):
        self.assertEqual(fit.layout_errors(self.data), [])

    def test_two_parts_in_the_same_place_are_reported(self):
        bad = copy.deepcopy(self.data)
        bad['parcalar']['hoparlor']['kose'] = bad['parcalar']['pil']['kose']
        self.assertTrue(any('hoparlor' in e and 'pil' in e for e in fit.layout_errors(bad)))

    def test_a_part_through_the_wall_is_reported(self):
        bad = copy.deepcopy(self.data)
        bad['parcalar']['pil']['boyut'][0] += 60
        self.assertTrue(any('disari' in e for e in fit.layout_errors(bad)))

    def test_only_parts_marked_as_lid_openings_may_pass_the_ceiling(self):
        bad = copy.deepcopy(self.data)
        bad['parcalar']['kamera']['kapaktan_cikar'] = False
        self.assertTrue(any('kamera' in e for e in fit.layout_errors(bad)))

    def test_the_battery_may_swell_and_the_thermal_switch_lies_on_it(self):
        self.assertEqual(fit.battery_errors(self.data), [])
        cell = self.data['parcalar']['pil']
        self.assertGreaterEqual(cell['boyut'][2] - cell['hucre_kalinligi_mm'] - cell['bant_mm'], 0.5 - 1e-9)      # bant hariç
        for change in ({'boyut': [31.0, 30.0, 5.4]}, {'bant_mm': 0.4}):
            bad = copy.deepcopy(self.data)
            bad['parcalar']['pil'].update(change)
            self.assertTrue(fit.battery_errors(bad), change)
        away = copy.deepcopy(self.data)
        away['parcalar']['isi_anahtari']['kose'][2] += 0.5
        self.assertTrue(fit.battery_errors(away))
        touching = copy.deepcopy(self.data)
        del touching['parcalar']['isi_anahtari']['temas']              # yalnız yazılı temas kabul edilir
        self.assertTrue(any('isi_anahtari' in e for e in fit.layout_errors(touching)))

    def test_the_switching_temperature_is_not_invented(self):
        self.assertIn('hücre belgesinden seçilecek', str(self.data['parcalar']['isi_anahtari']))

    def test_no_switch_fits_a_cell_that_may_only_charge_to_45(self):
        self.assertEqual([fit.switch_window(45, 40, t) for t in (3, 5)], [None, None])
        self.assertEqual(fit.switch_window(45, 35, 3), (38, 42))              # deney hedefi 35 °C'ye inerse
        self.assertIsNone(fit.switch_window(45, 35, 5))
        self.assertEqual(fit.switch_window(60, 40, 5), (45, 55))

    def test_the_cables_have_room_and_the_antenna_cable_its_bend(self):
        self.assertEqual(fit.cable_errors(self.data), [])
        for words, change in (('kablo 100 mm', lambda d: d['kablolar']['anten'].update(boy_mm=100)),
                              ('anten kablosu', lambda d: d['kablolar']['anten'].update(en_az_yaricap_mm=12)),
                              ('çakışıyor', lambda d: d['parcalar']['ara_kart_1'].update(boyut=[12, 8.8, 3.8], kose=[32.7, 26.4, 3.8]))):
            bad = copy.deepcopy(self.data)
            change(bad)
            self.assertTrue(any(words in e for e in fit.cable_errors(bad)), (words, fit.cable_errors(bad)))

    def test_the_antenna_goes_in_before_the_parts_under_its_fold(self):
        # 26 Aralık 2026: anten sonradan yapışırsa kıvrımı yükselteç, motor ve küçük karta giriyor.
        self.assertEqual(fit.assembly_errors(self.data), [])
        for later in ('yukseltec', 'motor', 'ara_kart_1'):
            bad = copy.deepcopy(self.data)
            order = bad['montaj']['kabuk']
            order.remove('anten')
            order.insert(order.index(later) + 1, 'anten')
            self.assertTrue(any('anten' in e and later in e for e in fit.assembly_errors(bad)), later)
        gone = copy.deepcopy(self.data)
        gone['montaj']['kabuk'].remove('anten')
        self.assertTrue(any('anten' in e for e in fit.assembly_errors(gone)))
        short = copy.deepcopy(self.data)
        short['kablolar']['anten']['boy_mm'] = 45.0                   # kart, anten yapışıkken dışarıda takılamaz
        self.assertTrue(any('dışarıda' in e for e in fit.assembly_errors(short)))

    def test_the_seven_wall_side_pads_have_a_drawn_wire_path(self):
        wires = self.data['kablolar']['duvar_teli']
        self.assertEqual(wires['pedler'], ['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7'])
        w, _, h = fit.section(wires)
        self.assertGreaterEqual(int(w / 0.6 + 1e-6) * int(h / 0.6 + 1e-6), 7)      # Ø0,6 mm'lik yedi tel kesite sığar
        for words, change in (('duvar_teli', lambda d: d['kablolar']['duvar_teli']['yol'][0].__setitem__(1, 0.3)),
                              ('tus_teli', lambda d: d['kablolar']['tus_teli']['yol'][1].__setitem__(2, 3.2))):
            bad = copy.deepcopy(self.data)
            change(bad)
            self.assertTrue(any(words in e for e in fit.cable_errors(bad)), words)

    def test_every_pad_in_use_has_a_wire_that_starts_at_its_hole(self):
        # 26 Aralık 2026: D0, D1, D3–D6'nın yolu çizilmemişti; 5V'un deliği de çizilen yolun dışındaydı.
        drawn = [p for c in self.data['kablolar'].values() if isinstance(c, dict) for p in c.get('pedler', ())]
        self.assertEqual(sorted(drawn), sorted(['5V', 'GND', '3V3', *(fit.PADS[b['gpio']] for b in self.data['bacaklar'].values())]))
        for name, pad in (('kenar_teli', 'D4'), ('istasyon_teli', 'D0'), ('isik_teli', 'D1'), ('duvar_teli', '5V')):
            bad = copy.deepcopy(self.data)
            bad['kablolar'][name]['pedler'].remove(pad)
            self.assertTrue(any(f'{pad}:' in e for e in fit.cable_errors(bad)), pad)
        away = copy.deepcopy(self.data)
        away['kablolar']['duvar_teli']['yol'][1][0] = 48.5             # 5V'un deliği x = 50,6
        self.assertTrue(any('5V deliğinin üstünden' in e for e in fit.cable_errors(away)))

    def test_a_bundle_never_carries_more_wires_than_fit_in_its_box(self):
        # 26 Aralık 2026: tuşlara giden kutu 5 telliydi, içinden 8 tel geçiyordu.
        for name, c in self.data['kablolar'].items():
            if name not in ('aciklama', 'anten', 'kose_yeri'):
                self.assertEqual(len(c['teller']), c['adet'], name)
                self.assertGreaterEqual(min(fit.wire_room(c)), c['adet'], name)
        bad = copy.deepcopy(self.data)
        bad['kablolar']['kenar_teli']['teller'].append('fazla')
        self.assertTrue(any('kenar_teli' in e and 'tel' in e for e in fit.cable_errors(bad)))

    def test_the_other_edge_keeps_clear_of_the_antenna_cable_and_the_parts(self):
        gaps = fit.cable_gaps(self.data)
        for name in ('kenar_teli', 'sarj_teli', 'isik_teli', 'istasyon_teli', 'ses_teli', 'demet_ucu'):
            self.assertGreaterEqual(gaps['anten', f'{name} (tel)'], 0.15, name)
        high = copy.deepcopy(self.data)
        for p in high['kablolar']['kenar_teli']['yol']:
            p[2] += 0.1
        self.assertTrue(any('anten' in e and 'kenar_teli' in e for e in fit.cable_errors(high)))
        inside = copy.deepcopy(self.data)
        for p in inside['kablolar']['kenar_teli']['yol']:
            p[1] -= 1.5                                               # işlemcinin metal kapağına girer
        self.assertTrue(any('kenar_teli' in e and 'xiao' in e for e in fit.cable_errors(inside)))

    def test_the_wires_that_come_in_with_the_module_have_a_free_way(self):
        bad = copy.deepcopy(self.data)
        bad['kablolar']['istasyon_teli']['yol'] = [[50.6, 17.06, 2.4], [50.6, 17.06, 9.0], [53.0, 20.0, 9.0]]
        self.assertTrue(any('istasyon_teli' in e and 'sarj' in e for e in fit.assembly_errors(bad)))

    def test_the_antenna_cable_and_the_led_legs_keep_their_distance(self):
        gaps = fit.cable_gaps(self.data)
        self.assertGreaterEqual(min(v for (c, _), v in gaps.items() if c == 'anten'), 0.15)
        self.assertGreaterEqual(gaps['led_teli', 'sarj'], 0.5)       # LED'in bacağı metal konnektöre değmez
        near = copy.deepcopy(self.data)
        near['parcalar']['sarj']['kose'][1] -= 0.9
        self.assertTrue(any('led_teli' in e and 'sarj' in e for e in fit.cable_errors(near)))

    def test_the_module_is_drawn_by_its_bodies_not_only_by_one_box(self):
        p = self.data['parcalar']['xiao']
        for at, size in p['govdeler']:
            for i in range(3):
                self.assertGreaterEqual(at[i], p['kose'][i] - 1e-9)
                self.assertLessEqual(at[i] + size[i], p['kose'][i] + p['boyut'][i] + 1e-9)
        bad = copy.deepcopy(self.data)
        bad['parcalar']['isi_anahtari']['kose'][0] += 0.25             # genişletme kartı ana karttan 0,3 mm taşar
        self.assertTrue(any('isi_anahtari' in e and 'xiao' in e for e in fit.layout_errors(bad)))

    def test_the_height_at_the_camera_includes_its_cover(self):
        o, k = fit.outer(self.data), self.data['kasa']['olcu']
        flat = copy.deepcopy(self.data)
        flat['kasa']['olcu']['surgu_et'] = 0.0
        self.assertAlmostEqual(o['kamera_ustu'] - fit.outer(flat)['kamera_ustu'], k['surgu_et'])

    def test_camera_cable_reaches(self):
        self.assertGreaterEqual(fit.cable_slack_mm(self.data), 0)

    def test_pins_are_free_unique_and_capable(self):
        self.assertEqual(fit.pin_errors(self.data), [])
        bad = copy.deepcopy(self.data)
        bad['bacaklar']['OKU']['gpio'] = 43  # RTC değil: derin uykudan uyandıramaz
        self.assertTrue(fit.pin_errors(bad))
        bad = copy.deepcopy(self.data)
        bad['bacaklar']['DUR']['gpio'] = bad['bacaklar']['OKU']['gpio']
        self.assertTrue(fit.pin_errors(bad))

    def test_the_program_uses_the_drawn_pins(self):
        code = (ROOT / 'firmware' / 'poc' / 'XiaoS3Board.h').read_text(encoding='utf-8')
        names = {'OKU': 'KEY_READ', 'DUR': 'KEY_STOP', 'PIL_OLCUM': 'CELL', 'SDA': 'I2C_SDA', 'SCL': 'I2C_SCL',
                 'SES': 'AUDIO', 'SES_GUC': 'AMP_ON', 'MOTOR': 'MOTOR', 'LED': 'LIGHT', 'SARJ_VAR': 'DOCK'}
        pins = {k: int(v) for k, v in re.findall(r'\b([A-Z][A-Z0-9_]*)\s*=\s*(\d+)\s*[,;]', code)}
        self.assertEqual({k: pins.get(names[k]) for k in names},
                         {k: v['gpio'] for k, v in self.data['bacaklar'].items()})

    def test_pads_the_module_pulls_up_take_only_lines_that_rest_high(self):
        # XIAO Sense: GPIO8 ve 9, fabrikada 4,7 kΩ ile 3,3 V'a bağlı. İstasyon algısı orada hep "istasyonda" okurdu.
        self.assertEqual({int(g) for g in self.data['cekili_gpio']}, {8, 9})
        for name in ('SARJ_VAR', 'LED', 'MOTOR', 'SES_GUC'):
            bad = copy.deepcopy(self.data)
            bad['bacaklar'][name]['gpio'], bad['bacaklar']['OKU']['gpio'] = 8, bad['bacaklar'][name]['gpio']
            with self.subTest(name):
                self.assertTrue(any(name in e and 'çekili' in e for e in fit.pin_errors(bad)))

    def test_the_dock_is_seen_only_in_the_dock(self):
        self.assertEqual(fit.dock_errors(self.data), [])
        out, low, high = fit.dock_volts(self.data)
        self.assertEqual(out, 0)
        self.assertGreater(low, 2.475)
        self.assertLessEqual(high, 3.6)
        old = copy.deepcopy(self.data)
        old['bacaklar']['SARJ_VAR']['gpio'] = 8                       # 24 Aralık'taki bağlantı
        self.assertTrue(any('dışında' in e for e in fit.dock_errors(old)))
        weak = copy.deepcopy(self.data)
        weak['istasyon_algisi']['seri_ohm'] = weak['istasyon_algisi']['toprak_ohm'] = 100000
        self.assertTrue(any('istasyonda' in e for e in fit.dock_errors(weak)))

    def test_the_wiring_table_for_assembly_shows_the_same_pins(self):
        text = (fit.DATA.parent / 'README.md').read_text(encoding='utf-8').split('### Bağlantı tablosu')[1].split('\n###')[0]
        rows = {r[0]: r for r in ([c.strip() for c in line.strip('|').split('|')] for line in text.splitlines() if line.startswith('| '))}
        pads = {1: 'D0', 2: 'D1', 3: 'D2', 4: 'D3', 5: 'D4', 6: 'D5', 43: 'D6', 44: 'D7', 7: 'D8', 8: 'D9', 9: 'D10'}   # Seeed'in bacak çizimi
        lines = {'OKU tuşu': ['OKU'], 'DUR tuşu': ['DUR'], 'İstasyon algısı': ['SARJ_VAR'], 'Okuma ışığı': ['LED'], 'Pil ölçümü': ['PIL_OLCUM'],
                 'Hareket sensörü': ['SDA', 'SCL'], 'Ses': ['SES'], 'Yükselteç anahtarı': ['SES_GUC'], 'Titreşim motoru': ['MOTOR']}
        self.assertEqual({n for v in lines.values() for n in v}, set(self.data['bacaklar']))
        for row, names in lines.items():
            pins = [self.data['bacaklar'][n]['gpio'] for n in names]
            self.assertEqual(rows[row][2], ', '.join(map(str, pins)), row)
            self.assertEqual(rows[row][1], ', '.join(pads[g] for g in pins), row)

    def test_docking_can_wake_the_watch(self):
        self.assertEqual(self.data['bacaklar']['SARJ_VAR']['gerekli'], 'rtc')

    def test_the_charge_connector_keeps_the_size_of_the_makers_drawing(self):
        size = self.data['parcalar']['sarj']['boyut']
        self.assertGreaterEqual(size[0], 3.5)  # duvarın içinde kalan 2,0 + lehim ucu 1,5
        self.assertGreaterEqual(size[1], 17.0)
        self.assertGreaterEqual(size[2], 4.0)

    def test_arm_control_battery_lasts_a_worn_day_but_not_the_old_figure(self):
        sleep, arm = fit.battery_hours(self.data), fit.battery_hours(self.data, arm=True)
        self.assertLess(arm['beklenen'], sleep['beklenen'] / 2)   # sensör sürekli açık: süre belirgin kısalır
        self.assertLess(arm['kotu'], arm['beklenen'])
        self.assertGreaterEqual(arm['kotu'], 16)                  # sabahtan geceye; şarj gündüz ve gözetim altında

    def test_battery_hours_low_is_below_expected(self):
        h = fit.battery_hours(self.data)
        self.assertLess(h['kotu'], h['beklenen'])
        self.assertGreater(h['kotu'], 24)


if __name__ == '__main__':
    unittest.main()
