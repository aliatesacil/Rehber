#!/usr/bin/env python3
"""Yapay siren ve korna: sınıflandırıcının eğitimine katılır (sound_model_train.py --synth N, 24 Aralık 2026).

ESC-50'de sınıf başına yalnız 40 kayıt var; bir bölünmenin eğitiminde 24 siren kalıyor. Buradaki sesler hesapla üretilir
(kayıt ya da indirilen veri değildir): inip çıkan, hızlı titreyen ve iki tonlu sirenler; bir ya da iki sesli kornalar.
Oda yankısı, gürültü ve düzey rastgeledir. Doğrulama ve test katlarına hiç girmez.
"""
import numpy as np

RATE = 16000
SECONDS = 5


def _harmonics(phase, power, count):
    h = np.arange(1, count + 1)
    return (np.sin(np.outer(h, phase)) * (1 / h ** power)[:, None]).sum(0)


def _room(rng, x):
    n = int(rng.uniform(.15, 1.2) * RATE)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n) * rng.uniform(.02, .12)
    ir[0] = 1
    m = len(x) + n
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]


def _noise(rng, n):
    f = np.fft.rfftfreq(n, 1 / RATE)
    y = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / np.maximum(f, 40) ** rng.uniform(.3, 1.2), n)
    return y / y.std()


def _finish(rng, x):
    """Room, noise 5-30 dB below, peak 0-12 dB below full scale, int16."""
    x = _room(rng, x) if rng.random() < .8 else x
    x = x / (np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2)) + 1e-9)
    x = x + _noise(rng, len(x)) * 10 ** (-rng.uniform(5, 30) / 20)
    return np.clip(x / np.abs(x).max() * 10 ** (-rng.uniform(0, 12) / 20) * 32767, -32768, 32767).astype(np.int16)


def siren(rng):
    n = SECONDS * RATE
    t = np.arange(n) / RATE
    lo = rng.uniform(380, 750)
    hi = lo * rng.uniform(1.6, 3.0)
    kind = rng.choice(['wail', 'yelp', 'hilo', 'mix'], p=[.4, .25, .25, .1])

    def sweep(period):
        u = (t / period + rng.random()) % 1
        up = rng.uniform(.3, .7)
        tri = np.where(u < up, u / up, (1 - u) / (1 - up))
        s = tri if rng.random() < .5 else .5 - .5 * np.cos(np.pi * tri)
        return lo * (hi / lo) ** s

    if kind == 'wail':
        f = sweep(rng.uniform(1.8, 9))
    elif kind == 'yelp':
        f = sweep(rng.uniform(.18, .5))
    elif kind == 'hilo':
        a = rng.uniform(400, 950)
        f = np.where((t / rng.uniform(.35, .9) + rng.random()) % 2 < 1, a, a * rng.uniform(1.15, 1.5))
    else:
        f = np.where(t < rng.uniform(1.5, 3.5), sweep(rng.uniform(2, 6)), sweep(rng.uniform(.2, .45)))
    f = f * (1 + np.linspace(1, -1, n) * rng.uniform(-.05, .05))   # passing by
    phase = 2 * np.pi * np.cumsum(f) / RATE
    x = np.tanh(_harmonics(phase, rng.uniform(.6, 2.2), int(rng.integers(2, 9))) * rng.uniform(.5, 3))
    return _finish(rng, x * 10 ** (np.linspace(rng.uniform(-12, 0), rng.uniform(-12, 0), n) / 20))


def horn(rng):
    n = SECONDS * RATE
    x = np.zeros(n)
    a = rng.uniform(290, 560)
    notes = [a] + ([a * rng.uniform(1.18, 1.3)] if rng.random() < .8 else []) + ([a * 1.5] if rng.random() < .15 else [])
    power, count = rng.uniform(.3, 1.3), int(rng.integers(6, 16))
    at = rng.uniform(0, .8)
    for _ in range(int(rng.integers(1, 5))):
        d = rng.uniform(.12, 2.0)
        i = int(at * RATE)
        m = min(int(d * RATE), n - i)
        if m < 800:
            break
        t = np.arange(m) / RATE
        y = np.tanh(sum(_harmonics(2 * np.pi * f * t + rng.uniform(0, 6), power, count) for f in notes) * rng.uniform(.3, 1.5))
        edge = np.minimum(t / rng.uniform(.008, .04), (t[-1] - t) / rng.uniform(.02, .08) + 1e-3)
        x[i:i + m] += y * np.minimum(1, edge)
        at += d + rng.uniform(.08, .6)
        if at > 4.6:
            break
    return _finish(rng, x)


MAKERS = {'Siren': siren, 'CarHorn': horn}
