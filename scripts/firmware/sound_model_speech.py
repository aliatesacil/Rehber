#!/usr/bin/env python3
"""Türkçe konuşma negatifleri: ses sınıflandırıcısı konuşmayı öksürük/bebek/köpek vb. sanmamalı.

Yerel TTS ile üretilir (ağ yok): Piper (`tr_TR-dfki-medium`, farklı hız/gürültü ayarları) ve espeak-ng
(`tr` sesinin erkek/kadın varyantları, farklı hız ve perde). Cümleler: elle yazılmış gündelik cümleler +
depodaki Türkçe belgelerden ayıklanan cümleler. 16 kHz'e indirilir, `.tools/datasets/tts-speech-tr/`
altına `pcm/*.s16` ve `manifest.csv` (cümle, motor, ayar, kat) yazılır. Kat = cümle sırası mod 5 + 1;
aynı cümle hiçbir zaman hem eğitimde hem testte olmaz.

Sınır: iki sentetik ses motoru gerçek konuşmanın çeşitliliğini (çocuk, kadın, kalabalık, bağırma,
gülme) karşılamaz. Bu yüzden ölçülen "konuşmada yanlış alarm" bir alt sınırdır.

Çalıştırma:
  .tools/sound-ml/bin/python -I scripts/firmware/sound_model_speech.py --count 600
"""
import argparse
import csv
import os
import random
import re
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_ml_common as C  # noqa: E402

PIPER_VOICE = C.ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'
TOOL_PATH = f"{C.ROOT / '.tools/agent-e2e/tools-bin'}:{C.ROOT / '.tools/agent-e2e/bin'}"

DAILY = """
Günaydın, kahvaltı hazır mı?
Bugün hava biraz serin, montunu almayı unutma.
Otobüs on dakika sonra durağa gelecek.
Annem akşam yemeğe misafir çağırmış.
Telefonumun şarjı bitmek üzere, prizi nerede bulabilirim?
Markete gidip ekmek, süt ve biraz peynir alır mısın?
Yarın sabah saat dokuzda doktor randevum var.
Bu sokaktan sola dönünce eczaneyi göreceksin.
Çocuklar bahçede top oynuyor, sesleri buraya kadar geliyor.
Çay demlendi, bir bardak ister misin?
Metroda çok kalabalık vardı, oturacak yer bulamadım.
Kardeşim üniversiteyi bu yıl bitirecek.
Pazartesi günü toplantı öğleden sonraya ertelendi.
Lütfen kapıyı yavaş kapat, bebek uyuyor.
Hafta sonu köye, dedemlerin yanına gideceğiz.
Bu kitabı geçen ay okudum, sonu çok güzeldi.
Kırmızı ışıkta beklerken bir ambulans geçti.
Akşam haberlerinde yağmur yağacağını söylediler.
Fırından yeni çıkmış simitler çok taze.
Merdivenlerden inerken tırabzana tutun.
Saat kaç oldu, geç kalıyor muyuz?
İstasyona nasıl gidebilirim, yakın mı?
Kahveyi şekersiz içiyorum, teşekkür ederim.
Komşumuz yeni bir köpek sahiplenmiş.
Bu akşam maç var, birlikte izleyelim mi?
Bilet fiyatları yine artmış, inanamıyorum.
Hastaneye giden otobüs hangisi acaba?
Dün gece hiç uyuyamadım, çok yorgunum.
Pencereyi biraz açar mısın, içerisi çok sıcak.
Bugün öğle yemeğinde mercimek çorbası var.
Sınav sonuçları cuma günü açıklanacakmış.
Anahtarlarımı bulamıyorum, masanın üstünde miydi?
Bu yolu daha önce hiç yürümemiştim.
Tamam, seni beş dakika sonra ararım.
Kasaya sıra çok uzun, biraz bekleyeceğiz.
Babam emekli olduktan sonra bahçeyle uğraşıyor.
İlacını yemekten sonra içmeyi unutma.
Önümüzdeki durakta inmemiz gerekiyor.
Kar yağarsa okullar tatil olabilir.
Biraz daha yüksek sesle konuşur musun, duyamıyorum.
Evet, evet, anladım, hemen geliyorum.
Hayır, bugün işe gitmeyeceğim, izinliyim.
Yemekten sonra biraz yürüyüş yapalım.
Kapıda biri var galiba, sen mi bakarsın?
Bebek acıkmış olabilir, mamasını hazırlayayım.
Köpek bütün gece havladı, kimse uyuyamadı.
Su faturası bu ay çok yüksek gelmiş.
Çaydanlığın altını kısar mısın?
Öksürüğün geçmediyse doktora görün.
Kedimiz sabahtan beri kanepenin altında saklanıyor.
Bir, iki, üç, dört, beş, altı, yedi, sekiz, dokuz, on.
Telefon numaram sıfır beş yüz otuz iki, yüz kırk beş, altmış yedi, seksen dokuz.
Toplam tutar yüz yirmi beş lira elli kuruş.
Trenin kalkışına yirmi dakika var.
Ah, çok güzel olmuş, eline sağlık!
Neden bu kadar geç kaldın, merak ettim.
Haydi çocuklar, okula geç kalıyoruz!
Sessiz olun lütfen, ders başladı.
Alo, beni duyuyor musun? Ses gidip geliyor.
Şu karşıdaki binanın üçüncü katında oturuyoruz.
""".strip().splitlines()


def harvest_sentences(limit):
    """Turkish prose sentences from the repository's own documents (read as text only)."""
    files = sorted((C.ROOT / 'docs').rglob('*.md')) + sorted(C.ROOT.glob('*.md'))
    out = []
    seen = set()
    for f in files:
        try:
            text = f.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for line in text.splitlines():
            line = re.sub(r'`[^`]*`|\[([^\]]*)\]\([^)]*\)|[*_#>|]', lambda m: m.group(1) or ' ', line).strip(' -\t')
            for s in re.split(r'(?<=[.!?])\s+', line):
                s = s.strip()
                words = s.split()
                if not (5 <= len(words) <= 22) or s[-1:] not in '.!?':
                    continue
                letters = sum(ch.isalpha() for ch in s)
                if letters < 0.8 * len(s.replace(' ', '')) or re.search(r'[/=<>{}\\_@$%]|\d{3,}', s):
                    continue
                if not re.search(r'[çğıöşüÇĞİÖŞÜ]', s):
                    continue
                if s not in seen:
                    seen.add(s)
                    out.append(s)
    random.Random(20261207).shuffle(out)
    return out[:limit]


def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError(f'unexpected wav: {path}')
        return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64), w.getframerate()


_POLY = {}


def to16k(x, fs):
    if fs == 16000:
        return x
    if fs != 22050:
        raise ValueError(f'unsupported rate {fs}')
    if fs not in _POLY:
        _POLY[fs] = C.design_resampler(22050, 320, 441)
    return C.resample(x, _POLY[fs], 320, 441)


def synth(job):
    idx, text, engine, cfg, out_dir = job
    env = dict(os.environ, PATH=TOOL_PATH + ':' + os.environ.get('PATH', ''))
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / 'x.wav'
        if engine == 'piper':
            cmd = ['piper', '-m', str(PIPER_VOICE), '-f', str(wav), '--length-scale', str(cfg['length']),
                   '--noise-scale', str(cfg['noise']), '--noise-w-scale', str(cfg['noise_w'])]
            subprocess.run(cmd, input=text, text=True, env=env, check=True, capture_output=True)
        else:
            cmd = ['espeak-ng', '-v', f"tr+{cfg['variant']}", '-s', str(cfg['speed']), '-p', str(cfg['pitch']),
                   '-w', str(wav), text]
            subprocess.run(cmd, env=env, check=True, capture_output=True)
        x, fs = read_wav(wav)
    y = to16k(x, fs)
    y = np.clip(np.round(y), -32768, 32767).astype('<i2')
    name = f'tts{idx:04d}.s16'
    (out_dir / 'pcm' / name).write_bytes(y.tobytes())
    return idx, name, len(y) / 16000.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--count', type=int, default=600, help='number of sentences (utterances)')
    ap.add_argument('--out', type=Path, default=C.SPEECH)
    ap.add_argument('--jobs', type=int, default=6)
    args = ap.parse_args()
    out = args.out.resolve()
    (out / 'pcm').mkdir(parents=True, exist_ok=True)
    sentences = DAILY + [s for s in harvest_sentences(args.count * 2) if s not in DAILY]
    sentences = sentences[:args.count]
    rng = random.Random(7)
    jobs = []
    for i, s in enumerate(sentences):
        if rng.random() < 0.6:
            cfg = {'length': rng.choice([0.8, 0.9, 1.0, 1.1, 1.25]), 'noise': rng.choice([0.45, 0.667, 0.9]),
                   'noise_w': rng.choice([0.6, 0.8, 1.0])}
            jobs.append((i, s, 'piper', cfg, out))
        else:
            cfg = {'variant': rng.choice(['m1', 'm2', 'm3', 'm4', 'm7', 'f1', 'f2', 'f3', 'f4', 'f5']),
                   'speed': rng.choice([130, 150, 165, 180, 200]), 'pitch': rng.choice([30, 40, 50, 60, 75])}
            jobs.append((i, s, 'espeak', cfg, out))
    rows = []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        for idx, name, dur in ex.map(synth, jobs):
            j = jobs[idx]
            rows.append({'file': name, 'fold': idx % 5 + 1, 'engine': j[2],
                         'config': ';'.join(f'{k}={v}' for k, v in j[3].items()), 'seconds': f'{dur:.2f}',
                         'text': j[1]})
    with open(out / 'manifest.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['file', 'fold', 'engine', 'config', 'seconds', 'text'])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r['file']))
    total = sum(float(r['seconds']) for r in rows)
    by_engine = {e: sum(float(r['seconds']) for r in rows if r['engine'] == e) for e in ('piper', 'espeak')}
    print(f'{len(rows)} utterances, {total / 60:.1f} min ({", ".join(f"{k} {v / 60:.1f} min" for k, v in by_engine.items())})'
          f' -> {out}')


if __name__ == '__main__':
    main()
