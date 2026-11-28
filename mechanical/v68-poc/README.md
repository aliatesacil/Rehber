# v68 — PoC kasası (3B baskı)

Tarih: 5 Kasım 2026. Plan: [v68 kavram kanıtı](../../hardware/v10/research/v68-poc/README.md). CAD: [poc68.scad](poc68.scad). Kontrol: [check_poc68.py](../../scripts/mechanical/check_poc68.py) → [check.json](check.json).

![v68](preview/rehber-v68-poc-case.png)

**Modül ölçülerinin çoğu tahmin.** Satıcı çizimleri elimde değil. Bütün ölçüler `poc68.scad`'in başında tek bir tabloda. Parçalar gelince kumpasla ölçülüp güncellenmeli ve kontrol yeniden çalıştırılmalı (aşağıda).

## Gövde

- **Dış ölçü:** 62 × 46 × 26 mm. Tambur kapaktan 0,5 mm taşıyor. Kordon kulakları iki uçta 5'er mm.
- **Malzeme:** PETG. Duvar 1,8 mm, taban ve kapak 1,6 mm.
- **Kapanış:** İki parça. Kapak üç M2 vidayla (havşa başlı, üstten) tabandaki direklere tutturuluyor; içinde kılavuz dudağı var.
- **Kordon:** 22 mm cırt cırtlı kordon, iki uçtaki yuvalardan gövdenin altından geçiyor.

## İçerik (alttan üste)

| Kat | Parça | Not |
|---|---|---|
| Taban (cilde yakın) | MAX30102 | Sensör tabandaki 8 × 6 mm pencereden cilde bakıyor |
| Taban | Coin ERM Ø10 | Tabana yapışık; titreşim doğrudan cilde geçiyor |
| Taban | LiPo 602030 (400 mAh) | 0,4 mm köpük üstünde |
| Üst | XIAO ESP32S3 Sense | USB-C sol duvardaki delikten erişilebilir: şarj ve yazılım yükleme |
| Üst | ADXL345 | XIAO'nun üstünde |
| Üst | MAX98357A + GPS (ATGM336H + 18 mm seramik anten) | GPS anteni kapağın altında, yukarı bakıyor |
| Kapak altı | 20 mm hoparlör | Kapakta 21 delikli ızgara |
| Ön şerit | Mikro servo + kamera tamburu (Ø13 mm, X ekseninde) | v61'deki gibi ±45°; kamera tambur penceresinden yukarı bakıyor |
| Ön sağ | İki 6 × 6 tuş + delikli kart | Başlıklar Ø7,6 mm, kapaktan 1 mm yüksek; READ'de nokta, STOP'ta iki çizgi |

## Kontroller ([check.json](check.json)): **10/10 temiz**

1. Modüller birbirine değmiyor.
2. Modüller kasaya değmiyor.
3. Tambur −45…+45° dönerken hiçbir şeye değmiyor.
4. Kamera tamburun içine sığıyor.
5. Kameranın görüş alanı (±20°) −45°, 0° ve +45°'de kasaya takılmıyor. Ön duvar tamburun önünde alçaltıldı; kapaktaki yarık arkaya doğru genişletildi.
6. Tuş başlıkları kapaktan serbestçe geçiyor.
7. USB-C fişi XIAO'ya ulaşıyor.
8. Nabız sensörünün tabandaki penceresi açık.
9. Servo kolu serbestçe dönüyor.
10. Kamera ±45°'de hiçbir şeye değmiyor.

**Hata ayıklarken bulunanlar:**
- Hoparlör kapağın dudağına değiyordu.
- Tuş başlıkları birbirine değiyordu.
- Servo kolu (5 mm yarıçap) kapağa değiyordu.
- ±45°'de görüş alanı kapak yarığının arka kenarına takılıyordu.

Hepsi düzeltildi. Kapağın üstündeki dokunsal sırt da kaldırıldı, çünkü kapak üst yüzü tablaya gelecek şekilde basılıyor.

## Baskı

| Parça | STL | Yön | Plastik |
|---|---|---|---|
| Taban | [poc68-base.stl](stl/poc68-base.stl) | taban tablada | ≈20 g |
| Kapak | [poc68-lid.stl](stl/poc68-lid.stl) | üst yüz tablada (dosya zaten ters) | ≈5 g |
| Tambur | [poc68-drum.stl](stl/poc68-drum.stl) | ekseni dikey | ≈1 g |
| Tuş başlıkları | [poc68-caps.stl](stl/poc68-caps.stl) | tablada | <1 g |

0,2 mm katman, 3 çevre, %30 dolgu yeterli. Destek gerekmiyor: USB deliği ve tambur yatağı kısa köprüler. Plastik toplam ≈27 g; elektronikle birlikte bileklik tahminen ≈60 g.

## Parçalar gelince: ölç ve güncelle

`poc68.scad`'in başındaki şu değerler gerçek ölçülerle değiştirilmeli:

1. `XIAO_S`, `USB_ZOFF`: XIAO + Sense yığınının yüksekliği ve USB-C'nin yüksekliği.
2. `SERVO_S`, `SERVO_P`: Servo gövdesi ve milin yeri. Mil ekseni tambur ekseniyle aynı hizada olmalı (Y 9, Z 20).
3. `CAM`: Kamera modülünün kartı ve mercek yüksekliği.
4. `GPS_S`, `AMP_S`, `ACC_S`, `PPG_S`, `BAT_S`: Modül kartları.
5. `ERM_D`, `ERM_H`: Titreşim motoru.

Sonra kontrolleri yeniden çalıştır:
```
python3 scripts/mechanical/check_poc68.py
```
Bir kontrol "BAD" verirse, çakışmanın sınırları (`bounds`) hangi parçanın taşıdığını gösterir.

**Öneri:** Önce yalnız tabanı bas ve modülleri yerine koyup dene (≈2 saat baskı). Ölçüler doğruysa kapağı bas.

## Açık

- Tamburun servo tarafı servo koluna yapıştırılıyor ya da vidalanıyor. Kolun gerçek şekli ölçülünce tamburun bu ucuna oturma yuvası eklenmeli.
- Kamera penceresi açık; PoC için yeterli. İstenirse 0,2 mm şeffaf PET yapıştırılır.
- Su geçirmezlik yok.
