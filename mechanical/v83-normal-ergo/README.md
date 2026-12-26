# REHBER v83 — Ergonomik ve Görme Engelli Erişilebilir Normal Kasa

PoC kasasından (`v68`–`v82`) ayrı olarak **normal hedef bileklik** (`41,0 × 47,0 × 9,85 mm` gövde) için, [2026-11-28 normal kasa incelemesi](../../docs/incidents/2026-11-28-normal-kasa-incelemesi.md) bulgularını ve görme engelli kullanım ergonomisini sıfırdan çözen doğrulanmış iki parçalı CAD sürümüdür.

## Öne Çıkan İyileştirmeler

- **İki parçalı su geçirmez kabuk:** `base_plate` + `top_shell` (0,20 mm PSA conta kanalı, kademeli iç geçme dudağı, 4× kör M1.6 köşe vidası); `3/3` tek gövdeli kapalı manifold STL (`watertight=True`, `bodies=1`, `nonmanifold_edges=0`).
- **Üst kabukla yekpare 22 mm kordon kulakları:** Toplam kordon-kordon eni **`45,8 mm`** (5. persentil ince bilek uyumlu). Kordon çekme kuvveti alt/üst IP67 conta ek yerini zorlamaz.
- **Görme engelli dokunsal ergonomi** (dokunsal nokta ve çubuk ISO 24503’ün konusudur; standardın ölçüleri okunmadı, uygunluk iddiası yok):
  - Saat 12 yönünde (`X = 0` dış yan duvar) `0,9 × 9,0 × 1,0 mm` dokunsal yön sırtı (ters takmayı önler).
  - Kol ağzından etkilenmeyen orta-distal bölgede iki geniş `12,0 × 10,2 mm` tuş: **STOP** (dışbükey + `0,60 mm` çubuk) ve **READ** (parmak yastığı içbükey çukur + `0,60 mm` nokta) + aralarında `0,95 mm` ayırıcı sırt.
- **Merkezlenmiş kubbeli PPG adası:** `MAX30101` tam bilek merkezinde (`X = 20,5 mm`, ulnar stiloid ofseti **`0,0 mm`**).
- **Entegre mühürlü tambur yuvası ve `-110°` mahremiyet parkı:**
  - `0,80 mm` 6 katmanlı standart ana PCB tambur yuvası çevresinde U-kesimli (ıslak PCB riski 0).
  - Düz optik pencere (`0,00 D` astigmat), `6,0 × 6,0 × 4,4 mm` CCM + yüksek-CRI okuma aydınlatma LED'i, sağ içi boş `Ø1,8 mm` mikro-koaks geçişi ve `-110°` konumunda **`0,000 mm³`** dış görüş (`probe 10`).
  - Yazılım karşılığı: [DrumMotion.h](../../firmware/mechanics/DrumMotion.h) (`DrumGeometry::ergonomicV83()`).
- **Gerçek bileşen zarfları ve termal ayrım:**
  - Şişme paylı (`+%10 Z` + `0,5 mm` PORON) `601827` pil (`28,8 × 19,6 × 6,60 mm`).
  - Gerçek `12,0 × 5,5 × 3,0 mm` `AS01208MS-SC12-WP-R` hoparlör + `0,30 cm³` sızdırmaz arka hacim.
  - **Çift Yüksek-SNR (`69 dBA`) IP67 Dijital MEMS Mikrofon Dizisi (`MK1` + `MK2`) ve Sızdırmaz Silikon Akustik Botlar:**
    - `MK1` (birincil ağız yönlü konuşma mikrofonu, sağ distal köşe `X = 34,8..38,3; Y = 37,5..40,15 mm`, hoparlörden `33 mm` uzakta) ve `MK2` (ikincil huzmeleme ve rüzgâr/yankı referans mikrofonu, sol orta rijit PCB çıkıntısı `X = 2,6..6,1; Y = 20,05..22,70 mm`) **`37,3 mm`** diyagonal tabanla aynı I2S veriyolunu (`L/R=GND` & `L/R=VDD` -> **0 ek GPIO**) paylaşır.
    - İki mikrofon da sızdırmaz elastomer silikon akustik bacalarla gövde içi boşluktan (LRA/step/hoparlör gövde rezonansı) tamamen izole edilerek üst kapaktaki **`120°` rüzgâr-kırıcı pahlı `Ø1,10 mm` + `Ø2,60 mm` ePTFE IP67** portlarına bağlanır (`probe 13` = `0,00000 mm³`). Üst yüz yerleşimi sayesinde bilek kaldırıldığında doğrudan ağza bakar, kol ağzı kapatmaz ve bileklik gece şarj beşiğindeyken bile tamamen açıktır.
  - `U1` (`ESP32-S3`) ve `U2` (`nRF9151`) yatayda 16 mm ayrılmış; `Z`-ekseni LRA dokunsal motor ve Gore-Tex basınç dengeleme portu tanımlı.
  - Kütle / ağırlık merkezi tahmini: **`19,95 g`**, geometrik merkezden ofset `[-0,18; +0,22; +0,22] mm`.

## Tek Elle Görme Engelli Şarj Tasarımı (`charge_dock83.scad`)

Bilekliği bakmadan, tek elle, kordonu çözmeden şarja bırakıp almak için en kolay fiziksel tasarım uygulandı:
- **Yönsüz 3-Pin Simetrik Pogo (`GND — +5V — GND`):** `X = 14,5 / 20,5 / 26,5 mm`, `Y = 5,2 mm`. Kablo veya seyahat başlığı ters de takılsa düz de takılsa doğru kutupta çalışır.
- **Sıfır Hall Sensörü Sapması:** Bileklik tabanının iç ceplerinde yalnız 2 adet pasif `Ø3,8 × 0,5 mm` 430 paslanmaz çelik disk bulunur (`0,40 mm` kesintisiz sızdırmaz PC taban arkasında, `U7` `TMAG5273` sensöründen `34 mm` uzakta). Neodyum mıknatıslar (`2× Ø4,5 × 3 mm N52`) yalnız dış beşikte ve seyahat başlığındadır.
- **Huni Ağızlı Ağırlıklı Masaüstü Şarj Beşiği ([dock.stl](stl/dock.stl)):**
  - `38°` huni yanakları (`±3,8 mm` kör yakalama alanı) bilekliği kendiliğinden pimlerin üstüne merkezler.
  - Açık sol/sağ kordon geçiş kemerleri sayesinde kordonu çözmeden tek elle bırakılır ve alınır.
  - Alt balast boşluğu (`~130 g` ağırlık + kaymaz silikon altlık) tek elle kaldırırken beşiğin kaymasını önler.
  - Merkez PPG kubbe yuvası + arka dokunsal el durağı ters koymayı fiziksel olarak hissettirir; ön başparmak oyuğu tek parmak hareketiyle kolayca kaldırmayı sağlar; arka yüzde evrensel USB-C kart yuvası bulunur.
- **Cep Boyu Yönsüz Mıknatıslı Seyahat Başlığı ([puck.stl](stl/puck.stl)):** Aynı simetrik 3-pin pogo/mıknatıs düzeniyle seyahatte her iki yönde de takılır.
- **Gözsüz Şarj Onayı (Yazılım + Haptik):** [ChargeFeedback.h](../../firmware/system/ChargeFeedback.h) ve [TactonHaptic.h](../../firmware/haptics/TactonHaptic.h) (`ChargeStarted`, `ChargePoorContact`, `ChargeFull`, `ChargeDisconnected`) + Android [MainActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/MainActivity.java) sesli şarj oturma/çıkarma onayı.
- **Eşzamanlı Görüntü + Net Ses ve Hızlı Yanıt (Yazılım + Haptik):** [MemsMicProfile.h](../../firmware/sensors/MemsMicProfile.h) (`v83DualMemsBeamform`), [AudioFrontEnd.h](../../firmware/sensors/AudioFrontEnd.h) (4. derece 120 Hz HPF + çift mikrofon rüzgâr/huzmeleme + yumuşak sınırlamalı AGC + `<= 30 ms` VAD & `100 ms` pre-roll), [SoundAlertDetector.h](../../firmware/sensors/SoundAlertDetector.h), [MultimodalRuntime.h](../../firmware/system/MultimodalRuntime.h) (Çekirdek 1 ses/güvenlik + Çekirdek 0 görüntü eşzamanlı çalışma ve acil alarm kesmesi) + Android [AudioFrontEnd.java](../../apps/android/app/src/main/java/org/rehber/bileklik/AudioFrontEnd.java), [SoundAlertMonitor.java](../../apps/android/app/src/main/java/org/rehber/bileklik/SoundAlertMonitor.java) (donanım NS/AEC/AGC + `URGENT_AUDIO`), [InstantReadActivity.java](../../apps/android/app/src/main/java/org/rehber/bileklik/InstantReadActivity.java) (kamera açıkken eşzamanlı çevre sesi dinleme + canlı kısmi sesli komutlar) ve [VoiceCommandParser.java](../../apps/android/app/src/main/java/org/rehber/bileklik/VoiceCommandParser.java).

## Doğrulama ve Dosyalar

- Kaynak CAD: [normal_ergo83.scad](normal_ergo83.scad), [charge_dock83.scad](charge_dock83.scad)
- Otomatik doğrulama betiği: [check_normal_ergo83.py](../../scripts/mechanical/check_normal_ergo83.py)
- Son doğrulama kaydı: [check.json](check.json) (`parts=5/5`, `probes=16/16` `0,00000 mm³`, `renders=6/6`)
- Parça STL'leri: [base.stl](stl/base.stl), [top.stl](stl/top.stl), [drum.stl](stl/drum.stl), [dock.stl](stl/dock.stl), [puck.stl](stl/puck.stl)

### Görsel Önizlemeler

![Üst izometrik görünüm](preview/iso.png)
![Alt taban, 3-pin simetrik şarj ve -110 derece mahremiyet parkı](preview/bottom_privacy.png)
![İç yerleşim kesiti](preview/cutaway.png)
![Tek elle huni şarj beşiği](preview/dock_iso.png)
![Bileklik şarj beşiğine oturmuş hâlde](preview/dock_seated.png)
![Şarj beşiği kesit görünümü](preview/dock_cutaway.png)

> **Sınır notu:** Bu klasördeki tüm doğrulamalar OpenSCAD + `trimesh` geometrik/manifold kontrolleridir; fiziksel kalıplama/baskı, IP67 daldırma, düşme, RF/SAR veya insan deneyi henüz yapılmamıştır.

> **Bilinen hata (4 Aralık 2026):** Eş eksenli step motoru (`stepper_drive()`, Z 4,3–10,3 mm) üst kabukla 33,8 mm³ çakışıyor ve kabuğun 0,45 mm dışına taşıyor. 3. prob motoru yalnız yongalara karşı denetliyordu. Ayrıca düz taban yuvarlak bileğe oturmuyor. Ayrıntılar ve yerine gelen eğik gövde: [2026-12-04 raporu](../../docs/incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md), [v84-hissedilmez](../v84-hissedilmez/README.md).
