"""Experiment C print files and the v84 comfort mock-ups: the records must follow the body, the model and the protocol."""
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'mechanical'))
import deney_c_parcalari as parts   # noqa: E402
import maket_hissedilmez84 as maket  # noqa: E402

CHECK = json.loads((parts.BASE / 'check.json').read_text(encoding='utf-8'))
MOCKUPS = json.loads((maket.MECH / 'maket.json').read_text(encoding='utf-8'))['sizes']


def comma(value, digits=2):
    return f'{value:.{digits}f}'.replace('.', ',')


class ComfortMockups(unittest.TestCase):
    def test_mass_follows_the_current_body(self):
        """The body grew 0.1 g on 15 December and the mock-ups kept the old mass until this was checked."""
        self.assertEqual(set(MOCKUPS), set(maket.SIZES))
        for size, m in MOCKUPS.items():
            body = json.loads(maket.check_json(size).read_text(encoding='utf-8'))['mass_and_cog_estimate']
            self.assertEqual(m['target_mass_g'], body['body_mass_g'], size)
            self.assertLessEqual(abs(m['slicer']['mass_g'] - body['body_mass_g']), maket.TOL_G + 0.005, size)
            self.assertLessEqual(abs(m['cog_height_mm']['maket_full_solid'] - body['cog_mm'][2]), 0.2, size)
            self.assertEqual(m['slicer']['warnings'], [], size)

    def test_readme_table_is_the_record(self):
        text = (maket.MECH / 'README.md').read_text(encoding='utf-8')
        for size, m in MOCKUPS.items():
            row = re.search(rf'^\| {size} \| \[stl/[^|]*maket\.stl[^\n]*', text, re.M)[0]
            self.assertIn(f"%{comma(m['slicer']['infill_pct'], 1)} | {comma(m['slicer']['mass_g'])} / {comma(m['target_mass_g'])} g", row)


class ExperimentC(unittest.TestCase):
    def test_flat_mockup_is_the_modelled_body(self):
        flat, v83 = parts.flat_design(parts.BASE / 'stl' / 'duz-maket.stl')
        ours, reference = parts.peaks(flat), parts.peaks(v83)
        self.assertEqual(ours, CHECK['checks']['flat_same_pressure_as_v83']['flat'])
        for wrist in parts.PHANTOMS:
            for strap, value in ours[wrist].items():
                self.assertLessEqual(abs(value / reference[wrist][strap] - 1), 0.01, (wrist, strap))

    def test_model_input_has_no_hole_where_the_window_sits(self):
        v83 = next(d for d in parts.wear.designs() if d['key'] == 'v83_normal')
        gx, gy = np.meshgrid(v83['xs'], v83['ys'])
        window = (np.abs(gx) <= 2.9) & (np.abs(gy - 15.0) <= 1.8)
        self.assertGreater(window.sum(), 100)
        self.assertTrue(np.allclose(v83['bottom'][window], -0.60))

    def test_masses_are_comparable(self):
        flat = CHECK['parts']['duz-maket']['slicer']['mass_g']
        for size in parts.PHANTOMS.values():
            self.assertLessEqual(abs(flat - MOCKUPS[size]['slicer']['mass_g']), parts.MASS_TOL_G, size)

    def test_phantoms_are_the_protocol_wrists(self):
        protocol = (ROOT / 'docs' / 'tubitak-2204a' / 'DENEY_PROTOKOLLERI.md').read_text(encoding='utf-8')
        for wrist, size in parts.PHANTOMS.items():
            a, b = parts.ellipse(wrist)
            row = re.search(rf'^\| {wrist} [^\n]*', protocol, re.M)[0]
            self.assertIn(f'{comma(2 * a, 1)} × {comma(2 * b, 1)} mm | {size} |', row)
            mesh = trimesh.load(parts.BASE / 'stl' / f'fantom-{wrist}.stl', force='mesh')
            self.assertTrue(mesh.is_watertight)
            np.testing.assert_allclose(mesh.extents[[0, 2]], [2 * (a - parts.LAYER_MM), 110.0], atol=0.02)
            v = mesh.vertices[mesh.vertices[:, 1] > -b + parts.LAYER_MM + 3.01]
            distance = parts.wear.normal_height(v[:, 0], v[:, 1] - b, a, b)
            np.testing.assert_allclose(distance, parts.LAYER_MM, atol=0.02)

    def test_readme_numbers_are_the_records(self):
        text = (parts.BASE / 'README.md').read_text(encoding='utf-8')
        self.assertTrue(CHECK['ok'])
        for name, p in CHECK['parts'].items():
            row = re.search(rf'^\| \[stl/{name}\.stl\][^\n]*', text, re.M)[0]
            self.assertIn(f"{comma(p['slicer']['mass_g'])} g", row, name)
            self.assertEqual(p['slicer']['warnings'], [], name)
        designs = {d['key']: d for d in parts.wear.designs()}
        for stiffness in (15, 40, 100):
            flat = parts.peaks(designs['v83_normal'], stiffness)
            row = re.search(rf'^\| {stiffness} kPa/mm[^\n]*', text, re.M)[0]
            for wrist, size in parts.PHANTOMS.items():
                own = parts.peaks(designs[f'v84_{size}'], stiffness)[wrist]['rahat']
                self.assertIn(f"{comma(own)} / {comma(flat[wrist]['rahat'])}", row)


if __name__ == '__main__':
    unittest.main()
