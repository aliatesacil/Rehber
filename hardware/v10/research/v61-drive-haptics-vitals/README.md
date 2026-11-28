# v61 — Hissedilmeyen kamera sürüşü, iç titreşim motoru, sağlık sensörü ve tek bileklik fiyatı

Tarih: 2 Kasım 2026.

İstek:
- Kameranın hareketi bilekte titreşim olarak hissedilmemeli.
- Kamera yeterince hızlı dönmeli.
- İçeride kullanıcı için ayrı, farklı frekanslarda titreyebilen bir motor olmalı.
- Nabız gibi sağlık sensörleri bulunmalı.
- Sonra tek bilekliğin üretim fiyatı.

![v61](../../../../mechanical/v61-isolated-drive/preview/rehber-v61-isolated-drive.png)

**Bütün sonuçlar model ve bilgisayar testidir. Fiziksel prototip yapılmadı ve ölçüm yok.**

## 1. Kamera sürüşü: hızlı ve bilekte hissedilmeyen

| | v60 | v61 |
|---|---|---|
| Motor | sonsuz vidalı mikro dişli motor + DRV8837 | Ø6 mm vidalı mikro adım motoru (M2 × 0,4) + TMC2300 StealthChop |
| Tambura aktarım | sonsuz vida | sol mildeki helisel kam: 2,0 mm somun hareketi = 45° (doğrusal) |
| Bağlantı | motor gövdeye sabit | motor, vida, somun **ve tambur** tek alüminyum çerçevede, 4 jel takoz üstünde |
| Enerjisiz tutma | evet | evet (vida geri dönmez) |

Hareket profili minimum-sarsıntı (5. derece) eğrisidir. Hız gerektiğinde yumuşak STOP yapılır. Kaynak: [DrumMotion.h](../../../../firmware/mechanics/DrumMotion.h), [drum_motion_test.cpp](../../../../tests/media/drum_motion_test.cpp).
- −45° → +45°: **0,443 s**. 0 → 45°: **0,222 s**.
- Tam hızdan STOP: 87 ms (en çok 16,4° ileri gider).

Titreşim modeli: [drum_vibration_v61.py](../../../../scripts/hardware/drum_vibration_v61.py) → [drum-vibration-friction0.08mNm.json](drum-vibration-friction0.08mNm.json). Bileğe üç yol hesaplandı:
- (A) hareketli kütlenin tepkisi,
- (B) mikro-adım dalgalanması (takozlardan geçer),
- (C) contaların sürtünme takılması (doğrudan kasaya geçer).

Sonuç:
- Bilek-deri eşiğinin en kötü noktada **16,6 dB altında**; hedef ≥10 dB.
- Koşul: tambur contalarının sürtünmesi ≤0,08 mN·m (PTFE dolgulu LSR). 0,15 mN·m'de pay 11,2 dB'ye iner.
- Motor dalgalanması çerçevenin içinde kalıyor. Baskın yol C.

## 2. Kullanıcı titreşim motoru: ayrı, farklı frekanslarda

- **Motor:** Gövdenin içinde tek bir Precision Microdrives 307-105 ERM. Ana karta yapışık, yani kasaya rijit bağlı. Kameranın motorundan tamamen ayrı; hissedilmesi istenen tek motor bu. Kayış köklerindeki iki motor ve kayıştan geçen kabloları kaldırıldı.
- **Frekans:** ERM'in titreşim frekansı dönüş hızıdır; ortalama gerilim (PWM) ile 90–230 Hz arasında ayarlanır. Hızlı kalkış için kısa bir tam-güç "kick" verilir ([ErmTone.h](../../../../firmware/haptics/ErmTone.h)).
- **Kalibrasyon:** Her motor bir kez, bileklikteki ivmeölçerle (LIS2DW12) iki noktadan kalibre edilir. Kalibrasyonsuz hata %29'a çıkabiliyor, kalibrasyonla **%0,6**.
- **Tonlar:** düşük 100 Hz, orta 150 Hz, yüksek 210 Hz. Toleransın en kötü köşelerinde bile oranlar ≥1,4 (hissedilen ayrım için ~%20–30 yeterli).
- **Yön kodu:** Navigasyondaki sol/sağ yön artık frekansla veriliyor: sol = düşük, sağ = yüksek ([SingleErmHaptic.h](../../../../firmware/haptics/SingleErmHaptic.h)). Mevcut `HapticCues` ritimleri değişmedi.

Testler:
- [erm_tone_test.cpp](../../../../tests/media/erm_tone_test.cpp): 418 senaryo. Motor ve pil toleransları altında kalkış ≤83 ms, motor gerilimi hiçbir zaman 3,6 V'u aşmıyor.
- [single_erm_haptic_test.cpp](../../../../tests/media/single_erm_haptic_test.cpp): 22 senaryo. Ton hatası en çok %0,5. STOP, düşük pil ve PWM arızası da test edildi.

## 3. Sağlık sensörü: nabız ve SpO₂

MAX30101 (kırmızı + IR, 100 örnek/s) gövde altındaki sağlık kartında, cilde bakan pencerede duruyor. Algoritma STM32 üzerinde çalışıyor.
- **Sürücü** ([Max30101.h](../../../../firmware/health/Max30101.h)): kimlik kontrolü, reset, yapılandırma, FIFO'nun başa dönmesi ve taşma.
- **Algoritma** ([PpgVitals.h](../../../../firmware/health/PpgVitals.h)):
  - Nabız: atım sinyalinin eğimi + otokorelasyon periyodu. Dikrotik dalga ve fazla/eksik atımlar ayıklanır.
  - SpO₂: kırmızı/IR AC regresyon oranı.
  - İvmeölçer hareket görünce sonuç 2 s geçersiz sayılır. Cilt teması da kontrol edilir.

Test: [ppg_vitals_test.cpp](../../../../tests/media/ppg_vitals_test.cpp), 34 senaryo. Sentetik ama gerçekçi PPG kullanıldı: dikrotik dalga, nabız değişkenliği, solunum, gürültü.
- 40–180 bpm aralığında en kötü nabız hatası **1,97 bpm**.
- SpO₂ %85–99 aralığında en kötü hata **%1,44**.
- Düşük perfüzyon, temassızlık ve hareket durumları da geçti.

**SpO₂ eğrisi (110 − 25R) kalibre edilmemiş bir varsayılandır.** Referans oksimetreyle kalibrasyon yapılmadan SpO₂ gösterilmemeli; tıbbi cihaz iddiası yok.

## 4. CAD (v61)

Model: [drive61.scad](../../../../mechanical/v61-isolated-drive/drive61.scad). Kontrol: [check_isolated_drive_v61.py](../../../../scripts/firmware/check_isolated_drive_v61.py) → [cad-check.json](cad-check.json). **25/25 sorgu beklendiği gibi.**

- **Tambur gövdesi:** Tambur 10,3 mm'ye kısaldı (pencere 8,5 mm; X yönündeki görüş alanı ~4,1 mm istiyor). Böylece helisel kam, eSIM modülü (X ≤ 23,4) ile tambur kutusu arasına sığdı.
- **Kam:** Pim kanalda ±45° boyunca hiç çarpmıyor ve her açıda kavrıyor. Tambur uçları çerçevedeki burçlarda.
- **İzolasyon:** 4 adet Ø2,2 × 0,65 mm silikon jel takoz (~50 kPa). Çerçeve + motor + tambur toplam 3,07 g.
  - Doğal frekans **98 Hz**. Modelin geçtiği bant 55–150 Hz.
  - Statik çökme 0,026 mm.
  - Yüzen modül her yönde 0,08 mm kaydırılınca bile hiçbir sabit parçaya değmiyor. Bunu sağlamak için mil delikleri 0,2 mm'ye büyütüldü; V-ring yüzeye oturuyor.
- **Tambur kutusu (sızdırmazlık):** v59'da tamburun altı gövde içine açıktı. Şimdi tavandan karta inen sabit duvarlar var. Hareketli IP67 contaları yalnız iki mil V-ring'i.
  - Kutunun altındaki kart bölgesi parçasız ve kaplamalı olmalı.
- **Boşalan yer:** Servo kaldırıldı ve çelik tavan yaması gereksizleşti. Kullanıcı motoru boşalan yerde (X 34–43,8, Y 20,6–27,7). Tambur açısı için TMAG5273, kamın altında.

**Yazılım:** Yeni yazılımın tamamı Cortex-M33 için `-Werror -Wdouble-promotion` ile derlendi: 4,2 kB kod, 2,2 kB RAM, çift hassasiyetli işlem yok.

## 5. Tek bileklik üretim fiyatı

Hesap: [v61_single_unit_cost.py](../../../../scripts/hardware/v61_single_unit_cost.py) → [single-unit-cost.json](single-unit-cost.json). Kur: 49,94 TL/$.

Bu, **bir adet** prototip bilekliğin Türkiye'de yapılma maliyetidir:
- Parçalar tek adet fiyatıyla alınıyor.
- PCB, FPC ve dizgide en küçük sipariş (5 kart) tamamen bu bir bilekliğe yazılıyor.
- Kasa, tambur ve silikon parçalar tek seferlik baskı/CNC/döküm.
- Teknisyen işçiliği, kargo ve gümrük dahil.

| Grup | $ |
|---|---|
| Entegreler (nRF9151 23,06 · MAX30101 11,70 · STM32U575 ~9,5 · TMC2300 3,42 · diğerleri) | 85,1 |
| Pasifler (en küçük paketler) | 19,0 |
| Kamera modülü numunesi | 45,0 |
| Motorlar, batarya, hoparlör, anten, eSIM, tuşlar | 48,2 |
| PCB + 3 FPC (en küçük siparişler) | 165,0 |
| Prototip dizgi (SMT, X-ray) | 180,0 |
| Mekanik: kasa/tambur, alüminyum çerçeve, silikonlar, yapıştırıcı, şarj yuvası | 188,0 |
| Teknisyen 8 saat (montaj, kalibrasyon, sızıntı testi) | 76,0 |
| Kargo | 90,0 |
| Gümrük + müşavir (ithal kalemlerin %5'i) | 27,1 |
| **Toplam (KDV hariç)** | **923 $ ≈ 46.100 TL** |
| KDV %20 dahil | ≈ 55.300 TL |

- **Belirsizlik:** ≈ 36.900 – 62.300 TL (KDV hariç). Kalemlerin yalnız %4'ü fiyat teklifine dayanıyor, gerisi tahmin.
- **Dahil değil:** tasarım/mühendislik zamanı, CE/RED/SAR belgelendirmesi, kalıplar, bozulan deneme parçaları, hat ve bulut hizmetleri.
- **Neden bu kadar pahalı:** Tek adette fiyatın çoğu en küçük sipariş ve kurulum bedeli (PCB, dizgi, numune). Seri üretimde yeni özellikler parça maliyetini yalnız 82,1 → **83,3 $** yapıyor:
  - adım motoru +0,7 $,
  - TMC2300 +1,15 $,
  - jel takoz / V-ring +0,3 $,
  - bir motor eksik −1 $.

## Açık işler

- Fiziksel prototip ve ölçümler:
  - bilekte titreşim hissi,
  - conta sürtünmesi ≤0,08 mN·m,
  - jel takoz sertliği,
  - ERM tonlarının kör kullanıcılarla ayırt edilebilirliği,
  - PPG ve SpO₂'nin referans cihazla karşılaştırılması.
- Mikro adım motoru için satıcı çizimi ve teklif (Ø6 mm, M2 × 0,4, 20 adım/tur, ~9 mm vida).
- KiCad: TMC2300 ve tek ERM sürücüsü. Tambur kutusunun altında parça yasağı. Kamera FPC'sinin sağ milden çıkışı.
- Tambur kutusuna giren suyun boşalması ve kart kaplaması.
