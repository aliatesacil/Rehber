#!/usr/bin/env python3
"""Telefonun "Kol hareketi kaydı" ekranıyla alınan gerçek kol kayıtlarını saatin kendi kodundan geçirir.

ArmGesture.h eşikleri yapay kolla kondu. Bu araç, istenen harekette komutun tanınıp tanınmadığını, istenmeyen harekette
boşuna komut verilip verilmediğini ve insanın bileğini gerçekte ne hızla, ne kadar çevirdiğini yazar. Eşikleri kendisi
değiştirmez. Eşik değişirse yeni eşik, ayarda kullanılmamış kayıtlarla ölçülmelidir.

  .tools/placement-python/bin/python scripts/tests/eval_arm_recordings.py kol-*.csv
"""
import argparse
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
NAMES = {'cevir-asagi': 'Kol aşağıda çift çevirme', 'cevir-yukari': 'Kol yukarıda çevir ve bekle',
         'cevir-yuruyus': 'Yürürken çift çevirme', 'kapak': 'Kapak açma', 'kulak': 'Eli kulağa götürme'}
WINDOW_S = 6.0          # hareket sesten sonra bu süre içinde beklenir
HOLE_S = 0.2


@dataclass
class Mark:
    motion: str
    t: float


@dataclass
class Recording:
    head: dict
    acc: np.ndarray     # s, mg x3
    gyro: np.ndarray    # s, derece/s x3
    marks: list
    end: float


@dataclass
class Result:
    asked: dict = field(default_factory=dict)    # hareket: [tanınan, istenen]
    quiet: dict = field(default_factory=dict)    # hareket: [boşuna komut verilen, istenen]
    unasked: int = 0                             # istek dışında ya da yanlış verilen komut
    free_listen: int = 0
    free_read: int = 0
    free_hours: float = 0.0
    turns: list = field(default_factory=list)    # tepe hız, açı, süre (ms)
    warnings: list = field(default_factory=list)


def build(folder):
    exe = Path(folder) / 'arm_gesture_replay'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    str(ROOT / 'tests/media/arm_gesture_replay.cpp'), '-o', str(exe)], check=True)
    return exe


def load(path):
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    if not lines or lines[0] != '# rehber-kol-kaydi 1':
        raise ValueError(f'{path}: kol kaydı değil')
    head, rows, marks, end = {}, {'a': [], 'g': []}, [], None
    for i, line in enumerate(lines[1:], 1):
        if line.startswith('# '):
            key, _, value = line[2:].partition('=')
            head[key] = value
            continue
        c = line.split(',')
        try:
            t = int(c[1]) / 1e6
            if c[0] in rows and len(c) == 5:
                k = 1.0 if c[0] == 'a' else 0.1
                rows[c[0]].append([t] + [int(v) * k for v in c[2:]])
            elif c[0] == 'i' and len(c) == 4:
                marks.append(Mark(c[2], t))
            elif c[0] == 'b' and len(c) == 2:
                end = t
            else:
                raise ValueError
        except (ValueError, IndexError):
            if i == len(lines) - 1:      # kayıt satırın ortasında kesilmiş
                break
            raise ValueError(f'{path}: {i + 1}. satır okunamadı') from None
    if len(rows['a']) < 2 or len(rows['g']) < 2:
        raise ValueError(f'{path}: ölçüm yok')
    acc, gyro = (np.array(rows[k]) for k in 'ag')
    return Recording(head, acc, gyro, marks, end or max(acc[-1, 0], gyro[-1, 0]))


def grid(rec):
    """Saatin gördüğü 50 Hz: iki sensör aynı anlara getirilir, boşluklar boş bırakılır."""
    t = np.arange(max(rec.acc[0, 0], rec.gyro[0, 0]), min(rec.acc[-1, 0], rec.gyro[-1, 0]), 0.02)
    keep = np.ones(len(t), bool)
    for s in (rec.acc, rec.gyro):
        for i in np.flatnonzero(np.diff(s[:, 0]) > HOLE_S):
            keep &= (t <= s[i, 0]) | (t >= s[i + 1, 0])
    t = t[keep]
    a = np.stack([np.interp(t, rec.acc[:, 0], rec.acc[:, k]) for k in (1, 2, 3)], 1)
    g = np.stack([np.interp(t, rec.gyro[:, 0], rec.gyro[:, k]) for k in (1, 2, 3)], 1)
    if rec.head.get('yuz') == 'ic':      # bileğin iç yüzü: saatin yüzü ters yana bakar
        a, g = a * (-1, 1, -1), g * (-1, 1, -1)
    return t, a, g


def run(exe, t, a, g):
    text = '\n'.join(f'{round((s - t[0]) * 1000) + 20} ' + ' '.join(f'{v:.2f}' for v in (*x, *w))
                     for s, x, w in zip(t, a, g))
    out = subprocess.run([str(exe)], input=text, capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        ms, kind, raised = line.split()
        if kind == 'shown':
            yield t[0] + int(ms) / 1000, 'okuma'
        elif raised == '0':
            yield t[0] + int(ms) / 1000, 'dinleme'
        # Kol yukarıdayken yalnız çevirmek, saat boştayken bir iş yapmaz.


def half_turns(t, w):
    """Önkol çevresindeki dönüşler: tepe hız, açı, süre. ArmGesture.h gibi 90 °/s'de başlar, 45'te biter; yavaş kalan
    dönüş de yazılır, çünkü eşiğin kaçırdığı odur."""
    side = np.where(np.abs(w) >= 45, np.sign(w), 0)
    cuts = np.flatnonzero(np.diff(side)) + 1
    for lo, hi in zip(np.r_[0, cuts], np.r_[cuts, len(w)]):
        v = np.abs(w[lo:hi])
        v = v[np.argmax(v >= 90):]
        if side[lo] and v.sum() * 0.02 >= 18:
            yield float(v.max()), float(v.sum() * 0.02), len(v) * 20


def judge(exe, rec):
    r = Result()
    for s, name in ((rec.acc, 'İvme'), (rec.gyro, 'Dönme')):
        gaps = np.diff(s[:, 0])
        if gaps.max() > HOLE_S:
            r.warnings.append(f'{name} ölçümünde {gaps.max():.1f} saniyelik boşluk var.')
        if np.median(gaps) > 1 / 45:
            r.warnings.append(f'{name} sensörü yavaş: saniyede {1 / np.median(gaps):.0f} ölçüm.')
    t, a, g = grid(rec)
    if len(t) < 2:
        r.warnings.append('İki sensörün ortak ölçümü yok.')
        return r
    events = list(run(exe, t, a, g))
    hanging = []
    for m, nxt in zip(rec.marks, [x.t for x in rec.marks[1:]] + [rec.end]):
        if m.motion == 'serbest':
            r.free_hours += (nxt - m.t) / 3600
            mine = [k for s, k in events if m.t <= s < nxt]
            r.free_listen += mine.count('dinleme')
            r.free_read += mine.count('okuma')
            events = [e for e in events if not m.t <= e[0] < nxt]
            continue
        until = min(nxt, m.t + WINDOW_S)
        mine = [e for e in events if m.t <= e[0] < until]
        now = (t >= m.t) & (t < until)
        if not m.motion.startswith('cevir'):
            c = r.quiet.setdefault(m.motion, [0, 0])
            c[0] += bool(mine)
            events = [e for e in events if e not in mine]
        else:
            c = r.asked.setdefault(m.motion, [0, 0])
            want = 'okuma' if m.motion == 'cevir-yukari' else 'dinleme'
            hit = next((e for e in mine if e[1] == want), None)
            c[0] += hit is not None
            events = [e for e in events if e is not hit]
            r.turns += half_turns(t[now], g[now, 1])
            if m.motion == 'cevir-asagi' and now.any():
                hanging.append(np.median(a[now, 1]))
        c[1] += 1
    r.unasked = len(events)
    if hanging and np.median(hanging) > -700:
        r.warnings.append('Kol aşağıdayken telefonun üst kenarı yere bakmıyor: telefon ters ya da yan bağlanmış olabilir.')
    return r


def limits():
    text = (ROOT / 'firmware/sensors/ArmGesture.h').read_text(encoding='utf-8')
    return [float(re.search(rf'\b{k} = ([\d.]+)', text).group(1)) for k in ('peakDps', 'minDeg', 'maxDeg', 'maxHalfMs')]


def show(name, r):
    print(f'\n{name}')
    for w in r.warnings:
        print(f'  DİKKAT: {w}')
    for m, (hit, n) in r.asked.items():
        print(f'  {NAMES.get(m, m)}: {n} denemede {hit} kez tanındı')
    for m, (bad, n) in r.quiet.items():
        print(f'  {NAMES.get(m, m)}: {n} denemede {bad} kez boşuna komut verildi')
    if r.asked or r.quiet:
        print(f'  İstek dışında ya da yanlış komut: {r.unasked}')
    if r.free_hours:
        print(f'  Günlük kayıt: {r.free_hours * 60:.0f} dakikada {r.free_listen} boşuna dinleme, {r.free_read} boşuna okuma')
    if r.turns:
        peak, angle, ms = np.array(r.turns).T
        lo, small, big, long = limits()
        print(f'  {len(peak)} yarım dönüşün onda dokuzu: hız en az {np.percentile(peak, 10):.0f} °/s (sınır {lo:.0f}), '
              f'açı en az {np.percentile(angle, 10):.0f}°, en çok {np.percentile(angle, 90):.0f}° (sınır {small:.0f}–{big:.0f}), '
              f'süre en çok {np.percentile(ms, 90):.0f} ms (sınır {long:.0f})')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', type=Path)
    files = ap.parse_args().files
    total = Result()
    with tempfile.TemporaryDirectory() as tmp:
        exe = build(tmp)
        for f in files:
            r = judge(exe, load(f))
            show(f.name, r)
            for mine, sums in ((r.asked, total.asked), (r.quiet, total.quiet)):
                for m, (x, n) in mine.items():
                    c = sums.setdefault(m, [0, 0])
                    c[0] += x
                    c[1] += n
            for k in ('unasked', 'free_listen', 'free_read', 'free_hours', 'turns'):
                setattr(total, k, getattr(total, k) + getattr(r, k))
    if len(files) > 1:
        show(f'Toplam, {len(files)} kayıt', total)


if __name__ == '__main__':
    main()
