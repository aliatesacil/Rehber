#!/usr/bin/env python3
"""scripts/hardware/v84_electronics_budget.py için bağımsız denetim.

Geometriyi elle hesaplanmış noktalarla, alan ve güç hesabını yapay değişikliklerle (parça eklenince
doluluk artmalı, akım artınca süre kısalmalı), yerleşim denetçisini bozulmuş yerleşimlerle sınar ve
kayıtlı electronics-budget.json dosyasının hesapla aynı olduğuna bakar. OpenSCAD gerekmez; OR-Tools yoksa tek test (J4) atlanır.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/v84_electronics_budget_test.py
"""
import contextlib
import copy
import importlib.util
import io
import json
import math
from pathlib import Path
import re
import sys
import unittest
from unittest import mock

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'scripts' / 'hardware'))
import v84_electronics_budget as b  # noqa: E402


class GeometryTest(unittest.TestCase):
    def setUp(self):
        self.g = b.geometry()

    def test_values_come_from_the_scad(self):
        self.assertEqual(self.g['pcb'], {'x': 8.3, 'y0': 1.4, 'y1': 25.8, 'z0': 2.6, 't': 0.8})
        self.assertEqual(self.g['pogo'], [[-5.0, 4.5], [0.0, 4.5], [5.0, 4.5]])
        text = b.SCAD.read_text(encoding='utf-8')
        wider = b.geometry(text.replace('PCB_X = 8.3', 'PCB_X = 9.0'))
        self.assertEqual(wider['pcb']['x'], 9.0)

    def test_ceiling_by_hand(self):
        # Tavan yarıçapı 40,5, merkezi z = −32: x = 0'da 8,50; x = 8,3'te −32 + √(40,5² − 8,3²) = 7,64
        self.assertAlmostEqual(b.ceiling_z(self.g, 0, 13.5), 8.5, places=6)
        self.assertAlmostEqual(b.ceiling_z(self.g, 8.3, 13.5), 7.640, places=3)
        # y = 1,4: yuvarlatma 2 − √(2² − 1,6²) = 0,80 mm düşürür
        self.assertAlmostEqual(b.ceiling_z(self.g, 0, 1.4), 7.70, places=6)

    def test_floor_by_hand(self):
        self.assertAlmostEqual(b.floor_z(self.g, 0, 44.0), 1.0, places=9)
        self.assertAlmostEqual(b.floor_z(self.g, 8.3, 44.0), -44 + math.sqrt(45 ** 2 - 8.3 ** 2), places=9)
        rooms = b.heights(self.g)['alt_yuz_en_az_mm']
        self.assertEqual(set(rooms), set(b.R_I))
        self.assertTrue(all(v == 1.6 for v in rooms.values()))

    def test_body_radii_match_the_scad(self):
        text = b.SCAD.read_text(encoding='utf-8')
        line = next(l for l in text.splitlines() if l.startswith('R_I ='))
        drawn = {size: float(r) for size, r in re.findall(r'"(\w+)" \? ([\d.]+)', line)}
        drawn['M'] = float(re.search(r': ([\d.]+);', line).group(1))
        self.assertEqual(drawn, b.R_I)

    def test_hall_sensor_cannot_be_fixed_by_sliding(self):
        """Kart kenarı 8,30, nRF9151 sağ kenarı 5,55: 2,75 mm yer var, TMAG5273 2,80 mm ister."""
        line = next(l for l in b.scad_layout(self.g) if 'TMAG5273' in l)
        self.assertIn('2.75 mm, parça 2.80 mm', line)
        self.assertIn('ancak nRF9151 çizimden çıkınca', line)
        x, y = b.fixed_at(self.g)['U9']                     # Rev A yerleşiminde avlu kartın içindedir
        self.assertLessEqual(x + 3.49, self.g['pcb']['x'] + 1e-9)

    def test_drawing_problems_are_reported(self):
        text = ' '.join(b.scad_layout(self.g))
        for word in ('nRF9151', 'TMAG5273', 'mikrofon', 'kamera konnektörü', 'kamera FPC'):
            self.assertIn(word, text)


class FitTest(unittest.TestCase):
    def setUp(self):
        self.g = b.geometry()

    def test_rev_b_does_not_fit_and_says_fail(self):
        area = b.area(self.g, 'B')
        self.assertGreater(area['doluluk'], 1.0)
        self.assertEqual(area['sonuc'], 'FAIL')
        self.assertGreater(area['sinira_inmek_icin_kart_uzamasi_mm'], 5)

    def test_rev_a_is_tight_not_pass(self):
        area = b.area(self.g, 'A')
        self.assertLess(area['doluluk'], 1.0)
        self.assertGreater(area['doluluk'], b.FILL_LIMIT)
        self.assertEqual(area['sonuc'], 'RİSK')

    def test_area_sum_is_independent(self):
        total = sum(q['w'] * q['h'] * q['qty'] for q in b.PARTS if 'A' in q['variants'])
        self.assertAlmostEqual(b.area(self.g, 'A')['avlu_toplami_mm2'], total, delta=0.06)
        self.assertAlmostEqual(b.area(self.g, 'A')['kart_yuzu_mm2'], 16.6 * 24.4, delta=0.06)

    def test_extra_part_raises_fill(self):
        before = b.area(self.g, 'A')['doluluk']
        with mock.patch.object(b, 'PARTS', b.PARTS + [b.part('X1', 'deneme', 10, 10, 1.0, 'tahmin')]):
            self.assertGreater(b.area(self.g, 'A')['doluluk'], before)

    def test_too_tall_part_fails(self):
        with mock.patch.object(b, 'PARTS', b.PARTS + [b.part('X1', 'deneme', 2, 2, 4.0, 'tahmin')]):
            stack = b.height_stack(self.g, 'A')
        self.assertEqual(stack['sonuc'], 'FAIL')
        self.assertEqual(stack['sigmayan'], ['X1'])

    def test_every_part_has_a_known_source(self):
        for q in b.PARTS:
            self.assertIn(q['src'], b.SRC, q['ref'])
        refs = [q['ref'] for q in b.PARTS]
        self.assertEqual(len(refs), len(set(refs)))


class PlacementTest(unittest.TestCase):
    """Kayıtlı yerleşim gerçekten geçerli mi; denetçi bozuk yerleşimi yakalıyor mu?"""

    def setUp(self):
        self.g = b.geometry()
        self.data = json.loads(b.PLACEMENT.read_text(encoding='utf-8'))

    @unittest.skipUnless(importlib.util.find_spec('ortools'), 'ortools yok')
    def test_solver_accepts_the_camera_connector_spot(self):
        """J4'ün sabit yeri yalnız seçilen yöne yazılır; döndürülmüş hâl o yerde karta sığmaz ve aramayı olanaksız yapıyordu."""
        only = [row for row in b.movable('A') if row[0] == 'J4']
        with mock.patch.object(b, 'movable', lambda variant: only):
            found = b.solve_placement(self.g, seconds=20.0, workers=1)
        self.assertEqual(found['durum'], 'YERLEŞTİ')
        self.assertEqual({k: found['parcalar'][0][k] for k in b.J4_SPOT}, b.J4_SPOT)

    def test_saved_placement_is_valid(self):
        self.assertEqual(b.verify_placement(self.g, self.data), [])
        self.assertEqual(len(self.data['parcalar']), len(b.movable('A')))

    def broken(self, ref, **change):
        data = copy.deepcopy(self.data)
        row = next(r for r in data['parcalar'] if r['ref'] == ref)
        row.update(change)
        return ' '.join(b.verify_placement(self.g, data))

    def test_overlap_outside_and_height_are_caught(self):
        speaker = b.fixed_at(self.g)['LS1']
        self.assertIn('çakışıyor', self.broken('U1', yuz='F', x=-1.0, y=speaker[1] + 1))
        self.assertIn('kart dışında', self.broken('U1', x=5.0))
        self.assertIn('nabız adası', self.broken('U1', yuz='B', x=-4.0, y=8.0))
        self.assertIn('yükseklikçe', self.broken('J5', yuz='B') + self.broken('U1', yuz='B', x=-8.3, y=1.4) + self.tall_on_bottom())

    def tall_on_bottom(self):
        parts = [dict(q, z=2.0) if q['ref'] == 'U1' else q for q in b.PARTS]
        with mock.patch.object(b, 'PARTS', parts):
            return self.broken('U1', yuz='B')

    def test_missing_part_is_caught(self):
        data = copy.deepcopy(self.data)
        data['parcalar'].pop()
        self.assertIn('parça listesi', b.verify_placement(self.g, data)[0])


class PowerTest(unittest.TestCase):
    def test_always_listening_by_hand(self):
        # 240 mAh × 0,8 / (45 mA) ≈ 4,3 saat
        row = next(r for r in b.power()['profiller'] if r['profil'].startswith('Sürekli eller serbest (bileklikte)'))
        self.assertAlmostEqual(row['sure_saat_iyi_beklenen_kotu']['3XS-L'][1], 240 * 0.8 / 45, delta=0.1)
        self.assertEqual(row['sonuc'], 'FAIL')

    def test_thirty_reads_by_hand(self):
        profile = next(p for p in b.PROFILES if p[0] == 'Günde 30 okuma, arada derin uyku')
        reads = 30 * (200 * 3 + 110 * 2 + 120 * 20) / 3600
        expected = 0.048 * 24 + reads + 60 * 66 / 3600
        self.assertAlmostEqual(b.day_mah(profile, 1), expected, places=6)

    def test_worse_numbers_shorten_life(self):
        for row in b.power()['profiller']:
            good, mid, bad = row['sure_saat_iyi_beklenen_kotu']['3XS-L']
            self.assertGreater(good, mid)
            self.assertGreater(mid, bad)
            self.assertLess(row['sure_saat_iyi_beklenen_kotu']['XL'][1], mid)

    def test_bounds_are_ordered_and_sourced(self):
        for table in (b.LOADS_MA, b.READ_S):
            for name, row in table.items():
                self.assertEqual(list(row[0]), sorted(row[0]), name)
                self.assertTrue(row[1], name)
        for row in list(b.LOADS_MA.values()) + list(b.PEAK.values()):
            self.assertIn(row[2], (b.REPO, b.DATASHEET, b.GUESS))

    def test_wifi_standby_is_split_by_sleep_mode(self):
        """Bugünkü Arduino yazılımı yalnız modem uykusu yapabilir; hafif uyku sayısı ona yazılamaz."""
        rows = {r['profil']: r for r in b.power()['profiller']}
        modem = next(r for n, r in rows.items() if n.startswith('Bekleme, Wi-Fi bağlı') and 'Arduino' in n)
        light = next(r for n, r in rows.items() if n.startswith('Bekleme, Wi-Fi bağlı') and 'ESP-IDF' in n)
        self.assertAlmostEqual(modem['sure_saat_iyi_beklenen_kotu']['3XS-L'][1], 240 * 0.8 / 22.05, delta=0.2)
        self.assertEqual((modem['sonuc'], light['sonuc']), ('FAIL', 'AÇIK'))
        self.assertEqual(b.LOADS_MA['wifi_modem_uykusu'][0][1], 22.0)      # ESP32-S3 veri sayfası Tablo 5-9, 80 MHz
        for name in rows:
            if 'Wi-Fi hep bağlı' in name:
                self.assertTrue('modem uykusu' in name or 'hafif uyku' in name, name)

    def test_peak_needs_a_better_cell_than_1c(self):
        t = b.peak()
        self.assertEqual(t['hucre_sinifi']['1C sınıfı (depodaki benzer ince hücreler)'], 'FAIL')
        self.assertEqual(t['hucre_sinifi']['3C sınıfı (aranacak)'], 'PASS')
        self.assertLess(t['dusurucu_yuku_ma'], t['dusurucu_siniri_ma'])
        self.assertEqual(t['dusurucu_yuku_ma'], 505.0)                     # kamera ve titreşim bu hatta değil
        ma = t['olaylar']['A: çekim + Wi-Fi gönderme']['pil_akimi_ma']
        self.assertEqual(ma, 500 + 5 + 98 + 40)

    def test_cpu_pin_voltage_by_hand(self):
        """%100 kipte: 3,6 V − 0,643 A × 0,175 Ω − 0,505 A × (0,60 + 0,116) Ω − 0,5 A × 0,035 Ω = 3,108 V"""
        self.assertEqual([b.PEAK[k][0] for k in ('dusurucu_anahtar_ohm', 'bobin_ohm', 'radyo_bobini_ohm')], [0.60, 0.116, 0.035])
        row = b.peak()['olaylar']['A: çekim + Wi-Fi gönderme']
        self.assertAlmostEqual(row['islemci_bacagi_v'][1], 3.6 - 0.643 * 0.175 - 0.505 * 0.716 - 0.5 * 0.035, delta=0.001)
        self.assertAlmostEqual(row['gereken_pil_v'][1], 3.0 + 0.643 * 0.175 + 0.505 * 0.716 + 0.5 * 0.035, delta=0.001)

    def test_radio_coil_is_downstream_of_the_regulator(self):
        """L100 düşürücüden sonradır: pil doluyken de radyo bacakları hattan 17,5 mV aşağıdadır."""
        self.assertAlmostEqual(b.pin_voltage('A: Wi-Fi + titreşim', 0.10, 4.2), 3.2 - 0.0175, places=6)
        self.assertNotIn('L100', json.dumps(b.peak()['islemci_gerilimi']['dahil_degil'], ensure_ascii=False))

    def test_old_cutoff_fails_and_every_option_is_computed(self):
        v = b.peak()['islemci_gerilimi']
        self.assertEqual((v['eski_kesmeyle']['pil_v'], v['eski_kesmeyle']['sonuc']), (3.6, 'FAIL'))
        self.assertAlmostEqual(v['eski_kesmeyle']['en_dusuk_v'], 3.6 - 0.689 * 0.325 - 0.505 * 0.716 - 0.5 * 0.035, delta=0.001)
        # Önerilen kesme hedefi tutturan en düşük 10 mV'luk adımdır.
        worst = 'A: Wi-Fi + hoparlör azami'
        self.assertEqual(v['hedef_v'], 3.05)
        self.assertGreaterEqual(b.pin_voltage(worst, b.RULES['hucre_ohm'], b.RULES['pil_v']), 3.05)
        self.assertLess(b.pin_voltage(worst, b.RULES['hucre_ohm'], b.RULES['pil_v'] - 0.01), 3.05)
        options = {o['degisiklik']: o for o in v['tek_degisiklik']}
        self.assertEqual([o['yeter'] for o in options.values()].count(True), 3)
        self.assertEqual(options['Pil kesme gerilimi']['gereken'], f"{b.RULES['pil_v']:.2f} V".replace('.', ','))
        self.assertGreaterEqual(b.pin_voltage(worst, 0.34, 3.60), 3.05)
        self.assertLess(b.pin_voltage(worst, 0.35, 3.60), 3.05)
        self.assertEqual(options['Hücre iç direnci (soğukta)']['gereken'], '≤ 0,34 Ω')
        self.assertFalse(options['Hat gerilimi']['yeter'])                 # %100 kipte hat ayarı etkisizdir

    def test_voltage_fails_without_rules_and_passes_with_them(self):
        v = b.peak()['islemci_gerilimi']
        self.assertEqual(v['olcut_v'], 3.0)
        self.assertEqual(v['kosulsuz'], 'FAIL')
        self.assertEqual(b.peak()['sonuc'], 'FAIL')
        self.assertEqual(v['kosullarla'], 'PASS')
        for word in ('aynı anda', 'Ω', 'V'):
            self.assertIn(word, ' '.join(v['kosullar']))
        # Koşullar gerçekten gerekli mi: biri gevşetilince geçmemeli.
        self.assertGreaterEqual(b.pin_voltage('A: Wi-Fi + hoparlör azami', b.RULES['hucre_ohm'], b.RULES['pil_v']), 3.0)
        target = v['hedef_v']
        self.assertGreaterEqual(b.pin_voltage('A: Wi-Fi + hoparlör azami', b.RULES['hucre_ohm'], b.RULES['pil_v']), target)
        self.assertLess(b.pin_voltage('A: Wi-Fi + hoparlör azami', 0.60, b.RULES['pil_v']), target)
        self.assertLess(b.pin_voltage('A: Wi-Fi + hoparlör azami', b.RULES['hucre_ohm'], 3.60), 3.0)
        self.assertLess(b.pin_voltage('A: hepsi birden (yazılım yasaklar)', b.RULES['hucre_ohm'], b.RULES['pil_v']), 3.0)


class RecordTest(unittest.TestCase):
    def test_saved_result_matches_the_calculation(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(b.main(['--check']), 0, out.getvalue())
        self.assertIn('FAIL', out.getvalue())

    def test_documents_quote_the_same_numbers(self):
        saved = json.loads(b.RESULT.read_text(encoding='utf-8'))
        fill = {v: f"%{100 * saved['surumler'][v]['alan']['doluluk']:.0f}" for v in b.VARIANTS}
        longer = f"{saved['surumler']['B']['alan']['sinira_inmek_icin_kart_uzamasi_mm']}".replace('.', ',') + ' mm'
        listening = next(r for r in saved['guc']['profiller'] if r['profil'].startswith('Sürekli eller serbest (bileklikte)'))
        hours = f"{listening['sure_saat_iyi_beklenen_kotu']['3XS-L'][1]}".replace('.', ',') + ' saat'
        peak = f"{saved['tepe_akim']['gereken_en_az_c']}".replace('.', ',') + 'C'
        standby = {k: next(r for r in saved['guc']['profiller'] if r['profil'].startswith('Bekleme, Wi-Fi') and k in r['profil'])
                   ['sure_saat_iyi_beklenen_kotu']['3XS-L'][1] for k in ('Arduino', 'ESP-IDF')}
        reads = next(r for r in saved['guc']['profiller'] if r['profil'] == 'Günde 30 okuma, arada derin uyku')['sure_saat_iyi_beklenen_kotu']['3XS-L']
        parts = f"{len(json.loads((b.OUT / 'kicad' / 'design.json').read_text(encoding='utf-8')))} parça"
        readme = (b.OUT / 'README.md').read_text(encoding='utf-8')
        product = (R / 'docs' / 'architecture' / 'FINAL_URUN.md').read_text(encoding='utf-8')
        for text in (readme, product):
            for number in (fill['A'], fill['A+N'], fill['B'], longer, hours, peak):
                self.assertIn(number, text)
            self.assertIn(f"{standby['Arduino']:.0f} saat", text)
            self.assertIn(f"{reads[1]:.0f}", text)
            self.assertIn('FAIL', text)
        for number in (f"{standby['ESP-IDF']:.0f} saat", parts, f"{saved['tepe_akim']['dusurucu_yuku_ma']:.0f} / 750 mA"):
            self.assertIn(number, readme)
        peak_rows = [r for n, r in saved['tepe_akim']['olaylar'].items() if n.startswith('A')]
        self.assertEqual(len(peak_rows), 4)
        for row in peak_rows:
            self.assertIn(f"{row['pil_akimi_ma']} mA, {row['c_orani']:.1f}C".replace('.', ','), readme)
        self.assertIn(f"en düşük {saved['tepe_akim']['islemci_gerilimi']['kosullarla_en_dusuk_v']} V".replace('.', ','), readme)
        v = saved['tepe_akim']['islemci_gerilimi']
        for text in (readme, product):
            for number in (v['eski_kesmeyle']['en_dusuk_v'], v['kosullarla_en_dusuk_v']):
                self.assertIn(f'{number} V'.replace('.', ','), text)
            self.assertIn(f"{b.RULES['pil_v']:.2f} V".replace('.', ','), text)
            self.assertNotIn('15 mV payla', text)
        self.assertNotIn('ikinci kişi inceledi', product)
        self.assertIn('insan incelemesi', product)
        self.assertIn('yapılacak iş', product)
        self.assertIn('4 Ocak 2027', product)

    def test_record_does_not_claim_measurement(self):
        saved = json.loads(b.RESULT.read_text(encoding='utf-8'))
        self.assertIn('hiçbir değer ölçülmedi', saved['durum'])
        self.assertEqual(saved['surumler']['B']['mekanik_sonuc'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
