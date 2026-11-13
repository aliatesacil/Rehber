# Tedarikçi talepleri — taslak (gönderilmedi)

Bu taslaklar, v57 kararlarında tahmin olarak kalan kanıtları toplamak içindir. Göndermeden önce alıcı adreslerini ve miktarları kontrol edin.

## 1. Gore — VE80510 IP67 teyidi

Konu: VE80510 adhesive vent — IP67 confirmation for a wrist-worn device

Hello,

We plan to use two GORE® Protective Vents VE80510 (ID 5.5 mm / OD 10.2 mm, inside mount on polycarbonate) in a sealed wrist-worn device. Footnote 2 of the Adhesive Series datasheet asks us to contact Gore for IP67 requirements.

- Enclosure: moulded PC, 1.0 mm wall; four 1.0 mm through-holes under each vent's active area
- Requirement: IEC 60529 IPX7 (1 m, 30 min) plus artificial sweat (EN 1811 solution) exposure
- Airflow need: combined ≥ 1.5 l/min at 70 mbar (two vents, typical 784 ml/min each)
- Volume: 1,000 units, then 5,000 per year

Could you confirm whether VE80510 meets IP67 in this mounting, or recommend an alternative part? Please also include the minimum airflow (not typical) and a 1k/5k price.

## 2. Fiyat teklifi isteği (RFQ) — 1k ve 5k adet

| Kalem | Parça numarası | Miktar/cihaz |
|---|---|---|
| Host MCU | STM32U575OIY6QTR | 1 |
| Kamera köprüsü | ESP32-S3-PICO-1-N8R2 | 1 |
| Kamera modülü | OV3660 CCM, 24-pin FPC, Molex 5034802400 mating | 1 |
| Buck-boost / buck | TPS63811YFFR, TPS63802DLAR, TPS62840DLCR | 1 each |
| LiPo | 270 mAh, ≤ 19 × 28 × 7.1 mm with PCM + NTC | 1 |
| Hoparlör | AS01208MS-SC12-WP-R | 1 |
| Titreşim motoru | Precision Microdrives 307-105 | 2 |
| Dokunsal anahtar | Panasonic EVPBB1AAE000 | 2 |
| eSIM | ST4SIM-200M | 1 |
| PCB | 4 katman, 0,6 mm FR-4, ~43 × 37 mm, standart via | 1 |
| Flex | 4 adet küçük FPC (kamera dinamik + 3 statik) | 4 |
| Kalıp | PC gövde/taşıyıcı; LSR körük + düğme derisi; LSR kayış | — |

Her kalem için 1k ve 5k birim fiyatı, teslim süresi ve MOQ istenir.

## 3. Prototip ölçüm sırası

1. 3 prototip toplanır, her biri kayışla tartılır (≤ 45 g hedef).
2. Vent kapalıyken 30 kPa basınç düşüşü sızıntı testi, ardından IPX7.
3. Kapak açılış süresi ve servo akımı: vent açık ve vent bantlı.
4. IEC 60068-2-31 1,5 m × 26 düşme, sonra IPX7 tekrarı.

Sonuçlar `mass-budget.json` (`actual_mass_g`) ve test planı tablosuna işlenir.
