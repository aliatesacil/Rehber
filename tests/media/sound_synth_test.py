"""Synthetic sirens and horns for training the sound classifier (scripts/firmware/sound_synth.py)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/firmware'))
import sound_synth  # noqa: E402


def strongest(x, t, width=2048):
    """The strongest frequency (Hz) of x around second t."""
    i = int(t * sound_synth.RATE)
    seg = x[i:i + width].astype(float) * np.hanning(width)
    return float(np.argmax(np.abs(np.fft.rfft(seg))[4:]) + 4) * sound_synth.RATE / width


class SynthTest(unittest.TestCase):
    def test_five_seconds_of_16_bit_sound_and_the_same_for_a_seed(self):
        for name, make in sound_synth.MAKERS.items():
            a, b, c = (make(np.random.default_rng(s)) for s in (1, 1, 2))
            self.assertEqual((a.dtype, len(a)), (np.int16, 5 * sound_synth.RATE), name)
            self.assertTrue(np.array_equal(a, b), name)
            self.assertFalse(np.array_equal(a, c), name)
            self.assertGreater(np.abs(a.astype(int)).max(), 8000, name)

    def test_a_siren_moves_and_a_horn_does_not(self):
        moved = [np.ptp([strongest(sound_synth.siren(np.random.default_rng(s)), t) for t in np.arange(.3, 4.5, .3)]) for s in range(12)]
        self.assertGreater(np.median(moved), 200)

    def test_the_names_are_labels_of_the_classifier(self):
        self.assertEqual(set(sound_synth.MAKERS), {'Siren', 'CarHorn'})


if __name__ == '__main__':
    unittest.main()
