# v69 — PoC kasası, gerçek modül ölçüleriyle düzeltildi

Tarih: 5 Kasım 2026. Önceki: [v68](../v68-poc/README.md) (değiştirilmedi). CAD: [poc69.scad](poc69.scad). Kontrol: [check_poc69.py](../../scripts/mechanical/check_poc69.py) → [check.json](check.json).

![v69](preview/rehber-v69-poc-case.png)

## v68'de bulunan hatalar

v68'deki modül ölçüleri satıcıların yayımladığı ölçülerle karşılaştırıldı:

| # | v68'de | Gerçekte (kaynak) | Ne yapıldı |
|---|---|---|---|
| 1 | Kamera XIAO Sense'ten 24 pinli uzatma kablosuyla tambura gidiyor | XIAO Sense kamerası kartlar arası (B2B) bağlantılı. ESP32-CAM forumunda Espressif çalışanları kamera kablosu uzatmayı kullanılamaz bulmuş | **Ana kart değişti:** standart 24 pinli kamera soketi olan ESP32-S3 N16R8 CAM kartı (Direnc.net'te satılıyor) + **75 mm doğal kablolu** OV2640/OV3660 modülü. Arada uzatma yok |
| 2 | XIAO yığını 10 mm | 21 × 17,8 × 15 mm | Kart değiştiği için geçersiz |
| 3 | GPS: ATGM336H + 18 mm anten, tek blok | ATGM336H'nin anteni ayrı; tek parça karşılığı Beitian BN-180, 18 × 18 × 6 mm | BN-180 |
| 4 | Pil 602030, 30 mm | Koruma devresiyle 32–32,5 mm | 32,5 × 20,5 × 6,2 |
| 5 | Nabız modülü 15,5 × 12,7 | 12,7–20 mm arası; en yaygını 14 × 14 | 14 × 14 |
| 6 | Ses yükselteci 19 × 17,8 | Adafruit 3006: 19,4 × 17,8 × 3,0 | düzeltildi |
| 7 | ADXL345 20,5 × 15,5 | GY-291: 20,4 × 15,8 | düzeltildi |
| 8 | Servo "2–4 g, 17 × 8 × 16" | AFRC D1602: 16 × 8,2 × 16,5 mm, 3,7–5 V (tek hücre pille çalışır) | D1602 seçildi |
| 9 | USB-C deliği 10 × 5 mm | Fişin plastik başlığı ≈13 × 6,5 mm; soket duvarın 3 mm gerisinde | Delik 13,8 × 7,2 mm |

Bir de ayna (periskop) çözümü denendi: kamera XIAO'da kalır, görüşü döndüren bir ayna olurdu. Ama kamera 21 mm boyunda dik duran kartın ortasında kaldığı için ayna kapağın 7 mm altına düşüyor. Görüşü ±45° yatırmak için kapakta ±15 mm'lik bir açıklık gerekiyordu; bu yüzden ayna çözümü bırakıldı.

## Yeni yerleşim

- **Dış ölçü:** 66 × 48 × 26 mm (v68: 62 × 46 × 26). Tambur kapaktan 0,5 mm taşıyor.
- **Ağırlık:** ≈28 g PETG; elektronikle birlikte tahminen ≈65 g.

| Kat | Parça |
|---|---|
| Taban, ön | MAX30102 (tabandaki pencereden cilde), ERM (tuşların altında) |
| Taban, arka | ESP32-S3 CAM kartı (2,4 mm ayaklar üstünde); USB-C sağ duvarda |
| Taban, sol | TP4056 şarj/koruma modülü; üstünde 3,3 V regülatör |
| Kartın üstü | 602030 pil |
| Pilin üstü | MAX98357A; arkada BN-180 GPS (anten yukarı) |
| Sol üst | ADXL345; kapağın altında hoparlör |
| Ön şerit | D1602 servo + kamera tamburu (v68 ile aynı) + iki tuş |

**Kamera kablosu:** Tamburun altındaki yarıktan çıkıyor, tamburun altında bir kıvrım yapıyor (±45° dönüşü bu kıvrım karşılıyor), nabız kartının üstünden geçip kartın ön kenarındaki sokete çıkıyor. Yol ≈26 mm; 75 mm'lik kablonun fazlası katlanıyor.

**Şarj:** TP4056, pili kartın USB-C'sinden gelen 5 V ile şarj ediyor. Tek USB-C hem yazılım yükleme hem şarj için.

## Kontroller ([check.json](check.json)): **12/12 temiz**

1. Modüller birbirine değmiyor.
2. Modüller kasaya değmiyor.
3. Tambur ±45° dönerken modüllere, kasaya ve kamera kablosuna değmiyor.
4. Kamera tamburun içine sığıyor.
5. Kameranın görüşü ±45°'de kasaya takılmıyor.
6. Tuşlar kapaktan geçiyor.
7. USB-C fişi karta ulaşıyor.
8. Nabız penceresi açık.
9. Servo kolu serbest.
10. Kamera kablosunun yolu açık.
11. Kamera ±45°'de hiçbir şeye değmiyor.
12. USB-C fişinin plastik başlığı duvar deliğinden ve kordon kulağından geçiyor.

**Hata ayıklarken bulunanlar:**
- Hoparlör kapağın sol iç dudağına değiyordu.
- Kartın köşesi kasa içindeki köşe yuvarlatmasına değiyordu.
- USB-C deliği fiş başlığından küçüktü.

Hepsi düzeltildi.

## Baskı

| Parça | STL | Plastik |
|---|---|---|
| Taban | [poc69-base.stl](stl/poc69-base.stl) | ≈21 g |
| Kapak (üst yüz tablada) | [poc69-lid.stl](stl/poc69-lid.stl) | ≈6 g |
| Tambur (ekseni dikey) | [poc69-drum.stl](stl/poc69-drum.stl) | ≈1 g |
| Tuş başlıkları | [poc69-caps.stl](stl/poc69-caps.stl) | <1 g |

## Hâlâ ölçülmesi gerekenler

Bunlar için yayımlanmış ölçü bulamadım; `poc69.scad`'in başında **(est)** diye işaretli:
- **ESP32-S3 CAM kartının kalınlığı:** Alt ve üst yüzdeki parçalarla birlikte 6 mm kabul edildi.
- **Kamera soketinin yeri:** Kartın ön kenarında kabul edildi. Başka yerdeyse 75 mm kablo yine yeter, ama yol değişir.
- **USB-C'nin yüksekliği.**
- **Servo mili:** Gövde üstünden 4 mm aşağıda kabul edildi.
- **Kamera başlığı:** 8,5 × 8,5 × 5,5 mm kabul edildi.
- **TP4056 modülü, regülatör, hoparlör.**

Ölçüp `python3 scripts/mechanical/check_poc69.py` ile yeniden kontrol et.
