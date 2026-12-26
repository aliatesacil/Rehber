#!/usr/bin/env python3
"""Türkçe ses (TTS) ölçümü: bilekliğin ve masa köprüsünün söyleyeceği cümleler, anlaşılırlık ve kritik bilgi.

Neden: Görme engelli kullanıcı ilacın dozunu, son kullanma tarihini, tutarı ve saati yalnız sesten öğrenir.
"500 mg" "beş yüz me ge", "12.2027" "on iki nokta iki bin yirmi yedi" diye okunursa bilgi yanlış gider.
Bu betik cümle kümesini (CUMLELER: yazılı biçim + elle yazılmış söyleniş + kritik öbekler) seçilen sesle
seslendirir, Whisper (faster-whisper small, Türkçe, istemsiz) ile geri yazıya çevirir ve şunları ölçer:

  * kelime hata oranı (WER) - elle yazılmış söylenişe göre;
  * kritik öğe doğruluğu - cümledeki doz / tarih / tutar / saat öbeklerinin hepsi duyuldu mu;
  * Whisper'ın ortalama log-olasılığı (netlik vekili; yüksek = daha emin);
  * sentez süresi / ses süresi (gerçek zaman çarpanı).

İki aşama (farklı Python ortamları olabilir):
  synth: .tools/agent-e2e/bin/python scripts/tests/eval_tts_turkish.py synth --voice piper --front raw --out DIR
         HF_HOME=.tools/tts-mms .tools/sound-ml/bin/python scripts/tests/eval_tts_turkish.py synth --voice mms ...
  score: .tools/agent-e2e/bin/python scripts/tests/eval_tts_turkish.py score DIR [DIR ...]

--voice engine: sunucunun kendisi (services/ocr/app.Engine.speak): bilekliğin çaldığı MP3 ffmpeg ile çözülüp puanlanır
(--tree ile başka bir çalışma ağacı, REHBER_TTS_INPROCESS=0 ile komut satırı yolu ölçülür). --set extra: 20 Aralık
2026'da düzeltilen yazımlar (0.5 mg, 2028/03, 12.50 TL, 100-200 mg ...); ana kümenin sayıları eskisiyle karşılaştırılabilsin
diye ayrı tutulur. --front raw: metin olduğu gibi (eski davranış); normalized: services/ocr/tr_speech.normalize; --master: köprünün
ses son işlemesi (services/ocr/voice_master.py). Sonuçlar DIR/score.json'a yazılır. Ölçüm insan dinleyicinin yerini
tutmaz: Whisper'ın kendi hatası taban gürültüsüdür (iki ses aynı ASR ile karşılaştırılır).
"""
import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import tr_speech  # noqa: E402

# (yazılı, söyleniş, [kritik öbekler]). Söyleniş elle yazıldı (normalize çıktısından kopyalanmadı).
CUMLELER = [
    ('Son kullanma tarihi 12.2027.', 'son kullanma tarihi aralık iki bin yirmi yedi', ['aralık iki bin yirmi yedi']),
    ('SKT: 03/2028', 'son kullanma tarihi mart iki bin yirmi sekiz',
     ['son kullanma tarihi', 'mart iki bin yirmi sekiz']),
    ('Parasetamol 500 mg. Günde 2x1.', 'parasetamol beş yüz miligram günde iki kere bir',
     ['beş yüz miligram', 'iki kere bir']),
    ('Doz: 2,5 ml, günde 3 kez.', 'doz iki virgül beş mililitre günde üç kez',
     ['iki virgül beş mililitre', 'üç kez']),
    ('Tutar 12,50 TL.', 'tutar on iki lira elli kuruş', ['on iki lira elli kuruş']),
    ('Toplam: 1.250,90 TL', 'toplam bin iki yüz elli lira doksan kuruş', ['bin iki yüz elli lira doksan kuruş']),
    ('Bu 50 TL.', 'bu elli lira', ['elli lira']),
    ('Saat 23:50.', 'saat yirmi üç elli', ['yirmi üç elli']),
    ('Saat 09:05.', 'saat dokuz sıfır beş', ['dokuz sıfır beş']),
    ('Bugün 11 Aralık 2026, Cuma.', 'bugün on bir aralık iki bin yirmi altı cuma',
     ['on bir aralık iki bin yirmi altı']),
    ('Randevu 15.03.2027 saat 14:30.', 'randevu on beş mart iki bin yirmi yedi saat on dört otuz',
     ['on beş mart iki bin yirmi yedi', 'on dört otuz']),
    ('Telefon: 0532 123 45 67', 'telefon sıfır beş yüz otuz iki yüz yirmi üç kırk beş altmış yedi',
     ['sıfır beş yüz otuz iki', 'yüz yirmi üç', 'kırk beş', 'altmış yedi']),
    ('%20 indirim.', 'yüzde yirmi indirim', ['yüzde yirmi']),
    ('Ateş 37,5 °C.', 'ateş otuz yedi virgül beş derece', ['otuz yedi virgül beş derece']),
    ('Karekod: eczane.com.tr', 'karekod eczane nokta kom nokta te re', ['eczane nokta kom nokta te re']),
    ('Kapı No: 5, 3. kat.', 'kapı numara beş üçüncü kat', ['numara beş', 'üçüncü kat']),
    ("PTT'ye 3-5 gün içinde teslim edilir.", 'pe te teye üç ile beş gün içinde teslim edilir', ['üç ile beş gün']),
    ('Yarım tablet: 1/2.', 'yarım tablet ikide bir', ['ikide bir']),
    ('ELLİ TÜRK LİRASI', 'elli türk lirası', ['elli türk lirası']),
    ('Hava -5 derece.', 'hava eksi beş derece', ['eksi beş derece']),
    ('KDV %20 dahil.', 'ka de ve yüzde yirmi dahil', ['yüzde yirmi']),
    ('Fiyat ₺89,99.', 'fiyat seksen dokuz lira doksan dokuz kuruş', ['seksen dokuz lira doksan dokuz kuruş']),
    ("2027'de geçerlidir.", 'iki bin yirmi yedide geçerlidir', ['iki bin yirmi yedide']),
    ("Acil durumda 112'yi arayın.", 'acil durumda yüz on ikiyi arayın', ['yüz on ikiyi']),
    ("Lütfen 4'e kadar sayın.", 'lütfen dörde kadar sayın', ['dörde kadar']),
    ('Dr. Ayşe Yılmaz, Atatürk Cad. No: 12', 'doktor ayşe yılmaz atatürk caddesi numara on iki',
     ['doktor', 'numara on iki']),
    ('Pil %15, şarj edin.', 'pil yüzde on beş şarj edin', ['yüzde on beş']),
    ('Toplam 3 ürün, 247,35 TL.', 'toplam üç ürün iki yüz kırk yedi lira otuz beş kuruş',
     ['iki yüz kırk yedi lira otuz beş kuruş']),
    ('Mesafe yaklaşık 2,5 metre.', 'mesafe yaklaşık iki virgül beş metre', ['iki virgül beş metre']),
    ('Çocukların ulaşamayacağı yerlerde, 25°C altındaki oda sıcaklığında saklayınız.',
     'çocukların ulaşamayacağı yerlerde yirmi beş derece altındaki oda sıcaklığında saklayınız',
     ['yirmi beş derece']),
    # Düz cümleler (rakamsız): sesin kendi anlaşılırlığı.
    ('Görüntü bulanık. Biraz daha uzaklaştırıp bileği bir saniye sabit tutun.',
     'görüntü bulanık biraz daha uzaklaştırıp bileği bir saniye sabit tutun', []),
    ('Hâlâ çalışıyorum, az kaldı.', 'hala çalışıyorum az kaldı', []),
    ('Ortam loş. Okuma için ek ışık yararlı olabilir.', 'ortam loş okuma için ek ışık yararlı olabilir', []),
    ('Koyu gri bir kazak.', 'koyu gri bir kazak', []),
    ('Karşıda bir otobüs durağı var; tabelada Kadıköy yazıyor.',
     'karşıda bir otobüs durağı var tabelada kadıköy yazıyor', ['kadıköy']),
    ('Bu ilaç ışığa duyarlıdır, serin ve kuru yerde saklayınız.',
     'bu ilaç ışığa duyarlıdır serin ve kuru yerde saklayınız', []),
    ('Kim var? Ayşe ve Mehmet.', 'kim var ayşe ve mehmet', ['ayşe', 'mehmet']),
    ('Önünüzde kırmızı ışık yanıyor, karşıya geçmeyin.', 'önünüzde kırmızı ışık yanıyor karşıya geçmeyin',
     ['kırmızı ışık', 'geçmeyin']),
    ('Kullanmadan önce prospektüsü dikkatlice okuyunuz.', 'kullanmadan önce prospektüsü dikkatlice okuyunuz', []),
    ('Durduruldu.', 'durduruldu', []),
]


# Yazımları tr_speech düzeltmeleriyle (20 Ara 2026) değişen ya da eskiden yanlış okunan etiketler (--set extra).
EK_CUMLELER = [
    ('Doz: 0.5 mg, günde 1x1.', 'doz sıfır virgül beş miligram günde bir kere bir',
     ['sıfır virgül beş miligram', 'bir kere bir']),
    ('Levotiroksin 0.125 mg tablet.', 'levotiroksin sıfır virgül yüz yirmi beş miligram tablet',
     ['sıfır virgül yüz yirmi beş miligram']),
    ('Günde 1x1/2 tablet alın.', 'günde bir kere yarım tablet alın', ['bir kere yarım tablet']),
    ('Doz aralığı 100-200 mg.', 'doz aralığı yüz ile iki yüz miligram', ['yüz ile iki yüz miligram']),
    ('Şurup: 200 mg / 5 ml.', 'şurup iki yüz miligram bölü beş mililitre', ['iki yüz miligram bölü beş mililitre']),
    ('Vitamin D3 1000 IU.', 'vitamin d üç bin ünite', ['bin ünite']),
    ('SKT: 2028/03', 'son kullanma tarihi mart iki bin yirmi sekiz', ['mart iki bin yirmi sekiz']),
    ('Son kullanma tarihi 03-2028.', 'son kullanma tarihi mart iki bin yirmi sekiz', ['mart iki bin yirmi sekiz']),
    ('Üretim tarihi: 2027.03.15.', 'üretim tarihi on beş mart iki bin yirmi yedi', ['on beş mart iki bin yirmi yedi']),
    ('Fiyat 12.50 TL.', 'fiyat on iki lira elli kuruş', ['on iki lira elli kuruş']),
    ('Ekmek 2 x 12,50 TL.', 'ekmek iki kere on iki lira elli kuruş', ['iki kere on iki lira elli kuruş']),
    ('Peynir 189,90 TL/kg.', 'peynir yüz seksen dokuz lira doksan kuruş bölü kilogram', ['yüz seksen dokuz lira doksan kuruş']),
    ('Telefon: 0532-123-4567.', 'telefon sıfır beş yüz otuz iki yüz yirmi üç kırk beş altmış yedi',
     ['sıfır beş yüz otuz iki', 'yüz yirmi üç', 'kırk beş', 'altmış yedi']),
    ('Müşteri hizmetleri 444 0 333.', 'müşteri hizmetleri dört yüz kırk dört sıfır üç yüz otuz üç',
     ['dört yüz kırk dört', 'üç yüz otuz üç']),
    ('Tansiyon 120/80 mmHg.', 'tansiyon yüz yirmi bölü seksen milimetre cıva', ['yüz yirmi bölü seksen']),
    ('2-8°C arasında saklayın.', 'iki ile sekiz derece arasında saklayın', ['iki ile sekiz derece']),
    ('Alkol oranı 0.05%.', 'alkol oranı yüzde sıfır virgül sıfır beş', ['yüzde sıfır virgül sıfır beş']),
    ('Eczane 08:30-19:00 arası açık.', 'eczane sekiz otuz ile on dokuz arası açık', ['sekiz otuz ile on dokuz']),
    ('Adres: 2. Cad. No. 5', 'adres ikinci cadde numara beş', ['ikinci cadde', 'numara beş']),
    ("COVID-19 aşısı için SGK'ya başvurun.", 'kovid on dokuz aşısı için se ge kaya başvurun', ['on dokuz']),
]
CUMLE_SETLERI = {'main': CUMLELER, 'extra': EK_CUMLELER}

_SPELLINGS = (                             # what Whisper writes for the same sound (found in the 11 Dec score.json files)
    (r'\b0-(?=\d{3}-)', '0'),              # 0-532-123-4567
    (r"\b4'de\b", "4'e"),                  # "dörde": the locative would be 4'te, so 4'de is only the softened t
    (r'\b(\d)[dD](\d)\b', r"\1'de \2"),   # "ikide bir" -> 2D1
    (r'\.tere\b', '.tr'),                  # "te re"
    (r'(?i)\bmillilitre', 'mililitre'),
)


def words(text):
    """Score form: spoken words, Turkish lower case, no punctuation, â/î/û folded."""
    t = text or ''
    for pattern, plain in _SPELLINGS:
        t = re.sub(pattern, plain, t)
    t = tr_speech.normalize(t)
    t = t.replace('I', 'ı').replace('İ', 'i').lower()
    t = t.translate(str.maketrans('âîû', 'aiu'))
    t = re.sub(r"[^\w\s]", ' ', t)
    return t.split()


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


_NUMERIC = set('sıfır bir iki üç dört beş altı yedi sekiz dokuz on yirmi otuz kırk elli altmış yetmiş seksen doksan yüz bin '
               'milyon virgül nokta eksi'.split())


def _places(seq, phrase):
    n = len(phrase)
    return [(seq[i - 1] if i else '', seq[i + n] if i + n < len(seq) else '')
            for i in range(len(seq) - n + 1) if seq[i:i + n] == phrase]


def contains(seq, phrase, gold=None):
    """Was the phrase heard, and as a whole number? "yüz elli lira" is not "elli lira": a number word beside the
    phrase counts only if the spoken sentence (gold) has one there too (phone groups)."""
    if not phrase:
        return True
    allowed = _places(gold if gold is not None else phrase, phrase) or [('', '')]
    return any(all(word not in _NUMERIC or any(word == place[side] for place in allowed)
                   for side, word in enumerate(around)) for around in _places(seq, phrase))


# ------------------------------------------------------------------------------------------------- synthesis
def make_voice(args):
    if args.voice == 'piper':
        from piper_tts import PiperVoice, SynthesisConfig
        voice = PiperVoice.load(str(args.model or ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'))
        cfg = SynthesisConfig(length_scale=args.length_scale, noise_scale=args.noise_scale,
                              noise_w_scale=args.noise_w, sentence_silence=args.sentence_silence)

        def synth(text, path):
            with wave.open(str(path), 'wb') as w:
                voice.synthesize_wav(text, w, syn_config=cfg)
        return synth
    if args.voice == 'engine':
        import os
        import subprocess
        sys.path.insert(0, str(Path(args.tree) / 'services' / 'ocr'))
        sys.modules.pop('tr_speech', None)            # the tree's own, not the scorer's
        os.environ['REHBER_SCENE_ENABLED'] = '0'
        import app
        engine = app.Engine(tts_engine='piper', enable_cache=False,
                            piper_model=str(args.model or ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'))
        engine.speak('Hazır.')

        def synth(text, path):
            mp3 = Path(path).with_suffix('.mp3')
            mp3.write_bytes(engine.speak(text))
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(mp3), str(path)], check=True)
        return synth
    if args.voice == 'mms':
        import numpy as np
        import torch
        from transformers import AutoTokenizer, VitsModel
        model = VitsModel.from_pretrained('facebook/mms-tts-tur')
        tok = AutoTokenizer.from_pretrained('facebook/mms-tts-tur')
        model.noise_scale = args.noise_scale if args.noise_scale is not None else 0.667
        model.speaking_rate = 1.0 / (args.length_scale or 1.0)
        sr = model.config.sampling_rate

        def synth(text, path):
            # MMS was trained on lower-case letters only: digits/symbols must already be spoken words.
            clean = re.sub(r'[^a-zçğıöşüâîû\s.,?!]', ' ', text.replace('I', 'ı').replace('İ', 'i').lower())
            with torch.no_grad():
                audio = model(**tok(clean, return_tensors='pt')).waveform[0].numpy()
            pcm = (np.clip(audio, -1, 1) * 32767).astype('<i2')
            with wave.open(str(path), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(sr)
                w.writeframes(pcm.tobytes())
        return synth
    if args.voice == 'module':
        # Any callable voice(text) -> WAV bytes from a module path:function (e.g. a GPU model's adapter).
        mod_path, fn = args.module.split(':')
        import importlib.util
        spec = importlib.util.spec_from_file_location('voice_module', mod_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        voice = getattr(mod, fn)()

        def synth(text, path):
            Path(path).write_bytes(voice(text))
        return synth
    raise SystemExit(f'unknown voice {args.voice}')


def wav_seconds(path):
    with wave.open(str(path), 'rb') as w:
        return w.getnframes() / float(w.getframerate())


def cmd_synth(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    synth = make_voice(args)
    master = None
    if args.master:
        import voice_master
        master = voice_master.master_wav_bytes
    items = []
    for i, (written, spoken, critical) in enumerate(CUMLE_SETLERI[args.set]):
        text = written if args.front == 'raw' or args.voice == 'engine' else tr_speech.normalize(written)
        path = out / f'{i:02d}.wav'
        t0 = time.perf_counter()
        synth(text, path)
        if master:
            path.write_bytes(master(path.read_bytes()))
        dt = time.perf_counter() - t0
        items.append({'i': i, 'written': written, 'input': text, 'gold': spoken, 'critical': critical,
                      'wav': path.name, 'synth_s': round(dt, 3), 'audio_s': round(wav_seconds(path), 3)})
        print(f'{i:02d} {dt:5.2f}s  {text}', flush=True)
    meta = {k: v for k, v in vars(args).items() if k not in ('func',)}
    (out / 'manifest.json').write_text(json.dumps({'config': meta, 'items': items}, ensure_ascii=False, indent=1), encoding='utf-8')


# --------------------------------------------------------------------------------------------------- scoring
def load_16k(path):
    """WAV -> float32 mono 16 kHz (windowed-sinc low-pass, then linear resampling; no PyAV needed)."""
    import numpy as np
    with wave.open(str(path), 'rb') as w:
        sr, n, ch, width = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype='<i2' if width == 2 else '<i4').astype(np.float32)
    x = x.reshape(-1, ch).mean(axis=1) / (32768.0 if width == 2 else 2147483648.0)
    if sr == 16000:
        return x
    if sr > 16000:
        fc = 7600.0 / sr
        k = np.arange(-48, 49)
        h = 2 * fc * np.sinc(2 * fc * k) * np.hamming(len(k))
        x = np.convolve(x, (h / h.sum()).astype(np.float32), mode='same')
    t = np.arange(0, len(x) / sr, 1.0 / 16000)
    return np.interp(t, np.arange(len(x)) / sr, x).astype(np.float32)


def cmd_score(args):
    import os
    os.environ.setdefault('HF_HOME', str(ROOT / '.tools' / 'whisper-models'))
    if args.device == 'cuda':
        sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
        import stt_turkish
        stt_turkish.reexec_with_cuda_libs(sys.argv[1:], script=__file__)
    from faster_whisper import WhisperModel
    model = WhisperModel(args.whisper, device=args.device, cpu_threads=args.threads,
                         compute_type='int8' if args.device == 'cpu' else 'int8_float16')
    table = []
    for d in args.dirs:
        d = Path(d)
        man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
        errs = ref_len = crit_ok = crit_n = 0
        logps = []
        rows = []
        for it in man['items']:
            segs, _ = model.transcribe(load_16k(d / it['wav']), language='tr', beam_size=5, temperature=0.0,
                                       condition_on_previous_text=False, vad_filter=False)
            segs = list(segs)
            hyp = ' '.join(s.text.strip() for s in segs)
            if segs:
                logps.append(sum(s.avg_logprob for s in segs) / len(segs))
            hw, gw = words(hyp), words(it['gold'])
            e = edit_distance(hw, gw)
            errs += e
            ref_len += len(gw)
            crit = [words(c) for c in it['critical']]
            ok = all(contains(hw, c, gw) for c in crit)
            if crit:
                crit_n += 1
                crit_ok += ok
            rows.append({**it, 'asr': hyp, 'word_errors': e, 'critical_ok': ok})
        synth = sum(r['synth_s'] for r in rows)
        audio = sum(r['audio_s'] for r in rows)
        res = {'dir': str(d), 'config': man['config'], 'sentences': len(rows),
               'wer_pct': round(100.0 * errs / max(1, ref_len), 2), 'word_errors': errs, 'ref_words': ref_len,
               'critical_ok': crit_ok, 'critical_n': crit_n,
               'critical_pct': round(100.0 * crit_ok / max(1, crit_n), 1),
               'mean_logprob': round(sum(logps) / max(1, len(logps)), 3),
               'rtf': round(synth / max(1e-9, audio), 3), 'rows': rows}
        (d / 'score.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        table.append(res)
        print(f"{d.name:28s} WER {res['wer_pct']:6.2f}%  ({errs}/{ref_len})  kritik {crit_ok}/{crit_n} "
              f"({res['critical_pct']}%)  logp {res['mean_logprob']:+.3f}  RTF {res['rtf']}", flush=True)
    if args.show_errors:
        for res in table:
            print('\n##', res['dir'])
            for r in res['rows']:
                if r['word_errors'] or not r['critical_ok']:
                    print(f"  [{r['i']:02d}] {r['written']!r}\n       duyulan: {r['asr']!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    s = sub.add_parser('synth')
    s.add_argument('--voice', default='piper', choices=['piper', 'mms', 'module', 'engine'])
    s.add_argument('--set', default='main', choices=sorted(CUMLE_SETLERI))
    s.add_argument('--tree', default=str(ROOT), help='--voice engine: çalışma ağacı (önce/sonra ölçümü)')
    s.add_argument('--model', help='Piper .onnx')
    s.add_argument('--module', help='path.py:factory for --voice module')
    s.add_argument('--front', default='normalized', choices=['raw', 'normalized'])
    s.add_argument('--master', action='store_true')
    s.add_argument('--length-scale', type=float, default=1.0)
    s.add_argument('--noise-scale', type=float, default=None)
    s.add_argument('--noise-w', type=float, default=None)
    s.add_argument('--sentence-silence', type=float, default=0.0)
    s.add_argument('--out', required=True)
    s.set_defaults(func=cmd_synth)
    c = sub.add_parser('score')
    c.add_argument('dirs', nargs='+')
    c.add_argument('--whisper', default='small')
    c.add_argument('--threads', type=int, default=8)
    c.add_argument('--device', default='cpu', choices=['cpu', 'cuda'],
                   help='cuda (≈0,6 GB) çok daha hızlı; aynı karşılaştırmanın iki yanını aynı aygıtla puanlayın')
    c.add_argument('--show-errors', action='store_true')
    c.set_defaults(func=cmd_score)
    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
