#!/usr/bin/env python3
"""scripts/mechanical/ip_estimate.py için bağımsız denetim.

Fizik formüllerini elle hesaplanmış değerlerle, IEC 60529 birinci hane mantığını yapay
açıklıklarla, değerlendirmenin yönünü (bir kapatıcı kaldırılınca sonuç kötüleşmeli, bant
genişleyince pay artmalı), çizimdeki contaların değdiğini ve kayıtlı ip-estimate.json
dosyalarının hesapla aynı olduğunu sınar. OpenSCAD gerekmez.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/ip_estimate_test.py
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'scripts' / 'mechanical'))
import ip_estimate as ip  # noqa: E402


def saved(path):
    return json.loads(path.read_text(encoding='utf-8'))


class PhysicsTest(unittest.TestCase):
    def test_hydrostatic_one_metre(self):
        # ρ g h = 998,2 × 9,80665 × 1 = 9789 Pa
        self.assertAlmostEqual(ip.hydrostatic_kpa(1.0), 9.789, places=3)
        self.assertAlmostEqual(ip.depth_m(ip.hydrostatic_kpa(2.5)), 2.5, places=9)

    def test_thermal_vacuum_wrist_to_cold_water(self):
        # 101,325 × (1 − 288,15 / 306,15) = 5,957 kPa; ısınma ters işaret
        self.assertAlmostEqual(ip.thermal_kpa(33.0, 15.0), 5.957, places=3)
        self.assertLess(ip.thermal_kpa(20.0, 40.0), 0.0)

    def test_nozzles(self):
        v5, q5 = ip.nozzle(12.5, 6.3)
        v6, q6 = ip.nozzle(100.0, 12.5)
        self.assertAlmostEqual(v5, (12.5 / 60000) / (math.pi * 0.00315 ** 2), places=9)
        self.assertAlmostEqual(v5, 6.683, places=2)
        self.assertAlmostEqual(v6, 13.58, places=2)
        self.assertAlmostEqual(q6, 0.5 * 998.2 * v6 * v6 / 1000, places=9)

    def test_cabin_pressure(self):
        # ISA 2438 m ≈ 75,3 kPa (8000 ft kabin)
        self.assertAlmostEqual(ip.isa_kpa(2438.0), 75.26, delta=0.1)

    def test_capillary(self):
        self.assertEqual(ip.capillary_hold_kpa(0.25, 82.0), 0.0)          # ıslanan yüzey tutmaz
        hold = ip.capillary_hold_kpa(0.25, 150.0)
        self.assertAlmostEqual(hold, 2 * 0.0728 * math.cos(math.radians(30)) / 0.25e-3 / 1000, places=9)
        self.assertLess(ip.depth_m(hold), 0.06)                             # 5 cm'den az su
        self.assertGreater(ip.capillary_hold_kpa(0.1, 150.0), hold)        # dar yarık daha çok tutar


class FirstDigitTest(unittest.TestCase):
    def op(self, size, open_=True):
        return {'id': f'a{size}', 'ic_teget_mm': size, 'ice_acik_cizimde': open_}

    def test_digits(self):
        self.assertEqual(ip.first_digit([self.op(0.9)])[0], '4')
        self.assertEqual(ip.first_digit([self.op(1.0)])[0], '3')
        self.assertEqual(ip.first_digit([self.op(3.0)])[0], '2')
        self.assertEqual(ip.first_digit([self.op(13.0)])[0], '1')
        self.assertEqual(ip.first_digit([self.op(60.0)])[0], '0')
        self.assertEqual(ip.first_digit([self.op(0.9), self.op(7.6)])[0], '2')

    def test_closed_opening_does_not_count(self):
        self.assertEqual(ip.first_digit([self.op(13.0, open_=False)])[0], '4')


class V84Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = saved(ip.V84_OUT)
        cls.geo = cls.data['geometri']
        cls.res = ip.evaluate_v84(cls.geo)

    def test_saved_matches_calculation(self):
        self.assertEqual(json.loads(json.dumps(self.res, ensure_ascii=False)), self.data['sonuc'])
        self.assertEqual(self.data['varsayimlar'], ip.ASSUMPTIONS)
        self.assertEqual(self.data['parca_dayanimlari'], ip.PART_RATINGS)

    def test_inventory_is_complete(self):
        kap = self.res['kapalilik']
        self.assertTrue(kap['envanter_tam'])
        self.assertGreater(kap['ic_bosluk_mm3'], 5000)
        self.assertEqual(set(kap['ice_acilan']) | set(kap['ice_acilmayan']), set(ip.PLUG_IDS))
        self.assertNotIn('uyusmazlik', kap)

    def test_as_drawn(self):
        # Contalar ve zarlar çizildi (15 Ara 2026): her açıklık çizimdeki kapatıcısıyla kapanıyor.
        a = self.res['cizildigi_haliyle']
        self.assertEqual(a['kod'], 'IP67')
        self.assertEqual(a['sonda_gecen'], [])
        self.assertTrue(all(not o['ice_acik_cizimde'] for o in self.res['acikliklar']))
        self.assertIsNotNone(self.res['kapalilik']['cizimdeki_kapaticilarla_ic_bosluk_mm3'])
        # LED difüzörünün üst bandı tavana çarptığı için kural dışı kalır; öteki bantlar geçer.
        self.assertEqual(a['kural_disi'], ['led_difuzoru'])

    def test_each_drawn_seal_closes_its_own_path(self):
        per = self.geo['kapalilik']['aciklik_basina']
        self.assertEqual(set(per), set(ip.PLUG_IDS))
        for n, v in per.items():
            self.assertTrue(v['cizimdeki_kapaticiyla_ic_bosluk_kapali'], n)
            self.assertFalse(v['tek_basina_acik_birakilinca_ic_bosluk_kapali'], n)   # her açıklık gerçekten içeri açılıyor

    def test_seals_touch(self):
        g = self.geo
        for part in ('speaker', 'mic'):
            self.assertLessEqual(abs(g[part]['tavan_boslugu_min_mm']), 0.002, part)
            self.assertLessEqual(abs(g[part]['tavan_boslugu_max_mm']), 0.002, part)
        for part in ('window', 'diffuser'):   # eğik çerçevedeki yapışma yüzü burun iç düzlemine değiyor
            self.assertLessEqual(abs(g[part]['temas_boslugu_min_mm']), 0.002, part)
            self.assertLessEqual(abs(g[part]['temas_boslugu_max_mm']), 0.002, part)
        self.assertGreaterEqual(g['speaker']['bant_min_mm'], 0.8)
        vent = next(e for e in self.res['parcalar'] if e['id'] == 'basinc_deligi')
        self.assertTrue(vent['calisiyor'])
        self.assertEqual(g['vent']['acik_oran'], 1.0)
        self.assertLessEqual(g['vent']['yatak_duzlugu_mm'], 0.002)

    def test_with_seals_upper_bound(self):
        b = self.res['gerekli_contalarla']
        self.assertEqual(b['kod'], 'IP67')
        self.assertTrue(b['belgeli_kapsam']['ipx7'])
        for x in ('IPX5', 'IPX6', 'IPX8 (2 m)'):
            self.assertIn(x, b['desteklenmeyen'])

    def test_key_self_actuation(self):
        keys = next(e for e in self.res['parcalar'] if e['id'] == 'tuslar')
        area = self.geo['keys']['acik_alan_mm2']
        for t in keys['kubbe']:
            self.assertAlmostEqual(t['derinlik_m'], ip.depth_m(t['kubbe_n'] / (area * 1e-6) / 1000), places=3)
        one = next(t for t in keys['kubbe'] if t['kubbe_n'] == 1.0)
        self.assertNotIn('ipx7', one['kendiliginden_basilan'])          # 1 m'de yetmez
        self.assertIn('ipx7_soguk', one['kendiliginden_basilan'])       # soğuk suda yeter

    def test_seam_needs_working_vent_in_flight(self):
        seam = next(e for e in self.res['parcalar'] if e['id'] == 'ek_yeri')
        self.assertTrue(seam['bant_kurali_gecer'])
        self.assertLess(seam['yukler']['ucak']['pay'], 1.0)             # delik tıkanırsa PSA yetmez

    def test_dropping_a_seal_reopens_the_path(self):
        geo = copy.deepcopy(self.geo)
        geo['kapalilik']['aciklik_basina']['speaker_grille']['cizimdeki_kapaticiyla_ic_bosluk_kapali'] = False
        geo['kapalilik']['tum_kapaticilar_cizimde_ic_bosluk_mm3'] = None
        geo['vent'].update(ice_acik=False)
        res = ip.evaluate_v84(geo)
        self.assertEqual(res['cizildigi_haliyle']['kod'], 'IP40')
        spk = next(o for o in res['acikliklar'] if o['id'] == 'hoparlor_izgarasi')
        self.assertTrue(spk['ice_acik_cizimde'])
        vent = next(e for e in res['parcalar'] if e['id'] == 'basinc_deligi')
        self.assertFalse(vent['calisiyor'])
        self.assertNotIn('uyusmazlik', res['kapalilik'])

    def test_wider_window_land_lowers_stress(self):
        geo = copy.deepcopy(self.geo)
        wide = next(e for e in self.res['parcalar'] if e['id'] == 'kamera_penceresi')
        geo['window'].update(parca_x_mm=5.0, parca_y_mm=4.6, parca_r_mm=0.0,
                             bant_mm={'sol': 0.5, 'sağ': 0.5, 'üst': 0.3, 'alt': 0.3})   # ilk v84 penceresi
        old = next(e for e in ip.evaluate_v84(geo)['parcalar'] if e['id'] == 'kamera_penceresi')
        self.assertTrue(wide['bant_kurali_gecer'])
        self.assertFalse(old['bant_kurali_gecer'])
        self.assertGreater(wide['yukler']['ipx7']['pay'], old['yukler']['ipx7']['pay'])

    def test_pocket_roofs(self):
        # Pencere ve difüzör üst kenarları için tavanda açılan cepler tavanı 0,74 mm'nin altına inceltmez.
        self.assertGreaterEqual(self.geo['window']['cep_ustu_tavan_mm'], 0.74)
        self.assertGreaterEqual(self.geo['diffuser']['cep_ustu_tavan_mm'], 0.74)


class V85Test(unittest.TestCase):
    def test_poc(self):
        data = saved(ip.V85_OUT)
        res = ip.evaluate_v85(data['geometri'])
        self.assertEqual(json.loads(json.dumps(res, ensure_ascii=False)), data['sonuc'])
        self.assertEqual(res['kapakli']['kapali_kapak']['kod'], 'IP20')
        self.assertEqual(res['kapakli']['gelistirme_kapagi']['kod'], 'IP10')


if __name__ == '__main__':
    unittest.main()
