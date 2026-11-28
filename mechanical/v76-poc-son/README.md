# v76 — Son kontrolden geçmiş PoC kasası (basılacak sürüm)

> **14 Kasım 2026:** Basılacak sürüm [v77](../v77-poc-duzeltme/README.md). Gerçek parçalara göre bulunan kasa hataları (nabız sensörü, kamera kablosu, servo kablosu, tuş kartı, anahtar) ve devre hataları orada düzeltildi.

Tarih: 13 Kasım 2026. Önceki: [v75](../v75-poc-gps/README.md) (değiştirilmedi). CAD: [poc76.scad](poc76.scad).
- Kontroller: [check_poc76.py](../../scripts/mechanical/check_poc76.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc76.py](../../scripts/mechanical/print_check_poc76.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v76](preview/1-dev-lid.png)

**İstek:** Basıma ve siparişe gitmeden önce bir hata taraması.

v75'in tasarımı aynı: GPS'li, 70 × 63 × 33 mm, üç katlı sol bölme, geliştirme kapağı. Bu sürümde baskı toleransı ve devre hataları düzeltildi.

## Kasada bulunan ve düzeltilen hatalar

Yeni **tolerans taraması** yapıldı. Her parça yanlara 0,3 mm büyütüldü ve kasaya, raflara, kapağa çarpıp çarpmadığına bakıldı. Gerçek baskıda duvarlar bu kadar içeri taşabilir. Modüllerin raflara oturması ve hoparlörün duvara yapışması bilerek böyle; onlar denetimin dışında tutuldu.

| Sorun (v75) | Düzeltme (v76) |
|---|---|
| Kart yığını sağ duvara 0,2 mm | Kart 0,5 mm sola: 0,7 mm boşluk |
| Servo yuvası kenar başına 0,10–0,15 mm (SG90'lar ölçüce farklı çıkabiliyor) | 0,35 mm |
| Servonun köşesi kasanın yuvarlatılmış iç köşesine değiyordu | Servo 0,6 mm sağa. Servo kolu 3,0 mm; mil tambura değmiyor |
| Tambur mili U yuvasında 0,15 mm (baskıda delikler daralır) | 0,25 mm |
| Pil anahtarının yuvası 0,1 mm | 0,35 mm |
| Tuş kartı vida direğine ve tambur yatağına 0,1 mm | Kart 0,3 mm öne, 0,4 mm sağa, 15,2 mm genişlikte. Arka sağdaki tırnak yerine ikinci bir direk; anahtar yine yukarıdan iniyor |
| Direkler, GPS rafının ayakları ve duvar çıkıntıları modüllere 0,1 mm | Direk ve ayak çapı 2,4 → 2,0 mm, çıkıntılar 1,5 → 1,2 mm |
| TP4056 ve ADS1115 ön sol vida direğine 0,27 mm | 0,2 mm geriye |
| Kapağın iç dudağı duvarlara 0,25 mm | 0,35 mm |

## Devrede bulunan ve düzeltilen hatalar

| Sorun | Sonuç | Düzeltme |
|---|---|---|
| **TP4056 fabrikada 1 A şarja ayarlı** | 400 mAh pil 2,5 kat fazla akımla şarj olur. Bilgisayar USB'si (500 mA) de bunu karşılayamaz | Modüldeki 1,2 kΩ'luk R_PROG direnci sökülüp yerine 4,7 kΩ takılıyor: ≈250 mA. Excel'e direnç ve montaj adımı eklendi |
| **3,3 V regülatörü LR9102 yalnız 400 mA** | WiFi gönderimi, kamera ve GPS birlikte 500 mA'e yaklaşıyor; kart kendini sıfırlayabilir | **TPS7333QDR** (500 mA, SOIC-8, Direnc.net, stokta). Bacakları daha aralıklı, elle lehimlemesi daha kolay. Bağlantısı Bağlantılar sayfasında |
| **Kart demetinde 5 V yoktu** | Pil, kasa kapalıyken USB'den şarj olamazdı | Demete 5 V eklendi. Şarj yolu: MB 5 V → 1N5819 → TP4056. Diyot, TP4056'nın kendi USB'si de takılırsa iki USB beslemesini ayırıyor |
| **Hoparlör bağlantısı yazılmamıştı** | PAM8403'ün çıkışı köprü tipi; hoparlörün bir ucu GND'ye bağlanırsa amfi bozulabilir | "L+ ve L− arasına, GND'ye değil" yazıldı |
| microSD yuvasının pinleri bu devrede kullanılıyor | Kart takılırsa pinler çakışır | "microSD takılmaz" yazıldı |
| Bazı MAX30102 modüllerinde I²C çekme dirençleri 1,8 V'a bağlı | ESP32 hattı düşük okuyabilir | Masa testine SDA ve SCL gerilimi ölçümü eklendi: ≈3,3 V olmalı |

Yazılım açıklaması da güncellendi ([EspCamBoard.h](../../firmware/poc/EspCamBoard.h)). Testler geçiyor: 248 senaryo / 2.394 kontrol ve 32 senaryo.

## Kontroller: 72/72 temiz

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanalları | 18/18 |
| Montaj sırası | 17/17 |
| Sökme | 8/8 |
| Destekler | 13/13 |
| **Baskı toleransı: 0,3 mm büyütülen 16 parça** | 16/16 |
| Kamera kablosu | 75 mm'nin 19,3 mm'si artıyor |
| Baskı: desteksiz basılabilir | 8/8 parça, ≈53 g PETG; tek tabla 198 × 189 mm |

Tolerans taraması kendi işini de doğruladı:
- İlk taramada 7 sıkı yer buldu.
- Düzeltmelerden sonra yeni bir sıkılık (tuş kartı ile tambur yatağı) ve yeni direğin kapattığı bir kablo kanalı çıktı; onlar da düzeltildi.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc76-build-plate.stl`.

| Dosya | Adet |
|---|---|
| `poc76-base.stl` | 1 |
| `poc76-shelf.stl` | 1 |
| `poc76-deck.stl` (düz yüzü tablada, ayakları yukarıda) | 1 |
| `poc76-lid-dev.stl`, `poc76-lid-closed.stl` | 1 + 1 |
| `poc76-hood.stl` | 2 |
| `poc76-drum.stl`, `poc76-caps.stl` | 1 + 1 |

Baskı ayarları: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

**Basmadan önce:**
- Dosyaları dilimleyicide bir kez açıp önizlemeye bakın. Bu makinede dilimleyici yok; denetim geometriye bakıyor.
- Önce yalnız tabanı basıp parçaları yerine koyarak deneyin.

![baskı tablası](preview/build-plate.png)

## Sipariş

Cihaz maliyeti **3.168 TL** (parça + kargo, KDV dahil). Fiyat ve stoklar 13 Kasım'da okundu. **ESP32-CAM setinde "Son 1 Ürün"** yazıyor; ilk o sipariş edilmeli.

## Sınırlar

- **Fiziksel deneme yapılmadı.** Ölçülerin bir kısmı tahmin.
- Parçalar gelince ölçülüp `poc76.scad` başına yazılacaklar:
  - kart yığınının yüksekliği;
  - MB'nin alt yüzündeki lehimlerin yüksekliği;
  - GPS modülü ve anteninin toplam yüksekliği;
  - TP4056 ve ADS1115'in ölçüleri;
  - kamera soketinin yeri ve USB-C'nin yüksekliği;
  - SG90 milinin gövde ucuna uzaklığı.
  
  Sonra iki kontrol yeniden çalıştırılır.
- TPS7333'ün bacak sırası veri sayfasından doğrulanmalı.
