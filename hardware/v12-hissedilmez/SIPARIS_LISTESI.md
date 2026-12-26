# Numune sipariş listesi (23 Aralık 2026)

Çizimi yayımlanmış ve v84 gövdesindeki yerine giren parçalar. **Hiçbiri sipariş edilmedi.** Bunlar numunedir: kart (PCB) üretime hazır değil, yarışma prototipi bu parçaları kullanmaz.

Fiyat ve stok 23 Aralık 2026'da satıcı sayfalarından okundu; kargo ve vergi dahil değildir. DigiKey sayfaları sonradan otomatik okumaya kapandı, sipariş anında yeniden bakılmalı.

## Şimdi alınabilecekler: DigiKey, toplam 33,59 $

Aynı liste, yüklenebilir biçimde: [siparis-listesi.csv](siparis-listesi.csv).

| Yer | Parça | Adet | Birim | Tutar | Stok | Yerine giriyor mu? |
|---|---|---:|---:|---:|---:|---|
| `M1` | [Vybronics VG0625001U](https://www.vybronics.com/wp-content/uploads/datasheet-files/Vybronics-VG0625001U-datasheet.pdf), Z ekseni LRA, Ø6 × 2,6 mm | 2 | 3,41 $ | 6,82 $ | 854 | Evet. Bantla en çok 2,85 mm; üstünde 7 bedende 4,8 mm boşluk var |
| `J1` | [Harwin S7271-45R](https://content.harwin.com/asset/17a5c629-154a-4038-a593-720b79776989/DRG-02339-Technical-Drawing-Datasheet-S7271-45R-pdf.pdf), şarj yayı | 6 | 0,38 $ | 2,28 $ | 91.324 | Yalnız ped uçları kesilirse ([ped ucu denemesi](../../mechanical/v84-hissedilmez/ped-ucu-denemesi/README.md)); 3'ü yedek |
| `LS1` | [PUI AS01208MS-SC12-WP-R](https://puiaudio.com/file/specs-AS01208MS-SC12-WP-R.pdf), hoparlör | 1 | 7,17 $ | 7,17 $ | 147 | Takılı kalınlığı 3,1 ± 0,1 mm, çizimde 3,0: oturma yüzü 0,1–0,2 mm yükselmeli |
| `ANT1` | [Taoglas FXP75.07.0045B](https://www.taoglas.com/datasheets/FXP75.07.0045B.pdf), 5,9 × 4,1 mm | 2 | 7,04 $ | 14,08 $ | 1.776 | Boyu evet, fişi hayır: kendi kablosu sökülür |
| `ANT1` | [I-PEX 8-25-0466](https://www.i-pex.com/sites/default/files/downloads/pdf/CATALOG_MHF_4L_E.pdf), 50 mm kablo, iki ucu MHF4L | 2 | 1,62 $ | 3,24 $ | 1.660 | Fişi `J5`'e uyar (I-PEX kataloğu), takılı ≤ 1,2 mm; ortadan kesilip antene lehimlenir |

**Motorun iki şartı:**

- Lehim boynu motorun yanından 2,8 mm çıkar ve 2,0 mm yüksektir. Kart üstünde yalnız dış kenara (+y, 65–90°) bakarsa komşu parçalara ve [kart tutucusu denemesindeki](../../mechanical/v84-hissedilmez/kart-tutucu-denemesi/README.md) kapak baskısına değmez. Kuyruk merkezden 9,7 mm uzanır, kart kenarında katlanmalıdır.
- Direnci 8 ± 2 Ω. DRV2605L veri sayfası 5,2 V'ta en az 8 Ω yazar; bizim gerilimde ölçülmeli.

**Anten uyarlaması** üreticinin onayladığı bir yöntem değildir; ısı anteni bozabilir, sonra ölçülmelidir.

## Ayrı satıcı: kamera numunesi, 10 $

[IADIY DCM3M120M7](https://www.iadiy.com/dvp-esp32-camera-module-ov3660), 21 mm kablo, 68° lens. OV3660; teslim 7–21 gün. **Bugünkü gövdeye girmez**, ama bulunan en yakın satılık OV3660 budur:

| | Çizim ([s. 3](https://www.iadiy.com/image/catalog/IADIY/products/camera-module/fpc-dvp-camera-module/DCM3M120M7/fpc-dvp-camera-sensor-module-DCM3M120M7.pdf)) | Gövdedeki yer |
|---|---|---|
| Baş | 8,0 × 8,0 × 4,25 mm (± 0,1) | 6,0 × 6,0 × 4,4 mm: 2 mm geniş |
| Baş kenarından kablo ucuna | 13,0 mm | 11,05 mm: 1,95 mm uzun |
| Bacak sırası, besleme | 24 bacak, 1,5 / 2,8 V | aynı |
| Bükülen yerin kalınlığı, netlik uzaklığı | yayımlanmamış | ≤ 0,14 mm, ≈15 cm |

Satıcının sayfası baş için 8,5 × 8,5 mm yazıyor, çizim 8,0: numunede ölçülmeli. Deneme setinde hazır ESP32-CAM kartı kullanıldığı için eldeki kartta denenebilir. Bugünkü yerinde 7 bedende üst kapakla 1,7, tabanla 1,8–2,2, LED'le 0,5 mm³ çakışır; seçilirse gövde büyür.

6,5 × 6,5 × 3,9 mm bir baş ise 7 bedenin hepsinde her yanda 0,1 mm payla sığıyor. Bu ölçüde çizimi olan modül (Truly GC2145-A2SF-E) için satıcı bulunamadı; özel modül istenirse ölçü 6,5 mm'ye gevşetilebilir.

## Şimdi alınmayacaklar

| Parça | Neden |
|---|---|
| Pil (`BT1`, `BT2`) | Hiçbir hücre bütün şartları yayımlanmış değerle sağlamıyor. Sığanlar (UFine 401225, LiPol LP391220) 80–90 mA verir, 345 mA gerekiyor. Akımı yeten SUJOR 451225P 0,1 mm geniş, şişince 5,0 mm |
| Mikrofon (`MK1`, `MK2`) | LinkMems LMD2718T261-OA1 (2,75 × 1,85 × 0,90 mm, PDM, üstten portlu) sığıyor; LCSC sayfası "bulunamadı" diyor, stok doğrulanamadı. Pedleri farklı, kart değişir |
| Tuş kubbesi (`SW1`, `SW2`) | Snaptron GX05300 (Ø5,3 × 0,30 mm, 300 gf) bugünkü 0,33 mm yere giriyor, üretim payı ± 0,08 mm. Okunan fiyat 100 adetlik: birim 0,38 $ |
| Mıknatıs (`MAG1`) | Üretici çizimi yok, 100 adetle satılıyor |
| İşlemci ve kart üstü parçalar | Kart çizimi bitmeden alınmaz. ESP32-S3FH4R2 DigiKey'de tükenmiş; 15 Mart 2027'de 2.000 adet bekleniyor |

## Gümrük

30 avro altı muafiyet 6 Şubat 2026'da kalktı. [Ticaret Bakanlığı](https://ticaret.gov.tr/gumruk-islemleri/sikca-sorulan-sorular/bireysel/posta-ve-hizli-kargo-muafiyeti) bir istisna sayıyor: lise öğrencileri ve proje yarışmalarında görevli öğretmenler adına gelen elektronik parça "model"leri, gönderi başına 30 avroyu geçmemek ve ayda en çok beş gönderi olmak üzere basitleştirilmiş beyannameyle getirilebilir. Öğrenci belgesi ve parçaların projede kullanılacağını gösteren okul yazısı gerekir. Kargo ücreti eşyanın değerine eklendiği için sınır aşılabilir; kargo firmasına önceden sorulmalı.

## Nasıl ölçüldü

Üretici çizimindeki en büyük ölçüler, gövdenin 7 bedendeki parçalarıyla ve deneme kartının 112 parçasıyla 0,1 mm'lik ızgarada karşılaştırıldı. Denetim: 8,5 mm'lik kamera başı yedi bedende çakıştı, bugünkü 6,0 mm'lik baş çakışmadı. LRA'nın yüksekliği anteni etkilemiyor: 5,9 × 4,1 mm anten 7 bedende yine metale 3,1 mm uzak. Betik geçiciydi, depoda yok; gövde değişince ölçüm yinelenmeli.
