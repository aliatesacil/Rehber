"""Sesli komut kayıt kiti (scripts/tests/record_voice_commands.py) ve ölçüm betiğinin kayıt klasörü girişi
(scripts/tests/eval_voice_commands.py --recordings).

Mikrofon yerine sahte bir kaydedici WAV yazar; kullanıcının cevapları sıralı bir listeden gelir.
"""
import csv
import datetime
import importlib.util
import math
import struct
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rk = load('record_voice_commands', 'scripts/tests/record_voice_commands.py')
ev = load('eval_voice_commands', 'scripts/tests/eval_voice_commands.py')

SENTENCES = {'Saat kaç': ['Saat kaç?', 'Şu an saat kaç?'], 'Oku': ['Oku.']}


def write_wav(path, seconds=1.0, amp=8000, rate=16000):
    n = int(seconds * rate)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(amp * math.sin(i / 8))) for i in range(n)))


class FakeRecorder:
    """Each start() writes the next take: (seconds, amplitude)."""

    def __init__(self, takes):
        self.takes = list(takes)
        self.started = 0

    def start(self, path):
        seconds, amp = self.takes.pop(0) if self.takes else (1.0, 8000)
        write_wav(path, seconds, amp)
        self.started += 1

    def stop(self):
        pass


def session(out, answers, takes=(), today=datetime.date(2026, 12, 9)):
    replies = list(answers)
    said = []
    s = rk.Session(out, 'G-01', 'test', recorder=FakeRecorder(takes), ask=lambda _p: replies.pop(0),
                   say=said.append, today=today)
    return s, said


def manifest(out):
    with (Path(out) / rk.MANIFEST).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


class RecordingKitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_consent_no_recording(self):
        s, said = session(self.out, ['hayır'])
        self.assertEqual(s.run(SENTENCES), 0)
        self.assertFalse((self.out / 'G-01').exists())
        self.assertIn('Rıza yoksa kayıt yapılmaz.', said)

    def test_records_every_sentence_into_the_manifest(self):
        s, _ = session(self.out, ['evet'] + ['', '', ''] * 3)
        self.assertEqual(s.run(SENTENCES), 3)
        rows = manifest(self.out)
        self.assertEqual(sorted(r['text'] for r in rows), ['Oku.', 'Saat kaç?', 'Şu an saat kaç?'])
        self.assertTrue(all((self.out / r['file']).is_file() and r['speaker'] == 'G-01' for r in rows))
        self.assertEqual({r['label'] for r in rows}, {'Saat kaç', 'Oku'})
        with (self.out / rk.SPEAKERS).open(encoding='utf-8') as f:
            self.assertEqual(list(csv.DictReader(f)), [{'speaker': 'G-01', 'date': '2026-12-09', 'mic': 'test'}])
        # what the evaluation reads back
        loaded = ev.load_recordings(self.out)
        self.assertEqual(len(loaded), 3)

    def test_resume_skips_recorded_sentences(self):
        s, _ = session(self.out, ['evet', '', '', '', '', '', 'ç'])
        self.assertEqual(s.run(SENTENCES), 1)
        s2, said = session(self.out, ['evet'] + ['', '', ''] * 2)
        self.assertEqual(s2.run(SENTENCES), 2)
        self.assertIn('1 cümle kayıtlı, 2 kaldı.', said)
        self.assertEqual(len(manifest(self.out)), 3)

    def test_quiet_take_is_recorded_again(self):
        # first take too quiet -> Enter re-records; second take is fine
        s, said = session(self.out, ['evet', '', '', '', '', '', ''] + ['', '', ''] * 2,
                          takes=[(1.0, 300), (1.0, 8000)])
        self.assertEqual(s.run(SENTENCES), 3)
        self.assertTrue(any('çok sessiz' in m for m in said))
        self.assertEqual(s.recorder.started, 4)

    def test_problem_take_can_be_kept_or_skipped(self):
        s, _ = session(self.out, ['evet', '', '', 'k', '', '', 'a', '', '', ''], takes=[(0.2, 8000), (1.0, 8000)])
        self.assertEqual(s.run(SENTENCES), 2)
        self.assertEqual(len(manifest(self.out)), 2)
        self.assertEqual(len(list((self.out / 'G-01').glob('*.wav'))), 2)

    def test_clipped_take_is_flagged(self):
        path = self.out / 'x.wav'
        write_wav(path, 1.0, 32767)
        self.assertTrue(any('çok yüksek' in p for p in rk.check(path)))
        write_wav(path, 0.3, 8000)
        self.assertTrue(any('çok kısa' in p for p in rk.check(path)))
        path.write_bytes(b'not a wav')
        self.assertTrue(rk.check(path)[0].startswith('dosya okunamadı'))

    def test_delete_and_listing(self):
        s, _ = session(self.out, ['evet'] + ['', '', ''] * 3)
        s.run(SENTENCES)
        said = []
        late = rk.listing(self.out, today=datetime.date(2026, 12, 30), say=said.append)
        self.assertEqual(late, ['G-01'])
        self.assertIn('silinmeli', said[0])
        self.assertEqual(rk.listing(self.out, today=datetime.date(2026, 12, 20), say=said.append), [])
        self.assertEqual(rk.delete(self.out, 'G-01', say=said.append), 3)
        self.assertFalse((self.out / 'G-01').exists())
        self.assertEqual(manifest(self.out), [])

    def test_the_wake_word_list_stands_beside_the_commands(self):
        """`--set rehber`: the same folder, code and deletion; the command measurement does not count its files."""
        self.assertEqual(set(rk.REHBER), {'rehber', 'rehbersiz'})
        self.assertTrue(all('rehber' in t.lower().split(',')[0] for t in rk.REHBER['rehber']))
        session(self.out, ['evet'] + ['', '', ''] * 3)[0].run(SENTENCES)
        n = sum(map(len, rk.REHBER.values()))
        self.assertEqual(session(self.out, ['evet'] + ['', '', ''] * n)[0].run(rk.REHBER, rk.REHBER_START), n)
        rows = manifest(self.out)
        self.assertEqual((len(rows), len({r['file'] for r in rows})), (3 + n, 3 + n))
        self.assertEqual(rk.delete(self.out, 'G-01', say=lambda *_: None), 3 + n)
        self.assertGreaterEqual(rk.REHBER_START, sum(map(len, rk.load_sentences().values())))

    def test_plan_is_stable_and_shuffled_per_speaker(self):
        a = rk.plan(ev.SENTENCES, 'G-01')
        self.assertEqual(a, rk.plan(ev.SENTENCES, 'G-01'))
        self.assertNotEqual(a, rk.plan(ev.SENTENCES, 'G-02'))
        self.assertEqual(sorted(i for i, *_ in a), list(range(75)))

    def test_a_name_is_not_a_speaker_code(self):
        import contextlib  # noqa: PLC0415
        import io  # noqa: PLC0415
        for bad in ('Ali', 'K01', 'g-01', 'G-1', 'G-001', 'X-01'):
            err = io.StringIO()
            with self.subTest(bad), self.assertRaises(SystemExit), contextlib.redirect_stderr(err):
                rk.main(['--out', str(self.out), '--speaker', bad])
            self.assertIn('katılımcı kodu değil', err.getvalue())


class EvalRecordingsTest(unittest.TestCase):
    def test_parse_snrs(self):
        self.assertEqual(ev.parse_snrs('temiz,5,0,-3'), (ev.CLEAN, 5, 0, -3))
        self.assertEqual(ev.parse_snrs('5, -3'), (5, -3))

    def test_load_recordings_skips_unknown_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            write_wav(out / 'a.wav')
            write_wav(out / 'b.wav')
            with (out / ev.MANIFEST).open('w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, fieldnames=ev.MANIFEST_FIELDS)
                w.writeheader()
                w.writerow({'file': 'a.wav', 'label': 'Oku', 'text': 'Oku.', 'speaker': 'G-01', 'variant': '1'})
                w.writerow({'file': 'b.wav', 'label': 'Uç', 'text': 'Uç.', 'speaker': 'G-01', 'variant': '1'})
                w.writerow({'file': 'c.wav', 'label': 'Oku', 'text': 'Oku.', 'speaker': 'G-01', 'variant': '2'})
            import contextlib  # noqa: PLC0415
            import io  # noqa: PLC0415
            with contextlib.redirect_stderr(io.StringIO()):
                rows = ev.load_recordings(out)
            self.assertEqual([r['file'] for r in rows], ['a.wav'])

    def test_active_rms_ignores_room_noise_and_clean_mix_adds_no_noise(self):
        try:
            import numpy as np  # noqa: PLC0415
        except ImportError:
            self.skipTest('numpy yok')
        rng = np.random.default_rng(0)
        room = rng.normal(0, 30, 16000).astype(np.float32)
        speech = (3000 * np.sin(np.arange(8000) / 5)).astype(np.float32)
        sig = np.concatenate([room, speech + room[:8000], room])
        self.assertAlmostEqual(ev.active_rms(sig), 3000 / np.sqrt(2), delta=60)
        pcm, clip = ev.mix(speech, ev.CLEAN, None, [])
        self.assertIsNone(clip)
        out = np.frombuffer(pcm, '<i2')
        self.assertEqual(len(out), len(speech) + 2 * 4800)
        self.assertTrue(np.all(out[:4800] == 0))


if __name__ == '__main__':
    unittest.main()
