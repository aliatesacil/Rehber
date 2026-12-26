#!/usr/bin/env python3
""""Rehber" uyandırma sözcüğü dedektörü (scripts/hardware/wake_word.py): sentetik sesle eğitim ve ölçüm.

Soru: openWakeWord'ün dondurulmuş ön ucu + küçük bir doğrulayıcı, eller serbest kipte "Rehber"i bugünkü Whisper
kuralından (stt_turkish + bridge_tools.voice_route: 99/144 = %68,8 doğru iş, 102/144 uyandı, başkasının konuşması
0/176) daha iyi yakalıyor mu, başkasının konuşmasında ve gürültüde ne kadar yanlış uyanıyor, işlemcide ne kadar
tutuyor?

Veri (hepsi sentetik ya da hazır veri kümesi; insan kaydı yok):
  * .tools/datasets/stt-eval/<ses>/: eval_stt_turkish.py'nin 4 sesi (chatterbox, mms, piper-dfki, piper-dfki-fast)
    x 40 söz; ölçümde Whisper'ın duyduğu sesin aynısı üretilir (condition(seed=i) -> 48 kHz tarayıcı WAV'ı ->
    stt_turkish.read_wav -> 16 kHz) ve 4 oda koşulu (clean, pink10, pink5, room). Uyandırma: 9 söz x 4 = 36/ses;
    eller serbest başka konuşma: 11 x 4 = 44/ses (Whisper'ın 176'sı); "Rehber"siz bas-konuş sözleri: 20 x 4 = 80/ses.
  * Piper tr_TR-dfki-medium + espeak-ng (tr, 12 varyant) ile `synth` aşamasında üretilen parçalar
    (.tools/datasets/wake-word/pieces.npz): "Rehber", "Hey Rehber", istekler, zor negatifler (rehberlik, Recep,
    berber, hep beraber ...). Piper aynı ayarla bile her koşuda farklı ses verir; bu yüzden parçalar bir kez üretilip
    saklanır, sonrası (birleştirme, hız, yankı, gürültü, kazanç) sabit tohumlarla belirlenimlidir.
  * .tools/datasets/tts-speech-tr (Piper + espeak gündelik cümleler, "rehber" geçenler atılır): kat 1-4 eğitim,
    kat 5 ölçüm. .tools/datasets/esc50 (çevre sesleri): kat 1-4 eğitim + arka plan, kat 5 ölçüm.

Yöntem: bir sesi dışarıda bırak (leave-one-voice-out). Eğitim = 3 ses + Piper/espeak artırması + kat 1-4. Eşik
dışarıdaki sese bakmadan, eğitim seslerinin kendi içinde bir-sesi-dışarıda-bırak puanlarından seçilir:
  eşik = max(0.5, iç başka-konuşma puanlarının %99,5'lik dilimi); kapı eşiği = min(eşik, iç "Rehber" puanlarının
  %2'lik dilimi) (Whisper'dan önce süzgeç olarak kullanılırsa uyanmaların ≈%98'ini geçirmek için).
"Rehber"in sözdeki yeri eğitim seslerinde bilinmez: hiçbir stt-eval sesi görmemiş ilk model (yalnız artırma)
en yüksek puanlı anı bulur, o an etiket olur. Söz düzeyinde karar = sözdeki en yüksek puan >= eşik.

Aşamalar (.tools/agent-e2e, yalnız CPU; GPU'ya dokunmaz):
  synth : .tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py synth
  eval  : .tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py eval [--kinds mlp logreg] [--aug piper,espeak]
  train : .tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py train   (4 sesin hepsiyle son model ->
          .tools/wake-models/rehber_verifier.npz; eşikler eval'in dış-kat puanlarından aynı kuralla)
  bench : .tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py bench   (işlemci maliyeti)
Sonuçlar .tools/datasets/wake-word/results<tag>.json. Sentetik ses insan sesinin yerini tutmaz.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault('CUDA_VISIBLE_DEVICES', '')       # CPU only: the GPU is shared with the live bridge
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '4')

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.path.insert(0, str(ROOT / 'scripts' / 'tests'))
import wake_word as ww  # noqa: E402

DATA = ROOT / '.tools' / 'datasets' / 'wake-word'
STT_EVAL = ROOT / '.tools' / 'datasets' / 'stt-eval'
ESC = ROOT / '.tools' / 'datasets' / 'esc50'
SPEECH = ROOT / '.tools' / 'datasets' / 'tts-speech-tr'
PIPER_VOICE = ROOT / '.tools' / 'piper-voices' / 'tr_TR-dfki-medium.onnx'
TOOLS_BIN = ROOT / '.tools' / 'agent-e2e' / 'tools-bin'
VOICES = ('chatterbox', 'mms', 'piper-dfki', 'piper-dfki-fast')
CONDITIONS = ('clean', 'pink10', 'pink5', 'room')
WHISPER_TAG = '-p2'          # stt-score-p2.json: transcripts with today's stt_turkish.PROMPT (99/144, 0/176)
RATE = ww.RATE
K0 = (int(ww.LEAD_S * RATE) - ww.WIN) // ww.HOP + 1     # first embedding that sees the clip (16)
FEATURE_VERSION = 'v1'

# ---- pre-registered settings (fixed before any held-out voice was scored)
SYNTH_SEED = 2026
AUG_SEED = 7
TRAIN_SEED = 1
HIDDEN = 32
STEPS = 4000
BATCH = 512
LR = 1e-3
L2 = 1e-4
POS_AFTER = (0.08, 0.40)     # a frame is "Rehber" when the word ended 80-400 ms before the end of what it saw
PSEUDO_HALF = 0.16           # pseudo label: +-160 ms around the first model's best frame
PSEUDO_SEARCH = (0.30, 1.60)  # ... searched 0,3-1,6 s after speech onset ("Rehber" / "Hey Rehber" comes first)
THR_FLOOR = 0.5
THR_NEG_Q = 0.995
GATE_POS_Q = 0.02
REFRACTORY_S = ww.REFRACTORY_S

WAKE_TEXTS = ['Rehber.', 'Rehber,', 'Rehber!', 'Rehber?', 'Hey Rehber.', 'Hey Rehber,']
# Requests after the wake word. None is one of eval_stt_turkish.ISTEKLER (those are test sentences).
REQUESTS = ['ne yazıyor bak', 'şunu bir oku', 'etiketi oku', 'bu ne', 'karşımda ne var', 'kapı nerede',
            'bu hangi ilaç', 'bunun fiyatı ne', 'bu kaç para', 'rengi ne', 'tişörtüm ne renk', 'kim geldi',
            'saat kaçta', 'bugün ayın kaçı', 'ışıklar yanıyor mu', 'yardım et', 'tekrar söyle', 'sus', 'yeter',
            'otobüs numarasını oku', 'menüyü oku', 'bunda gluten var mı', 'son kullanma tarihine bak',
            'kaç tane içeceğim', 'bu banknot kaç lira', 'şu tabelada ne yazıyor', 'masada ne var',
            'telefonum nerede', 'bana yol göster', 'hava nasıl', 'pil durumu ne', 'sesi aç', 'daha yavaş konuş',
            'bir daha bak', 'flaşı aç', 'bu kutu ne', 'adres ne yazıyor', 'hangi kattayım', 'asansör nerede',
            'çıkış nerede']
# Hard negatives: sound like "Rehber" or contain it as part of another word. No "rehberim/rehberi" (ambiguous).
HARD_NEG = ['rehberlik', 'Rehberlik dersi var.', 'Rehberlik öğretmeni geldi.', 'rehberler', 'Recep',
            'Recep abi geldi.', 'Recep nerede?', 'berber', 'Berbere gittim.', 'hep beraber', 'Hep beraber gidelim.',
            'beraber', 'reçel', 'Reçel var mı?', 'rehin', 'Rehavet çöktü.', 'Ferhat', 'Ferhat geldi mi?', 'Serdar',
            'perde', 'Perdeyi kapat.', 'verdi', 'Pehlivan', 'Behzat', 'Seher vakti.', 'Ne haber?',
            'Haberler başladı.', 'Mehmet', 'Bereket versin.', 'Berbat oldu.', 'Erhan', 'Rahat ol.', 'Hepsi bu.',
            'Herhalde.', 'Hey Recep!', 'Hey Ferhat!', 'Hey, bakar mısın?', 'Reyhan', 'Zeybek', 'Teber', 'Heybe',
            'Rehberlik servisi']
ESPEAK_VARIANTS = ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'f1', 'f2', 'f3', 'f4', 'f5']
N_PER = {'wake': (30, 30), 'request': (2, 1), 'hard': (4, 4)}     # (piper, espeak) clips per text
N_AUG = {'train': {'pos': 1500, 'hard': 1200, 'req': 400}, 'val': {'pos': 300, 'hard': 240, 'req': 80}}
N_VOICE_AUG = 4               # extra noisy versions of each training-voice sentence (besides the 4 conditions)


# ============================================================================================ small helpers
def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_ci(k, alpha=0.05):
    """Exact (Garwood) interval for a Poisson count."""
    def cdf(kk, mu):
        if kk < 0:
            return 0.0
        term, s = math.exp(-mu), math.exp(-mu)
        for i in range(1, kk + 1):
            term *= mu / i
            s += term
        return s

    def bisect(too_small, hi):
        lo = 0.0
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if too_small(mid) else (lo, mid)
        return (lo + hi) / 2
    top = k + 20.0 + 10 * math.sqrt(k + 1)
    lower = 0.0 if k == 0 else bisect(lambda mu: 1 - cdf(k - 1, mu) < alpha / 2, top)
    upper = bisect(lambda mu: cdf(k, mu) > alpha / 2, top)
    return lower, upper


def frac(k, n):
    lo, hi = wilson(k, n)
    return {'k': int(k), 'n': int(n), 'rate': (k / n) if n else float('nan'), 'lo': lo, 'hi': hi}


def fmt(f):
    return f"{f['k']}/{f['n']} {100 * f['rate']:.1f}% [{100 * f['lo']:.1f}-{100 * f['hi']:.1f}]"


def read_wav_file(path):
    with wave.open(str(path), 'rb') as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float32) / 32768.0
    return (x.reshape(-1, ch).mean(axis=1) if ch > 1 else x), sr


def trim(x, rel_db=-35.0):
    """Cut leading/trailing silence (10 ms frames below rel_db of the loudest frame), keep 10 ms margin."""
    n = len(x) // 160
    if n < 3:
        return x
    rms = np.sqrt(np.mean(x[:n * 160].reshape(n, 160) ** 2, axis=1))
    on = np.where(rms > max(rms.max() * 10 ** (rel_db / 20), 1e-4))[0]
    if not len(on):
        return x
    a, b = max(0, on[0] - 1) * 160, min(n, on[-1] + 2) * 160
    return x[a:b]


def onset_s(x, sr, rel_db=-25.0):
    """First 10 ms frame within rel_db of the loudest one (speech start in a clean clip)."""
    hop = sr // 100
    n = len(x) // hop
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    on = np.where(rms > rms.max() * 10 ** (rel_db / 20))[0]
    return float(on[0] * hop / sr) if len(on) else 0.0


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ============================================================================================ DSP augmentation
def colored(n, rng, color):
    if color == 'white':
        x = rng.standard_normal(n)
    elif color == 'pink':
        f = np.fft.rfftfreq(n, 1.0)
        f[0] = f[1]
        x = np.fft.irfft((rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) / np.sqrt(f), n)
    else:   # brown, with the very lowest rumble removed
        x = np.cumsum(rng.standard_normal(n))
        k = 801
        x = x - np.convolve(x, np.ones(k) / k, mode='same')
    return (x / (np.std(x) + 1e-12)).astype(np.float32)


def fftconv(x, h):
    n = len(x) + len(h) - 1
    m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[:n].astype(np.float32)


def reverb(x, rng, rt60):
    n = max(16, int(rt60 * RATE))
    t = np.arange(n) / RATE
    ir = rng.standard_normal(n) * np.exp(-6.91 * t / rt60)
    ir[0] = rng.uniform(1.0, 4.0) * np.max(np.abs(ir[1:200]))      # direct path: varied direct/reverberant ratio
    ir /= np.sqrt(np.sum(ir ** 2))
    return fftconv(x, ir.astype(np.float32))[:len(x) + n // 4]


def with_snr(x, noise, snr_db):
    act = np.abs(x) > 0.02 * (np.max(np.abs(x)) or 1.0)
    p_sig = float(np.mean(x[act] ** 2)) if np.any(act) else 1e-9
    noise = noise[:len(x)]
    gain = np.sqrt(p_sig / (10 ** (snr_db / 10))) / (np.std(noise) + 1e-12)
    return (x + gain * noise).astype(np.float32)


class Backgrounds:
    """ESC-50 clips (16 kHz) of the given folds, for mixing under speech."""

    def __init__(self, folds):
        self.files = sorted(p for p in (ESC / 'pcm16k' / 'kaiser80-v1').glob('*.s16') if int(p.name[0]) in folds)
        self._cache = {}

    def segment(self, n, rng):
        p = self.files[int(rng.integers(len(self.files)))]
        if p not in self._cache:
            self._cache[p] = np.fromfile(p, dtype='<i2').astype(np.float32) / 32768.0
        y = self._cache[p]
        if np.std(y) < 1e-4:
            return colored(n, rng, 'pink')
        y = np.tile(y, int(np.ceil((n + len(y)) / len(y))))
        a = int(rng.integers(len(y) - n))
        return y[a:a + n]


def augment(x, rng, bg, marks=None, speed=True):
    """Speed/pitch (resampling), reverberation, background noise, level. marks (t_s, t_e) follow the speed change."""
    x = np.asarray(x, np.float32)
    if speed and rng.random() < 0.7:
        f = rng.uniform(0.88, 1.14)
        m = int(len(x) / f)
        x = np.interp(np.arange(m) * f, np.arange(len(x)), x).astype(np.float32)
        if marks is not None:
            marks = (marks[0] / f, marks[1] / f)
    if rng.random() < 0.5:
        x = reverb(x, rng, rng.uniform(0.15, 0.8))
    if rng.random() < 0.85:
        noise = bg.segment(len(x), rng) if rng.random() < 0.6 else colored(len(x), rng,
                                                                           rng.choice(['white', 'pink', 'brown']))
        x = with_snr(x, noise, rng.uniform(0.0, 25.0))
    return level(x, rng), marks


def level(x, rng, lo_db=-30.0, hi_db=-1.0):
    peak = float(np.max(np.abs(x))) or 1.0
    x = x / peak * 10 ** (rng.uniform(lo_db, hi_db) / 20)
    return (x + rng.standard_normal(len(x)) * 10 ** (rng.uniform(-70, -55) / 20)).astype(np.float32)


# ============================================================================================ synth (pieces)
def cmd_synth(args):
    from piper_tts import PiperVoice, SynthesisConfig
    voice = PiperVoice.load(str(PIPER_VOICE))
    env = dict(os.environ, PATH=f"{TOOLS_BIN}:{os.environ.get('PATH', '')}")
    rng = np.random.default_rng(SYNTH_SEED)
    plan = []
    for kind, texts in (('wake', WAKE_TEXTS), ('request', REQUESTS), ('hard', HARD_NEG)):
        n_p, n_e = N_PER[kind]
        for text in texts:
            plan += [(kind, text, 'piper')] * n_p + [(kind, text, 'espeak')] * n_e
    audio, manifest = [], []
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as td:
        for idx, (kind, text, engine) in enumerate(plan):
            if engine == 'piper':
                cfg = {'length_scale': round(float(rng.uniform(0.75, 1.35)), 3),
                       'noise_scale': round(float(rng.uniform(0.3, 0.9)), 3),
                       'noise_w_scale': round(float(rng.uniform(0.3, 1.0)), 3)}
                chunks = list(voice.synthesize(text, SynthesisConfig(**cfg)))
                x = np.concatenate([c.audio_float_array for c in chunks]).astype(np.float32)
                sr = voice.config.sample_rate
            else:
                cfg = {'variant': str(rng.choice(ESPEAK_VARIANTS)), 'speed': int(rng.integers(120, 211)),
                       'pitch': int(rng.integers(25, 81))}
                path = Path(td) / 'e.wav'
                subprocess.run(['espeak-ng', '-v', f"tr+{cfg['variant']}", '-s', str(cfg['speed']), '-p',
                                str(cfg['pitch']), '-w', str(path), text], env=env, check=True, capture_output=True)
                x, sr = read_wav_file(path)
            y = trim(ww.resample(x, sr))
            y = y / (np.max(np.abs(y)) or 1.0) * 0.9
            audio.append(np.round(y * 32767).astype('<i2'))
            manifest.append({'kind': kind, 'text': text, 'engine': engine, 'cfg': cfg,
                             'split': 'val' if idx % 5 == 4 else 'train', 'n': int(len(y))})
            if idx % 100 == 0:
                print(f'{idx}/{len(plan)} {engine} {text!r} {len(y) / RATE:.2f} s', flush=True)
    DATA.mkdir(parents=True, exist_ok=True)
    offsets = np.cumsum([0] + [len(a) for a in audio]).astype(np.int64)
    with open(DATA / 'pieces.npz', 'wb') as f:
        np.savez_compressed(f, audio=np.concatenate(audio), offsets=offsets,
                            manifest=np.array(json.dumps(manifest, ensure_ascii=False)))
    secs = offsets[-1] / RATE
    print(f'{len(plan)} parça, {secs / 60:.1f} dk ses, {time.perf_counter() - t0:.0f} sn -> {DATA / "pieces.npz"}')


class Pieces:
    def __init__(self, engines=('piper', 'espeak')):
        with np.load(DATA / 'pieces.npz', allow_pickle=False) as z:
            self.audio, self.offsets = z['audio'], z['offsets']
            self.manifest = json.loads(str(z['manifest']))
        self.sha = sha256_file(DATA / 'pieces.npz')
        self.engines = tuple(engines)

    def get(self, i):
        return self.audio[self.offsets[i]:self.offsets[i + 1]].astype(np.float32) / 32768.0

    def ids(self, kind, split):
        return [i for i, m in enumerate(self.manifest)
                if m['kind'] == kind and m['split'] == split and m['engine'] in self.engines]


def compose(rng, P, split, kind):
    """Pieces -> one clip with quiet gaps (noise comes later). Returns (audio, marks|None, texts)."""
    wake, req, hard = P.ids('wake', split), P.ids('request', split), P.ids('hard', split)
    segs, texts, marks = [], [], None

    def gap(lo, hi):
        segs.append(np.zeros(int(rng.uniform(lo, hi) * RATE), np.float32))

    def put(ids):
        i = int(rng.choice(ids))
        segs.append(P.get(i))
        texts.append(P.manifest[i]['text'])
    gap(0.1, 0.6)
    if kind == 'pos':
        if rng.random() < 0.25:
            put(hard + req)
            gap(0.3, 1.0)
        start = sum(len(s) for s in segs)
        put(wake)
        marks = (start / RATE, (start + len(segs[-1])) / RATE)
        if rng.random() < 0.75:
            if rng.random() >= 0.2:
                gap(0.03, 0.35)
            put(req)
    elif kind == 'hard':
        if rng.random() < 0.2:
            put(req)
            gap(0.2, 0.8)
        put(hard)
        if rng.random() < 0.3:
            gap(0.0, 0.3)
            put(req)
    else:   # a request without the wake word: someone talking, or the user without "Rehber"
        put(req)
        if rng.random() < 0.3:
            gap(0.1, 0.5)
            put(req + hard)
    gap(0.2, 0.6)
    return np.concatenate(segs), marks, texts


# ============================================================================================ feature sets
_FRONT = None


def _init_worker():
    global _FRONT
    _FRONT = ww.FrontEnd(threads=1)


def _embed(x):
    return _FRONT.embeddings(x).astype(np.float16)


def _embed_stream(chunk):
    return _FRONT.embed(_FRONT.melspec(chunk)).astype(np.float16)


class FeatureSet:
    """Embeddings of many clips (each with the quiet lead/tail of wake_word.FrontEnd.embeddings) + meta per clip."""

    def __init__(self, E, starts, lens, meta):
        self.E, self.starts, self.lens, self.meta = E, np.asarray(starts), np.asarray(lens), list(meta)

    def clip(self, j):
        return self.E[self.starts[j]:self.starts[j] + self.lens[j]]

    def save(self, path):
        with open(path, 'wb') as f:
            np.savez(f, E=self.E.astype(np.float16), starts=self.starts, lens=self.lens,
                     meta=np.array(json.dumps(self.meta, ensure_ascii=False)))

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as z:
            return cls(z['E'].astype(np.float32), z['starts'], z['lens'], json.loads(str(z['meta'])))


def build_set(name, key, make, pool, batch=128):
    """make() yields (audio16k, meta). Cached by (name, key) under DATA/cache."""
    h = hashlib.sha256(json.dumps([FEATURE_VERSION, key], sort_keys=True).encode()).hexdigest()[:12]
    path = DATA / 'cache' / f'{name}-{h}.npz'
    if path.is_file():
        return FeatureSet.load(path)
    t0 = time.perf_counter()
    Es, metas, buf, secs = [], [], [], 0.0
    for x, meta in make():
        buf.append((x, meta))
        secs += len(x) / RATE
        if len(buf) >= batch:
            Es += list(pool.map(_embed, [b[0] for b in buf], chunksize=4))
            metas += [b[1] for b in buf]
            buf = []
    if buf:
        Es += list(pool.map(_embed, [b[0] for b in buf], chunksize=4))
        metas += [b[1] for b in buf]
    lens = np.array([len(e) for e in Es])
    fs = FeatureSet(np.concatenate(Es).astype(np.float32), np.concatenate([[0], np.cumsum(lens)[:-1]]), lens, metas)
    path.parent.mkdir(parents=True, exist_ok=True)
    fs.save(path)
    print(f'  {name}: {len(metas)} söz, {secs / 60:.1f} dk ses, {time.perf_counter() - t0:.0f} sn', flush=True)
    return fs


def stream_embeddings(y, pool, chunk_s=60):
    """Embeddings of one long stream (no lead): chunks aligned to the 80 ms hop, overlapping by one window."""
    per = int(chunk_s * RATE) // ww.HOP                     # embeddings per chunk
    n_emb = (len(y) - ww.WIN) // ww.HOP + 1
    chunks = [y[k * ww.HOP:(min(k + per, n_emb) - 1) * ww.HOP + ww.WIN] for k in range(0, n_emb, per)]
    return np.concatenate(list(pool.map(_embed_stream, chunks))).astype(np.float32)


def aug_set(P, split, pool):
    bg = Backgrounds({5} if split == 'val' else {1, 2, 3, 4})

    def make():
        j = 0
        for kind in ('pos', 'hard', 'req'):
            for _ in range(N_AUG[split][kind]):
                rng = np.random.default_rng([AUG_SEED, 0 if split == 'train' else 1, j])
                x, marks, texts = compose(rng, P, split, kind)
                x, marks = augment(x, rng, bg, marks)
                yield x, {'src': 'aug', 'split': split, 'kind': kind, 'marks': marks, 'texts': texts,
                          'label': 'pos' if kind == 'pos' else 'neg'}
                j += 1
    return build_set(f'aug-{split}-{"+".join(P.engines)}', [P.sha, P.engines, split, N_AUG, AUG_SEED], make, pool)


def speech_set(pool):
    rows = [r for r in csv.DictReader(open(SPEECH / 'manifest.csv', encoding='utf-8'))
            if 'rehber' not in r['text'].replace('İ', 'i').lower()]

    def make():
        bgs = {True: Backgrounds({5}), False: Backgrounds({1, 2, 3, 4})}
        for j, r in enumerate(rows):
            x = np.fromfile(SPEECH / 'pcm' / r['file'], dtype='<i2').astype(np.float32) / 32768.0
            rng = np.random.default_rng([AUG_SEED, 2, j])
            meta = {'src': 'speech', 'fold': int(r['fold']), 'engine': r['engine'], 'label': 'neg'}
            pad = lambda: np.zeros(int(rng.uniform(0.2, 0.5) * RATE), np.float32)   # noqa: E731
            yield level(np.concatenate([pad(), x, pad()]), rng), {**meta, 'version': 'clean'}
            y, _ = augment(np.concatenate([pad(), x, pad()]), rng, bgs[int(r['fold']) == 5])
            yield y, {**meta, 'version': 'aug'}
    return build_set('speech', [len(rows), AUG_SEED], make, pool)


def esc_set(pool):
    files = sorted((ESC / 'pcm16k' / 'kaiser80-v1').glob('*.s16'))

    def make():
        for j, p in enumerate(files):
            x = np.fromfile(p, dtype='<i2').astype(np.float32) / 32768.0
            rng = np.random.default_rng([AUG_SEED, 3, j])
            yield level(x, rng, -30.0, -3.0), {'src': 'esc', 'fold': int(p.name[0]), 'file': p.name,
                                               'category': int(p.stem.split('-')[-1]), 'label': 'neg'}
    return build_set('esc', [len(files), AUG_SEED], make, pool)


def browser_16k(x, sr, cond, i):
    """Exactly the audio Whisper got in eval_stt_turkish score: condition -> 48 kHz page WAV -> read_wav -> 16 kHz."""
    import eval_stt_turkish as est
    import stt_turkish
    y, sr2 = stt_turkish.read_wav(est.as_browser_wav(est.condition(x, sr, cond, seed=i), sr))
    return ww.resample(y, sr2)


def voice_set(v, pool):
    import eval_stt_turkish as est
    man = json.loads((STT_EVAL / v / 'manifest.json').read_text(encoding='utf-8'))
    bg = Backgrounds({1, 2, 3, 4})

    def make():
        for it in man['items']:
            x, sr = est.read_any(STT_EVAL / v / it['wav'])
            wake = it['hands_free'] and it['action'] != 'ignore'
            role = 'wake' if wake else ('other' if it['action'] == 'ignore' else 'ptt')
            meta = {'src': 'voice', 'voice': v, 'i': it['i'], 'said': it['said'], 'role': role,
                    'label': 'pos_pseudo' if wake else 'neg', 'onset': 0.25 + onset_s(x, sr)}
            for cond in CONDITIONS:
                yield browser_16k(x, sr, cond, it['i']), {**meta, 'version': cond}
            base = ww.resample(est.condition(x, sr, 'clean', seed=it['i']), sr)
            for j in range(N_VOICE_AUG):
                rng = np.random.default_rng([AUG_SEED, 4, VOICES.index(v), it['i'], j])
                y, _ = augment(base, rng, bg, speed=False)
                yield y, {**meta, 'version': f'aug{j}'}
    return build_set(f'voice-{v}', [v, sha256_file(STT_EVAL / v / 'manifest.json'), N_VOICE_AUG, AUG_SEED], make,
                     pool)


def negative_streams(pool):
    """Long concatenations for false accepts per hour: (1) tts-speech-tr fold 5 + ESC-50 fold 5, shared by all
    folds; (2) per voice, its non-wake sentences in the 4 conditions. Built from the same clip audio."""
    out = {}
    rows = [r for r in csv.DictReader(open(SPEECH / 'manifest.csv', encoding='utf-8'))
            if 'rehber' not in r['text'].replace('İ', 'i').lower() and r['fold'] == '5']
    esc5 = sorted(p for p in (ESC / 'pcm16k' / 'kaiser80-v1').glob('*.s16') if p.name[0] == '5')

    def build(name, key, items):
        h = hashlib.sha256(json.dumps([FEATURE_VERSION, key], sort_keys=True).encode()).hexdigest()[:12]
        path = DATA / 'cache' / f'stream-{name}-{h}.npz'
        if path.is_file():
            with np.load(path, allow_pickle=False) as z:
                return {'E': z['E'].astype(np.float32), 'seg_end': z['seg_end'], 'seg_src': list(z['seg_src']),
                        'seconds': float(z['seconds'])}
        rng = np.random.default_rng([AUG_SEED, 5, len(items)])
        order = rng.permutation(len(items))
        parts, seg_end, seg_src, n = [], [], [], 0
        for j in order:
            x, src = items[j]()
            g = (rng.standard_normal(int(rng.uniform(0.2, 1.5) * RATE)) * 10 ** (rng.uniform(-70, -55) / 20))
            for piece, s in ((g.astype(np.float32), 'gap'), (x, src)):
                parts.append(piece)
                n += len(piece)
                seg_end.append(n)
                seg_src.append(s)
        y = np.concatenate(parts)
        E = stream_embeddings(y, pool)
        with open(path, 'wb') as f:
            np.savez(f, E=E.astype(np.float16), seg_end=np.array(seg_end), seg_src=np.array(seg_src),
                     seconds=np.array(len(y) / RATE))
        return {'E': E, 'seg_end': np.array(seg_end), 'seg_src': seg_src, 'seconds': len(y) / RATE}

    def speech_item(r, j):
        def f():
            x = np.fromfile(SPEECH / 'pcm' / r['file'], dtype='<i2').astype(np.float32) / 32768.0
            return level(x, np.random.default_rng([AUG_SEED, 6, j]), -30, -1), 'speech'
        return f

    def esc_item(p, j):
        def f():
            x = np.fromfile(p, dtype='<i2').astype(np.float32) / 32768.0
            return level(x, np.random.default_rng([AUG_SEED, 7, j]), -30, -3), 'noise'
        return f
    items = [speech_item(r, j) for j, r in enumerate(rows)] + [esc_item(p, j) for j, p in enumerate(esc5)]
    out['shared'] = build('shared', [len(rows), len(esc5), AUG_SEED], items)
    import eval_stt_turkish as est
    for v in VOICES:
        man = json.loads((STT_EVAL / v / 'manifest.json').read_text(encoding='utf-8'))
        vitems = []
        for it in man['items']:
            if it['hands_free'] and it['action'] != 'ignore':
                continue
            for cond in CONDITIONS:
                def f(it=it, cond=cond):
                    x, sr = est.read_any(STT_EVAL / v / it['wav'])
                    return browser_16k(x, sr, cond, it['i']), 'voice'
                vitems.append(f)
        out[v] = build(f'voice-{v}', [v, sha256_file(STT_EVAL / v / 'manifest.json'), AUG_SEED], vitems)
    return out


# ============================================================================================ training
def frame_labels(meta, n_frames, pseudo):
    """Per scored frame (k = K0 .. n-1): 1 = "Rehber" just ended, 0 = no wake word, -1 = not used."""
    k = np.arange(K0, n_frames)
    e = ww.frame_end_s(k)
    if meta['label'] == 'neg':
        return np.zeros(len(k), np.int8)
    y = np.full(len(k), -1, np.int8)
    if meta['label'] == 'pos':
        ts, te = meta['marks']
        y[(e - te >= POS_AFTER[0]) & (e - te <= POS_AFTER[1])] = 1
        y[e < ts + 0.6 * (te - ts)] = 0
    else:   # pos_pseudo: training-voice sentence, best frame of the first (augmentation-only) model
        es = pseudo.get((meta['voice'], meta['i']))
        if es is None:
            return y
        y[np.abs(e - es) <= PSEUDO_HALF] = 1
        y[e < meta['onset'] + 0.1] = 0
    return y


def assemble(parts, pseudo):
    """parts: list of (FeatureSet, clip ids). Returns E (all frames) and end indices of positive / negative windows."""
    Es, pos, neg, base = [], [], [], 0
    for fs, ids in parts:
        for j in ids:
            E = fs.clip(j)
            y = frame_labels(fs.meta[j], len(E), pseudo)
            ends = base + np.arange(K0, len(E))
            pos.append(ends[y == 1])
            neg.append(ends[y == 0])
            Es.append(E)
            base += len(E)
    return np.concatenate(Es), np.concatenate(pos), np.concatenate(neg)


def fit(E, pos, neg, kind='mlp', seed=TRAIN_SEED, steps=STEPS, batch=BATCH, lr=LR, l2=L2, hidden=HIDDEN,
        n_context=ww.N_CONTEXT, meta=None):
    """Balanced minibatches (half "Rehber" frames), Adam, cosine learning rate, L2. Deterministic for a seed."""
    rng = np.random.default_rng(seed)
    off = np.arange(-(n_context - 1), 1)

    def gather(ix):
        return E[ix[:, None] + off].reshape(len(ix), -1)
    s = gather(np.concatenate([rng.choice(pos, 20000), rng.choice(neg, 20000)]))
    mean, scale = s.mean(0), np.maximum(s.std(0), 1e-2)
    D = n_context * ww.EMB_DIM
    if kind == 'mlp':
        params = [rng.standard_normal((D, hidden)) * math.sqrt(2.0 / D), np.zeros(hidden),
                  rng.standard_normal(hidden) * math.sqrt(1.0 / hidden), np.zeros(1)]
    else:
        params = [np.zeros(D), np.zeros(1)]
    params = [p.astype(np.float32) for p in params]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    half = batch // 2
    y = np.concatenate([np.ones(half), np.zeros(half)]).astype(np.float32)
    for step in range(1, steps + 1):
        a = lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / steps)))
        X = (gather(np.concatenate([rng.choice(pos, half), rng.choice(neg, half)])) - mean) / scale
        if kind == 'mlp':
            W1, b1, W2, b2 = params
            H = X @ W1 + b1
            A = np.maximum(H, 0)
            z = A @ W2 + b2[0]
        else:
            W1, b1 = params
            z = X @ W1 + b1[0]
        p = 1 / (1 + np.exp(-np.clip(z, -60, 60)))
        g = (p - y) / batch
        if kind == 'mlp':
            dA = np.outer(g, W2) * (H > 0)
            grads = [X.T @ dA + l2 * W1, dA.sum(0), A.T @ g + l2 * W2, np.array([g.sum()], np.float32)]
        else:
            grads = [X.T @ g + l2 * W1, np.array([g.sum()], np.float32)]
        for i, gr in enumerate(grads):
            m[i] = 0.9 * m[i] + 0.1 * gr
            v[i] = 0.999 * v[i] + 0.001 * gr * gr
            params[i] -= (a * (m[i] / (1 - 0.9 ** step)) / (np.sqrt(v[i] / (1 - 0.999 ** step)) + 1e-8)).astype(
                np.float32)
    if kind == 'mlp':
        return ww.Verifier('mlp', mean, scale, params[0], params[1], params[2], params[3], n_context=n_context,
                           meta=meta)
    return ww.Verifier('logreg', mean, scale, params[0], params[1], n_context=n_context, meta=meta)


def clip_scores(ver, fs, ids=None):
    """Max score over each clip's scored frames (the same frames WakeWordDetector.score_clip scores)."""
    out = []
    for j in (range(len(fs.meta)) if ids is None else ids):
        E = fs.clip(j)
        W = ww.windows(E[K0 - ver.n_context + 1:], ver.n_context)
        out.append(float(ver(W).max()) if len(W) else 0.0)
    return np.array(out)


def frame_scores(ver, E, k_from=K0):
    W = ww.windows(E[k_from - ver.n_context + 1:], ver.n_context)
    return ver(W)


def pseudo_align(ver, voice_sets):
    """"Rehber"in bittiği an: ilk modelin (hiç stt-eval sesi görmemiş) temiz sözdeki en yüksek puanı."""
    out = {}
    for v, fs in voice_sets.items():
        for j, m in enumerate(fs.meta):
            if m['label'] != 'pos_pseudo' or m['version'] != 'clean':
                continue
            S = frame_scores(ver, fs.clip(j))
            e = ww.frame_end_s(np.arange(K0, K0 + len(S)))
            ok = (e >= m['onset'] + PSEUDO_SEARCH[0]) & (e <= m['onset'] + PSEUDO_SEARCH[1])
            i = int(np.argmax(np.where(ok, S, -1)))
            out[(v, m['i'])] = float(e[i])
    return out


# ============================================================================================ eval
def ids_where(fs, **kw):
    return [j for j, m in enumerate(fs.meta) if all(
        (m.get(k) in v) if isinstance(v, (set, tuple, list)) else m.get(k) == v for k, v in kw.items())]


def choose_thresholds(pos_scores, neg_scores):
    thr = max(THR_FLOOR, float(np.quantile(neg_scores, THR_NEG_Q, method='higher')))
    gate = min(thr, float(np.quantile(pos_scores, GATE_POS_Q, method='lower')))
    return thr, gate


def stream_fa(ver, st, thr):
    """Triggers (score >= thr, refractory) on one long stream; each attributed to the segment it ended in."""
    S = frame_scores(ver, st['E'], k_from=ver.n_context - 1)
    k = np.arange(ver.n_context - 1, ver.n_context - 1 + len(S))
    t = (ww.HOP * k + ww.WIN) / RATE
    trig = ww.triggers(t, S, thr, REFRACTORY_S)
    seg = np.searchsorted(st['seg_end'], np.array(trig) * RATE, side='left')
    srcs = [st['seg_src'][min(s, len(st['seg_src']) - 1)] for s in seg]
    by = {}
    for s in srcs:
        by[s] = by.get(s, 0) + 1
    return {'triggers': len(trig), 'hours': st['seconds'] / 3600, 'by_src': by}


def whisper_rows(v):
    res = json.loads((STT_EVAL / v / f'stt-score{WHISPER_TAG}.json').read_text(encoding='utf-8'))
    out = {}
    for cond, c in res['conditions'].items():
        for r in c['rows']:
            out[(cond, r['i'])] = r['heard']
    return out, res['stt'].get('prompt')


def policies(meta, score, heard, thr, gate, bt):
    """What each wake policy does with one hands-free sentence: (action, tool)."""
    def det_route():
        r = bt.voice_route(heard, need_wake=False, faces=True)
        return ('wake', None) if r['action'] == 'unclear' else (r['action'], r['tool'])
    w = bt.voice_route(heard, need_wake=True, faces=True)
    whisper = (w['action'], w['tool'])
    ign = ('ignore', None)
    return {'whisper': whisper,
            'detector': det_route() if score >= thr else ign,
            'gate': whisper if score >= gate else ign,
            'gate_strict': whisper if score >= thr else ign,
            'union': whisper if whisper[0] != 'ignore' else (det_route() if score >= thr else ign)}


def cmd_eval(args):
    import bridge_tools as bt
    import eval_stt_turkish as est
    want = {it[0]: (it[1], it[2]) for it in est.ISTEKLER}
    engines = tuple(args.aug.split(','))
    P = Pieces(engines)
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=_init_worker) as pool:
        print('öznitelikler (önbellek: .tools/datasets/wake-word/cache)', flush=True)
        aug_tr, aug_va = aug_set(P, 'train', pool), aug_set(P, 'val', pool)
        speech, esc = speech_set(pool), esc_set(pool)
        vsets = {v: voice_set(v, pool) for v in VOICES}
        streams = negative_streams(pool)
    base_parts = [(aug_tr, range(len(aug_tr.meta))), (speech, ids_where(speech, fold={1, 2, 3, 4})),
                  (esc, ids_where(esc, fold={1, 2, 3, 4}))]
    results = {'config': {'aug_engines': engines, 'kinds': args.kinds, 'pieces_sha256': P.sha,
                          'whisper_scores': f'stt-score{WHISPER_TAG}.json', 'hidden': HIDDEN, 'steps': STEPS,
                          'batch': BATCH, 'lr': LR, 'l2': L2, 'train_seed': TRAIN_SEED, 'aug_seed': AUG_SEED,
                          'pos_after': POS_AFTER, 'pseudo_half': PSEUDO_HALF, 'thr_floor': THR_FLOOR,
                          'thr_neg_q': THR_NEG_Q, 'gate_pos_q': GATE_POS_Q, 'refractory_s': REFRACTORY_S,
                          'n_aug': N_AUG, 'n_voice_aug': N_VOICE_AUG},
               'whisper_prompt': None, 'kinds': {}}
    # ---- stage 1: augmentation only (no stt-eval voice) -> where "Rehber" ends in the voices' sentences
    E, pos, neg = assemble(base_parts, {})
    print(f'ilk model (yalnız artırma): {len(pos)} olumlu, {len(neg)} olumsuz çerçeve', flush=True)
    stage1 = fit(E, pos, neg, 'mlp')
    del E
    pseudo = pseudo_align(stage1, vsets)
    va_pos = clip_scores(stage1, aug_va, ids_where(aug_va, kind='pos'))
    va_neg = clip_scores(stage1, aug_va, ids_where(aug_va, kind={'hard', 'req'}))
    print(f'  artırma doğrulama (Piper/espeak, görülmemiş parça): Rehber >=0,5 {np.mean(va_pos >= .5):.3f}, '
          f'zor negatif/istek >=0,5 {np.mean(va_neg >= .5):.3f}', flush=True)
    results['stage1'] = {'aug_val_recall@0.5': float(np.mean(va_pos >= .5)),
                         'aug_val_fa@0.5': float(np.mean(va_neg >= .5)),
                         'pseudo_end_s': {f'{v}:{i}': round(e, 3) for (v, i), e in sorted(pseudo.items())}}
    std = {v: ids_where(fs, version=set(CONDITIONS)) for v, fs in vsets.items()}
    results['stage1']['voices@0.5'] = {}
    for v, fs in vsets.items():   # an extra row: a model that never heard any stt-eval voice, fixed 0.5
        sc = clip_scores(stage1, fs, std[v])
        roles = [fs.meta[j]['role'] for j in std[v]]
        results['stage1']['voices@0.5'][v] = {
            r: frac(int(np.sum((sc >= .5) & (np.array(roles) == r))), roles.count(r)) for r in ('wake', 'other', 'ptt')}

    for kind in args.kinds:
        print(f'\n=== doğrulayıcı: {kind}', flush=True)
        R = {'folds': {}}
        for v in VOICES:
            train_voices = [u for u in VOICES if u != v]
            # inner leave-one-voice-out on the training voices only -> thresholds
            in_pos, in_neg = [], []
            for u in train_voices:
                inner = [w for w in train_voices if w != u]
                E, pos, neg = assemble(base_parts + [(vsets[w], range(len(vsets[w].meta))) for w in inner], pseudo)
                ver = fit(E, pos, neg, kind)
                del E
                sc = clip_scores(ver, vsets[u], std[u])
                roles = np.array([vsets[u].meta[j]['role'] for j in std[u]])
                in_pos += list(sc[roles == 'wake'])
                in_neg += list(sc[roles != 'wake'])
            thr, gate = choose_thresholds(np.array(in_pos), np.array(in_neg))
            E, pos, neg = assemble(base_parts + [(vsets[w], range(len(vsets[w].meta))) for w in train_voices], pseudo)
            ver = fit(E, pos, neg, kind)
            del E
            fs = vsets[v]
            sc = clip_scores(ver, fs, std[v])
            metas = [fs.meta[j] for j in std[v]]
            roles = np.array([m['role'] for m in metas])
            heard, prompt = whisper_rows(v)
            results['whisper_prompt'] = prompt
            pol = {}
            for m, s in zip(metas, sc):
                pr = policies(m, s, heard[(m['version'], m['i'])], thr, gate, bt)
                for name, got in pr.items():
                    d = pol.setdefault(name, {'woke': 0, 'route_ok': 0, 'wakes': 0, 'fa_other': 0, 'others': 0,
                                              'fa_ptt': 0, 'ptts': 0})
                    if m['role'] == 'wake':
                        d['wakes'] += 1
                        d['woke'] += got[0] != 'ignore'
                        d['route_ok'] += got == want[m['said']]
                    elif m['role'] == 'other':
                        d['others'] += 1
                        d['fa_other'] += got[0] != 'ignore'
                    else:
                        d['ptts'] += 1
                        d['fa_ptt'] += got[0] != 'ignore'
            sp5 = ids_where(speech, fold=5)
            es5 = ids_where(esc, fold=5)
            sc_sp, sc_es = clip_scores(ver, speech, sp5), clip_scores(ver, esc, es5)
            fa_stream = {'voice': stream_fa(ver, streams[v], thr), 'shared': stream_fa(ver, streams['shared'], thr)}
            per_cond = {c: {'recall': frac(int(np.sum((sc >= thr) & (roles == 'wake') & (np.array(
                [m['version'] for m in metas]) == c))), int(np.sum((roles == 'wake') & (np.array(
                    [m['version'] for m in metas]) == c))))} for c in CONDITIONS}
            R['folds'][v] = {
                'threshold': thr, 'gate_threshold': gate,
                'inner': {'pos': len(in_pos), 'neg': len(in_neg)},
                'recall': frac(int(np.sum((sc >= thr) & (roles == 'wake'))), int(np.sum(roles == 'wake'))),
                'recall_gate': frac(int(np.sum((sc >= gate) & (roles == 'wake'))), int(np.sum(roles == 'wake'))),
                'fa_other': frac(int(np.sum((sc >= thr) & (roles == 'other'))), int(np.sum(roles == 'other'))),
                'fa_ptt': frac(int(np.sum((sc >= thr) & (roles == 'ptt'))), int(np.sum(roles == 'ptt'))),
                'pass_gate_other': frac(int(np.sum((sc >= gate) & (roles != 'wake'))), int(np.sum(roles != 'wake'))),
                'fa_speech5': frac(int(np.sum(sc_sp >= thr)), len(sc_sp)),
                'fa_esc5': frac(int(np.sum(sc_es >= thr)), len(sc_es)),
                'fa_stream': fa_stream, 'per_condition': per_cond, 'policies': pol,
                'scores': [{'i': m['i'], 'cond': m['version'], 'role': m['role'], 'score': round(float(s), 4)}
                           for m, s in zip(metas, sc)]}
            f = R['folds'][v]
            print(f"{v:16s} eşik {thr:.3f} kapı {gate:.3f} | Rehber {fmt(f['recall'])} | başka konuşma "
                  f"{fmt(f['fa_other'])} | bas-konuş {fmt(f['fa_ptt'])} | cümle(k5) {fmt(f['fa_speech5'])} | "
                  f"ESC(k5) {fmt(f['fa_esc5'])}", flush=True)
        R['pooled'] = pooled(R['folds'])
        results['kinds'][kind] = R
        report(kind, R)
    results['seconds'] = round(time.perf_counter() - t_all, 1)
    out = DATA / f'results{args.tag}.json'
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n-> {out} ({results["seconds"]:.0f} sn)')


def pooled(folds):
    def add(key):
        k = sum(f[key]['k'] for f in folds.values())
        n = sum(f[key]['n'] for f in folds.values())
        return frac(k, n)
    out = {key: add(key) for key in ('recall', 'recall_gate', 'fa_other', 'fa_ptt', 'pass_gate_other',
                                     'fa_speech5', 'fa_esc5')}
    for part in ('voice', 'shared'):
        trig = sum(f['fa_stream'][part]['triggers'] for f in folds.values())
        hours = sum(f['fa_stream'][part]['hours'] for f in folds.values())
        lo, hi = poisson_ci(trig)
        out[f'fa_per_hour_{part}'] = {'triggers': trig, 'hours': hours, 'rate': trig / hours, 'lo': lo / hours,
                                      'hi': hi / hours}
    trig = sum(f['fa_stream'][p]['triggers'] for f in folds.values() for p in ('voice', 'shared'))
    hours = sum(f['fa_stream'][p]['hours'] for f in folds.values() for p in ('voice', 'shared'))
    lo, hi = poisson_ci(trig)
    out['fa_per_hour_all'] = {'triggers': trig, 'hours': hours, 'rate': trig / hours, 'lo': lo / hours,
                              'hi': hi / hours}
    pol = {}
    for f in folds.values():
        for name, d in f['policies'].items():
            acc = pol.setdefault(name, {})
            for k2, val in d.items():
                acc[k2] = acc.get(k2, 0) + val
    out['policies'] = {name: {'woke': frac(d['woke'], d['wakes']), 'route_ok': frac(d['route_ok'], d['wakes']),
                              'fa_other': frac(d['fa_other'], d['others']), 'fa_ptt': frac(d['fa_ptt'], d['ptts'])}
                       for name, d in pol.items()}
    per_cond = {}
    for c in CONDITIONS:
        k = sum(f['per_condition'][c]['recall']['k'] for f in folds.values())
        n = sum(f['per_condition'][c]['recall']['n'] for f in folds.values())
        per_cond[c] = frac(k, n)
    out['recall_per_condition'] = per_cond
    return out


def report(kind, R):
    p = R['pooled']
    print(f"TOPLAM ({kind}) Rehber {fmt(p['recall'])} | başka konuşma {fmt(p['fa_other'])} | bas-konuş "
          f"{fmt(p['fa_ptt'])} | cümle(k5) {fmt(p['fa_speech5'])} | ESC(k5) {fmt(p['fa_esc5'])}")
    for part in ('voice', 'shared', 'all'):
        h = p[f'fa_per_hour_{part}']
        print(f"  yanlış uyanma/saat ({part}): {h['triggers']} / {h['hours']:.2f} sa = {h['rate']:.2f} "
              f"[{h['lo']:.2f}-{h['hi']:.2f}]")
    print('  koşula göre Rehber: ' + ', '.join(f"{c} {fmt(f)}" for c, f in p['recall_per_condition'].items()))
    print(f"  kapı eşiğinde: Rehber {fmt(p['recall_gate'])}, Whisper'a giden başka söz {fmt(p['pass_gate_other'])}")
    for name, d in p['policies'].items():
        print(f"  {name:12s} uyandı {fmt(d['woke'])} | doğru iş {fmt(d['route_ok'])} | başka konuşma "
              f"{fmt(d['fa_other'])} | bas-konuş {fmt(d['fa_ptt'])}")


# ============================================================================================ final model
def cmd_train(args):
    res = json.loads((DATA / f'results{args.tag}.json').read_text(encoding='utf-8'))
    kind = args.kind
    folds = res['kinds'][kind]['folds']
    oof_pos = np.array([s['score'] for f in folds.values() for s in f['scores'] if s['role'] == 'wake'])
    oof_neg = np.array([s['score'] for f in folds.values() for s in f['scores'] if s['role'] != 'wake'])
    thr, gate = choose_thresholds(oof_pos, oof_neg)
    engines = tuple(res['config']['aug_engines'])
    P = Pieces(engines)
    with ProcessPoolExecutor(max_workers=args.jobs, initializer=_init_worker) as pool:
        aug_tr = aug_set(P, 'train', pool)
        speech, esc = speech_set(pool), esc_set(pool)
        vsets = {v: voice_set(v, pool) for v in VOICES}
    base_parts = [(aug_tr, range(len(aug_tr.meta))), (speech, ids_where(speech, fold={1, 2, 3, 4})),
                  (esc, ids_where(esc, fold={1, 2, 3, 4}))]
    E, pos, neg = assemble(base_parts, {})
    stage1 = fit(E, pos, neg, 'mlp')
    pseudo = pseudo_align(stage1, vsets)
    E, pos, neg = assemble(base_parts + [(vsets[v], range(len(vsets[v].meta))) for v in VOICES], pseudo)
    meta = {'trained': 'scripts/tests/eval_wake_word.py train', 'kind': kind, 'voices': list(VOICES),
            'aug_engines': list(engines), 'pieces_sha256': P.sha, 'train_seed': TRAIN_SEED, 'aug_seed': AUG_SEED,
            'steps': STEPS, 'hidden': HIDDEN, 'pos_frames': int(len(pos)), 'neg_frames': int(len(neg)),
            'threshold_rule': f'max({THR_FLOOR}, q{THR_NEG_Q} of leave-one-voice-out non-wake scores)',
            'gate_rule': f'min(threshold, q{GATE_POS_Q} of leave-one-voice-out wake scores)',
            'feature_sha256': ww.FEATURE_SHA256, 'data': 'synthetic only (Piper dfki, espeak-ng, MMS, Chatterbox '
            'stt-eval sentences; tts-speech-tr folds 1-4; ESC-50 folds 1-4)'}
    ver = fit(E, pos, neg, kind, meta=meta)
    ver.threshold, ver.gate_threshold, ver.refractory_s = thr, gate, REFRACTORY_S
    out = Path(args.out)
    ver.save(out)
    print(f'{kind}: eşik {thr:.3f}, kapı {gate:.3f}, {len(pos)} olumlu / {len(neg)} olumsuz çerçeve -> {out} '
          f'({out.stat().st_size / 1024:.0f} KiB), sha256 {sha256_file(out)[:16]}')


# ============================================================================================ CPU cost
def cmd_bench(args):
    import resource
    det = ww.WakeWordDetector(threads=1)
    rng = np.random.default_rng(0)
    secs = args.seconds
    x = (colored(secs * RATE, rng, 'pink') * 0.05).astype(np.float32)
    frame = int(0.02 * RATE)            # the page's 20 ms frames
    det.reset()
    c0, t0 = time.process_time(), time.perf_counter()
    n = 0
    for i in range(0, len(x), frame):
        n += len(det.process(x[i:i + frame]))
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    print(f'akışlı (1 iş parçacığı, 20 ms çerçeve): {secs} sn ses, {n} puan, duvar {wall:.2f} sn '
          f'(RTF {wall / secs:.4f}), işlemci {cpu:.2f} sn ({1000 * cpu / n:.2f} ms / 80 ms adım)')
    u = (colored(int(2.5 * 48000), rng, 'pink') * 0.05).astype(np.float32)
    det.detect(u, 48000)
    ts = []
    for _ in range(20):
        c0 = time.process_time()
        det.detect(u, 48000)
        ts.append(time.process_time() - c0)
    print(f'toplu: 2,5 sn söz (48 kHz, önüne 2 sn sessizlik): işlemci {1000 * np.median(ts):.1f} ms (ortanca), '
          f'{1000 * np.max(ts):.1f} ms en çok')
    print(f'en yüksek bellek (süreç): {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MiB')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('synth', help='Piper + espeak parçalarını üret (bir kez; Piper belirlenimli değil)')
    s.set_defaults(func=cmd_synth)
    e = sub.add_parser('eval', help='bir-sesi-dışarıda-bırak ölçümü')
    e.add_argument('--kinds', nargs='+', default=['mlp', 'logreg'], choices=['mlp', 'logreg'])
    e.add_argument('--aug', default='piper,espeak', help='artırma motorları: piper,espeak ya da piper')
    e.add_argument('--jobs', type=int, default=6)
    e.add_argument('--tag', default='', help='sonuç dosyası eki: results<tag>.json (--tag=-x biçiminde)')
    e.set_defaults(func=cmd_eval)
    t = sub.add_parser('train', help='4 sesin hepsiyle son doğrulayıcı')
    t.add_argument('--kind', default='mlp', choices=['mlp', 'logreg'])
    t.add_argument('--tag', default='')
    t.add_argument('--jobs', type=int, default=6)
    t.add_argument('--out', default=str(ww.MODELS_DIR / ww.VERIFIER_FILE))
    t.set_defaults(func=cmd_train)
    b = sub.add_parser('bench', help='işlemci maliyeti')
    b.add_argument('--seconds', type=int, default=60)
    b.set_defaults(func=cmd_bench)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
