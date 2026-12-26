"""Yerel Türkçe konuşma tanıma (scripts/hardware/stt_turkish.py): ses okuma, yeniden örnekleme, uydurma süzgeci,
yerel sunucu. Model gerektirmez (faster-whisper yalnız TurkishSTT içinde yüklenir); modelli uçtan uca ölçüm
scripts/tests/eval_stt_turkish.py'de."""
import importlib.util
import io
import json
import os
import struct
import sys
import threading
import types
import unittest
import urllib.error
import urllib.request
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('stt_turkish', ROOT / 'scripts/hardware/stt_turkish.py')
stt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stt)


def wav16(x, sr, ch=1):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    return buf.getvalue()


def wav_float(x, sr, tag=3):
    """32-bit float WAV (format 3, or 0xFFFE extensible as some browsers write)."""
    data = np.asarray(x, dtype='<f4').tobytes()
    if tag == 3:
        fmt = struct.pack('<HHIIHH', 3, 1, sr, sr * 4, 4, 32)
    else:
        fmt = struct.pack('<HHIIHHHHI16s', 0xFFFE, 1, sr, sr * 4, 4, 32, 22, 32, 4, b'\x03' + b'\x00' * 15)
    body = b'WAVE' + b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(data)) + data
    return b'RIFF' + struct.pack('<I', len(body)) + body


def tone(hz, sr, seconds=0.5, amp=0.5):
    t = np.arange(int(sr * seconds)) / sr
    return (amp * np.sin(2 * np.pi * hz * t)).astype(np.float32)


def peak_hz(x, sr):
    spec_ = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    return np.fft.rfftfreq(len(x), 1 / sr)[int(np.argmax(spec_))]


class ReadWavTest(unittest.TestCase):
    def test_pcm16_mono_and_stereo(self):
        x = tone(440, 16000)
        y, sr = stt.read_wav(wav16(x, 16000))
        self.assertEqual(sr, 16000)
        self.assertLess(np.max(np.abs(y - x)), 1e-3)
        both = np.stack([x, -x], axis=1).reshape(-1)       # L = x, R = -x: the mean is silence
        y, _ = stt.read_wav(wav16(both, 48000, ch=2))
        self.assertEqual(len(y), len(x))
        self.assertLess(np.max(np.abs(y)), 1e-3)

    def test_float32_and_extensible(self):
        x = tone(300, 44100)
        for tag in (3, 0xFFFE):
            y, sr = stt.read_wav(wav_float(x, 44100, tag))
            self.assertEqual(sr, 44100)
            self.assertTrue(np.allclose(y, x), tag)

    def test_bad_input_is_a_value_error(self):
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as w:   # 8-bit PCM: not what the page or the tools write
            w.setnchannels(1)
            w.setsampwidth(1)
            w.setframerate(8000)
            w.writeframes(b'\x80' * 800)
        for bad in (b'', b'not a wav at all' * 4, b'RIFF' + b'\x00' * 60, buf.getvalue()):
            with self.assertRaises(ValueError):
                stt.read_wav(bad)


class ResampleTest(unittest.TestCase):
    def test_48k_to_16k_keeps_speech_and_drops_what_cannot_be_kept(self):
        y = stt.resample(tone(1000, 48000, 1.0), 48000)
        self.assertEqual(len(y), 16000)
        self.assertAlmostEqual(peak_hz(y, 16000), 1000, delta=2)
        hiss = stt.resample(tone(12000, 48000, 1.0), 48000)   # above 8 kHz: would fold back to 4 kHz
        self.assertLess(np.sqrt(np.mean(hiss[200:-200] ** 2)), 0.01)

    def test_44k1_and_no_op(self):
        y = stt.resample(tone(700, 44100, 1.0), 44100)
        self.assertEqual(len(y), 16000)
        self.assertAlmostEqual(peak_hz(y, 16000), 700, delta=2)
        x = tone(500, 16000)
        self.assertIs(stt.resample(x, 16000), x)

    def test_prepare_pads_raises_quiet_speech_and_cuts_long_audio(self):
        x = tone(400, 16000, 1.0, amp=0.05) + 0.05      # quiet, with a DC offset: x5 to QUIET_PEAK
        y = stt.prepare(x, 16000)
        pad = int(stt.PAD_S * 16000)
        self.assertEqual(len(y), 16000 + 2 * pad)
        self.assertTrue(np.all(y[:pad] == 0) and np.all(y[-pad:] == 0))
        body = y[pad:-pad]
        self.assertLess(abs(float(np.mean(body))), 1e-3)
        self.assertAlmostEqual(float(np.max(np.abs(body))), stt.QUIET_PEAK, delta=0.02)
        whisper = stt.prepare(tone(400, 16000, 1.0, amp=0.005), 16000)   # far away: at most +20 dB
        self.assertAlmostEqual(float(np.max(np.abs(whisper))), 0.05, delta=0.005)
        loud = stt.prepare(tone(400, 16000, 1.0, amp=0.8), 16000)
        self.assertAlmostEqual(float(np.max(np.abs(loud))), 0.8, delta=0.01)   # loud speech is left alone
        long_ = stt.prepare(np.zeros(16000 * 30, dtype=np.float32), 16000)
        self.assertEqual(len(long_), int(stt.MAX_AUDIO_S * 16000) + 2 * pad)
        self.assertEqual(len(stt.prepare(np.zeros(0, dtype=np.float32), 16000)), 2 * pad)


class JudgeTest(unittest.TestCase):
    def test_requests_pass(self):
        for text in ('Bunu oku.', 'Rehber, son kullanma tarihi ne?', 'Saat kaç?', 'Dur.'):
            self.assertEqual(stt.judge(text, -0.2, 0.01), (True, 'ok'), text)

    def test_silence_subtitles_and_the_prompt_are_refused(self):
        self.assertEqual(stt.judge('', None, None), (False, 'empty'))
        self.assertEqual(stt.judge(' ... ', None, None), (False, 'empty'))
        for text in ('Altyazı M.K.', 'İzlediğiniz için teşekkür ederim.', 'Abone olmayı unutmayın!',
                     'www.example.com', 'Bir sonraki videoda görüşmek üzere'):
            self.assertEqual(stt.judge(text, -0.3, 0.1), (False, 'hallucination'), text)
        for text in ('Altyazıyı oku.', 'Altyazıda ne yazıyor?', 'ayse@example.com adresine yaz.'):   # requests
            self.assertEqual(stt.judge(text, -0.3, 0.1), (True, 'ok'), text)
        self.assertEqual(stt.judge(stt.PROMPT, -0.1, 0.0), (False, 'prompt_echo'))
        self.assertEqual(stt.judge('Bu ne renk? Bu kaç liralık?', -0.1, 0.0), (True, 'ok'))   # two sentences: a person

    def test_low_confidence_noise(self):
        self.assertEqual(stt.judge('Hımm', -1.1, 0.8), (False, 'noise'))
        self.assertEqual(stt.judge('Hımm', -1.6, 0.1), (False, 'noise'))
        self.assertEqual(stt.judge('Bunu oku', -0.9, 0.7), (True, 'ok'))   # one weak sign alone is not noise


class RepeatTest(unittest.TestCase):
    def test_a_looping_sentence_is_said_once(self):
        self.assertEqual(stt.collapse_repeats('Bu ne? Bu ne? Bu ne? Bu ne?'), 'Bu ne?')
        self.assertEqual(stt.collapse_repeats('Bunu oku. bunu oku.'), 'Bunu oku.')
        self.assertEqual(stt.collapse_repeats('Bu ne renk? Bu ne?'), 'Bu ne renk? Bu ne?')
        self.assertEqual(stt.collapse_repeats(''), '')


class CudaLibsTest(unittest.TestCase):
    def test_a_large_model_needs_more_free_gpu_memory(self):
        self.assertEqual(stt.min_free_vram_mb('small'), stt.MIN_FREE_VRAM_MB)
        for name in ('large-v3', 'Large-V3', '/models/faster-whisper-large-v3'):
            self.assertEqual(stt.min_free_vram_mb(name), stt.LARGE_FREE_VRAM_MB)
        self.assertGreater(stt.LARGE_FREE_VRAM_MB, 2200)   # 18 Dec 2026: free next to Gemma e4b on the 8 GB card

    def test_env_override_keeps_only_existing_dirs(self):
        old = os.environ.get('REHBER_CUDA_LIBS')
        os.environ['REHBER_CUDA_LIBS'] = os.pathsep.join([str(ROOT), '/yok/boyle/bir/dizin'])
        try:
            self.assertEqual(stt.cuda_lib_dirs(), [str(ROOT)])
        finally:
            if old is None:
                del os.environ['REHBER_CUDA_LIBS']
            else:
                os.environ['REHBER_CUDA_LIBS'] = old


class WarmUpTest(unittest.TestCase):
    """TurkishSTT with a stand-in for faster_whisper: what runs before the first request."""

    def load(self, broken=()):
        made = []

        class WhisperModel:
            def __init__(self, name, device, **kwargs):
                self.device, self.calls = device, []
                made.append(self)

            def transcribe(self, x, **kwargs):
                self.calls.append((np.array(x), kwargs))
                if self.device in broken and not kwargs['vad_filter']:
                    raise RuntimeError('CUDA failed with error out of memory')
                return iter([]), types.SimpleNamespace(duration_after_vad=0.0)
        with patch.dict(sys.modules, {'faster_whisper': types.SimpleNamespace(WhisperModel=WhisperModel)}):
            recogniser = stt.TurkishSTT('small', device='cuda', log=lambda *a: None)
        return recogniser, made

    def test_whisper_itself_runs_before_the_first_request(self):
        recogniser, made = self.load()
        self.assertEqual((recogniser.device, len(made)), ('cuda', 1))
        decoded = [(x, kw) for x, kw in made[0].calls if not kw['vad_filter']]   # with VAD, silence never reaches it
        self.assertEqual(len(decoded), 1)
        x, kw = decoded[0]
        self.assertTrue(0 < float(np.max(np.abs(x))) < 0.01 and len(x) <= stt.RATE)
        self.assertEqual((kw['beam_size'], kw['initial_prompt']), (recogniser.beam_size, stt.PROMPT))

    def test_a_model_that_does_not_fit_the_gpu_fails_at_start_not_at_the_first_request(self):
        recogniser, made = self.load(broken=('cuda',))
        self.assertEqual([m.device for m in made], ['cuda', 'cpu'])
        self.assertEqual((recogniser.device, recogniser.compute_type), ('cpu', 'int8'))
        self.assertIn('out of memory', ' '.join(recogniser.notes))


class FakeModel:
    model_name, device, compute_type, notes = 'small', 'cpu', 'int8', []

    def __init__(self):
        self.calls = []

    def __call__(self, wav):
        x, sr = stt.read_wav(wav)   # the real wrapper's first step: a bad body is a ValueError -> 400
        self.calls.append((len(x), sr))
        return {'ok': True, 'text': 'Bu ne renk?', 'reason': 'ok', 'ms': 1.0}


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.model = FakeModel()
        self.srv = stt.make_server(0, self.model)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.base = f'http://127.0.0.1:{self.srv.server_address[1]}'

    def call(self, path, data=None, headers=None):
        req = urllib.request.Request(self.base + path, data=data, headers=headers or {},
                                     method='POST' if data is not None else 'GET')
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read()
            return e.code, (json.loads(body) if body.startswith(b'{') else {})

    def test_health_and_transcription(self):
        code, h = self.call('/health')
        self.assertEqual((code, h['ok'], h['model'], h['device']), (200, True, 'small', 'cpu'))
        code, r = self.call('/stt', wav16(tone(300, 48000), 48000), {'Content-Type': 'audio/wav'})
        self.assertEqual((code, r['text']), (200, 'Bu ne renk?'))
        self.assertEqual(self.model.calls, [(24000, 48000)])

    def test_refuses_browsers_bad_and_empty_bodies(self):
        wav = wav16(tone(300, 16000), 16000)
        self.assertEqual(self.call('/stt', wav, {'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.call('/stt', b'hello', {'Content-Type': 'audio/wav'})[0], 400)
        self.assertEqual(self.call('/stt', b'')[0], 400)
        self.assertEqual(self.call('/other', wav)[0], 404)
        self.assertEqual(self.model.calls, [])


class WakeEarTest(unittest.TestCase):
    """"Rehber" sesten duyuldu ama yazıya başka geçti: WakeEar yazıyı onarır (algılayıcı sahte)."""

    def ear(self, wake=True, at_s=0.9):
        det = types.SimpleNamespace(calls=0)

        def detect(x, sr=16000):
            det.calls += 1
            return {'wake': wake, 'score': 0.99 if wake else 0.1, 'at_s': at_s}
        det.detect = detect
        return stt.WakeEar(det), det

    def test_a_miswritten_wake_word_is_put_right(self):
        ear, _ = self.ear()
        x = np.zeros(16000, np.float32)
        for heard, want in (('Tekrar, bunu oku.', 'Rehber, bunu oku.'), ('Geçmiş önümde ne var?', 'Rehber, önümde ne var?'),
                            ('Beyler saat kaç?', 'Rehber, saat kaç?'), ('Velaj dozu ne?', 'Rehber, dozu ne?')):
            self.assertEqual(ear(heard, x), want)

    def test_somebody_elses_sentence_stays_as_it_is(self):
        ear, _ = self.ear()
        x = np.zeros(16000, np.float32)
        for heard in ('Rehine\'yi bıraktılar.', 'Akşam yemeğine ne yapalım?', 'Seher geldi mi?', 'Tekrar.', ''):
            self.assertEqual(ear(heard, x), heard)

    def test_the_sound_must_say_it_and_at_the_start(self):
        x = np.zeros(16000, np.float32)
        self.assertEqual(self.ear(wake=False)[0]('Tekrar, bunu oku.', x), 'Tekrar, bunu oku.')
        self.assertEqual(self.ear(at_s=4.0)[0]('Tekrar, bunu oku.', x), 'Tekrar, bunu oku.')

    def test_nothing_is_asked_when_the_word_was_written(self):
        ear, det = self.ear()
        self.assertEqual(ear('Rehber, bunu oku.', np.zeros(16000, np.float32)), 'Rehber, bunu oku.')
        self.assertEqual(det.calls, 0)

    def test_a_broken_detector_changes_nothing(self):
        ear = stt.WakeEar(types.SimpleNamespace(detect=lambda x, sr=16000: 1 / 0))
        self.assertEqual(ear('Tekrar, bunu oku.', np.zeros(16000, np.float32)), 'Tekrar, bunu oku.')

    # 24 Dec 2026: 7 of the 17 missed wakes had a certain detector (1.00) and an unreadable rest ("Tekrar ki.")
    def sure_ear(self, score=0.999, at_s=1.0, again=None):
        det = types.SimpleNamespace(sure=0.99, detect=lambda x, sr=16000: {'wake': True, 'score': score, 'at_s': at_s})
        return stt.WakeEar(det, again=again)

    def test_when_the_sound_is_certain_the_rest_is_written_again_without_the_name(self):
        cut = []

        def again(x):
            cut.append(len(x))
            return 'Dur.'
        x = np.zeros(2 * 16000, np.float32)
        self.assertEqual(self.sure_ear(again=again)('Tekrar ki.', x), 'Rehber, Dur.')
        self.assertTrue(16000 <= cut[0] < 2 * 16000, cut)        # the sound after the word, not all of it

    def test_certain_but_not_understood_still_wakes_and_listens(self):
        x = np.zeros(2 * 16000, np.float32)
        for heard in ('Hey bari.', 'Kevap, onun ne ne var?', ''):
            self.assertEqual(self.sure_ear(again=lambda x: 'O nene vardı.')(heard, x), 'Rehber.', heard)
        self.assertEqual(self.sure_ear()('Hey bari.', x), 'Rehber.')

    def test_a_question_written_the_same_way_twice_is_asked(self):
        # 24 Dec 2026: 27 of 73 wrong jobs only woke, though both writings had the question ("Ve dar gününde kaç kere alacağım?")
        x = np.zeros(3 * 16000, np.float32)
        ask = self.sure_ear(again=lambda x: 'Günde kaç kere alacağım?')
        self.assertEqual(ask('Ve dar gününde kaç kere alacağım?', x), 'Rehber, Günde kaç kere alacağım?')
        self.assertEqual(ask('Bir şey anlatıyordu.', x), 'Rehber.')             # the two writings differ: not understood
        told = self.sure_ear(again=lambda x: 'Öğretmeni aradı dün.')
        self.assertEqual(told('Rektörlük öğretmeni aradı dün.', x), 'Rehber.')  # no question: "Evet?", nothing is answered

    def test_a_request_heard_after_the_name_beats_the_first_writing(self):
        x = np.zeros(3 * 16000, np.float32)
        ear = self.sure_ear(again=lambda x: 'Önümde kim var?')
        self.assertEqual(ear('Karekodu oku.', x), 'Rehber, Önümde kim var?')
        self.assertEqual(self.sure_ear(again=lambda x: 'Ömer.')('Tekrar, bunu oku.', x), 'Rehber, bunu oku.')

    def test_the_name_after_other_talk(self):
        # a television or somebody else was already talking: the page cuts no sentence there, so the name is in the middle
        x = np.zeros(8 * 16000, np.float32)
        cut = []

        def again(rest):
            cut.append(len(rest))
            return 'Saat kaç?'
        ear = self.sure_ear(at_s=6.0, again=again)
        self.assertEqual(ear('Haberler başladı, akşama yağmur var. Geber saat kaç?', x), 'Rehber, Saat kaç?')
        self.assertTrue(2 * 16000 <= cut[0] < 3 * 16000, cut)
        self.assertEqual(self.sure_ear(at_s=7.9, again=lambda r: '')('Akşama yağmur var. Rehber.', x), 'Rehber.')
        ear = self.sure_ear(at_s=6.0, again=lambda r: 'Bulduk dün.')       # talk about a guide: nothing is asked
        for heard in ('Müzeye gittik, orada bir rehber bulduk dün.', 'Akşama yağmur varmış, geber bulduk dün.'):
            self.assertEqual(ear(heard, x), heard)
        ear = self.sure_ear(at_s=6.0, again=again)
        heard = 'Okulda bugün rehberlik dersi vardı. Saat kaç?'
        self.assertEqual(ear(heard, x), heard)
        self.assertEqual(self.sure_ear(score=0.98, at_s=6.0, again=again)('Akşama yağmur var. Geber saat kaç?', x),
                         'Akşama yağmur var. Geber saat kaç?')              # not certain
        self.assertEqual(self.sure_ear(at_s=1.6, again=lambda r: 'Bulduk.')('Biz de rehber bulduk.', x), 'Biz de rehber bulduk.')

    def test_the_name_written_at_the_start_of_a_later_sentence(self):
        # two witnesses, the text and the sound: neither has to be certain
        x = np.zeros(8 * 16000, np.float32)
        ear = self.sure_ear(score=0.7, at_s=6.0)
        self.assertEqual(ear('Yeni komşuyu gördün mü? Rehber, dur.', x), 'Rehber, dur.')
        self.assertEqual(ear('Akşama yağmur var. Hey, Rehber.', x), 'Hey, Rehber.')
        for heard in ('Yeni komşuyu gördün mü? Rehber köpeği varmış.', 'Müzeye gittik, bir rehber bulduk. Çok güzeldi.'):
            self.assertEqual(ear(heard, x), heard)
        quiet, _ = self.ear(wake=False)
        self.assertEqual(quiet('Yeni komşuyu gördün mü? Rehber, dur.', x), 'Yeni komşuyu gördün mü? Rehber, dur.')

    def test_the_name_is_not_said_twice(self):
        x = np.zeros(8 * 16000, np.float32)
        ear = self.sure_ear(at_s=6.0, again=lambda r: 'Rehber, bunu bana oku.')
        self.assertEqual(ear('Bak kar yağıyor geber bunu bana oku.', x), 'Rehber, bunu bana oku.')

    def test_a_small_word_written_before_the_name(self):
        x = np.zeros(3 * 16000, np.float32)
        ear = self.sure_ear(at_s=1.2, again=lambda r: 'Bugün günlerden ne?')
        self.assertEqual(ear('Ve Rehber bugün günlerden gel.', x), 'Rehber, Bugün günlerden ne?')
        self.assertEqual(self.sure_ear(at_s=1.2, again=lambda r: 'Elindekiler.')('İyi Rehber elindekinler et.', x), 'Rehber.')

    def test_a_written_name_always_wakes(self):
        # the network has never heard a person: it may add calls to what Whisper writes, never take one away
        det = types.SimpleNamespace(sure=0.99, detect=lambda x, sr=16000: {'wake': False, 'score': 0.0, 'at_s': 1.0})
        self.assertEqual(stt.WakeEar(det)('Rehber, saat kaç?', np.zeros(2 * 16000, np.float32)), 'Rehber, saat kaç?')

    def test_a_persons_recordings_are_counted_and_nothing_else_is_kept(self):
        """wake_exam.py --human: totals only; no text, no scores on the disk (the KVKK document, section 9)."""
        import csv
        import tempfile
        import wave
        sys.path.insert(0, str(ROOT / 'scripts/tests'))
        import wake_exam
        said = [('rehber', 'Rehber, dur.', 0.5), ('rehber', 'Hey Rehber.', 0.4), ('rehbersiz', 'Berber bugün açık mı?', 0.3), ('Oku', 'Oku.', 0.2)]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'G-01').mkdir()
            with open(Path(d) / 'manifest.csv', 'w', encoding='utf-8', newline='') as f:
                w = csv.writer(f)
                w.writerow(['file', 'label', 'text', 'speaker', 'variant'])
                for k, (label, text, amp) in enumerate(said):
                    w.writerow([f'G-01/{k}.wav', label, text, 'G-01', 1])
                    with wave.open(f'{d}/G-01/{k}.wav', 'wb') as o:
                        o.setparams((1, 2, 16000, 0, 'NONE', ''))
                        o.writeframes((np.sin(np.arange(16000 * (k + 1)) / 5) * amp * 32767).astype('<i2').tobytes())
            before = sorted(p.name for p in Path(d).rglob('*'))
            texts = iter(['Rehber, dur.', 'Hey bari.', 'Berber bugün açık mı?'])
            got = wake_exam.human(d, lambda x: next(texts), lambda text, x: 'Rehber.' if text == 'Hey bari.' else text)
            self.assertEqual(got, {'speakers': 1, 'called': 2, 'other': 1, 'whisper': [1, 1, 0], 'ear': [2, 2, 0]})
            self.assertEqual(sorted(p.name for p in Path(d).rglob('*')), before)

    def test_only_fairly_sure_is_not_enough_for_an_unknown_rest(self):
        x = np.zeros(2 * 16000, np.float32)
        self.assertEqual(self.sure_ear(score=0.97)('Hey bari.', x), 'Hey bari.')

    def test_a_longer_word_that_starts_the_same_is_left_to_the_text(self):
        x = np.zeros(2 * 16000, np.float32)
        for heard in ('Rehberlik öğretmeni geldi.', 'Rehberi aç.'):
            self.assertEqual(self.sure_ear()(heard, x), heard)

    def test_a_certain_wake_reaches_the_caller_even_when_whisper_heard_nothing(self):
        s = stt.TurkishSTT.__new__(stt.TurkishSTT)
        s.ear = self.sure_ear()
        s.transcribe = lambda x: {'ok': False, 'text': '', 'raw': '', 'reason': 'empty'}
        got = s(wav16(np.zeros(16000, np.float32), 16000))
        self.assertEqual((got['ok'], got['text'], got['reason']), (True, 'Rehber.', 'ok'))
        s.ear = self.ear(wake=False)[0]
        self.assertFalse(s(wav16(np.zeros(16000, np.float32), 16000))['ok'])



if __name__ == '__main__':
    unittest.main()
