#!/usr/bin/env python3
"""Yerel "Rehber" uyandırma sözcüğü dedektörü: 16 kHz tek kanal ses -> 80 ms'de bir puan (0..1), eşik + susma süresi.

Neden: eller serbest kipte bugün her söz Whisper'a gidiyor ve "Rehber" ile başlıyor mu diye yazıdan bakılıyor. Bu hem
yavaş hem de odadaki herkesin konuşmasını yazıya çeviriyor (KVKK bölüm 10). Küçük bir dedektör Whisper'dan önce
"bu sözde Rehber var mı?" sorusunu sesten cevaplarsa başkasının konuşması hiç yazıya dönmez.

Ön uç openWakeWord'ün dondurulmuş öznitelik modelleri (Apache-2.0, github.com/dscripka/openWakeWord, sürüm v0.5.1;
.tools/wake-models/ altında, openwakeword paketi gerekmez, yalnız onnxruntime):
  melspectrogram.onnx   ses (16 kHz, int16 ölçeğinde float) -> 32 bantlı mel, 10 ms adım, 512 örnek pencere;
                        openWakeWord gibi x/10 + 2 dönüşümü
  embedding_model.onnx  76 mel çerçevesi (≈0,78 sn) -> 96 boyutlu gömme; 8 mel çerçevesinde (80 ms) bir
Üstünde küçük bir doğrulayıcı (verifier): son 16 gömme (≈2 sn bağlam, 1536 sayı) -> lojistik regresyon ya da tek
gizli katmanlı küçük ağ -> olasılık. Ağırlıklar .tools/wake-models/rehber_verifier.npz; sabit tohumla
scripts/tests/eval_wake_word.py train yeniden üretir (eğitim verisi yalnız sentetik ses).

Kullanım:
  det = WakeWordDetector()                  # modeller .tools/wake-models/, eşik doğrulayıcı dosyasından
  for frame in mic_frames():                # int16 ya da [-1, 1] float, 16 kHz, herhangi bir uzunlukta
      for ev in det.process(frame):         # her 80 ms için bir olay: {'t', 'score', 'fired'}
          if ev['fired']: ...
  det.detect(x, sr=48000)                   # bütün bir söz: {'wake', 'score', 'at_s', 'ms'}

Akışlı (process) ve toplu (score_clip / detect) yol aynı sayıları verir: her gömme aynı 12512 örneklik pencereden
hesaplanır; sözün önüne her zaman aynı sessiz 2 sn (LEAD_S) konur (eğitimde de).
"""
import json
import time
from collections import deque
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / '.tools' / 'wake-models'
MEL_FILE = 'melspectrogram.onnx'
EMB_FILE = 'embedding_model.onnx'
VERIFIER_FILE = 'rehber_verifier.npz'
NET_FILE = Path(__file__).resolve().parent / 'rehber_net.npz'   # WakeNet's weights, in the repository
# sha256 of the two openWakeWord v0.5.1 release files this module was measured with
FEATURE_SHA256 = {MEL_FILE: 'ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f',
                  EMB_FILE: '70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f'}

RATE = 16000
MEL_HOP = 160                 # 10 ms
MEL_WIN = 512
EMB_FRAMES = 76               # mel frames per embedding
EMB_STEP = 8                  # mel frames between embeddings
HOP = MEL_HOP * EMB_STEP      # 1280 samples = 80 ms: one embedding, one score
WIN = MEL_HOP * (EMB_FRAMES - 1) + MEL_WIN   # 12512 samples one embedding sees (0,782 s)
EMB_DIM = 96
N_CONTEXT = 16                # embeddings the verifier sees (≈2 s)
LEAD_S = 2.0                  # quiet lead before every clip: fills the 16-embedding context the same way
TAIL_S = 0.4                  # quiet tail after a clip: a wake word at the very end still gets scored
QUIET_RMS = 1e-3              # the lead's dither (≈ -60 dBFS): digital zero would be an unseen input
REFRACTORY_S = 1.5


def quiet(n, seed=0):
    """Deterministic low-level dither (the lead/tail around a clip; streaming starts from the same lead)."""
    return (np.random.default_rng(seed).standard_normal(int(n)) * QUIET_RMS).astype(np.float32)


def to_float(frame):
    """int16 PCM (or int16-valued numbers) / float [-1, 1] -> float32 [-1, 1]."""
    a = np.asarray(frame)
    if a.dtype == np.int16:
        return a.astype(np.float32) / 32768.0
    a = a.astype(np.float32).reshape(-1)
    return a


def resample(x, sr, target=RATE):
    """Windowed-sinc low-pass + linear interpolation (numpy), the same as stt_turkish.resample: 48 kHz -> 16 kHz."""
    x = np.asarray(x, dtype=np.float32)
    if sr == target or len(x) == 0:
        return x
    if sr > target:   # anti-alias: cut at 0.45 x target
        fc = 0.45 * target / sr
        n = np.arange(-64, 65)
        h = 2 * fc * np.sinc(2 * fc * n) * np.hamming(len(n))
        x = np.convolve(x, (h / h.sum()).astype(np.float32), mode='same')
    m = int(round(len(x) * target / sr))
    t = np.arange(m, dtype=np.float64) * (sr / target)
    return np.interp(t, np.arange(len(x)), x).astype(np.float32)


def frame_end_s(k, lead_s=LEAD_S):
    """End time (s, relative to the clip start after the lead) of the audio embedding k has seen."""
    return (HOP * np.asarray(k) + WIN - int(round(lead_s * RATE))) / RATE


# ----------------------------------------------------------------------------------------------- front end
class FrontEnd:
    """openWakeWord'ün dondurulmuş ön ucu (onnxruntime, yalnız CPU)."""

    def __init__(self, models_dir=None, threads=1, check_sha=False):
        import onnxruntime as ort
        d = Path(models_dir or MODELS_DIR)
        for f in (MEL_FILE, EMB_FILE):
            if not (d / f).is_file():
                raise FileNotFoundError(f'{d / f} yok (openWakeWord v0.5.1 sürüm dosyası)')
            if check_sha:
                import hashlib
                got = hashlib.sha256((d / f).read_bytes()).hexdigest()
                if got != FEATURE_SHA256[f]:
                    raise ValueError(f'{f}: beklenmeyen sha256 {got}')
        so = ort.SessionOptions()
        so.intra_op_num_threads = int(threads)
        so.inter_op_num_threads = 1
        so.log_severity_level = 3
        cpu = ['CPUExecutionProvider']
        self.mel = ort.InferenceSession(str(d / MEL_FILE), so, providers=cpu)
        self.emb = ort.InferenceSession(str(d / EMB_FILE), so, providers=cpu)
        self._lead_cache = {}

    def melspec(self, x):
        """float [-1, 1] at 16 kHz -> (frames, 32); frame j sees samples [160 j, 160 j + 512)."""
        x = np.asarray(x, dtype=np.float32)
        if len(x) < MEL_WIN:
            return np.zeros((0, 32), np.float32)
        out = self.mel.run(None, {'input': (x * 32767.0)[None]})[0]
        return (out.reshape(-1, 32) / 10.0 + 2.0).astype(np.float32)

    def embed(self, mel, batch=256):
        """(frames, 32) -> (k, 96): windows of 76 frames, every 8 frames."""
        n = (len(mel) - EMB_FRAMES) // EMB_STEP + 1
        if n <= 0:
            return np.zeros((0, EMB_DIM), np.float32)
        idx = np.arange(n)[:, None] * EMB_STEP + np.arange(EMB_FRAMES)[None, :]
        w = mel[idx][..., None].astype(np.float32)
        return np.concatenate([self.emb.run(None, {'input_1': w[i:i + batch]})[0].reshape(-1, EMB_DIM)
                               for i in range(0, n, batch)]).astype(np.float32)

    def embeddings(self, x16k, lead_s=LEAD_S, tail_s=TAIL_S):
        """A whole clip: quiet lead + clip + quiet tail -> (k, 96). Embeddings that see only the lead are the
        same for every clip (cached); the rest are computed. Embedding k ends at frame_end_s(k)."""
        x = to_float(x16k)
        lead_n, tail_n = int(round(lead_s * RATE)), int(round(tail_s * RATE))
        y = np.concatenate([quiet(lead_n, seed=0), x, quiet(tail_n, seed=1)])
        k0 = max(0, (lead_n - WIN) // HOP + 1)          # embeddings 0..k0-1 see only the lead
        if lead_n not in self._lead_cache:
            self._lead_cache[lead_n] = self.embed(self.melspec(quiet(lead_n, seed=0)))[:k0]
        head = self._lead_cache[lead_n]
        rest = self.embed(self.melspec(y[k0 * HOP:]))
        return np.concatenate([head, rest]) if len(head) else rest


# ----------------------------------------------------------------------------------------------- verifier
class Verifier:
    """Son N_CONTEXT gömme (düzleştirilmiş) -> olasılık. kind: 'logreg' ya da 'mlp' (tek gizli katman, ReLU)."""

    def __init__(self, kind, mean, scale, w1, b1, w2=None, b2=None, n_context=N_CONTEXT, threshold=0.5,
                 gate_threshold=None, refractory_s=REFRACTORY_S, meta=None):
        self.kind = str(kind)
        self.mean = np.asarray(mean, np.float32)
        self.scale = np.asarray(scale, np.float32)
        self.w1 = np.asarray(w1, np.float32)
        self.b1 = np.asarray(b1, np.float32)
        self.w2 = None if w2 is None else np.asarray(w2, np.float32)
        self.b2 = None if b2 is None else np.asarray(b2, np.float32)
        self.n_context = int(n_context)
        self.threshold = float(threshold)
        self.gate_threshold = None if gate_threshold is None else float(gate_threshold)
        self.refractory_s = float(refractory_s)
        self.meta = dict(meta or {})
        if self.kind not in ('logreg', 'mlp'):
            raise ValueError(f'bilinmeyen doğrulayıcı türü {self.kind}')
        if self.mean.shape != (self.n_context * EMB_DIM,) or self.scale.shape != self.mean.shape:
            raise ValueError('doğrulayıcı boyutu tutmuyor')

    def logits(self, X):
        # einsum, not @: these products are tiny, and a multi-threaded BLAS (OpenBLAS defaults to every core)
        # would keep its idle threads spinning: 4 BLAS threads made one 2,5 s sentence cost 240 ms of CPU, not 55.
        X = (np.asarray(X, np.float32).reshape(len(X), -1) - self.mean) / self.scale
        if self.kind == 'logreg':
            return np.einsum('ij,j->i', X, self.w1.reshape(-1)) + float(self.b1.reshape(-1)[0])
        h = np.maximum(np.einsum('ij,jk->ik', X, self.w1) + self.b1, 0.0)
        return np.einsum('ij,j->i', h, self.w2.reshape(-1)) + float(self.b2.reshape(-1)[0])

    def __call__(self, X):
        z = np.clip(self.logits(X), -60, 60)
        return (1.0 / (1.0 + np.exp(-z))).astype(np.float32)

    def save(self, path):
        arrs = {'kind': np.array(self.kind), 'mean': self.mean, 'scale': self.scale, 'w1': self.w1, 'b1': self.b1,
                'n_context': np.array(self.n_context), 'threshold': np.array(self.threshold),
                'gate_threshold': np.array(np.nan if self.gate_threshold is None else self.gate_threshold),
                'refractory_s': np.array(self.refractory_s),
                'meta': np.array(json.dumps(self.meta, ensure_ascii=False, sort_keys=True))}
        if self.kind == 'mlp':
            arrs.update(w2=self.w2, b2=self.b2)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            np.savez_compressed(f, **arrs)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as z:
            gate = float(z['gate_threshold'])
            return cls(str(z['kind']), z['mean'], z['scale'], z['w1'], z['b1'],
                       z['w2'] if 'w2' in z else None, z['b2'] if 'b2' in z else None,
                       n_context=int(z['n_context']), threshold=float(z['threshold']),
                       gate_threshold=None if np.isnan(gate) else gate, refractory_s=float(z['refractory_s']),
                       meta=json.loads(str(z['meta'])))


def windows(E, n_context=N_CONTEXT):
    """(k, 96) embeddings -> (k - n_context + 1, n_context * 96): row i ends at embedding i + n_context - 1."""
    E = np.asarray(E, np.float32)
    n = len(E) - n_context + 1
    if n <= 0:
        return np.zeros((0, n_context * EMB_DIM), np.float32)
    idx = np.arange(n)[:, None] + np.arange(n_context)[None, :]
    return E[idx].reshape(n, -1)


def triggers(times, scores, threshold, refractory_s=REFRACTORY_S):
    """Times where score >= threshold, at most one per refractory_s (the first frame of a burst fires)."""
    out, last = [], -np.inf
    for t, s in zip(times, scores):
        if s >= threshold and t - last >= refractory_s:
            out.append(float(t))
            last = t
    return out


# ----------------------------------------------------------------------------------------------- detector
class WakeWordDetector:
    """Akışlı ve toplu "Rehber" dedektörü. threshold verilmezse doğrulayıcı dosyasındaki eşik kullanılır."""

    def __init__(self, models_dir=None, verifier=None, threshold=None, refractory_s=None, threads=1,
                 front=None):
        d = Path(models_dir or MODELS_DIR)
        self.front = front or FrontEnd(d, threads=threads)
        if verifier is None or isinstance(verifier, (str, Path)):
            verifier = Verifier.load(Path(verifier) if verifier else d / VERIFIER_FILE)
        self.verifier = verifier
        self.threshold = float(verifier.threshold if threshold is None else threshold)
        self.refractory_s = float(verifier.refractory_s if refractory_s is None else refractory_s)
        self.reset()

    # -- streaming
    def reset(self):
        lead = quiet(int(LEAD_S * RATE), seed=0)
        lead_n = len(lead)
        self._k = (lead_n - WIN) // HOP + 1                 # next embedding index
        self._audio = lead[self._k * HOP:]                  # samples from window k on (absolute index k*HOP)
        self._audio_end = lead_n                            # absolute sample index after _audio
        E = self.front.embeddings(np.zeros(0, np.float32), tail_s=0.0)[:self._k]
        self._emb = deque(E[-self.verifier.n_context:], maxlen=self.verifier.n_context)
        self._last_fire = -np.inf

    def process(self, frame, sr=RATE):
        """Feed audio (any length). Returns one event per completed 80 ms step: {'t', 'score', 'fired'}; 't' is
        the end (s, since reset, lead excluded) of the audio the score has seen."""
        x = to_float(frame)
        if sr != RATE:
            x = resample(x, sr)
        self._audio = np.concatenate([self._audio, x])
        self._audio_end += len(x)
        events = []
        while True:
            start = self._k * HOP                            # absolute first sample of window k
            off = start - (self._audio_end - len(self._audio))
            if off + WIN > len(self._audio):
                break
            mel = self.front.melspec(self._audio[off:off + WIN])
            self._emb.append(self.front.embed(mel)[0])
            t = float(frame_end_s(self._k))
            self._k += 1
            score = float(self.verifier(np.concatenate(list(self._emb))[None])[0]) \
                if len(self._emb) == self.verifier.n_context else 0.0
            fired = score >= self.threshold and t - self._last_fire >= self.refractory_s
            if fired:
                self._last_fire = t
            events.append({'t': round(t, 3), 'score': score, 'fired': fired})
        keep = self._audio_end - self._k * HOP             # samples from window k on (0 <= keep < WIN)
        self._audio = self._audio[len(self._audio) - keep:]
        return events

    # -- whole clips
    def score_clip(self, x, sr=RATE, tail_s=TAIL_S):
        """Bir söz (önüne sessiz LEAD_S, arkasına tail_s eklenir) -> (zamanlar s, puanlar); zaman = gömmenin
        gördüğü sesin sonu, sözün başından. İlk puan sözün ilk 60 ms'inden sonra."""
        x = to_float(x)
        if sr != RATE:
            x = resample(x, sr)
        E = self.front.embeddings(x, tail_s=tail_s)
        n = self.verifier.n_context
        k0 = (int(LEAD_S * RATE) - WIN) // HOP + 1           # first embedding that sees the clip
        start = max(k0, n - 1)
        if len(E) <= start:
            return np.zeros(0), np.zeros(0, np.float32)
        S = self.verifier(windows(E[start - n + 1:], n))
        return frame_end_s(np.arange(start, start + len(S))), S

    def detect(self, x, sr=RATE, threshold=None):
        """Bütün bir söz için karar: {'wake', 'score' (en yüksek), 'at_s', 'ms' (hesap süresi)}."""
        t0 = time.perf_counter()
        times, S = self.score_clip(x, sr)
        thr = self.threshold if threshold is None else float(threshold)
        i = int(np.argmax(S)) if len(S) else -1
        score = float(S[i]) if i >= 0 else 0.0
        return {'wake': score >= thr, 'score': round(score, 4), 'at_s': round(float(times[i]), 3) if i >= 0 else None,
                'threshold': thr, 'ms': round((time.perf_counter() - t0) * 1000, 1)}


# ----------------------------------------------------------------------------------------------- the watch's own network
class WakeNet:
    """Saatin ses ön ucuyla (LogMel.h) çalışan küçük, akan "Rehber" ağı, numpy ile: scripts/tests/wake_net.py eğitir,
    saatte firmware/sensors/WakeWordNet.h aynı işlemleri koşar. Puan 160 ms'de bir, son `rf` kareden (1,42 sn)."""

    def __init__(self, z, threshold=0.5):
        self.z = {k: np.asarray(z[k]) for k in z}
        self.strides, self.pool = [int(s) for s in self.z['strides']], int(self.z['pool'])
        self.rf, self.hop = 3, 2                    # log-mel frames one score sees, and between two scores
        for s in self.strides:
            self.rf, self.hop = self.rf + 2 * self.hop, self.hop * s
        self.rf += (self.pool - 1) * self.hop
        self.threshold = float(self.z['threshold']) if 'threshold' in self.z else float(threshold)
        get = lambda k, other: float(self.z[k]) if k in self.z else other      # noqa: E731
        self.sure = get('sure', None)                  # from here on the sound alone wakes (stt_turkish.WakeEar)
        self.word_end_s = get('word_end_s', 0.85)      # the best score comes about this long after "Rehber" ended
        self.watch = get('watch', self.threshold)      # the watch has no text to check the sound against: stricter

    @staticmethod
    def set_thresholds(path, **values):
        """Write threshold, sure, watch, word_end_s into a network file (chosen on the dev voices, wake_exam.py)."""
        with np.load(path, allow_pickle=False) as z:
            out = {k: z[k] for k in z.files}
        np.savez(path, **{**out, **{k: np.array(float(v)) for k, v in values.items()}})

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as z:
            return cls({k: z[k] for k in z.files if k != 'meta'})

    @staticmethod
    def _conv(x, w, b, s):
        """(c, t, f): 3x3, stride s, no padding in time and one in frequency; one filter per output channel; ReLU."""
        t, f = (x.shape[1] - 3) // s + 1, (x.shape[2] - 1) // s + 1
        xp = np.pad(x, ((0, 0), (0, 0), (1, 1)))
        out = np.broadcast_to(b[:, None, None], (len(w), t, f)).astype(np.float32)
        for i in range(3):
            for j in range(3):
                out += w[:, 0, i, j][:, None, None] * xp[:, i:i + (t - 1) * s + 1:s, j:j + (f - 1) * s + 1:s]
        return np.maximum(out, 0, out=out)

    def logits(self, mel):
        """(frames, 40) log-mel -> one logit per `hop` frames; number i ends at frame rf + i * hop."""
        z = self.z
        if len(mel) < self.rf:
            return np.zeros(0, np.float32)
        x = self._conv(((np.asarray(mel, np.float32) - z['mean']) * z['inv_std'])[None].astype(np.float32), z['stem_w'], z['stem_b'], 2)
        for i, s in enumerate(self.strides):
            x = self._conv(x, z[f'dw{i}_w'], z[f'dw{i}_b'], s)
            c, t, f = x.shape
            x = z[f'pw{i}_w'][:, :, 0, 0] @ x.reshape(c, t * f) + z[f'pw{i}_b'][:, None]
            x = np.maximum(x, 0).reshape(-1, t, f)
        col = z['fc_w'][0] @ x.mean(2)
        return np.convolve(col, np.ones(self.pool) / self.pool, 'valid') + z['fc_b'][0]

    def score_clip(self, x, sr=RATE, tail_s=TAIL_S):
        """-> (end of every score in s from the clip's start, probability)."""
        import sys
        if str(ROOT / 'scripts' / 'firmware') not in sys.path:
            sys.path.insert(0, str(ROOT / 'scripts' / 'firmware'))
        import sound_features as sf
        x = to_float(x)
        x = resample(x, sr) if sr != RATE else x
        if not len(x):
            return np.zeros(0), np.zeros(0, np.float32)
        lead = (self.rf - self.hop) * sf.HOP          # quiet before the clip: the first score ends one hop into it
        z = self.logits(sf.logmel(np.concatenate([quiet(lead, seed=0), x, quiet(int(tail_s * RATE), seed=1)]) * 32768.0))
        return ((np.arange(len(z)) * self.hop + self.rf) * sf.HOP - lead) / RATE, 1 / (1 + np.exp(-np.clip(z, -60, 60)))

    def detect(self, x, sr=RATE, threshold=None):
        """Bütün bir söz: {'wake', 'score', 'at_s', 'threshold', 'ms'} (WakeWordDetector.detect ile aynı)."""
        t0 = time.perf_counter()
        t, p = self.score_clip(x, sr)
        thr, i = self.threshold if threshold is None else float(threshold), int(np.argmax(p)) if len(p) else -1
        return {'wake': i >= 0 and float(p[i]) >= thr, 'score': round(float(p[i]), 4) if i >= 0 else 0.0,
                'at_s': round(float(t[i]), 3) if i >= 0 else None, 'threshold': thr,
                'ms': round((time.perf_counter() - t0) * 1000, 1)}


def detector(net=NET_FILE, models_dir=None):
    """En iyi kurulu algılayıcı: küçük ağ (yalnız numpy ister), yoksa openWakeWord + doğrulayıcı, o da yoksa None."""
    if Path(net).is_file():
        return WakeNet.load(net)
    return WakeWordDetector(models_dir) if available(models_dir) else None


def available(models_dir=None):
    """Modeller ve onnxruntime var mı? (köprü/sunucu bu yoksa dedektörsüz çalışır)"""
    d = Path(models_dir or MODELS_DIR)
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return all((d / f).is_file() for f in (MEL_FILE, EMB_FILE, VERIFIER_FILE))


def main(argv=None):
    import argparse
    import wave
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('wav', nargs='+', help='WAV dosyaları (16-bit PCM)')
    ap.add_argument('--threshold', type=float, default=None)
    ap.add_argument('--models', default=None, help=f'model klasörü (varsayılan {MODELS_DIR})')
    a = ap.parse_args(argv)
    det = WakeWordDetector(a.models, threshold=a.threshold)
    for f in a.wav:
        with wave.open(f, 'rb') as w:
            sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
            x = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float32) / 32768.0
        if ch > 1:
            x = x.reshape(-1, ch).mean(axis=1)
        print(json.dumps({'file': f, **det.detect(x, sr)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
