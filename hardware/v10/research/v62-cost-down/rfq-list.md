# v62 — Fiyat doğrulama listesi (teklif / sepet)

Amaç: [single-unit.json](single-unit.json) içindeki tahminleri gerçek fiyatlarla değiştirmek ve tek bilekliğin bütün özellikleriyle KDV dahil 10.000 TL'nin altında olup olmadığını kesinleştirmek. Bu liste yalnız bir hazırlıktır; teklif istenmedi, sipariş verilmedi.

## 1. Sepette fiyatı görülebilen kalemler

Siparişi tamamlamadan, sepette KDV ve kargo dahil toplam okunur.

| Kalem | Adet | Nereden | Modeldeki fiyat |
|---|---|---|---|
| nRF9151-LACA-R7 | 1 | DigiKey / Mouser / Farnell TR | 20,65 $ (teklif) |
| MAX30101EFD+T | 1 | LCSC (C2859066, stok yoksa DigiKey) | 11,70 $ |
| ESP32-S3FH4R2 + 40 MHz kristal + çip anten | 1 | LCSC | 4,60 $ (çip 3,99 $ teklif) |
| TMC2300-LA | 1 | LCSC / DigiKey | 3,42 $ |
| TMAG5273, MAX98357A, LIS2DW12 | 1'er | LCSC | 6,70 $ |
| BQ25628, TPS63802, TPS62840 + LDO, yük anahtarı, denetleyiciler | proje BOM'u | LCSC | 9,30 $ |
| Pasifler (~35 değer, en küçük kesim) | proje BOM'u | LCSC | 10,00 $ |
| ST4SIM-200M eSIM | 1 | DigiKey / Mouser | 3,00 $ |
| LTE esnek anten + GNSS çip anten + u.FL | 1 takım | LCSC / pazar yeri | 4,30 $ |
| 6 mm vidalı mikro adım motoru (M2 × 0,4, 20 adım/tur) | 1 | AliExpress | 2,50 $ |
| 3 V coin ERM (3 V'ta ≥11.000 devir/dk) | 1 | AliExpress | 0,60 $ |
| LS401 mikro hoparlör, 2 × EVPBB1AAE000 tuş, ePTFE vent | 1 takım | LCSC / pazar yeri | 4,70 $ |
| LiPo 270 mAh (≤19 × 28 × 7,1 mm), PCM/NTC'li | 1 | pazar yeri | 6,00 $ |

## 2. Teklif istenecek kalemler

| Kalem | Kimden | Ne sorulacak | Modeldeki fiyat |
|---|---|---|---|
| **Kamera modülü:** OV3660 + iadiy M5 FL2.9 mercek, 6 × 6 mm tutucu, 24 pinli FPC kuyruğu | Shenzhen kamera modülü üreticileri (AliExpress/Alibaba "custom camera module") | 1 ve 5 adet numune fiyatı, NRE var mı, teslim süresi | **30 $ (en belirsiz kalem)** |
| Ana kart 4 katman (43 × 37 mm) + 3 küçük kart (tek panel) | JLCPCB anlık fiyat | 5 adet, 0,6 mm ve 0,8 mm kalınlık | 9 $ |
| Şablonlar (ana kart + panel) | JLCPCB | çerçevesiz | 5 $ |
| Kargo + gümrük (JLC/LCSC tek koli) | JLCPCB sepeti, DHL | Türkiye'ye vergi, harç ve gümrük ücreti | 25 $ + %5 |

## 3. Yurt içi kalemler

| Kalem | Nereden | Modeldeki fiyat |
|---|---|---|
| Reçine, PC levha, 0,5 mm 5052 alüminyum | yerel tedarikçi | 8 $ |
| Platin silikon kiti, yapıştırıcı, konformal kaplama, pogo pin | yerel tedarikçi | 12 $ |
| Lehim pastası, flux | yerel tedarikçi | 5 $ |

## Fiyatlar nasıl modele işlenir

Her gerçek fiyat [v62_single_unit.py](../../../../scripts/hardware/v62_single_unit.py) içindeki ilgili satıra yazılır; satırın kaynak notu `est` yerine `quote: <site, tarih>` olur. Sonra `python3 scripts/hardware/v62_single_unit.py` çalıştırılır.

**Sonuç hesabı:**
- Tek bileklik bugün 204,37 $ (KDV hariç).
- KDV dahil 10.000 TL için en çok 166,87 $ olmalı; aradaki fark 37,50 $.
- Fark kamera numunesinin bütün tahmini fiyatından (30 $) büyük. Kamera bedava olsa bile yetmiyor; başka kalemlerin de gerçek tekliflerde düşmesi gerekir.

Bu yüzden tek bileklik bütün özellikleriyle KDV dahil 10.000 TL'nin altına ancak tekliflerin birçok kalemde tahminlerden belirgin biçimde düşük gelmesiyle inebilir. Bunu beklemek gerçekçi değil.
