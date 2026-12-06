# REHBER — Görme Engelli Erişilebilirlik ve Normal Kasa Ergonomi İyileştirmeleri

29 Kasım 2026 · Bu kayıt, [2026-11-28 normal kasa incelemesi](2026-11-28-normal-kasa-incelemesi.md) bulgularını gideren ve REHBER bilekliğini görme engelli kullanıcılar için uçtan uca daha erişilebilir kılan beş katmanlı (OCR/TTS servisi, ortak C++17 firmware, Android uygulaması, mekanik `v83-normal-ergo` ve doğrulama testleri) eklemeleri özetler.

## 1. OCR ve TTS Servisi (`services/ocr/`)

Kaynak: [app.py](../../services/ocr/app.py), [service_test.py](../../tests/service/service_test.py), [services/ocr/README.md](../../services/ocr/README.md)

- **Eyleme geçirilebilir görüntü tanısı (`diagnose_image`):** Karanlık (`dark`), aşırı parlak/parlama (`overexposed`), bulanık (`blurry`) veya okunaklı (`ok`) analizi. Metin bulunamadığında (`HTTP 422`) JSON içinde Türkçe yönlendirme ipucu (`diagnosis`, `hint`) döner.
- **Sesli kadraj yönlendirmesi (`X-Guidance-Audio: 1`):** İstemci bu başlığı gönderdiğinde 422 JSON yerine doğrudan Türkçe sesli yönlendirme MP3'ü (`X-Guidance-Code`) üretir; kullanıcı telefon ekranına bakmadan kamerayı düzeltebilir.
- **Ortam ışığı algılama ucu (`POST /v1/light`):** Görme engelli kullanıcıların ışık açık/kapalı kontrolü yapabilmesi için ortalama parlaklık üzerinden `dark` / `dim` / `bright` ve Türkçe cümle döner.
- **Otomatik sayfa yönü ve kontrast düzeltme:** `ImageOps.autocontrast(cutoff=1)` ve `0° → 180° → 90° → 270°` yön denemesi ile ters veya yan tutulan belgeleri ek kullanıcı çabası olmadan okur.
- **Ayarlanabilir konuşma hızı ve doğal okuma:** `X-Speech-Rate` (`100..300` kpm, varsayılan `165`), satır sonlarına doğal duraklama (`format_speech_text`), `> 800` karakter metinlerde net kesilme bilgisi, `REHBER_AUDIO_GAIN` (varsayılan `0.85`) ve `REHBER_TTS_ENGINE=espeak|piper` (yerel sinirsel TTS) desteği.

## 2. Ortak Firmware Katmanı (`firmware/`)

Kaynak: [TactonHaptic.h](../../firmware/haptics/TactonHaptic.h), [BlindButtonUx.h](../../firmware/system/BlindButtonUx.h), [DrumMotion.h](../../firmware/mechanics/DrumMotion.h), [blind_ux_and_tacton_test.cpp](../../tests/media/blind_ux_and_tacton_test.cpp)

- **Ritmik LRA/ERM takton sözlüğü (`TactonHaptic.h`):** Tek aktüatörlü bileklikte Jones & Sarter (2008) ilkelerine göre ritim + genlik zarfıyla ayrışan 14 takton (`Left`, `Right`, `Straight`, `PreTurnLeft`, `PreTurnRight`, `OffRoute`, `GpsWeak`, `Arrived`, `ReadAccepted`, `WorkingTick`, `ReadFailed`, `Stopped`, `SosCountdown`, `SosSent`), güvenlik önceliğiyle kesme (preemption) ve `100 ms` geç-yoklama güvenlik kapaması.
- **İki düğmeli görme engelli UX durum makinesi (`BlindButtonUx.h`):**
  - `STOP` kısa basış: her durumda koşulsuz iptal (`StopAll`), sıfır gecikme.
  - `READ` kısa basış (`ReadOrCapture`), çift basış `≤ 450 ms` (`RepeatLastRead`), uzun basış `≥ 1500 ms` (`SpeakStatus`).
  - `STOP` uzun basış `≥ 1500 ms` (`CycleVolume`: 3 ses kademesi).
  - `READ + STOP` birlikte `≥ 3000 ms` (`SosTrigger`).
  - Ağ/OCR beklemesi sırasında `2,5 s` aralıklı sakinleştirici çalışma tiki (`pollWorkingTick`), ortam ışığı sınıflandırması ve otomatik okuma LED politikası (`shouldEnableCaptureLed`), sol/sağ bilek eğim ekseni çevirme (`BlindUserPreferences`).
- **`v83` ergonomik tambur ve `-110°` mahremiyet parkı (`DrumMotion.h`):** Mevcut varsayılan `DrumGeometry{}` yapısını bozmadan `DrumGeometry::ergonomicV83()` (`1,20 mm / 45°`, `[-110°, +45°]`, `parkDeg = -110°`), `DrumLimits::ergonomicV83()` (`420 pps`), `park()` ve `isParked()` eklendi.

## 3. Android Eşlikçi Uygulaması (`apps/android/app/`)

Kaynak: [MainActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/MainActivity.java), [Navigation.java](../../apps/android/app/src/main/java/org/rehber/bileklik/Navigation.java), [RouteRecorder.java](../../apps/android/app/src/main/java/org/rehber/bileklik/RouteRecorder.java), [NavigationTest.java](../../apps/android/app/src/test/java/org/rehber/bileklik/NavigationTest.java), [RouteRecorderTest.java](../../apps/android/app/src/test/java/org/rehber/bileklik/RouteRecorderTest.java)

- **TalkBack çift-ses çakışmasının giderilmesi:** `AccessibilityManager.isTouchExplorationEnabled()` kontrolü ile TalkBack etkinken `say()` yalnız `ACCESSIBILITY_LIVE_REGION_POLITE` durum alanını günceller; `tts.speak()` ile üst üste binmeyi ortadan kaldırır.
- **Kalıcı konuşma hızı seçici:** `SharedPreferences` üzerinde saklanan `0,85x / 1,0x / 1,35x / 1,75x` konuşma hızı düğmesi.
- **OCR parlaklık tanısı ve hızlı Işık Kontrolü:** Metin okunamadığında ortalama parlaklık analiziyle karanlık/parlama/mesafe yönlendirmesi; ayrıca tek dokunuşla `"Işık kontrolü"` (karanlık / loş / aydınlık sesli bildirimi).
- **Geliştirilmiş rota yönlendirmesi:** `15–30 m` mesafede nokta başına tek seferlik dönüş ön-uyarısı, `14–25 m` arası yumuşak rotadan sapma ikazı (histerezisli), zayıf GPS (`> 12 m`) ile rotadan çıkma (`> 25 m`) uyarılarının net ayrımı.
- **Refakatçiyle erişilebilir rota kaydedici (`RouteRecorder`):** Yürürken canlı GPS ile `Sol / Sağ / Düz / Varış` noktaları ekleme, `≤ 12 m` doğruluk + `25–200 m` mesafe + `RouteBinary` dönüş yönü tutarlılığı denetimi, anında etkinleştirme ve sürüm-1 JSON paylaşımı.
- **4 yönlü titreşim alıştırması:** Bileklik sekmesinde `Sol / Sağ / Düz / Varış` taktonlarının yürüyüş öncesi denenebilmesi.

## 4. Ergonomik Normal Kasa (`mechanical/v83-normal-ergo/`)

Kaynak: [normal_ergo83.scad](../../mechanical/v83-normal-ergo/normal_ergo83.scad), [check_normal_ergo83.py](../../scripts/mechanical/check_normal_ergo83.py), [v83 README](../../mechanical/v83-normal-ergo/README.md), [check.json](../../mechanical/v83-normal-ergo/check.json)

- Tarihsel `mechanical/v04..v82` klasörlerine dokunulmadan yeni `mechanical/v83-normal-ergo/` sürümü oluşturuldu.
- `3/3` tek gövdeli kapalı manifold STL (`base.stl`, `top.stl`, `drum.stl`), `11/11` `0,00000 mm³` çakışma/işlev probu ve `3/3` önizleme görseli doğrulandı.

## 5. Doğrulama Sınırları

- Tüm Python, C++17 (ASan/UBSan), Android JUnit + Lint + debug APK, OpenSCAD/`trimesh` ve belge bağlantı kontrolleri yerel olarak çalıştırılıp geçti.
- **Henüz yapılmayan fiziksel kapılar:** 3B baskı/kalıplama, IP67 daldırma, 1,5 m düşme, gerçek donanımda BLE/LTE/GNSS/RF/SAR ölçümü ve görme engelli gönüllülerle saha kullanılabilirlik testi.
