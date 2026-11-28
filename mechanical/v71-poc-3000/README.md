# v71 — 3.000 TL'lik PoC için kasa

Tarih: 6 Kasım 2026. Önceki: [v70](../v70-poc-gelistirme/README.md) (değiştirilmedi). CAD: [poc71.scad](poc71.scad). Kontrol: [check_poc71.py](../../scripts/mechanical/check_poc71.py) → [check.json](check.json). Bütçe: [v71-poc-3000](../../hardware/v10/research/v71-poc-3000/README.md).

![v71](preview/rehber-v71-poc-3000.png)

v70'in geliştirme düzeni aynen duruyor: kart üst katta, pencereli ve kapalı kapak, 4 × M2 ısıl dişli, pil anahtarı. Değişenler, 3.000 TL için seçilen yerli parçaların kasaya sığması için.

## Ne değişti

| | v70 | v71 |
|---|---|---|
| Servo | AFRC D1602 | **SG90**. Kulakları kesilir; gövdeyi tabandaki yuva ve kapaktaki kubbe tutar |
| Dış ölçü | 66 × 48 × 28 mm | **70 × 48 × 28 mm**, kapakta servonun üstünde **1,7 mm** kubbe. SG90'ın mili gövde ucundan ≈6 mm içeride, gövde mil ekseninin 6 mm üstüne çıkıyor; kubbesiz sığmıyor |
| Tambur | 18 mm uzun | **16 mm**. İç genişlik 14 mm, 13 mm'lik kamera kablosu için yeterli. Alt kablo yarığı 11 → 13,6 mm, kablo genişliğine göre düzeltildi |
| Servo kolu | Ø7,6 | SG90 kolu Ø12'ye kesilir, tamburun ucuna vidalanır; göbeği SG90 miline oturur |
| Pil | 602030, 32,5 × 20,5 | **400 mAh, 35 × 25 × 5**. Arka ray, arka duvarda bir rafa dönüştü; pil altından kayıyor |
| Yükselteç | MAX98357A | **PAM8403**, 18,5 × 21,1 |
| Ek | — | **MT3608** 5 V yükseltici, yükseltecin üstünde, kartın altında |
| İvmeölçer | ADXL345 | **MPU6050** (GY-521) |
| GPS | BN-180 18 × 18 | **NEO-6M mini** 17 × 23 (ölçü tahmin) |
| Titreşim motoru | Ø10 coin | **6,7 × 14,5 silindir**, tabanda iki yatakta; dönen ağırlığın ucu boşta |
| Vida direkleri | (2,8; 18) ve (42; 16,2) | (2,8; 19,8) ve (54,5; 16,2): biri servo yuvasından, diğeri tamburdan uzaklaştı |

## Kontroller ([check.json](check.json)): **16/16 temiz**

v70'in 14 kontrolüne iki yenisi eklendi:

15. Titreşim motorunun ağırlığı serbest dönüyor.
16. Pil, kasaya, raya ve rafa değmiyor.

**Kontrol betiğinde düzeltilen hata:** OpenSCAD çalışamazsa (bu oturumda `libspnav` kütüphanesi yolda değildi) betik çıktı dosyası olmamasını "çakışma yok" sayıyordu. Artık yalnız OpenSCAD'in "boş sonuç" raporu temiz sayılıyor; başka her şey hata veriyor. Betik kendi kütüphane yolunu da ayarlıyor. Aynı düzeltme v68, v69 ve v70 betiklerine de uygulandı. v70 (14/14) ve v69 (12/12) yeniden çalıştırıldı, ikisi de yine temiz çıktı.

**Ters kontrol:** Probe'ların çakışmayı gerçekten yakaladığını görmek için kasıtlı hatalar denendi. Hepsi yakalandı:

| Kasıtlı hata | Hangi probe | Yakalanan çakışma |
|---|---|---|
| Servo kubbeden yüksek | 2 | 391 mm³ |
| Motor duvara uzatıldı | 15 | 34 mm³ |
| Raf tabana indirildi | 16 | 200 mm³ |
| Yükseltici yükseltecin üstüne indirildi | 1 | 744 mm³ |

**Hata ayıklarken bulunan:** İlk denemede servo kolu SG90'ın miline "çarpıyordu". Gerçekte mil kolun göbeğine giriyor; kola 4,9 mm'lik göbek deliği verildi.

## Basılacaklar

[stl/](stl/) klasöründeki parçalar (PETG, tümü kapalı yüzey):

| Parça | Ağırlık |
|---|---|
| Taban | 27,6 g |
| Geliştirme kapağı | 4,2 g |
| Kapalı kapak | 6,0 g |
| Tambur | 0,9 g |
| Tuş başlıkları | 0,5 g |

Kapak ters çevrilip kubbe tabla üstünde basılır.

## Ölçülmesi gerekenler

Parça gelince ölçülecekler:
- SG90 milinin gövde ucuna uzaklığı (6,1 mm varsayıldı).
- Kartın kalınlığı.
- NEO-6M mini'nin boyu.
- Hoparlörün çapı.

Ölçülen değerler `poc71.scad` başındaki değişkenlere yazılıp `check_poc71.py` yeniden çalıştırılır.
