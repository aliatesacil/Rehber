# v70 — Yazılım geliştirme için PoC kasası

Tarih: 6 Kasım 2026. Önceki: [v69](../v69-poc-gercekci/README.md) (değiştirilmedi). CAD: [poc70.scad](poc70.scad). Kontrol: [check_poc70.py](../../scripts/mechanical/check_poc70.py) → [check.json](check.json).

![v70](preview/rehber-v70-poc-dev.png)

v69'un parçaları ve kamera tamburu aynen duruyor. Kasa, masada yazılım geliştirirken her gün açılıp kapanacak, kart programlanıp ölçülecek şekilde yeniden düzenlendi.

## Geliştirme için ne değişti

| İhtiyaç | v69 | v70 |
|---|---|---|
| Kartın BOOT/RESET tuşları, LED'leri, pinleri | Kart en altta, üstü pille kapalı | **Kart en üst katta, bileşen yüzü yukarı.** Geliştirme kapağında kartın üstü 2,5 mm kenar payı dışında tamamen açık: tuşlara basılır, LED'ler görülür, ölçü aleti ucu pinlere değer |
| Gösterim | Tek kapak | **İki kapak, aynı taban:** pencereli geliştirme kapağı ve penceresiz kapalı kapak |
| Sık açıp kapama | Plastiğe vidalanan 3 × M2 | **4 × M2 pirinç ısıl dişli** (M2 × 3, dış Ø3,5; delik Ø3,2 × 4,2 mm) ve havşa başlı M2 × 6 vida |
| Pilsiz çalışma, pili ayırma | Pil hep bağlı | Sağ duvarda **pil anahtarı** (SK12D07 sürgülü): kapalıyken kart yalnız USB'den çalışır |
| USB-C | Yan duvarda | Aynı yerde; kart yukarı çıktığı için delik kapak kenarına kadar uzanıyor. Fiş başlığı kapağın kılavuz dudağına takılıyordu, dudak kartın üstünde kesildi |
| Pil ve yükseltece erişim | Kartın altında | Kart iki ray üzerinde duruyor. Kart kaldırılınca alttaki pil/yükselteç bölmesi açılıyor |
| Hoparlör | Kapağın altında (20 mm) | Arka duvarda, 15 mm, duvar ızgarasından çalıyor; kapağın üstü karta kaldı |

## Yerleşim

- **Dış ölçü:** 66 × 48 × 28 mm (v69'dan 2 mm yüksek). Tambur kapaktan 0,5 mm taşıyor.
- **Plastik:** ≈36 g PETG (taban 26 g, geliştirme kapağı 4 g, kapalı kapak 6 g).

| Kat | Parça |
|---|---|
| Üst | ESP32-S3 N16R8 CAM kartı (raylar üstünde); sol üstte BN-180 GPS (anten yukarı, kapalı bölümün altında) |
| Orta | MAX98357A yükselteç; solda ADXL345 |
| Alt | 602030 pil; solda TP4056 + 3,3 V regülatör |
| Ön şerit | Servo + kamera tamburu + iki tuş; tabanda nabız sensörü ve titreşim motoru |
| Arka duvar | 15 mm hoparlör |
| Sağ duvar | USB-C ve pil anahtarı |

**Kamera kablosu:** Tamburun altından iniyor, ön rayın önünden yükseliyor ve kartın ön kenarından soketine giriyor. 75 mm'lik kablo yetiyor; tamburun ±45° dönüşünü alttaki kıvrım karşılıyor.

## Kontroller ([check.json](check.json)): **14/14 temiz**

1. Modüller birbirine değmiyor.
2. Modüller kasaya değmiyor (iki kapakla da).
3. Tambur ±45° dönerken modüllere, kasaya ve kablosuna değmiyor.
4. Kamera tamburun içine sığıyor.
5. Kameranın görüşü ±45°'de açık.
6. Tuşlar kapaktan geçiyor.
7. USB-C fişi ve plastik başlığı karta ulaşıyor.
8. Nabız penceresi açık.
9. Servo kolu serbest.
10. Kamera kablosunun yolu açık.
11. Kamera ±45°'de hiçbir şeye değmiyor.
12. Geliştirme kapağı kartın üstünü açık bırakıyor.
13. Pil anahtarının kolu duvardan erişilebilir.
14. Hoparlörün önündeki ızgara delikleri açık.

**Hata ayıklarken bulunanlar:**
- Kapağın kılavuz dudağı yukarı alınan kartın kenarına iniyordu.
- USB-C fişinin başlığı bu dudağa takılıyordu.
- Isıl dişli için kalınlaşan vida direkleri karta ve tuş kartına değiyordu.
- Pencerenin yuvarlak köşeleri kartın köşelerini örtüyordu.

Hepsi düzeltildi.

## Baskı ve montaj

| Parça | STL | Not |
|---|---|---|
| Taban | [poc70-base.stl](stl/poc70-base.stl) | tabanı tablada, destek gerekmez |
| Geliştirme kapağı | [poc70-lid-dev.stl](stl/poc70-lid-dev.stl) | üst yüz tablada |
| Kapalı kapak | [poc70-lid-closed.stl](stl/poc70-lid-closed.stl) | üst yüz tablada; gösterim için |
| Tambur | [poc70-drum.stl](stl/poc70-drum.stl) | ekseni dikey |
| Tuş başlıkları | [poc70-caps.stl](stl/poc70-caps.stl) | |

1. **Isıl dişliler:** Havya ≈220 °C (PETG), dört direğe dik bastır.
2. **Kablolar:** Modülleri karta JST-SH ya da dupont uçlarla bağla, lehimleme. Böylece bir modül tek başına çıkarılıp değiştirilebilir.
3. **Pil anahtarı:** TP4056'nın çıkışı (OUT+) ile regülatör girişi arasına bağla. Kapalıyken pil yine şarj olur ama karta gitmez.
4. **USB takılıyken pil anahtarını kapat.** Kartın kendi USB regülatörü ile pil tarafındaki regülatör aynı anda çalışmasın. İstenirse regülatör çıkışına bir Schottky diyot eklenir.

## Hâlâ ölçülmesi gerekenler

Bunlar **(est)** olarak işaretli; kart gelince ölç ve `python3 scripts/mechanical/check_poc70.py` ile yeniden kontrol et:
- **ESP32-S3 CAM kartı:** kalınlığı (6 mm kabul edildi), USB-C'nin yüksekliği, alt yüzde raylara denk gelen parça var mı.
- **BOOT/RESET tuşlarının yeri:** Geliştirme kapağında zaten açıkta. Kapalı kapakta bu tuşlara iğne deliği gerekirse yeri kart gelince eklenecek.
- **Servo mili, kamera başlığı, 15 mm hoparlör, SK12D07 anahtarı.**
