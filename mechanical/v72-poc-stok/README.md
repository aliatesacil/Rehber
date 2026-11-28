# v72 — Stoktaki parçalarla PoC kasası

Tarih: 6 Kasım 2026. Önceki: [v71](../v71-poc-3000/README.md) (değiştirilmedi). CAD: [poc72.scad](poc72.scad). Kontrol: [check_poc72.py](../../scripts/mechanical/check_poc72.py) → [check.json](check.json). Bütçe: [v72-poc-stok](../../hardware/v10/research/v72-poc-stok/README.md).

![v72](preview/rehber-v72-poc-stok.png)

Ana kart, Türkiye'de 75 mm kamerasıyla birlikte stokta olan tek kart: **ESP32-CAM + ESP32-CAM-MB**. Servo, tambur, tuşlar, servo kubbesi, geliştirme ve kapalı kapaklar v71'deki gibi kaldı.

## Neden 70 × 63 × 28 mm (v71: 70 × 48 × 28)

ESP32-CAM'in kamera soketi kartın **kısa kenarında**.
- **Kart v71'deki gibi enine yatarsa:** kamera kablosunun tamburdan sokete yolu ≈73 mm. Tamburun ±45° dönüşü için de yuvarlanma payı gerekiyor; bu da 75 mm'yi aşıyor.
- **Bu yüzden kart boyuna çevrildi:** soketli kenarı tambura bakıyor. Kablo yolu 49,4 mm, yuvarlanma payı 10,2 mm, artan **15,4 mm**. Bunu kontrol betiği hesaplıyor.
- **Bedeli:** kasa bileğin boyuna 15 mm uzadı. Bilek boyunca ölçü (70 mm) değişmedi.
- **Kazanç:** açılan yerde GPS modülü ve 25 mm anteni sığıyor.

## Yerleşim

| Yer | Parça |
|---|---|
| Ön şerit (v71) | SG90 + servo kubbesi, tambur, iki tuş. Tabanda nabız sensörü ve coin titreşim motoru. Sağ duvarda pil anahtarı (öne alındı) |
| Sağ arka | ESP32-CAM, altında takılı ESP32-CAM-MB (16 mm, tahmin). Kartın altında pil. USB-C arka duvarda |
| Sol bölme, alttan üste | TP4056 → ADS1115. Yanında MPU6050 → PAM8403. Arkada pertinaks (LR9102, MOSFET, diyot, tuş dirençleri, RC ses süzgeci) |
| Sol bölme üstü | GPS modülü, üstünde seramik anten. Antenin üstünde yalnız kapalı kapak var |
| Arka duvar | 14 × 20 mm hoparlör, 15 delikli ızgara |

**Kamera kablosu:**
1. Tamburun altından 9 mm yüksekliğe iner; tambur dönerken kablo bu aralıkta yuvarlanır.
2. Geriye, tamburla kart arasındaki boşluğa gider.
3. Orada yükselirken iki 45° kıvrımla yana kayar ve kartın ön kenarındaki sokete girer.

## Kontroller ([check.json](check.json)): **16/16 temiz**, kamera kablosu yetiyor (15,4 mm artıyor)

v71'in kontrollerinden farklı olanlar:
- **7:** USB-C fişinin arka duvardan programlayıcıya yolu.
- **15:** GPS anteninin üstünde kapaktan başka bir şey yok.
- **Ayrıca:** Kamera kablosunun uzunluğu OpenSCAD'in hesapladığı yoldan okunuyor; en az 5 mm artmazsa kontrol başarısız sayılıyor.

**Hata ayıklarken bulunan:** Pil anahtarı sağ ön köşenin iç yuvarlağına 0,79 mm³ değiyordu; 1,9 mm geriye alındı.

**Ters kontrol:** Kasıtlı hatalar denendi:

| Kasıtlı hata | Yakalanan çakışma |
|---|---|
| GPS anteni kartın altına itildi | 2.800 mm³ |
| Kamera kablosu tabana indirildi | 48 mm³ |
| Anahtar köşeye geri kondu | 0,79 mm³ |

USB yolunu bozmaya çalışmak sonuç vermedi: delik fişle birlikte hareket ediyor, bu yüzden 7. kontrol yalnız deliğin fişe yetecek kadar büyük olduğunu doğruluyor.

## Basılacaklar

[stl/](stl/) klasöründeki parçalar (PETG, tümü kapalı yüzey):

| Parça | Ağırlık |
|---|---|
| Taban | 28,8 g |
| Geliştirme kapağı | 6,4 g |
| Kapalı kapak | 8,3 g |
| Tambur | 0,9 g |
| Tuş başlıkları | 0,5 g |

## Ölçülmesi gerekenler

Parça gelince ölçülecekler:
- ESP32-CAM + MB yığınının yüksekliği (16 mm varsayıldı).
- Kamera soketinin yeri ve MB'nin USB-C'sinin yüksekliği.
- GPS modülü ve anteninin ölçüleri.
- SG90 mili (v71'deki gibi).

Ölçülen değerler `poc72.scad` başına yazılıp `check_poc72.py` yeniden çalıştırılır.
