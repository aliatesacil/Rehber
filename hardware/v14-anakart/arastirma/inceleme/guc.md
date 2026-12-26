# Güç katı: şema incelemesi (v14)

25 Aralık 2026. Bakılan sürüm: `design.json` 02:37. Kart yok; hiçbir şey ölçülmedi. Sayılar belgeden ya da benim hesabımdandır.
Hesaplar `guc_calisma/hesap.py` ile yeniden üretilir, çıktısı `guc_calisma/hesap.txt`.

Kaynak kısaltmaları (sayfalar PDF sayfasıdır):
- **B**: BQ24075 SLUS810N. **T**: TPS63802 SLVSEU9D. **R**: TPS3422 SBVS211B
- **W**: ESP32-S3-WROOM-1 v1.8. **J**: Jauch LP503030JU v1.0 pil belgesi (aday pil)
- **A**: AO3401A Rev 3.1. **D**: DW01-G Rev 1.0 (pil koruma yongası örneği)

## Sonuç

- Kartı çalışmaz yapan hata bulmadım. Bacaklar, kipler ve yönler belgelere uyuyor.
- Üç bulgu var. Üçü de kart çizimini değiştirmeden düzelir: bir kondansatör, bir NTC ve yazılım kuralları.
- Uykuda hesaplanan akım ≈58 µA (eski not ≈33 µA diyordu). Pil için sorun değil.

## Bulgular

### GUC-1 (güvenilmez): C4 gerilim altında TI'ın istediği sığanın altına iniyor

- U3'ün girişi en az **4 µF etkin** sığa ister, anması 5 µF (T s.5). Kondansatör uca olabildiğince yakın olmalı (T s.19).
- C4 = CL10A106KP8NNNC (10 µF 10 V 0603). Gerilim altında sığası düşer. Üreticinin eğrisi, tipik değer:

| VSYS | C4 bugün | ±%10 toleransın altı | C4 = 22 µF 6,3 V olursa | −%20 toleransla |
|---|---|---|---|---|
| 3,7 V | 3,9 µF | 3,6 | 8,7 µF | 7,0 |
| 4,2 V | **3,5 µF** | 3,1 | 7,7 µF | 6,2 |
| 5,0 V (istasyon) | **2,8 µF** | 2,5 | 6,3 µF | 5,0 |

- Aynı hattaki C3 ve C40 yetişmez: aday kartta U3'ten 14,9 ve 13,1 mm uzaktalar.
- Etkisi: girişte daha çok dalgalanma, yük değişince daha kötü davranış. Büyük olasılıkla çalışır, ama üreticinin şartı sağlanmıyor.
- **Öneri:** C4'ü CL10A226MQ8NRNC yapın (22 µF 6,3 V, C59461). Listede zaten var (C5), kılıf aynı 0603. VSYS'in anma toplamı 42 µF olur; BQ24075 OUT ucunda 47 µF'a izin verir (B s.8).
- `bom/pasif.json` da aynı şeyi söylüyordu; ben üreticinin eğrisinden ayrıca doğruladım.

### GUC-2 (güvenilmez): tepe akım aday pilin sınırını geçiyor

- Aday pil: en çok boşalma akımı **430 mA**. Koruma kartı **1,0–2,6 A** arasında keser (J s.2). Belgede darbe sınırı yok.
- Kartta pil akımını sınırlayan bir şey yok.
- Pilden çekilen akım (verim %92 varsayımı; Wi-Fi 355 mA W s.28, kamera 177 mA ve odak 100 mA kamera okumasından, motor 80 mA varsayım):

| Aynı anda çalışan | pil 4,2 V | 3,7 V | 3,3 V |
|---|---|---|---|
| Wi-Fi gönderme | 0,34 A | 0,39 A | 0,43 A |
| Wi-Fi + kamera | 0,49 A | 0,55 A | **0,62 A** |
| Wi-Fi + kamera + odak | 0,57 A | 0,65 A | **0,73 A** |
| hepsi (ses 0,77 W, motor, ışık) | 0,86 A | 0,97 A | **1,09 A** |
| hepsi, sesin tepe anı | 1,06 A | 1,20 A | 1,35 A |

- 355 mA, 20,5 dBm içindir. Bugünkü yazılım 13 dBm kullanıyor (`RehberPoc.ino:266`). O güçteki akım belgede yok, daha düşüktür.
- Koruma ≈10 ms'lik aşımda keser (D s.7). Yani sesin kısa tepeleri değil, her şeyin birlikte çalışması tehlikelidir.
- **Kesilirse saat kendiliğinden açılmayabilir.** DW01 tipi koruma, uçlardaki direnç 500 kΩ'u geçince açılır (D s.8). Bu kartta yalnız R8 + R9 = 320 kΩ. TI BQ2970 tipi büyük olasılıkla açılır (SLUSBU9I s.17). Jauch hangi yongayı kullandığını yazmıyor.
- İstasyona konunca açılır: BQ24075 korumayı kapatmak için ön şarj akımı verir (B s.27).
- **Öneri:**
  1. Yazılımda kamera, Wi-Fi gönderme, ses ve motor üst üste bindirilmesin. Kare belleğe alınınca kamera kapansın, sonra gönderilsin. 13 dBm korunsun.
  2. Pil seçilince koruma akımı kasaya konmadan masada ölçülsün. Eski aramada bu boyda 1C'nin üstünü yayımlayan pil bulunamamıştı (`parca/parca-secimi.json`).
  3. Kullanım kılavuzuna: "Saat kapanır ve açılmazsa istasyona koyun."

### GUC-3 (güvenilmez): şarj, aday pilin sıcaklık sınırlarını aşıyor

- Aday pil: 0–15 °C'de en çok 0,2C (90 mA), 15–45 °C'de en çok 1C. 45 °C'nin üstünde şarj yok (J s.2).
- Kart: 189 mA (168–210) ile, sıcaklık aralığının tamamında aynı akım (R4, B s.13).
- Durma noktaları (75 µA, 0,30 V ve 2,10 V, B s.13):

| TH1'e takılan NTC | soğukta durma | sıcakta durma |
|---|---|---|
| Bugünkü, B = 3380 | 0 °C (−2…+2) | **51 °C (47…56)** |
| B = 3900, örnek NCU15XV103E60RC (aynı 0402) | 3 °C (1…5) | 47 °C (44…51) |
| B = 4300 | 5 °C (4…7) | 45 °C (42…49) |

- Sonuç: 0–15 °C'de sınırın 2,1 katı, 45 °C'nin üstünde yasak bölge.
- Yazılım şarjı durduramaz: CE ve EN2 doğrudan GND'de. Yalnız EN1 (DOCK, GPIO7) elde.
- **Öneri (kart çizimi değişmez):**
  1. TH1'i B değeri daha yüksek bir 10k NTC yapın.
  2. 15 °C'nin altında yazılım GPIO7'yi düşük sürsün: EN1 = EN2 = 0 girişi 90–100 mA ile sınırlar (B s.9, s.12). R1'den yalnız 0,5 mA akar. DOCK'u okumak için arada bırakılır.
  3. Sıcaklık hareket algılayıcısından okunabilir, ama ±15 °C kayması olabilir (LSM6DS3TR-C Rev 3, Toff); tek noktadan ayar ister.
  4. Seçilen pilin belgesi 0–45 °C'de ≥0,5C'ye izin veriyorsa 2. madde gerekmez.
- **26 Aralık 2026'da değişti:** TH1 boş kalır, pile yapıştırılan 10k NTC (aynı parça, B 4250 K, iki telle) J2'ye bağlanır ([README](../../README.md#tel-tablosu)). Aşağıdaki satır eski düzen içindir.
- Pilin kendi NTC'si takılırsa TH1 sökülmeli (sayfa notu bunu zaten söylüyor). İkisi birlikte kalırsa sıcakta 31 °C'de durur, soğukta −14 °C'ye kadar şarj eder.

## GPS ve nabız eklenirse (kullanıcının isteği)

Parça seçimi bu incelemenin konusu değil; bacaklar için `islemci.md` ISL-3'e bakın. Güç katı açısından:

- **Çevirici yeter.** Her şey + GPS + nabız LED'i ≈0,85 A; TPS63802 2 A'lik.
- **Pil yetmeyebilir.** GPS sürekli açık kalırsa, yalnız GPS için hesap (450 mAh, 3,7 V):

| Alıcı | Akım (belge) | Pil ömrü |
|---|---|---|
| Quectel L76K | 29 mA (HD v1.0 s.12) | ≈16 saat |
| ATGM336H | <42 mA (s.10) | ≈11 saat |
| u-blox MAX-M10S | 10–15 mA (R03 s.13) | ≈31–47 saat |

- GPS yalnız istenince açılmalı. Beklemede 8–20 µA ekler: uyku toplamı ≈66–77 µA.
- MAX-M10S açılışta 100 mA'e kadar çeker; bu da GUC-2'deki toplama eklenir.
- MAX30102'nin LED beslemesi en az 3,1 V ister (s.2). 3V3 en az 3,15 V; ani yükte 3,01 V'a inebilir. 3V3'ten beslenirse sınırda kalır.

## Hat gerilimleri

3V3 yükü 100 mA, sıcaklık 25 °C, istasyon J1'de 5,0 V.

| Durum | Pil | DOCK | TS | VBAT | VSYS | 3V3 | CELL |
|---|---|---|---|---|---|---|---|
| Pilde | 3,3 | 0 | 0 | 3,29 | 3,29 | 3,24 | 1,03 |
| Pilde | 3,7 | 0 | 0 | 3,69 | 3,69 | 3,24 | 1,15 |
| Pilde | 4,2 | 0 | 0 | 4,19 | 4,19 | 3,24 | 1,31 |
| İstasyonda | 3,3 | 3,14 | 0,75 | 3,31 | 4,92 | 3,24 | 1,04 |
| İstasyonda | 3,7 | 3,14 | 0,75 | 3,71 | 4,92 | 3,24 | 1,16 |
| İstasyonda | 4,2 | 3,14 | 0,75 | 4,20 | 4,97 | 3,24 | 1,31 |

- 3V3 sınırları 3,15–3,32 V. 100 mA'den 1 A'e sıçramada 0,14 V düşer (T s.25): en kötü 3,01 V. PG ≈2,91 V'ta düşer, ≈3,07 V'ta kalkar.
- Yük altında VSYS: 0,6 A'de pilin 0,11 V altı, 1,2 A'de 0,22 V altı. Pilin kendi iç direnci buna eklenir, belgede yok.
- DOCK 4,35 V'ta 2,73 V, 5,5 V'ta 3,46 V. EN1 için 1,4 V yeter (B s.13).
- CHG_MCU: şarjda 0,31 V (iç yukarı çekmeyle), diğer durumlarda 3,24 V.

Tuşlar (pilden ve istasyondan bağımsız; U4 sınırı 0,97 V):

| Basılan | KEY_READ_N | KEY_STOP_N | PB1 | Sayaç |
|---|---|---|---|---|
| yok | 3,24 | 3,24 | 3,24 | durur |
| OKU | 0 | 3,24 | 3,24 | durur |
| DUR | 3,24 | 0 | 0,43 | 6–9 s sonra sıfırlar (R s.5) |
| OKU + DUR | 0 | 0 | 3,24 | durur |

İki tuş basılıyken R10'dan 0,32 mA akar. DUR takılı kalırsa basış başına tek sıfırlama olur (R s.11).

## Parça parça denetim

> **25 Aralık notu:** Çeşit ücreti düşsün diye R3, R5 ve R12 sonradan 3,0k'dan **4,7k**'ya, R18 18k'ya çekildi (`v14_schematic.py`). Aşağıdaki "3,0k" yazıları ilk çizimindir. 4,7k da belgenin izin verdiği aralıkta (ILIM 1,1–8k); 500 mA kipi kullanıldığı için akımı değiştirmez.

- **J1, D1, C1:** Orta uç +5 V; ters takılınca aynı kalır. D1 1. bacak katot, 5 V hattında. D1'in çalışma sınırı 5,5 V; **istasyon 5,5 V'u geçmemeli** (U3'ün giriş sınırı da 5,5 V, T s.5).
- **R1, R2:** İstasyon yokken DOCK 0 V. Ayrılınca C1 boşalana kadar ≈0,3–0,4 s gecikir.
- **U2:** 17 bacağın hepsi doğru. EN2 = 0, EN1 = DOCK: 450–500 mA (B s.9, s.12). TMR boş: en kısa 4 saat (B s.13); 450 mAh ≈3–3,6 saatte dolar. ILIM 3,0k dolu, boş kalsa şarj olmazdı (B s.8). SYSOFF 3,0k ile düşük. Kılıf TI çizimiyle aynı.
- **BQ24074 yedeği:** 15. bacak orada bitiş akımı ucudur; 3,0k ≈19 mA verir. Uyar.
- **C2, C3:** 10 µF anma; belge 4,7–47 µF ister (B s.8). Uygun.
- **Q1:** Üst görünüşte noktalı bacak G, sonra S; D tek başına (A s.1). Gövde diyodu pilden devreye bakar. Şarj akımı açık kanaldan geri geçer; 189 mA'de ≈16 mV düşer. Pil ters bağlanırsa kapı ve kaynak 0 V'ta kalır, FET kapalı durur.
- **J2:** Ters pil istasyona konursa BQ24075'in 4–11 mA'lik deneme akımı akar; zarar beklemiyorum. Ters bağlı üç telli pilde NTC teli TS'i eksiye çekebilir; sarı tel lehimlenmeden kutup ölçülmeli.
- **U3, L1, C5:** 10 bacak ve kılıf TI çizimiyle aynı. MODE = GND (tasarruflu kip), EN = VIN. 220k / 40,2k: 3,24 V; alt direnç <100k olmalı (T s.12). C5 etkin 9,8 µF, toleransla 7,8 µF; en az 7 µF ister (T s.5).
- **PG → RST_N:** İki çıkış da açık savaklı, çakışmaz. EN 13–18 ms'de kalkar, 3–4 ms'den kısa düşüşler sıfırlamaz. PG'den açılışta kısa süre 1,4 mA geçer; belge 1 mA'e kadar diyor (T s.12). Hat yine 0'a iner, zararsız.
- **R8, R9, C7:** 4,2 V'ta 1,31 V; açılışta 1,4 V'un altında. Zaman sabiti 6,9 ms.
- **U4, Q2, R10:** Q2'nin iki yarısı da doğru yönde. Kısa DUR ve iki tuş birlikte sıfırlamaz.
- **R16, ışık:** LED'e göre 4,2 V'ta 21–24 mA, 3,7 V'ta 12–16 mA, 3,3 V'ta 6–9 mA. LED seçilmedi, düşüm varsayımdır. Pil bitmeye yakınken ışık 3 kat zayıflar; karanlıkta okuma, pil bitmeye yakınken de denenmeli.

### Pil yokken, bitikken ve istasyondan ayrılınca

- **Pil yok:** İstasyonda saat yalnız girişten çalışır; sınır 450–500 mA. Kamera + Wi-Fi + ses birlikte çalışırsa bu yetmez, saat yeniden başlar. Pilde kapalıdır.
- **Pil bitik (koruma açık):** İstasyonda 15–23 mA ön şarj korumayı kapatır (B s.13, s.27). Ön şarj süresi en az 24 dakika, ≈6 mAh. 3,0 V'a ulaşamazsa /CHG 2 Hz yanıp söner (B s.28); istasyondan çıkarıp takmak yeniden başlatır.
- **Ayrılma:** Pil FET'i açık kalır, VSYS 4,9 V'tan pil gerilimine iner. 3V3 kesilmez.
- Yazılım notu: sıcaklık hatasında /CHG düşük kalır, "şarj oluyor" gibi görünür (B s.29).

## Uyku akımı (µA, pilden, 3,7 V)

| Kaynak | Tipik | Üst |
|---|---|---|
| BQ24075 (B s.12) | 4,3 | 6,5 |
| SYSOFF iç çekmesi | 0,7 | 0,7 |
| R8 + R9 | 11,6 | 11,6 |
| TPS63802 (T s.6) | 11 | 11 |
| MAX98357A kapalı | 0,6 | 2 |
| 3V3: R6 + R7 | 12,4 | 12,4 |
| 3V3: ESP32-S3 derin uyku (W s.30) | 8 | 8 |
| 3V3: hareket algılayıcı (kapalı / açık) | 3 | 9 |
| 3V3: DRV2605L + EN iç çekmesi | 5,7 | 8,6 |
| 3V3: mikrofon, TPS3422, ME6211 | 1,5 | 2,2 |
| **Toplam, verim %90 ile** | **≈58** | **≈71** |

- 450 mAh ile 264–324 gün. Pilin kendi boşalması ve koruma kartı buna dahil değil.
- Eski ≈33 µA notunda R6/R7, bugünkü R8/R9 ve iç çekmeler yoktu.
- Bugünkü yazılımda derin uyku yok (`yazilim/HARITA.md:21`). Hafif uykuda (380 µA, W s.30) toplam ≈420 µA, yani ≈45 gün.

## Okuyamadığım ve yapmadığım

- Jauch pilinin koruma yongası, darbe akımı ve iç direnci: belgede yok.
- Sertec 503030'un (26 Aralık'ta seçilen aday pil) akım ve sıcaklık sınırları yayımlanmamış.
- LED, titreşim motoru ve odak motoru seçilmedi; akımları varsayım.
- Kondansatör eğrileri tipik ve 25 °C içindir. Soğuk ve yaşlanma eklenmedi.
- Elektrik kuralları denetimini (ERC) yeniden çalıştırmadım; kayıtlı sonuç 0 hata. Kartta hiçbir şey denenmedi.

## Kaynaklar

- `parca/txt/` ve `bom/denetim_pasif/txt/` içindeki veri sayfaları
- Samsung DC eğrileri: product.samsungsem.com/mlcc/CL10A106KP8NNN.do ve .../CL10A226MQ8NRN.do
- DW01-G: mikrocontroller.net/attachment/200783/DW01-G-DS-10_EN.pdf (metin: `guc_calisma/txt/dw01g.txt`)
- BQ2970: ti.com/lit/ds/symlink/bq2970.pdf (metin: `guc_calisma/txt/bq2970.txt`)
- GPS ve nabız: `gps_nabiz/` altındaki belge metinleri
