#!/usr/bin/env python3
"""Sunucu sesinin iki yolu yan yana: süreç içi (services/ocr/tts.py) ve komut satırı (her cümlede `piper` + `ffmpeg`).

  1. Denklik: aynı ses iki yoldan 16 kHz MP3 olur; süzgeç yanıtı beyaz gürültüyle bant bant (dB), gerçek cümlelerde
     düzey, uzunluk, bayt sayısı ve kalan fark (SNR). Bilekliğin çözücüsünün kabul etmediği çerçeve varsa hata verir.
  2. Süre: her cümle iki yoldan --n kez (Engine.speak, önbelleksiz): ortanca, en iyi, işlemci süresi.

Koşu: PATH=.tools/agent-e2e/tools-bin:.tools/agent-e2e/bin:$PATH .tools/agent-e2e/bin/python scripts/tests/bench_tts_engine.py
Makinenin yükü süreleri bozar: çıktıdaki yük ortalamasına bakın (karşılaştırılan iki yol dönüşümlü koşar).
"""
import argparse
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
os.environ['REHBER_SCENE_ENABLED'] = '0'
import numpy as np  # noqa: E402
import app  # noqa: E402
import tts  # noqa: E402

MODEL = ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'
SENTENCES = {
    'kisa': 'Saat 23:50.',
    'skt': 'Son kullanma tarihi 12.2027.',
    'uzun': 'Görüntü bulanık. Biraz daha uzaklaştırıp bileği bir saniye sabit tutun. Ortam loş. Okuma için ek ışık yararlı '
            'olabilir. Karşıda bir otobüs durağı var; tabelada Kadıköy yazıyor.',
}


def ffmpeg(*args):
    return subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', *map(str, args)], check=True, capture_output=True).stdout


def decoded(mp3, tmp):
    path = tmp / 'x.mp3'
    path.write_bytes(mp3)
    return np.frombuffer(ffmpeg('-i', path, '-f', 's16le', '-'), '<i2') / 32768.0


def equivalence(engine, tmp):
    rng = np.random.default_rng(1)
    noise = np.round(rng.standard_normal(22050 * 15) * 0.1 * 32767) / 32767
    (tmp / 'n.wav').write_bytes(tts.wav_bytes(noise, 22050))
    old = np.frombuffer(ffmpeg('-i', tmp / 'n.wav', '-ar', '16000', '-ac', '1', '-af',
                               f'highpass=f=80,equalizer=f=3000:t=o:w=1:g=2.5,volume={app._audio_gain()}', '-f', 's16le', '-'), '<i2') / 32768.0
    new = tts.wrist_pcm(noise, 22050, float(app._audio_gain())).astype(float)
    size, n = 4096, min(len(old), len(new))

    def frames(x):
        return np.array([np.fft.rfft(x[i:i + size] * np.hanning(size)) for i in range(0, n - size, size // 2)])
    a, b = frames(old), frames(new)
    ratio = (b * a.conj()).sum(0) / (np.abs(a) ** 2).sum(0)
    freqs = np.fft.rfftfreq(size, 1 / 16000)
    bands = {str(f): round(float(20 * np.log10(abs(ratio[np.argmin(abs(freqs - f))]))), 3)
             for f in (60, 80, 150, 500, 1000, 2000, 3000, 4000, 6000, 7000, 7500)}
    voices = {}
    voice = tts.piper_voice(MODEL)
    for name, text in SENTENCES.items():
        samples, rate = voice.samples(app.tr_speech.normalize(text), 1.0)
        mp3 = tts.encode_mp3(tts.wrist_pcm(samples, rate, float(app._audio_gain())))
        (tmp / 'speech.wav').write_bytes(tts.wav_bytes(samples, rate))
        reference = engine._encode_with_ffmpeg(tmp / 'speech.wav', tmp)
        x, y = decoded(reference, tmp), decoded(mp3, tmp)
        k = min(len(x), len(y))
        voices[name] = {'bytes_ffmpeg': len(reference), 'bytes_lame': len(mp3), 'samples_equal': len(x) == len(y),
                        'level_diff_db': round(float(20 * np.log10(y.std() / x.std())), 3),
                        'snr_db': round(float(10 * np.log10((x[:k] ** 2).mean() / ((x[:k] - y[:k]) ** 2).mean())), 1)}
    return {'filter_new_minus_old_db': bands, 'speech': voices}


def timing(engine, n):
    cpu = lambda: sum(resource.getrusage(who).ru_utime + resource.getrusage(who).ru_stime  # noqa: E731
                      for who in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN))
    out = {}
    for name, text in SENTENCES.items():
        runs = {'surec_ici': [], 'komut_satiri': []}
        for _ in range(n):
            for path, flag in (('surec_ici', '1'), ('komut_satiri', '0')):
                os.environ['REHBER_TTS_INPROCESS'] = flag
                t0, c0 = time.perf_counter(), cpu()
                engine.speak(text)
                runs[path].append((time.perf_counter() - t0, cpu() - c0))
        out[name] = {path: {'ortanca_ms': round(1000 * statistics.median(t for t, _ in r)), 'en_iyi_ms': round(1000 * min(t for t, _ in r)),
                            'islemci_ms': round(1000 * statistics.median(c for _, c in r))} for path, r in runs.items()}
        print(name, json.dumps(out[name]), flush=True)
    os.environ['REHBER_TTS_INPROCESS'] = '1'
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--out', default=str(ROOT / '.tools/datasets/tts-eval/bench-tts-engine.json'))
    args = ap.parse_args()
    engine = app.Engine(tts_engine='piper', piper_model=str(MODEL), enable_cache=False)
    t0 = time.perf_counter()
    if engine._piper_voice() is None or not engine._piper_voice().warm_up():
        raise SystemExit('süreç içi ses yok (piper_tts bu Python\'da kurulu mu?)')
    result = {'load_avg': os.getloadavg(), 'yukleme_ms': round(1000 * (time.perf_counter() - t0)), 'n': args.n}
    with tempfile.TemporaryDirectory() as tmp:
        result['denklik'] = equivalence(engine, Path(tmp))
    print(json.dumps(result['denklik'], ensure_ascii=False, indent=1))
    result['sure'] = timing(engine, args.n)
    result['load_avg_son'] = os.getloadavg()
    result['en_cok_bellek_mb'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    print('yük', [round(x, 1) for x in result['load_avg']], '->', [round(x, 1) for x in result['load_avg_son']], args.out)


if __name__ == '__main__':
    main()
