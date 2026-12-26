# Ses tanıma (Apple Sound Recognition benzeri) — tasarım

7 Aralık 2026, son güncelleme 21 Aralık 2026 (§9). Durum: **geliştiriliyor**; host testleri ve hazır veriyle ölçüm yapıldı (§8, §9). Donanımda, bilek mikrofonunda ve kullanıcıyla denenmedi.

## 1. Amaç

Kullanıcı isteği (7 Ara 2026): Apple ürünlerindeki Ses Tanıma özelliği bilekliğe gelsin: öksürük, kapı tıklatma vb.

Apple'ın listesi (iOS Erişilebilirlik → Ses Tanıma):
- Alarmlar: yangın, siren, duman.
- Hayvanlar: kedi, köpek.
- Ev: ev aletleri, araç kornası, kapı zili, kapı tıklatma, cam kırılması, çaydanlık, akan su.
- İnsanlar: bebek ağlaması, öksürük, bağırma.
- Özel ses öğretme: kullanıcı kendi zilini ya da cihazını kaydeder.

Kimin işine yarar:
- Görme engelli ama işiten kullanıcı: kulaklık takarken, gürültüde ya da uykudayken sesi kaçırabilir.
- Az işiten yaşlı kullanıcı.
- Sağırkör kullanıcı: titreşim tek kanaldır (haptics README'deki açık konu).

Bu yüzden her bildirim **konuşmasız da** anlaşılmalıdır (sessiz kip).

Kurallar:
- Ses kaydedilmez, saklanmaz, gönderilmez. Tanıma bileklikte yapılır (mevcut çevre sesi dinleme kuralı).
- Güvenlik sesleri (duman, siren, korna, cam) bugünkü gibi alarm titreşimiyle verilir.
- Bilgi sesleri (kapı, öksürük, bebek, hayvan, su, bip) kullanıcı istediği için ve istediği kadar bildirilir. Her biri ayrı açılıp kapanır.
- Hiçbir bildirim "güvende" anlamı taşımaz. Ses duyulmaması sesin olmadığı anlamına gelmez.

## 2. Yaklaşım

| Seçenek | Neden seçildi ya da seçilmedi |
|---|---|
| **Seçilen: iki katman.** (1) Standartlı tonal alarmlar için bugünkü kural tabanlı algılayıcılar: duman T3, siren, kapı zili "ding-dong", korna, çaydanlık düdüğü. (2) Diğer sesler için bileklikte çalışan küçük bir öğrenen sınıflandırıcı: log-mel öznitelikleri + küçük CNN. ESC-50'yle, artırılmış veriyle eğitilir. Cam, siren ve kornada iki katman birlikte karar verir (VEYA, sınıf başına eşik). | Kural tabanlı cam algılayıcı ayrılmış veride 4/16'da kaldı. Öksürük, kapı tıklatma, bebek ve köpek gibi sesler kuralla yazılamaz. Apple'ın özelliği de öğrenen bir modeldir. Standartlı alarmlarda kurallar belirlenimci ve test edilebilir; onları korumak riski azaltır. |
| Sesi sunucuda tanımak | Ortam sesini sürekli göndermek gizlilik kuralını çiğner, pili bitirir, ağ yokken çalışmaz. |
| Hazır büyük model (YAMNet vb.) | ≈3,7 M parametre; ESP32'nin boş flaşına (≈1 MB) ve hızına sığmaz. |
| TensorFlow Lite Micro | Bağımlılık ve kod boyutu getirir. Elle yazılmış, sıfır yığınlı bir çıkarım başlığı host'ta test edilebilir ve projenin düzenine uyar. |

## 3. Sesler

Değer `SoundAlert` enum değeridir (`firmware/sensors/SoundAlertDetector.h`). Maske biti = değer − 1. Ajan adı `X-Agent-Actions` ve `X-Device-State` içinde kullanılır.

| Değer | Ses | Ajan adı | Kaynak | Varsayılan | Tür | Sessiz kip kodu |
|---|---|---|---|---|---|---|
| 1 | Duman / yangın alarmı | `smoke` | kural | açık | güvenlik | `AlarmSmoke` |
| 2 | Siren | `siren` | kural + model | açık | güvenlik | `AlertSiren` |
| 3 | Araç kornası | `horn` | model (kural kapalı, §8) | açık | güvenlik | `AlertHorn` |
| 4 | Kapı zili | `bell` | kural | açık | bilgi | ses kodu 1 |
| 5 | Cam kırılması | `glass` | kural + model | açık | güvenlik | `AlertGlass` |
| 6 | Kapı tıklatma | `knock` | model | açık | bilgi | ses kodu 2 |
| 7 | Öksürük | `cough` | model | kapalı | bilgi | ses kodu 4 |
| 8 | Bebek ağlaması | `baby` | model | kapalı | bilgi | ses kodu 3 |
| 9 | Köpek havlaması | `dog` | model | kapalı | bilgi | ses kodu 10 |
| 10 | Kedi miyavlaması | `cat` | model | kapalı | bilgi | ses kodu 11 |
| 11 | Akan su | `water` | model | kapalı | bilgi | ses kodu 7 |
| 12 | Bip / çalar saat / cihaz uyarısı | `beep` | model | kapalı | bilgi | ses kodu 5 |
| 13 | Çaydanlık düdüğü | `kettle` | kural | kapalı | bilgi | ses kodu 6 |

- Varsayılan maske `0x003F` (1–6). Tümü: `0x1FFF`.
- Bağırma ve özel ses öğretme bu sürümde yok (§7).

## 4. Arayüzler

### 4.1 Bileklik (C++, host'ta test edilir)

| Dosya | Ne |
|---|---|
| `firmware/sensors/LogMel.h` | 16 kHz, 20 ms adım (320 örnek), Hann pencere, 40 mel bandı, log. Eğitimdeki numpy ikiziyle aynı sonucu verir (eşlik testi). |
| `firmware/sensors/SoundClassifier.h` | Sıfır yığın. Ağırlıklar flaşta (`SoundModelWeights.h`, üretilir). Etkinleştirme belleği çağıranın verdiği karalama alanıdır (cihazda PSRAM). `pushMel()` ucuzdur; `classify()` ağırdır ve düşük öncelikli görevde ≈0,5 s'de bir çalışır. |
| `firmware/sensors/SoundRecognizer.h` | Kural algılayıcı + sınıflandırıcı birleşimi. Sınıf başına eşik ve "n pencereden k'sı" onayı, sınıf başına bekleme süresi, maske. Çıktı `SoundAlertResult`. |
| `firmware/haptics/SoundCode.h` (ya da `DirectionCode.h` genişletmesi) | Sessiz kip ses kodu: `SoundHeard` işareti, ara, numara (dokunsal saatin saat grubu). |
| `firmware/poc/PocRuntime.h` | Bildirim kuralı, maske, son duyulan ses, ajan eylemi. |
| `firmware/poc/AgentLink.h` | `sounds=<hex>` ayar eylemi; `X-Device-State`'e `snd=<hex>` ve `heard=<ad>:<yaş_s>`. |

### 4.2 Ajan

- **Ayar eylemi** `sounds=<1–4 hane hex>` (ör. `sounds=7f`): yeni maske. Sunucu, `X-Device-State`'teki `snd`'den başlayıp bit ekler ya da çıkarır. Bileklik bunu NVS'e yazar.
- **Cihaz durumu:**
  - `snd=<hex>`: açık seslerin maskesi.
  - `heard=<ad>:<saniye>`: son 10 dakikada tanınan son ses.
- **Türkçe komutlar:** "öksürüğü de bildir", "kedi sesini bildirme", "hangi sesleri dinliyorsun", "bütün sesleri dinle", "yalnız alarmları dinle", "ne duydun", "kapı mı çaldı".
- Güvenlik seslerini kapatmak yalnız kullanıcının kendi açık sözüyle olur. Modelin (yerel Gemma) önerdiği bir eylemle güvenlik sesi kapanmaz; açık kalan bir güvenlik sesini "kapattım" diyen model cümlesi de doğru bilgiyle değiştirilir.

## 5. Bildirim (bileklikte)

1. **Güvenlik sesi:** alarm titreşimi. Duman, siren ve korna sessiz kipte de söylenir; cam yalnız sessiz kip kapalıyken (bugünkü kural).
2. **Bilgi sesi:**
   - Sessiz kip kapalıysa `SoundHeard` titreşimi ve sesin adı söylenir ("Kapı tıklatılıyor.").
   - Sessiz kipte ses kodu titreşir: işaret, ara, numara.
   - Aynı ses için bekleme süresi var (öksürük, havlama gibi tekrar eden seslerde ≥ 30 s). Okuma, konuşma ya da yön kodu sürerken bilgi sesi kuyrukta bekler ve en çok 10 s sonra düşer.
3. "Ne duydun?" sorusuna sunucu `heard`'den cevap verir.

## 6. Ölçüm

- **Veri:** ESC-50 (CC BY-NC 3.0, git dışı, `.tools/datasets/esc50`). Konuşmaya karşı yanlış alarm için Piper ile üretilmiş Türkçe konuşma.
- **Rapor:** 5 katlı çapraz doğrulama. Eşikler yalnız eğitim katlarından seçilir. Sınıf başına sayılarla duyarlılık ve kesinlik, hedef dışı seslerde saatlik yanlış alarm, gürültü ve seviye taraması.
- **Gönderilen model** bütün katlarla eğitilir.
- Not: kural tabanlı cam algılayıcısının ayarında 4–5. katlar test olarak bir kez kullanıldı; model çapraz doğrulamada onları da kullanır, bu yazılır.

## 7. Bu sürümde olmayanlar

- **Bağırma:** veri yok, konuşmayla karışır.
- **Özel ses öğretme:** kullanıcının kendi zilini 5 örnekle öğretmesi. Gömme vektörü + kosinüs benzerliği, NVS'te yalnız vektör; sonraki adım. Vektörü sınıflandırıcı artık veriyor (`SoundClassifier::embedding`), ama kayıt, saklama ve eşik yazılmadı.
- **v84 hedefi:** `MultimodalRuntime` 20 Aralık'ta `SoundRecognizer`'a bağlandı ve host'ta test edildi. Bu çalışma zamanını derleyen bir sketch henüz yok.

## 8. Durum ve ölçülenler (7 Aralık 2026)

Hepsi host testi, benzetim ve hazır veri kümesiyle. Donanımda, bilek mikrofonunda ve kullanıcıyla hiçbiri denenmedi.

| Parça | Yapılan | Ölçülen |
|---|---|---|
| Model | 1 s log-mel (50 × 40) → 3×3 kök + 5 derinlik ayrık blok → 11 çıktı. 24.643 ağırlık (98,6 KB flaş), pencere başına 1,51 M çarpma-toplama, 63,4 KB karalama alanı (PSRAM). | ESP32'de pencere başına 40–70 ms **tahmin** (komut sayımından; ölçülmedi); saniyede 2 pencere, bir çekirdeğin ≈%8–14'ü. C++ çıkarımı PyTorch'la aynı (en büyük fark 6×10⁻⁷). |
| ESC-50, 5 katlı çapraz doğrulama (sınıf başına 40 kayıt, temiz) | Eşikler yalnız eğitim katlarından seçildi. | Kapı tıklatma 28/40 (kesinlik 28/41), öksürük 27/40 (27/37), bebek 29/40 (29/40), köpek 29/40 (29/34), kedi **22/40** (22/27), akan su 31/40 (31/37), bip 27/40 (27/32), cam 30/40 (30/46), siren 25/40 (25/41; 24 Aralık'taki kararla 24/40, 24/29), korna 24/40. %95 güven aralıkları ≈ ±15 puan. |
| Yanlış alarm | — | ESC-50'nin hedef dışı kayıtlarında saatte 46,8 (her kayıt yoğun bir ses olayı olduğu için gündelik yaşamı abartır). Piper ile üretilmiş 53 dk Türkçe konuşmada 1 (o da korna kuralından; kural artık kapalı). |
| Gürültü | — | 10 dB SNR'de 234–246/400 (temizde 272/400); 0 dB'de motor 171, tren 151, yağmur 98. |
| **Yeni model `final2` (24 Aralık)** | Eğitime hesapla üretilen siren ve kornalar katıldı; ağ boyu aynı. | Siren 24 → **28/40**, hedef dışı kayıtlarda uyarı 79 → **59** (26,5/sa), toplam 271 → 272/400. Bedeli: öksürük 27 → 17, cam 30 → 27. Üstteki satırlar ilk modelindir. Görülmüş katlarda geliştirme ölçümü; kartta ve sokakta denenmedi. |
| Siren kararı (24 Aralık) | Kuralın duyduğu siren, model de 1 s içinde en az 0,5 olasılık verirse duyurulur; model çalışmıyorsa kural tek başına uyarır. | Yanlış uyarı alan kayıt 16 → **5**, yakalanan 25 → 24/40. Görülmüş katlarda ölçüldü; sokakta denenmedi. |
| Korna kararı | Kural algılayıcısı 2/40 yakalayıp 39 kayıtta yanlış uyarı verdi; `SoundRecognizer`'da korna yalnız modelden gelir. | Karar test katlarına bakılarak verildi; korna sayıları iyimser. |
| Çaydanlık | Kural (sürekli dar bantlı ton ≥ 1,5 s). | Yalnız sentetik sinyallerle sınandı. "Sürekli ses" koşulu ESC-50 cırcır kayıtları görüldükten sonra eklendi; ESC-50'deki 0/2000 yansız değil. |
| Titreşim | `SoundHeard` = `. . . —`. Sessiz kipte ses kodu: aynı işaret, ara, numara (dokunsal saatin saat grubu). Numaralar §3 tablosunda; uzun vuruş sayısı sesin türünü söyler. | Algı modelinde 0 karışan çift. Konuşmasız tanınan desen sayısı durum başına en çok 8 (yürüme 8, tarama cevabı 5, diğer 4; toplam 10). |
| Ajan | `sounds=<hex>` ayarı, `snd` / `heard` durumu, Türkçe komutlar, güvenlik sesleri için koruma. | 251 servis testi, cihaz–sunucu uyum testi geçti. |
| Bileklik | Maske, bildirim kuralı (boşta bekleme, 10 s sonra düşme, tarama cevabından 2 s sonra), sessiz kip kodu, "ne duydun". Fabrika ayarında maske varsayılana döner. | `poc_runtime_test` 116 senaryo / 4.718 kontrol. |
| Çizim (ESP32-CAM) | Mikrofon görevi kuralları ve log-mel'i çalıştırır. Ayrı, düşük öncelikli ses görevi sınıflandırır. Bellek PSRAM'da ≈90 KB. Maskede model sesi yoksa sınıflandırma atlanır. Hoparlör ya da motor çalışırken pencere atılır. | Üç derleme uyarısız. Mikrofonlu derleme %68 program, IRAM'de 700 bayt boş (değişmedi). Pencere başına ≈50–110 ms tahmin; ölçülmedi. |

Açık konular:
- Kedi (22/40) ve korna/siren kesinliği zayıf. Daha çok veri gerekiyor: bilek mikrofonuyla kayıtlar, FSD50K.
- Kural tabanlı algılayıcı yavaş bir "wail" sirenini kapı zili sanabiliyordu; 20 Aralık'ta düzeltildi (sentetik 1024 sirende 475 → 12). Yavaş siren kuralla hâlâ yakalanmıyor; onu yalnız model yakalayabilir.
- ESC-50 CC BY-NC 3.0 lisanslıdır; ağırlıklar ticari olmayan veriden türetildi.
- Ayrıntı: [sensors README "Ses tanıma"](../../firmware/sensors/README.md), [haptics README](../../firmware/haptics/README.md), [services/ocr/README.md](../../services/ocr/README.md).

## 9. 20–21 Aralık 2026 değişiklikleri

Hepsi host testi ve geliştirme ölçümüdür: ESC-50'nin beş katı da 7 Aralık'ta görülmüştü. Kartta hiçbir süre ölçülmedi. Sayılar ve yöntem: [sensors README](../../firmware/sensors/README.md) "Ses tanıma: 20 Aralık 2026 değişiklikleri".

| Değişiklik | Durum | Sonuç |
|---|---|---|
| Sessizlik kapısı (`SoundActivityGate.h`) | Bağlı, açık | Odanın gürültüsünün üstüne çıkmayan pencere sınıflandırılmaz. Ölçülen 9 koşulda hiçbir yakalama kaybolmadı; sessiz odada çıkarımların %25–99,7'si atlandı. Kurallar kapıdan etkilenmez. |
| int8 sınıflandırıcı (`SoundClassifierInt8.h`) | Bağlı, **kapalı** (`REHBER_POC_SOUND_INT8=0`) | Flaş 98,6 → 30,0 KB, karalama 63,4 → 15,8 KB. Yakalama 272 → 274/400. Hız ölçülmeden açılmaz. |
| Karar kuralı: EMA + çift eşik | **Reddedildi** | Yanlış uyarı azalıyor, ama temizde 8 ses daha kaçıyor; aynı eğride daha sıkı bir eşikten farkı yok. |
| Yavaş siren ≠ kapı zili | Bağlı, açık | Yukarıda. Bildirim bekletmesi tehlike seslerini artık tutmaz. |
| Bas-konuş kaydı: 120 Hz süzgeç + tepe sınırlayıcı | Bağlı, açık (`REHBER_POC_SPEECH_FRONTEND=1`) | Taşmada kırpma yerine sınırlama. Konuşma tanımaya etkisi ölçülmedi. |
| Gömme vektörü (özel ses öğretme) | Yalnız arayüz | §7. |
| Eğitim artırmaları (SpecAugment, mixup, kırpma, zor örnek) | Betikte bayrak, **model değişmedi** | Üç bölünmelik kısa eğitimde işe yaradı (123 → 143/240) ama siren düştü ve bugünkü modeli (146/240) geçmedi. Tam uzunlukta koşu gerekir. |
| ESP-NN / ESP-DSP çekirdekleri | Bağlanmadı | Klasik ESP32'de hız getirmez; ESP32-S3 kartı ister. |
| Yeni veri (FSD50K, AudioSet, MUSAN), öğretmen model, çok etiketli çıktı, PCEN | Yapılmadı | İndirme ve bilek mikrofonuyla kayıt ister. |

**Mikrofonlu yapı bu kartta sığıyor mu?** Evet. Yerel çekirdek 3.3.11 ile 1.372 bayt IRAM taşıyordu; newlib'in saat dilimi kodu çıkarılınca 1.545 bayt boş kaldı. Yalnız derlendi. Neden ve sıradaki seçenekler: [RehberPoc README](../../firmware/esp32/RehberPoc/README.md) "IRAM". Kamera ile mikrofon klasik ESP32'de aynı I2S0 birimini sırayla kullanır; ikisi aynı anda çalışamaz. Bunu yalnız ESP32-S3 çözer.
