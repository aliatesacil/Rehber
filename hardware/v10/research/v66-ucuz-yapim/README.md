# v66 — En ucuz tek bileklik (özellik kaybı yok)

Tarih: 5 Kasım 2026. Hesap: [v66_cheap_build.py](../../../../scripts/hardware/v66_cheap_build.py) → [cheap-build.json](cheap-build.json). Çıkış noktası: v62 tam sürüm ([single-unit.json](../v62-cost-down/single-unit.json)). Fiyat kaynakları: [v65 tedarik listesi](../v65-tedarik-turkiye/README.md). Kur 49,94 TL/$.

**Bu bir tahmin modelidir.** Satın alma ve fiziksel test yapılmadı. KiCad ve CAD henüz bu değişikliklere göre güncellenmedi (aşağıda "Yapılacaklar").

## Sonuç

| | KDV hariç | KDV dahil |
|---|---|---|
| v62 tam sürüm (LTE-M + GNSS) | 10.206 TL | 12.247 TL |
| **v66 tam sürüm** | **7.774 TL** | **9.329 TL** |
| v66, atölyede sarf malzemesi yoksa (+17 $) | 8.623 TL | 10.348 TL |

**Tasarruf: 2.918 TL** (KDV dahil). Bu, tek bilekliğin bütün özellikleriyle 10.000 TL'nin altına indiği ilk hesap. Koşulu: lehim pastası, flux ve silikon/yapıştırıcı/pogo pin okul ya da Deneyap atölyesinden geliyor.

## Değişiklikler

| Kalem | Eski | Yeni | Fark | Bedeli |
|---|---|---|---|---|
| Kamera | Özel OV3660 + M5 mercek, 6×6 mm numune (30 $, tahmin) | Hazır OV3660 24 pinli FPC modülü (Electropeak'te 4,95 $; +3 $ pay) | **−22,00 $** | Modül 6×6 mm değil, kendi mercek tutucusu var. Tamburdaki kamera yuvası yeniden kontrol edilmeli |
| Sarf paketleri (silikon, yapıştırıcı, kaplama, pogo pin) | 12 $ | atölyeden | −12,00 $ | Atölyede yoksa geri eklenir |
| Lehim pastası, flux | 5 $ | atölyeden | −5,00 $ | Aynı |
| Pasifler | ~35 değer, 10 $ | ~20 değer, 6 $ | −4,00 $ | Birleştirmeler veri sayfasıyla kontrol edilmeli |
| MAX98357A | 2,60 $ (tahmin) | LCSC C2682619: 0,50 $ | −2,10 $ | — |
| LS401 hoparlör | 3,00 $ (tahmin; gerçek fiyatı 5,41–6,34 $) | Jenerik IP67, 12×8 mm, 8 Ω (CS12-00P43-02-1X sınıfı), ≈1,50 $ | −1,50 $ (gerçek fiyata göre ≈−4,5 $) | Ses seviyesi ve IP67 belgesi kontrol edilmeli; LS1 ayakizi değişir |
| LIS2DW12 | 1,60 $ (tahmin) | LCSC C189624: 0,36 $ | −1,24 $ | LCSC'de stok yok; JLC tedarik hizmeti veya DigiKey |
| TMAG5273 | 1,50 $ (tahmin) | LCSC C3716049: 0,64 $ | −0,86 $ | — |
| **Toplam** | | | **−48,70 $** | |

**Bilerek değiştirilmeyenler:**
- **nRF9151 + eSIM:** LTE-M ve GNSS özelliği.
- **TMC2300:** kameranın hareketi bilekte hissedilmemeli.
- **İsimli üreticiden PCM + NTC'li LiPo:** giyilebilir cihaz güvenliği.
- **MAX30101:** v63'te MAX30102 hem daha pahalı hem daha düşük puanlıydı.

**Sipariş:** LCSC'de stoğu olmayanlar (TMC2300, LIS2DW12), ayrıca nRF9151 ve hoparlör, JLC'nin dış tedarik hizmetiyle aynı JLC kolisine eklenir. Böylece v62'deki gibi bir JLC kolisi ve bir pazar yeri kolisi kalır; gümrük modeli değişmedi (en az 17 $).

## Mekanik ([mechanical/v66-ucuz-yapim](../../../../mechanical/v66-ucuz-yapim/README.md))

- **Jenerik ERM:** Ø10 ve Ø8 coin motorlar kasa duvarı ile nRF9151 arasındaki 7,5 mm boşluğa sığmıyor. **Ø7 × 2,0 mm** (LCSC LCM0720A3134F, ≈0,59 $) sığıyor. Fiyat değişmiyor; ölçü şartı eklendi.
- Kamera modülü ve hoparlör henüz modellenmedi.

## Yapılacaklar (bu değişikliklerin tasarıma işlenmesi)

1. **Kamera:**
   - Seçilen hazır modülün ölçüsü (kart, mercek tutucusu, FPC uzunluğu) alınmalı. Tambur yuvası ve kamera penceresi CAD'de buna göre kontrol edilmeli.
   - J4 (Molex 503480-2400) pin sırası, standart 24 pinli OV3660/ESP32-CAM pin dizilimine göre tanımlanmalı.
2. **Hoparlör:** Kesin parça seçilip veri sayfası alınmalı. LS1 ayakizi ve hoparlör kanalı buna göre güncellenmeli.
3. **Pasif değerleri birleştirme adayları** (v64 ağ listesi; her biri veri sayfasıyla kontrol edilecek):
   - 22 µF / 10 µF / 4,7 µF 0603 → mümkünse tek değer
   - 1 M ve 100 k → tek değer, eğer işlevi yalnız çekme direnciyse
   - 0 Ω köprü → eşleme ağında gerekmiyorsa kaldır
   - Güç ve sağlık kartlarının değerleri ana kartla ortaklaştırılmalı
4. **Fiyat doğrulama:** Kamera modülü ve hoparlör için sepette fiyat bakılmalı; atölyede sarf malzemesi olup olmadığı sorulmalı.
