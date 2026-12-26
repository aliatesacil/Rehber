"""scripts/tests/eval_arm_recordings.py: telefonun kol kaydını okur, saatin kodundan geçirir, doğru sayar."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/tests'))
import eval_arm_recordings as ev  # noqa: E402


class ArmRecordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = ev.build(Path(cls.tmp.name))
        cls.sample = Path(cls.tmp.name) / 'ornek.csv'
        cls.sample.write_text(subprocess.run([str(cls.exe), '--ornek', '3'], capture_output=True, text=True, check=True).stdout,
                              encoding='utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def write(self, text):
        p = Path(self.tmp.name) / 'x.csv'
        p.write_text(text, encoding='utf-8')
        return p

    def test_reads_what_the_phone_writes(self):
        rec = ev.load(ROOT / 'tests/media/fixtures/kol-kaydi-ornek.csv')
        self.assertEqual((rec.head['tur'], rec.head['kol'], rec.head['yuz']), ('deneme', 'sol', 'dis'))
        self.assertEqual([(m.motion, round(m.t, 3)) for m in rec.marks], [('cevir-asagi', 1.01), ('kapak', 1.5)])
        self.assertEqual(list(rec.acc[0]), [1.0, 12, -998, 40])
        self.assertAlmostEqual(rec.gyro[1][2], 300.0)

    def test_counts_hits_misses_and_false_alarms(self):
        r = ev.judge(self.exe, ev.load(self.sample))
        self.assertEqual(r.asked['cevir-asagi'], [3, 3])
        self.assertEqual(r.asked['cevir-yukari'], [2, 3])   # üçüncüsü hiç yapılmadı
        self.assertEqual(r.quiet['kapak'], [0, 1])
        self.assertEqual(r.unasked, 0)
        self.assertFalse(r.warnings)

    def test_a_twist_nobody_asked_for_is_a_false_alarm(self):
        text = self.sample.read_text(encoding='utf-8').replace('cevir-asagi', 'serbest').replace('tur=deneme', 'tur=gunluk')
        r = ev.judge(self.exe, ev.load(self.write(text)))
        self.assertEqual((r.free_listen, r.free_read), (3, 0))
        self.assertGreater(r.free_hours, 0)

    def test_a_command_during_a_jar_counts_once(self):
        text = self.sample.read_text(encoding='utf-8').replace('cevir-asagi,3', 'kapak,3')
        r = ev.judge(self.exe, ev.load(self.write(text)))
        self.assertEqual((r.quiet['kapak'], r.unasked), ([1, 2], 0))

    def test_a_turn_is_timed_like_the_watch_does_and_slow_ones_are_kept(self):
        w = np.array([0] * 5 + [50] * 10 + [200] * 10 + [0] * 5 + [-60] * 40 + [0] * 5, float)
        turns = [tuple(round(v) for v in x) for x in ev.half_turns(np.arange(len(w)) * 0.02, w)]
        self.assertEqual(turns, [(200, 40, 200), (60, 48, 800)])

    def test_a_phone_strapped_upside_down_is_noticed(self):
        rows = []
        for line in self.sample.read_text(encoding='utf-8').splitlines():
            c = line.split(',')
            if c[0] in 'ag' and len(c) == 5:   # ekran düzleminde 180° dönük: X ve Y ters
                c[2], c[3] = str(-int(c[2])), str(-int(c[3]))
            rows.append(','.join(c))
        r = ev.judge(self.exe, ev.load(self.write('\n'.join(rows) + '\n')))
        self.assertTrue(any('ters' in w for w in r.warnings), r.warnings)

    def test_the_inner_side_of_the_wrist_faces_the_other_way(self):
        rows = []
        for line in self.sample.read_text(encoding='utf-8').replace('yuz=dis', 'yuz=ic').splitlines():
            c = line.split(',')
            if c[0] in 'ag' and len(c) == 5:   # telefon bileğin iç yüzünde: X ve Z ters
                c[2], c[4] = str(-int(c[2])), str(-int(c[4]))
            rows.append(','.join(c))
        r = ev.judge(self.exe, ev.load(self.write('\n'.join(rows) + '\n')))
        self.assertEqual((r.asked['cevir-asagi'], r.asked['cevir-yukari']), ([3, 3], [2, 3]))

    def test_a_recording_cut_in_the_middle_of_a_line_still_counts(self):
        text = self.sample.read_text(encoding='utf-8')
        r = ev.judge(self.exe, ev.load(self.write(text[:text.index('i,15580000')] + 'a,155')))
        self.assertEqual(r.asked['cevir-asagi'], [2, 2])

    def test_measures_the_turns_people_really_make(self):
        turns = ev.judge(self.exe, ev.load(self.sample)).turns
        self.assertGreaterEqual(len(turns), 20)   # beş çift çevirme, dörder yarım dönüş
        for peak, angle, ms in turns:
            self.assertTrue(100 < peak < 900 and 18 <= angle < 180 and 60 < ms < 700, (peak, angle, ms))

    def test_a_broken_file_is_refused(self):
        for bad in ('', 'merhaba\n', '# rehber-kol-kaydi 2\n', '# rehber-kol-kaydi 1\n# tur=deneme\n'):
            with self.assertRaises(ValueError):
                ev.load(self.write(bad))

    def test_a_slow_sensor_is_said(self):
        rows = [x for x in self.sample.read_text(encoding='utf-8').splitlines()
                if x[0] != 'g' or int(x.split(',')[1]) // 20_000 % 2]
        r = ev.judge(self.exe, ev.load(self.write('\n'.join(rows) + '\n')))
        self.assertEqual(['Dönme sensörü yavaş: saniyede 25 ölçüm.'], r.warnings)

    def test_a_hole_in_the_recording_is_said(self):
        rows = [x for x in self.sample.read_text(encoding='utf-8').splitlines()
                if not (x[0] in 'ag' and 8_000_000 < int(x.split(',')[1]) < 9_000_000)]
        r = ev.judge(self.exe, ev.load(self.write('\n'.join(rows) + '\n')))
        self.assertTrue(any('boşluk' in w for w in r.warnings), r.warnings)
        t = ev.grid(ev.load(Path(self.tmp.name) / 'x.csv'))[0]
        self.assertFalse(((t > 8.01) & (t < 8.98)).any())   # boşluk uydurma ölçümle doldurulmaz


if __name__ == '__main__':
    unittest.main()
