"""services/ocr/tts.py and the server's use of it: in-process voice, wrist filter, MP3 format, fallbacks, streaming."""
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import app as app_module  # noqa: E402
import tr_speech  # noqa: E402
import tts  # noqa: E402

RATE = 22050
VOICE_PYTHON = ROOT / '.tools/agent-e2e/bin/python'
VOICE_MODEL = ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'


def tone(freq, seconds=0.5, amp=0.3, rate=RATE):
    return (amp * np.sin(2 * np.pi * freq * np.arange(int(seconds * rate)) / rate)).astype(np.float32)


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-12)


class FakeConfig:
    def __init__(self, length_scale, noise_scale, noise_w_scale):
        self.length_scale, self.noise_scale, self.noise_w_scale = length_scale, noise_scale, noise_w_scale


class FakeVoice:
    """One 0.5 s tone per sentence, as piper_tts.PiperVoice.synthesize (one chunk per sentence)."""
    def __init__(self, error=None, sleep=0.0):
        self.config = types.SimpleNamespace(sample_rate=RATE)
        self.session = object()
        self.error, self.sleep, self.calls = error, sleep, []
        self.running = self.most = 0
        self.lock = threading.Lock()

    def synthesize(self, text, config):
        self.calls.append((text, config))
        for sentence in [s for s in text.split('.') if s.strip()]:
            with self.lock:
                self.running += 1
                self.most = max(self.most, self.running)
            time.sleep(self.sleep)
            with self.lock:
                self.running -= 1
            if self.error is not None:
                raise self.error
            yield types.SimpleNamespace(audio_float_array=tone(440))


def speech(voice, **kwargs):
    return tts.PiperSpeech('/yok.onnx', loader=lambda model: (voice, FakeConfig), **kwargs)


def frames(mp3):
    """Frame sizes by the rule of firmware/esp32/RehberV10/Mp3Speech.h; fails on anything the wristband refuses."""
    at, sizes = 0, []
    while at < len(mp3):
        p = mp3[at:at + 4]
        ok = len(p) == 4 and p[0] == 0xff and p[1] == 0xf3 and (p[2] & 0xfc) == 0x48 and (p[3] & 0xc0) == 0xc0 \
            and (p[3] & 3) != 2
        if not ok:
            raise AssertionError(f'not a 16 kHz mono 32 kbit/s MPEG-2 Layer III frame at {at}: {p.hex()}')
        sizes.append(144 + ((p[2] >> 1) & 1))
        at += sizes[-1]
    if at != len(mp3):
        raise AssertionError('truncated last frame')
    return sizes


class SplitSpoken(unittest.TestCase):
    def test_sentences_first_one_short(self):
        self.assertEqual(tts.split_spoken('Acil başlık hemen okunmalı. Uzun açıklama burada devam ediyor. Son cümle burada bitti.'),
                         ['Acil başlık hemen okunmalı.', 'Uzun açıklama burada devam ediyor.', 'Son cümle burada bitti.'])

    def test_very_short_sentences_are_joined(self):
        self.assertEqual(tts.split_spoken('Evet. Kutu kırmızı. Üzerinde yazı var ama okunmuyor.'),
                         ['Evet. Kutu kırmızı.', 'Üzerinde yazı var ama okunmuyor.'])
        self.assertEqual(tts.split_spoken('Üzerinde yazı var ama okunmuyor. Evet.'),
                         ['Üzerinde yazı var ama okunmuyor. Evet.'])
        self.assertEqual(tts.split_spoken('Evet.'), ['Evet.'])
        self.assertEqual(tts.split_spoken(''), [])

    def test_a_long_sentence_is_never_cut_inside_a_number(self):
        number = tr_speech.number_words(987654321)
        for lead in range(60, 139):
            text = ('a' * 9 + ' ') * (lead // 10) + 'b' * (lead % 10) + ' ' + number + ' miligram ' + 'sözcük ' * 30
            pieces = tts.split_spoken(text)
            self.assertEqual(' '.join(pieces).split(), text.split())
            self.assertTrue(any(number + ' miligram' in p for p in pieces), pieces)
            self.assertLessEqual(len(pieces[0]), 140)
            self.assertLessEqual(max(map(len, pieces)), 220)

    def test_text_without_spaces(self):
        self.assertEqual(''.join(tts.split_spoken('x' * 500)), 'x' * 500)


class Voice(unittest.TestCase):
    def test_settings_and_sentence_silence_match_the_command_line(self):
        voice = FakeVoice()
        samples, rate = speech(voice).samples('Bir. İki.\nÜç.', 1.18)
        self.assertEqual(rate, RATE)
        self.assertEqual([c[0] for c in voice.calls], ['Bir. İki.', 'Üç.'])     # line by line
        cfg = voice.calls[0][1]
        self.assertEqual((cfg.length_scale, cfg.noise_scale, cfg.noise_w_scale), (1.18, 0.45, 0.6))
        self.assertEqual(len(samples), 3 * RATE // 2 + 2 * int(RATE * 0.15))

    def test_loads_once_for_many_threads_and_runs_two_at_a_time(self):
        loads, voice = [], FakeVoice(sleep=0.02)

        def loader(model):
            loads.append(model)
            time.sleep(0.05)
            return voice, FakeConfig
        sp = tts.PiperSpeech('/x.onnx', loader=loader)
        got = []
        threads = [threading.Thread(target=lambda: got.append(len(sp.samples('Bir.')[0]))) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual((len(loads), got), (1, [RATE // 2] * 8))
        self.assertLessEqual(voice.most, tts.MAX_PARALLEL)

    def test_the_deadline_covers_the_sentences_and_the_queue(self):
        sp = speech(FakeVoice(sleep=0.05), timeout=0.12)
        t0 = time.monotonic()
        with self.assertRaises(tts.SpeechTimeout):
            sp.samples('a. ' * 100)
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertTrue(sp.usable)                 # a busy moment does not switch the voice off
        for _ in range(tts.MAX_PARALLEL):
            sp._slots.acquire()
        with self.assertRaises(tts.SpeechTimeout):
            sp.samples('Bir.')

    def test_a_voice_that_never_returns_does_not_delay_every_later_answer(self):
        release = threading.Event()
        self.addCleanup(release.set)
        voice = FakeVoice()
        voice.synthesize = lambda text, config: release.wait(30) and iter(())
        sp = speech(voice, timeout=0.05)
        with patch.object(tts, 'STUCK_AFTER_S', 0.1), self.assertLogs('rehber.tts', 'ERROR'):
            for _ in range(tts.MAX_PARALLEL):
                threading.Thread(target=sp.samples, args=('a',), daemon=True).start()
            while len(sp._running) < tts.MAX_PARALLEL:
                time.sleep(0.005)
            with self.assertRaises(tts.SpeechTimeout):      # busy, perhaps only slow: wait for our own deadline
                sp.samples('b')
            self.assertTrue(sp.usable)
            time.sleep(0.15)
            started = time.monotonic()
            with self.assertRaises(tts.SpeechUnavailable) as caught:
                sp.samples('c', timeout=10)
        self.assertEqual(caught.exception.reason, 'stuck')
        self.assertLess(time.monotonic() - started, 1)
        self.assertFalse(sp.usable)                         # from now on the command line speaks at once

    def test_onnx_is_told_to_stop_at_the_deadline(self):
        class Options:
            terminate = False

        class Session:
            def run(self, outputs, inputs, options):
                while not options.terminate:
                    time.sleep(0.005)
                raise RuntimeError('Exiting due to terminate flag being set to true.')
        session = tts._DeadlineSession(Session(), Options)
        session.set_deadline(time.monotonic() + 0.05)
        with self.assertRaises(tts.SpeechTimeout):
            session.run(None, {})
        with self.assertRaises(tts.SpeechTimeout):       # already late: ONNX is not even started
            session.run(None, {})

    def test_too_long_speech_is_refused_as_before(self):
        with self.assertRaisesRegex(ValueError, 'text_too_long'):
            speech(FakeVoice()).samples('a. ' * 120)

    def test_control_characters_do_not_reach_the_phonemiser(self):
        voice = FakeVoice()
        speech(voice).samples('Bir\x00iki.\x07', 1.0)
        self.assertEqual(voice.calls[0][0], 'Bir iki.')
        voice.error = ValueError('embedded null character')      # any other ValueError is a failure, not "too long"
        with self.assertLogs('rehber.tts', 'ERROR'), self.assertRaises(tts.SpeechUnavailable):
            speech(voice).samples('Bir.')

    def test_missing_package_and_broken_voice(self):
        def missing(model):
            raise ImportError('piper_tts')
        sp = tts.PiperSpeech('/x.onnx', loader=missing)
        with self.assertRaises(tts.SpeechUnavailable):
            sp.samples('Bir.')
        self.assertFalse(sp.usable)
        sp = speech(FakeVoice(error=RuntimeError('onnx')))
        with self.assertLogs('rehber.tts', 'ERROR') as logs:
            for _ in range(tts.FAILURES_BEFORE_OFF):
                self.assertTrue(sp.usable)
                with self.assertRaises(tts.SpeechUnavailable):
                    sp.samples('Gizli söz.')
        self.assertFalse(sp.usable)
        self.assertNotIn('Gizli', ' '.join(logs.output))


class WristFilter(unittest.TestCase):
    def gain_db(self, freq, rate=RATE):
        y = tts.wrist_pcm(tone(freq, 1.0, 0.3, rate), rate, 1.0)
        return db(y[2000:-2000]) - db(tone(freq, 1.0, 0.3, rate))

    def test_same_curve_as_the_ffmpeg_filters(self):
        # highpass=f=80 (-3 dB at 80 Hz, 2nd order), equalizer 3 kHz +2.5 dB one octave wide (half the gain at its edges)
        for freq, expected, delta in ((40, -12.3, 0.3), (80, -3.0, 0.1), (500, 0.05, 0.1), (3000, 2.5, 0.05),
                                      (2121, 1.25, 0.15), (4243, 1.25, 0.15), (6500, 0.2, 0.2)):
            self.assertAlmostEqual(self.gain_db(freq), expected, delta=delta, msg=freq)
        self.assertLess(self.gain_db(8500), -60)         # nothing folds back under 8 kHz
        self.assertAlmostEqual(self.gain_db(500, 16000), 0.05, delta=0.1)      # a 16 kHz voice needs no resampling

    def test_length_gain_and_edges(self):
        x = tone(1000, 1.0)
        y = tts.wrist_pcm(x, RATE, 0.5)
        self.assertEqual((len(y), y.dtype), (16000, np.float32))
        self.assertAlmostEqual(db(y) - db(x), -5.84, delta=0.1)     # -6.02, and +0.17 from the bell at 1 kHz
        self.assertEqual(len(tts.wrist_pcm(np.zeros(0), RATE, 1.0)), 0)
        self.assertLessEqual(np.max(np.abs(tts.wrist_pcm(tone(3000, 0.2, 1.0), RATE, 2.0))), 1.0)
        # no wrap-around: a click at the very end does not appear at the start
        x = np.zeros(RATE, dtype=np.float32)
        x[-1] = 1.0
        self.assertLess(np.max(np.abs(tts.wrist_pcm(x, RATE, 1.0)[:8000])), 1e-3)


@unittest.skipUnless(tts._lame(), 'libmp3lame yok')
class Mp3(unittest.TestCase):
    def test_every_frame_is_what_the_wristband_accepts(self):
        for seconds in (0.0, 0.01, 0.5, 3.0):
            pcm = tts.wrist_pcm(tone(440, seconds), RATE, 0.85)
            sizes = frames(tts.encode_mp3(pcm))
            self.assertGreaterEqual(len(sizes) * 576, len(pcm))
            self.assertLessEqual(len(sizes) * 576, len(pcm) + 4 * 576)
        self.assertLessEqual(len(frames(tts.encode_mp3(np.zeros(60 * 16000, dtype=np.float32)))), 1694)  # device limit

    def test_pieces_can_be_joined(self):
        a, b = tts.encode_mp3(tone(440, 0.5, rate=16000)), tts.encode_mp3(tone(880, 0.5, rate=16000))
        self.assertEqual(frames(a + b), frames(a) + frames(b))

    def test_threads_do_not_share_an_encoder(self):
        pcm = [tone(200 + 100 * i, 1.0, rate=16000) for i in range(8)]
        expected = [tts.encode_mp3(p) for p in pcm]
        got = [None] * 8

        def work(i):
            for _ in range(5):
                got[i] = tts.encode_mp3(pcm[i])
        threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(got, expected)

    def test_without_the_library(self):
        with patch('tts._LAME', False):
            self.assertIsNone(tts.encode_mp3(np.zeros(100, dtype=np.float32)))


class ServerVoice(unittest.TestCase):
    """app.Engine: the in-process voice first, the command-line tools when it cannot speak."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model = Path(self.tmp.name) / 'ses.onnx'
        self.model.write_bytes(b'x')
        self.voice = FakeVoice()
        self.calls = []

    def engine(self, speech_=None, **kwargs):
        engine = app_module.Engine(tts_engine='piper', piper_model=str(self.model), **kwargs)
        patcher = patch('tts.piper_voice', return_value=speech_ or speech(self.voice))
        patcher.start()
        self.addCleanup(patcher.stop)
        return engine

    def run_tool(self, cmd, **kwargs):
        self.calls.append(cmd[0])
        if cmd[0] == 'piper':
            raise FileNotFoundError('piper')
        if cmd[0] == 'espeak-ng':
            Path(cmd[cmd.index('-w') + 1]).write_bytes(tts.wav_bytes(np.zeros(1000), RATE))
        elif cmd[0] == 'ffmpeg':
            with wave.open(str(cmd[cmd.index('-i') + 1])) as w:
                self.assertGreater(w.getnframes(), 0)
            Path(cmd[-1]).write_bytes(b'ffmpeg-mp3')

    @unittest.skipUnless(tts._lame(), 'libmp3lame yok')
    def test_no_process_is_started(self):
        engine = self.engine()
        with patch('app.subprocess.run', side_effect=AssertionError('no subprocess')):
            mp3 = engine.speak('Doz: 500 mg.', speech_rate=140)
        self.assertGreater(len(frames(mp3)), 10)
        text, cfg = self.voice.calls[0]
        self.assertEqual((text, cfg.length_scale), ('Doz: beş yüz miligram.', 1.18))

    def test_the_cache_knows_what_is_said_not_how_it_was_written(self):
        engine = self.engine()
        with patch('app.subprocess.run', side_effect=self.run_tool):
            first = engine.speak('Doz: 500 mg')
            self.assertEqual(engine.speak('Doz:  500mg'), first)
            self.assertEqual(len(self.voice.calls), 1)
            engine.speak('Doz: 500 mg', speech_rate=140)
            self.assertEqual(len(self.voice.calls), 2)      # another speed is another sound

    def test_ffmpeg_encodes_without_lame(self):
        with patch('tts._LAME', False), patch('app.subprocess.run', side_effect=self.run_tool):
            self.assertEqual(self.engine().speak('Merhaba.'), b'ffmpeg-mp3')
        self.assertEqual(self.calls, ['ffmpeg'])

    def test_pieces_spoken_in_one_folder_do_not_repeat_the_first(self):
        # the streamed reading's fallback path: the real ffmpeg keeps an existing file and exits with 0 without -y
        made = []

        def tool(cmd, **kwargs):
            if cmd[0] == 'ffmpeg':
                if '-y' in cmd or not Path(cmd[-1]).exists():
                    made.append(b'mp3-%d' % len(made))
                    Path(cmd[-1]).write_bytes(made[-1])
            else:
                self.run_tool(cmd, **kwargs)
        engine = app_module.Engine(tts_engine='espeak')
        with tempfile.TemporaryDirectory() as folder, patch('app.subprocess.run', side_effect=tool):
            got = [engine._synthesize_mp3(text, Path(folder)) for text in ('Birinci.', 'İkinci.', 'Üçüncü.')]
        self.assertEqual(got, [b'mp3-0', b'mp3-1', b'mp3-2'])

    def test_a_broken_voice_falls_back_to_the_tools(self):
        self.voice.error = RuntimeError('onnx')
        with patch('app.subprocess.run', side_effect=self.run_tool), self.assertLogs(level='ERROR'):
            self.assertEqual(self.engine().speak('Merhaba.'), b'ffmpeg-mp3')
        self.assertEqual(self.calls, ['piper', 'espeak-ng', 'ffmpeg'])

    def test_a_late_voice_goes_straight_to_espeak(self):
        self.voice.sleep = 0.2
        engine = self.engine(speech(self.voice, timeout=0.05))
        with patch('app.subprocess.run', side_effect=self.run_tool), self.assertLogs('rehber.app', 'ERROR'):
            self.assertEqual(engine.speak('Merhaba.'), b'ffmpeg-mp3')
        self.assertEqual(self.calls, ['espeak-ng', 'ffmpeg'])
        self.voice.sleep = 0.0                              # the robotic sound was not kept for the next time
        with patch('app.subprocess.run', side_effect=self.run_tool):
            self.assertNotEqual(engine.speak('Merhaba.'), b'')
        self.assertEqual(len(self.voice.calls), 2)

    def test_switch_and_other_engines_keep_the_old_path(self):
        with patch.dict(os.environ, {'REHBER_TTS_INPROCESS': '0'}):
            self.assertIsNone(self.engine()._piper_voice())
        self.assertIsNone(app_module.Engine(tts_engine='espeak', piper_model=str(self.model))._piper_voice())
        self.assertIsNone(app_module.Engine(tts_engine='piper', piper_model='/yok.onnx')._piper_voice())

    def test_too_long_text_is_still_text_too_long(self):
        with patch('app.subprocess.run', side_effect=AssertionError('no subprocess')):
            with self.assertRaisesRegex(ValueError, 'text_too_long'):
                self.engine().speak('a. ' * 130)

    def test_warm_up(self):
        engine = self.engine()
        with patch('app.subprocess.run', side_effect=self.run_tool):
            self.assertEqual(engine.warm_up_speech(('Bakıyorum.', 'Tamam, yapmadım.')), 2)
            before = len(self.voice.calls)
            engine.speak('Bakıyorum.')
        self.assertEqual(len(self.voice.calls), before)
        self.assertEqual(app_module.Engine(tts_engine='espeak').warm_up_speech(('Bakıyorum.',)), 0)

    def test_warm_up_thread(self):
        order = []
        application = types.SimpleNamespace(
            engine=types.SimpleNamespace(warm_up_speech=lambda phrases: order.append(len(phrases))),
            transcriber=types.SimpleNamespace(warm_up=lambda: order.append('stt')))
        app_module.warm_up(application).join(5)
        self.assertEqual(order, [len(app_module.WARM_PHRASES), 'stt'])
        with patch.dict(os.environ, {'REHBER_WARMUP': '0'}):
            self.assertIsNone(app_module.warm_up(application))
        application.engine.warm_up_speech = lambda phrases: 1 / 0
        with self.assertLogs('rehber.app', 'ERROR'):
            app_module.warm_up(application).join(5)
        self.assertEqual(order[-1], 'stt')       # one failing does not stop the other
        application.transcriber = object()       # an engine or recogniser without warm_up is fine
        with self.assertLogs('rehber.app', 'ERROR'):
            app_module.warm_up(application).join(5)

    def test_warm_phrases_are_the_sentences_the_server_really_says(self):
        source = ''.join((ROOT / 'services/ocr' / name).read_text(encoding='utf-8').split('WARM_PHRASES = (')[0]
                         for name in ('agent.py', 'app.py'))
        for phrase in app_module.WARM_PHRASES:
            self.assertIn(phrase, source)


class EvalScorer(unittest.TestCase):
    """scripts/tests/eval_tts_turkish.py: what Whisper writes differently for the same sound is not a speech error."""
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('eval_tts', ROOT / 'scripts/tests/eval_tts_turkish.py')
        cls.ev = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.ev)

    def ok(self, gold, critical, heard):
        words = self.ev.words
        return all(self.ev.contains(words(heard), words(c), words(gold)) for c in critical)

    def test_spellings_of_the_same_sound(self):
        phone = next(c for c in self.ev.CUMLELER if c[0].startswith('Telefon'))
        for heard in ('Telefon 0532-123-4567', 'Telefon 0-532-123-4567', 'Telefon 0532 123 4567', 'Telefon 0532.123.4567'):
            self.assertEqual(self.ev.words(heard), self.ev.words(phone[1]), heard)
            self.assertTrue(self.ok(phone[1], phone[2], heard))
        self.assertEqual(self.ev.words("4'de kadar sayın"), ['dörde', 'kadar', 'sayın'])
        self.assertEqual(self.ev.words('yarım tablet 2D1')[-2:], ['ikide', 'bir'])
        self.assertEqual(self.ev.words('eczane.com.tere'), self.ev.words('eczane.com.tr'))

    def test_a_wrong_amount_is_not_the_right_one_inside_a_longer_one(self):
        gold = 'bu elli lira'
        self.assertTrue(self.ok(gold, ['elli lira'], 'Bu 50 lira.'))
        self.assertFalse(self.ok(gold, ['elli lira'], 'Bu 150 lira.'))             # counted as heard until 20 Dec 2026
        self.assertFalse(self.ok('tarih mart iki bin yirmi', ['iki bin yirmi'], 'Tarih Mart 2028'))
        self.assertTrue(self.ok('yüz yirmi üç kırk beş', ['yüz yirmi üç'], '123 45'))      # beside it in the sentence too

    def test_both_sets_are_consistent(self):
        for rows in self.ev.CUMLE_SETLERI.values():
            for written, spoken, critical in rows:
                self.assertTrue(self.ok(spoken, critical, spoken), written)
                self.assertEqual(self.ev.words(tr_speech.normalize(written)), self.ev.words(spoken), written)


@unittest.skipUnless(VOICE_PYTHON.is_file() and VOICE_MODEL.is_file(), '.tools/agent-e2e ya da ses modeli yok')
class RealVoice(unittest.TestCase):
    """The real Piper in its own Python (this test's Python has no piper_tts)."""
    def test_worker_speaks_survives_a_bad_request_and_restarts_after_a_kill(self):
        worker = tts.PiperWorker(VOICE_PYTHON, VOICE_MODEL, timeout=60)
        self.addCleanup(worker.close)
        data = worker.wav('Saat yirmi üç elli.', 1.0)
        with wave.open(io.BytesIO(data)) as w:
            seconds = w.getnframes() / w.getframerate()
            self.assertEqual((w.getframerate(), w.getnchannels(), w.getsampwidth()), (22050, 1, 2))
        self.assertTrue(0.6 < seconds < 4.0, seconds)
        with self.assertRaises(tts.SpeechUnavailable):
            worker.wav('...', 1.0)                       # nothing to say
        self.assertGreater(len(worker.wav('Bir.', 1.4)), 1000)
        worker._process.kill()
        self.assertGreater(len(worker.wav('İki.', 1.0)), 1000)
        with self.assertRaises(tts.SpeechTimeout):
            worker.wav('Görüntü bulanık. ' * 20, 1.0, timeout=0.02)
        self.assertGreater(len(worker.wav('Üç.', 1.0)), 1000)


class NoTelemetry(unittest.TestCase):
    def test_onnx_runtime_is_told_not_to_report(self):
        # ONNX Runtime reads the switch once, when it loads: importing this module must be enough.
        env = {k: v for k, v in os.environ.items() if k != 'ORT_DISABLE_TELEMETRY'}
        code = f'import os, sys; sys.path.insert(0, {str(ROOT / "services/ocr")!r}); import tts; print(os.environ.get("ORT_DISABLE_TELEMETRY"))'
        out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '1', out.stderr)


if __name__ == '__main__':
    unittest.main()
