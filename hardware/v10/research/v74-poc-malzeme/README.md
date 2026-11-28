# v74 — PoC malzeme listesi (Excel ve PDF)

Tarih: 26 Kasım 2026 (stok taraması 23 Kasım; ilk taslak: 7 Kasım 2026). Dosyalar: [REHBER-PoC-malzeme-listesi.xlsx](REHBER-PoC-malzeme-listesi.xlsx) · [REHBER-PoC-malzeme-listesi.pdf](REHBER-PoC-malzeme-listesi.pdf) (17 sayfa A4, 59 tıklanabilir bağlantı). Üretici: [v74_poc_bom_xlsx.py](../../../../scripts/hardware/v74_poc_bom_xlsx.py). Kaynak: [v72 bütçesi](../v72-poc-stok/README.md) ve [v82 kasa](../../../../mechanical/v82-poc-dilimlenmis/README.md) (önce v73–v81).

**Satın alma dosyası.** Bir prototip için seçili 69 kalem, mağaza başına tahmini kargo ve ürün bağlantıları [PoC-Alinacaklar.xlsx](PoC-Alinacaklar.xlsx) dosyasındadır.

v82 PoC'yi yapmak için gereken her şey tek dosyada. Tablolardaki bağlantılar 23 Kasım 2026'da canlı doğrulandı (59/59 stokta). Rev8 kasası Özdisan'daki 70 mm A tipi FFC'yi kullanır. Dosyada 25 Kasım fiyatı kayıtlıdır. Seçimlerin gerekçeleri bu belgede ve üretici betikteki veri satırlarında duruyor.

| Sayfa | İçerik |
|---|---|
| Özet | Kategori toplamları, mağaza başına kargo, bütçe sınırı, 23 Kasım doğrulama özeti |
| Elektronik | Cihaza giren modüller, kamera + FFC uzatması (70 mm A tipi), GPS, pil, regülatör ve dönüştürücü kartı, kasa baskısı, kayış (25 satır) |
| Küçük Parçalar | MOSFET/Zener güç ayırma, direnç, kondansatör, transistör, tuş, header, kablo, breadboard (21 satır) |
| Aletler | Havya ve ince uç, stant, multimetre, yan keski, cımbız, tornavida, silikon tabancası, Micro-USB veri kablosu, kumpas, eğe, el matkabı… (19 satır) |
| Sarf Malzeme | Lehim teli, lehim pastası, silikon çubuğu, yapıştırıcı, bant (9 satır) |
| Yazılım | Arduino IDE, ESP32 paketi, CH340 sürücüsü, dilimleyici; yazılacak kısımlar |
| Baskı | 11 ana STL + fit-test + build-plate, adetler, gramajlar, baskı ayarları |
| Bağlantılar | Pin planı, konnektörsüz kart kabloları (nereye, ne boyda), kamera A-Tipi FFC (`poc82-adasup.stl`, iki 45° katlama, sokete önden), IRLML6401 USB/pil ayırma, `5 V` step-up + `BST_CAP` (`2. 470 µF`), devrelerin yeri |
| Montaj | Masa testi (uzatma dahil), kumpas kapısı ölçüsü, önce `TP4056 R_PROG` ayarı + akım doğrulaması, kısa devre, 4 aşamalı besleme testi, konnektörsüz kart kabloları, pil, tutucu ve MB sırası, montaj (`WCHG`/`WADS`/`WCAP`/`WH`, `poc82-adasup.stl`, kapalı kapakta `±45°`) ve kayış adımları (31 adım, v82 kasasının sırasıyla); masa testinde enerji öncesi FFC pin 1/GND ölçümü |

## Toplamlar (KDV dahil; 23 Kasım fiyatları, 26 Kasım rev8 seçimleriyle)

| | TL |
|---|---|
| Cihazın parçaları (Elektronik `2.961,30` + Küçük Parçalar `326,63`) | 3.287,93 |
| Kargo (mağaza başına toplam) | 450,00 |
| **PoC cihaz maliyeti** | **3.737,93** |
| Aletler (hiç alet yokmuş gibi) | 2.749,78 |
| Sarf malzeme | 713,70 |
| **Her şey dahil** | **7.201,41** |

- Elinizde olan aletlerde Excel üzerinde `"Elimde var"` = `Evet` yapılınca toplamlar kendiliğinden düşer.
- Mağaza bazında ücretsiz kargo sınırları ve tahmini kargo payları: `Robotistan` **3.164,97 TL** (≥ `1.500 TL`, **0 TL** kargo; alet ve sarf hariç yalnız cihaz parçaları alınırsa 1.500 TL altında kalır), `Direnc.net` `765,24 TL` → `100,00 TL`, `Trendyol (Alkatronik)` `366,40 TL` → `50,00 TL`, `Trendyol` `1.278,91 TL` (ayrı satıcılar) → `100,00 TL` tahmini toplam kargo, `Özdisan` `11,78 TL` (70 mm FFC) → `100,00 TL` (alıcı ödemeli kargo, tahmin), `E-Komponent` `72,11 TL` → `100,00 TL` yurt içi Yurtiçi Kargo tahmini (`2.500 TL` üstü ücretsiz).

## 25 Kasım 2026: v82 rev6–rev7 (montaj engelleri)

- **Kart demeti konnektörü kaldırıldı.** Rafta yatan kilitli `2 × 5` pin çifti kasada takılıp sökülemiyordu: takılma hareketi önde PAM8403'e, arkada duvar, hoparlör ve vida direğine çarpıyordu. Ön uçtaki kablolara 0,6 mm yer kalıyordu ve üstünü GPS rafı kapatıyordu. Dokuz kablo artık MB'nin alt yüzünden modüllere doğrudan lehimleniyor. MB pilden hemen sonra kasaya giriyor (yeni **Montaj 4b**); ESP32-CAM en son takılıyor. Header satırlarının açıklamaları buna göre değişti; adet ve fiyat aynı.
- **10 cm FFC → 40 mm A-Tipi FFC (yedek 70 mm).** 100 mm kablonun 64 mm fazlası kapak altına sığmıyordu. Ürün fotoğrafları ve ölçekli RNT çizimi, ESP32-CAM'in kamera soketinin ağzının öne (microSD ucuna) baktığını ve ön kenardan 23,5 mm içeride olduğunu gösterdi. FFC 4524'ün hemen arkasında iki 45° katlamayla sağa kayıp sokete önden giriyor; yol ≈34 mm. Kablolar Özdisan'dan, ikisi de "Top On Both Side" (A-Tipi): [DS1057-03-5J24W4L6-40-1A](https://www.ozdisan.com/en/p/ffc-and-fpc-cables-648/connfly-ds1057-03-5j24w4l6-40-1a-478215) (40 mm, 74 adet stokta, 10,61 TL) ve [DS1057-03-5J24W4L8701A](https://www.ozdisan.com/p/ffc-ve-fpc-kablolar-648/connfly-ds1057-03-5j24w4l8701a-460029) (70 mm yedek, 804 adet, 11,78 TL). Kargo alıcı ödemeli; 100 TL tahmin.
- **Kamera uzatması enerjiden önce ölçülüyor.** Masa testi kuyruğun ve FFC'nin pin 1 kenarını işaretletiyor. FFC'nin serbest ucunda 2. ve 15. kontak GND'ye bip etmeli, 10. ve 23. etmemeli. 4524'ün kilitleri kasanın dışında kapatılıyor.
- **Bilerek eklenmeyen: taşıyıcı ayağın altına destek.** `poc82-adasup.stl` GPS rafının desteksiz ön-sağ köşesinde duruyor. Altında boş sütun yok: GPS rafının altında PAM8403, ara rafın altında MPU6050 var. Yer açmak bölmenin yeniden yerleşimini gerektirirdi. Köşe kullanımda yük taşımıyor; 4524'ün kilitleri kasanın dışında kapatılıyor (Montaj 10). Ayrıntı: [v82 README, Sınırlar](../../../../mechanical/v82-poc-dilimlenmis/README.md#sınırlar).
- **Küçük montaj notları:** GPS modülü ve taşıyıcı ayak ince (köpüksüz) bantla yapıştırılıyor; kondansatörle kapak arasında 1 mm var. 2. 470 µF servo kablosuna paralel lehimleniyor. Ara raf beş direğe oturuyor. Ölçü adımına kamera soketinin yönü ve MB yığını eklendi.
- **Toplam:** cihaz maliyeti `3.976,05 → 3.748,54 TL`. Özdisan kargo ücreti teslimde belli olur.

## 23 Kasım 2026: Canlı stok doğrulaması (59/59 stokta), kamera FFC uzatması, elektriksel güvenlik (rev3) ve PDF

- **Canlı stok taraması ve formül/PDF çıktısı:** Çalışma kitabındaki **59** ürün bağlantısının tamamı (`59/59`, `%100`) 23 Kasım 2026'da `InStock` olarak doğrulandı. LibreOffice ile yeniden hesaplamada **126/126** formül hücresi `0` hata verdi; 16 sayfalık, **59 tıklanabilir `/URI` bağlantılı** [REHBER-PoC-malzeme-listesi.pdf](REHBER-PoC-malzeme-listesi.pdf) üretildi.
- **Elektriksel güvenlik denetimi ve düzeltmeler (`v82 rev3`):** Resmi TI `TPS7333 (SLVS124F)` veri sayfası, `AI-Thinker ESP32-CAM v1.6` şeması, `Adafruit 4524` ve modül fotoğrafları üzerinden tespit edilen **3 kritik hata** ve **6 risk** 11 basılı STL değiştirilmeden kapatıldı:
  1. **`TPS7333` ters akım / `AMS1117` çakışma izolasyonu:** `TPS7333 OUT` ile `ESP32-CAM 3V3` arasına `IRLML6401TRPBF` P-MOSFET (`2 × 6,05 TL`) + `Q_BAT/Q_USB` (`2` ek `BC337-40`) + `3,3 V 500 mW SOD-123 Zener` (`2 × 1,34 TL`) eklendi. Pilde kayıp `≈20 mV`; `MB USB` takıldığında MOSFET kesilir, `AMS1117–TPS7333` çarpışması ve akım sınırsız gövde diyodu geri beslemesi (`0 µA`) önlenir.
  2. **`R13` flaş LED direnci sökümü (`GPIO4`):** `ESP32-CAM` üzerindeki `R13` (`1 kΩ` SMD) sökülerek servo darbesinin `3V3`'ten dirençsiz `150–300 mA` beyaz flaş LED'i yakması engellendi.
  3. **`GY-NEO6MV2 VCC → Pil_SW`:** GPS modülü `3,3 V` yerine anahtar sonrası pil hattından (`3,5–4,2 V`) beslenir; dahili LDO çift dropout olmadan `3,3 V` üretir ve `TPS7333` yükü `45–67 mA` hafifler.
  4. **`GPIO12 (MTDI)` pull-down `100 kΩ → 10 kΩ` ve `%70–75` PWM sınırı:** Dahili `R8 = 47 kΩ` pull-up'ı yenerek `~0,5 V` güvenli açılış ve `3 V` ERM koruması sağlar.
  5. **`ADS1115 AIN1 → Pil_SW`:** Pil bölücüsü anahtardan sonraya alınarak kapalı konum ESD sızıntısı `0 µA`'e düşürüldü.
  6. **`PAM8403 INR → GND`, `1N5819` kaldırılması ve `1200 mA` boost yedeği:** Kullanılmayan sağ giriş `GND`'ye bağlandı (yedek `4,7 kΩ` eklendi); `MB 5V → TP4056 IN+` doğrudan bağlanarak `0,35–0,45 V` şarj düşümü giderildi (şarj sırasında pil anahtarı KAPALI zorunlu); `Alkatronik MAX30102` ortak hatta bağlanmadan önce tekil `3,3 V` I²C testine alındı; aynı `Direnc.net` siparişine ek kargosuz `84,69 TL` `5 V 1200 mA` boost yedeği eklendi (`Önerilen`, `Al? = Evet`).
- **Kamera ve FFC uzatma çözümü (`Trendyol p-1099656165` yerine 4 stoklu yerli/gümrük-dahil parça):**
  - Tükenen `Trendyol` 75 mm `OV2640` + `ESP32-CAM-MB USB-C` seti (`1.199 TL`, stok yok) ve Türkiye'de 6 Şubat 2026 (`10813 sayılı Cumhurbaşkanı Kararı`) sonrası `30 EUR` basitleştirilmiş gümrük beyannamesinin (`BGB`) kalkması nedeniyle doğrudan bireysel yurt dışı perakende seçenekleri (`Svift.lv`, `AliExpress`, `eBay`) yerine tamamen Türkiye içi/gümrük-ödenmiş **4 stoklu** parçaya geçildi:
    1. **Trendyol `SANEC` ESP32-CAM + 2 MP OV2640 (`861,54 TL`, `p-754010152`):** Ürün fotoğrafıyla orijinal `ESP32-S` + donanımsal JPEG destekli `TY-OV2640` (`8,5 × 8,5 × 5,5 mm` başlık) doğrulandı. Robotistan'daki `RHYX-M21-45` (`699,54 TL`) modülü `GC2145` sensörlü olup donanımsal JPEG kodlayıcısı bulunmadığından (`0x106` hatası) kullanılmadı.
    2. **Trendyol `Robomer` ESP32-CAM-MB (`282,37 TL`, `p-958546058`, Micro-USB):** `CH340C`, `IO0`/`RST` çift butonlu, `27 × 40,5 mm` alt kart; Micro-USB soketi `poc82-base.stl`'nin `13,8 × 7,6 mm` arka USB yuvasından basılacak STL değiştirilmeden geçer (ucuz tekil alternatif: Robocombo `73,50 TL + 150 TL kargo`).
    3. **E-Komponent `Adafruit 4524` 24-pin 0,5 mm FFC/FPC uzatma soketi (`72,11 TL`):** Digi-Key Türkiye yetkili partneri; fiyata KDV, gümrük ve ABD→TR nakliye dahildir, `7–10 iş günü` Yurtiçi Kargo ile gelir. Gerçek ölçüsüyle (`18,3 × 10,3 × 2,0 mm`, açık kulaklarla `13,0 mm`) modellendi; `ESP32-CAM` dışına taşan sol `8,9 mm`'lik bölüm GPS rafındaki `poc82-adasup.stl` taşıyıcı ayağıyla (`8,4 × 10,0 × 9,2 mm`, `Z = 26,4 mm`) desteklendi ve `GPSA` `[5,0, 30,5]` konumuna kaydırılarak `+1,60 mm X` boşluğu (`154/154` kontrol) sağlandı. Hızlı yerli yedekler: `PttAVM p-508663494` (`≈150–170 TL`) veya `Çakır Elektronik` (`75,89 TL`, `300 TL + KDV` alt limitli).
    4. **Trendyol `F12 Bilişim` 24-pin 0,5 mm 10 cm DÜZ (`A-Tipi` / aynı yön) FFC şerit (`349,90 TL`, `p-1097962182`):** `Adafruit 4524` karşılıklı kabloları `pin 1 ↔ pin 24` bağladığından **DÜZ (`A-Tipi`, aynı yüzlü)** FFC kablo kullanıldığında uçtan uca `pin 1 → pin 1` korunur; `Ters (B-Tipi)` kablo pinleri tersleyerek kameraya zarar verebilir (yedek: `Özdisan DS1057-03-5J24W4L8B1A`, `150 mm A-Tipi`, `13,67 TL + kargo`). Kısa `OV2640` ucu (`boy ≈21 mm tahmin, eni 12,5 mm`) `±45°` tarama için gereken `15,0 mm`'yi karşılar; `100 mm` uzatma şeridinin `64,2 mm` fazlası soket arkasında **2 düz akordeon katlamayla** (`≈14 mm/kat`, toplam `≤3,0 mm`, kapak altı `+1,95 mm` pay) Kapton bantla yatırılır.
- **Aletler — Micro-USB veri kablosu (`135,00 TL`):** `ESP32-CAM-MB` Micro-USB soketli olduğu ve `TP4056`'nın kendi USB-C'si kullanılmadığı için `USB-A – USB-C` tahmini yerine stoklu veri destekli `Trendyol Mikro USB Hızlı Şarj Data Kablosu 1 m` (`135,00 TL`) konuldu. `Direnc.net`'teki `30,20 TL`'lik kablo *"Data aktarım özelliği bulunmamaktadır"* uyarısı taşıdığı için reddedildi.
- **Diğer stok yenilemeleri (`23 Kasım`) ve `v82 rev4/rev5` mekanik-montaj düzeltmeleri:** `SG90 180°` (Direnc.net `90,50 TL`, `23,1 mm` gövde), `PAM8403 HW-104` (Direnc.net `16,56 TL`), `ADS1115` (Robotistan `152,85 TL`), `830 pin breadboard` (Robotistan `63,36 TL`) ve Robotistan **5 V mini Step-Up (`31,43 TL`, zorunlu kumpas kapısı: 3 düz pin sökülünce `≤ 10,5 × 11,8 × 6,2 mm` olmalı; `20×20 mm` çizimi ve `26×18 mm` `1200 mA` yedeği mevcut kasaya sığmaz)** + `1` ek `470 µF 16 V` kondansatör (`4,13 TL`, `GPSM` ön şeridinde Kapton yalıtımlı `BST_CAP`). `v82 rev5` ile ayrıca `TP4056 R_PROG` (`10 kΩ ≈ 125 mA` güvenli varsayılan / hücre izniyle `4,7 kΩ`) ve akım doğrulaması ilk pilli USB testinin önüne alındı; `2 × 5` kilitli demet (`15,4 mm` zarf, Pin 2 kilit, `10,5 mm` erkek / `2,0 mm` dişi kesim ve 1–10 pin dizilimi), `TP4056`/`ADS1115`/`BST_CAP` ana kablo kanalları (`WCHG`/`WADS`/`WCAP`), `Ø1,7 × 8,5 mm` vida deliği + kapakla diş açma ve `sys.exit` hata kodları eklendi; **12** STL PrusaSlicer 2.9.2 ile dilimlendi (`51,8 g / 6 sa 22 dk`, `154/154` kontrol PASS; fiziksel baskı/ölçüm henüz yapılmadı).

## v82 Düzeltmeleri (SG90 5 V besleme, mekanik ve tabla)

- **SG90 5 V beslemesi (`U1V10F5`):** SG90 çalışma aralığı `4,8–6 V DC` olduğundan doğrudan tek hücreli Li-Po (en çok `4,2 V`) beslemesi kaldırıldı; Pololu `U1V10F5` (sabit `5 V` step-up, `9 × 11,5 × 2,5 mm`, Robotistan tahmini `250,00 TL`) ve ek `1` adet `10 µF` kondansatör eklendi. `ÖN KART` üzerinde Kapton bantla yalıtılıp tamburun `0,7 mm` altına yerleştirildi (`+252,08 TL` → cihaz maliyeti `3.441,75 TL`).
- **Mekanik & Dilimleme (`v82 rev2`):** `poc82-deck.stl` `mirror([0,0,1])` hatası doğru 180° döndürmeyle giderildi; `Montaj 4`'e pil anahtarı kolunun `~5 mm` soldan indirilip sağa yarığa oturtulması yazıldı; tambur kablo yarığı `±0,40 mm` simetrik hale getirildi; tek baskı tablası `poc82-build-plate.stl` **158,0 × 153,0 mm**'ye sıkıştırılarak `200 × 200 mm` tablada `6 mm` etekle (`X: 14,82–185,18 mm`, `Y: 17,32–182,67 mm`) PrusaSlicer 2.9.2 ile doğrulandı (`133/133` CAD kontrolü PASS).

## 15 Kasım (3): v82, dilimleyiciden geçmiş sürüm

- Parçalar PrusaSlicer 2.9.2 ile dilimlendi. Yalnız tamburda bir köprü uyarısı çıktı; tamburun uç duvarının altına pah eklenerek giderildi.
- Baskı sayfası:
  - `poc82-*.stl` dosyalarını gösteriyor.
  - Parça başına baskı süresi eklendi; kasanın toplamı ≈6 sa 20 dk.
  - "Dilimleyici" ve "Önce deneme tablası" satırları eklendi.
- Montaj sayfasına en başa "Deneme baskısı" adımı eklendi (30 adım). Deneme tablası 37 dakika sürüyor; kapak deliklerini, vida direğini, mil yuvasını, pimi, kayış kulağını, USB-C deliğini ve tuşları tabandan önce dener.
- Malzeme ve maliyet değişmedi.
- Ayrıntılar [v82](../../../../mechanical/v82-poc-dilimlenmis/README.md) belgesinde.

## 15 Kasım (2): v81, baskıdan sonra çıkabilecek hatalara karşı

- v80'in ince yer taraması bazı katmanlarda bütün konturları kaybediyordu. Düzeltilmiş tarama rafta, GPS rafında, tuş plakasında ve kapak dudağında basılamayacak ya da kırılabilecek ince duvarlar buldu. Sağ arka tuş direği de vida direğine 0,33 mm yaklaşıyordu. Hepsi düzeltildi.
- İlk katmanın yayılmasına, büzülmeye ve köprü sarkmasına karşı paylar büyütüldü:
  - Tuş başlıkları Ø7,2 mm, delikleri 8,0 mm.
  - Kapak vida delikleri 2,6 mm.
  - Tambur mili payı 0,35 mm.
  - USB-C deliği 0,4 mm daha yüksek.
- Kayış kulağının dış çubuğu 1,2 × 4 mm'den 2,0 × 5 mm'ye kalınlaştı (hesapla ≈25 N'dan ≈85 N'a; denenmedi).
- Excel:
  - Baskı sayfası `poc81-*.stl` dosyalarını gösteriyor.
  - Baskı ayarlarına ilk katman, dikiş, filament ve tabla boyu satırları eklendi.
  - Montaj sayfasına "Baskı kontrolü" adımı eklendi (29 adım). Montaj 6: raf ortadaki iki direğin pimlerine oturur.
  - Kayış adımına uyarı eklendi.
- Malzeme ve maliyet değişmedi.
- Ayrıntılar [v81](../../../../mechanical/v81-poc-baski-sonrasi/README.md) belgesinde.

## 15 Kasım: v80, basım öncesi son denetim

- Basılan parçalar birbirine karşı denetlendi. Kapağın iç dudağı dört vida direğine basıyordu (v74'ten beri); dudakta artık direklerin çentikleri var. Raf pim delikleri genişledi, tambur mil yatağı tabana kaynaştı.
- Baskı sayfası `poc80-*.stl` dosyalarını gösteriyor. Montaj 12: kapak önce vidasız denenir, her kenarda boşluksuz oturmalı.
- Malzeme ve maliyet değişmedi (3.190 TL).
- Ayrıntılar [v80](../../../../mechanical/v80-poc-baski-oncesi/README.md) belgesinde.

## 14 Kasım (3): v79, servo kablosu, servo yüksekliği, devrelerin yeri

- Yeni parça: SOP8/SOIC8 → DIP8 dönüştürücü kartı (Robotistan, 16,05 TL, 14 Kasım'da stokta). TPS7333'ün bacak aralığı 1,27 mm; pertinaksa doğrudan oturmuyor. Cihaz 3.174 → 3.190 TL.
- Bağlantılar'a "Devrelerin yeri" satırı eklendi: regülatör ön kartta (7 × 5 delik, tamburun altında), ses süzgeci bölme kartında (6 × 5 delik), tuş merdiveni ve pil bölücüsünün alt direnci ADS1115'in deliklerinde, titreşim sürücüsü motorun yanında.
- BC337'nin bacak sırası yazıldı (düz yüz size bakarken kolektör, baz, emiter).
- Montaj 4: ön kart, titreşim sürücüsü, anahtarın ayak yönü. Montaj 8: servo kablosu üstten, kubbenin bacasından. Montaj 11: dönüş denemesi kapakla da yapılır.
- Ölçü adımına servo yüksekliği, servo kablosunun ucu, anahtar kolu ve 470 µF'ın ölçüsü eklendi.
- GPS anteni modüle yapışık değil, kısa kabloyla bağlı (ürün fotoğrafı); satır ve Montaj 7b düzeltildi.
- Baskı sayfası: `poc79-*.stl`, ≈53 g. v76–v78'in tek tabla dosyasında taban yoktu.
- Ayrıntılar [v79](../../../../mechanical/v79-poc-servo-devre/README.md) belgesinde.

## 14 Kasım (2): v78, kablo yolları

- Basılan parçalar v77 ile aynı; dosya adları `poc78-*.stl`.
- Montaj 6: 2 × 6 konnektör, GPS rafının ortadaki ayağının ≈1,5 mm sağında. Montaj 7: hoparlör kablosunun yolu. Montaj 8: servo kablosu ara rafın önünden kartın önündeki kanala.
- Yukarıdaki toplamlar tablosu v76'dan kalmıştı (3.168 TL); Excel'deki değerlerle eşitlendi.
- Ayrıntılar [v78](../../../../mechanical/v78-poc-kablo-yollari/README.md) belgesinde.

## 14 Kasım: v77, gerçek parçalara göre düzeltme

- Kart demetinin GND'si: 5V'un yanındaki GND. U0T'nin yanındaki "GND/R" çoğu kartta reset hattı.
- TPS7333'ün çıkışındaki 470 µF artık zorunlu ve regülatörün dibinde; Montaj'a besleme testi eklendi.
- Ses: süzgeçten sonra 10 kΩ / 1 kΩ bölücü. Pil bölücüsü anahtardan önce. GPIO2 açıklaması düzeltildi.
- Bağlantılar'a pil süresi hesabı eklendi (≈2–2,5 saat).
- Tuş kartı artık basılan tuş plakası; Baskı sayfasına `poc77-keyplate.stl` eklendi.
- Adetler: 1 kΩ 6 → 7, 10 kΩ 4 → 6, 470 µF 1 → 2. Cihaz 3.168 → 3.174 TL.
- Ayrıntılar [v77](../../../../mechanical/v77-poc-duzeltme/README.md) belgesinde.

## 13 Kasım (3): son hata taraması (v76)

- LR9102 (400 mA) yerine **TPS7333QDR** (500 mA, SOIC-8, Direnc.net).
- TP4056'nın şarj akımı için **4,7 kΩ** direnç eklendi; Montaj sayfasına adımı yazıldı.
- Kart demetine 5 V eklendi. 1N5819'un görevi: MB 5 V → TP4056.
- Bağlantılar sayfasına eklenenler: hoparlörün köprü bağlantısı, microSD uyarısı, I²C gerilim kontrolü, TPS7333 bacakları.
- Ayrıntılar [v76](../../../../mechanical/v76-poc-son/README.md) belgesinde.

## 13 Kasım (2): v75, GPS geri geldi, satın alma taraması

- GPS yeniden listede (zorunlu). Kasa ve pin planı için bkz. [v75](../../../../mechanical/v75-poc-gps/README.md).
- Bütün ürünlerin stoku ve fiyatı 13 Kasım'da yeniden okundu ("stokta 13 Kas"). Tükenen pertinaks, lehim teli, JST ve sünger için stokta olanlar konuldu.
- **ESP32-CAM setinde "Son 1 Ürün"** yazıyor: ilk o sipariş edilmeli.

## 13 Kasım: v74 kasası

- **GPS çıkarıldı:** ESP32-CAM'de GPS'e boş pin kalmıyor. Ayrıntı [v74 kasası](../../../../mechanical/v74-poc-gelistirme/README.md) belgesinde. Cihaz maliyeti 3.083 TL'den 2.836 TL'ye indi.
- **Kasa 8 parça oldu:** Yeni ara raf eklendi. Baskı ve Montaj sayfaları v74'e göre yazıldı.
- **Kart demeti 2 × 6 header çiftiyle bağlanıyor:** Bunun için listedeki header'lar yetiyor.

## v72 listesinden farkı

- "Küçük parçalar ≈60 TL" tahmini satır satır açıldı: 253 TL. Breadboard ve test kabloları dahil.
- Titreşim sürücüsü: AO3400 MOSFET bu mağazalarda yok, 2N7000 ise 3,3 V'ta tam açılmıyor. Yerine **BC337 + 1 kΩ baz direnci + 1N4148**. Yazılım değişmiyor.
- LR9102 küçük bir SMD parça (SOT23-5) ve SOT23 adaptör kartı bulunamadı. İnce kabloyla lehimlenecek; bu yüzden lehim pastası zorunlu, bir de yedek regülatör var.
- Kasa ve kayış tahmini (100 TL) ayrıldı: baskı ≈70 TL + 22 mm kumaş saat kayışı ≈150 TL (ikisi de tahmin).
  - Önce velkro düşünülmüştü. Ama Robotistan'daki velkro kendinden yapışkanlı iki ayrı şerit; sırt sırta yapıştırılınca ≈3 mm oluyor ve kasanın 2,5 mm'lik kayış yuvasına girmiyor.
- Isıl dişliler listede ama "Al?" = Hayır (v73'te gerekmiyor).

## Montaj aletlerinin denetimi (7 Kasım)

Montaj sayfasındaki her adıma gereken alet ve malzeme yazıldı. Betik, her birinin alışveriş listelerinden birinde bulunduğunu kontrol ediyor; eksik varsa dosyayı üretmiyor.

Denetim sırasında eksik çıkıp eklenenler:
- **İnce havya ucu (1 mm, ZD-30B için B2-1), zorunlu:** LR9102'yi lehimlemek için.
- **Dijital kumpas, önerilenden zorunluya alındı:** Ölçü adımı ve servo kolunu Ø12 mm'ye kesmek için.
- **El matkabı + 1,5 / 2 mm uç ve iğne eğe seti, önerilen:** Dar basılan delikleri ve yuvaları açmak için.

## Fiyat kaynakları

- 6–7 Kasım'da mağaza sayfalarında okundu. "stokta 7 Kas": arama sonucunda sepete ekle düğmesi vardı.
- Robotistan'ın küçük parça fiyatları adet fiyatı ("Fiyat 1 adet fiyatıdır").
- Trendyol ürünleri 7 Kasım'da yeniden bakılmadı.
- Sarı hücreler tahmin: kasa baskısı, tuşlar, maket bıçağı, kumpas, gözlük, kablo, yapıştırıcı, alkol, kargo ücreti.

**Sınırlar:**
- Sipariş verilmedi; stok her gün değişiyor.
- Ses süzgecinin değerleri öneri (2 × 1 kΩ + 10 nF); fiziksel test yapılmadı.
