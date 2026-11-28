# v71 — PoC prototipi 3.000 TL sınırında

Tarih: 6 Kasım 2026. Hesap: [v71_poc_budget.py](../../../../scripts/hardware/v71_poc_budget.py) → [budget.json](budget.json). Kasa: [mechanical/v71-poc-3000](../../../../mechanical/v71-poc-3000/README.md).

**Sınır:** PoC prototipinin tamamı, bütün parçalarla ve KDV dahil, en çok 3.000 TL.

| | Toplam (KDV dahil) | Sınıra kalan |
|---|---|---|
| **GPS'li** | **2.524 TL** | 476 TL |
| GPS'siz (konum telefondan) | 2.113 TL | 887 TL |
| GPS'li, en kötü durum (ithal paket 600 TL, küçük parçalar 200 TL) | 2.754 TL | 246 TL |

2.524 TL'nin 1.804 TL'si mağaza sayfasında görülen fiyat, 720 TL'si tahmin. Sipariş verilmedi, fiziksel test yapılmadı.

## Parça listesi

Neredeyse hepsi tek mağazadan, **Direnc.net**'ten. Sipariş 1.924 TL olduğu için kargo ücretsiz (sınır 1.500 TL). GPS çıkarılırsa sipariş 1.513 TL olur ve kargo yine ücretsiz.

| Parça | TL | Kaynak |
|---|---|---|
| ESP32-S3 N16R8 CAM kartı (kutuda OV2640 var) | 786,40 | Direnc.net sayfası |
| SG90 9 g servo | 90,50 | Direnc.net (Robotistan 82,94) |
| MT3608 5 V yükseltici (servo için) | 39,32 | Direnc.net |
| PAM8403 ses yükselteci, 18,5 × 21,1 mm | 16,56 | Direnc.net |
| TP4056 USB-C şarj | 17,01 | Direnc.net |
| LR9102 3,3 V regülatör | 5,00 | Direnc.net |
| MPU6050 ivmeölçer | 103,80 | Direnc.net |
| MAX30102 nabız / SpO₂ | 103,44 | Direnc.net (**6 Kasım'da stokta yok**) |
| 3,7 V 400 mAh LiPo, koruma devreli, 35 × 25 × 5 mm | 202,65 | Direnc.net (Power-Xtra, "Devreli, Kablolu") |
| Titreşim motoru 6,7 × 14,5 mm, 3 V'ta 14.000 dev/dk | 27,83 | Direnc.net |
| NEO-6M mini GPS (isteğe bağlı) | 411,35 | Direnc.net (Robotistan GY-NEO6MV2 246,39, daha büyük) |
| Küçük parçalar: 2 tuş, sürgülü anahtar, MOSFET, Schottky, dirençler, delikli pertinaks, kablo, JST | ≈120 | tahmin |
| 75 mm kablolu OV2640 + 15 mm 8 Ω hoparlör (tek küçük ithal paket) | ≈450 | tahmin (300–600) |
| 4 ısıl dişli + 4 × M2 vida | ≈50 | tahmin |
| 3B baskı PETG kasa + cırt cırtlı kordon | ≈100 | tahmin |

## 3.000 TL için ne değişti (v70'e göre)

| v70 | v71 | Kazanç / bedel |
|---|---|---|
| AFRC D1602 servo (ithal; vergiyle ≈950 TL) | **SG90 + MT3608 5 V** (130 TL) | ≈820 TL ucuz. SG90 daha büyük: kasa 4 mm uzadı, kapakta 1,7 mm'lik servo kubbesi var |
| MAX98357A I²S yükselteç (yurt içinde yok) | **PAM8403** analog yükselteç | Yazılım değişir: ses ESP32-S3'ün PDM / sigma-delta çıkışından RC süzgeçle verilir |
| ADXL345 (246–270 TL) | **MPU6050** (103,80 TL) | ≈150 TL ucuz; sürücü değişir |
| BN-180 GPS (yurt içinde yok) | **NEO-6M mini** | Yurt içinde var |
| 602030 LiPo | **400 mAh 35 × 25 × 5** (koruma devreli) | Yurt içinde var, kapasite daha yüksek |
| Coin titreşim motoru (Robotistan, ayrı kargo) | **6,7 × 14,5 mm silindir motor**, aynı mağazadan | Ayrı kargo yok. 3 V'ta 14.000 dev/dk; ErmTone'un ≥11.000 dev/dk varsayımını karşılıyor, zaman sabiti ölçülmeli |

Hiçbir özellik çıkarılmadı. Kamera tamburu, iki tuş, konuşma, nabız/SpO₂, hareket, titreşim, GPS ve pil hepsi duruyor.

## Riskler

- **MAX30102 Direnc.net'te stokta yok.** Başka yerli satıcıdan alınabilir; fiyat farkı küçük.
- **75 mm kamera ve 15 mm hoparlör yurt içinde bulunamadı.** Bunlar ithal (yurt dışında kamera ≈4–6 £/$); Şubat 2026'dan beri gümrük muafiyeti yok. Kutudan çıkan kameranın kablosu 75 mm ise kamera alınmaz.
- **SG90 4,8 V'luk bir servo.** LiPo'dan doğrudan değil, MT3608 ile 5 V'tan beslenir. Bekleme akımını kesmek için servo PWM'i durunca kesiliyor (ServoDrum zaten öyle).
- Kur ve fiyatlar 6 Kasım 2026 tarihli; sipariş günü yeniden bakılmalı.

## Yazılımda yapılacaklar

- **Ses:** MAX98357A I²S yerine ESP32-S3 I²S **PDM TX** (ya da LEDC PWM) → 2 kademeli RC süzgeç → PAM8403'ün tek kanalı. Kazanç yazılımdan.
- **İvmeölçer:** ADXL345 sürücüsü yerine MPU6050 (I²C 0x68). ERM kalibrasyonu ve hareket algılama aynı arayüzden.
- **Servo:** ServoDrum'un `ServoMap` değerleri SG90 için ölçülmeli (merkez, µs/°, uç değerler).
