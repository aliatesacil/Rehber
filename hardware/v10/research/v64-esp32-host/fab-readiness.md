# v64 ana kart — üretime hazırlık denetimi ve fiyat

Tarih: 6 Kasım 2026. Kart: [rehber-v64-esp32-host.kicad_pcb](rehber-v64-esp32-host.kicad_pcb). Fiyat hesabı: [v64_fab_cost.py](../../../../scripts/hardware/v64_fab_cost.py) → [fab-cost.json](fab-cost.json).

## Sonuç: kart şu hâliyle üretime gönderilemez

| Kontrol | Sonuç |
|---|---|
| KiCad DRC | **0 hata**, 8 uyarı (6 serigrafi, 2 bağlanmamış iç GND alanı) |
| Bakır izler | **0 iz, 0 via.** 247 bağlantı çizilmemiş. Basılırsa parçaları birbirine bağlı olmayan bir kart çıkar |
| TMC2300 (U6) | **Hiçbir pad'i bağlı değil.** Pin tablosu doğrulanamadı. Ona giden 12 hat yarım (motor çıkışları, şarj pompası, akım algılama, STEP/DIR/UART) |
| Pin eşlemeleri | ESP32-S3 QFN56 (4 pin doğrulandı) ve TPS7A02 X2SON pin sırası "kontrol edilmeli" |
| Kalınlık | Kart 0,6 mm tasarlandı; JLC'nin 4 katman listesi 0,8–2,0 mm. 0,8 mm seçilirse CAD'de 0,2 mm yükseklik kontrolü gerekir |
| Ayak izleri ve JLC sınırları | **Uygun.** En dar pad boşluğu 0,12 mm (sınır 0,09). MAX98357A'nın WLP pad'leri 0,25 mm (sınırda). 0,4 mm aralıklı WLP'nin ortadaki bilyesi ve nRF9151'in iç pad'leri için pad içine via gerekiyor. JLC bunu 6 katmanda ücretsiz, 4 katmanda ücretli yapıyor |
| Üretim dosyaları | Dışa aktarılabiliyor: 4 bakır katman, maske, pasta, serigrafi, kenar Gerber'leri, delik dosyası ve 69 parçalık dizgi konum dosyası. (Delik dosyası boş, çünkü via yok) |

**Üretime göndermeden önce yapılacaklar:**
1. İzlerin çekilmesi. Öncelik: nRF9151'in LTE/GNSS anten hatları (50 Ω), kamera DVP hattı ve 2,4 GHz anten hattı.
2. TMC2300 pin tablosunun Analog Devices veri sayfasından alınıp pad'lerin bağlanması.
3. ESP32-S3 ve TPS7A02 pin tablolarının doğrulanması.
4. Kalınlık ve katman kararı: 6 katman 0,8 mm (ücretsiz via-in-pad) önerilir.
5. Sipariş öncesi JLC'nin kendi DFM kontrolü.

## Fiyat: kart + bütün parçaları + dizgi

**Sipariş:** 5 boş kart, 2'si dizgili. JLC standart dizgisi en az 2 kart diziyor. Kur 49,94 TL/$.

| Kalem | $ |
|---|---|
| Parçalar, 2 kart için (kart başına 43,60 $) + pasifler (6 $) | 93,20 |
| Kart üretimi: 6 katman 0,8 mm, ENIG, via-in-pad, 5 adet + şablon | 37,00 |
| Dizgi: kurulum, ek parça ücretleri, lehim noktaları, X-ray payı | 74,74 |
| Kargo | 25,00 |
| Gümrük (en az ≈17 $) | 17,00 |
| **Sipariş toplamı** | **246,94 $ ≈ 12.332 TL KDV hariç, ≈14.799 TL KDV dahil** |
| **Dizgili kart başına** | **≈6.166 TL KDV hariç, ≈7.399 TL KDV dahil** |

**Kart başına parçalar (43,60 $):**
- nRF9151: 20,65 $
- hoparlör LS401: 5,90 $
- ESP32-S3: 3,99 $
- TMC2300: 3,42 $
- eSIM: 3,00 $
- LIS2DW12: 1,50 $
- Molex FPC konnektörü: 1,20 $
- iki LDO: 1,00 $
- iki u.FL: 0,80 $
- TMAG5273: 0,64 $
- anten: 0,60 $
- MAX98357A: 0,50 $
- kristal, MOSFET, diyot

**Fiyatların dayanağı:** Gerçek teklif olanlar ESP32-S3, nRF9151, TMC2300, TMAG5273, MAX98357A ve hoparlör. Kart üretimi, dizgi ücretleri ve diğerleri tahmin. JLC'nin anlık fiyat aracında kontrol edilmeli.

**Bu fiyata dahil olmayanlar** (tam bileklik için gerekenler):
- güç kartı (şarj, dönüştürücüler, tuşlar) ve sağlık kartı (MAX30101)
- pil, kamera modülü, adım motoru ve tambur mekaniği, titreşim motoru, antenler
- kasa

Bütün bileklik için tek adet hesabı v62/v63'te: KDV dahil ≈12.250 TL.
