"""v14 kasası: kayıt çizimle aynı mı, denetimler gerçekten hata yakalıyor mu, kasa kartla aynı yerleri mi kullanıyor?"""
import copy
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v14_case as case  # noqa: E402
import v14_fit as fit  # noqa: E402


class CaseTest(unittest.TestCase):
    def test_the_drawing_is_built_from_these_sizes_and_has_no_known_fault(self):
        self.assertEqual(case.SIZES.read_text(encoding='utf-8'), case.sizes())
        r = case.result()
        self.assertEqual(case.errors(r), [])
        self.assertEqual(set(r['cakisma_mm3']), {*case.PROBES, *(f'istasyon_{p}' for p in case.STATION_PROBES)})
        for name in (*case.PRINT, *case.OTHER, *case.STATION):
            self.assertTrue((case.STL / f'{name}.stl').stat().st_size > 1000, name)

    def test_a_changed_size_a_thin_wall_a_hole_and_a_clash_are_reported(self):
        good = case.result()
        with mock.patch.dict(case.S, {'LID': 1.5}):
            self.assertIn('eski', case.errors(good)[0])
        for change, word in ((lambda r: r['parcalar']['ust-kabuk']['en_ince_mm'].insert(0, [0.6, [10, 10, 11]]), 'duvar'),
                             (lambda r: r['parcalar']['arka-kapak'].update(kapali_ag=False), 'kapalı tek gövde'),
                             (lambda r: r['cakisma_mm3'].update(probe_view=0.4), 'iç içe')):
            bad = copy.deepcopy(good)
            change(bad)
            self.assertEqual(len(case.errors(bad)), 1)
            self.assertIn(word, case.errors(bad)[0])

    def test_the_thickness_probe_on_a_plate_of_known_size(self):
        try:
            import trimesh
        except ImportError:
            self.skipTest('trimesh yok')
        plate = trimesh.creation.box((20, 20, 0.7))
        rows = case.thickness(plate, 300)
        self.assertAlmostEqual(rows[0][0], 0.7, places=6)
        self.assertEqual(case.bodies(trimesh.util.concatenate([plate, plate.copy().apply_translation((0, 0, 5))])), 2)

    def test_nothing_but_the_strap_lugs_sticks_out_of_the_case(self):
        try:
            import trimesh
        except ImportError:
            self.skipTest('trimesh yok')
        inside, corner = [[0.0, 0.0, 5.0], [57.39, 18.0, 5.0], [13.5, -5.0, 1.0]], [56.4, 37.0, 9.8]     # the last one inside is on a lug
        self.assertEqual(case.bulge(inside), (0.0, None))
        out, at = case.bulge([*inside, corner])                                  # 25 December: a screw boss came out of the rounded corner
        self.assertAlmostEqual(out, math.hypot(3, 3) - 4, places=6)
        self.assertEqual(at, corner)
        self.assertGreater(case.bulge([[27.7, -2.3, 5.0]])[0], 0.29)              # between the lugs there is nothing to excuse it
        for name in ('ust-kabuk', 'arka-kapak'):
            self.assertLess(case.bulge(trimesh.load(case.STL / f'{name}.stl').vertices.tolist())[0], 0.02, name)
        bad = copy.deepcopy(case.result())
        bad['parcalar']['ust-kabuk']['disari_tasan_mm'] = [0.24, corner]
        self.assertTrue(any('dışarı' in e for e in case.errors(bad)))

    def test_the_camera_cable_by_hand_and_the_long_module_does_not_pass(self):
        c = case.cable()
        self.assertAlmostEqual(c['gereken_mm'], 1.5 * math.radians(50) + (26.375 - 3.785 + 2.32) - (9.19 + 0.766 * 2.4 + 0.6428 * 4.25 + 1.149), places=1)
        for length in (20.0, 70.5):                     # too short; the 70.5 mm module needs a fold that has no room
            with mock.patch.dict(case.MODULE, {'boy': length}):
                self.assertTrue(any('kablo' in e for e in case.errors(case.result())), length)

    def test_water_loads_are_not_waved_through(self):
        with mock.patch.dict(case.S, {'CAM_CLEAR': 8.0}):              # a 0.4 mm glue line round the window
            self.assertTrue(any('kamera penceresi' in e for e in case.errors(case.result())))
        with mock.patch.object(case, 'KEY_N', 1.0):
            self.assertTrue(any('su yükü' in e for e in case.errors(case.result())))

    def test_the_keys_stand_on_their_switches_and_a_tall_switch_does_not_press_them(self):
        self.assertEqual(case.S['KEY_STOP'], fit.KEYS['DUR'])
        with mock.patch.dict(case.S, {'KEY_STOP': (49.2, 28.7)}):       # the place of 25 December: 1.0 mm beside the switch
            self.assertTrue(any('DUR tuşu' in e for e in case.errors(case.result())))
        k = case.keys()[40]                                             # by hand: E 1.69 MPa; 0.2 mm less 0.25 switch, 0.2 lid, 0.2 mould, 0.2 glue; ring 2.0 N/mm and nub 4.1 N/mm in a row
        self.assertAlmostEqual(k['e_mpa'], 1.69, places=2)
        self.assertEqual(k['aralik_mm'], [-0.65, 0.85])
        self.assertAlmostEqual(k['en_dar_itme_n'], 0.65 / (1 / 2.0 + 1 / 4.06), delta=0.02)
        self.assertAlmostEqual(k['suda_itme_n'], (0.65 + 2 * 0.121) / (1 / 2.0 + 1 / 4.06) + case.water()['tusu_su_iter_n'], delta=0.02)     # both covers bend 0.12 mm towards OKU
        self.assertAlmostEqual(k['parmak_n'], 2.55 + 2.0 * (0.2 + 2.55 / 4.06 + 0.2), delta=0.05)
        page = (case.CASE.parent / 'README.md').read_text(encoding='utf-8')
        for n in ('en_dar_itme_n', 'suda_itme_n', 'parmak_n', 'en_uzak_parmak_n'):
            self.assertIn(f"{k[n]:.1f} N".replace('.', ','), page, n)
        with mock.patch.object(case, 'ASKED', 50):                      # 26 December, independent review: with the mould's own error the harder rubber can hold the key down
            self.assertTrue(any('kendiliğinden' in e for e in case.errors(case.result())))
        for doc in (page, (case.CASE.parent / 'uretim/SIPARIS.md').read_text(encoding='utf-8')):
            self.assertIn(f'Shore A {case.ASKED}**', doc)
            self.assertNotIn('Shore A 40–50', doc)
        with mock.patch.dict(case.S, {'NUB_LOW': 8.4}):                 # a nub 0.8 mm too long would hold the key down
            self.assertTrue(any('kendiliğinden' in e for e in case.errors(case.result())))

    def test_the_lid_is_a_millimetre_thick_where_the_key_mat_is_glued(self):
        self.assertGreaterEqual(case.S['LID'] - case.S['MAT_T'], 1.0 - 1e-9)
        self.assertGreaterEqual(case.S['LID'] - case.S['WEB_T'] - case.S['WEB_UP'], case.LIMITS['duvar_mm'] - 1e-9)     # the rim over the ring
        self.assertLess(case.S['WEB_UP'] + case.S['WEB_T'], case.S['LID'])

    def test_the_holes_are_over_the_real_parts(self):
        import json
        place = {r['ref']: r for r in json.loads((fit.BASE / 'yerlesim.json').read_text(encoding='utf-8'))['parcalar']}
        self.assertEqual(place['MK1']['donus'], 180)
        self.assertAlmostEqual(case.S['MIC'][0], place['MK1']['x'])
        self.assertAlmostEqual(case.S['MIC'][1], place['MK1']['y'] - 0.78)          # the port is 0.78 mm off centre
        wrist = (ROOT / 'scripts/hardware/v14_wrist.py').read_text(encoding='utf-8')
        u, v = (float(x) for x in re.search(r"'U20': \('F', ([\d.]+), ([\d.]+), 270\)", wrist).groups())
        self.assertAlmostEqual(case.S['EYE'][0], case.PULSE[2] - u)
        self.assertAlmostEqual(case.S['EYE'][1], case.PULSE[1] + v)
        self.assertEqual(case.PULSE, fit.parts()['nabız kartı'][0].bounds)
        shape, z = fit.camera()
        self.assertAlmostEqual(shape.centroid.x, fit.ROOM[0] - case.S['CAM_A'] / math.sqrt(2), places=1)
        self.assertAlmostEqual(sum(z) / 2, case.S['CAM_Z'], places=6)

    @unittest.skipUnless(os.environ.get('OPENSCAD'), 'OPENSCAD yok')
    def test_the_clash_probe_sees_a_swollen_part(self):
        with tempfile.TemporaryDirectory() as tmp:
            scad = case.SCAD.read_text(encoding='utf-8').replace('SWELL = -0.02', 'SWELL = 0.3').replace('<olcu.scad>', f'<{case.SIZES}>')
            path = Path(tmp) / 'kasa.scad'
            path.write_text(scad, encoding='utf-8')
            self.assertIsNotNone(case.render('probe_back_parts', Path(tmp) / 'x.stl', path))

    def test_the_connector_nose_is_as_tall_as_its_body(self):
        import json
        body = json.loads((ROOT / 'hardware/v13-modullu/dizme.json').read_text(encoding='utf-8'))['parcalar']['sarj']['boyut']
        self.assertEqual(case.S['NOSE'], (15.0, body[2]))              # 25 December: 2,0 mm is how far it sticks out, not its height

    @unittest.skipUnless(os.environ.get('OPENSCAD'), 'OPENSCAD yok')
    def test_the_probes_see_the_faults_an_independent_reviewer_found_on_25_december(self):
        faults = {'probe_face': {'LED': (3.0, 7.0), 'CAM_GLASS': (8.4, 1.0)}, 'probe_ring': {'KEY_STOP': (50.0, 29.3), 'KEY_S': (6.4, 6.4)}, 'probe_card_path': {'ROOM': (54.9, 36.0, 10.6)}}
        with tempfile.TemporaryDirectory() as tmp:
            for probe, old in faults.items():
                with self.subTest(probe), mock.patch.dict(case.S, old):
                    (Path(tmp) / 'olcu.scad').write_text(case.sizes(), encoding='utf-8')
                    path = Path(tmp) / 'kasa.scad'
                    path.write_text(case.SCAD.read_text(encoding='utf-8'), encoding='utf-8')
                    self.assertIsNotNone(case.render(probe, Path(tmp) / 'x.stl', path))


if __name__ == '__main__':
    unittest.main()
