#!/usr/bin/env python3
"""Tuş basılı değilken saat sözün bittiğini anlıyor mu? (firmware/sensors/SpeechEnd.h)

Kayıtlı yapay Türkçe sesler (.tools/datasets/stt-eval: Piper, MMS, Chatterbox) sessiz odaya, pembe gürültüye ve ESC-50
sokak seslerine (motor, korna, yağmur, rüzgâr, ayak sesi, kuş) karıştırılır; bileklik kodunun kendisi çalışır.
Ölçülenler: söz tam mı alındı (son sözcükten önce kesilmedi), bitişten kaç saniye sonra gönderildi, kimse
konuşmadığında kayıt gönderilmeden atıldı mı. Yapay ses ve karıştırılmış gürültü: gerçek bilekte ölçülmedi.

  .tools/placement-python/bin/python scripts/tests/eval_speech_end.py --seed 1
"""
import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import eval_stt_turkish as stt

ROOT = Path(__file__).resolve().parents[2]
SETS = ('piper-dfki', 'mms', 'chatterbox')
STREET = ('engine', 'car_horn', 'rain', 'wind', 'footsteps', 'chirping_birds', 'train', 'siren')
RATE, FRAME = 16000, 320


def resample(x, sr):
    n = int(len(x) * RATE / sr)
    return np.interp(np.arange(n) * sr / RATE, np.arange(len(x)), x).astype(np.float32)


def voices():
    for name in SETS:
        base = ROOT / '.tools/datasets/stt-eval' / name
        for item in json.loads((base / 'manifest.json').read_text(encoding='utf-8'))['items']:
            x = resample(*stt.read_any(base / Path(item['wav']).name))
            loud = np.flatnonzero(np.abs(x) > 0.03 * np.max(np.abs(x)))
            yield name, item['said'], x[loud[0]:loud[-1]] / (np.sqrt(np.mean(x[loud[0]:loud[-1]] ** 2)) + 1e-9)


def high_pass(x, hz=120.0):
    """Kayıt yolundaki süzgecin (SpeechConditioner, 120 Hz) tek kutuplu benzeri."""
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(np.fft.rfft(x) * (1j * f / (hz + 1j * f)), len(x))


def street_clips():
    base = ROOT / '.tools/datasets/esc50'
    meta = next((base / 'meta').glob('*.csv'))
    out = []
    for row in csv.DictReader(meta.open(encoding='utf-8')):
        path = base / 'pcm16k/kaiser80-v1' / (Path(row['filename']).stem + '.s16')
        if row['category'] in STREET:
            x = np.fromfile(path, dtype='<i2').astype(np.float32) / 32768
            if np.sqrt(np.mean(x ** 2)) > 1e-3:
                out.append(x / np.sqrt(np.mean(x ** 2)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    talk, street = list(voices()), street_clips()
    total = 13 * RATE
    conditions = [('sessiz oda', None, 35), ('hışırtı, 10 dB', 'pink', 10), ('sokak, 15 dB', 'street', 15),
                  ('sokak, 10 dB', 'street', 10), ('sokak, 5 dB', 'street', 5)]
    rows, lines = [], []
    for label, kind, snr in conditions:
        for i in range(len(talk) * 2):   # second half: nobody speaks
            name, said, x = talk[i % len(talk)]
            spoken = i < len(talk)
            if kind == 'street':
                clip = street[int(rng.integers(len(street)))]
                noise = np.tile(clip, total // len(clip) + 2)[int(rng.integers(len(clip))):][:total]
            else:
                noise = stt.pink(total, rng)
            y = noise * 10 ** (-snr / 20)
            start = int(rng.uniform(0.1, 1.5) * RATE)
            end = start + len(x)
            if spoken:
                y = y.copy()
                y[start:end] += x[:total - start]
            y = np.clip(y * 32768 * 10 ** (rng.uniform(-32, -20) / 20), -32768, 32767)
            lines.append(' '.join(str(int(v)) for v in np.abs(high_pass(y)[:total // FRAME * FRAME]).reshape(-1, FRAME).mean(axis=1)))
            rows.append((label, name, said, spoken, end / RATE))
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / 'se'
        subprocess.run(['g++', '-std=c++17', '-O2', '-I', str(ROOT), str(ROOT / 'tests/media/speech_end_benchmark.cpp'),
                        '-o', str(exe)], check=True)
        out = subprocess.run([str(exe)], input='\n'.join(lines) + '\n', capture_output=True, text=True, check=True)
    got = [tuple(map(int, line.split())) for line in out.stdout.splitlines()]
    print(f'Tohum {a.seed}: {len(talk)} söz, {len(street)} sokak kaydı\n'
          f'{"":16} {"tam alınan":>12} {"erken kesilen":>14} {"duyulmayan":>11} {"gönderme (sn)":>14} | '
          f'{"kimse yokken gönderilen":>24}')
    for label, *_ in conditions:
        whole = cut = missed = sent = quiet = 0
        waits = []
        for (lab, name, said, spoken, end), (state, ms) in zip(rows, got):
            if lab != label:
                continue
            if not spoken:
                quiet += 1
                sent += state == 2
            elif state != 2:
                missed += 1
            elif ms / 1000 < end - 0.05:
                cut += 1
            else:
                whole += 1
                waits.append(ms / 1000 - end)
        print(f'{label:16} {whole:>8}/{whole + cut + missed:<3} {cut:>14} {missed:>11} '
              f'{np.median(waits) if waits else 0:>7.1f} ({max(waits, default=0):.1f}) | {sent:>20}/{quiet}')


if __name__ == '__main__':
    main()
