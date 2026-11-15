# v74 — PoC malzeme listesi (Excel)

Tarih: 7 Kasım 2026. Dosya: [REHBER-PoC-malzeme-listesi.xlsx](REHBER-PoC-malzeme-listesi.xlsx). Üretici: [v74_poc_bom_xlsx.py](../../../../scripts/v74_poc_bom_xlsx.py). Kaynak: [v72 bütçesi](../v72-poc-stok/README.md) ve [v82 kasa](../../../../mechanical/v82-poc-dilimlenmis/README.md) (önce v73–v81).

v82 PoC'yi yapmak için gereken her şey tek dosyada. Dosyada yalnız tablolar var: not ve açıklama sütunları, sayfa başı açıklamaları ve kullanım notları 7 Kasım'da kaldırıldı. Seçimlerin gerekçeleri bu belgede ve üretici betikteki veri satırlarında duruyor.

| Sayfa | İçerik |
|---|---|
| Özet | Kategori toplamları, mağaza başına kargo, bütçe sınırı |
| Elektronik | Cihaza giren modüller, GPS, pil, regülatör ve dönüştürücü kartı, kasa baskısı, kayış (20 satır) |
| Küçük Parçalar | Direnç, kondansatör, transistör, tuş, header, kablo (18 satır) |
| Aletler | Havya ve ince uç, stant, multimetre, yan keski, cımbız, tornavida, silikon tabancası, kumpas, eğe, el matkabı… (20 satır) |
| Sarf Malzeme | Lehim teli, lehim pastası, silikon çubuğu, yapıştırıcı, bant (9 satır) |
| Yazılım | Arduino IDE, ESP32 paketi, CH340 sürücüsü, dilimleyici; yazılacak kısımlar |
| Baskı | 9 STL, adetler, gramajlar, baskı ayarları |
| Bağlantılar | Pin planı, besleme, titreşim sürücüsü, tuş merdiveni, ses süzgeci, devrelerin yeri |
| Montaj | Masa testi, ölçü, lehim, besleme testi, kart demeti, tuş plakası, montaj ve kayış adımları (30 adım, v82 kasasının sırasıyla). Her adımın gerektirdiği alet ve malzeme yanında |

## Toplamlar (KDV dahil, varsayılan seçimlerle)

| | TL |
|---|---|
| Cihazın parçaları | 3.040 |
| Kargo (hepsi birlikte sipariş edilirse) | 150 |
| **PoC cihaz maliyeti** | **3.190** |
| Aletler (hiç alet yokmuş gibi) | 2.704 |
| Sarf malzeme | 711 |
| Her şey dahil | 6.604 |

- Elinizde olan aletlerde "Elimde var" = Evet yapılınca toplamlar kendiliğinden düşer.
- Robotistan ve Direnc.net'te 1.500 TL üstü kargo bedava (sitede yazıyor). Aletler de Robotistan'dan alınırsa oradaki sipariş bu sınırı geçiyor.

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
