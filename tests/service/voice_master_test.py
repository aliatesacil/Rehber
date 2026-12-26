"""services/ocr/voice_master.py: level, silence trim, clicks, peak limit and the EQ shape."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'services' / 'ocr'))
import voice_master as vm  # noqa: E402

SR = 22050


def tone(freq, seconds, amp, sr=SR):
    t = np.arange(int(seconds * sr)) / sr
    return amp * np.sin(2 * np.pi * freq * t)


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


class Master(unittest.TestCase):
    def test_quiet_and_loud_speech_end_at_the_same_level(self):
        for amp in (0.02, 0.3, 0.9):
            y = vm.master(tone(440, 1.0, amp), SR)
            self.assertAlmostEqual(rms_db(y), vm.TARGET_RMS_DBFS, delta=0.6, msg=amp)

    def test_peak_never_exceeds_the_ceiling(self):
        x = tone(440, 0.5, 0.05)
        x[1000] = 1.0     # a click far above the speech level
        y = vm.master(x, SR)
        self.assertLessEqual(np.max(np.abs(y)), 10 ** (vm.PEAK_DBFS / 20) + 1e-9)

    def test_leading_and_trailing_silence_is_trimmed_with_a_small_pad(self):
        x = np.concatenate([np.zeros(SR), tone(300, 0.5, 0.3), np.zeros(SR)])
        y = vm.master(x, SR)
        self.assertLess(len(y) / SR, 0.5 + 2 * vm.PAD_S + 0.05)
        self.assertGreater(len(y) / SR, 0.5)

    def test_no_click_at_the_edges(self):
        y = vm.master(tone(300, 0.5, 0.5), SR)
        self.assertLess(abs(y[0]), 1e-3)
        self.assertLess(abs(y[-1]), 1e-3)

    def test_eq_cuts_rumble_and_lifts_presence(self):
        low = vm._eq(tone(40, 1.0, 0.5), SR)
        mid = vm._eq(tone(1000, 1.0, 0.5), SR)
        pres = vm._eq(tone(2830, 1.0, 0.5), SR)
        self.assertLess(rms_db(low), rms_db(tone(40, 1.0, 0.5)) - 10)          # 40 Hz: at least 10 dB down
        self.assertAlmostEqual(rms_db(mid), rms_db(tone(1000, 1.0, 0.5)), delta=0.3)
        self.assertAlmostEqual(rms_db(pres) - rms_db(tone(2830, 1.0, 0.5)), vm.PRESENCE_DB, delta=0.4)

    def test_presence_bell_is_one_octave_wide_like_the_servers(self):
        # A width is given at half the gain: +1.25 dB at 2 and 4 kHz, nothing at 1 and 6 kHz. Dividing the half width
        # by two (a proposal of 20 Dec 2026) would lift 2 and 4 kHz by 0 dB.
        for freq, expected in ((1000, 0.0), (2000, 1.25), (2828, 2.5), (4000, 1.25), (6000, 0.0)):
            x = tone(freq, 1.0, 0.3)
            self.assertAlmostEqual(rms_db(vm._eq(x, SR)) - rms_db(x), expected, delta=0.1, msg=freq)

    def test_the_trim_keeps_every_sound_within_40_db(self):
        # a quiet ending ("ş", a released "k") 35 dB under the vowel stays, with PAD_S of air after it
        rng = np.random.default_rng(3)
        hiss = rng.standard_normal(int(0.05 * SR))
        hiss *= 0.3 / np.sqrt(2) * 10 ** (-35 / 20) / np.sqrt(np.mean(hiss ** 2))
        x = np.concatenate([tone(300, 0.5, 0.3), np.zeros(int(0.08 * SR)), hiss, np.zeros(SR)])
        self.assertGreaterEqual(len(vm.master(x, SR)) / SR, 0.5 + 0.08 + 0.05 + vm.PAD_S - 0.02)

    def test_stretch_changes_the_time_and_not_the_pitch(self):
        x = tone(200, 2.0, 0.3)
        for factor in (0.75, 1.18, 1.4):
            y = vm.stretch(x, SR, factor)
            self.assertAlmostEqual(len(y) / len(x), factor, delta=0.01)
            spectrum = np.abs(np.fft.rfft(y * np.hanning(len(y))))
            self.assertAlmostEqual(np.argmax(spectrum) * SR / len(y), 200, delta=1.5)
            self.assertAlmostEqual(rms_db(y), rms_db(x), delta=0.2)
            self.assertLessEqual(np.max(np.abs(np.diff(y))), 1.05 * np.max(np.abs(np.diff(x))))     # no clicks at the joins
        self.assertIs(vm.stretch(x, SR, 1.0), x)
        self.assertEqual(len(vm.stretch(np.zeros(10), SR, 1.4)), 10)

    def test_wav_round_trip_and_silence(self):
        data = vm.write_wav(tone(500, 0.4, 0.2), 16000)
        out = vm.master_wav_bytes(data)
        y, sr = vm.read_wav(out)
        self.assertEqual(sr, 16000)
        self.assertAlmostEqual(rms_db(y), vm.TARGET_RMS_DBFS, delta=0.7)
        self.assertEqual(len(vm.master(np.zeros(SR), SR)), 0)   # pure silence -> nothing to say


if __name__ == '__main__':
    unittest.main()
