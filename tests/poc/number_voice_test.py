"""Sayı sözcükleri yanlış yerden bölünmesin: "al-tı"nın içindeki durak sözcük arası sayılmaz."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts' / 'firmware'))
import number_voice as nv  # noqa: E402

RATE = 16000


def speech(*parts):
    """(+süre) ses, (-süre) sessizlik; saniye."""
    rng = np.random.default_rng(3)
    return np.concatenate([rng.normal(0, 0.2 if p > 0 else 0.0002, int(abs(p) * RATE)) for p in parts])


class NumberVoiceTest(unittest.TestCase):
    def test_a_stop_inside_a_word_is_not_a_word_boundary(self):
        parts = nv.cut(speech(-.1, .15, -.09, .15, -.3, .4, -.28, .35, -.1), RATE, 3)       # al-tı, yedi, on
        for part, word in zip(parts, (.15 + .09 + .15, .4, .35), strict=True):
            self.assertAlmostEqual(len(part) / RATE, word + .05 + .06, delta=.02)      # 0,05 s önce, 0,06 s sonra pay

    def test_unclear_pauses_are_refused(self):
        self.assertIsNone(nv.cut(speech(-.1, .3, -.12, .3, -.11, .3, -.1), RATE, 2))
        self.assertIsNone(nv.cut(speech(-.1, .3, -.3, .05, -.1), RATE, 2))
        self.assertIsNone(nv.cut(speech(-.1, .9, -.1), RATE, 2))

    def test_every_number_word_has_a_row_and_only_ten_uses_commas(self):
        words = 'bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen doksan yüz'.split()
        self.assertEqual([w for w in words if nv.group_of(w) is None or w not in nv.group_of(w)], [])
        self.assertEqual([w for w in words if nv.COMMA in nv.group_of(w)], ['on'])
        self.assertIsNone(nv.group_of('merhaba'))


if __name__ == '__main__':
    unittest.main()
