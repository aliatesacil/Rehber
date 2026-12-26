"""Shared constants and data access for the on-device sound classifier (sound_model_*.py).

Data (never committed; .tools/ is git-ignored):
  .tools/datasets/esc50/            ESC-50 (Piczak 2015, CC BY-NC 3.0) + 16 kHz cache (pcm16k/kaiser80-v1)
  .tools/datasets/tts-speech-tr/    Turkish TTS speech negatives (sound_model_speech.py)
  .tools/datasets/sound-models/     trained models, per-fold outputs
  .tools/datasets/esc50/reports/    evaluation reports
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ESC50 = ROOT / '.tools/datasets/esc50'
SPEECH = ROOT / '.tools/datasets/tts-speech-tr'
MODELS = ROOT / '.tools/datasets/sound-models'
REPORTS = ESC50 / 'reports'
RESAMPLER_TAG = 'kaiser80-v1'

sys.path.insert(0, str(ROOT / 'scripts/tests'))
sys.path.insert(0, str(ROOT / 'scripts/firmware'))

# Model output index -> name, SoundAlert enum value (firmware/sensors/SoundAlertDetector.h).
LABELS = ['Other', 'DoorKnock', 'Cough', 'BabyCry', 'Dog', 'Cat', 'WaterRunning', 'Beep', 'GlassBreak',
          'Siren', 'CarHorn']
ALERT_VALUE = {'DoorKnock': 6, 'Cough': 7, 'BabyCry': 8, 'Dog': 9, 'Cat': 10, 'WaterRunning': 11, 'Beep': 12,
               'GlassBreak': 5, 'Siren': 2, 'CarHorn': 3}
# ESC-50 category -> label. Everything else is Other.
# water_drops stays Other: sparse drips are click trains (keyboard, clock tick, rain on a sill), not a tap
# left running; mapping them would teach "click train = water". toilet_flush, rain, sea_waves also stay
# Other (their WaterRunning alerts are reported as false alarms, class by class).
ESC_TO_LABEL = {
    'door_wood_knock': 'DoorKnock', 'coughing': 'Cough', 'crying_baby': 'BabyCry', 'dog': 'Dog', 'cat': 'Cat',
    'pouring_water': 'WaterRunning', 'clock_alarm': 'Beep', 'glass_breaking': 'GlassBreak', 'siren': 'Siren',
    'car_horn': 'CarHorn',
}
# Steady backgrounds mixed under training clips (always from the training folds of a split).
AMBIENT = ['rain', 'wind', 'engine', 'train', 'crackling_fire', 'sea_waves', 'airplane', 'helicopter',
           'vacuum_cleaner', 'washing_machine', 'insects']
# Robustness backgrounds used at test time (from the test fold), as in eval_glass_break.py.
ROBUST_NOISE = ['engine', 'train', 'rain']

FRAME = 320
WINDOW_FRAMES = 50      # 1.0 s of context
CLASSIFY_EVERY = 25     # a window every 0.5 s
COOLDOWN_S = {'DoorKnock': 10, 'Cough': 30, 'BabyCry': 30, 'Dog': 30, 'Cat': 30, 'WaterRunning': 60, 'Beep': 30,
              'GlassBreak': 20, 'Siren': 15, 'CarHorn': 4}


def label_of(category):
    return LABELS.index(ESC_TO_LABEL.get(category, 'Other'))


def read_meta(data=ESC50):
    with open(data / 'meta' / 'esc50.csv', newline='') as f:
        return [dict(r, fold=int(r['fold'])) for r in csv.DictReader(f)]


def cache_path(name, data=ESC50):
    return data / 'pcm16k' / RESAMPLER_TAG / (Path(name).stem + '.s16')


def load_s16(path):
    return np.fromfile(path, dtype='<i2')


def ensure_esc50_cache(rows, jobs=8):
    import eval_glass_break as egb
    egb.ensure_cache(ESC50, [r['filename'] for r in rows], jobs)


def read_speech_manifest(root=SPEECH):
    with open(root / 'manifest.csv', newline='') as f:
        return [dict(r, fold=int(r['fold'])) for r in csv.DictReader(f)]


# ------------------------------------------------------------------ generic polyphase resampler

def design_resampler(fs_in, up, down, passband=7200.0, stopband=8000.0, atten=80.0):
    fs_up = fs_in * up
    fc = 0.5 * (passband + stopband)
    beta = 0.1102 * (atten - 8.7)
    n_taps = int(math.ceil((atten - 8.0) / (2.285 * 2.0 * math.pi * (stopband - passband) / fs_up)))
    tpp = int(math.ceil(n_taps / up))
    length = tpp * up - 1
    n = np.arange(length) - (length - 1) / 2.0
    h = (2.0 * fc / fs_up) * np.sinc(2.0 * fc / fs_up * n) * np.kaiser(length, beta) * up
    h = np.concatenate([h, [0.0]])
    return h.reshape(tpp, up).T.astype(np.float64), (length - 1) // 2


def resample(x, poly_delay, up, down):
    poly, delay = poly_delay
    taps = poly.shape[1]
    n_out = (len(x) * up + down - 1) // down
    pad = taps + 2
    xp = np.concatenate([np.zeros(pad), np.asarray(x, dtype=np.float64), np.zeros(pad + delay // up + 2)])
    out = np.empty(n_out)
    idx = np.arange(taps)
    for start in range(0, n_out, 4000):
        m = np.arange(start, min(n_out, start + 4000))
        t = m * down + delay
        k0 = t // up
        p = t - k0 * up
        out[start:start + len(m)] = np.einsum('ij,ij->i', xp[(k0 + pad)[:, None] - idx[None, :]], poly[p])
    return out


# ------------------------------------------------------------------ statistics

def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 1.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_upper(k, conf=0.95):
    def cdf(lam):
        term = total = math.exp(-lam)
        for i in range(1, k + 1):
            term *= lam / i
            total += term
        return total
    lo, hi = 0.0, 10.0 + 10.0 * k
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if cdf(mid) > 1.0 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def active_power(x):
    """Mean power of the 20 ms frames within 20 dB of the loudest one (the event, not the silence)."""
    x = np.asarray(x, dtype=np.float64)
    n = len(x) // FRAME
    if n == 0:
        return 0.0
    p = np.mean(x[:n * FRAME].reshape(n, FRAME) ** 2, axis=1)
    if p.max() <= 0:
        return 0.0
    return float(np.mean(p[p >= p.max() * 0.01]))
