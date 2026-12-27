# Test scriptleri

Test derleyip çalıştıran giriş noktaları. Test kaynakları `tests/<grup>/` altındadır.

## Kenar kuralı, gerçek fotoğrafta (`compare_edge_rule.py`)

Aynı fotoğrafı `services/ocr/cut_frame.py` takılı ve takılı değilken okur, yalnız farkları yazar. Gemma ve kart gerekmez. Deney A'nın kendi fotoğraflarını bilerek geri çevirir ([adımlar](../../docs/tubitak-2204a/DENEY_A_HIZLI_BASLANGIC.md#önce-2-ürünle-prova)).

## "Rehber" uyandırma sözcüğü dedektörü (`eval_wake_word.py`)

**24 Ara 2026: yerini yeni ağ aldı** (aşağıda "Yeni ağ"); buradaki dedektör yalnız ağ dosyası yoksa kullanılır. Dedektör `scripts/hardware/wake_word.py`: openWakeWord'ün dondurulmuş öznitelik modelleri
(`.tools/wake-models/melspectrogram.onnx`, `embedding_model.onnx`; GitHub sürümü v0.5.1, Apache-2.0) + küçük bir
doğrulayıcı (`.tools/wake-models/rehber_verifier.npz`, 192 KiB, tek gizli katmanlı ağ). Yalnız numpy + onnxruntime
ister, `openwakeword` paketini içe aktarmaz (ön uç onunla birebir aynı, fark 0,0). 16 kHz ses -> 80 ms'de bir puan;
eşik + 1,5 sn susma. Akışlı (`process`) ve bütün söz (`detect`) yolu aynı sayıları verir.

```sh
.tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py synth   # Piper + espeak parçaları (bir kez)
.tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py eval    # bir-sesi-dışarıda-bırak, ≈11 dk CPU
.tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py train   # 4 sesle son doğrulayıcı (aynı tohum = aynı dosya)
.tools/agent-e2e/bin/python scripts/tests/eval_wake_word.py bench   # işlemci maliyeti
python3 -m unittest tests/poc/wake_word_test.py                     # numpy'lık testler; modelsiz atlar
```

Veri yalnız sentetik: `stt-eval` 4 sesi (Chatterbox, MMS, Piper dfki, Piper dfki hızlı) x 40 söz x 4 oda koşulu,
Whisper'ın duyduğu sesin aynısı; artırma Piper dfki + espeak-ng parçaları (`.tools/datasets/wake-word/pieces.npz`,
Piper her koşuda farklı ses verdiği için saklanır); `tts-speech-tr` ve ESC-50 kat 1-4 eğitim, kat 5 ölçüm. Eşik dışarıdaki
sese bakmadan, eğitim seslerinin kendi içinde bir-sesi-dışarıda-bırak puanlarından seçilir. Sonuçlar
`.tools/datasets/wake-word/results.json` (`results-piper.json`: yalnız Piper artırması). Önbellek
(`.tools/datasets/wake-word/cache`, ≈150 MB) silinebilir, yeniden üretilir.

Sonuç (11 Ara 2026, ağ doğrulayıcı, Piper + espeak artırması; Wilson %95 aralığı):

| Dışarıdaki ses | Whisper kuralı uyandı | Dedektör "Rehber" | Başka konuşma (yanlış) | "Rehber"siz bas-konuş (yanlış) |
|---|---|---|---|---|
| chatterbox | 31/36 | 34/36 | 0/44 | 0/80 |
| mms | 23/36 | 18/36 | 1/44 | 0/80 |
| piper-dfki | 22/36 | 36/36 | 0/44 | 2/80 |
| piper-dfki-fast | 26/36 | 33/36 | 0/44 | 0/80 |
| toplam | 102/144 %70,8 [62,9-77,6] | 121/144 %84,0 [77,2-89,1] | 1/176 %0,6 [0,1-3,1] | 2/320 %0,6 [0,2-2,2] |

Whisper kuralı aynı sözlerde 0/176 ve 0/320 yanlış uyandı. Dedektör ayrıca Piper/espeak cümlelerinde 17/952 (%1,8),
ESC-50 kat 5'te 10/1600 (%0,6) yanlış; uzun akışta 12 yanlış / 3,78 sa = 3,2/sa [1,6-5,5]. Dikkat: dört sesin üçü Piper
dfki'den gelir (Chatterbox da Piper dfki örneğiyle kopyalanmış). Gerçekten başka bir konuşmacı olan tek ses MMS'te
dedektör Whisper'dan kötü (18/36'ya karşı 23/36). Toplamdaki üstünlük büyük ölçüde artırmada görülmüş konuşmacıdan gelir.
"Whisper ya da dedektör" birleşimi 134/144 uyandı, 112/144 doğru iş (Whisper 99/144), 1/176 + 2/320 yanlış.
Dedektör işlemcide 80 ms adım başına 1,9 ms (bir çekirdeğin %2,3'ü); 2,5 sn'lik söz 54 ms. Whisper small CPU'da ≈1 sn.
İnsan sesiyle ve gerçek odada ölçülmedi.

### Yeni ağ: `wake_net.py`, `wake_exam.py`, `wake_hours.py` (24 Aralık 2026)

Aynı küçük ağ köprüde (`scripts/hardware/rehber_net.npz`) ve saatte (`firmware/sensors/WakeWordNet.h`) çalışır.

```sh
.tools/agent-e2e/bin/python scripts/tests/wake_voice_bank.py --help             # yapay sesler: konuşmacılar, toplu cümleler, "rehberlik"
python scripts/tests/wake_net.py --out net.npz --steps 14000 --batch 768        # eğitim (A100'de ≈11 dakika)
.tools/agent-e2e/bin/python scripts/tests/wake_exam.py --split dev --show       # köprünün bütün yolu
.tools/sound-ml/bin/python scripts/tests/wake_hours.py --int8                   # saatin ağı tek başına; saatte kaç yanlış uyanma
.tools/sound-ml/bin/python scripts/firmware/wake_net_quantize.py --net scripts/hardware/rehber_net.npz --calib 600 --header
.tools/agent-e2e/bin/python scripts/tests/wake_exam.py --human                  # insan kayıtları: yalnız toplam
```

- **Eğitim verisi:** 36.960 yapay söz (15.211'i "Rehber"), 1.599 çevre sesi, 19,7 saat. Her örneğe yankı, mikrofon rengi, televizyon ya da çevre sesi o anda karıştırılır.
- **Kör sınav** (`--split blind`, tek koşu, ayarlar önceden donduruldu): 10 konuşmacı x 24 söz x 6 koşul. Köprüde uyanma 427 → **698 / 720**, doğru iş 396 → 599, başka sözde yanlış uyanma 14 → 36. Saatin ağı tek başına 655 / 720; 3,3 saat konuşmada 3 yanlış. **Kör konuşmacılar artık harcandı:** yeni bir kör ölçüm yeni konuşmacı ister.
- **Seçim** (geliştirme sesleri, 432 "Rehber"): "rehberlik" gibi ekli sözler eğitime katılınca uyanma 424 → 420, yanlış uyanma 11 → 6 oldu. İki kat geniş ağ daha iyi değildi (422), kullanılmadı.
- **Sınır:** bütün sesler yapay. Kör konuşmacılar da aynı üç üreticiden (Piper, MMS, Chatterbox) dönüştürüldü. İnsan sesindeki sonuç bilinmiyor.

## Panel rehberi (`eval_panel_guide.py`)

Masa köprüsünün panel rehberinin (`services/ocr/panel_guide.py`) yerel Gemma ile ne kadar doğru yön verdiğini ölçer.
Kareler yapay, canlı önizleme boyunda (640x480): çizilmiş tuş takımı, asansör paneli ya da mikrodalga düğme sütunu;
arka plan, renk, yazı boyu, ±6° dönme, bulanıklık ve JPEG kalitesi rastgele. Karelerin çoğunda alttan giren bir parmak
bir düğmenin üzerinde; bir kısmında parmak yok, bir kısmında aranan düğme panelde yok. Model çağrısı üretimdekiyle aynı.
Kare başına puanlanır; üretimdeki "iki ardışık karede aynı" süzgeci burada yok.

```sh
.tools/placement-python/bin/python scripts/tests/eval_panel_guide.py --seed 5 --out /tmp/panel-eval-5.json   # ≈1 s/kare, GPU
.tools/placement-python/bin/python scripts/tests/eval_panel_guide.py --regrade /tmp/panel-eval-5.json        # modelsiz yeniden puanla
```

Harcanan tohumlar (16 Ara 2026, `gemma4:e4b-it-q4_K_M`, RTX 3070 dizüstü, tohum başına 48 kare); 1–3 geliştirme, ayrıntısı
betiğin açıklamasında:

| Tohum | Düğme | Panelde olmayan düğme | Parmak (uydurma) | Yön doğru / yarı / ters | "Bas" | Düğmede değilken "bas" |
|---|---|---|---|---|---|---|
| 1 (ilk istem) | — | "12" için 8 karenin 4'ünde "1" görüldü | 30/30 (0/18) | 17 / 4 / 0 | — | — |
| 2 | 33/46 (12 kaçtı: parmak yazının ucunu kapatıyordu, "Isı") | — | — | 14/14 doğru | — | bir kez under_finger'dan yanlış "bas" |
| 3 | 33/41 | 7/7 | 33/37 (0) | 21 / 2 / 0 | 7/11 | 1 |
| **4 (son kurallarla ilk bakış)** | **33/42** | **6/6** | **30/31 (0/17)** | **18 / 1 / 0** | **7/10** | **0** |

Tohum 4'te medyan 1,06 s; 4 düğme kaçtı, 4 kez komşu düğmenin kutusu verildi. Bilinen risk: kutu komşu düğmedeyse (≈10
karede 1) rehber parmağı oraya götürür. Sonraki tohum ≥ 5. Gerçek panelde, gerçek parmakla ve bilek kamerasıyla ölçülmedi.
