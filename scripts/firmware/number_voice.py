"""Sayı sözcüklerinin sesi: ses modeli tek kısa sözcükte çöküyor, bu yüzden sayılar arka arkaya söyletilip en uzun sessizliklerden bölünür.

poc_prompt_clips.py ile kullanılır:  --wav-voice scripts/firmware/number_voice.py:factory --only 135:21,136:21
Tohum bütün cümleyi değiştirir; aynı satırdaki sözcüklere aynı tohum verilir.
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hardware'))

GROUPS = [['bir', 'iki', 'üç', 'dört', 'beş'], ['altı', 'yedi', 'sekiz', 'dokuz'], ['yirmi', 'otuz', 'kırk', 'elli', 'altmış'], ['yetmiş', 'seksen', 'doksan', 'yüz'], ['kırk', 'otuz', 'on']]
COMMA = 'on'                                            # model "On." cümlesinde çöküyor: bu satır virgülle söyletilir
CLEAR = 2.0                                             # sözcük arası sessizlik, sözcük içindekinin (altı, dokuz) en az bu kadar katı olmalı
TRIES = 12


def cut(x, rate, n):
    """Sesi n sözcüğe böler; sözcük araları sözcük içi duraklardan açıkça uzun değilse None (yanlış yerden bölmektense)."""
    step = rate // 100
    power = np.array([np.sqrt(np.mean(x[i:i + step] ** 2)) for i in range(0, len(x) - step, step)])
    loud = np.flatnonzero(power > power.max() * 0.03)
    gaps = sorted(((b - a, a, b) for a, b in zip(loud, loud[1:]) if b - a > 1), reverse=True)
    if len(gaps) < n - 1 or (len(gaps) >= n and gaps[n - 2][0] < CLEAR * gaps[n - 1][0]):
        return None
    chosen = sorted((a, b) for _, a, b in gaps[:n - 1])
    starts, ends = [loud[0]] + [b for _, b in chosen], [a for a, _ in chosen] + [loud[-1]]
    if min(e - s for s, e in zip(starts, ends)) < 12:   # 0,12 s'den kısa sözcük olmaz
        return None
    return [x[max(0, s - 5) * step:(e + 6) * step] for s, e in zip(starts, ends)]


def group_of(word):
    """Sözcüğün söyletileceği satır; 'on' satırındaki öbür sözcükler yalnız doldurmadır."""
    return next((g for g in GROUPS if word in g and (COMMA not in g or word == COMMA)), None)


def factory():
    import chatterbox_voice
    import voice_master
    voice, made = chatterbox_voice.factory(), {}

    def say(text, seed=None, **_):
        word = text.strip(' .').replace('İ', 'i').replace('I', 'ı').lower()
        group = group_of(word)
        if group is None:
            return voice(text, **({} if seed is None else {'seed': seed}))
        for s in range(seed or 11, (seed or 11) + TRIES):
            key = (tuple(group), s)
            if key not in made:
                up = lambda w: w[0].replace('i', 'İ').upper() + w[1:]
                sentence = up(', '.join(group)) + '.' if COMMA in group else ' '.join(up(w) + '.' for w in group)     # nokta, virgülden uzun durak verir
                x, rate = voice_master.read_wav(voice(sentence, seed=s))
                made[key] = cut(np.asarray(x, dtype=float), rate, len(group)), rate
            parts, rate = made[key]
            if parts:
                return voice_master.write_wav(parts[group.index(word)], rate)
        raise SystemExit(f'"{word}" cümlesi {TRIES} tohumda da bölünemedi')
    return say
