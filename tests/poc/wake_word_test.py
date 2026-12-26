"""Yerel "Rehber" uyandırma sözcüğü dedektörü (scripts/hardware/wake_word.py).

Çoğu test yalnız numpy ister: doğrulayıcı (verifier) hesabı, kaydet/yükle, pencereler, eşik + susma süresi, akışlı
yol ile toplu yolun aynı sayıları vermesi (sahte, numpy'lık bir ön uçla). Gerçek openWakeWord öznitelik modelleri
(.tools/wake-models/) ve onnxruntime yoksa onlara bağlı testler atlanır. Eğitim ve ölçüm
scripts/tests/eval_wake_word.py'de."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('wake_word', ROOT / 'scripts/hardware/wake_word.py')
ww = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ww)

D = ww.N_CONTEXT * ww.EMB_DIM


def have_runtime():
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return all((ww.MODELS_DIR / f).is_file() for f in (ww.MEL_FILE, ww.EMB_FILE))


def random_verifier(kind='mlp', seed=0, hidden=8, threshold=0.5):
    rng = np.random.default_rng(seed)
    mean, scale = rng.standard_normal(D) * 0.1, rng.uniform(0.5, 2.0, D)
    if kind == 'mlp':
        return ww.Verifier('mlp', mean, scale, rng.standard_normal((D, hidden)) * 0.05, rng.standard_normal(hidden),
                           rng.standard_normal(hidden), rng.standard_normal(1), threshold=threshold)
    return ww.Verifier('logreg', mean, scale, rng.standard_normal(D) * 0.05, rng.standard_normal(1),
                       threshold=threshold)


class FakeFront(ww.FrontEnd):
    """numpy-only stand-in with the same framing as openWakeWord: mel frame j sees samples [160 j, 160 j + 512);
    an embedding sees 76 frames, one every 8. Lets the streaming logic be tested without onnxruntime."""

    def __init__(self):   # no ONNX sessions
        self._lead_cache = {}
        self._proj = np.random.default_rng(5).standard_normal((ww.MEL_WIN, 32)).astype(np.float32) / 20

    def melspec(self, x):
        x = np.asarray(x, np.float32)
        n = (len(x) - ww.MEL_WIN) // ww.MEL_HOP + 1
        if n <= 0:
            return np.zeros((0, 32), np.float32)
        idx = np.arange(n)[:, None] * ww.MEL_HOP + np.arange(ww.MEL_WIN)[None, :]
        return np.log1p(np.abs(x[idx] @ self._proj) * 100).astype(np.float32)

    def embed(self, mel, batch=256):
        n = (len(mel) - ww.EMB_FRAMES) // ww.EMB_STEP + 1
        if n <= 0:
            return np.zeros((0, ww.EMB_DIM), np.float32)
        idx = np.arange(n)[:, None] * ww.EMB_STEP + np.arange(ww.EMB_FRAMES)[None, :]
        w = mel[idx]
        return np.concatenate([w.mean(1), w.std(1), w[:, -1]], axis=1).astype(np.float32)


class ConstantsTest(unittest.TestCase):
    def test_framing(self):
        self.assertEqual(ww.HOP, 1280)          # 80 ms per score
        self.assertEqual(ww.WIN, 12512)         # 76 mel frames of 512 samples, 160 apart
        # the first scored frame (embedding 16) has heard the first 62 ms of the clip; then every 80 ms
        k0 = (int(ww.LEAD_S * ww.RATE) - ww.WIN) // ww.HOP + 1
        self.assertEqual(k0, 16)
        self.assertAlmostEqual(float(ww.frame_end_s(k0)), 0.062, places=3)
        self.assertAlmostEqual(float(ww.frame_end_s(k0 + 1) - ww.frame_end_s(k0)), 0.08, places=6)

    def test_quiet_is_deterministic_and_low(self):
        a, b = ww.quiet(16000), ww.quiet(16000)
        self.assertTrue(np.array_equal(a, b))
        self.assertAlmostEqual(float(np.sqrt(np.mean(a ** 2))), ww.QUIET_RMS, delta=1e-4)

    def test_to_float(self):
        i16 = np.array([0, 16384, -32768], dtype=np.int16)
        self.assertTrue(np.allclose(ww.to_float(i16), [0, 0.5, -1.0]))
        f = np.array([0.25, -0.5], dtype=np.float64)
        self.assertEqual(ww.to_float(f).dtype, np.float32)
        self.assertTrue(np.allclose(ww.to_float(f), f))

    def test_resample_keeps_tone(self):
        t = np.arange(48000) / 48000
        y = ww.resample(np.sin(2 * np.pi * 440 * t).astype(np.float32), 48000)
        self.assertEqual(len(y), 16000)
        spec_ = np.abs(np.fft.rfft(y * np.hanning(len(y))))
        self.assertAlmostEqual(float(np.fft.rfftfreq(len(y), 1 / 16000)[np.argmax(spec_)]), 440, delta=2)
        hi = np.sin(2 * np.pi * 12000 * t).astype(np.float32)   # above 8 kHz: must not alias into the band
        self.assertLess(float(np.std(ww.resample(hi, 48000)[200:-200])), 0.05)


class VerifierTest(unittest.TestCase):
    def test_logits_match_by_hand(self):
        rng = np.random.default_rng(1)
        X = rng.standard_normal((5, D)).astype(np.float32)
        v = random_verifier('mlp')
        Xn = (X - v.mean) / v.scale
        want = np.maximum(Xn @ v.w1 + v.b1, 0) @ v.w2 + v.b2[0]
        self.assertTrue(np.allclose(v.logits(X), want, atol=1e-4))
        p = v(X)
        self.assertTrue(np.all((p > 0) & (p < 1)))
        lr = random_verifier('logreg')
        self.assertTrue(np.allclose(lr.logits(X), ((X - lr.mean) / lr.scale) @ lr.w1 + lr.b1[0], atol=1e-4))

    def test_save_load_roundtrip(self):
        X = np.random.default_rng(2).standard_normal((4, D)).astype(np.float32)
        for kind, gate in (('mlp', 0.2), ('logreg', None)):
            v = random_verifier(kind, threshold=0.73)
            v.gate_threshold, v.meta = gate, {'seed': 1, 'not': 'ascii ğüşıöç'}
            with tempfile.TemporaryDirectory() as td:
                path = Path(td) / 'v.npz'
                v.save(path)
                w = ww.Verifier.load(path)
            self.assertEqual(w.kind, kind)
            self.assertAlmostEqual(w.threshold, 0.73)
            self.assertEqual(w.gate_threshold, gate)
            self.assertEqual(w.meta['not'], 'ascii ğüşıöç')
            self.assertTrue(np.allclose(v(X), w(X)))

    def test_rejects_bad_shapes_and_kinds(self):
        with self.assertRaises(ValueError):
            ww.Verifier('svm', np.zeros(D), np.ones(D), np.zeros(D), np.zeros(1))
        with self.assertRaises(ValueError):
            ww.Verifier('logreg', np.zeros(10), np.ones(10), np.zeros(10), np.zeros(1))


class WindowsAndTriggersTest(unittest.TestCase):
    def test_windows_order(self):
        E = np.arange(20 * ww.EMB_DIM, dtype=np.float32).reshape(20, ww.EMB_DIM)
        W = ww.windows(E)
        self.assertEqual(W.shape, (20 - ww.N_CONTEXT + 1, D))
        self.assertTrue(np.array_equal(W[0], E[:ww.N_CONTEXT].reshape(-1)))     # oldest first
        self.assertTrue(np.array_equal(W[-1], E[-ww.N_CONTEXT:].reshape(-1)))
        self.assertEqual(ww.windows(E[:5]).shape, (0, D))

    def test_threshold_and_refractory(self):
        t = np.arange(10) * 0.08
        s = np.array([0.1, 0.9, 0.95, 0.2, 0.8, 0.1, 0.1, 0.1, 0.1, 0.1])
        self.assertEqual(ww.triggers(t, s, 0.5, refractory_s=1.5), [0.08])     # one burst, one wake
        self.assertEqual(len(ww.triggers(t, s, 0.5, refractory_s=0.2)), 2)     # 0.08 and 0.32
        self.assertEqual(ww.triggers(t, s, 0.99), [])


class StreamingTest(unittest.TestCase):
    def setUp(self):
        self.det = ww.WakeWordDetector(verifier=random_verifier('mlp', seed=3), front=FakeFront(),
                                       threshold=0.5, refractory_s=1.0)

    def test_streaming_equals_batch(self):
        rng = np.random.default_rng(4)
        x = (rng.standard_normal(16000 * 3) * 0.1).astype(np.float32)
        x[16000:20000] *= 8                                     # something louder in the middle
        times, S = self.det.score_clip(x, tail_s=0.0)
        self.det.reset()
        ev, i = [], 0
        for n in rng.integers(1, 2500, size=1000):              # ragged chunks, as a microphone delivers them
            ev += self.det.process(x[i:i + n])
            i += n
            if i >= len(x):
                break
        self.assertEqual(len(ev), len(S))
        self.assertTrue(np.allclose([e['score'] for e in ev], S, atol=1e-5))
        self.assertTrue(np.allclose([e['t'] for e in ev], times, atol=1e-3))
        fired = [e['t'] for e in ev if e['fired']]
        self.assertTrue(all(b - a >= 1.0 - 1e-9 for a, b in zip(fired, fired[1:])))
        self.assertEqual(fired, ww.triggers([e['t'] for e in ev], [e['score'] for e in ev], 0.5, 1.0))

    def test_int16_and_reset(self):
        x = (np.random.default_rng(6).standard_normal(8000) * 3000).astype(np.int16)
        a = [e['score'] for e in self.det.process(x)]
        self.det.reset()
        b = [e['score'] for e in self.det.process(x.astype(np.float32) / 32768.0)]
        self.assertGreater(len(a), 0)
        self.assertEqual(len(a), len(b))
        self.assertTrue(np.allclose(a, b, atol=1e-6))

    def test_detect_reports_max(self):
        x = (np.random.default_rng(7).standard_normal(24000) * 0.1).astype(np.float32)
        times, S = self.det.score_clip(x)
        d = self.det.detect(x)
        self.assertAlmostEqual(d['score'], float(S.max()), places=4)
        self.assertEqual(d['wake'], bool(S.max() >= 0.5))
        self.assertAlmostEqual(d['at_s'], float(times[int(np.argmax(S))]), places=3)
        self.assertFalse(self.det.detect(x, threshold=1.01)['wake'])
        self.assertIn('score', self.det.detect(np.zeros(0, np.float32)))   # empty sentence: no crash

    def test_other_sample_rates(self):
        x = (np.random.default_rng(8).standard_normal(48000) * 0.1).astype(np.float32)
        a = self.det.detect(x, sr=48000)
        b = self.det.detect(ww.resample(x, 48000), sr=16000)
        self.assertAlmostEqual(a['score'], b['score'], places=5)


@unittest.skipUnless(have_runtime(), 'onnxruntime ya da .tools/wake-models/ öznitelik modelleri yok')
class RealFrontEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.front = ww.FrontEnd(threads=1)

    def test_model_files_are_the_measured_ones(self):
        ww.FrontEnd(threads=1, check_sha=True)   # raises on another release

    def test_window_mel_equals_clip_mel(self):
        x = (np.random.default_rng(9).standard_normal(16000 * 2) * 0.1).astype(np.float32)
        M = self.front.melspec(x)
        self.assertEqual(M.shape[1], 32)
        a = 1280 * 5
        self.assertTrue(np.allclose(self.front.melspec(x[a:a + ww.WIN]), M[a // 160:a // 160 + 76], atol=1e-4))
        E = self.front.embed(M)
        self.assertEqual(E.shape, ((len(M) - 76) // 8 + 1, 96))

    def test_streaming_equals_batch_on_real_models(self):
        det = ww.WakeWordDetector(verifier=random_verifier('logreg', seed=10), front=self.front)
        x = (np.random.default_rng(11).standard_normal(16000) * 0.05).astype(np.float32)
        _, S = det.score_clip(x, tail_s=0.0)
        det.reset()
        ev = []
        for i in range(0, len(x), 320):
            ev += det.process(x[i:i + 320])
        self.assertTrue(np.allclose([e['score'] for e in ev], S, atol=1e-4))


@unittest.skipUnless(have_runtime() and (ww.MODELS_DIR / ww.VERIFIER_FILE).is_file(), 'eğitilmiş doğrulayıcı yok')
class TrainedVerifierTest(unittest.TestCase):
    def test_loads_with_thresholds(self):
        v = ww.Verifier.load(ww.MODELS_DIR / ww.VERIFIER_FILE)
        self.assertIn(v.kind, ('mlp', 'logreg'))
        self.assertTrue(0.0 < v.threshold < 1.0)
        self.assertTrue(v.gate_threshold is None or v.gate_threshold <= v.threshold)
        self.assertEqual(v.meta.get('feature_sha256'), ww.FEATURE_SHA256)
        self.assertTrue(ww.available())

    @unittest.skipUnless((ROOT / '.tools/datasets/stt-eval/piper-dfki/20.wav').is_file(), 'stt-eval yok')
    def test_rehber_scores_above_other_speech(self):
        import wave

        def load(name):
            with wave.open(str(ROOT / '.tools/datasets/stt-eval/piper-dfki' / name), 'rb') as w:
                x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
                return x, w.getframerate()
        det = ww.WakeWordDetector()
        wake = det.detect(*load('20.wav'))     # "Rehber, bunu oku."
        other = det.detect(*load('27.wav'))    # "Akşam yemeğine ne yapalım?"
        self.assertGreater(wake['score'], other['score'])
        self.assertFalse(other['wake'])
        self.assertLess(wake['ms'], 2000)


def tiny_net(seed=3):
    """Random weights in the shape wake_net.py saves (batch normalisation already folded in): strides 2, 2, 1, 2 = 8 frames."""
    rng = np.random.default_rng(seed)
    z = {'mean': rng.normal(-6, 1, 40), 'inv_std': rng.uniform(0.3, 0.6, 40), 'strides': np.array([2, 1, 2]), 'pool': np.array(2),
         'stem_w': rng.normal(0, .3, (4, 1, 3, 3)), 'stem_b': rng.normal(0, .1, 4), 'fc_w': rng.normal(0, .5, (1, 7)), 'fc_b': np.array([0.2])}
    c = 4
    for i, out in enumerate((6, 8, 7)):
        z[f'dw{i}_w'], z[f'dw{i}_b'] = rng.normal(0, .4, (c, 1, 3, 3)), rng.normal(0, .1, c)
        z[f'pw{i}_w'], z[f'pw{i}_b'] = rng.normal(0, .4, (out, c, 1, 1)), rng.normal(0, .1, out)
        c = out
    return {k: np.asarray(v, np.float32) if v.dtype.kind == 'f' else v for k, v in z.items()}


def slow_forward(z, mel):
    """The network written out, one number at a time: 3x3, no padding in time, one in frequency, ReLU."""
    def conv(x, w, b, s):
        t, f = (x.shape[1] - 3) // s + 1, (x.shape[2] - 1) // s + 1
        xp = np.pad(x, ((0, 0), (0, 0), (1, 1)))
        out = np.zeros((len(w), t, f))
        for c in range(len(w)):
            src = xp[0] if len(x) == 1 else xp[c]
            for i in range(t):
                for j in range(f):
                    out[c, i, j] = np.sum(src[i * s:i * s + 3, j * s:j * s + 3] * w[c, 0]) + b[c]
        return np.maximum(out, 0)
    x = conv(((mel - z['mean']) * z['inv_std'])[None], z['stem_w'], z['stem_b'], 2)
    for i, s in enumerate(z['strides']):
        x = conv(x, z[f'dw{i}_w'], z[f'dw{i}_b'], int(s))
        x = np.maximum(np.tensordot(z[f'pw{i}_w'][:, :, 0, 0], x, 1) + z[f'pw{i}_b'][:, None, None], 0)
    col = x.mean(2)
    pool = int(z['pool'])
    return [float(z['fc_w'][0] @ col[:, i:i + pool].mean(1) + z['fc_b'][0]) for i in range(col.shape[1] - pool + 1)]


class WakeNetTest(unittest.TestCase):
    """The small streaming network the watch and the bridge share (scripts/tests/wake_net.py)."""

    def test_receptive_field(self):
        n = ww.WakeNet(tiny_net())
        self.assertEqual((n.rf, n.hop), (3 + 4 + 8 + 8 + 8, 8))      # stem, three blocks, one more pooled column

    def test_the_fast_forward_is_the_written_out_one(self):
        z = tiny_net()
        n = ww.WakeNet(z)
        mel = np.random.default_rng(1).normal(-6, 2, (90, 40)).astype(np.float32)
        slow = slow_forward(z, mel)
        fast = n.logits(mel)
        self.assertEqual(len(fast), (90 - n.rf) // n.hop + 1)
        np.testing.assert_allclose(fast, slow, atol=2e-3)

    def test_a_score_depends_on_its_own_frames_only(self):
        """What lets the watch keep columns instead of computing them again."""
        n = ww.WakeNet(tiny_net())
        mel = np.random.default_rng(2).normal(-6, 2, (110, 40)).astype(np.float32)
        whole = n.logits(mel)
        for w in (0, 3, len(whole) - 1):
            self.assertAlmostEqual(float(n.logits(mel[w * n.hop:w * n.hop + n.rf])[0]), float(whole[w]), places=3)

    def test_detect_reports_the_best_moment_on_the_clips_own_clock(self):
        net = ww.WakeNet(tiny_net())
        x = np.concatenate([ww.quiet(16000), 0.3 * np.sin(np.arange(16000) / 5), ww.quiet(16000)]).astype(np.float32)
        t, p = net.score_clip(x)
        got = net.detect(x)
        self.assertEqual(set(got), {'wake', 'score', 'at_s', 'threshold', 'ms'})
        self.assertAlmostEqual(got['score'], float(p.max()), places=3)
        self.assertAlmostEqual(got['at_s'], float(t[int(np.argmax(p))]), places=2)
        self.assertTrue(0 < float(t[0]) <= 0.16 and float(t[-1]) <= 3.0 + 0.5, (t[0], t[-1]))
        self.assertAlmostEqual(float(t[1] - t[0]), 0.16, places=6)

    def test_the_network_is_preferred_and_needs_only_numpy(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(ww.detector(net=Path(d) / 'none.npz', models_dir=d))
            f = Path(d) / 'net.npz'
            np.savez(f, **tiny_net(), threshold=np.array(0.7), sure=np.array(0.97), meta=np.array('{}'))
            n = ww.detector(net=f, models_dir=d)
            self.assertIsInstance(n, ww.WakeNet)
            self.assertEqual((n.threshold, n.sure), (0.7, 0.97))
            ww.WakeNet.set_thresholds(f, threshold=0.4, sure=0.9, watch=0.99, word_end_s=0.8)
            n = ww.WakeNet.load(f)
            self.assertEqual((n.threshold, n.sure, n.watch, n.word_end_s), (0.4, 0.9, 0.99, 0.8))
            with np.load(f, allow_pickle=False) as z:
                self.assertEqual(str(z['meta']), '{}')
        plain = ww.WakeNet(tiny_net())
        self.assertEqual(plain.watch, plain.threshold)
        self.assertIsNone(plain.sure)      # not measured: the sound alone decides nothing

    def test_an_empty_clip_is_no_wake(self):
        self.assertFalse(ww.WakeNet(tiny_net(), threshold=2.0).detect(np.zeros(0, np.float32))['wake'])


if __name__ == '__main__':
    unittest.main()
