# Sensör ortak kütüphanesi

- `Tmag3001Pair.h`, `SliderCalibration.h`: TMAG3001 manyetik sensör çifti ve slider kalibrasyonu.
- `MemsMicProfile.h`: `v83` çift yüksek-SNR IP67 dijital MEMS mikrofon (`MK1` + `MK2`, 37,3 mm huzmeleme tabanı, 0 ek GPIO) ve tekli/VM3011 profilleri, RAM-only mahremiyet ve kendi-TTS susturma politikası.
- `AudioFrontEnd.h`: 10 ms alt-çerçeveli 16 kHz gerçek zamanlı net ses ön-işleme (4. derece 120 Hz Butterworth HPF, çift mikrofon huzmeleme ve tek-taraflı rüzgâr bastırma, ZCR kapılı hızlı AGC, `<= 30 ms` VAD ve `100 ms` pre-roll). `SpeechConditioner`: bas-konuş kaydı için küçük yol (120 Hz HPF + tepe sınırlayıcı; PoC'de `REHBER_POC_SPEECH_FRONTEND`). 20 Aralık ölçümleri aşağıda. Test: [audio_front_end_test.cpp](../../tests/media/audio_front_end_test.cpp).
- `SoundAlertDetector.h`: Cihaz içi 16 kHz Hann pencereli Goertzel çevre sesi tanıma (yangın/duman alarmı, acil araç sireni, korna, kapı zili), cam/seramik kırılması (`SoundAlert::GlassBreak`, aşağıda) ve çaydanlık düdüğü (`SoundAlert::Kettle`, kural; gerçek veriyle ölçülmedi, aşağıda). Test: [sound_alert_detector_test.cpp](../../tests/media/sound_alert_detector_test.cpp).
- `LogMel.h`, `SoundClassifier.h`, `SoundModelWeights.h` (üretilir), `SoundRecognizer.h`: Apple "Ses Tanıma" benzeri öğrenen ses sınıflandırıcısı (kapı tıklatma, öksürük, bebek, köpek, kedi, akan su, bip; cam/siren/kornada kurallarla birlikte) ve karar katmanı. Aşağıda: "Ses tanıma". Test: [sound_recognizer_test.cpp](../../tests/media/sound_recognizer_test.cpp).
- `SoundActivityGate.h`: sınıflandırıcının önündeki "dinlenecek bir şey var mı" kapısı (sessiz odada çıkarım yapılmaz). `SoundClassifierInt8.h`, `SoundModelWeightsInt8.h` (üretilir): aynı ağın int8 sürümü, varsayılan değil. İkisi de aşağıda: "Ses tanıma: 20 Aralık 2026". Test: [sound_classifier_int8_test.cpp](../../tests/media/sound_classifier_int8_test.cpp).
- `GimbalAim.h`: İki eksenli kamera hedefleme. Mevcut tambur eksenine önkol ekseni etrafında yuvarlanma eklenir. Kamera → gövde kinematiği `CameraMount.h` ile uyumludur. Menzil kırpmalı ters kinematik vardır. `AttitudeFilter` ile 50 Hz tutma, hız sınırı ve ölü bant uygulanır. Sunucunun yazı merkezi o karenin duruş etiketiyle hedefe çevrilir (`lockOnImagePoint`). `steady()` çekim anını seçer. Arduino bağımlılığı yok. Test ve benzetim: [gimbal_aim_test.cpp](../../tests/media/gimbal_aim_test.cpp). Tasarım: [COK_EKSENLI_KAMERA.md](../../docs/architecture/COK_EKSENLI_KAMERA.md).
- `ObstacleRanger.h`: Bilekteki ToF sensöründen (VL53L1X sınıfı, ≈4 m) baş/göğüs hizası engel uyarısı, "dokunsal sonar". ST ULD durum kodu eşlemesi, 3'lük ortanca süzgeç, profile göre acil/yakın/uzak bölgeleri ve histerezis, yakınlaştıkça kısalan darbe periyodu, **çarpışmaya kalan süreye (TTC) göre acil uyarı** (kararlı ışın okumalarından kapanma hızı; standart 1,5 sn, çocuk/kıdemli 2,0 sn, uzman 1,2 sn), IMU eğimiyle zemin/tavan ayıklama (zemin 27° koninin alt kenarıyla ve dirsek çevresinde dönen bilek yüksekliğiyle denetlenir) ve baş hizası işareti, yere bakarken ya da 300°/s'den hızlı kol hareketinde susma (yürüyüşteki normal kol sallanmasında artık susmaz), ayakta dururken yalnız acil giriş uyarısı, hız sınırlı `urgentEvent`. Arduino bağımlılığı yok. Test: [obstacle_ranger_test.cpp](../../tests/media/obstacle_ranger_test.cpp), [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp), [obstacle_ranger_ttc_test.cpp](../../tests/media/obstacle_ranger_ttc_test.cpp). Benzetim ölçümü: aşağıda. Donanım notu: [poc-tof-engel](../../hardware/v10/research/poc-tof-engel/README.md).

## Cam kırılması: `SoundAlert::GlassBreak` (7 Aralık 2026)

Durum: **ilk sürüm.** Yalnız hazır veri kümesi kayıtlarında ölçüldü. Bilek mikrofonunda, gerçek kırılmada ve otobüste/metroda ölçülmedi. Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](../../docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md).

**Arayüz.** `SoundAlert::GlassBreak` enum'un sonuna eklendi (`= 5`); diğer değerler değişmedi. Mesaj: "Dikkat! Cam kırılma sesi duydum. Yerde kırık parça olabilir; olduğun yerde dur." Titreşim: `TactonId::AlertGlass`. Bekleme süresi (4 s), hoparlör susturması ve yankı kuyruğu diğer uyarılarla aynıdır. Karar, olay sönünce ya da en geç 1,5 s sonra verilir. Tanı için `lastGlassEvent()` son olayın özelliklerini ve puanını verir.

**Ne arar.** 20 ms'lik çerçevede Goertzel bankasına ek olarak yalnız birinci fark `d[n] = x[n] − x[n−1]` (yüksek geçiren) üzerinden ucuz özellikler hesaplanır:
- **Darbe:** yüksek frekans gücü uyarlanır tabanın ≥ 15 dB, önceki çerçevenin ≥ 7,8 dB üstüne çıkar ve rms ≥ 150 olur. Olay en çok 1,5 s izlenir.
- **Sönüm:** olay 1,5 s içinde söner (3 çerçeve "tepe − 20 dB" ya da "taban + 6 dB" altında). Söndükten önce ≥ 8 dB azalmış olmalı ve enerjisi olayın ilk yarısında toplanmalı. Bunlar uzayan ya da birden kesilen tıslamayı (fren havası, yağmur, süpürge, su, sprey) eler.
- **Geniş bant:** yüksek frekans payı ≥ 0,25 ve `d`'nin "frekans ağırlık merkezi" ≥ 0,5 (beyaz gürültü 0,75; 1 kHz altı 0,04).
- **Ton değil:** 2. ve 6. derece LPC kestirim kazancı küçük. Duman alarmı, bip, kuş ve cırcır böceği 2. dereceye, anahtar/bozuk para/çatal-bıçak tınısı 6. dereceye takılır.
- **Süre:** tepe − 20 dB üstünde ≥ 5 çerçeve (tek tık ya da tek vuruş değil).
- **Puan:** 11 olay özelliğinin doğrusal toplamı (L2 lojistik regresyon, yalnız 1–3. dilimlerde, −20/0/+12 dB kazançlarla uyduruldu). En büyük katkılar: frekans ağırlık merkezi (+), tonallık (−), etkin çerçeve sayısı (+), 1 ms "tıkırtı" yoğunluğu (−).

**Verinin gösterdiği.** Görev tanımında "çok sayıda kısa tıkırtı" cam belirtisi sayılmıştı. ESC-50'de tersi çıktı: kırılmanın ana kısmı 1–2 ms çözünürlükte yoğun, düzgün bir gürültü patlamasıdır. Kutu açma, fare/klavye tıkı ve saat tıkırtısı daha "tıkırtılı"dır. Bu yüzden tıkırtı ve tepe/ortalama oranı puanı **düşürür**.

**Yöntem.**
- Veri: ESC-50, 2000 × 5 s, 50 sınıf, 40'ar kayıt, 5 dilim. Ses depoya girmez; `.tools/datasets/esc50/` altına indirilir.
- 44,1 kHz kayıtlar numpy ile 16 kHz'e indirildi: 160/441 çok fazlı Kaiser sinc, geçiş bandı 7,2–8 kHz, ~80 dB söndürme, öz-sınamalı.
- Her kayıt, gerçek başlığı içeren [glass_break_eval.cpp](../../scripts/tests/glass_break_eval.cpp) ile taze bir algılayıcıdan geçer. Kayıtta en az bir `GlassBreak` varsa "algılandı" sayılır.
- Bütün seçimler (özellikler, kapılar, ağırlıklar, eşik) yalnız 1–3. dilimlerde yapıldı. Eşik, 1–3. dilimlerdeki 1176 cam dışı kayıttan 2'si geçecek biçimde kondu.
- Zarf kapıları ve 6. derece ton kapısı, ağırlıklardan sonra eklendi. Nedeni sentetik denemelerdi: kısa tıslama patlaması ve anahtar şıngırtısı. Ağırlıklar ve eşik değişmedi. Bu kapılar 1–3. dilimlerde hiçbir kararı değiştirmedi.
- 4–5. dilimler kod dondurulduktan sonra **bir kez** koşuldu. Sonra hiçbir şey değiştirilmedi.
- Gürültü: her cam kaydı aynı dilimlerden rastgele 4 `engine` / `train` / `rain` kaydıyla 10 ve 0 dB SNR'de karıştırıldı. Gürültü camdan 2 s önce başlar.

**Sonuç: ayrı tutulan 4–5. dilimler (tek koşu).**

| Koşul | Cam algılama | Yanlış alarm (784 cam dışı kayıt, 1,09 sa) |
|---|---|---|
| 0 dB kazanç | **4/16** (%25; %95 GA %10–49) | **1 kayıt** (`train`): 0,92/sa (%95 üst sınır 4,4/sa) |
| −20 dB | 2/16 | 1 (`train`) |
| +12 dB (kırpılarak) | 7/16 | 2 (`train`, `can_opening`) |
| `engine` 10 / 0 dB SNR | 3/64 / 0/64 | – |
| `train` 10 / 0 dB SNR | 9/64 / 3/64 | gürültü girişinde 6 / 3, hepsi aynı `train` kaydından |
| `rain` 10 / 0 dB SNR | 2/64 / 0/64 | – |

Ayar verisi (1–3. dilimler; bilgi için, iyimser): 0 dB'de 12/24, yanlış alarm 2/1176 (`church_bells`, `snoring`; 1,22/sa). −20 dB'de 9/24 ve 0; +12 dB'de 10/24 ve 3 (+`can_opening`). 10 dB SNR'de 10–15/96, 0 dB'de 1–5/96. İç içe dilim-dışı tahmin 11–12/24 idi. Ayrı tutulan sonuç bunun yarısı; 16 kayıtla belirsizlik büyük.

**Neden kaçırıyor** (4–5. dilimler, tanı; ayar değil):
- 12 kaçağın hepsi puanda kaldı; 4'ünün puanı eşiğin en çok 0,65 altındaydı.
- 5'i kısa kırılma (≤ 11 etkin çerçeve, ≈ 0,2 s).
- 3'ü düşük frekans ağırlıklı.
- 3'ü çınlayan kırılma; bunlar 6. derece ton kapısına da takıldı.
- Gürültüde taban yükseldiği için darbe ve sönüm küçülür, puan düşer. 10 dB SNR'de bile algılama %3–14'tür.

**Yanlış alarm veren sesler.**
- ESC-50: bir tren kaydı (yumuşak sönen geniş bant tıslama), kilise çanı, horlama, +12 dB'de kutu açma.
- Sentetik denemeler (ESC-50'de bu sınıflar yok):
  - Yere saçılan çok sayıda bozuk para ya da çatal-bıçak (≥ 60 vuruş/0,6 s): çoğunlukla **cam sanılır**.
  - 25 vuruşluk anahtar sallama: 20 denemenin 5–11'inde cam sanılır.
  - Seyrek anahtar şıngırtısı (8 vuruş): 0–2/20.
  - Çok yankılı salonda tek el çırpma (RT60 ≈ 0,8 s): cam sanılır. Normal odada (≈ 0,3 s) sanılmaz.
  - Keskin başlayıp 1 s içinde yumuşakça sönen her geniş bant tıslama cam sanılabilir.
- Saat başı oranlar, her 5 s'de bir ses olayı bulunan yoğun kayıtlar içindir; gündelik yaşamdaki oran değildir.

**Sınırlar.**
- Veri kümesi kayıtları bilek mikrofonu değildir: mesafe, kol hareketi, giysi sürtünmesi, rüzgâr, PDM mikrofonun +12 dB kazancı ve kırpılması farklıdır. Donanımda ve gerçek bir otobüste ölçülmedi.
- ESC-50 kayıtları sıklıkla sayısal sessizlikten başlar; bu, darbe/taban özelliklerini şişirir. Puan bu yüzden sınırlandı ve kazanç taramasıyla uyduruldu.
- Gürültüde zayıf: toplu taşımada çoğu kırılma kaçırılır.
- Algılama bir **güvence değildir**. Ses yoksa "kırılma yok" denemez. Bileklik hiçbir zaman "yer güvenli" demez.
- Daha iyisi için cihaz için küçük bir log-mel CNN ya da anahtar/para/çatal-bıçak, otobüs freni ve bilek kayıtlarıyla genişletilmiş bir veri kümesi gerekir. Log-mel CNN eklendi (aşağıda "Ses tanıma"): 5 katlı CV'de cam, kural VEYA model 30/40.

**Maliyet.**
- Örnek başına ~19 ek kayan nokta işlemi. Etkin çerçevede bir 6. derece Levinson ve 3 `log10f`; olay sonunda ~6 aşkın işlev çağrısı. Tablo, yığın (heap) ve IRAM kullanımı yok.
- `SoundAlertDetector` 1376 → 1516 B (statik). Çerçeve başına yığında ~0,2 KB. ESP32 kodu ~+3,2 KB.
- Xtensa çıktısında örnek döngüsü ~104 → ~145 komut. 240 MHz'de kestirim: çerçeve başına ~0,06–0,08 ms ek (20 ms'nin %0,4'ü). Donanımda ölçülmedi.
- Bilgisayarda (x86, `-O2`) ölçülen: 1,8 → 1,9 µs/çerçeve; vektörleştirme kapalı 1,7 → 2,4 µs.

**Çalıştırma.**
```
.tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --download --folds 1,2,3   # indir + ayar verisi
.tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --folds 4,5 --json .tools/datasets/esc50/reports/glass_break_heldout_folds45.json
.tools/placement-python/bin/python -I scripts/tests/eval_glass_break.py --selftest                 # yeniden örnekleyici
```
İlk çalıştırma 2000 kaydı (~845 MB) indirir ve 16 kHz önbelleğini (~315 MB) üretir; birkaç dakika sürer. Sonraki koşular ~5 s sürer. `--no-robustness` yalnız temiz koşuyu yapar.

**Atıf ve lisans.** K. J. Piczak, "ESC: Dataset for Environmental Sound Classification", *Proc. 23rd ACM Int. Conf. on Multimedia*, 2015, doi:10.1145/2733373.2806390. Veri: https://github.com/karolpiczak/ESC-50, **CC BY-NC 3.0** (ticari olmayan kullanım; kayıtlar freesound.org'dan). Ses dosyaları depoya konmaz; yalnız ölçüm sonuçları buradadır.

**Entegrasyon.** `PocRuntime.h` `onSoundAlert` camda kendi konuşmasını, 60 s arama teklifini ve sessiz kipte yalnız titreşimi uygular.

## Ses tanıma: log-mel + küçük CNN + kurallar (7 Aralık 2026)

Durum: **ilk sürüm.** Yalnız ESC-50 kayıtlarında ve sentetik Türkçe konuşmada ölçüldü. Bilek mikrofonunda, donanımda ve kullanıcıyla denenmedi. Tasarım: [SES_TANIMA.md](../../docs/architecture/SES_TANIMA.md).

**Ne yapar.**
- İki katman var:
  - Kurallar (`SoundAlertDetector`): duman, siren, korna, kapı zili, cam, çaydanlık.
  - Öğrenen sınıflandırıcı: 11 çıktı. "Diğer" + kapı tıklatma, öksürük, bebek ağlaması, köpek, kedi, akan su, bip/çalar saat, cam, siren, korna.
- Camda iki kaynak VEYA ile birleşir. Sirende kural tek başına yetmez (24 Aralık): model de 1 s içinde sirene en az 0,5 vermelidir; model hiç çalışmıyorsa ya da 2 s'dir pencere gelmediyse kural tek başına uyarır. Aynı olayı ikisi de duyarsa sınıfın bekleme süresi tek uyarı bırakır. Korna yalnız modelden gelir (aşağıdaki karar).
- Karar (`SoundRecognizer`), sınıf başına:
  - Olasılık eşiği ve "son 3 pencerenin k'sı" (k = 1 ya da 2). Pencere 1 s, 0,5 s'de bir.
  - Bekleme süresi: öksürük, bebek, köpek, kedi, bip 30 s; tıklatma 10 s; su ve çaydanlık 60 s; cam 20 s; siren 15 s; korna, duman, zil 4 s.
  - Hoparlör susturması: kendi sesimizle (ya da titreşimle) ya da ardındaki 300 ms yankıyla çakışan pencere sınıflandırılmaz ve "k'sı" sayacını sıfırlar. Kurallar bugünkü gibi kendini susturur.
  - Atlanan pencere (sınıflandırıcı yetişemedi) sayacı sıfırlar; onay iki pencere arasında boşlukla kurulmaz.
  - Maske: açık olmayan ses hiç verilmez. Maskenin sahibi çalışma zamanıdır; `setEnabledMask()` yalnız iş kazandırır.
- Bir pencerede yalnız bir uyarı: önce güvenlik sesi (cam, siren, korna), sonra en olası ses. Onaylanmış öteki ses sonraki pencerede gelir.

**Dosyalar.**
- `LogMel.h`: 16 kHz, 20 ms adım (320 örnek). Son 512 örnek (32 ms), periyodik Hann, 512 noktalı gerçek FFT, 40 mel bandı (HTK, 60–7000 Hz), `ln(mel + 1e-5)`.
  - 7 kHz üstü alınmadı. ESC-50'nin yeniden örnekleyicisi 7,2 kHz'e kadar düz; ESP32 PDM süzgecinin 7 kHz üstündeki davranışı bilinmiyor. Bantlar orada sesi değil süzgeci öğrenirdi.
  - Taban `1e-5`, PoC'nin +12 dB kazancında sessiz bir odanın düzeyine yakın (≈ −80 dBFS beyaz gürültü). Böylece kayıtlardaki sayısal sessizlik ile mikrofonun öz gürültüsü benzer değer verir.
  - Numpy ikizi: `scripts/firmware/sound_features.py`. Eşlik: en büyük fark 1,3·10⁻⁴ (ln birimi).
- `SoundClassifier.h`: sıfır yığın, yalnız float. Ağırlıklar flaşta. Etkinleştirmeler çağıranın verdiği karalama alanında (PSRAM olabilir). Derinlemesine evrişimin çıktısı satır satır üretilip hemen noktasal evrişime verilir; bütünü hiç bellekte durmaz. PyTorch ile eşlik: gönderilen modelde logit farkı 2,4·10⁻⁶.
- `SoundModelWeights.h`: üretilir, elle düzenlenmez. BatchNorm katlanmış ağırlıklar (tek düz dizi), mimari sabitleri, çıktı → `SoundAlert` eşlemesi, CV'de seçilen eşikler.
- `SoundRecognizer.h`:
  - `SoundFrontEnd`: okuyucu görevin işi (kurallar + log-mel + halka + pencere kopyası).
  - `SoundWindowMailbox`: tek yazar / tek okur, tek yuvalı posta kutusu. Yuva doluysa yeni pencere düşer ve sayılır.
  - `SoundRecognizer`: karar mantığının tek sahibi.
  - `SoundPipeline`: hepsi tek iş parçacığında (host testi ve ölçüm).

**Cihazda iş bölümü** (başlıkta RTOS çağrısı yok):
1. Mikrofon okuyucu görevi (öncelik 4, 3 KB yığın; çerçeve başına bütçe ≤ 2 ms): her 20 ms'de `SoundFrontEnd::processFrame(çerçeve, millis(), hoparlör_ya_da_titreşim, &kutu)`. Kurallar, bir log-mel adımı, halka. 25 çerçevede bir son 50 çerçeveyi (8 KB) kutuya kopyalar. Sınıflandırma burada yapılmaz. Kural uyarısı ses görevine kuyrukla gider.
2. Ses görevi (düşük öncelik, ~3 KB yığın): kural kuyruğu → `onRuleAlert()`; kutudaki pencere → `SoundClassifier::classify()` + `onModelWindow()` → `release()`. Son uyarılar bugünkü `pollAlert()` kuyruğuna gider.
3. Çalışma zamanı: konuşma, titreşim ve maske.

**Model.**
- Giriş 50 × 40 log-mel (1 s), bant başına sabit ölçekleme. Gövde: 3×3 evrişim, adım 2, 16 kanal. Beş derinlemesine ayrılabilir blok (3×3 derinlemesine + 1×1 noktasal, ReLU): çıkış kanalı/adım 48/2, 48/1, 56/1, 96/2, 96/1. Ortalama havuz, 11 çıktılı tam bağlı katman, softmax.
- 24 643 ağırlık: 98 572 B float32 (flaşta). Pencere başına 1 511 496 çarpma-toplama. Karalama alanı 63 424 B.
- float32 seçildi: 150 KB bütçesine sığıyor ve PyTorch ile birebir eşlik veriyor. int8 sürümü 20 Aralık'ta eklendi ve ölçüldü (aşağıda); cihazda hızı ölçülmediği için varsayılan hâlâ float.
- Etkinleştirme bütçesi (≤ 64 KB) mimariyi belirledi: gövde 16 kanal, en geniş ara katman 13 × 10 × 56.

**Bugünkü model: `final2` (24 Aralık 2026).** Aşağıdaki tablolar 7 Aralık'taki ilk modelin (`final1`/`cv1`) kaydıdır; yenisinin ölçümü burada. Mimari, giriş ve ağ boyu aynı. Eğitime sınıf başına 240 yapay siren ve 240 yapay korna katıldı (`sound_synth.py`: hesapla üretilir, indirilen veri yoktur, doğrulama ve test katlarına girmez); karışan sesler 1,5 kat sık seçildi. Aynı 5 kat, aynı saat kodu, kural sireninde model onayı ikisinde de açık (raporlar: `sound_model_cv_20261224_siren.json`, `…_devE.json`):

| 40 kayıttan yakalanan | Tıklatma | Öksürük | Bebek | Köpek | Kedi | Su | Bip | Cam | Siren | Korna | Toplam | "Diğer"de uyarı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Önceki model | 28 | 27 | 29 | 29 | 22 | 31 | 27 | 30 | 24 | 24 | 271/400 | 79 (35,5/sa) |
| **Yeni model** | 31 | **17** | 29 | 28 | 23 | 32 | 32 | 27 | **28** | 25 | 272/400 | **59 (26,5/sa)** |
| Yeni modelde yanlış kayıt | 9 | 6 | 10 | 5 | 6 | 3 | 6 | 6 | 7 | 9 | | |

- Toplam yakalama aynı; güvenlik sesleri iyileşti, yanlış uyarı dörtte bir azaldı. Siren gürültünün çoğunda da daha iyi: motor 0 dB'de 12 → 18, yağmur 0 dB'de 7 → 12, +12 dB'de 23 → 30; yalnız yağmur 10 dB'de 25 → 24.
- **Bedeli:** öksürük 27 → 17, cam 30 → 27 (yanlış kayıt 16 → 6). Motor ve tren 0 dB'de toplam 171 → 164 ve 151 → 141.
- 53 dk Türkçe konuşmada yanlış uyarı yok (0 ve +12 dB). int8 sürümü 267/400; varsayılan olarak kapalı.
- **Bu bir geliştirme ölçümüdür:** bütün katlar önceden görülmüştü ve bugün üç yeni tarif denenip en iyisi seçildi. Sınıf başına 40 kayıtta 4 kayıtlık fark tek başına şans payının içindedir. Kartta, bilek mikrofonuyla ve sokakta denenmedi.
- Yeniden üretme: `.tools/tts-chatterbox/bin/python -I scripts/firmware/sound_model_train.py --final --run final2 --cv-run devE --bank 196608 --synth 240 --hard-neg 1.5 --device cuda`. Bölünmeler aynı tarifin deneme betiğiyle eğitildi (`.tools/datasets/sound-models/devE/sesE.py`).

**Eğitim** (`scripts/firmware/sound_model_train.py`; ilk model):
- Veri: ESC-50, 2000 × 5 s, 50 sınıf, 40'ar kayıt, 5 kat.
- Eşleme: `door_wood_knock` → tıklatma, `coughing` → öksürük, `crying_baby` → bebek, `dog`, `cat`, `pouring_water` → akan su, `clock_alarm` → bip, `glass_breaking` → cam, `siren`, `car_horn`. Diğer 40 sınıf → "Diğer".
  - `water_drops` "Diğer"de kaldı: seyrek damla, tıkırtı dizisidir (klavye, saat, pervaza yağmur). Akan su sayılsaydı model "tıkırtı dizisi = su" öğrenirdi.
  - `toilet_flush`, `rain`, `sea_waves` da "Diğer"de. Bunlarda çıkan "su" uyarısı yanlış alarm sayıldı.
- Türkçe konuşma negatifleri (`sound_model_speech.py`): 600 cümle, 50,2 dk. Piper `tr_TR-dfki-medium` (29,0 dk; farklı hız ve gürültü ayarları) ve espeak-ng `tr` (21,2 dk; erkek/kadın varyantları, farklı hız ve perde). Cümleler: 60 elle yazılmış gündelik cümle + depodaki Türkçe belgelerden ayıklananlar. Kat = cümle sırası mod 5 + 1.
- Örnekleme: %50 hedef ses (10 sınıfa eşit), %35 ESC-50 "Diğer", %15 konuşma. Hedef pencere, olayın bir çerçevesi (tepenin 20 dB içinde) pencerenin rastgele yerine düşecek biçimde seçilir: zaman kaydırma budur. Olaysız kısımlar hedef sayılmaz.
- Artırma (örnek başına belirlenimci tohum):
  - Kazanç −20…+12 dB, int16'ya kırpılarak.
  - %50: ESC-50 ortam sesleriyle karıştırma, 0–20 dB SNR (yağmur, rüzgâr, motor, tren, ateş, dalga, uçak, helikopter, süpürge, çamaşır makinesi, böcek). %12: arka planda konuşma, 5–20 dB.
  - %70: rastgele EQ (±3 dB/oktav eğim, ±8 dB geniş tepe, 40–400 Hz yüksek geçiren, 4,5–8 kHz alçak geçiren). Bilek mikrofonunun tepkisi bilinmiyor.
  - %50: hız ±%8 (konuşmada ±%25: perde de değişir, kadın/çocuk sesine yaklaşır).
  - Mikrofon öz gürültüsü −95…−70 dBFS.
- 60 dönem × 16 384 pencere, toplu 128, AdamW (3·10⁻³, ağırlık azaltma 10⁻²), OneCycle, etiket yumuşatma 0,05. Bir bölünme ≈ 6,5 dk (16 çekirdek CPU).
- Tarif test katlarına bakmadan sabitlendi. Geliştirmede yalnız 1. bölünmenin doğrulama katı (2. kat) görüldü. Ölçüm betiği sınanırken 1. test katının sonucu bir kez görüldü; ardından tarifte ve eşik kuralında hiçbir şey değişmedi.

**Yöntem (ölçüm)** (`scripts/firmware/sound_model_eval.py`):
- 5 katlı çapraz doğrulama. Test katı k için doğrulama katı k mod 5 + 1, eğitim kalan 3 kat. Test katı eğitimde, karıştırılan gürültüde ve eşik seçiminde kullanılmadı.
- Eşikler doğrulama katında seçildi. Her sınıf için (eşik 0,30–0,95; k ∈ {1, 2}) seçenekleri arasından: doğrulama katının öteki bütün kayıtlarında ve doğrulama konuşmasında en çok 1 yanlış alarm verenler içinde en çok kaydı yakalayan. Eşitlikte daha az yanlış alarm, sonra daha yüksek eşik.
- Ölçüm cihazdaki C++ yolundan geçer: [sound_model_eval.cpp](../../scripts/firmware/sound_model_eval.cpp) gerçek başlıkları (kurallar + LogMel + sınıflandırıcı + karar) çalıştırır. CV modelleri ham float32 olarak yüklenir. Her kayıt taze bir boru hattıyla (sessizlikten sonra geliyormuş gibi) koşulur.
- Kayıt düzeyi: kendi sınıfında en az bir uyarı alan kayıt "yakalandı". Kesinlik: o sınıfın uyarısını alan kayıtlardan doğru olanların payı.
- Saatlik yanlış alarm: 1600 "Diğer" kaydı (2,22 sa) ve 53 dk'lık konuşma akışı (50,2 dk konuşma, cümle aralarında 0,3 s sessizlik). Her bölünme kendi test katının kayıtları ve cümleleriyle.
- Sağlamlık: hedef kayıtları test katının `engine` / `train` / `rain` kayıtlarıyla 10 ve 0 dB SNR'de karıştırıldı. Gürültü olaydan 2 s önce başlar; yalnız olaydan sonraki uyarı sayılır. Bütün kayıtlar −20 ve +12 dB kazançla da koşuldu.
- **ESC-50'nin 4–5. katları**, eski elle ayarlı cam algılayıcısının test kümesi olarak bir kez kullanılmıştı (yukarıda). Model için bunlar sıradan CV katlarıdır. Kural cam algılayıcısı 1–3. katlarda ayarlandığı için "yalnız kural" cam sonucu o katlarda iyimserdir.

**Sonuç: 5 test katının toplamı, temiz koşul, VEYA birleşimi** (rapor: `.tools/datasets/esc50/reports/sound_model_cv1.json`). Her sınıfta 40 kayıt. Duyarlılık = kendi sınıfında en az bir uyarı alan kayıt; %95 Wilson güven aralığı (GA). Kesinlik = o sınıfın uyarısını alan kayıtlardan doğru olanlar.

| Ses | Yakalanan | %95 GA | Kesinlik | Yanlış uyarı alan kayıtlar (en çok) |
|---|---|---|---|---|
| Kapı tıklatma | 28/40 | %55–82 | 28/41 | ayak sesi 6, alkış 3 |
| Öksürük | 27/40 | %52–80 | 27/37 | hapşırma 5, gülme 2 |
| Bebek ağlaması | 29/40 | %57–84 | 29/40 | gıcırdayan kapı 5, tavuk 2, kedi 2 |
| Köpek | 29/40 | %57–84 | 29/34 | birer: bebek, kurbağa, damla, karga, saat tıkırtısı |
| Kedi | **22/40** | %40–69 | 22/27 | gıcırdayan kapı 2 |
| Akan su | 31/40 | %62–88 | 31/37 | birer: diş fırçalama, siren, kurbağa, yudumlama, sifon, damla |
| Bip / çalar saat | 27/40 | %52–80 | 27/32 | birer: cam, kuş, kapı gıcırtısı, horoz, cırcır |
| Cam (VEYA) | 30/40 | %60–86 | 30/46 | kutu açma 3, kuş 3, havai fişek 2, çıtırdayan ateş 2 |
| Siren (VEYA; 24 Aralık'tan önce) | 25/40 | %47–76 | 25/41 | çan, kedi, horoz, gülme, bebek (2'şer) |
| Korna (VEYA) | 24/40 | %45–74 | **24/73** | siren 11, bebek 9, çan 6, inek 4, koyun 4, testere 3 |

- Model en zayıf kedide (22/40). Kapı tıklatma ayak sesine ve alkışa, öksürük hapşırmaya, bebek gıcırdayan kapıya karışıyor.
- Eşikler bölünmeden bölünmeye çok değişti (ör. köpek 0,30–0,95). Doğrulama katında sınıf başına yalnız 8 kayıt var; seçim gürültülü.

**Yanlış alarm, saat başına** (temiz, 0 dB):

| Ses kaynağı | Süre | Uyarı | Saatte (%95 üst sınır) | Dağılım |
|---|---|---|---|---|
| ESC-50 "Diğer" (40 sınıf), VEYA | 2,22 sa | 104 | 46,8 (55,1) | korna kural 18 + model 11, tıklatma 13, cam model 11 + kural 3, öksürük 10, bebek 9, siren kural 7 + model 4, su 5, kedi 5, bip 4, köpek 4 |
| ESC-50 "Diğer", yalnız model | 2,22 sa | 76 | 34,2 (41,4) | yukarıdakinin model kısmı |
| Türkçe konuşma (Piper + espeak-ng) | 53 dk | 1 | 1,1 (5,3) | korna, **kural** |
| Aynı konuşma, +12 dB | 53 dk | 2 | 2,3 (7,1) | korna kural 1, kedi model 1 |

- Konuşmada model hiç uyarı vermedi (0 dB); +12 dB'de bir "kedi" verdi.
- ESC-50 "Diğer" kayıtlarının her biri 5 s'lik yoğun bir ses olayıdır (havlama dışı hayvanlar, aletler, araçlar). Saat başı oran gündelik yaşamdaki oran değildir; daha çok "olay başına" hata gibi okunmalıdır.
- Varsayılan açık sesler (duman, siren, korna, zil, cam, tıklatma) "Diğer"de 67 uyarı verdi (30/sa). Bunun 28'i bugünkü kural algılayıcılarından (korna 18, siren 7, cam 3).
- Kapı zili kuralı (ESC-50'de zil yok) 3 hedef kayıtta uyarı verdi: kedi 2, siren 1. Duman ve çaydanlık kuralları hiç uyarı vermedi.

**Cam, siren, korna: kural / model / VEYA** (temiz; yanlış kayıt = o uyarıyı alan başka sınıftan kayıtlar):

| Ses | Yalnız kural | Yalnız model | VEYA |
|---|---|---|---|
| Cam | 16/40, 3 yanlış kayıt | 26/40, 13 | 30/40, 16 |
| Siren | 8/40, 13 | 21/40, 4 | 25/40, 16 |
| Korna | **2/40, 39** | 24/40, 11 | 24/40, 49 |

- Camda birleşim işe yarıyor: kural 4 kaydı ekliyor, az yanlış getiriyor. Ancak kural cam algılayıcısı 1–3. katlarda ayarlandı; "yalnız kural" ve VEYA cam sonuçları o katlarda iyimser.
- Sirende kural 4 kayıt ekliyor ama 12 yanlış kayıt getiriyor. **Karar (24 Ara 2026):** kural sireni ancak model onaylarsa duyurulur (`SoundClassPolicy::ruleSupport = 0,5`). Aynı ölçümle (rapor: `sound_model_cv_20261224_siren.json`):

  | Siren | Yakalanan | Yanlış kayıt |
  |---|---|---|
  | Önce (VEYA) | 25/40 | 16 |
  | Şimdi (kural + model onayı, ya da model) | 24/40 | **5** (çan 2; kedi, rüzgâr, helikopter 1'er) |

  "Diğer" kayıtlarında toplam uyarı 79 (35,5/sa); korna kuralı kapalı eski düzende 86'ydı. Gürültüde siren aynı kaldı ya da 1 kayıt oynadı. Eşik ince ayarla seçilmedi (0,3–0,5 arasında sonuç benzer), ama bütün katlar önceden görülmüştü: bu bir geliştirme ölçümüdür, gerçek sokakta denenmedi.
- **Kornada kural katmanı ESC-50'de işe yaramıyor:** 2/40 yakalıyor, 39 kayıtta yanlış uyarı veriyor (siren, bebek, çan, inek, koyun: 420–960 Hz'de harmonik sesler). Birleşim kornada bir şey kazandırmıyor. **Karar (7 Ara 2026):** `SoundRecognizer` varsayılanında korna yalnız modelden gelir (`fromRule = false`): yalnız model 24/40 yakalıyor, 11 yanlış kayıt veriyor. Bu karar test katlarındaki sonuca bakılarak verildi; korna sayıları bu yüzden iyimser, bilek kayıtlarıyla yeniden bakılmalı. Konuşmadaki tek yanlış alarm da korna kuralındandı. v84'ün `MultimodalRuntime`'ı 20 Aralık 2026'ya kadar yalnız `SoundAlertDetector`'ı kullanıyordu; artık o da `SoundRecognizer`'dan geçer ve korna kuralı orada da kapalıdır.

**Seviye** (bütün kayıtlar; yakalanan /40 ve "Diğer"deki uyarılar):

| Kazanç | Tıklatma | Öksürük | Bebek | Köpek | Kedi | Su | Bip | Cam | Siren | Korna | "Diğer"de uyarı |
|---|---|---|---|---|---|---|---|---|---|---|---|
| −20 dB | 20 | 25 | 24 | 26 | 24 | 32 | 29 | 25 | 22 | 16 | 55 (24,8/sa) |
| 0 dB | 28 | 27 | 29 | 29 | 22 | 31 | 27 | 30 | 25 | 24 | 104 (46,8/sa) |
| +12 dB (kırpılarak) | 30 | 26 | 26 | 25 | 20 | 28 | 21 | 30 | 26 | 28 | 134 (60,3/sa) |

- Yüksek seviye yanlış alarmı artırıyor (+12 dB'de %29 fazla). Kırpılmış ses eğitimde azdı.

**Gürültü** (her hedef kayıt test katından rastgele bir gürültü kaydıyla; yakalanan / 400, temizde 272/400):

| Gürültü | 10 dB SNR | 0 dB SNR | Gürültü girişinde (2 s) yanlış uyarı, 10 / 0 dB |
|---|---|---|---|
| `engine` | 240 | 171 | 0 / 0 |
| `train` | 246 | 151 | 12 / 11 |
| `rain` | 234 | 98 | 0 / 1 |

- 10 dB'de temiz sonucun %86–90'ı kalıyor. 0 dB'de motor ve trende %55–63, yağmurda %36.
- Geniş bant gürültü kısa ve sessiz sesleri siliyor: trende 0 dB'de tıklatma 1/40; yağmurda 0 dB'de öksürük 4/40, su 4/40, bebek 5/40. En dayanıklılar: köpek (0 dB'de üç gürültüde 19–21/40) ve bip (motor ve trende 24–26/40).
- Tren girişindeki yanlış uyarılar tren kayıtlarının kendi seslerinden: 10 dB'de köpek 3, cam 2, siren 2, öteki sınıflar birer.

**Çaydanlık düdüğü (`SoundAlert::Kettle`, kural). Gerçek veriyle ölçülmedi.** ESC-50'de çaydanlık yok; yalnız sentetik testler var.
- Ne arar: 1–4 kHz arasında tek, güçlü, dar bantlı bir ton; ≥ 1,5 s sürer; perdesi sabit ya da yavaşça yükselir.
- Nasıl: cam algılayıcısının zaten topladığı birinci fark gecikmelerinden `y[n] = x[n] − x[n−2]` (4 kHz'de tepe yapan bant geçiren) gecikmeleri çıkarılır. Pisarenko'nun "beyaz gürültüde tek sinüs" ayrıştırması tonun frekansını ve gürültüye oranını verir. Örnek başına ek iş yok; çerçeve başına bir `sqrt`, bir `acos`, bir `sin`.
- Koşullar: ton ≥ 6 dB (tahmini, tıslamanın üstünde); 1 ms'lik blokların hepsi çerçeve ortalamasının ≥ %40'ı (sürekli ses, darbeli değil); perde çerçeve başına ≤ 100 Hz sıçrar, en yüksek değerinin ≤ 120 Hz altına düşer, koşu içinde ≤ 350 Hz yayılır; ≤ 3 çerçevelik boşluk. 75 çerçeve (1,5 s) → bir uyarı; ton susunca yeniden kurulur.
- Duman alarmından sonraki 10 s içinde ve T3 ya da siren deseni kurulurken verilmez. Hoparlör susturması ve 4 s ortak bekleme öteki kurallarla aynı; karar katmanında 60 s bekleme.
- Sentetik testler ([sound_alert_detector_test.cpp](../../tests/media/sound_alert_detector_test.cpp) 16–21): 2,2 kHz düdük, 17 ve 10 dB altta buhar tıslamasıyla, −10/0/+10 dB'de, 3 tohum: hep tam bir uyarı, düdükten 1,5–2,2 s sonra. 1,6→2,0 kHz yükselen, 1,2 kHz ve 3,8 kHz düdük: bir uyarı. 10 s süren düdük: bir uyarı. 1,0 ve 1,4 s düdük, düşen perde, hızlı tarama, kısa bipler, darbeli (cırcır benzeri) ton, yüksek geniş bant tıslama, yavaş ve hızlı siren, T3 sonrası 3,1 kHz ton, hoparlör: uyarı yok.
- **ESC-50'de yanlış alarm (dürüst not):** ilk sürüm 2000 kaydın (2,78 sa) 5'inde uyarı verdi; hepsi `crickets` (cırcır böceği, 1,8–3,4 kHz sabit perde). Bunun üzerine "sürekli ses" koşulu (1 ms blokları) eklendi: cırcır sesi kısa darbelerden oluşur (en sessiz blok ortalamanın %0–33'ü), sentetik düdük ≥ %63. Sonra 0/2000. Bu sayı artık yansız değildir; koşul o kayıtlara bakılarak eklendi.
- Yakalanmayacaklar ve karışacaklar: uzun tek perdeli her ton (fırın/mikrodalga uzun bipi, test tonu, tek notalı ıslık) çaydanlık sanılır. Buharı tonun 6 dB'den az altında kalan, perdesi dalgalanan ya da iki perde arasında atlayan düdükler kaçabilir. Varsayılan maskede kapalıdır (§3).

**Gönderilen model.** Aynı tarifle bütün katlarla (2000 kayıt + 600 cümle) eğitildi. Eşikler beş bölünmenin doğrulama seçimlerinin sınıf başına ortancasıdır (`SoundModelWeights.h` içinde `kThreshold`, `kConfirmK`). Bu modelin ayrı tutulmuş bir ölçümü yok: yukarıdaki sayılar tarifin CV tahminidir. Eşikler 3 katla eğitilmiş modellerde seçildi; 5 katla eğitilen model biraz daha emin olabilir, eşikler yaklaşık taşınır.

**Maliyet (ESP32, gerçek araç zinciri).** `xtensa-esp32-elf-g++ -std=gnu++17 -O2 -mlongcalls -Wall -Wextra -Wdouble-promotion -c`: uyarı yok, `double` yok, IRAM bölümü yok.
- Kod: bütün ses yolu 11 150 B. Bunun 6 562 B'si kural algılayıcıları (cam ve çaydanlık dahil); yeni kısım ≈ 4,6 KB.
- Flaş: ağırlıklar 98 572 B (`.rodata`).
- RAM (statik): ön uç 19 520 B (log-mel ≈ 9,5 KB, halka 8 KB, kurallar 1,6 KB, sessizlik kapısı 0,2 KB; okuyucu görevin yığınına değil statik belleğe), posta kutusu 8 020 B, karalama 63 424 B (PSRAM olabilir), karar 320 B. Okuyucu görevin yığınında yalnız birkaç değişken.
- Pencere başına 1 511 496 çarpma-toplama. Derlenmiş iç döngüler: noktasal evrişimde çarpma-toplama başına 5 komut (2 yükleme, `madd.s`, 2 adres artışı, sıfır ek yüklü döngü), derinlemesine evrişimde 8. Varsayım: 5–8 çevrim (bağımlı `madd.s` zinciri). 240 MHz'de 32–50 ms. Ağırlıklar (96 KiB) 32 KB önbellekten büyük, her pencerede flaştan akar (≈ 40 MB/s'de ≈ 2,5 ms); karalama PSRAM'daysa ek bekleme olur. Planlama değeri: pencere başına 40–70 ms, saniyede 2 pencereyle bir çekirdeğin %8–14'ü.
- Çerçeve başına (okuyucu görev): FFT kelebeği ≈ 24 komut × 1024 ≈ 25 bin çevrim; bölme, güç, mel ≈ 8 bin; pencereleme ≈ 4 bin; 40 `logf` ≈ 6 bin. Log-mel ≈ 45 bin çevrim ≈ 0,2 ms. Kurallar ≈ 0,08 ms. 25 çerçevede bir 8 KB kopya ≈ 0,03 ms. Toplam ≈ 0,3 ms (bütçe 2 ms).
- Bilgisayarda (x86, `-O2`): ön uç 10 µs/çerçeve, sınıflandırma 1,4 ms/pencere. Donanımda ölçülmedi.

**Sınırlar.**
- Veri kümesi kayıtları bilek mikrofonu değildir: mesafe, kol hareketi, giysi sürtünmesi, rüzgâr, PDM mikrofonun tepkisi ve +12 dB'de kırpılma farklıdır. EQ ve kazanç artırması bunu ancak kısmen kapatır. Donanımda, bilekte ve kullanıcıyla hiç çalışmadı.
- Veri küçük: sınıf başına 40 kayıt; her CV eğitiminde 24. Eşikler 8 olumlu kayıtla seçildi. Güven aralıkları geniş (±%15).
- ESC-50'de olmayanlar: çaydanlık, kapı zili (yalnız kural, ölçülmedi), bağırma, ev aleti bipleri (çamaşır makinesi, mikrodalga; "bip" sınıfı yalnız çalar saatlerle eğitildi), musluktan akan su ("su" sınıfı kaba dökülen su ile eğitildi).
- **Müzik ve televizyon ölçülmedi** (ESC-50'de yok). Konuşma iki sentetik motordan, tek dilde; gerçek sohbet, çocuk sesi, kalabalık yok. Konuşmadaki düşük yanlış alarm bir alt sınırdır.
- "Diğer" kayıtlarında saat başı oran yoğun olaylı kayıtlar içindir; gündelik orana çevrilemez.
- Gönderilen modelin ayrı ölçümü yok (yukarıda).
- Algılama bir **güvence değildir**. Ses duyulmaması sesin olmadığı anlamına gelmez; bileklik hiçbir zaman "güvende" demez.

**Testler.**
- [sound_recognizer_test.cpp](../../tests/media/sound_recognizer_test.cpp) (yeni, < 1 s): bütçe sınırları (`static_assert`); LogMel–numpy eşliği; sınıflandırıcı–PyTorch eşliği (LCG pencereleri) ve uçtan uca (LogMel + sınıflandırıcı); ön uç (ilk pencere 50. çerçevede, sonra 25'te bir, içerik sırası, dolu kutuda düşme ve sayaç, hoparlör + 300 ms yankı damgası); eşik; "3'te k"; boşluk ve hoparlör onayı bozar; sınıf başına bekleme ve 32 bit saat taşması; VEYA birleşimi, yalnız kural, yalnız model; kural seslerinin geçişi; maske; öncelik; varsayılanların başlıktan gelmesi; tek iş parçacıklı boru hattında duman, hoparlör susturması ve 10 s sessiz odada uyarı olmaması.
- [sound_alert_detector_test.cpp](../../tests/media/sound_alert_detector_test.cpp): 1–15 değişmedi; 16–21 çaydanlık.
- Eşlik fikstürleri üretilir ve küçüktür (ses yok): `tests/media/sound_logmel_fixture.h`, `tests/media/sound_model_fixture.h`.

```
for t in tests/media/sound_recognizer_test.cpp tests/media/sound_alert_detector_test.cpp; do
  g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$t" -o /tmp/t && ASAN_OPTIONS=detect_leaks=0 /tmp/t; done
```

**Yeniden eğitme.** Araçlar `.tools/sound-ml` (git dışı): `python3 -m venv .tools/sound-ml && .tools/sound-ml/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu && .tools/sound-ml/bin/pip install numpy` (bu ölçümde torch 2.15.0+cpu, numpy 2.5.5). ESC-50 `eval_glass_break.py --download` ile iner (yukarıda); eksik 16 kHz önbelleğini eğitim betiği kendisi üretir.
```
.tools/sound-ml/bin/python -I scripts/firmware/sound_model_speech.py --count 600              # Türkçe konuşma (≈ 2 dk)
.tools/sound-ml/bin/python -I scripts/firmware/sound_model_train.py --cv --run cv1            # 5 bölünme (≈ 33 dk)
.tools/sound-ml/bin/python -I scripts/firmware/sound_model_eval.py --cv-run cv1 \
    --json .tools/datasets/esc50/reports/sound_model_cv1.json                                 # ölçüm (≈ 35 s)
.tools/sound-ml/bin/python -I scripts/firmware/sound_model_train.py --final --run final1 --cv-run cv1   # ≈ 7 dk
.tools/sound-ml/bin/python -I scripts/firmware/sound_model_export.py \
    --model .tools/datasets/sound-models/final1/final.pt --cv-run cv1 --header --logmel-fixture
```
Dışa aktarma `SoundModelWeights.h` ile `sound_model_fixture.h`'yi birlikte yazar (test, ikisinin aynı modelden geldiğini denetler). Aynı model aynı metni verir. Mimari değişirse `sound_model_train.py`'deki `STEM`/`BLOCKS` yeterlidir; C++ şekilleri başlıktan okur.

**Atıf ve lisans.** ESC-50: K. J. Piczak, "ESC: Dataset for Environmental Sound Classification", *Proc. 23rd ACM Int. Conf. on Multimedia*, 2015, doi:10.1145/2733373.2806390; https://github.com/karolpiczak/ESC-50, **CC BY-NC 3.0** (ticari olmayan kullanım). Ağırlıklar bu veriden türetildi; ticari kullanımda lisans yeniden değerlendirilmeli. Konuşma Piper (`tr_TR-dfki-medium`) ve espeak-ng ile bu makinede üretildi; ses dosyaları ve kayıtlar depoya konmaz.

**Entegrasyon (7 Ara 2026, yapıldı).**
- `firmware/esp32/RehberPoc/PocMic.cpp`: okuyucu görev `SoundFrontEnd` + `SoundWindowMailbox` kullanır. Ayrı, düşük öncelikli ses görevi `SoundClassifier::classify` ve `SoundRecognizer`'ı çalıştırır; son uyarılar bugünkü `alerts_` kuyruğuna gider.
- Ön uç, posta kutusu ve karalama alanı açılışta bir kez PSRAM'da ayrılır (≈90 KB). PSRAM yoksa yalnız kurallar çalışır.
- Maskede model sesi yoksa sınıflandırma atlanır.
- Kendi gürültüsü: hoparlör çalarken ya da motor dönerken pencere sınıflandırılmaz.
- `classify` ESP32'de pencere başına ≈50–110 ms tahmin ediliyor (flaştan ağırlık okuma dahil; ölçülmedi). Noktasal katmanda çıkış kanalı dış döngüde: ağırlık matrisi satır başına bir kez okunur, sonuç değişmez. Gerçek süre seri günlükteki `snd:` satırında görünür.
- `scripts/check.sh`: `sound_recognizer_test`, `sound_code_test` listede.
- Korna kararı yukarıda.

## Ses tanıma: 20 Aralık 2026 değişiklikleri

Buradaki bütün ESC-50 sayıları **geliştirme ölçümüdür**: beş katın hepsi 7 Aralık'ta görülmüştü. Cihazda hiçbir süre ölçülmedi.

### Sessizlik kapısı (`SoundActivityGate.h`)

Her bant için yavaş bir arka plan düzeyi tutulur. Çerçeve arka planın üstüne bütün bantların ortalamasında ≥ 1,0 ln (4,3 dB) ya da tek bantta ≥ 4,0 ln çıkarsa "etkin"dir. İçinde etkin çerçeve olmayan pencere sınıflandırılmaz. Arka plan saniyede en çok 4,3 dB yükselir ve tabanın 17 dB üstünde durur; bu yüzden akan su, siren ya da alarm ne kadar uzun sürerse sürsün arka plan sayılmaz. Atlanan pencere "hiçbir şey duyulmadı" oyudur, boşluk değildir: susup yeniden başlayan ses yine son üç pencerede k oy ister. Kural algılayıcıları (duman, siren, zil, cam, çaydanlık) kapıdan etkilenmez.

Ölçüm (`sound_model_eval.py --cv-run cv1 --gate-check`; aynı kayıtlar kapılı ve kapısız, kayıt kayıt karşılaştırma):

| Koşul | Yakalanan (kapısız → kapılı) | Kaçan güvenlik sesi | Yanlış uyarı | Atlanan çıkarım |
|---|---|---|---|---|
| 0 dB | 272 → 272 | 0 | 102 → 102 | %8,7 |
| −20 dB | 243 → 243 | 0 | 65 → 65 | %11,7 |
| −30 dB | 194 → 194 | 0 | 48 → 48 | %15,5 |
| 10 s beyaz oda gürültüsünden (8 rms) sonra, 0 / −20 dB | 285 → 285 / 254 → 254 | 0 | 135 → 135 / 72 → 72 | %61,5 / %62,8 |
| 10 s pembe (30 rms) | 285 → 285 / 228 → 228 | 0 | 120 → 120 / 79 → 78 | %44,4 / %46,5 |
| 10 s kahverengi (60 rms) | 283 → 283 / 237 → 237 | 0 | 123 → 123 / 75 → 75 | %3,5 / %3,5 |
| Boş oda, 5 dakika: beyaz / pembe / kahverengi | – | – | 0 | %99,7 / %98,8 / %24,7 |

- Hiçbir koşulda hiçbir yakalama kaybolmadı. Eşikler bu verinin kendisinde seçildi; "0 kayıp" yeni kayıtlar için güvence değildir.
- Daha sert eşikler denendi ve elendi: yalnız rms eşiği (≥ 64) bir akan su kaydını, 100'de ayrıca bir kornayı, 150'de üç bipi kaçırıyordu.
- Alçak frekanslı uğultuda (buzdolabı, havalandırma) kazanç küçüktür: bu gürültünün alt bantları dalgalanır ve kapı açık kalır. Bu bilinçli seçim, kaçırmaktansa çalıştırır.
- Oda gürültüsü sentetiktir; bilek kaydı yok.

### int8 (`SoundClassifierInt8.h`, `scripts/firmware/sound_model_quantize.py`)

Eğitim sonrası nicemleme: kanal başına simetrik int8 ağırlık, kanal başına ölçekli uint8 etkinleştirme, int32 biriktirici. Taşınabilir C++; vektör birimi olan kart kendi nokta çarpımını şablon parametresiyle verir (`SoundClassifierInt8T<Kernel>`). Tam sayı çıktıları numpy başvurusuyla birebir aynıdır (test).

| | float | int8 |
|---|---|---|
| Flaş (tablolar) | 98 572 B | 29 952 B |
| Karalama alanı | 63 424 B (PSRAM gerekir) | 15 760 B (iç RAM'e sığar) |
| `PocMic` derlemesi (3.3.11, `.rodata` / kod) | 99 120 / 15 925 B | 30 550 / 16 626 B |
| Yakalanan, temiz (5 kat, VEYA) | 272/400 | 274/400 |
| −20 dB / +12 dB | 243 / 260 | 243 / 264 |
| motor, tren, yağmur 10 dB | 240, 246, 234 | 242, 247, 234 |
| motor, tren, yağmur 0 dB | 171, 151, 98 | 167, 156, 96 |
| "Diğer"de uyarı (2,22 sa) | 86 | 85 |
| Türkçe konuşmada uyarı, 0 / +12 dB (53 dk) | 0 / 1 | 0 / 1 |

- Pencere pencere uyum (cv1 modelleri, beş test katının 18.000 penceresi, cihaz kodu, kapı kapalı; 21 Aralık 2026): en olası sınıf %99,06'sında aynı; float'ın en olası sınıfı ≥ 0,5 olan pencerelerde %99,88. Olasılık farkı ortalama 0,0026, en büyük 0,36; pencerelerin %0,47'sinde bir sınıfta 0,1'i aşıyor. Host testi (`sound_classifier_int8_test.cpp`) aynı eşliği sentetik sinyallerde her koşuda sınar.
- Fark ölçüm gürültüsü içinde. Yine de **varsayılan float** (`REHBER_POC_SOUND_INT8=0`): hız kartta ölçülmedi. Klasik ESP32'de int8 vektör birimi yok; derleyici çarpma-toplama başına int8'de ~6, float'ta 5 komut üretiyor, yani aritmetikten kazanç beklenmez. Yararı bellek: ≈69 KB flaş, ≈48 KB PSRAM.
- ESP-NN ve ESP-DSP yerel Arduino çekirdeğiyle (3.3.11) hazır kitaplık olarak geliyor; bağlanmadılar. Klasik ESP32'nin ESP-NN'inde yalnız düz C var, hız getirmez. ESP32-S3'te vektörlü `esp_nn_dot_s8_aligned_esp32s3` var; int8 × int8 ister, bizim etkinleştirmeler uint8 olduğu için `SoundClassifierInt8T<Kernel>`'e 128 kaydırmalı bir uyarlama gerekir. S3 kartı olmadan ne doğruluğu ne hızı denenebilir.

### Karar kuralı: EMA + çift eşik, "3'te k" yerine geçmedi

`sound_model_compare.py`, cv1 modelleri, yalnız model uyarıları, iki kuralın parametreleri aynı doğrulama ölçütüyle seçildi:

| Koşul | Yakalanan /400: 3'te k → EMA | Yanlış uyarı (öteki kayıtlar): 3'te k → EMA |
|---|---|---|
| Temiz | 264 → 256 | 83 → 70 ("Diğer"de 34,2 → 30,1 /sa) |
| −20 dB | 236 → 228 | 57 → 48 |
| +12 dB (kırpmalı) | 253 → 245 | 105 → 89 |
| Motor 10 / 0 dB | 239 → 238 / 157 → 150 | 14 → 9 / 17 → 14 |
| Tren 10 / 0 dB | 237 → 241 / 146 → 139 | 11 → 6 / 17 → 14 |
| Yağmur 10 / 0 dB | 230 → 222 / 103 → 93 | 12 → 10 / 12 → 17 |
| Türkçe konuşma, 53 dk | – | 0 → 0 |

EMA daha az yanlış alarm veriyor ama daha çok kaçırıyor (temizde −8, −20 dB'de camda −6). Bu, aynı eğri üzerinde daha sıkı bir eşik demektir; kazanç değil. Benimsenmedi.

### Kural algılayıcıları

- **Yavaş siren artık kapı zili sanılmıyor.** 3–8 s'lik tarama iki bantta art arda ≥ 120 ms dinlenir; iki notalı zil de böyle görünür. Zil artık ancak ikinci notadan sonra ses 100 ms boyunca %75 güç kaybedince verilir (≈ 100 ms gecikme); siren düzeyini korur. Sentetik sahneler: 1024 yavaş sirende zil 475 → 12; 864 iki notalı zilde doğru 291 → 407. Gerçek zil kaydıyla ölçülmedi.
- **Yavaş siren kuralla hâlâ yakalanmıyor:** tarama 5 s'de 8/256, 8 s'de 0/256. Yalnız model yakalayabilir.
- Bildirim tehlikeyi bekletmez: zilden ya da çaydanlıktan sonraki 4 s'lik ortak bekleme sireni, cam kırılmasını ve dumanı artık tutmaz.
- Korna kuralı `SoundFrontEnd` içinde kapalıdır. Önceden uyarısı sayılmıyordu ama 4 s beklemeyi başlatıp ardından gelen sireni gizleyebiliyordu.
- `MultimodalRuntime` (v84): uyarılar `SoundRecognizer`'dan geçer. Bu çalışma zamanını henüz hiçbir sketch derlemiyor; yalnız host testi (`tests/media/multimodal_runtime_test.cpp`) var. Model ayrı, düşük öncelikli görevde `classifySound(scratch)` ile çalışır; o görev yoksa kurallar yine çalışır. Algılayıcılara AGC ve kapıdan **önceki** ses (`linearOut`) verilir: kural düzeyleri ve model AGC'siz sesle ayarlandı.

### `AudioFrontEnd.h` ve bas-konuş kaydı

- Gürültü kapısı (0,35 ↔ 1) ve AGC kazancı artık çerçeve sınırında sıçramaz; örnek örnek rampalanır (tık sesi). Kapı bir çerçevede açılır, ≈ 100 ms'de kapanır.
- Huzme gecikmesi −2…+2 örnek: 37,3 mm / 343 m/s = 109 µs = 1,74 örnek (16 kHz). ±1 ile eksen boyunca gelen 3 kHz tonda uyum 0,63'e düşüyordu ("rüzgâr" sınırı 0,50). Huzme 2 örnek (0,125 ms) geç çalışır; eskiden çerçeve sınırında son örnek yineleniyordu.
- `SpeechConditioner` (bas-konuş kaydı): 120 Hz 4. derece yüksek geçiren (60 Hz −24 dB, 200 Hz −0,07 dB), sabit kazanç, tepe sınırlayıcı. 12 dB taşmada artık %0,3; int16 kırpmada %32. AGC ve kapı yok. IRAM kullanmaz; örnek başına ≈ 25 kayan nokta işlemi (cihazda ölçülmedi). Konuşma tanımaya (Whisper) etkisi **ölçülmedi**.

### Gömme vektörü (kendi sesini öğretme için temel)

`SoundClassifier::embedding(scratch)`: son katmanın girdisi, 96 float, ek hesap yok; bir sonraki `classify()` üzerine yazar. Host testi sınıflandırıcının çıktısını bu vektörden yeniden kurar. **Hiçbir sketch kullanmıyor:** benzerlik eşiği ve "5 örnekle öğret"in doğruluğu ölçülmedi; özel ses öğretmenin arayüzü (kayıt, NVS, sesli onay) yazılmadı.

### Eğitim denemeleri

`sound_model_train.py` bayrakları: `--specaug`, `--mixup`, `--clip-aug`, `--hard-neg`, `--window-norm`, `--bank`. Varsayılan tarif değişmedi.

Üç bölünme (test katları 1–3; bölünme başına 80 hedef kayıt, toplam 240), yalnız model, "3'te k", `sound_model_compare.py`:

| Model | Temiz: yakalanan / "Diğer"de yanlış | −20 dB | Motor 10 dB |
|---|---|---|---|
| Gönderilen tarif (`cv1`) | 146 / 26,2 sa⁻¹ | 129 / 17,2 sa⁻¹ | 130 |
| Aynı tarif, kısa eğitim: `--epochs 24 --bank 32768` (`devA`) | 123 / 36,8 sa⁻¹ | 93 / 20,2 sa⁻¹ | 98 |
| Kısa + `--specaug 0.5 --mixup 0.2 --clip-aug 0.15 --hard-neg 3` (`devB`) | 143 / 28,5 sa⁻¹ | 101 / 12,8 sa⁻¹ | 102 |

Artırmalar aynı uzunluktaki eğitimi iyileştiriyor (temizde +20 yakalama, daha az yanlış uyarı), ama siren düştü (−20 dB'de 15 → 11, motorda 17 → 12) ve kısa eğitim bugünkü modele yetişmedi. Karar için tam uzunlukta beş bölünmelik bir koşu gerekir; yapılmadı. **Gönderilen model değişmedi.**

### Veri lisansı

ESC-50 **CC BY-NC 3.0**: ağırlıklar (float ve int8) bu veriden türetildi. Yarışma ve araştırma için uygundur; ürün satılacaksa model, ticari kullanıma açık veriyle (ör. FSD50K'nin CC0/CC BY altkümesi; 24,7 GB, bu makinede diske sığmıyor) yeniden eğitilmeli ya da izin alınmalıdır.

## Tek kolla komut: `ArmGesture.h`, `SpeechEnd.h` (23 Aralık 2026)

`ArmGesture`, 50 Hz ivme ve dönme verisinden bileğin iki kez çevrildiğini anlar (`DoubleTwist`); kol yukarıda ve ardından ≈1 saniye sabitse `Shown` verir. `SpeechEnd`, tuş basılı olmayan kayıtta sözün bittiğini ses düzeyinden anlar. Kararı `PocRuntime.h` verir (`armControl`, varsayılan kapalı).

- **Test:** `tests/media/arm_gesture_test.cpp`, `tests/media/speech_end_test.cpp`, akış `tests/poc/poc_runtime_test.cpp`.
- **Benzetim ölçümü:** `tests/media/arm_model.h` (yapay omuz, dirsek ve önkol; 22 gündelik iş) ile `arm_gesture_benchmark.cpp`. Sonuç ve sınırlar: [v13, tek kolla kullanım](../../hardware/v13-modullu/README.md#tek-kolla-kullanım). Bilekten ölçüm yok.
- **Gerçek kol:** telefonun "Kol hareketi kaydı" ekranı ile `scripts/tests/eval_arm_recordings.py` (kaydı bu koddan geçirir, `tests/media/arm_gesture_replay.cpp`). Henüz kayıt alınmadı.
- **Harcanan tohumlar:** hareket 1–5 (geliştirme) ve 101–104; söz sonu 1, 101, 102.

## "Rehber" ile uyanma: `WakeWordNet.h`, `PreRoll.h` (24 Aralık 2026)

Saat "Rehber" sözünü kendi içinde, internetsiz duyar ve tuşa basılmadan soruyu dinlemeye başlar. Varsayılan **kapalı** (`REHBER_POC_WAKE_WORD=0`); kartta ve insan sesiyle denenmedi.

- **Ağ:** log-mel ön ucu (`LogMel.h`) ve akan küçük bir evrişimli ağ: 43.281 ağırlık, tam sayı olarak 50 KB tablo, 12 KB bellek. Zaman ekseninde dolgu yok; her 160 ms'de yalnız yeni sütun hesaplanır, saniyede ≈2,4 milyon çarpma-toplama. Bir puan son 1,42 saniyeye bakar. Karttaki süresi ölçülmedi (seri günlükte `wake max`).
- **Aynı ağ köprüde:** `scripts/hardware/wake_word.py` `WakeNet`, `scripts/hardware/rehber_net.npz`. Köprüde yazı (Whisper) da olduğu için eşik düşüktür; saatte yalnız ses var, eşik daha katıdır (0,98).
- **Sözün başı kaybolmaz (`PreRoll.h`):** ağ adı, söz bittikten ≈0,7 sn sonra tanır. O ana kadarki son 1,6 saniye bellekte döner; "Rehber, bunu oku" tek nefeste söylenince kayıt adın kendisiyle başlar. Sunucu baştaki adı atar (`agent.without_name`). Uyanınca yalnız titreşir; bip konuşanın sözünü kapatırdı.
- **Gizlilik:** ad duyulmadan önce hiçbir şey kaydedilmez ve gönderilmez. Dönen 1,6 saniye yalnız RAM'dedir. Yanlış uyanmada en çok 10 saniyelik söz kullanıcının kendi sunucusuna gider.
- **Pil:** mikrofon ve işlemci açık kalır, saat uyuyamaz. Bu yüzden yalnız "sesleri dinle" açıkken çalışır.
- **Üretim:** sesler `wake_voice_bank.py`, eğitim `wake_net.py` (Colab A100), tam sayı tabloları `scripts/firmware/wake_net_quantize.py`. Test: `tests/media/wake_word_net_test.cpp` (Python ile aynı tam sayılar), akış `tests/poc/poc_runtime_test.cpp`.

**Ölçüm** (hepsi yapay ses; konuşmacılar ve cümleler eğitimde yok, ama aynı üç ses üreticisinden geliyorlar):

| Saatteki tam sayı ağ, eşik 0,98 | Sonuç |
|---|---|
| "Rehber" ile başlayan söz (720 söz: temiz, uğultu, yankılı oda, televizyon, çevre sesi) | 655/720 (%91) |
| Gündelik konuşmada yanlış uyanma | saatte 0,9 (3,3 saat konuşma) |
| Çevre seslerinde (ESC-50 kat 5) yanlış uyanma | 0 (0,56 saat) |

"Rehberlik öğretmeni aradı" gibi ekli sözler ilk ağı 24 sözde 20 kez uyandırıyordu; 4.096 ekli cümle eğitime katılınca 1'e indi (geliştirme sesleri). Başka 720 sözün 16'sında da uyandı; 11'i "Defter kitap aldım.". ESC-50 lisansı (CC BY-NC) bu ağ için de geçerlidir; Chatterbox MIT, MMS CC BY-NC 4.0, Piper sesleri kendi lisanslarındadır.

## Benzetim ölçümü: `ObstacleRanger.h` (5 Aralık 2026)

Bu bir benzetimdir, saha verisi değildir. Bilekte deneme yapılmadı.

**Yöntem.** [obstacle_sim_benchmark.cpp](../../tests/media/obstacle_sim_benchmark.cpp) gerçek `ObstacleRanger`, `TiltFilter` ve `MotionActivity` kodunu PoC hızlarında çalıştırır: ToF 20 Hz (33 ms bütçe, uzun kip), IMU 50 Hz, denetim adımı 5 ms.
- **Sensör modeli:** 27°'lik koni ≈250 ışınla örneklenir. Her ışın en yakın yüzeyden ρ·cos(i)/r² kadar döner. 5 cm'lik histogramda eşiği geçen en yakın tepe raporlanır. Eşik: %88 beyaz, koniyi dolduran hedef karanlıkta 3,6 m'de, güçlü güneşte 0,73 m'de %90 olasılıkla görülür (ST DS12385). Mesafe gürültüsü %1–3. Ayrıca sigma hatası, rastgele geçersiz durum (%0,5–5), kayıp örnek (%0–2), kısa kesintiler ve sahte okumalar var. Cam hiç dönüş vermez.
- **Kullanıcı modeli:** yürüme 0,8–1,4 m/s. Kol öndeyken adımla eşli eğim salınımı ±10–25° (adım harmoniği ve küçük sapma/yuvarlanma dahil). Ara sıra hızlı bilek hareketi; sarkan kol sarkaç gibi sallanır; kol kalkıp iner. İvmeölçer = bilek konumunun ikinci türevi + g; jiroskop = |ω|.
- **Algılama:** her profilde 2500 yaklaşma, kol önde. Engeller: duvar, direk (Ø5–30 cm), açık dolap kapağı (göğüs ve baş hizası), asılı tabela (alt kenar 1,35–1,8 m). Yansıtma 0,06–0,9. **Başarı:** engelden gelen ilk acil uyarı, bilek engele yatayda en az *son sınır* uzaktayken gelir. Son sınır, önceki tasarımın acil eşiği − 0,2 m'de sabittir: 0,60 / 0,80 / 0,80 / 0,40 m (standart / çocuk / yaşlı / uzman). İki tasarım ve tüm çalışma noktaları aynı ölçüte göre puanlanır. Wilson %95 güven aralığı (GA).
- **Tavan:** engel son sınırdan önce en az iki geçerli dönüş verdi mi? İki okumayla doğrulayan hiçbir süzgeç bu oranın üstüne çıkamaz.
- **Yanlış alarm:** her profilde 12 saat (72 × 10 dk) koridor, salon ve dış mekân yürüyüşü. Kol önde ya da sarkık, doğal salınım, zemin/tavan/yan duvar, en az 2,5 m'den geçen insanlar, gürültü. 1 s'den uzun sessizlikten sonra gelen acil uyarı bir alarm sayılır. Tek yanlı Poisson %95 üst sınır.
- **Rahatsızlık:** yoldan 0,30–0,60 m açıktan geçilen sütun (yarıçap 0,10–0,25 m): acil uyarı oranı.
- **Önceki tasarım:** her küme önceki `ObstacleRanger` ile de, aynı denemeler ve oturumlarla koşar. Önceki kod [obstacle_ranger_prev.h](../../tests/media/obstacle_ranger_prev.h) olarak donduruldu (yalnız tanı erişimcileri eklendi). Geliştirme tohumunda eski ikiliyle, eski son tohumda bu README'nin eski tablosuyla birebir aynı sonucu verdi.
- **Tohumlar:** tasarım ve tüm ayarlar yalnız geliştirme tohumunda (20261205) yapıldı. Kod dondurulduktan sonra yeni son tohum (90210417) **bir kez** koşuldu; raporlanan sayılar ondan. (26 Aralık'ta aynı kodla yanlışlıkla yinelendi; karşılaştırılan sayılar aynı çıktı, hiçbir ayar değişmedi. 27 Aralık'ta yine yanlışlıkla başlatıldı ve ≈28 dakika sonra durduruldu; çıktı alınmadı, bu klasörde ve ölçüm kodunda değişiklik yok.) Eski son tohum (7340561) daha önce görülmüştü; yalnız karşılaştırma içindir.
- Her uyarının kaynağı (engel, zemin, duvar, insan, sahte) ortanca penceresinin kopyasıyla bulunur. Kopya, ranger'ın bildirdiği örnek akıbeti ve ortanca yuvasıyla tüm koşularda birebir tuttu (0 uyuşmazlık).

**Yeniden tasarım.** Eski tasarım acili mesafeyle veriyordu (standart 0,8 m) ve kolu 150°/s üstünde susturuyordu. Ölçüm üç sorun gösterdi: 0,8 → 0,6 m arası yürüyüşte yalnız 140–250 ms sürer; ±20–25°'lik adım salınımı 150°/s'yi aşar ve her aşım 250 ms susma demektir; kusursuz sensörle bile duvarların yalnız %83'ü zamanında uyarılır.
- **Acil = çarpmaya kalan süre (TTC).** Yaklaşma hızı, son 1,6 s'nin *sabit huzmeli* okumalarına uydurulan sağlam bir doğrudan gelir. En çok okumayı gürültü bandında (50 mm + %5) tutan doğru seçilir, sonra bu okumalarla en küçük kareler yapılır. Doğru yalnız şu koşullarda kullanılır: en az 5 okuma ve 0,4 s yayılım; huzmenin ortalama yönü (1 s'lik eğim ortalaması, adım salınımı burada söner) 10°'den az değişmiş; hız ≤ 3 m/s.
- **Acil olur:** ortanca okuma bu doğruyla uyuşur ve TTC ufuktan kısadır (standart 1,5 s; çocuk ve yaşlı 2,0 s; uzman 1,2 s; uzak bölge içinde). Ya da ortanca okuma sert sınırın altındadır (önceki acil eşik: 0,8 / 1,0 / 1,0 / 0,6 m). Ufuk "uyarıyı hisset, karar ver, bir adımda dur" süresidir; benzetime göre ayarlanmadı. Çıkış 1,3 × ufukta (histerezis); `urgentEvent` hız sınırı aynı.
- **Duran kullanıcı:** doğru "yaklaşmıyor" derse (|v| < 0,15 m/s, ≥ 1 s, okumaların %80'i doğru üstünde) sert sınır bölgesi Yakın'a iner. Duvar önünde duran kullanıcı acil darbe yağmuru değil, en hızlı yakınlık ritmini alır (160 ms, %70). Kol tamamen dururken eskisi gibi yalnız acil giriş olayı gelir.
- **Salınım susturmuyor.** Her okuma jiroskopla işaretlenir. Önceki okumadan beri ≤ 150°/s ise (33 ms'de huzme < 5° döner, koninin beşte biri) okuma doğruya girebilir. Daha hızlı okumalar yalnız ortanca ve bölgelere girer. Yalnız 300°/s üstü (adım salınımı değil: bilek hareketi, kol kaldırma/indirme) ve yere bakma süzgeci boşaltır ve susturur.
- **Eğim gecikmesi sınırı.** 250 ms'lik eğim süzgeci dönen kolun gerisinde kalır. Hatası e, de/dt = dθ/dt − e/τ'ya uyar; bu yüzden dL/dt = |ω| − L/τ ile hesaplanan L, |e|'nin üst sınırıdır (|ω| sapma ve yuvarlanmayı da içerdiği için temkinli). Sert sınırın altındaki okuma ancak huzme θ − L kadar aşağı baksa bile en alt ışını zeminin üstünde kalıyorsa acildir. Değilse en fazla Yakın'dır; zemin olabilecek Yakın okuma da Uzak'a iner. Salınım kapısı kalkınca hızlı aşağı bilek hareketlerinde zemin acil sayılıyordu (geliştirme tohumu, çocuk: 2,67 alarm / 10 dk); bu kural onu 0'a indirdi.
- Korunanlar: koninin en alt ışınıyla zemin denetimi, dirsekte dönen bilek yüksekliği, tavan sınırı, 3'lük ortanca, bölge histerezisi.
- API: `ObstacleConfig` alanları `swingDps` → `fastDps`, yeni `ttcHorizonMs` (0: yalnız mesafe) ve `stableDps`. `ObstacleCue`'ya `urgentByTtc`, `closingMmPerS`, `ttcMs` eklendi. Tanı için `lastSampleFate()`, `windowCount()`, `filteredSlot()` var. `PocRuntime.h` değişmedi.

**Sonuç (yeni son tohum 90210417, tek koşu).** Algılama hedefi (≥%95) hiçbir profilde **karşılanmadı**. Yanlış alarm hedefi (≤1 / 10 dk) dört profilde de **karşılandı**.

| Profil | Ufuk / sert sınır / son sınır | Algılama, yeni [%95 GA] | Algılama, önceki [%95 GA] | Tavan (≥2 dönüş) | Yanlış alarm / 10 dk, yeni (üst sınır) | Önceki (üst sınır) |
|---|---|---|---|---|---|---|
| standart | 1,5 s / 0,80 / 0,60 m | %48,9 [47,0–50,9] | %28,2 [26,4–30,0] | %64,4 | 0 (0,042) | 0 (0,042) |
| çocuk | 2,0 s / 1,00 / 0,80 m | %39,8 [37,9–41,7] | %23,9 [22,2–25,6] | %61,0 | 0,014 (0,066) | 0,208 (0,321) |
| yaşlı | 2,0 s / 1,00 / 0,80 m | %41,4 [39,5–43,4] | %22,3 [20,7–23,9] | %57,4 | 0 (0,042) | 0,111 (0,201) |
| uzman | 1,2 s / 0,60 / 0,40 m | %54,0 [52,0–56,0] | %36,0 [34,1–37,9] | %68,9 | 0 (0,042) | 0 (0,042) |

- Engelin son sınırdan önce en az iki kez göründüğü denemelerde algılama: %75,9 / %65,1 / %72,1 / %78,4 (önceki %43,7 / %39,1 / %38,8 / %52,2).
- Tanı, kusursuz sensör ve ±10° salınımla duvar: %100 / %99,8 / %100 / %100 (eski tasarım, eski son tohumda standart: %83,5).
- Çocuktaki tek alarm TTC'den, kaynak zemin.
- İlk acil uyarı, standart: çarpmaya medyan 0,87 s (p5 0,30 s, p95 1,50 s), bilek engelden medyan 0,92 m. Başarıların 997/1223'ü TTC'den geldi.
- Yakın bölge girişleri / 10 dk: 0,19 / 0,01 / 0,10 / 0,01 (önceki 0,33 / 0,46 / 0,18 / 0,49).

Engel türüne göre zamanında acil uyarı, yeni (önceki). Standart için %95 GA. Son sütun standart tavanı.

| Engel | Standart [%95 GA] | Çocuk | Yaşlı | Uzman | Tavan, standart |
|---|---|---|---|---|---|
| Duvar | %96,0 [94,2–97,3] (%54,1) | %91,8 (%50,5) | %93,8 (%46,5) | %97,4 (%63,1) | %100 |
| Direk | %42,6 [38,8–46,6] (%35,1) | %18,5 (%21,9) | %23,5 (%20,0) | %62,0 (%53,0) | %57,0 |
| Kapak, göğüs hizası | %88,5 [84,4–91,5] (%43,9) | %72,4 (%40,1) | %78,5 (%42,3) | %91,3 (%53,8) | %98,1 |
| Kapak, baş hizası | %11,5 [8,5–15,6] (%0,6) | %13,5 (%1,9) | %11,2 (%1,9) | %14,7 (%0,6) | %48,1 |
| Tabela | %6,9 [5,2–9,2] (%1,0) | %5,6 (%2,1) | %3,5 (%0,5) | %3,4 (%0,3) | %27,6 |

**Ayrı ölçülenler** (yeni / önceki; sıra standart, çocuk, yaşlı, uzman):
- Güçlü güneş (bilinen kayıp): %3,7 / %3,6; %0,1 / %0,3; %0,4 / %0,4; %17,6 / %16,2.
- Çerçevesiz cam (bilinen kayıp): dört profilde ikisinde de %0 (üst sınır %0,8).
- Bulutlu dış mekân: %26,6 / %19,9; %9,8 / %11,2; %15,1 / %11,9; %37,5 / %29,0.
- Gövdenin yolunda olup kolun bakmadığı direk: %28,3 / %21,0; %9,9 / %10,8; %14,6 / %14,0; %35,9 / %29,8.
- Yoldan 0,30–0,60 m açıktan geçilen sütun: acil uyarı %0–0,1 (önceki %0). Sensör sütunu geçişlerin ancak %1–2'sinde gördü. Bu yüzden erken uyarının rahatsızlığı hakkında bir şey kanıtlamaz.

**Eski son tohum (7340561, görülmüş; yalnız karşılaştırma).** Algılama, yeni: %47,0 / %39,5 / %40,9 / %53,0. Önceki: %27,4 / %22,6 / %23,6 / %36,2 (eski tabloyla birebir). Yanlış alarm / 10 dk, yeni: dört profilde 0 (üst sınır 0,042). Önceki: 0,028 / 0,25 / 0,17 / 0.

**Çalışma noktaları** (standart, son tohum, aynı denemeler; gönderilen ufuk 1,5 s ve `stableDps` 150; uygulanmadı):

| Ayar | Algılama [%95 GA] | Duvar | İlk uyarı, çarpmaya medyan | Yanlış alarm / 10 dk (üst sınır) |
|---|---|---|---|---|
| Ufuk 1,0 s | %46,4 [44,5–48,4] | %92,7 | 0,73 s | 0 (0,042) |
| **Ufuk 1,5 s (gönderilen)** | %48,9 [47,0–50,9] | %96,0 | 0,87 s | 0 (0,042) |
| Ufuk 2,0 s | %49,6 [47,6–51,6] | %96,5 | 0,92 s | 0 (0,042) |
| `stableDps` 100 | %46,0 [44,1–48,0] | %94,6 | 0,77 s | 0,014 (0,066) |
| `stableDps` 250 | %49,8 [47,8–51,7] | %96,3 | 0,91 s | 0,014 (0,066) |

Algılamayı sınırlayan yanlış alarm değil, engelin görülüp görülmediğidir. Hiçbir ayar %95'e yaklaşmaz: tavan standartta %64,4.

**Neden hâlâ kaçırıyor** (son tohum, standart, 1277 kayıp):
- **Görülmüyor (889):** engel son sınırdan önce iki geçerli dönüş vermedi. İnce ve koyu direkler (269), baş hizası kapak (162), tabela (452). Yansıtması 0,15'in altındaki engellerde başarı %7,4.
- **Baş hizası:** kol önde ≈1 m'deyken koni yakında 1,35 m'nin üstünü görmez. TTC 1,5–2 m'de uyarabildiği için bir kısmı artık yakalanıyor (%8,4; önceki %0,9). Ama tabelaların %72'si son sınırdan önce iki geçerli dönüş bile vermiyor; üstteki engel yaklaştıkça koniden çıkar. Bu kayıp olarak raporlanır. "Yukarı bak" tarama kipi eklenmedi.
- **Doğru oluşmadı, sert sınır da geç (292):** geç görünen koyu engeller, engelin önünde hızlı bilek hareketi, salınımın yalnız tepesinde görünen baş hizası engelleri (doğruya yetecek sabit okuma yok).
- **Çocuk:** bilek 0,75 m'de; 1,0 m'lik sert sınır zeminle karışır, eğim gecikmesi kuralı onu çoğu zaman Yakın'a indirir. Direk %18,5 (önceki %21,9) ve bulutlu dış mekân %9,8 (önceki %11,2) bu güvenlik kuralının bedelidir; GA'lar örtüşüyor. Kol düzken 2,1 m'den ötesi zemin sayıldığı için doğru da geç başlar.

**Sınırlar:**
- Sonuçlar benzetimin varsayımlarına bağlıdır: sensör modeli (koni, histogram, eşik), kol hareketi aralıkları, engel karışımı ve başarı tanımı. Ayarlar (`stableDps` 150, 10°/1 s yön kayması, 50 mm + %5 bant) geliştirme tohumunda seçildi.
- IMU yalnız eğim ve |ω| veriyor, işaretli hız yok. Yön kayması kuralı (1 s ortalama) ancak ≈1 s ve daha uzun dönüşleri yakalar; daha hızlılarını `stableDps` ve yere bakma kapısı tutar. Geliştirme tohumunda bu kural kapatılınca yanlış alarm değişmedi (0). Benzetimde olmayan yavaş kol indirmeye karşı bir önlemdir, ölçülmüş bir kazanç değildir.
- TTC düz ve sabit hızlı yaklaşım varsayar. Engele doğru dönme ve eğri yol modellenmedi.
- Acil uyarılar çarpmadan 1,5–2,0 s önce gelebilir. Kalabalık ve dar yerlerde erken uyarının rahatsızlığı bilekte ölçülmeli.
- `ObstacleRanger::kTiltTauMs` (250 ms), çağıranın `TiltFilter`'ıyla aynı olmalı (PoC'de öyle).
- Dirsekte dönme varsayımı hem benzetimde hem kodda var; benzetim bunu bağımsız doğrulayamaz.
- Modellenmeyenler: çok hedefli VL53L1X davranışı, parlak/aynasal yüzeyler, kapak camı çapraz konuşması, bacak ve kol gibi ince hareketli hedefler, gövdenin kendisi.
- Bilekte doğrulanması gerekenler: gerçek kol salınımı ve |ω| (150°/s sabit huzme varsayımı), eğim süzgecinin gecikmesi, zemin alarmları, TTC'nin yürüme hızındaki doğruluğu.

**Testler.** [obstacle_ranger_ttc_test.cpp](../../tests/media/obstacle_ranger_ttc_test.cpp) (yeni, 13 senaryo):
- uyarı mesafesi hızla büyür; yavaşta sert sınır devreye girer; profil ufukları;
- duran kullanıcı Yakın ritmi alır; sabit mesafe ve uzaklaşan hedef acil olmaz;
- duran kullanıcıya yaklaşan için tek olay; gürültüde titreme yok;
- 5 m/s'lik akla yatmaz hız; adım salınımı susturmaz; sabit okuma yoksa doğru yok;
- yavaş kol indirme; eğim gecikmesi; saat taşması; yalnız mesafe kipi.

[obstacle_ranger_test.cpp](../../tests/media/obstacle_ranger_test.cpp) ve [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp) beklentileri bilerek değişti:
- 1,2 m/s'lik yaklaşma acile 0,8 m'de değil 1,8 m'de (TTC 1,5 s) geçer ve Yakın'ı atlar.
- Profil karşılaştırması kol 10° yukarıdayken yapılır.
- 260°/s artık adım salınımı sayılır; hızlı hareket testi 350°/s kullanır.
- 0,82 m / −30° okuma, jiroskop 20°/s iken Uzak'tır (zemin olabilir), sabit huzmede Yakın.

[poc_runtime_test.cpp](../../tests/poc/poc_runtime_test.cpp) değişmeden geçer.

```
for t in tests/media/obstacle_ranger_test.cpp tests/media/obstacle_ranger_floor_cone_test.cpp tests/media/obstacle_ranger_ttc_test.cpp tests/poc/poc_runtime_test.cpp; do
  g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$t" -o /tmp/t && /tmp/t; done
```

**Önceki düzeltme (zemin ayıklama, korunuyor).** Zemin, koninin en alt ışınıyla (eksen − 13,5°) ve dirsek çevresinde dönen bilek yüksekliğiyle denetlenir. Eskiden yalnız eksene bakılıyordu ve yavaş indirilen kolda zemin acil sayılıyordu. Testi: [obstacle_ranger_floor_cone_test.cpp](../../tests/media/obstacle_ranger_floor_cone_test.cpp).

**Çalıştırma:** `scripts/tests/benchmark_obstacle_sim.sh` (≈2 dk, 16 iş parçacığı). Son tohumu çalıştırır ve raporu `release/reports/obstacle-sim-benchmark.json` dosyasına yazar. `--dev` geliştirme tohumunu, `--seed 7340561 --json <yol>` eski son tohumu, `--asan` ASan/UBSan ile kısa denemeyi çalıştırır.
