#!/usr/bin/env python3
"""Sesli komut ölçümü için ikinci bir sentetik konuşmacı: Meta MMS-TTS Türkçe (`facebook/mms-tts-tur`).

Hızlı yol kuralları, "… mı demek istedin?" eşikleri ve güven eşiği yalnız Piper `tr_TR-dfki-medium` sesiyle
ayarlandı. Türkçe Piper'da başka ses yok. MMS-TTS farklı bir konuşmacı ve farklı bir model (VITS, Bible
kayıtlarıyla eğitilmiş). Bu yüzden kuralların bu sese genellenip genellenmediğini sınar. İnsan sesinin yerini
tutmaz.

`eval_voice_commands.py`'deki 75 cümleyi iki hızda seslendirir: Piper'daki `length_scale` 0,9 ve 1,15'in
karşılığı `speaking_rate` 1/0,9 ve 1/1,15. Çıktı bir kayıt klasörüdür: `manifest.csv` + 16 kHz mono WAV. Ölçüm
betiği bunu `--recordings` ile, insan kayıtlarıyla aynı yoldan okur.

MMS-TTS lisansı CC BY-NC 4.0'dır (ticari olmayan kullanım); sesler yalnız ölçüm içindir, dağıtılmaz.

Çalıştırma (torch ve transformers olan ortam, ≈1 dk):
  HF_HOME=.tools/tts-mms .tools/sound-ml/bin/python -I scripts/tests/voice_set_mms.py --out .tools/datasets/voice-mms
"""
import argparse
import csv
import importlib.util
import pathlib
import sys
import wave
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODEL = 'facebook/mms-tts-tur'
SPEAKER = 'mms-tur'
# The model's alphabet has no q/w/x: say the letters the way a Turkish speaker reads them.
SPOKEN = {'QR': 'kü ar'}


def load_eval():
    spec = importlib.util.spec_from_file_location('eval_voice_commands', ROOT / 'scripts/tests/eval_voice_commands.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def turkish_lower(text):
    """str.lower() turns 'I' into 'i'; Turkish needs 'ı' (and 'İ' -> 'i')."""
    for word, spoken in SPOKEN.items():
        text = text.replace(word, spoken)
    return text.replace('I', 'ı').replace('İ', 'i').lower()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--out', required=True, help='kayıt klasörü (manifest.csv + WAV)')
    args = ap.parse_args(argv)
    import numpy as np  # noqa: PLC0415
    import torch  # noqa: PLC0415
    from transformers import AutoTokenizer, VitsModel  # noqa: PLC0415

    ev = load_eval()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model = VitsModel.from_pretrained(MODEL).eval()
    tok = AutoTokenizer.from_pretrained(MODEL)
    rate = model.config.sampling_rate
    if rate != 16000:
        raise SystemExit(f'beklenmeyen örnekleme hızı: {rate}')
    rows = []
    for label, sentences in ev.SENTENCES.items():
        for i, text in enumerate(sentences):
            for length in ev.LENGTHS:
                spoken = turkish_lower(text)
                model.speaking_rate = 1.0 / length
                torch.manual_seed(zlib.crc32(f'{spoken}|{length}'.encode()))   # VITS samples: fix it per clip
                with torch.no_grad():
                    wav = model(**tok(spoken, return_tensors='pt')).waveform[0].numpy()
                pcm = (wav / max(float(np.abs(wav).max()), 1e-6) * 0.8 * 32767).astype('<i2')
                name = f"{len(rows):03d}.wav"
                with wave.open(str(out / name), 'wb') as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes(pcm.tobytes())
                rows.append({'file': name, 'label': label, 'text': text, 'speaker': SPEAKER,
                             'variant': f'{i + 1}-{length}'})
    with (out / ev.MANIFEST).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=ev.MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} ses: {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
