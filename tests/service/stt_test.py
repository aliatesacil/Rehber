"""Server speech recognition (services/ocr/stt.py): decoding options, device and thread settings, warm-up, the
hallucination filter. No model: faster-whisper is replaced by fakes. Measured on synthetic speech with
scripts/tests/eval_voice_commands.py; agent_test.SttTest covers the audio contract."""
import os
import subprocess
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import agent  # noqa: E402
import stt  # noqa: E402

PCM = b'\x00\x01' * 16000
NO_ENV = {name: '' for name in ('REHBER_WHISPER_DEVICE', 'REHBER_WHISPER_THREADS', 'REHBER_WHISPER_BEAM',
                                'REHBER_WHISPER_MODEL', 'REHBER_STT_ENGINE')}


def segment(text, logprob=-0.2, no_speech=0.1, ratio=1.0):
    return types.SimpleNamespace(text=text, avg_logprob=logprob, no_speech_prob=no_speech, compression_ratio=ratio)


class FakeModel:
    def __init__(self, *texts, fail=None, **loaded):
        self.texts, self.fail, self.loaded, self.calls = texts, fail, loaded, []

    def transcribe(self, audio, **kwargs):
        self.calls.append((audio, kwargs))
        if self.fail:
            raise self.fail
        return iter([segment(t) for t in self.texts]), None


def sdk(broken=(), on_disk=True):
    """A stand-in for the faster_whisper package; loading on a device in `broken` raises at the first decode. With
    on_disk=False the model is not in the cache until an open that may download."""
    made = []
    asked = []

    def whisper_model(name, **kwargs):
        local = kwargs.pop('local_files_only', False)
        asked.append('disk' if local else 'network')
        if local and not on_disk:
            raise FileNotFoundError('not in the cache')
        fail = RuntimeError('Library libcublas.so.12 is not found') if kwargs['device'] in broken else None
        made.append(FakeModel(' Saat kaç?', fail=fail, name=name, **kwargs))
        return made[-1]
    return types.SimpleNamespace(WhisperModel=whisper_model, asked=asked), made


def transcriber(model=None, **kwargs):
    factory = (lambda: model) if model is not None else None
    return stt.WhisperTranscriber(engine='whisper', model_factory=factory, to_array=lambda pcm: pcm, **kwargs)


class Settings(unittest.TestCase):
    def load(self, env, broken=()):
        fake, made = sdk(broken)
        with patch.dict('os.environ', {**NO_ENV, **env}), patch('stt._load_sdk', return_value=fake):
            t = transcriber()
            t.transcribe(PCM)
        return t, made

    def test_defaults_are_the_container_s(self):
        t, made = self.load({})
        self.assertEqual(made[0].loaded, {'name': 'small', 'device': 'cpu', 'compute_type': 'int8', 'cpu_threads': 2,
                                          'num_workers': 1})
        self.assertEqual((len(made), t.device, made[0].calls[-1][1]['beam_size']), (1, 'cpu', 5))

    def test_a_model_on_disk_is_opened_without_asking_the_network(self):
        for device, opened in (('cpu', ['cpu']), ('cuda', ['cuda'])):
            for on_disk, asked in ((True, ['disk']), (False, ['disk', 'network'])):
                fake, made = sdk(on_disk=on_disk)
                with patch.dict('os.environ', {**NO_ENV, 'REHBER_WHISPER_DEVICE': device}), \
                        patch('stt._load_sdk', return_value=fake):
                    transcriber().transcribe(PCM)
                self.assertEqual((fake.asked, [m.loaded['device'] for m in made]), (asked, opened), (device, on_disk))

    def test_environment(self):
        t, made = self.load({'REHBER_WHISPER_DEVICE': 'CUDA', 'REHBER_WHISPER_THREADS': '6', 'REHBER_WHISPER_BEAM': '2'})
        self.assertEqual((made[0].loaded['device'], made[0].loaded['compute_type']), ('cuda', 'int8_float16'))
        self.assertEqual((made[0].loaded['cpu_threads'], made[0].calls[-1][1]['beam_size']), (6, 2))
        self.assertEqual(t.device, 'cuda')

    def test_unusable_values_keep_the_defaults(self):
        for bad in ('x', '0', '-3', '9999', '2.5'):
            t, made = self.load({'REHBER_WHISPER_DEVICE': bad, 'REHBER_WHISPER_THREADS': bad,
                                 'REHBER_WHISPER_BEAM': bad})
            self.assertEqual((t.device, made[0].loaded['cpu_threads'], made[0].calls[-1][1]['beam_size']),
                             ('cpu', 2, 5), bad)

    def test_a_gpu_that_fails_at_the_first_decode_falls_back_to_the_cpu(self):
        for device in ('auto', 'cuda'):
            with self.assertLogs('rehber.stt', 'WARNING') as logs:
                t, made = self.load({'REHBER_WHISPER_DEVICE': device}, broken=('cuda',))
            self.assertEqual([m.loaded['device'] for m in made], ['cuda', 'cpu'])
            self.assertEqual((t.device, made[1].loaded['compute_type']), ('cpu', 'int8'))
            self.assertNotIn('Saat', ' '.join(logs.output))


class WarmUp(unittest.TestCase):
    def test_decodes_once_without_vad(self):
        model = FakeModel(' Oku.')
        self.assertIs(transcriber(model).warm_up(), True)
        vad = [kwargs['vad_filter'] for _, kwargs in model.calls]
        self.assertIn(False, vad)   # VAD drops a sound that is not speech: with it Whisper itself never runs
        for audio, kwargs in model.calls:
            self.assertGreater(max(audio[::2]), 0)
            self.assertLessEqual(len(audio), 32000)
            self.assertLessEqual(kwargs['max_new_tokens'], 16)

    def test_the_options_are_those_of_a_request(self):
        model = FakeModel(' Oku.')
        t = transcriber(model)
        t.warm_up()
        t.transcribe(PCM)
        warm, request = model.calls[-2][1], model.calls[-1][1]
        for name in ('beam_size', 'initial_prompt', 'language', 'temperature'):
            self.assertEqual(warm[name], request[name])

    def test_never_raises(self):
        with self.assertLogs('rehber.stt', 'WARNING'):
            self.assertIs(transcriber(FakeModel(fail=RuntimeError('x'))).warm_up(), False)

        def broken():
            raise OSError('download blocked')
        with self.assertLogs('rehber.stt', 'WARNING'):
            self.assertIs(stt.WhisperTranscriber(engine='whisper', model_factory=broken).warm_up(), False)
        self.assertIs(stt.WhisperTranscriber(engine='none').warm_up(), False)
        with patch('stt._load_sdk', return_value=None):
            self.assertIs(stt.WhisperTranscriber(engine='whisper').warm_up(), False)


class QuietSpeech(unittest.TestCase):
    """21-22 Dec 2026: the only one of ten proposed settings that passed (.tools/datasets/agent-eval/stt-decode33)."""
    def heard(self, pcm):
        model = FakeModel('Saat kaç?')
        stt.WhisperTranscriber(engine='whisper', model_factory=lambda: model).transcribe(pcm)
        return model.calls[0][0]

    def tone(self, peak, offset=0):
        wave = np.sin(2 * np.pi * 300 * np.arange(16000) / 16000)
        return (offset + peak * 32768 * wave).astype('<i2').tobytes()

    def test_it_is_raised_before_whisper(self):
        self.assertAlmostEqual(float(np.abs(self.heard(self.tone(0.05))).max()), stt.QUIET_PEAK, delta=0.002)

    def test_not_more_than_twenty_decibels(self):      # a silent room must not become a loud one
        self.assertAlmostEqual(float(np.abs(self.heard(self.tone(0.002))).max()), 0.002 * stt.MAX_GAIN, delta=0.001)

    def test_normal_speech_and_silence_stay_as_they_are(self):
        for pcm in (self.tone(0.5), bytes(32000)):
            np.testing.assert_allclose(self.heard(pcm), np.frombuffer(pcm, '<i2') / 32768, atol=1e-4)

    def test_a_microphone_offset_does_not_hide_quiet_speech(self):
        heard = self.heard(self.tone(0.02, offset=9000))
        self.assertAlmostEqual(float(heard.mean()), 0, delta=0.001)
        self.assertAlmostEqual(float(np.abs(heard).max()), 0.02 * stt.MAX_GAIN, delta=0.005)


class Hallucinations(unittest.TestCase):
    def test_subtitle_credits_are_not_heard(self):
        for text in ('Altyazı M.K.', 'Altyazı M.K', 'Türkçe altyazı', 'İzlediğiniz için teşekkürler.',
                     'İzlediğiniz için teşekkür ederim!', 'izlediğiniz için çok teşekkür ederiz',
                     'Abone olmayı unutmayın.', 'Bir sonraki videoda görüşmek üzere.', 'İyi seyirler.',
                     'Videoyu beğenmeyi unutmayın. Abone olmayı unutmayın.', '"Altyazı M.K."'):
            self.assertEqual(stt.clean_transcript(text), '', text)

    def test_only_the_credit_sentence_goes(self):
        self.assertEqual(stt.clean_transcript(' Saat kaç?  İzlediğiniz için teşekkürler.'), 'Saat kaç?')
        self.assertEqual(stt.clean_transcript('Altyazı M.K. Oku.'), 'Oku.')

    def test_what_people_say_stays(self):
        for text in ('Altyazıyı oku.', 'Altyazıda ne yazıyor?', 'ayse@example.com adresine e-posta yaz.',
                     'Teşekkürler.', 'Teşekkür ederim.', 'Kanalıma bir mesaj yaz.', 'Aboneliğimi iptal et.',
                     'İmdat!', 'Evet evet.'):
            self.assertEqual(stt.clean_transcript(text), text)

    def test_repeats_stay_for_the_agent_s_loop_rule(self):
        # collapsing them here would hide a prompt loop: agent.transcript_loop asks before such a command
        loop = 'Yaşlı profiline geç. Yaşlı profiline geç.'
        self.assertEqual(stt.clean_transcript(loop), loop)
        self.assertTrue(agent.transcript_loop(stt.clean_transcript(loop)))
        self.assertEqual(stt.clean_transcript('İmdat! İmdat! İmdat!'), 'İmdat! İmdat! İmdat!')


class NoTelemetry(unittest.TestCase):
    def test_onnx_runtime_is_told_not_to_report(self):
        # ONNX Runtime reads the switch once, when it loads: importing this module must be enough.
        env = {k: v for k, v in os.environ.items() if k != 'ORT_DISABLE_TELEMETRY'}
        code = f'import os, sys; sys.path.insert(0, {str(ROOT / "services/ocr")!r}); import stt; print(os.environ.get("ORT_DISABLE_TELEMETRY"))'
        out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '1', out.stderr)


if __name__ == '__main__':
    unittest.main()
