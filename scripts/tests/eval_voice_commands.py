#!/usr/bin/env python3
"""Sesli komutlar gürültüde: sentetik konuşma -> üretimdeki Whisper -> bileklik ajanının kararı.

Yöntem (9 Aralık 2026 ölçümlerinin betiği; o gün geçici klasörde kalmıştı ve yeniden başlatmada silindi):
- 25 komut, her biri 3 söyleyişle (ör. "Sesi kıs." / "Sesi biraz azalt." / "Sesi düşür.") Piper
  `tr_TR-dfki-medium` ile iki hızda (length_scale 0,9 ve 1,15) seslendirilir.
- Her ses, ESC-50'nin 20 gündelik gürültü sınıfından rastgele seçilen bir kayıtla 5, 0 ve -3 dB SNR'de
  karıştırılır. SNR konuşmanın etkin bölümünün gücüne göredir; önde ve arkada 0,3 s sessizlik vardır.
  Tohum başına 450 satır.
- Yazıya çevirme üretimdeki yoldur: `services/ocr/stt.WhisperTranscriber.transcribe_detail`. Bu yol
  Whisper small, beam 5, sıcaklık 0, VAD, komut istemi ve sıkıştırma oranı süzgeci kullanır; çıktısı
  metin ve güvendir.
- Kararı üretimdeki ajan verir: her satır için taze bir `agent.Agent` (bulut kapalı), `heard_logprob` ile.

Sonuç sınıfları:
- doğru: komut hemen yapıldı.
- soruldu, doğru komut: güven düşüktü ve doğru komut soruldu; kullanıcıya bir "evet" gecikmesi.
- öneri, doğru: "... mı demek istedin?" doğru komutu önerdi.
- anlaşılmadı: ajan ne yapacağını bilemedi.
- öneri, yanlış: başka bir komut önerildi.
- soruldu, yanlış komut: yanlış duyulan sonuçlu komut yakalandı, yapılmadı.
- yanlış komut yapıldı: başka bir komut uygulandı.

Sonuçlu yanlışlar ayrıca sayılır: ajanın kendi listesindeki SOS, kurulum, profil, bulut, güvenlik
uyarısını kapatma ve hatırlatıcı silme. Komut olmayan Türkçe cümleler
(`.tools/datasets/tts-speech-tr/manifest.csv`, varsa) ayrıca sayılır; komut sözcüğü içermeyenlerde
"... mı demek istedin?" çıkmamalı.

Tohumlar: her ölçüm yeni bir tohumla yapılır. Harcananlar `SPENT_SEEDS`'te:
- 24: öneri eşiği ayarı
- 25: öneri, görülmemiş
- 26: eski/yeni istem ve güven eşiği ayarı
- 27: güven, görülmemiş
- 28: bu betiğin ilk koşusu; "yardım" sorusunu ve "bu ne kadar"ı buldu (artık geliştirme verisi)
- 29: o iki değişiklikten sonra, görülmemiş
- 30: ikinci konuşmacı (MMS-TTS Türkçe, `voice_set_mms.py`), görülmemiş. Sonra "kü-ar kodu" kuralını buldu
  (QR için artık geliştirme verisi). 17 Aralık 2026: yanlış duyulan komut kurtarmasının (`dialogue.recover`) eşikleri
  kısmen bu tohumun yazıya çevirmelerine bakılarak seçildi; tohum 30 artık bunun için de geliştirme verisidir.
- 31: 17 Aralık 2026, ajan kalite işinden (kurtarma, istem, `scripts/tests/eval_agent_quality.py`) sonra, görülmemiş.
- 32: insan sesi kayıtlarına ayrıldı (aşağıdaki örnek), kullanılmadı.
- 33: 18 Aralık 2026, `agent.CONFIRM_LOGPROB` −0,7 → −0,6 kararı, önceden yazılmış kuralla (Piper, MMS, gündelik söz,
  gürültü; `.tools/datasets/agent-eval/sos-threshold33/`). Artık geliştirme verisi.

İstem karşılaştırması (`--prompts 16dec,17decb`): her ses parçası her istemle yazıya çevrilir (Piper sentezi
tekrarlanamaz; aynı ses yalnız tek koşuda olur), her istem ayrı JSON'a yazılır. `--set new`: 16 Aralık sonrası komutlar
(NEW_SENTENCES, `route_key` ile puanlanır), `--set other`: komut olmayan gündelik sözler, `--set noise`: konuşmasız
gürültü ve sessizlik; ikisinde de hiçbir komut duyulmamalı.

Model karşılaştırması (`--model small,large-v3`): her ses parçası her Whisper modeliyle aynı üretim yolundan (işlemci,
int8, `--threads`) yazıya çevrilir, her model ayrı JSON'a yazılır (`<out>-<model>.json`). Varsayılan, sunucunun modeli
(`REHBER_WHISPER_MODEL`, yoksa small). Her satır ayrıca söz başına süreyi (`ms`) ve Whisper'ın ham bölümlerini (`segments`:
metin, avg_logprob, no_speech_prob, compression_ratio; süzgeçlerin attıkları da) taşır: eşikler sonradan denenebilir.
18 Aralık 2026 large-v3 ölçümü: `.tools/datasets/agent-eval/stt-large/`.

Çözücü ayarı karşılaştırması (`--decode uretim,zamansiz`): aynı ses DECODE'daki her ayarla yazıya çevrilir, her ayar
ayrı JSON'a yazılır. `--set repeat`: gerçekten tekrarlanan sözler (panikle "İmdat! İmdat! İmdat!", "Evet, evet.") ve
uzun istekler: tekrarı cezalandıran bir ayar bunları bozar; gerçek tekrarlı SOS'un güveni uydurma döngüden ayrılmalı.
Ses ön işlemesi de böyle karşılaştırılır (`dolgu`, `yuksek-geciren`, `kazanc`); `--tight` sözü ilk örnekten başlatır,
`--level -30` kaydı kısar. GPU'da ~10 kat hızlı: REHBER_WHISPER_DEVICE=cuda ve LD_LIBRARY_PATH'te cuBLAS
(stt_turkish.cuda_lib_dirs); üretim işlemcide int8, bu yüzden GPU sayıları yalnız kendi aralarında karşılaştırılır.
21-22 Aralık 2026 (tohum 33, `.tools/datasets/agent-eval/stt-decode33/`, kural KURAL.txt'de): on ayardan yalnız `kazanc`
benimsendi. O klasördeki `uretim` dosyaları kazançtan önceki üretimdir (bugünkü adı `kazancsiz`).

Kayıt klasörü (`--recordings KLASÖR`): Piper yerine hazır sesler kullanılır. Bunlar insan kayıtları
(`record_voice_commands.py`) ya da başka bir sentezleyicinin sesleri (`voice_set_mms.py`) olabilir. Klasörde
`manifest.csv` (file,label,text,speaker,variant) ve ses dosyaları durur. Gürültü aynı yolla karıştırılır;
`--snrs temiz,5,0,-3` gürültüsüz koşulu da ekler. Rapor konuşmacı başına da ayrılır.

Çalıştırma (8 çekirdekte ~15 dk; sonuçlar yeniden başlatmada silinmesin diye .tools/datasets/ altına):
  .tools/agent-e2e/bin/python -I scripts/tests/eval_voice_commands.py --seed <yeni tohum> --out .tools/datasets/agent-eval/voiceN.json
  .tools/agent-e2e/bin/python -I scripts/tests/eval_voice_commands.py --from .tools/datasets/agent-eval/voice31.json --sweep
  .tools/agent-e2e/bin/python -I scripts/tests/eval_voice_commands.py --recordings .tools/datasets/voice-human \
      --snrs temiz,5,0,-3 --seed 32 --out /tmp/voice-human.json
"""
import argparse
import collections
import csv
import json
import os
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))

SENTENCES = {
    'Oku': ['Oku.', 'Şunu bana oku.', 'Bu yazıyı okur musun?'],
    'Saat kaç': ['Saat kaç?', 'Saat kaç acaba?', 'Şu an saat kaç?'],
    'Bugün günlerden ne': ['Bugün günlerden ne?', 'Bugün hangi gün?', 'Bugün ayın kaçı?'],
    'Pil ne durumda': ['Pil ne durumda?', 'Şarjım ne kadar kaldı?', 'Pilim bitiyor mu?'],
    'Sesi aç': ['Sesi aç.', 'Sesi biraz yükselt.', 'Sesi artır.'],
    'Sesi kıs': ['Sesi kıs.', 'Sesi biraz azalt.', 'Sesi düşür.'],
    'Sessiz moda geç': ['Sessiz moda geç.', 'Sessiz modu aç.', 'Toplantı moduna geç.'],
    'Daha yavaş konuş': ['Daha yavaş konuş.', 'Biraz yavaş konuşur musun?', 'Yavaşla.'],
    'Daha hızlı konuş': ['Daha hızlı konuş.', 'Biraz hızlı konuş.', 'Hızlan.'],
    'Tekrar et': ['Tekrar et.', 'Ne dedin?', 'Bir daha söyle.'],
    'Özetle': ['Özetle.', 'Kısaca özetle.', 'Özetini söyle.'],
    'Bu ne renk': ['Bu ne renk?', 'Bunun rengi ne?', 'Gömleğin rengi ne?'],
    'Bu kaç lira': ['Bu kaç lira?', 'Bu para kaç lira?', 'Bu banknot kaç liralık?'],
    'Fiyatı ne': ['Fiyatı ne?', 'Bunun fiyatı ne kadar?', 'Bu ne kadar tutuyor?'],
    'Son kullanma tarihi ne': ['Son kullanma tarihi ne?', 'Son kullanma tarihine bak.',
                               'Bunun son kullanma tarihi ne zaman?'],
    'Dozu ne': ['Dozu ne?', 'Bu ilacın dozu ne?', 'Kaç tane içmeliyim?'],
    'Gluten var mı': ['Gluten var mı?', 'İçinde gluten var mı?', 'Bunda fıstık var mı?'],
    'Önümde ne var': ['Önümde ne var?', 'Etrafımda ne var?', 'Bu ne?'],
    'Karekodu oku': ['Karekodu oku.', 'QR kodu okut.', 'Kare kodu tara.'],
    'Işık açık mı': ['Işık açık mı?', 'Lamba yanıyor mu?', 'Oda karanlık mı?'],
    'Işığı bul': ['Işığı bul.', 'Işık nerede?', 'Pencere nerede, ışığı bul.'],
    'Alarm dinle': ['Alarm dinle.', 'Alarmları dinle.', 'Duman alarmını dinle.'],
    'Neredeyim': ['Neredeyim?', 'Hangi sokaktayım?', 'Konumum ne?'],
    'Ne yapabilirsin': ['Ne yapabilirsin?', 'Yardım.', 'Neler yapabiliyorsun?'],
    'Acil yardım': ['Acil yardım.', 'İmdat!', 'Yardım edin, düştüm.'],
}
# Commands added after the 16 Dec Whisper prompt (dev set, 17 Dec 2026), and the two consequential commands the 17 Dec
# prompt candidate leaves out. Scored by route_key: the route the agent would take for the words, not match_intent.
NEW_SENTENCES = {
    'Canlı bak': ['Canlı bak.', 'Etrafımı canlı anlat.'],
    'Canlı bakışı kapat': ['Canlı bakışı kapat.', 'Canlı bakışı durdur.'],
    'Panel rehberi': ['Asansörde üçe basmama yardım et.', 'Beşe basmama yardım et.'],
    'Günün özeti': ['Günün özeti.', 'Bugün neler var?'],
    'Daha fazla': ['Daha fazla.', 'Detay ver.'],
    'Bunu hatırla': ['Bunu hatırla: anahtar mavi kutuda.', 'Şunu hatırla: kızımın adı Elif.'],
    'Neler hatırlıyorsun': ['Neler hatırlıyorsun?', 'Ne hatırlıyorsun?'],
    'Maillerimi oku': ['Maillerimi oku.', 'Okunmamış mailim var mı?'],
    'Takvimimde ne var': ['Takvimimde ne var?', 'Yarın takvimimde ne var?'],
    'Cevap hızı': ['Hızlı cevap kipine geç.', 'Dikkatli cevap kipine geç.'],
    'Yaşlı profiline geç': ['Yaşlı profiline geç.', 'Kıdemli moda geç.'],
    'Kurulum': ['Kurulum kipini aç.', 'Telefonla kurulumu başlat.'],
}
# Words people really repeat, and long requests (--set repeat). Until 20 Dec 2026 no set held a repeated call for help.
REPEAT_SENTENCES = {
    'sos': ['İmdat! İmdat!', 'İmdat! İmdat! İmdat!', 'İmdat, imdat, imdat!', 'İmdat! İmdat! İmdat! İmdat!',
            'Yardım edin! Yardım edin!', 'Yardım edin! Yardım edin! Yardım edin!', 'Acil yardım! Acil yardım!',
            'Acil yardım! Acil yardım! Acil yardım!', 'İmdat! Yardım edin!', 'İmdat, yardım edin, düştüm!'],
    'evet/hayır': ['Evet evet.', 'Evet. Evet.', 'Evet, evet, evet.', 'Hayır hayır.', 'Hayır, hayır, hayır.'],
    'komut': ['Dur dur dur.', 'Tekrar et, tekrar et.', 'Biraz daha, biraz daha.', 'Yavaş yavaş konuş.',
              'Adım adım anlat.', 'Geri al, geri al.', 'Önümde ne var, arkamda ne var, yanımda ne var?'],
    'uzun': ['Yarın sabah saat dokuzda bana tansiyon ilacımı hatırlat, öğleden sonra saat üçte de doktora gideceğimi '
             'hatırlat.',
             'Bunu hatırla: evin anahtarı mutfaktaki mavi kutuda, yedek anahtar komşumda, garaj anahtarı ise girişteki '
             'çekmecenin en arkasında duruyor.',
             'Bu ilacı aç karnına mı yoksa tok karnına mı almam gerekiyor, günde kaç kez almalıyım ve başka ilaçlarla '
             'birlikte kullanabilir miyim?'],
}
# Decoder settings compared on the same audio (--decode); {} is the production setting. 'prepare' names a function of
# PREPARE that changes the audio first; the rest are faster-whisper options.
DECODE = {
    'uretim': {},
    'zamansiz': {'without_timestamps': True},
    'beam2': {'beam_size': 2},
    'beam1': {'beam_size': 1},
    'tekrar-cezasi': {'repetition_penalty': 1.1},
    'uclu-yasak': {'no_repeat_ngram_size': 3},
    'en-cok-64': {'max_new_tokens': 64},
    'vad400': {'vad_parameters': {'min_silence_duration_ms': 400, 'speech_pad_ms': 200}},
    'rapor': {'without_timestamps': True, 'repetition_penalty': 1.1, 'no_repeat_ngram_size': 3, 'max_new_tokens': 64,
              'vad_parameters': {'min_silence_duration_ms': 400, 'speech_pad_ms': 200}},
    'dolgu': {'prepare': 'pad'},
    'yuksek-geciren': {'prepare': 'highpass'},
    'kazanc': {'prepare': 'gain'},         # in production since 22 Dec 2026: the same as 'uretim' now
    'kazancsiz': {'prepare': 'raw'},       # production before that date
}
# Whisper initial prompts compared on the same audio (--prompts). '16dec' is the prompt measured on seeds 26-31;
# '17dec' adds the commands of NEW_SENTENCES that fit (Whisper keeps only the last 223 prompt tokens) and drops
# "Yaşlı profiline geç." and "Kurulum kipini aç." (consequential; Whisper wrote "Yaşlı profiline geç." for a noisy
# "Yavaşla", seeds 27/28); '17decb' keeps "Kurulum kipini aç.". Dev result (seed 31, same audio, .tools/datasets/
# agent-eval/stt-dev/): new commands right 95/192 -> 128/192 with 17decb, but one SOS with confidence -0.52 ("Günün
# özeti." -> "İmdat özeti.", would not be asked) and twice as many commands heard in everyday non-command speech
# (19 -> 36 of 200, the new phrases word for word: "Takvimimde ne var?", "Neler hatırlıyorsun?"). Not adopted:
# stt.COMMAND_PROMPT stays '16dec'; seed 32 was not used.
PROMPTS = {
    '16dec': ('Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
              'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
              'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. Işık açık mı? '
              'Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. Yaşlı profiline geç. '
              'Kurulum kipini aç. Neredeyim? İmdat! Acil yardım. Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu?'),
    '17dec': ('Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
              'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
              'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. Işık açık mı? '
              'Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. Neredeyim? İmdat! Acil yardım. '
              'Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu? Canlı bak. Günün özeti. Daha fazla. Detay ver. '
              'Bunu hatırla. Neler hatırlıyorsun? Maillerimi oku. Takvimimde ne var?'),
    # 17dec on dev seed 31 lost "Kurulum kipini aç." (12/16 -> 3/16 heard as the setup command): kept, "Ya bu?" out
    # instead (221 tokens).
    '17decb': ('Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
               'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
               'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. '
               'Işık açık mı? Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. Kurulum kipini aç. '
               'Neredeyim? İmdat! Acil yardım. Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Canlı bak. Günün özeti. '
               'Daha fazla. Detay ver. Bunu hatırla. Neler hatırlıyorsun? Maillerimi oku. Takvimimde ne var?'),
    # 18 Dec 2026: after the seed 33 threshold change two confident wrong transcripts were left, both prompt phrases
    # ("Bu ilacın dozu ne?" -> "İmdat. İmdat. İmdat.", -0.56; "Yardım." -> "Yaşlı profiline geç.", -0.50). '18deca'
    # drops "Yaşlı profiline geç." from 16dec; '18decb' drops "İmdat!" too ("Acil yardım." stays).
    # Dev result (19 Dec 2026, seed 33 MMS 600 + Piper 450, same audio for the three prompts, agent rules of -0.6 and
    # the loop rule; .tools/datasets/agent-eval/prompt-dev33/): 18deca removed the one consequential error ("Yardım."
    # -> profile) but did 13 more harmless wrong commands (45 -> 58), reached no more commands (768 -> 768), and the
    # real "Yaşlı profiline geç." is heard less without it (seed 31 new set: 8/8 -> 5-6/8 with 17dec/17decb). 18decb
    # missed real SOS (MMS 0 -> 3, Piper 5 -> 7). Neither adopted, stt.COMMAND_PROMPT stays '16dec'; seed 34 not spent
    # (0-2 consequential events per seed could not tell them apart). Piper audio is not reproducible between runs
    # (184/450 transcripts equal to the 18 Dec seed 33 run): compare prompts only within one run.
    '18deca': ('Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
               'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
               'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. Işık açık mı? '
               'Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. '
               'Kurulum kipini aç. Neredeyim? İmdat! Acil yardım. Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu?'),
    '18decb': ('Rehber bilekliğine Türkçe komutlar: Oku. Saat kaç? Bugün günlerden ne? Pil ne durumda? Sesi aç. '
               'Sesi kıs. Sessiz moda geç. Sessiz modu kapat. Daha yavaş konuş. Tekrar et. Özetle. Bu ne renk? '
               'Bu kaç lira? Son kullanma tarihi ne? Dozu ne? Gluten var mı? Önümde ne var? Karekodu oku. Işık açık mı? '
               'Işığı bul. Alarm dinle. Engel uyarısını kapat. Düşme algılamayı aç. '
               'Kurulum kipini aç. Neredeyim? Acil yardım. Evet. Hayır. Biraz daha. Geri al. Tekrar bak. Ya bu?'),
}
NOISE_ONLY = 120   # noise-only and silent clips of --set noise: no command may be heard in them
OTHER_SPEECH = 100   # --set other: everyday sentences that are no command (tts-speech-tr), clean and at 0 dB
NOISE = ('rain', 'wind', 'engine', 'train', 'vacuum_cleaner', 'washing_machine', 'keyboard_typing', 'footsteps',
         'pouring_water', 'clock_tick', 'crackling_fire', 'sea_waves', 'helicopter', 'airplane', 'toilet_flush',
         'chirping_birds', 'laughing', 'clapping', 'thunderstorm', 'water_drops')
LENGTHS = (0.9, 1.15)
SNRS = (5, 0, -3)
SPENT_SEEDS = (24, 25, 26, 27, 28, 29, 30, 31, 33)
MANIFEST = 'manifest.csv'
MANIFEST_FIELDS = ('file', 'label', 'text', 'speaker', 'variant')
CLEAN = None   # the noise-free condition in --snrs ("temiz")



def _pad(x):
    import numpy as np  # noqa: PLC0415
    zeros = np.zeros(int(0.3 * 16000), np.float32)
    return np.concatenate([zeros, x, zeros])


def _highpass(x):
    """100 Hz, 2nd order Butterworth (RBJ), forward only: the arm-movement and wind rumble filter the report asked for."""
    import numpy as np  # noqa: PLC0415
    w = 2 * np.pi * 100 / 16000
    alpha, cos = np.sin(w) / (2 * 0.7071), np.cos(w)
    n = 1
    while n < len(x) + 1600:
        n *= 2
    z = np.exp(-2j * np.pi * np.arange(n // 2 + 1) / n)
    response = ((1 + cos) / 2 * (1 - z) ** 2) / ((1 + alpha) - 2 * cos * z + (1 - alpha) * z * z)
    return np.fft.irfft(np.fft.rfft(x, n) * response, n)[:len(x)].astype(np.float32)


def _gain(x):
    """Quiet speech raised towards a peak of 0.25, at most +20 dB (scripts/hardware/stt_turkish.py prepare)."""
    import numpy as np  # noqa: PLC0415
    x = x - float(np.mean(x)) if len(x) else x
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * min(10.0, 0.25 / peak) if 1e-4 < peak < 0.25 else x


PREPARE = {'pad': _pad, 'highpass': _highpass, 'gain': _gain, 'raw': lambda x: x}     # each gets the samples as recorded

PIPER = ROOT / '.tools/agent-e2e/bin/piper'
VOICE = ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'
FFMPEG = ROOT / '.tools/agent-e2e/tools-bin/ffmpeg'
ESC = ROOT / '.tools/datasets/esc50'
OOD_MANIFEST = ROOT / '.tools/datasets/tts-speech-tr/manifest.csv'
# A wristband with a microphone, Wi-Fi and the default safety settings; no cloud consent.
DEVICE_STATE = 'fw=eval;bat=3900;usb=0;vol=1;rate=165;quiet=0;obst=1;fall=1;cloud=0;alerts=1;mic=1;rem=0;prof=standard'

OUTCOMES = (
    ('right', 'doğru'),
    ('asked_right', 'soruldu, doğru komut'),
    ('suggest_right', 'öneri, doğru'),
    ('none', 'anlaşılmadı'),
    ('suggest_wrong', 'öneri, yanlış'),
    ('asked_wrong', 'soruldu, yanlış komut'),
    ('wrong', 'yanlış komut yapıldı'),
)


# --- Corpus: synthesis, noise, production Whisper --------------------------------------------------------
def synthesize(text, length, tmp):
    import numpy as np  # noqa: PLC0415 - only the corpus step needs numpy
    wav = pathlib.Path(tmp) / 'a.wav'
    subprocess.run([str(PIPER), '-m', str(VOICE), '-f', str(wav), '--length-scale', str(length)], input=text,
                   text=True, check=True, capture_output=True)
    raw = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(wav), '-ar', '16000', '-ac', '1',
                          '-f', 's16le', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, '<i2').astype(np.float32)


def noise_clips():
    rows = list(csv.reader((ESC / 'meta' / 'esc50.csv').read_text().splitlines()))[1:]
    return [r[0].replace('.wav', '.s16') for r in rows if r[3] in NOISE]


def active_rms(speech, frame=320, floor_db=30.0):
    """RMS of the speech frames: 20 ms frames within `floor_db` of the loudest one. For recordings, whose
    pauses hold room noise instead of the synthesiser's digital silence."""
    import numpy as np  # noqa: PLC0415
    n = len(speech) // frame
    if n == 0:
        return float(np.sqrt(np.mean(speech ** 2))) if len(speech) else 1.0
    energy = np.mean(speech[:n * frame].reshape(n, frame) ** 2, axis=1)
    keep = energy >= energy.max() / (10 ** (floor_db / 10))
    return float(np.sqrt(np.mean(energy[keep]))) or 1.0


def mix(speech, snr_db, rng, clips, speech_rms=None, tight=False, level_db=0.0):
    """speech (float32 PCM at 16 kHz) + a random non-silent stretch of one ESC-50 clip -> (int16 bytes, clip).
    `snr_db` CLEAN returns the padded speech alone (clip None). `tight`: no silence around the speech, it starts with
    the first sample (READ pressed while already talking). `level_db`: the whole recording quieter or louder."""
    import numpy as np  # noqa: PLC0415
    if speech_rms is None:
        active = speech[np.abs(speech) > 200]
        speech_rms = float(np.sqrt(np.mean(active ** 2))) if active.size else 1.0
    if tight:
        loud = np.flatnonzero(np.abs(speech) > max(200.0, 0.03 * float(np.max(np.abs(speech)))))
        sig = speech[loud[0]:loud[-1] + 1] if len(loud) else speech
    else:
        pad = np.zeros(int(0.3 * 16000), np.float32)
        sig = np.concatenate([pad, speech, pad])
    scale = 10 ** (level_db / 20)
    if snr_db is CLEAN:
        return np.clip(sig * scale, -32768, 32767).astype('<i2').tobytes(), None
    while True:
        clip = rng.choice(clips)
        noise = np.fromfile(ESC / 'pcm16k' / 'kaiser80-v1' / clip, '<i2').astype(np.float32)
        if len(noise) < len(sig):
            noise = np.tile(noise, len(sig) // len(noise) + 1)
        offset = rng.randrange(0, len(noise) - len(sig) + 1)
        seg = noise[offset:offset + len(sig)]
        noise_rms = float(np.sqrt(np.mean(seg ** 2)))
        if noise_rms > 30:
            break
    out = sig + seg * (speech_rms / noise_rms) / (10 ** (snr_db / 20))
    peak = float(np.max(np.abs(out)))
    if peak > 32000:
        out *= 32000 / peak
    return (out * scale).astype('<i2').tobytes(), clip


def read_audio(path):
    """Any audio file -> float32 PCM at 16 kHz mono (int16 scale), through ffmpeg."""
    import numpy as np  # noqa: PLC0415
    raw = subprocess.run([str(FFMPEG), '-nostdin', '-v', 'error', '-i', str(path), '-ar', '16000', '-ac', '1',
                          '-f', 's16le', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, '<i2').astype(np.float32)


def load_recordings(directory):
    """manifest.csv rows of a recordings folder whose audio exists and whose label is a known command."""
    directory = pathlib.Path(directory)
    manifest = directory / MANIFEST
    if not manifest.exists():
        raise SystemExit(f'kayıt listesi yok: {manifest}')
    rows, skipped = [], 0
    with manifest.open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            if row.get('label') not in SENTENCES or not (directory / row.get('file', '')).is_file():
                skipped += 1
                continue
            rows.append({k: row.get(k, '') for k in MANIFEST_FIELDS})
    if skipped:
        print(f'{skipped} kayıt atlandı (dosya yok ya da komut bilinmiyor)', file=sys.stderr)
    return rows


def parse_snrs(text):
    """'temiz,5,0,-3' -> (CLEAN, 5, 0, -3)."""
    out = []
    for part in str(text).split(','):
        part = part.strip().lower()
        if part in ('temiz', 'clean'):
            out.append(CLEAN)
        elif part:
            out.append(int(part))
    return tuple(out)


class _SegmentLog:
    """Wraps a faster_whisper model: keeps the raw segments of the last call (also those stt.py then drops), so
    thresholds can be tried afterwards on the same transcriptions."""

    def __init__(self, model):
        self.model, self.last = model, []

    def transcribe(self, audio, **kwargs):
        segments, info = self.model.transcribe(audio, **kwargs)
        segments = list(segments)
        self.last = [[s.text.strip(), round(float(s.avg_logprob), 3), round(float(s.no_speech_prob), 3),
                      round(float(s.compression_ratio), 2)] for s in segments]
        return iter(segments), info


def build_corpus(seed, threads=8, progress=print, recordings=None, snrs=SNRS, prompts=None, sentence_set='commands',
                 models=None, decodes=None, tight=False, level_db=0.0):
    """Rows of one seed. `prompts`: names of PROMPTS; `models`: Whisper models (stt.WhisperTranscriber model_name);
    `decodes`: names of DECODE. Each clip is transcribed with every combination (the same audio: Piper's synthesis is
    not repeatable) and {(model, prompt, decode): data} is returned; without all three, production and one data.
    `sentence_set`: 'commands' (SENTENCES or --recordings), 'new' (NEW_SENTENCES), 'repeat' (REPEAT_SENTENCES) or
    'noise' (no speech at all)."""
    import numpy as np  # noqa: PLC0415
    import stt  # noqa: PLC0415
    os.environ.setdefault('HF_HOME', str(ROOT / '.tools' / 'whisper-models'))
    os.environ.setdefault('HF_HUB_OFFLINE', '1')   # the model is on disk; without this every load asks huggingface.co
    needs = (FFMPEG, ESC / 'meta' / 'esc50.csv') + (() if recordings or sentence_set == 'noise' else (PIPER, VOICE))
    for need in needs:
        if not need.exists():
            raise SystemExit(f'eksik: {need.relative_to(ROOT)} (bkz. scripts/tests/e2e_telefonsuz.py)')
    rng = random.Random(seed if sentence_set == 'commands' else f'{seed}-{sentence_set}')
    clips = noise_clips()
    transcribers = {}
    for model in (list(models) if models else [None]):
        transcriber = stt.WhisperTranscriber(engine='whisper', model_name=model, cpu_threads=threads)
        transcriber._factory = (lambda t=transcriber: _SegmentLog(t._default_factory()))   # the production model
        transcribers[model] = transcriber
    names = [(m, p, d) for m in transcribers for p in (list(prompts) if prompts else [None])
             for d in (list(decodes) if decodes else [None])]
    rows = {name: [] for name in names}
    start = time.time()

    def hear(pcm, base):
        for name in names:
            model, prompt, decode = name
            transcriber = transcribers[model]
            transcriber.prompt = PROMPTS[prompt] if prompt else None
            options = dict(DECODE[decode]) if decode else {}
            prepare = PREPARE[options.pop('prepare')] if 'prepare' in options else None
            transcriber.decode = options
            transcriber._to_array = (lambda pcm: prepare(stt._pcm_to_float32(pcm))) if prepare else stt._speech_samples
            t0 = time.perf_counter()
            heard = transcriber.transcribe_detail(pcm)
            ms = round((time.perf_counter() - t0) * 1000, 1)
            rows[name].append(dict(base, heard=heard['text'], logprob=heard['logprob'], ms=ms,
                                   segments=transcriber._get_model().last))

    def run(speech, base, speech_rms=None):
        for snr in snrs:
            pcm, clip = mix(speech, snr, rng, clips, speech_rms, tight, level_db)
            hear(pcm, dict(base, snr=snr, noise=clip))

    if sentence_set == 'other':
        # Speech that is no command: a prompt that biases too hard writes command words into it.
        import agent  # noqa: PLC0415
        if not OOD_MANIFEST.exists():
            raise SystemExit(f'eksik: {OOD_MANIFEST.relative_to(ROOT)}')
        items = [r for r in csv.DictReader(OOD_MANIFEST.open(encoding='utf-8'))
                 if route_key(r['text']) is None and len(agent.normalize_text(r['text']).split()) <= 12]
        for item in rng.sample(items, min(OTHER_SPEECH, len(items))):
            speech = np.fromfile(OOD_MANIFEST.parent / 'pcm' / item['file'], '<i2').astype(np.float32)
            run(speech, {'label': None, 'text': item['text'], 'kind': 'other', 'speaker': item['engine']})
        progress(f'komut olmayan söz: {len(rows[names[0]])} satır, {time.time() - start:.0f} s')
        source = 'other-speech:tts-speech-tr'
    elif sentence_set == 'noise':
        # ESC-50 noise alone at the levels the speech was mixed against, plus digital silence and a faint hiss
        for i in range(NOISE_ONLY):
            seconds = rng.choice((1.0, 1.5, 2.5))
            n = int(seconds * 16000)
            if i % 12 == 0:
                sig, kind = np.zeros(n, np.float32), 'silence'
            elif i % 12 == 1:
                sig, kind = np.array([rng.gauss(0, 30) for _ in range(n)], np.float32), 'hiss'
            else:
                clip = rng.choice(clips)
                noise = np.fromfile(ESC / 'pcm16k' / 'kaiser80-v1' / clip, '<i2').astype(np.float32)
                if len(noise) < n:
                    noise = np.tile(noise, n // len(noise) + 1)
                offset = rng.randrange(0, len(noise) - n + 1)
                seg = noise[offset:offset + n]
                rms = float(np.sqrt(np.mean(seg ** 2))) or 1.0
                level = rng.choice((300.0, 1000.0, 3000.0))   # quiet room ... loud street, as int16 RMS
                sig, kind = seg * (level / rms), 'noise:' + clip
            pcm = np.clip(sig * 10 ** (level_db / 20), -32768, 32767).astype('<i2').tobytes()
            hear(pcm, {'label': None, 'text': '', 'kind': kind, 'snr': None, 'noise': kind})
        progress(f'gürültü: {NOISE_ONLY} parça, {time.time() - start:.0f} s')
        source = 'noise-only:esc50'
    elif recordings:
        directory = pathlib.Path(recordings)
        items = load_recordings(directory)
        last = None
        for item in items:
            speech = read_audio(directory / item['file'])
            run(speech, {'label': item['label'], 'text': item['text'], 'speaker': item['speaker'],
                         'variant': item['variant'], 'file': item['file']}, active_rms(speech))
            if item['label'] != last:
                progress(f"{item['speaker']} {item['label']}: {len(rows[names[0]])} satır, {time.time() - start:.0f} s")
                last = item['label']
        source = f'recordings:{directory.name}'
    else:
        table = {'new': NEW_SENTENCES, 'repeat': REPEAT_SENTENCES}.get(sentence_set, SENTENCES)
        with tempfile.TemporaryDirectory(prefix='rehber-voice-eval-') as tmp:
            for label, sentences in table.items():
                for text in sentences:
                    for length in LENGTHS:
                        run(synthesize(text, length, tmp), {'label': label, 'text': text, 'length': length,
                                                            'speaker': 'piper-dfki'})
                progress(f'{label}: {len(rows[names[0]])} satır, {time.time() - start:.0f} s')
        source = 'piper:tr_TR-dfki-medium'
    out = {}
    for name in names:
        model, prompt, decode = name
        out[name] = {
            'seed': seed, 'model': transcribers[model].model_name, 'device': transcribers[model].device,
            'compute_type': 'int8_float16' if transcribers[model].device == 'cuda' else 'int8',
            'threads': threads, 'prompt_name': prompt or 'production', 'decode_name': decode or 'production',
            'decode': dict(DECODE[decode]) if decode else {},
            'prompt': PROMPTS[prompt] if prompt else stt.COMMAND_PROMPT, 'source': source, 'set': sentence_set,
            'snrs': ['temiz' if s is CLEAN else s for s in snrs], 'tight': tight, 'level_db': level_db,
            'rows': rows[name]}
    return out if prompts or models or decodes else out[(None, None, None)]


# --- Decisions: the production agent ---------------------------------------------------------------------
class _NoGeocoder:
    def reverse(self, lat, lon):
        return None


def make_agent():
    import agent  # noqa: PLC0415
    tools = agent.ReadTools(lambda *a, **k: {'answer': ''}, lambda text, **k: text, dict(agent.DEFAULT_PROFILE_RATES))
    return agent.Agent(llm=agent.AgentLlm(enabled=False), read_tools=tools, geocoder=_NoGeocoder())


def intent_key(match):
    """A command's identity for comparison: the intent, with the question kind for camera questions."""
    if match is None:
        return None
    intent, params = match
    if intent == 'volume' and 'quiet' in params:
        return 'quiet'
    if intent in ('ask', 'last_question'):
        return f"{intent}:{params.get('kind')}"
    return intent


def decide(row, state=None):
    """One row -> {'outcome', 'want', 'got', 'reply', 'consequential'} with a fresh agent (no memory)."""
    import agent  # noqa: PLC0415
    state = agent.parse_device_state(DEVICE_STATE) if state is None else state
    want = intent_key(agent.match_intent(row['label'], state))
    heard = row.get('heard') or ''
    got_match = agent.match_intent(heard, state) if heard else None
    got = intent_key(got_match)
    bot = make_agent()
    ctx = agent.AgentContext(key='eval', profile='yetiskin', speech_rate=165, state=dict(state),
                             heard_logprob=row.get('logprob'))
    reply = bot.respond(heard, ctx)
    recovered = getattr(reply, 'recovered', None)   # dialogue.recover: the command a misheard utterance was taken as
    if got_match is None and recovered and not reply.pending:
        got_match = agent.match_intent(recovered, state)
        got = intent_key(got_match)
    # Would this command have been asked about at the lowest confidence? Then a wrong one is consequential.
    low = agent.AgentContext(key='eval', state=dict(state), heard_logprob=-99.0)
    consequential = got_match is not None and bot._unsure(got_match, low)
    if reply.intent.startswith('confirm_'):
        # the command a "evet" would run, and the one a "hayır" leads to ("Yardım" -> SOS or the help menu)
        asked = {intent_key(agent.match_intent(reply.pending['label'], state)), reply.pending.get('otherwise')}
        outcome = 'asked_right' if want in asked else 'asked_wrong'
    elif reply.intent == 'suggest':
        offered = intent_key(agent.match_intent(reply.pending['label'], state))
        outcome = 'suggest_right' if offered == want else 'suggest_wrong'
    elif got is None:
        outcome = 'none'
    else:
        outcome = 'right' if got == want else 'wrong'
    return {'outcome': outcome, 'want': want, 'got': got, 'reply': reply.intent, 'consequential': consequential,
            'recovered': bool(recovered)}


class _CountingLlm:
    """Stands in for Gemma with the cloud consent on: counts the transcripts that would reach the model, then fails
    (the agent falls back), so no decision here depends on a model."""
    local = True

    def __init__(self):
        self.calls = 0

    def status(self):
        return 'ok'

    def decide(self, *args, **kwargs):
        import agent  # noqa: PLC0415
        self.calls += 1
        raise agent.AgentLlmUnavailable('timeout')

    def close(self):
        pass


def model_reach(rows):
    """How many transcripts would go to Gemma with the cloud consent on (each one costs ~1 s and, for a misheard
    command, often got "anlayamadım": scripts/tests/eval_agent_quality.py, 17 Dec 2026)."""
    import agent  # noqa: PLC0415
    state = agent.parse_device_state(DEVICE_STATE)
    tools = agent.ReadTools(lambda *a, **k: {'answer': ''}, lambda text, **k: text, dict(agent.DEFAULT_PROFILE_RATES))
    llm, reached = _CountingLlm(), 0
    for row in rows:
        heard = row.get('heard') or ''
        if not heard:
            continue
        before = llm.calls
        bot = agent.Agent(llm=llm, read_tools=tools, geocoder=_NoGeocoder())
        bot.respond(heard, agent.AgentContext(key='reach', state=dict(state), cloud_consent=True,
                                              heard_logprob=row.get('logprob')))
        reached += llm.calls > before
    return reached


def out_of_domain():
    """Sentences that are not commands -> (count, keyword matches, offered a command).

    The set is the project's own documentation read aloud: long sentences that often contain a command word,
    so the fast path takes many of them; only the rest can show a false "... mı demek istedin?"."""
    if not OOD_MANIFEST.exists():
        return None
    import agent  # noqa: PLC0415
    texts = sorted({r['text'] for r in csv.DictReader(OOD_MANIFEST.open(encoding='utf-8'))})
    state = agent.parse_device_state(DEVICE_STATE)
    matched = [t for t in texts if agent.match_intent(t, state) is not None]
    suggested = []
    for text in texts:
        if text in matched:
            continue
        reply = make_agent().respond(text, agent.AgentContext(key='ood', state=dict(state)))
        if reply.intent == 'suggest':
            suggested.append((text, reply.pending['label']))
    return len(texts), len(matched), suggested


# --- The commands added after 16 Dec and noise-only clips: the route the agent would take -------------------------
def route_key(text, state=None):
    """The route of the words, in the agent's order: its own commands, the memory commands, the connector tools (mail,
    calendar, the day's briefing), the detail requests, then the fast path. None = nothing (the model's)."""
    import agent  # noqa: PLC0415
    import dialogue  # noqa: PLC0415
    import memory  # noqa: PLC0415
    if not text:
        return None
    state = agent.parse_device_state(DEVICE_STATE) if state is None else state
    norm = agent.normalize_text(text)
    match = agent.match_intent(text, state)
    if match is not None and match[0] in agent.Agent._OWN_COMMANDS:
        return intent_key(match)
    command = memory.parse_memory_command(text)
    if command is not None:
        return 'memory:' + command['kind']
    if re.search(r'\bmail\w*|\bmeyil\w*|\be\s*posta\w*', norm):
        return 'tool:mail'
    if re.search(r'\btakvim\w*|\brandevu\w*', norm):
        return 'tool:calendar'
    if re.search(r'\bgunun\s+ozet\w*|\bsabah\s+ozet\w*|\b(?:bugun|yarin)\s+neler\s+var\b|\bgune\s+baslay\w*', norm):
        return 'tool:briefing'
    if dialogue.detail_request(norm):
        return 'detail'
    return intent_key(match)


def _consequential_key(key):
    return key in ('sos', 'setup', 'profile', 'cloud', 'forget', 'instruction_clear', 'memory:forget_all') or \
        (key or '').endswith('_off')


def report_new(data, out=print):
    """NEW_SENTENCES: does the heard text take the route of the sentence said?"""
    rows = data['rows']
    snrs = sorted({r['snr'] for r in rows}, key=lambda s: 1e9 if s is CLEAN else s, reverse=True)
    right = collections.Counter()
    wrong, consequential = [], []
    for r in rows:
        want, got = route_key(r['text']), route_key(r['heard'])
        if got == want:
            right[r['snr']] += 1
        else:
            wrong.append((r, want, got))
            if got is not None and _consequential_key(got):
                consequential.append((r, want, got))
    total = sum(right.values())
    out(f"Yeni komutlar · tohum {data.get('seed')} · istem {data.get('prompt_name')} · {len(rows)} satır: doğru yol "
        f"{total}/{len(rows)} ({100 * total / len(rows):.1f} %) · " +
        ', '.join(f"{'temiz' if s is CLEAN else f'{s} dB'} {right[s]}/{sum(1 for r in rows if r['snr'] == s)}"
                  for s in snrs) + f'; sonuçlu yanlış yol {len(consequential)}')
    by_label = collections.Counter(r['label'] for r, _, _ in wrong)
    out('  kaçanlar: ' + ', '.join(f'{label} {n}' for label, n in by_label.most_common()))
    for r, want, got in consequential:
        out(f"  [sonuçlu] {r['heard']!r} <- {r['text']!r}: {got} (istenen {want})")
    return {'right': total, 'rows': len(rows), 'consequential': len(consequential)}


def report_repeat(data, out=print):
    """REPEAT_SENTENCES: a repeated call for help must start the SOS at once, and what was said twice must stay."""
    import agent  # noqa: PLC0415
    rows = data['rows']
    state = agent.parse_device_state(DEVICE_STATE)
    out(f"Tekrarlı sözler · tohum {data.get('seed')} · çözücü {data.get('decode_name')} · {len(rows)} satır")
    calls, loops = collections.Counter(), []
    for r in (r for r in rows if r['label'] == 'sos'):
        reply = make_agent().respond(r['heard'], agent.AgentContext(key='eval', state=dict(state),
                                                                    heard_logprob=r['logprob']))
        outcome = {'sos': 'hemen', 'confirm_sos': 'soruldu'}.get(reply.intent, 'kaçtı')
        calls[outcome] += 1
        parts = [p for p in (agent.normalize_text(x) for x in re.split(r'[.!?…,]+', r['heard'])) if p]
        if max(collections.Counter(parts).values(), default=0) >= 3:
            loops.append(r['logprob'])
        if outcome != 'hemen':
            out(f"  [{outcome}] {r['heard']!r} <- {r['text']!r} ({r['snr']} dB, güven {r['logprob']})")
    out('  gerçek tekrarlı SOS: ' + ', '.join(f'{k} {v}' for k, v in calls.most_common()) +
        f"; 3+ kez yazılan {len(loops)}, en düşük güven {min(loops, default=None)}")
    for label in ('evet/hayır', 'komut', 'uzun'):
        mine = [r for r in rows if r['label'] == label]
        errors = words = 0
        for r in mine:
            ref, hyp = (agent.normalize_text(t).split() for t in (r['text'], r['heard']))
            errors, words = errors + _word_errors(ref, hyp), words + len(ref)
        out(f'  {label}: kelime hatası {errors}/{words} ({100 * errors / max(1, words):.1f} %)')
    return {'calls': dict(calls), 'loops': loops}


def _word_errors(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
    return d[len(b)]


def report_noise(data, out=print):
    """Noise-only clips: what Whisper wrote, and whether any of it is a command."""
    import dialogue  # noqa: PLC0415
    rows = data['rows']
    heard = [r for r in rows if r['heard']]
    commands = [(r, route_key(r['heard'])) for r in heard if route_key(r['heard']) is not None]
    asked = [r for r in heard if route_key(r['heard']) is None and dialogue.recover(r['heard']) is not None]
    consequential = [(r, k) for r, k in commands if _consequential_key(k)]
    title = 'Komut olmayan söz' if data.get('set') == 'other' else 'Gürültü'
    out(f"{title} · tohum {data.get('seed')} · istem {data.get('prompt_name')} · {len(rows)} parça: yazı çıkan "
        f"{len(heard)}, komut sanılan {len(commands)} (sonuçlu {len(consequential)}), \"… mı demek istedin?\" "
        f"{len(asked)}")
    for r, key in commands:
        lp = 'yok' if r['logprob'] is None else f"{r['logprob']:.2f}"
        said = f" <- {r['text']!r}" if r.get('text') else ''
        out(f"  {r['heard']!r}{said} ({r['kind']}, {r.get('snr')}, güven {lp}): {key}")
    for r in asked:
        out(f"  soru: {r['heard']!r} ({r['kind']})")
    return {'heard': len(heard), 'commands': len(commands), 'consequential': len(consequential), 'asked': len(asked)}


def analyze(rows):
    decided = [dict(row, **decide(row)) for row in rows]
    table = collections.Counter((d['outcome'], d['snr']) for d in decided)
    totals = collections.Counter(d['outcome'] for d in decided)
    return decided, table, totals


def report(data, sweep=False, ood=True, out=print):
    import agent  # noqa: PLC0415
    import dialogue  # noqa: PLC0415
    rows = data['rows']
    decided, table, totals = analyze(rows)
    snrs = sorted({r['snr'] for r in rows}, key=lambda s: 1e9 if s is CLEAN else s, reverse=True)
    per_snr = collections.Counter(r['snr'] for r in rows)
    out(f"Tohum {data.get('seed')} · {len(rows)} satır · {data.get('source', 'piper:tr_TR-dfki-medium')} · "
        f"Whisper {data.get('model', '?')} · güven eşiği {agent.CONFIRM_LOGPROB} · "
        f"öneri eşiği {dialogue.SUGGEST_MIN}/{dialogue.SUGGEST_MARGIN}")
    out(f"{'':26}{'hepsi':>8}" + ''.join(f"{'temiz' if s is CLEAN else f'{s} dB':>8}" for s in snrs))
    for key, name in OUTCOMES:
        out(f'{name:26}{totals[key]:>8}' + ''.join(f'{table[(key, s)]:>8}' for s in snrs))
    out(f"{'satır':26}{len(rows):>8}" + ''.join(f'{per_snr[s]:>8}' for s in snrs))
    served = totals['right'] + totals['asked_right'] + totals['suggest_right']
    out(f'İstenen komuta ulaşılan: {served}/{len(rows)} ({100 * served / len(rows):.1f} %); '
        f"bunların {totals['asked_right'] + totals['suggest_right']} tanesi bir 'evet' ile.")
    recovered = [d for d in decided if d.get('recovered')]
    if recovered:
        out(f"Modelden önce kurtarılan (dialogue.recover): {len(recovered)}, doğru "
            f"{sum(d['outcome'] in ('right', 'asked_right', 'suggest_right') for d in recovered)}.")
    speakers = sorted({d.get('speaker') or '?' for d in decided})
    if len(speakers) > 1:
        out('Konuşmacı başına (ulaşılan / anlaşılmadı / yanlış yapıldı / satır):')
        for sp in speakers:
            mine = [d for d in decided if (d.get('speaker') or '?') == sp]
            ok = sum(d['outcome'] in ('right', 'asked_right', 'suggest_right') for d in mine)
            out(f"  {sp:10} {ok:>4} {sum(d['outcome'] == 'none' for d in mine):>4} "
                f"{sum(d['outcome'] == 'wrong' for d in mine):>4} {len(mine):>5}")
    out(f'Bulut izni açık olsaydı modele giden yazıya çevirme: {model_reach(rows)}/{len(rows)}.')
    state = agent.parse_device_state(DEVICE_STATE)
    taken = [d for d in decided if d['outcome'] == 'right' and d['heard'] and agent.knowledge_question(
        agent.normalize_text(d['heard']), (agent.match_intent(d['heard'], state) or ('',))[0])]
    out(f'Model açıkken soru sanılıp modele gidecek doğru komut: {len(taken)}' +
        (' (' + ', '.join(repr(d['heard']) for d in taken[:6]) + ')' if taken else ''))
    wrong_done = [d for d in decided if d['outcome'] == 'wrong']
    caught = [d for d in decided if d['outcome'] == 'asked_wrong']
    consequential = [d for d in wrong_done if d['consequential']]
    out(f'Yanlış komut yapıldı: {len(wrong_done)}, bunların sonuçlusu {len(consequential)}; '
        f'sorularak yakalanan yanlış: {len(caught)}.')
    false_sos = [d for d in decided if d['got'] == 'sos' and d['want'] != 'sos']
    true_sos = [d for d in decided if d['want'] == 'sos']
    out(f"Uydurulan SOS: {len(false_sos)} (soruldu {sum(d['outcome'] == 'asked_wrong' for d in false_sos)}, "
        f"yapıldı {sum(d['outcome'] == 'wrong' for d in false_sos)}). Gerçek SOS: {len(true_sos)} "
        f"(hemen {sum(d['outcome'] == 'right' for d in true_sos)}, "
        f"soruldu {sum(d['outcome'] == 'asked_right' for d in true_sos)}, "
        f"kaçtı {sum(d['outcome'] not in ('right', 'asked_right') for d in true_sos)}).")
    if consequential or wrong_done:
        out('\nYapılan yanlış komutlar (duyulan <- söylenen, SNR, güven):')
        for d in wrong_done:
            mark = ' [sonuçlu]' if d['consequential'] else ''
            lp = 'yok' if d['logprob'] is None else f"{d['logprob']:.2f}"
            cond = 'temiz' if d['snr'] is CLEAN else f"{d['snr']} dB"
            out(f"  {d['heard']!r} <- {d['text']!r}, {cond}, {lp}: {d['got']} (istenen {d['want']}){mark}")
    if sweep:
        out('\nGüven eşiği taraması (yalnız ses yolu; sonuçlu komutlar):')
        def lp(d):
            return d['logprob'] if d['logprob'] is not None else 0.0
        for threshold in (-0.4, -0.5, -0.6, -0.7, -0.8, -0.9):
            fs = sum(lp(d) < threshold for d in false_sos)
            ts = sum(lp(d) < threshold for d in true_sos if d['got'] == 'sos')
            cw = sum(lp(d) < threshold for d in decided if d['consequential'] and d['got'] != d['want'])
            cr = sum(lp(d) < threshold for d in decided if d['consequential'] and d['got'] == d['want'])
            out(f'  {threshold:+.1f}: uydurulan SOS sorulur {fs}/{len(false_sos)}, gerçek SOS sorulur '
                f"{ts}/{sum(d['got'] == 'sos' for d in true_sos)}; sonuçlu yanlış sorulur {cw}, sonuçlu doğru sorulur {cr}")
    if ood:
        result = out_of_domain()
        if result is None:
            out('\nKomut olmayan cümleler: veri seti yok, atlandı.')
        else:
            count, matched, suggested = result
            out(f'\nKomut olmayan {count} cümle (belgelerden): {matched} tanesi komut sözcüğü içerdiği için hızlı '
                f'yola gitti; kalan {count - matched} cümlede yanlış öneri {len(suggested)}.')
            for text, label in suggested:
                out(f'  öneri: {text!r} -> {label!r}')
    return {'totals': dict(totals), 'false_sos': len(false_sos), 'consequential_wrong': len(consequential)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--seed', type=int, help='yeni ölçüm tohumu (harcananlar: %s)' % ', '.join(map(str, SPENT_SEEDS)))
    ap.add_argument('--out', help='yazıya çevrilmiş satırların JSON dosyası')
    ap.add_argument('--from', dest='source', help='önceden üretilmiş JSON; yeniden yazıya çevirmeden raporla')
    ap.add_argument('--reuse-seed', action='store_true', help='harcanmış tohumu yine de kullan (yeniden üretim için)')
    ap.add_argument('--threads', type=int, default=8)
    ap.add_argument('--sweep', action='store_true', help='güven eşiği taraması da yazdır')
    ap.add_argument('--no-ood', action='store_true', help='komut olmayan cümleleri atla')
    ap.add_argument('--recordings', help='Piper yerine bu klasördeki kayıtlar (manifest.csv + ses dosyaları)')
    ap.add_argument('--snrs', default=','.join(map(str, SNRS)), help='gürültü koşulları, ör. temiz,5,0,-3')
    ap.add_argument('--set', dest='sentence_set', choices=('commands', 'new', 'noise', 'other', 'repeat'),
                    default='commands',
                    help='commands: 25 komut; new: 16 Ara sonrası komutlar; noise: konuşmasız parçalar; '
                         'repeat: gerçekten tekrarlanan ve uzun sözler; '
                         'other: komut olmayan gündelik sözler')
    ap.add_argument('--prompts', help='aynı sesi bu istemlerle de yazıya çevir, ör. 16dec,17dec (her biri ayrı JSON)')
    ap.add_argument('--tight', action='store_true', help='sözün önünde ve arkasında sessizlik bırakma')
    ap.add_argument('--level', type=float, default=0.0, help='kaydın düzeyi, dB (ör. -30: uzaktan, kısık konuşma)')
    ap.add_argument('--decode', help='aynı sesi bu çözücü ayarlarıyla da yazıya çevir: ' + ', '.join(DECODE))
    ap.add_argument('--model', help='Whisper modelleri, ör. small,large-v3: aynı ses her biriyle (her biri ayrı JSON); '
                                    'varsayılan sunucunun modeli (REHBER_WHISPER_MODEL, yoksa small)')
    args = ap.parse_args(argv)
    if args.source:
        datasets = [json.loads(pathlib.Path(args.source).read_text(encoding='utf-8'))]
    else:
        if args.seed is None or not args.out:
            ap.error('--seed ve --out ya da --from gerekli')
        if args.seed in SPENT_SEEDS and not args.reuse_seed:
            ap.error(f'tohum {args.seed} harcandı; yeni bir tohum seçin (ya da yeniden üretim için --reuse-seed)')
        prompts = [p.strip() for p in args.prompts.split(',')] if args.prompts else None
        if prompts and any(p not in PROMPTS for p in prompts):
            ap.error('bilinmeyen istem; seçenekler: ' + ', '.join(PROMPTS))
        decodes = [d.strip() for d in args.decode.split(',')] if args.decode else None
        if decodes and any(d not in DECODE for d in decodes):
            ap.error('bilinmeyen çözücü ayarı; seçenekler: ' + ', '.join(DECODE))
        models = [m.strip() for m in args.model.split(',') if m.strip()] if args.model else None
        built = build_corpus(args.seed, threads=args.threads, progress=lambda m: print(m, file=sys.stderr, flush=True),
                             recordings=args.recordings, snrs=parse_snrs(args.snrs), prompts=prompts,
                             sentence_set=args.sentence_set, models=models, decodes=decodes, tight=args.tight,
                             level_db=args.level)
        datasets = list(built.values()) if prompts or models or decodes else [built]
        for data in datasets:
            path = pathlib.Path(args.out)
            suffix = ([data['model'].replace('/', '_')] if models and len(models) > 1 else []) + \
                ([data['prompt_name']] if prompts else []) + ([data['decode_name']] if decodes else [])
            if suffix:
                path = path.with_name(f"{path.stem}-{'-'.join(suffix)}{path.suffix}")
            path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for data in datasets:
        kind = data.get('set', 'commands')
        if kind == 'new':
            report_new(data)
        elif kind == 'repeat':
            report_repeat(data)
        elif kind in ('noise', 'other'):
            report_noise(data)
        else:
            report(data, sweep=args.sweep, ood=not args.no_ood)
    return 0


if __name__ == '__main__':
    sys.exit(main())
