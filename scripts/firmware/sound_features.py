"""numpy twin of firmware/sensors/LogMel.h (same constants, same math, float64).

The C++ header is the reference for the device; this module is what training and evaluation use.
Their agreement is checked by tests/media/sound_recognizer_test.cpp against the fixture written by
`sound_model_export.py --fixtures` (tests/media/sound_logmel_fixture.h).

Streaming semantics: the C++ object starts with 512 zero samples of history and every push of a
320-sample hop yields the frame made of the last 512 samples. `logmel()` reproduces this on a whole
signal by prepending 192 zeros.
"""
import numpy as np

SR = 16000
HOP = 320
WIN = 512
BINS = WIN // 2 + 1
MELS = 40
FMIN = 60.0
FMAX = 7000.0
LOG_FLOOR = 1e-5
PAD = WIN - HOP  # 192


def hz_to_mel(hz):
    return 2595.0 * np.log10(1.0 + np.asarray(hz, dtype=np.float64) / 700.0)


def mel_to_hz(mel):
    return 700.0 * (10.0 ** (np.asarray(mel, dtype=np.float64) / 2595.0) - 1.0)


def hann():
    n = np.arange(WIN)
    return 0.5 - 0.5 * np.cos(2.0 * np.pi * n / WIN)


def mel_matrix():
    """(BINS, MELS) weights; bin k lies on the rising edge of band j and the falling edge of j-1."""
    edge = mel_to_hz(hz_to_mel(FMIN) + (hz_to_mel(FMAX) - hz_to_mel(FMIN)) * np.arange(MELS + 2) / (MELS + 1))
    m = np.zeros((BINS, MELS))
    for k in range(BINS):
        f = k * SR / WIN
        for j in range(MELS + 1):
            if edge[j] <= f < edge[j + 1]:
                t = (f - edge[j]) / (edge[j + 1] - edge[j])
                if j < MELS:
                    m[k, j] += t
                if j >= 1:
                    m[k, j - 1] += 1.0 - t
                break
    return m


_HANN = hann()
_MEL = mel_matrix()


def frames_of(pcm):
    """Analysis frames (n_hops, 512) of int16-valued samples, as the C++ stream sees them."""
    x = np.asarray(pcm, dtype=np.float64) / 32768.0
    n = len(x) // HOP
    xp = np.concatenate([np.zeros(PAD), x[:n * HOP]])
    idx = np.arange(n)[:, None] * HOP + np.arange(WIN)[None, :]
    return xp[idx]


def logmel(pcm):
    """Log-mel features (n_hops, 40) of an int16-valued signal fed from a fresh LogMel."""
    fr = frames_of(pcm)
    if not len(fr):
        return np.zeros((0, MELS))
    spec = np.fft.rfft(fr * _HANN[None, :], axis=1)
    p = spec.real ** 2 + spec.imag ** 2
    return np.log(p @ _MEL + LOG_FLOOR)


def logmel_frames(frames512):
    """Log-mel of explicit 512-sample frames (already scaled to [-1, 1))."""
    spec = np.fft.rfft(np.asarray(frames512, dtype=np.float64) * _HANN[None, :], axis=1)
    return np.log((spec.real ** 2 + spec.imag ** 2) @ _MEL + LOG_FLOOR)


# ------------------------------------------------------------------ deterministic test signals
# Integer-only generators, mirrored in tests/media/sound_recognizer_test.cpp (bit-identical int16).

def lcg_signal(kind, n_hops, seed):
    """kind 0: 4 hops of silence, then LCG noise whose level steps up every hop;
    kind 1: integer triangle wave (period 16 samples, 1 kHz, +-12800) plus low LCG noise;
    kind 2: very quiet LCG noise (+-8 LSB), exercising the log floor."""
    n = n_hops * HOP
    out = np.zeros(n, dtype=np.int64)
    s = seed & 0xFFFFFFFF
    for i in range(n):
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        r = (s >> 16) - 32768  # -32768 .. 32767
        h = i // HOP
        if kind == 0:
            v = 0 if h < 4 else (r >> (9 - min(h - 4, 8)))
        elif kind == 1:
            ph = i % 16
            tri = ph * 16 - 64 if ph < 8 else 192 - ph * 16
            v = tri * 200 + (r >> 9)
        else:
            v = r >> 12
        out[i] = max(-32768, min(32767, v))
    return out.astype(np.int16)


def lcg_mel_window(seed, t=50, f=MELS):
    """Pseudo-random log-mel window with exactly representable values (multiples of 1/128 in [-16, 16))."""
    s = seed & 0xFFFFFFFF
    out = np.zeros(t * f, dtype=np.float32)
    for i in range(t * f):
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        out[i] = np.float32(((s >> 20) - 2048) / 128.0)
    return out.reshape(t, f)
