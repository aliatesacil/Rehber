"""Ses son işlemesi (mastering): TTS çıktısını küçük hoparlörde ve kulaklıkta net, eşit yükseklikte ve tıklamasız yapar.

Sıra: DC'yi sil -> 80 Hz altını kes (uğultu, küçük hoparlörü zorlayan bas) -> konuşma netliği için 2-4 kHz'e hafif
(+2,5 dB) yükseltme -> baştaki/sondaki sessizliği kırp (60 ms pay) -> 8 ms yumuşak giriş/çıkış (tık yok) ->
konuşulan bölümlerin (en yüksek kareden 20 dB içindekiler) RMS'ini -19 dBFS'e getir -> tepe -1,5 dBFS'i aşarsa yumuşak sınırla.

stretch(): konuşma hızı ayarı olmayan sesler (Chatterbox) için perdeyi bozmadan yavaşlatma / hızlandırma.

Filtreler frekans alanında (rfft) sıfır fazlıdır; yalnız numpy gerekir. Girdi ve çıktı 16 bit PCM WAV baytlarıdır
(örnekleme hızı korunur). Testler: tests/service/voice_master_test.py.
"""
import io
import wave

import numpy as np

TARGET_RMS_DBFS = -19.0
PEAK_DBFS = -1.5
HIGHPASS_HZ = 80.0
PRESENCE_HZ = (2000.0, 4000.0)
PRESENCE_DB = 2.5
SILENCE_BELOW_PEAK_DB = 40.0   # a frame this far under the loudest one is silence (trimmed at the edges)
SILENCE_FLOOR_DBFS = -70.0
LOUD_BELOW_PEAK_DB = 20.0      # frames within this of the loudest one set the level
PAD_S = 0.06
FADE_S = 0.008


def read_wav(data):
    with wave.open(io.BytesIO(data), 'rb') as w:
        sr, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if width != 2:
        raise ValueError('16-bit PCM expected')
    x = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def write_wav(x, sr):
    pcm = (np.clip(x, -1.0, 1.0) * 32767.0).round().astype('<i2')
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def _eq(x, sr):
    """Zero-phase high-pass + presence bell in the frequency domain."""
    n = len(x)
    if n < 64:
        return x
    size = 1 << int(np.ceil(np.log2(n + int(0.05 * sr))))   # pad: no wrap-around ringing
    spec = np.fft.rfft(x, size)
    f = np.fft.rfftfreq(size, 1.0 / sr)
    # 2nd-order-like high-pass magnitude: (f/fc)^2 / sqrt(1 + (f/fc)^4)
    r = (f / HIGHPASS_HZ) ** 2
    gain = r / np.sqrt(1.0 + r * r)
    # Smooth presence bell: raised cosine on a log-frequency axis. Half of PRESENCE_DB at the two corner frequencies,
    # zero one octave from the centre: the server's `equalizer=f=3000:t=o:w=1:g=2.5` within 0.4 dB (tts.py). Halving
    # `half` (proposed 20 Dec 2026) would leave no lift at 2 and 4 kHz at all, so it stays.
    lo, hi = PRESENCE_HZ
    with np.errstate(divide='ignore'):
        lf = np.log(np.maximum(f, 1.0))
    centre, half = (np.log(lo) + np.log(hi)) / 2.0, (np.log(hi) - np.log(lo))
    w = np.clip(1.0 - np.abs(lf - centre) / half, 0.0, 1.0)
    gain *= 10.0 ** (PRESENCE_DB * (0.5 - 0.5 * np.cos(np.pi * w)) / 20.0)
    return np.fft.irfft(spec * gain, size)[:n]


STRETCH_FRAME_S = 0.04
STRETCH_SEARCH_S = 0.01


def stretch(x, sr, factor):
    """Time-scale by `factor` (> 1 slower, longer) at the same pitch: WSOLA. Each 40 ms frame is taken where it
    continues the previous one best (within 10 ms), so voiced speech keeps its period."""
    x = np.asarray(x, dtype=np.float64)
    factor = min(1.6, max(0.6, float(factor)))
    size = 2 * int(STRETCH_FRAME_S * sr / 2)
    hop, search = size // 2, int(STRETCH_SEARCH_S * sr)
    if abs(factor - 1.0) < 0.02 or len(x) < 2 * size:
        return x
    window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(size) / size)      # 50 % overlap adds up to 1
    padded = np.concatenate([np.zeros(hop), x, np.zeros(2 * size + search)])
    frames = int(np.ceil(len(x) * factor / hop)) + 1
    out = np.zeros((frames + 1) * hop)
    at = 0
    for i in range(frames):
        if i:
            wanted = padded[at + hop:at + hop + size]          # what would follow without any stretching
            start = max(0, min(int(round(i * hop / factor)) - search, len(padded) - size - 2 * search))
            region = padded[start:start + size + 2 * search]
            energy = np.convolve(region ** 2, np.ones(size), 'valid')
            at = start + int(np.argmax(np.correlate(region, wanted, 'valid') / np.sqrt(energy + 1e-9)))
        out[i * hop:i * hop + size] += window * padded[at:at + size]
    return out[hop:hop + int(len(x) * factor)]


def _frame_db(x, sr, win_s=0.02):
    hop = max(1, int(win_s * sr))
    frames = len(x) // hop
    if frames == 0:
        return np.array([-120.0]), hop
    e = (x[:frames * hop].reshape(frames, hop) ** 2).mean(axis=1)
    return 10.0 * np.log10(e + 1e-12), hop


def master(x, sr):
    """float mono -> float mono, same rate."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) == 0:
        return x
    x = x - x.mean()
    x = _eq(x, sr)
    db, hop = _frame_db(x, sr)
    if db.max() < SILENCE_FLOOR_DBFS:
        return np.zeros(0)
    voiced = np.nonzero(db > max(db.max() - SILENCE_BELOW_PEAK_DB, SILENCE_FLOOR_DBFS))[0]
    pad = int(PAD_S * sr)
    start = max(0, voiced[0] * hop - pad)
    end = min(len(x), (voiced[-1] + 1) * hop + pad)
    x = x[start:end].copy()
    fade = min(int(FADE_S * sr), len(x) // 2)
    if fade > 0:
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade))
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
    # Loudness on the voiced frames only (pauses do not pull the level down).
    db, hop = _frame_db(x, sr)
    loud = db[db > db.max() - LOUD_BELOW_PEAK_DB]
    if len(loud):
        rms_db = 10.0 * np.log10(np.mean(10.0 ** (loud / 10.0)))
        x *= 10.0 ** ((TARGET_RMS_DBFS - rms_db) / 20.0)
    # Soft limiter: linear below the knee, smooth tanh approach to the ceiling above it.
    ceiling = 10.0 ** (PEAK_DBFS / 20.0)
    knee = 0.8 * ceiling
    over = np.abs(x) > knee
    if over.any():
        s = np.sign(x[over])
        excess = np.abs(x[over]) - knee
        x[over] = s * (knee + (ceiling - knee) * np.tanh(excess / (ceiling - knee)))
    return x


def master_wav_bytes(data):
    """16-bit PCM WAV bytes -> mastered 16-bit PCM WAV bytes (same sample rate)."""
    x, sr = read_wav(data)
    return write_wav(master(x, sr), sr)
