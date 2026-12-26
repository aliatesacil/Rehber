# v12: v84 gövdesi için Rev A elektroniği (taslak)

21 Aralık 2026. [v84-hissedilmez](../../mechanical/v84-hissedilmez/README.md) gövdesine girecek elektroniğin ilk şeması, bacak haritası, malzeme listesi ve bütçesi. **Kart çizilmedi, üretilmedi, hiçbir değer ölçülmedi.** Ürün kararları ve kapılar: [FINAL_URUN.md](../../docs/architecture/FINAL_URUN.md).

> **SİPARİŞ ENGELİ:** Kamera FPC'si için yön çizildi; satıcı çizimi bu çizimle karşılaştırılmadan sipariş verilmez. Yanlış yönde 1,5 V, modülün toprağına gider. Ayrıntı: [Kamera FPC yönü](#kamera-fpc-yönü).

## Sonuç

| Sürüm | İçerik | Kart doluluğu | Sonuç |
|---|---|---|---|
| **Rev A** | ESP32-S3 (Wi-Fi/BLE), kamera, ses, titreşim, güç | %82 | **RİSK:** %70 kuralının epey üstünde. 23 Aralık: [denemede](yerlesim-denemesi/README.md) izler de sığdı |
| Rev A + nabız adası | Rev A ve MAX30101 | %86 | RİSK |
| **Rev B** | Üstteki ve nRF9151 (LTE/GNSS), eSIM | %110 | **FAIL:** parçaların kapladığı alan karttan büyük. Nabız adası çıkarılsa da %105 |

- Doluluk = parça avlularının toplamı / iki yüzdeki kullanılabilir alan. %70 sınırı bizim tasarım kuralımızdır, bir standart değildir.
- İnceleme düzeltmeleri 18 küçük parça ekledi; Rev A doluluğu %77'den %81'e çıktı. Şarj yayları gerçek ölçüsüyle girince %82 oldu. %70'e inmek için kart 3,9 mm uzamalı.
- Rev B'yi %70'e indirmek için kart 13,6 mm uzamalı. v84'ün 35 mm boyu buna izin vermez.
- [placement-revA.json](placement-revA.json) Rev A parçalarının (hoparlör, mikrofon ve titreşim motoru çizimdeki yerinde) çakışmadan ve yükseklik sınırını aşmadan dizilebildiğini gösterir. Yerleşim tasarımı değildir: iz, anten, ısı ve akım yolu düşünülmedi.
- İzli deneme ayrı klasörde: [yerlesim-denemesi](yerlesim-denemesi/README.md). 6 katmanda bütün bağlantılar çekildi, KiCad 0 hata veriyor. Bakırın direnci en kötü izinli anda 21 mV düşürüyor: işlemciye 3,057 değil 3,037 V kalır. Doluluk, kılıfta çizilen avluyla %78'dir; bu sayfadaki %82 avluları 0,09 mm büyük alır (güvenli taraf).
- Kameranın FPC'si için kart kenarında 6,6 × 2,0 mm yer boş bırakıldı. Bu pay düşülünce Rev A doluluğu %83 olur.
- Yükseklik sorun değil: üst yüzde en az 3,44 mm, alt yüzde 7 bedende de en az 1,60 mm yer var. Nabız adasının körüğü üstünde yalnız 0,85 mm kalıyor; oraya ancak 0,65 mm'ye kadar parça girer.
- Kütle: yonga ve pasifler Rev A'da ≈0,5 g, v84 tablosundaki pay 1,5 g (yoğunluklar tahmin).

## Pil ve güç

2 × 120 mAh, %80'i kullanılabilir kabul edildi. Hücre seçilmedi. Hedef: 72 saat.

Süreler 3XS–L içindir. XL'in pili daha küçüktür: 30 okuma ve derin uykuyla 132 (kötü 43) saat, hafif uykuda bekleme 64 saat.

| Kullanım | Beklenen | Kötü | İyi | Hedefe göre |
|---|---|---|---|---|
| Günde 30 okuma, arada derin uyku (tuşla uyanır) | 158 saat | 52 | 509 | AÇIK |
| Bekleme, Wi-Fi bağlı, **modem uykusu** (bugünkü Arduino yazılımı) | 9 saat | 5 | 10 | FAIL |
| Bekleme, Wi-Fi bağlı, **otomatik hafif uyku** (ESP-IDF gerekir) | 77 saat | 24 | 199 | AÇIK |
| Günde 30 okuma, Wi-Fi hep bağlı, modem uykusu | 8 saat | 4 | 10 | FAIL |
| Günde 30 okuma, Wi-Fi hep bağlı, otomatik hafif uyku | 52 saat | 16 | 147 | AÇIK |
| Günde 30 okuma + 2 saat eller serbest, hafif uyku | 27 saat | 10 | 52 | FAIL |
| Sürekli eller serbest, bileklikte dinleme | 4,3 saat | 2,1 | 6,4 | FAIL |
| Sürekli eller serbest, ses sunucuya akar | 1,7 saat | 1,3 | 2,4 | FAIL |
| Rev B: günde 30 okuma, LTE ile | 22 saat | 10 | 76 | AÇIK |

- **Karar:** Rev A derin uykuda bekler ve tuşla uyanır. Sürekli "Rehber" dinleme ve sürekli ses tanıma bu pille olmaz.
- **Wi-Fi'ye bağlı bekleme bugünkü yazılımla olmaz.** Kullandığımız Arduino çekirdeği güç yönetimi kapalı derlenmiş (`CONFIG_PM_ENABLE`); yalnız modem uykusu yapabiliyor. Otomatik hafif uyku için yazılımın ESP-IDF ile derlenmesi gerekir. Akımlar ESP32-S3 veri sayfası v2.2 Tablo 5-9 ve ESP-IDF'nin Wi-Fi düşük güç tablosundan; ikisi de yalnız yongayı ölçer.
- Her akımın kaynağı ve durumu [electronics-budget.json](electronics-budget.json) içinde. Bizim ölçümümüz yok.
- [RAKIP_ANALIZI.md](../../docs/competition/RAKIP_ANALIZI.md) 72 saati 500 mAh pille hesaplıyor (ortalama < 5,56 mA). v84'te 240 mAh var; aynı hedef ortalama ≤ 2,7 mA ister.

### Tepe akım ve işlemci gerilimi: FAIL

Ölçüt: işlemci bacağında en az 3,0 V (ESP32-S3 alt sınırı). Pil zayıfken düşürücü %100 kipe geçer; o zaman pil ile işlemci arasında yalnız dirençler kalır (anahtar 0,60 Ω, `L2` 0,116 Ω, `L100` 0,035 Ω; hepsi üst sınır, anahtarınki 3,6 V giriş için).

Boştaki pil 3,6 V iken işlemcinin radyo bacakları (hücre iç direnci 0,10 / 0,20 / 0,60 Ω; sonuncusu soğuk hava):

| An | Pil akımı | İşlemci bacağı | Sonuç |
|---|---|---|---|
| Çekim (kamera, LED) + Wi-Fi gönderme | 643 mA, 2,7C | 3,14 / 3,11 / 2,98 V | soğukta FAIL |
| Hoparlör azami + Wi-Fi gönderme | 689 mA, 2,9C | 3,14 / 3,10 / 2,96 V | soğukta FAIL |
| Titreşim + Wi-Fi gönderme | 595 mA, 2,5C | 3,15 / 3,12 / 2,998 V | soğukta FAIL |
| Hepsi birden | 917 mA, 3,8C | 3,11 / 3,06 / 2,88 V | soğukta FAIL |

**Eski üç koşul (3,60 V kesme) artık yetmiyor: 2,997 V, FAIL.** `L100`'ün direnci eklenince 15 mV'luk pay bitti. Kesme 3,66 V'a çıkarsa **PASS** (en düşük 3,057 V). Bu sayıda kart bakırı ve anahtarın 3,6 V altında artan direnci yoktur. İkisi eklenince 3,028 V (kart 60 °C'de 3,014 V) kalır: 3,0 V sınırı tutar, 3,05 V hedefi tutmaz. Hedef için kesme [3,70 V olmalı](yerlesim-denemesi/README.md#kesme-gerilimi-368-v-yetmez-370-v-gerekir); karar verilmedi. Koşullar:

1. Kamera (LED dahil), hoparlör ve titreşimden yalnız biri Wi-Fi gönderimiyle aynı anda çalışır.
2. Hücrenin iç direnci soğukta da en çok 0,50 Ω.
3. Boştaki pil **3,66 V'un** altındaysa okuma ve Wi-Fi başlatılmaz; yalnız Wi-Fi kapalıyken konuşma sürer (SOS ayrı: aşağıda "Yazılımın uyması gerekenler").

- **Uygun hücre bulunamadı** (22 Aralık, 12 aday: [HUCRE_ADAYLARI.md](HUCRE_ADAYLARI.md)). Yayımlanmış değerleriyle bütün şartları sağlayan yok; soğuktaki DC direnç hiçbirinde yazmıyor. İlk iş, Wi-Fi gönderme akımını geliştirme kartında ölçmek: hesapta 500 mA var, üreticinin yayımladığı tepe 340 mA. 399 mA'nın altında kalırsa dört düğme pil (4 × 50 mAh) akım şartını gövde büyümeden karşılar; direnci yine ölçülmeli.
- Hücre 3C darbe verebilmeli (en kötü izinli an 2,9C). Depodaki benzer ince hücreler 1C sınıfı: onlarla FAIL. Koşul 1 bozulursa 3C de yetmez.
- Düşürücünün yükü 505 / 750 mA: kamera, LED ve titreşim artık doğrudan pil hattından (VSYS) beslenir.
- **`L100`:** Coilcraft 0402DC-2N0XJRW; 2,0 nH ± %5, DC direnci en çok 35 mΩ, 85 °C'de 1,3 A, 0402 ([veri sayfası](https://www.coilcraft.com/pdfs/0402dc.pdf), Doc 1153-2, 11/09/23). Değer Espressif'in modül şemasından: 2,0 nH ± 0,1 nH ([ESP32-S3-WROOM-1 v1.8](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf), s. 39, Şekil 8-1). Akım koşulu [donanım kılavuzundan](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html): tercihen en az 500 mA. Kılavuz endüktans değeri vermez.
- İşlemcinin 500 mA'sının hepsi `L100`'den geçiyor sayıldı. Radyo bacaklarının gerçek payı yayımlanmıyor. Yalnız 340 mA sayılsa 3,60 V kesmeyle 3,003 V çıkardı: yine pay yok.

Eski koşullardan yalnız biri değişerek ≥ 3,05 V (sınıra 50 mV pay) nasıl olur:

| Tek değişiklik | Gereken | Bedeli |
|---|---|---|
| **Kesme gerilimi (öneri)** | 3,60 → 3,66 V; bakır sayılınca 3,05 V hedefi için en az 3,70 V | Yalnız yazılım. Kesmedeki doluluk ≈%5 yerine ≈%8 ([CellGauge.h](../../firmware/poc/CellGauge.h), kalibre edilmemiş eğri). Pil süreleri değişmez: hesap son %20'yi zaten saymıyor |
| Hücre iç direnci, soğukta | ≤ 0,34 Ω | Hücre seçimi daralır; soğuk değeri ölçülmeden bilinmez |
| Wi-Fi gönderirken başka büyük yük yok | 3,057 V (bakırla 3,039) | Cevap sunucudan akarken çalınamaz, okuma yavaşlar |
| Hat gerilimini yükseltmek | işe yaramaz | Zayıf pilde hattı pil belirler; 3,2 V üstü kamera girişini de bozar |
| `L2`'yi değiştirmek | ≤ 0,011 Ω | Beklenmeyecek kadar düşük; aranmadı |

## Blok şeması

```mermaid
flowchart LR
  PED["3 şarj pedi, 5 V"] --> CHG["BQ25628: şarj, güç yolu"]
  BT["2 × 451230 sınıfı pil"] <--> CHG
  CHG -->|VSYS| BUCK["TPS62840: 3,2 V"]
  CHG -->|VSYS| AMP["MAX98357A"] --> LS["Hoparlör 8 Ω"]
  CHG -->|VSYS| LDO["2 × TPS7A02: 2,8 V, 1,5 V"] --> CAM["OV3660, 24 pin"]
  CHG -->|VSYS| LED["Az ışık LED'i"]
  BUCK --> S3["ESP32-S3FH4R2"]
  BUCK --> SUP["TPS3808G01: 2,88 V altı sıfırlar"] --> S3
  CHG -->|VSYS| HAP
  S3 <-->|"8 bit + SCCB"| CAM
  S3 -->|I2S| AMP
  MIC["MK1, MK2"] -->|I2S| S3
  KEY["READ, STOP"] --> S3
  KEY -->|"STOP 9–14,5 s: beslemeyi keser"| CHG
  S3 <-->|I2C| CHG
  S3 <-->|I2C| HAP["DRV2605L"] --> LRA["Z titreşim motoru"]
  S3 <-->|I2C| SNS["LIS2DW12, TMAG5273"]
  S3 -->|"MHF4 + esnek anten"| RF["Wi-Fi/BLE"]
```

## Güç ağacı

| Hat | Kaynak | Besledikleri | Açma/kapama | Tepe |
|---|---|---|---|---|
| CHARGE_5V | Beşik | BQ25628 | takılınca | giriş sınırı ≈0,50 A (R200) |
| VBAT | 2 hücre paralel | BQ25628 | - | 689 mA (izinli en kötü an) |
| VSYS (pil gerilimi) | BQ25628 | düşürücü, ses, titreşim, kamera LDO'ları, LED | sevk kipi; STOP uzun basış keser | - |
| 3V2 | TPS62840, R210 = 102 kΩ | işlemci, algılayıcılar, mikrofon | sürekli | 505 / 750 mA |
| CAM_2V8 (CAM_AVDD ferritten sonra) | TPS7A02 | kamera giriş/çıkış ve analog | CAM_PWR_EN | 98 mA (modül toplamı) |
| CAM_1V5 | TPS7A02 | kamera çekirdeği | CAM_2V8 açıldıktan sonra kendiliğinden (R404, C404) | |

- **Neden 3,2 V:** Alt sınırı işlemci koyar: en az 3,0 V ister. 3,0 V'a ayarlı düşürücü %1,5 sapmayla 2,955 V'a iner. Üst sınırı kameranın çıkışı koyar: işlemci "1" okumak için 0,75 × besleme ister. 3,2 V'ta bu en kötü 2,44 V'tur (pil zayıflarken düşürücü ayarı 30 mV yükselince 2,46 V); kamera 2,8 V hattında ≈2,48 V verir. Pay yalnız 0,02–0,05 V. 3,3 V'ta pay kalmaz. (Kameranın 2,48 V'u, veri sayfasındaki 1,8 V değerinden orantıyla bulundu; ilk kartta ölçülmeli.)
- **Gerilim denetçisi:** `U14` (TPS3808G01) hattı 2,88 V'ta (sıcaklık payıyla en kötü 2,75–3,01 V) sıfırlar. Sabit eşikli türler uymadı: G33'ün 3,07 V eşiği histerezisle hattın alt ucuna (3,15 V) taşar ve bileklik sıfırlamada kalabilir; G30 2,79 V ile geç kalır.
- **Donup kalırsa:** STOP 9,0–14,5 saniye basılı tutulunca şarj yongası bütün beslemeyi ≈0,4 s keser; yazılım gerekmez. Beşikteyken çalışmaz. Sevk kipinden STOP'a ≈1 s basınca çıkılır. `D2`, yonganın 5 V'a çekilen bacağını işlemciden ayırır. READ+STOP 3 s olan SOS bundan etkilenmez. STOP sıkışırsa bileklik ≈13 saniyede bir yeniden başlar.
- **Ses:** kazanç 3 dB (`R603` 100 kΩ, VSYS'e). 8 Ω hoparlörde en çok ≈0,41 W; hoparlörün azamisi 0,5 W, sürekli anması 0,3 W. Yazılımdaki tepe sınırı yine gerekir.
- **Şarj varsayılan kapalı.** Yonganın kendi başlangıç akımı (320 mA) bu pil için fazla. `R204` hücre seçilip profil onaylanana kadar takılmaz; `Q1` kapısı aşağı çekili.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [pinmap.json](pinmap.json) | 38 GPIO'nun hepsi; Rev B, Rev A'nın üst kümesidir (yazılım aynı bacakları kullanır) |
| [BOM.csv](BOM.csv) | Malzeme listesi. Üretici numarası yalnız kaynağı varsa yazılı (depodaki dosya ya da üretici belgesinin adresi), yoksa "seçilecek"; `durum` sütunu nedenini söyler |
| [parca-secimi.json](parca-secimi.json) | Seçilen ve elenen parçaların üretici belgesinden okunan değerleri; testler şartları buradan hesaplar |
| [kamera-fpc.svg](kamera-fpc.svg), [kamera-fpc.json](kamera-fpc.json) | Kamera FPC'sinin yolu, ölçüleri, çakışma hacimleri ve J4 eşlemesi |
| [electronics-budget.json](electronics-budget.json) | Alan, yükseklik, kütle, güç, tepe akım; kaynaklarıyla |
| [kicad/](kicad/) | KiCad 9 projesi: güç, işlemci, kamera, ses/dokunma sayfaları; 113 parça |
| [kicad/erc.json](kicad/erc.json) | ERC: 0 hata, 0 uyarı; KiCad bağlantı listesi 356 bacakta tasarımla aynı |

ERC yalnız bağlantı hatası arar. Devrenin çalıştığını göstermez. `MK1`/`MK2` taslak semboldür: mikrofon seçilmediği için numarasız ve ayak izsizdir. `U7`'nin (DRV2605L, DSBGA-9) bacakları TI SLOS854D ile doğrulandı.

### Bacak haritasındaki en önemli değişiklik

GPIO0 açılışta düşükse ESP32-S3 yazılım yükleme kipine girer. Bileklik sessizce ölü kalır ve görmeyen kullanıcı nedenini anlayamaz. Bu yüzden GPIO0, 45 ve 46'ya hattı düşük tutabilecek hiçbir şey bağlanmaz:

- v63'te READ tuşu GPIO0'daydı; GPIO15'e alındı.
- İlk taslakta GPIO0'a I2C saati konmuştu. I2C'ye bağlı bir yonga saati düşük tutabilir; saat GPIO11'e alındı.
- GPIO0'da artık hoparlör verisi (I2S_DOUT) var. Ucunda yalnız yükseltecin girişi durur, 10 kΩ ile yukarı çekilidir. Servis pedi TP5 de bu hatta.

Bir test bu üç bacağa tuş, I2C ya da kesme hattı bağlanmasını engeller.

## Seçilen parçalar

22 Aralık 2026'da masa başında, üretici belgelerinden seçildi. Parça alınmadı ve denenmedi; belgelerin kopyası depoda yok, stok ve fiyat bakılmadı. Adresler ve belge bölümleri [BOM.csv](BOM.csv), sayılar [parca-secimi.json](parca-secimi.json) içinde.

| Yer | Parça | Şart → okunan ya da hesaplanan |
|---|---|---|
| `Q1`, `Q2` | DMN2300UFB4-7B | 3,2 V kapıyla açılmalı → en çok 0,24 Ω @ 2,5 V; sızıntı ≤ 1 µA |
| `D2` | BAT54LP-7 | ≤ 0,3 V @ 0,3 mA → en çok ≈0,28 V (25 °C, iki değer arasından hesap) |
| `D1` | TPD1E10B06DPYR | BQ25628 girişi: 18 V önerilen, 26 V mutlak → 5 A darbede 14 V |
| `Y1` + `C108`, `C109` | ECS-400-10-37B2-CKY-TR + 15 pF | 10 pF yük → 15/2 + 2,5 pF kart payı (**varsayım**) |
| `FB400` | BLM03AX241SN1D | ≤ 0,5 Ω → en çok 0,43 Ω |
| `C401`, `C403` (1 µF) | CL05A105KA5NQN, 25 V | TPS7A02 etkin ≥ 0,5 µF → 0,60 ve 0,71 µF |
| `C211` (4,7 µF) | CL05A475MO5NUN, 16 V | TPS62840 girişi etkin ≥ 1 µF → 1,47 µF |
| `C210` (22 µF) | CL10A226MP8NUN | TPS62840 çıkışı etkin 3–40 µF → 7,3 µF; 3,2 V hattının tamamı en çok ≈33 µF |
| `LED1` + `R800` | Cree JB2016 (4000 K) + CRCW040222R0FKEDHP | kesme gerilimindeki pilde ≤ 40 mA → 40 mA; dolu pilde ≈61 mA |
| 0201 dirençler (33) | Vishay CRCW0201, ±%1; örnek 10 kΩ: CRCW020110K0FKED | sınır 0,05 W ve 30 V → hesapta en çok 0,022 W ve 5,5 V |
| `R111`, `R112` | CRCW0201360KFKED, CRCW020159K0FKED | sıfırlama eşiği, sıcaklık payıyla 2,75–3,01 V → hattın en düşüğü 3,15 V |
| `J5` | I-PEX 20449-001E-03 | takılı yükseklik ≤ 1,4 mm → 1,2 mm (20611-001R fişiyle) |

Kondansatör sayıları en kötü durumdur: DC öngerilimdeki tipik eğri, üretim payı ve X5R'nin %15 sıcaklık payı birlikte.

**Uymayanlar:**

- **`M1` için yazılı yuvadan (Ø7 × 2,0 mm) yalnız fırçalı VC0720B001F geçiyor**; keskin Z ekseni tıkını vermez, kalkışta 120 mA çeker (yazılımdaki yük sırası 90 mA sayar). Ama Rev A'da motorun altında modem yok ve üstünde 4,8 mm boş: Z ekseni LRA Vybronics VG0625001U (Ø6 × 2,6 mm, en çok 90 mA) 7 bedende sığıyor (23 Aralık). Numunesi [sipariş listesinde](SIPARIS_LISTESI.md); seçim ekibin.
- **Eski 10 V'luk 1 µF** kamera beslemesinde 0,41 µF'a iner; şemada 25 V yapıldı. 4,7 µF 16 V, 10 µF (0603) 25 V, `C210` 10 V oldu.
- **`R403` 47 kΩ:** seçilen kondansatörün paylarıyla kamera sıfırlaması en kötü 11,2 ms'de kalkıyordu, 14,4 ms gerekiyor. 68 kΩ yapıldı (16,2 ms). Kamera ≈30 ms geç açılır.
- **LED yuvası:** çizimdeki "2835/3014" yazısı yanlıştı; ikisi de 2,6 × 2,8 mm yuvaya girmez, seçilen 2016 kılıfı girer. Çizimdeki yazı 22 Aralık'ta 2016 olarak düzeltildi; geometri değişmedi.
- **`J1` ve `SW1`/`SW2`** bugünkü gövdeye uymuyor: [Gövdeyle birlikte seçilecekler](#gövdeyle-birlikte-seçilecekler).

**Dikkat:** `D1` yüzünden beşik kaynağı 5,5 V'u aşmamalı. `D2`'nin sıcaktaki sızıntısı 75 °C'ye kadar STOP hattını bozmaz; 85 °C'de ve boş pilde sevk kipinde tuş basılı sanılabilir. `R109` için Espressif ilk değer olarak 24 nH önerir; kartta ölçülecek. `J5`'in yerel ayak izi Rev. 22 çizimden, okunan çizim Rev. 21: iki pedin iç ucu 0,25 ve 0,15 mm farklı, teyit edilmeli.

**Açık:** `J1`, `SW1`/`SW2`, `MAG1` (gövde değişikliği ve baskıyla birlikte), `ANT1` ve uyum parçaları (yer çizilip ölçülünce), `MK1`/`MK2`, `BT1`/`BT2`, `PCB1`, `FLEX1`.

### Gövdeyle birlikte seçilecekler

Üçü de çizim hesabıdır; parça alınmadı, baskıda denenmedi. Adayların bütün değerleri ve adresleri: [parca-secimi.json](parca-secimi.json), `govdeyle_secilecek`.

**`J1` şarj yayı: UYMUYOR.** Kart düz, taban eğri. Kart altı ile gömülü pedin iç ucu arası bu yüzden iki farklı boydur:

| | 3XS | XXS | XS | S | M | L | XL |
|---|---|---|---|---|---|---|---|
| Orta temas (+5 V) | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 | 1,60 |
| Yan temaslar (GND) | 2,08 | 2,04 | 1,99 | 1,94 | 1,89 | 1,87 | 1,84 |

L ve XL'deki ek yeri kayması bu boyu değiştirmez.

| Harwin | Serbest, mm | Çalışma, mm | Kuvvet | Akım | Orta | Yan |
|---|---|---|---|---|---|---|
| S7271-45R | 2,0 | 1,40–1,70 | ≥ 0,39 N | 1 A | uyar | uymaz |
| S7141-45R | 2,5 | 1,40–1,90 | ≥ 0,49 N | 1 A | uyar | yalnız M, L, XL |
| S7071-46R | 2,5 | 1,80–2,10 | ≥ 1,2 N | 5 A | uymaz | uyar |
| S7081-42R | 2,3 | 1,70–2,10 | ≥ 1,2 N | 4 A | uymaz | uyar |
| P70-5000045R (pogo) | 2,4 | 1,85–2,00 | 0,68 ± 0,19 N | 1 A | 0,25 mm uzun | XS, S, M, L |

- İki ayrı tip kullanmak da çözmez: yanlara uyan yaylar (S7071, S7081) kartta ayrılan yere sığmaz.
- **Öneri:** üç ped gövdesinin iç ucunu her bedende kart altından 1,55 mm'ye (z = 1,05) düz kesmek. Gövdeler 0,05–0,53 mm uzar, taban incelmez, üç temas da S7271-45R olur ve ±0,15 mm pay kalır. Bu pay kartın yüksekliğine bağlıdır; kartı tutan parçalar [denemede çizildi](../../mechanical/v84-hissedilmez/kart-tutucu-denemesi/README.md), üç yay kartı en az 1,2 N ile yukarı iter.
- **Kartta yeri artık ayrıldı** ([yerleşim denemesi](yerlesim-denemesi/README.md)). Üretici çizimine göre gövde 3,50 × 1,50 mm'dir; bu sayfada önce yazan 2,95 × 1,5 mm yalnız lehim pediydi. Değme noktası gövdenin ortasında değil, bir ucundan 0,92 mm içeridedir.
- Tabandaki yan pedler bileğin yayına dik durur; iç uçları bedene göre x = ±5,12–5,29 mm'ye düşer. Yan yaylar bu yüzden ±5,20'ye, üçü birden 0,15 mm dirsek tarafına kondu (orta yay nabız körüğüne girmesin). Değme noktası ped ucunun ortasından çizim ölçüsüyle en çok 0,17 mm, üreticinin ±0,20 mm payıyla ≈0,32 mm sapar; ucun çapı 1,2 mm.
- **Gövdede kalan iş:** ped uçlarını z = 1,05'te düz kesmek. Yapılmadan yan yaylar küçük bedenlerde değmez, büyüklerde yeterli kuvvetle basmaz. Kesim ayrı bir dosyada çizildi ve yedi bedende ölçüldü: [ped-ucu-denemesi](../../mechanical/v84-hissedilmez/ped-ucu-denemesi/README.md).

**`SW1`/`SW2` kubbe: UYMUYOR.** Tuş yığını 0,60 mm. Paslanmaz destek 0,15, esnek devre 0,12 (**varsayım**) alınca kubbeye 0,33 mm kalır.

| Snaptron | Kuvvet | Çap | Yükseklik | Strok | Ömür | Eksik |
|---|---|---|---|---|---|---|
| F06300 | 300 ± 30 g (en az 2,6 N) | 6 mm | 0,43 mm | yazmıyor | 10 000 | 0,10 mm |
| F07320 | 320 ± 30 g (en az 2,8 N) | 7 mm | 0,46 mm | 0,38 mm (DigiKey) | 5 000 000 | 0,13 mm |

- **Öneri:** `STACK_T` 0,60 → 0,75 mm ve F07320. Yığının altında, şişme payı düşülmüş hücreye bugün en az 0,28 mm var (L); 0,13 mm kalır. OpenSCAD'de 0,75 mm'lik yığın 7 bedende hücreye, karta ve gövdeye girmiyor; denetim için 0,92 mm yapılınca L'de hücreye giriyor.
- F06300'ün 10 000 basış ömrü günlük tuş için az. Üreticinin sitesi okunamadı; değerler dağıtıcıdaki kayıttan.

**`MAG1` kapak mıknatısı: öneri Ø5 × 0,5 mm, N52, eksenel** (örnek: [JCN52-DSC5-05](https://www.jc-magnetics.com/Magnet-N52-5mm-05mm-Discs)). Hesap; kapak baskısında denenmeli.

| Boy | Açık | Kapalı | Farkın yarısı | En kötü hata | |
|---|---|---|---|---|---|
| Ø3 × 0,5 | 1,0 mT | 0,3 mT | 0,35 mT | 0,61 mT | yetmez |
| Ø4 × 0,5 | 1,7 mT | 0,5 mT | 0,57 mT | 0,64 mT | yetmez |
| **Ø5 × 0,5** | 2,4 mT | 0,8 mT | 0,80 mT | 0,68 mT | yeter |

- Mıknatıs kapağın iç yüzünde, üst kenara dayalı. Alan `TMAG5273`'ün ±40 mT aralığının çok altındadır; sınırı aralık değil kayma ve gürültü koyar.
- **Eşik sabit yazılamaz:** algılayıcının kayıklığı ±1 mT'ya, duyarlık hatası ±%20'ye çıkar. Her saatte açık ve kapalı konum bir kez öğretilmeli, 32 örnek ortalanmalı.
- `U9`'un 1. bacak ucu dirsek tarafına bakmalı. Ters dizilirse fark 0,61 mT'ya iner, en kötü hatanın (0,66 mT) altında kalır.
- Hoparlörün ve titreşim motorunun mıknatısı hesapta yok. Cep çizili değil; 5,4 mm'lik kapakta iki yanda 0,2 mm duvar kalır.

## Kamera FPC yönü

![Kamera FPC'sinin kesiti, üstten görünüşü ve düz açınımı](kamera-fpc.svg)

**FPC bu gövdeye sığıyor ve J4'e tek yönde giriyor: açık temaslar karttan uzağa, tabana bakar; ped n = kamera n.** 1. bacak STOP tuşu tarafındadır. Önceki şema tersini (ped n = kamera 25 − n) varsayıyordu; bu yolda modülü ters beslerdi. Şema düzeltildi.

Hesap: [v84_camera_flex.py](../../scripts/hardware/v84_camera_flex.py), kayıt: [kamera-fpc.json](kamera-fpc.json). Hepsi çizim hesabıdır; FPC üretilmedi, bir şey ölçülmedi.

| | Değer | Dayanak |
|---|---|---|
| Yol | Modülün tavana bakan kenarından çıkar, geri kıvrılır, kart kenarı ile modülün arasından iner, J4'e girer | v84 çizimi, [placement-revA.json](placement-revA.json) |
| Boy, modül kenarından uca | 11,05 mm | hesap |
| 1. kıvrım | 204°, iç yarıçap 0,72 mm, temas yüzü içte | yarıçap = 6 × kalınlık: [Minco kılavuzu](https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf) s. 26, tek katman ve sabit kıvrım |
| 2. kıvrım | 164°, iç yarıçap 0,72 mm, temas yüzü dışta | aynı |
| Kalınlık | 0,12 mm, tek katman | **varsayım** |
| Kenarda kıvrılmayan bölge | 0,5 mm | **varsayım** |
| Genişlik | boyun 6,0 mm; uç 12,5 mm, 0,995 mm yana kayık | modül; Molex SD-503480-001 |
| En dar aralık | modülün arkasına 0,20 mm, kart kenarına 0,29 mm | hesap; kuralımız 0,2 mm |
| Çakışma hacmi | 7 bedende 0,000 mm³; FPC her yandan 0,2 mm kalınlaştırılınca da 0,000 | OpenSCAD |

**Yön neden tek anlamlı:** Öteki yollar sığmıyor.

- Modülün alt kenarından çıkış: köşe tabana değiyor; kıvrım tabana 1,36 mm girer.
- J4'ün ağzı dirseğe bakarsa: FPC kartın altında 180° dönmeli, 0,48 mm yer eksik.
- Yan kenardan çıkış ve çapraz katlama incelenmedi; siparişte istenmez.

**Yerleşim değişti, gövde değişmedi.** Önceki dizilişte FPC sığmıyordu: `C600` ve bir pil pedi grubu (`J2-J3`) kıvrımın yerindeydi (0,51 mm³; `C600`'ün seçilen parçasının yüksekliğiyle). En küçük düzeltme yapıldı: 108 parçanın 7'si oynadı, `J4` 0,5 mm içeri alındı. Kondansatörler seçilince 0,70 mm yüksek üçü (`C113`, `C205`, `C211`) nabız adası bölgesinin dışındaki 0402 yerleriyle takas edildi; yer sayısı ve koordinatlar aynı.

**Rev B'de bu yol kapalı:** nRF9151 kart kenarına kadar uzanıyor. Kamera bağlanabilsin diye 2,0 mm geri çekilmeli.

### Engelin kapanan ve kalan kısmı

Kapandı: yol, yön, bacak eşlemesi ve boy çizildi. Kapanmadı:

1. **Satıcı çizimi yok.** Çıkış kenarı, temas yüzü ve bacak sırası bizim sipariş şartımızdır, satıcı onayı değildir. Bunlardan biri farklı gelirse eşleme de değişir; test bunu gösterir.
2. **Kalınlık ve bükme sınırı satıcıdan gelmeli.** Bu yola en çok 0,14 mm kalınlık sığar. İki katmanlı FPC (12 × kalınlık) sığmaz.
3. **Üretim payları hesapta yok.** 0,20 mm aralık; kart, modül ve yapıştırma sapmalarıyla azalabilir.
4. **İletkenler ikinci kıvrımda açılıyor** (0,2 mm adımdan 0,5 mm adıma). Bakırın kıvrım çizgisine dik geçmesi istenir; satıcı değerlendirmeli.
5. **Montaj denenmedi:** kıvrımın nasıl tutulacağı ve `J4` mandalının (açıkken 1,87 mm) nasıl kapanacağı.

`J4` iki yüzden temaslıdır: yanlış yönde de takılır ve değer. O zaman 1,5 V modülün toprak bacağına, kart toprağı modülün 1,5 V bacağına gider; modül büyük olasılıkla bozulur.

- **Standart sıra iki yönde güvenli yapılamaz:** 10. bacak 1,5 V, onun aynası 15. bacak topraktır. Düzeltmek ≥ 12 seçim direnci ister; kartta yer yok.
- **Öneri:** Besleme ve toprak bacakları simetrik bir sıra istenirse yanlış yön hiçbir şeyi bozmaz: GND 2 ve 23, 2,8 V 4 ve 21, 1,5 V 5 ve 20, SDA/SCL 3 ve 22, RESET 24 (ped 1 ve 24 birlikte bağlanır). Kalan sinyallerin yerini ESP32-S3 yazılımla değiştirebilir. Tam sıra [pinmap.json](pinmap.json) içinde, `kamera_fpc.onerilen_modul_sirasi`. Kabul edilirse şema da değişir.

### Satıcıya istek listesi (gönderilmedi)

Yurt dışı satıcı için İngilizce yazıldı. Çizimin C görünüşü eklenir.

```text
Custom OV3660 camera module with 24-pin FPC. Please confirm each line, or mark the deviation on your drawing.

 1. Module body, lens and rear stiffener included: 6.0 x 6.0 x 4.4 mm max.
 2. The FPC leaves one edge of the module, straight, 0.30 mm in front of the rear face.
 3. Exposed contacts are on the side opposite to the lens. The stiffener is on the lens side.
 4. Looking at the exposed contacts with the tail pointing down: pin 1 is on the right, pin 24 on the left.
 5. Pin order: 1 NC, 2 AGND, 3 SDA, 4 AVDD, 5 SCL, 6 RESET, 7 VSYNC, 8 PWDN, 9 HREF, 10 DVDD, 11 DOVDD, 12 D7,
    13 XCLK, 14 D6, 15 DGND, 16 D5, 17 PCLK, 18 D4, 19 D0, 20 D3, 21 D1, 22 D2, 23 NC, 24 NC.
    Can you also offer a custom order, with power and ground on mirrored pins?
 6. Length from module edge to tail end: 11.05 mm. Neck width 6.0 mm. Tail width 12.5 +/- 0.05 mm.
    The tail centre is shifted 0.995 mm towards the pin 24 side.
 7. Two static bends, made once at assembly, inner radius 0.72 mm:
    204 deg, starting 0.5 mm from the module edge, contact side inside;
    164 deg, starting 5.25 mm from the module edge, contact side outside.
 8. One copper layer in the bend zones, total thickness 0.12 mm or less, no vias and no plating there.
    Please state your minimum static bend radius, the no-bend zones and the thickness tolerance.
 9. Tail for Molex 503480-2400: 0.5 mm pitch, finger width 0.35 +/- 0.03 mm, exposed length 2.0 mm min,
    polyimide stiffener 3.0 mm min, total thickness 0.30 +/- 0.05 mm, corner radius 0.3 mm,
    gold 0.1 um min over nickel 1-5 um.
10. Supplies: DOVDD 2.8 V, AVDD 2.8 V, DVDD 1.5 V. Please state the current of each rail.
11. Please state the available lenses (field of view, focus distance) and which image edge faces the FPC.
12. Please send a dimensioned drawing with a revision number, showing the contact side and pin 1,
    the minimum order quantity and the sample lead time.
```

## Yazılımın uyması gerekenler

1. **Eşzamanlı yük:** kamera/LED, hoparlör ve titreşimden yalnız biri Wi-Fi gönderirken çalışır (kod: `PowerGate`, [RevAPower.h](../../firmware/system/RevAPower.h); bilgisayarda sınandı, kartta denenmedi. `LoadArbiter.h` v63 pili içindir).
2. **Pil kesme:** boştaki pil 3,66 V altındaysa okuma ve Wi-Fi başlatılmaz. Bileklik Wi-Fi kapalıyken nedenini söyler; bu, 3,40 V'a kadar güvenlidir (hesap: soğuk 0,60 Ω hücrede 3,365 V gerekir). SOS her pilde denenir; 3,55 V altında işlemci gönderirken sıfırlanabilir, onun için SOS önce kalıcı belleğe yazılır ve açılışta yeniden gönderilir (`keepSos` / `resumeSos`, [PocRuntime.h](../../firmware/poc/PocRuntime.h); bilgisayarda sınandı).
3. **Kamerayı açma:** `CAM_PWR_EN` = 1 → en az 2 ms sonra `CAM_PWDN` = 1 → `CAM_PWR_EN`'den en az 15 ms sonra `CAM_PWDN` = 0 ve saat → en az 110 ms sonra ilk SCCB erişimi. Donanım 2,8 V'tan sonra 1,5 V'u ve RESET'i kendisi sıralar. (22 Aralık'a kadar 80 ms yazıyordu; `R403` büyüyünce uzadı.)
4. **Kamerayı kapatma:** önce saat durur, kameraya giden bütün çıkışlar düşük ya da yüksek empedans olur, sonra `CAM_PWR_EN` = 0. Yeniden açmadan önce en az 220 ms beklenir (RESET kondansatörü boşalır; eski değer 150 ms).
5. **Bacak haritası:** I2C saati GPIO11, hoparlör verisi GPIO0.
6. **Ses:** 3 dB kazançla tepe sınırı korunur.

Süreler OV3660 veri sayfası bölüm 2.4.2 ve kartın RC değerlerinden hesaplandı; denenmedi.

## Mikrofon: karar bekliyor

v84 çizimi üstten portlu mikrofon ister ve 2,65 × 3,5 × 1,1 mm yer ayırır. Bu yere giren I2S parça bulunamadı.

| | A. PDM parça | B. I2S parça |
|---|---|---|
| Aday | MEMSensing MSM261D3526H1CPM | MEMSensing MSM261S4030H0R |
| Boy (veri sayfası) | 3,5 × 2,65 × 0,94 mm, üstten portlu | 4,0 × 3,0 × 1,25 mm, üstten portlu |
| Gövde | Çizimdeki yere girer | Yatak, bot ve kart kenarı değişir: 0,5 mm uzun, 0,35 mm geniş, 0,15 mm yüksek |
| Bacak | Saat GPIO43'e, veri GPIO14'e. GPIO43 bugün günlük ucu: TP4 kalkar, günlük USB'den okunur. ROM açılışta bu bacağa yazar | Bugünkü şema aynen |
| Yazılım | ESP32-S3 PDM girişi yalnız I2S0'da; hoparlör I2S1'e geçer. Denenmedi | Bugünkü yol |
| Akım (tipik, mikrofon başına) | 0,67 mA (2,4 MHz), 0,29 mA (768 kHz) | 0,75 mA |

Öneri: gövdeyi değiştirmediği için A; önce geliştirme kartında denenmeli. Stok ve fiyat bakılmadı. İkisinin de yatağı ve ses yolu ölçülmedi.

## v84 çiziminde bulunanlar

Gövde çizimi (SCAD) değiştirilmedi. Yerleşimden (G2) önce çözülmeli:

1. **Mikrofon yönü.** Çizimde mikrofonlar kartın üstünde ve sesi üstten alıyor. [MemsMicProfile.h](../../firmware/sensors/MemsMicProfile.h) içindeki ICS-43434 ise alttan portlu: KiCad ayak izinde kart deliği var. Seçenekler: [Mikrofon](#mikrofon-karar-bekliyor).
2. **Kamera konnektörü ve FPC'si** çizimde yok. Konnektör (14,59 mm) üst yüzün uzak kenarına sığmıyor (mikrofon ile Hall arası 11,3 mm), alt yüze sığıyor. FPC'nin yolu [ayrı çizildi](#kamera-fpc-yönü).
3. **Hiç çizilmeyenler:** antenler, kristal, güç yongası ve bobinleri, düşürücü, ses yükselteci, titreşim sürücüsü, ivmeölçer, pil koruma devresi, bütün pasifler, esnek devreler.
4. `TMAG5273` gövdesi kart kenarını 0,15 mm aşıyor. Kaydırarak düzelmez: nRF9151 ile kenar arasında 2,75 mm var, parça 2,80 mm. nRF9151 Rev A'da olmadığı için Rev A yerleşiminde parça kartın içindedir; çizim, nRF9151 çıkarılınca düzelir. İki mikrofon da kart kenarına sıfır.
5. nRF9151 ile komşu gövdeler arasında 0,1 mm var; avluları çakışıyor. Kart kenarında kameranın FPC'sine de yer bırakmıyor.
6. **Pil koruma devresi:** hücre 30,4 mm, gövdenin içi 33 mm. Koruma kartına kalan yer dar; kapasite düşebilir.
7. **Tek NTC girişi:** şarj yongası iki hücreden yalnız birinin sıcaklığını izliyor.

## Bağımsız inceleme, 21 Aralık

Şemayı ikinci bir yapay zekâ oturumu inceledi. **İnsan incelemesi hâlâ gerekli.** Her bulgu, uygulanmadan önce üretici belgesinden denetlendi.

| Bulgu | Sonuç |
|---|---|
| K1. Kamera FPC yönü belirsiz | Doğru. 22 Aralık: yol çizildi; temaslar karttan uzağa bakıyor, şemanın eşlemesi tersti ve düzeltildi. SİPARİŞ ENGELİ satıcı çizimi görülene kadar sürüyor. Ayrıntı farkı: yanlış yönde kartın üstünde doğrudan kısa devre değil, modülün ters beslenmesi olur; sonuç aynı derecede ağır |
| Ö1. 3,0 V hattı işlemcinin altına iner | Doğru. 3,2 V yapıldı (102 kΩ), hat adı 3V2 |
| Ö2. Tepe hesabında dirençler düşük, kamera yanlış hatta | Doğru. Düzeltildi; sonuç **FAIL**, üç koşulla PASS. 22 Aralık: `L100`'ün direnci de eklendi; 3,60 V kesme yetmedi, 3,66 V oldu |
| Ö3. GPIO0'da I2C saati | Doğru. Hoparlör verisiyle değiştirildi, 10 kΩ eklendi |
| Ö4. Wi-Fi bekleme süresi tek sayı | Doğru. 63 saat kaldırıldı: bugünkü yazılımla 9 saat, ESP-IDF ile 77 saat (hesap) |
| Ö5. Yükselteç kazancı yanlış | Doğru. 12 dB'ye bağlıydı; 3 dB yapıldı. "6 dB" yazan ayak izi adı düzeltildi |
| Ö6. Kamera besleme sırası | Doğru. 1,5 V artık 2,8 V'tan RC ile gecikir |
| Ö7. Gerilim denetçisi ve donanım sıfırlaması yok | Doğru. TPS3808G01 ve STOP uzun basış eklendi. QON doğrudan tuşa, işlemci diyotla bağlandı: tersi, sevk kipini kendiliğinden bozardı |
| Küçükler | VDD_SPI 100 nF, `L100` iki yanı, VDDA 1 µF, I2S_DIN 100 kΩ, analog ferrit + 1 µF, LOG_TXD 499 Ω eklendi. CAM_RESET_N'e 1 µF kondu; 10 kΩ ile sıfırlama erken kalkacağı için direnç 47 kΩ yapıldı; 22 Aralık'ta seçilen kondansatörün payları hesaba girince 68 kΩ oldu |
| DRV2605L sembolü | TI bacak tablosuyla gerçek sembol (DSBGA-9; VSSOP-10 iki kat yer ister) |
| Mikrofon | Karar bekliyor |
| Kasa denetiminde kart boyu 24,2 mm yazıyor | Doğru. Çizimdeki 24,4 mm yapıldı (kütle 0,756 g). 7 beden yeniden denetlendi: hepsi PASS, geometri aynı |
| `TMAG5273` kart kenarını 0,15 mm aşıyor | Doğru, ama kaydırarak düzelmiyor; çizim değiştirilmedi. Nedeni [yukarıda](#v84-çiziminde-bulunanlar), 4. madde |

## Yeniden üretme

```sh
P=.tools/placement-python/bin/python
$P scripts/hardware/v84_electronics_budget.py            # bütçe; --check yazmadan karşılaştırır, --place dizer
$P scripts/hardware/v84_camera_flex.py                   # kamera FPC'si; --check, --collide (openscad PATH'te olmalı)
$P scripts/hardware/v84_rev_a_schematic.py               # şema; --check, --erc (kicad-cli PATH'te olmalı)
$P -W error -m unittest tests/placement/v84_electronics_budget_test.py tests/placement/v84_pinmap_test.py tests/placement/v84_camera_flex_test.py
```

Şema değişince `--erc` yeniden koşulmalı; test eski ERC kaydını reddeder. Gövde, yerleşim ya da FPC yolu değişince `--collide` yeniden koşulmalı.

## Sonraki adımlar

1. [İstek listesini](#satıcıya-istek-listesi-gönderilmedi) kamera modülü satıcısına göndermek ve gelen çizimi [kamera-fpc.svg](kamera-fpc.svg) ile karşılaştırmak. FPC'yi önce kâğıttan kesip v84 baskısında denemek.
2. Kalan seçimler: mikrofon, hücre, anten (uyum parçaları `C110`, `C111`, `L101` ile), titreşim motoru kararı ve [gövdeyle birlikte seçilecekler](#gövdeyle-birlikte-seçilecekler). Seçilenlerin veri sayfaları depoya. Şemanın insan incelemesi.
3. ESP32-S3 geliştirme kartıyla akım ölçümü: derin uyku, Wi-Fi bağlanma, gönderme, hoparlör. Güç tablosundaki aralığı bu daraltır.
4. Kart yerleşimi. [İlk deneme](yerlesim-denemesi/README.md) izlerin 6 katta sığdığını gösterdi. Pil hattı besleme düzleminden geçiyor, düşüm 21 mV. Üç şarj yayının gerçek yeri ayrıldı. Yerleşim üretici kurallarıyla karşılaştırıldı; anten hattı artık üst katmanda ve geçişsiz, düşürücü girişi, kristal ve şarj yongasının büyük kondansatörü [gerçek kartta düzeltilecek](yerlesim-denemesi/README.md#üretici-kurallarıyla-karşılaştırma). Sırada: kesme gerilimini 3,70 V yapma kararı (3,05 V hedefi için), denemeleri hazır olan ped ucu kesiminin ve kart tutucularının gövdeye işlenmesi, dört geçici kılıfın gerçeği ve anten izinin üreticinin katman dizilimiyle yeniden hesaplanması. Kart, ölçülen 26 gövde parçasının hiçbiriyle çakışmıyor (7 beden).
