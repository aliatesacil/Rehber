"""Clip-on camera cover for the v82 prototype: it must blind the lens at every drum angle and stay clear of the case."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'mechanical'))
import kamera_kapagi as kapak   # noqa: E402

CHECK = json.loads((kapak.BASE / 'check.json').read_text(encoding='utf-8'))


class CameraCover(unittest.TestCase):
    def setUp(self):
        self.mesh = trimesh.load(kapak.BASE / 'stl' / 'kamera-kapagi-takili.stl', force='mesh')

    def test_record_belongs_to_these_files(self):
        for name, digest in CHECK['sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
        self.assertTrue(CHECK['ok'])
        self.assertTrue(self.mesh.is_watertight)

    def test_lens_sees_only_the_cover_at_every_drum_angle(self):
        for angle in (-45, 0, 45):
            self.assertEqual(kapak.open_view(self.mesh, angle), 0.0, angle)

    def test_view_check_notices_a_cover_that_is_not_there(self):
        self.mesh.apply_translation([30, 0, 0])   # beside the lens: every ray is free
        self.assertEqual(kapak.open_view(self.mesh, 0), 1.0)

    def test_nothing_is_touched_but_the_two_spring_contacts(self):
        clash = CHECK['clash_mm3']
        self.assertEqual({k: v for k, v in clash.items() if v > 0}, {})
        self.assertGreaterEqual(set(clash), {'kasa-kapali', 'kasa-acik', 'tambur', 'serit-kablo', 'tuslar'})
        self.assertGreater(CHECK['spring_contact_mm3'], 0)
        for part, volume in CHECK['control_lowered_2mm_clash_mm3'].items():   # the probe does see a real clash
            self.assertGreater(volume, 0, part)

    def test_read_key_stays_reachable(self):
        self.assertLessEqual(self.mesh.bounds[1][0], 51.4 - 1.0)   # the key cap starts at x = 51.4

    def test_mark_is_not_the_stop_key(self):
        """STOP carries two bars, READ one dot; the cover carries one wide bar, like the slider of the v84 body."""
        v = self.mesh.vertices
        top = np.unique(v[v[:, 2] > self.mesh.bounds[1][2] - 0.01].round(3), axis=0)
        self.assertEqual(len(top), 4)   # one rectangle
        self.assertGreaterEqual(np.ptp(top[:, 1]), 2.5)

    def test_readme_says_what_the_record_says(self):
        text = (kapak.BASE / 'README.md').read_text(encoding='utf-8')
        s = CHECK['slicer']
        self.assertIn(f"{s['mass_g']:.2f} g".replace('.', ','), text)
        self.assertIn(s['print_time'], text)
        self.assertEqual(s['warnings'], [])
        self.assertRegex(text, re.compile('basılmadı', re.I))


if __name__ == '__main__':
    unittest.main()
