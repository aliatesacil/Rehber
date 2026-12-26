#!/usr/bin/env python3
"""Kamera FPC'sinin yolu ve J4 bacak eşlemesi.

Eşleme elle yazılmaz: modülün çıkış kenarından J4'ün pedlerine kadar koordinat dönüşümüyle bulunur.
Dönüştürücü önce sonucu bilinen eski sözleşmeyle (düz FPC, konnektör üstte) sınanır; sonra kıvrım,
çıkış kenarı, temas yüzü ya da konnektör yönü değişince eşlemenin de değiştiği denetlenir.
OpenSCAD ve KiCad gerekmez; çakışma hacimleri kayıttan okunur ve girdilerinin karması karşılaştırılır.

  .tools/placement-python/bin/python -W error -m unittest tests/placement/v84_camera_flex_test.py
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R / 'scripts' / 'hardware'))
import v84_camera_flex as f  # noqa: E402
import v84_electronics_budget as budget  # noqa: E402
import v84_rev_a_schematic as sch  # noqa: E402

STRAIGHT = {n: n for n in range(1, 25)}
MIRROR = {n: 25 - n for n in range(1, 25)}


def far_connector(face, mouth, end):
    """Pedleri FPC ucunun tam karşısında duran konnektör (yalnız yön sınanır)."""
    return f.connector(face, mouth, end['p'][0], end['p'][1])


class TransformTest(unittest.TestCase):
    def test_reproduces_the_old_flat_contract(self):
        """v10 sözleşmesi: lens yukarı, FPC düz, konnektör kart üstünde → kamera n, soket 25 − n."""
        old = json.loads((R / 'hardware/v10/research/molex-camera-candidate/camera-interface.json').read_text(encoding='utf-8'))
        end = f.follow(f.exit_pose([0, 0, 1], [0, 1, 0]), [('duz', 10.0)])
        got = f.mate(end, far_connector('F', [0, -1, 0], end))
        self.assertEqual({str(cam): str(pad) for pad, cam in got['ped_kamera'].items()}, old['camera_to_socket'])
        self.assertEqual(got['temas'], 'karta')

    def test_pads_come_from_the_footprint(self):
        top = f.connector('F', [0, -1, 0], 0.0, 0.0)['pedler']
        self.assertEqual([round(v, 3) for v in top[1]], [-5.75, 0.0])       # üstten bakışta 1 solda, ağız aşağıda
        self.assertEqual([round(v, 3) for v in top[24]], [5.75, 0.0])
        turned = f.connector('F', [0, 1, 0], 0.0, 0.0)['pedler']
        self.assertEqual([round(v, 3) for v in turned[1]], [5.75, 0.0])     # kart düzleminde 180°
        bottom = f.connector('B', [0, 1, 0], 0.0, 0.0)['pedler']
        self.assertEqual([round(v, 3) for v in bottom[1]], [-5.75, 0.0])    # alt yüz: ayna + 180°

    def test_design_path(self):
        got = f.mate(f.design_end(), f.board_connector())
        self.assertEqual((got['temas'], got['ped_kamera']), ('karttan_uzaga', STRAIGHT))
        self.assertLess(got['bacak1_x'], 0)

    def test_other_exit_edge_flips_the_mapping(self):
        """Modül 180° dönerse (FPC alt kenardan çıkarsa) bir kıvrım eksilir ve temas yüzü döner."""
        end = f.follow(f.module_exit('alt'), [('kivrim', -140.0, 0.78)])
        got = f.mate(end, far_connector('B', [0, 1, 0], end))
        self.assertEqual((got['temas'], got['ped_kamera']), ('karta', MIRROR))

    def test_one_more_fold_needs_the_other_mouth_and_flips(self):
        end = f.follow(f.module_exit('ust'), f.design_steps() + [('kivrim', 180.0, 0.78)])
        with self.assertRaises(ValueError):
            f.mate(end, far_connector('B', [0, 1, 0], end))
        got = f.mate(end, far_connector('B', [0, -1, 0], end))
        self.assertEqual((got['temas'], got['ped_kamera']), ('karta', MIRROR))

    def test_contacts_on_the_lens_side_flip_the_mapping(self):
        end = f.follow(f.module_exit('ust', contacts='lens'), f.design_steps())
        got = f.mate(end, f.board_connector())
        self.assertEqual((got['temas'], got['ped_kamera']), ('karta', MIRROR))

    def test_mirrored_pin_order_flips_only_the_pins(self):
        end = f.follow(f.module_exit('ust', pin1='sol'), f.design_steps())
        got = f.mate(end, f.board_connector())
        self.assertEqual((got['temas'], got['ped_kamera']), ('karttan_uzaga', MIRROR))

    def test_connector_on_the_other_face(self):
        end = f.design_end()
        got = f.mate(end, far_connector('F', [0, 1, 0], end))
        self.assertEqual((got['temas'], got['ped_kamera']), ('karta', MIRROR))

    def test_wrong_heading_or_offset_is_refused(self):
        end = f.follow(f.module_exit('ust'), [('kivrim', 180.0, 0.78)])
        with self.assertRaises(ValueError):
            f.mate(end, far_connector('B', [0, 1, 0], end))
        end = f.design_end()
        with self.assertRaises(ValueError):                                 # bir ped kaymış
            f.mate(end, f.connector('B', [0, 1, 0], end['p'][0] + 0.5, end['p'][1]))


class GeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = f.compute()

    def test_module_corners_by_hand(self):
        """Arka alt köşe: (32,11; 8,10) − 6,75·(sin 40, cos 40) + 3·(cos 40, −sin 40) = (30,07; 1,00)."""
        y, z = f.module_point(3.0, 0.0)
        self.assertAlmostEqual(y, 30.069, 2)
        self.assertAlmostEqual(z, 1.001, 2)
        y, z = f.module_point(-3.0, 0.0)
        self.assertAlmostEqual(y, 25.473, 2)
        self.assertAlmostEqual(z, 4.858, 2)

    def test_path_reaches_the_slot(self):
        end = f.design_end()['p']
        mouth = f.board_connector()['agiz_y']
        self.assertAlmostEqual(end[1], mouth - f.INSERT, 6)
        self.assertAlmostEqual(end[2], f.slot_z(), 6)
        self.assertGreaterEqual(f.DESIGN['takviye'], 3.0)                    # Molex: takviye en az 3 mm
        self.assertGreaterEqual(self.data['yol']['takviye_ile_kivrim_arasi_mm'], 0.3)

    def test_bend_and_clearance_rules(self):
        path = self.data['yol']
        self.assertGreaterEqual(path['ic_yaricap_mm'] + 1e-9, f.BEND_RATIO * path['kalinlik_mm'])
        self.assertGreaterEqual(path['en_dar_aralik_mm'], budget.CLEAR_Z)
        self.assertEqual(path['sonuc'], 'SIĞIYOR')

    def test_length_is_the_sum_of_the_drawn_steps(self):
        line = [q['p'][1:] for q in f.walk(f.module_exit('ust'), f.design_steps(), 1.0)]                    # kesitte ölçülen boy
        self.assertAlmostEqual(self.data['yol']['kenardan_uca_boy_mm'], sum(math.dist(a, b) for a, b in zip(line, line[1:])), 2)

    def test_thicker_or_double_layer_does_not_fit(self):
        self.assertLess(f.best_clearance(1.44, 0.12), 0)                     # iki katman: 12 × kalınlık
        self.assertLess(self.data['sinirlar']['en_buyuk_ic_yaricap_mm'], 1.0)
        self.assertGreaterEqual(self.data['sinirlar']['en_buyuk_ic_yaricap_mm'], 0.72)

    def test_other_routes_are_refused_with_a_reason(self):
        routes = {(r['cikis'], r['agiz']): r for r in self.data['yollar']}
        self.assertEqual({k for k, r in routes.items() if r['sigar']}, {('ust', '+y')})
        for key, r in routes.items():
            if key != ('ust', '+y'):
                self.assertLess(r['eksik_mm'], 0, key)
                self.assertTrue(r['neden'], key)

    def test_parts_in_the_fold_zone_are_caught(self):
        """21 Aralık yerleşiminde C600 ve J2/J3 kıvrımın yerindeydi; denetçi bunu yakalamalı."""
        saved = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))
        self.assertEqual(budget.verify_placement(budget.geometry(), saved), [])
        self.assertGreaterEqual(f.clearance(f.design_points(), f.obstacles(saved)), budget.CLEAR_Z)
        broken = copy.deepcopy(saved)
        next(r for r in broken['parcalar'] if r['ref'] == 'C600').update(yuz='F', dondu=False, x=-4.1, y=23.4)
        self.assertIn('FPC', ' '.join(budget.verify_placement(budget.geometry(), broken)))
        self.assertLess(f.clearance(f.design_points(), f.obstacles(broken)), 0)

    def test_connector_mouth_is_recorded(self):
        saved = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))
        broken = copy.deepcopy(saved)
        row = next(r for r in broken['parcalar'] if r['ref'] == 'J4')
        self.assertEqual((row['yuz'], row['agiz']), ('B', '+y'))
        row['y'] -= 0.1
        self.assertIn('J4', ' '.join(budget.verify_placement(budget.geometry(), broken)))

    def test_rev_b_modem_closes_the_way(self):
        self.assertLess(self.data['sinirlar']['rev_b_nrf9151_ile_aralik_mm'], 0)


class RecordTest(unittest.TestCase):
    def test_saved_files_match(self):
        self.assertEqual(json.loads(f.RESULT.read_text(encoding='utf-8')), f.with_volumes(f.compute()))
        self.assertEqual(f.DRAWING.read_text(encoding='utf-8'), f.draw(f.compute()))

    def test_volumes_belong_to_this_path(self):
        saved = json.loads(f.RESULT.read_text(encoding='utf-8'))['cakisma']
        self.assertEqual(saved['girdi_sha256'], f.digest(), 'yol, gövde ya da yerleşim değişti: --collide ile yeniden ölçülmeli')
        self.assertEqual(set(saved['bedenler']), set(budget.R_I))
        for size, row in saved['bedenler'].items():
            self.assertEqual((row['cakisma_mm3'], row['aralikla_cakisma_mm3']), (0.0, 0.0), size)
        # Ölçüm yönteminin kendisi: girmesi beklenen iki gövde sıfır çıkmamalı.
        self.assertGreater(saved['denetim']['eski_yerlesim_mm3'], 0.1)
        self.assertGreater(saved['denetim']['alt_kenardan_cikis_mm3'], 0.1)

    def test_pinmap_and_schematic_use_the_computed_direction(self):
        fpc = json.loads(sch.PINMAP.read_text(encoding='utf-8'))['kamera_fpc']
        got = f.compute()['j4']
        self.assertEqual(fpc['yon'], got['temas'])
        self.assertEqual(R / fpc['kanit'], f.DRAWING)
        pads, _, _ = sch.camera_flex({'kamera_fpc': fpc})
        for pad, cam in got['ped_kamera'].items():
            self.assertEqual(pads[int(pad)], sch.CAMERA.get(cam, (None, None))[1], pad)

    def test_readme_quotes_the_same_numbers(self):
        saved = json.loads(f.RESULT.read_text(encoding='utf-8'))
        path, limits, steps = saved['yol'], saved['sinirlar'], saved['yol']['adimlar']
        text = (f.BASE / 'README.md').read_text(encoding='utf-8')
        request = text[text.index('### Satıcıya istek listesi'):].split('```')[1]
        turkish = [f.tr(path['kenardan_uca_boy_mm']) + ' mm', f.tr(path['ic_yaricap_mm']) + ' mm', f"{steps[1][1]:.0f}°", f"{-steps[4][1]:.0f}°",
                   f"{path['araliklar_mm']['modül']:.2f} mm".replace('.', ','), f"{path['araliklar_mm']['kart']:.2f} mm".replace('.', ','),
                   f.tr(path['ucun_yana_kaymasi_mm'], 3) + ' mm', f"en çok {f.tr(limits['kurala_uyan_en_buyuk_kalinlik_mm'])} mm",
                   f"{limits['rev_b_nrf9151_geri_cekilmeli_mm']:.1f} mm geri".replace('.', ','), f"{saved['cakisma']['denetim']['eski_yerlesim_mm3']:.2f} mm³".replace('.', ',')]
        turkish += [f"{-r['eksik_mm']:.2f} mm".replace('.', ',') for r in saved['yollar'] if not r['sigar']]
        for number in turkish:
            self.assertIn(number, text)
        second = steps[0][1] + math.radians(steps[1][1]) * steps[1][2] + steps[2][1]                # 2. kıvrımın başladığı yer
        for number in (f"{path['kenardan_uca_boy_mm']} mm", f"radius {path['ic_yaricap_mm']} mm", f"{steps[1][1]:.0f} deg, starting {steps[0][1]} mm",
                       f"{-steps[4][1]:.0f} deg, starting {second:.2f} mm", f"{path['ucun_yana_kaymasi_mm']} mm towards the pin 24 side"):
            self.assertIn(number, request)
        for number, (name, net) in sch.CAMERA.items():                                              # istenen sıra = şemadaki sıra
            self.assertRegex(request, rf"\b{number} ({name}|{net.replace('CAM_', '')})\b", number)
        for word in ('rehber', 'bileklik', 'tübitak', '@', 'wrist', 'blind'):
            self.assertNotIn(word, request.lower())

    def test_record_does_not_claim_vendor_approval(self):
        text = json.dumps(f.compute(), ensure_ascii=False)
        self.assertIn('satıcı onayı değildir', text)
        self.assertIn('varsayım', text)
        self.assertNotIn('doğrulandı', text)


if __name__ == '__main__':
    unittest.main()
