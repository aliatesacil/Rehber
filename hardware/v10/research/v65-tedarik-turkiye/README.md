# v65 — Güncel parça listesi ve Türkiye'den tedarik

Tarih: 5 Kasım 2026. Kaynak: [v64 ana kart](../v64-esp32-host/README.md) ([build-report.json](../v64-esp32-host/build-report.json)) + [v63 seçimi](../v63-optimal-build/README.md) + [v62 teklif listesi](../v62-cost-down/rfq-list.md). Kur: 49,94 TL/$.

**Ucuz yapım ([v66](../v66-ucuz-yapim/README.md)):** Kamera hazır OV3660 24 pinli modüle geçiyor (Electropeak / AliExpress). LS401 yerine jenerik IP67 12×8 mm hoparlör (LCSC / DigiKey). Sarf malzemesi atölyeden. Aşağıdaki tablolarda bu iki satır v62 parçasını gösteriyor.

**Durum:** Stok ve fiyatlar 5 Kasım 2026'daki web aramalarından; çoğu önbellekli sayfa. Sipariş öncesi sepette doğrulanmalı. "Doğrulanmadı" yazan satırlarda Türkiye'de satıcı bulunamadı.

## Ana fikir

- Türkiye'deki hobi mağazaları (Direnc.net, Robotistan vb.) çıplak entegreleri (nRF9151, ESP32-S3 çipi, TMC2300, MAX30101 çipi, 0201 pasifler) **satmıyor**; yalnız modül/kart satıyorlar.
- Bu yüzden yarı iletkenlerin neredeyse tamamı yurt dışı distribütörden gelir. Türkiye'ye gönderenler: **LCSC** (JLCPCB kolisiyle), **DigiKey**, **Mouser (mouser.com.tr)**, **Farnell (tr.farnell.com)**.
- **Yerli satış yolları:**
  - **Özdisan:** yetkili distribütör. nRF9151 listeli, ama stok 0; fiyat teklifle.
  - **e-komponent.com:** kendini DigiKey'in Türkiye iş ortağı olarak tanıtıyor. TL fiyata gümrük, kargo ve KDV dahil; 7–10 iş günü; 2.500 TL üstü kargo ücretsiz. Gümrükle uğraşmamak için en kolay yol bu, ama parça başına ne kadar pahalı olduğu kontrol edilmeli.
- **Gümrük:** Haberlere göre 30 € gümrük muafiyeti 6 Şubat 2026'da kaldırıldı. Resmî Gazete metniyle doğrulanmadı. Sonuç: küçük koliler de vergilendirilir; **siparişleri tek koliye toplamak** v62'deki gibi hâlâ doğru.
  - Mouser TR: FCA; vergi teslimatta ödenir.
  - LCSC: vergi ve kurye ücreti alıcıda.
  - DHL: alıcının gümrükleme yetkisi vermesi gerekiyor, yoksa koli bekletilir.

## 1. Ana kart (v64, 78 parça)

| Ref | Parça | Adet | Önerilen kaynak | Durum (5 Kas 2026) |
|---|---|---|---|---|
| U1 | ESP32-S3FH4R2 (QFN56) | 1 | LCSC C3013940 / DigiKey 17887524 | LCSC ≈3,99 $; stokta. TR'de çıplak çip satıcısı bulunamadı |
| U2 | nRF9151-LACA-R7 | 1 | Farnell TR (4472256) / DigiKey / Mouser TR; Özdisan teklif | Özdisan stok 0. Farnell'de stok ayırtma var. Model fiyatı 20,65 $ |
| U3 | ST4SIM-200M eSIM (MFF2) | 1 | ST eStore (ST4SI2M0020TPIFW) / DigiKey / Mouser | **Riskli:** ST eStore'da temel kodlar stok dışı. Avnet/EBV 0 stok, 13 hafta. ST4SI2M0020TPIFW varyantı stokta görünüyor |
| U4, U5 | TPS7A0228 (2,8 V), TPS7A0215 (1,5 V), X2SON-4 | 1'er | LCSC / DigiKey / ti.com | Doğrulanmadı |
| U6 | TMC2300-LA | 1 | DigiKey / Mouser TR | **LCSC C516356 stok 0.** DigiKey'de 3,42 $ (v62 teklifi) |
| U7 | TMAG5273A1QDBVR | 1 | LCSC C3716049 | ≈0,64 $; 5.822 stok |
| U8 | LIS2DW12TR | 1 | DigiKey / Mouser TR | **LCSC C189624 stok 0** |
| U9 | MAX98357AEWL+T | 1 | LCSC C2682619 | ≈0,50 $; ≈794 stok |
| Y1 | 40 MHz 10 ppm, 2016 | 1 | LCSC | Yük kondansatörü değeri hâlâ "REVIEW" |
| AE1 | Johanson 2450AT18A100 | 1 | LCSC / DigiKey | Doğrulanmadı |
| J2, J3 | u.FL (MHF4) yuva | 2 | LCSC / DigiKey | Doğrulanmadı |
| J4 | Molex 503480-2400 (24p FPC) | 1 | LCSC / DigiKey / Mouser | Pin sırası kamera modülüyle belirlenecek |
| LS1 | PUI AS01208MS-SC12-WP-R | 1 | DigiKey / Mouser TR | ≈5,4–6,3 $. Stok dağınık (DigiKey CA 110, bazı sitelerde 0; 27 hafta) |
| Q1 | N-MOSFET 20 V, SOT-883 (PMZ sınıfı) | 1 | LCSC | Parça numarası seçilmedi |
| D1 | Schottky, 0402 | 1 | LCSC | Parça numarası seçilmedi |
| R601, R602 | 0,5 Ω akım algılama, 0402 | 2 | LCSC | — |
| C… | 100 nF 0201 ×14, 1 µF 0402 ×7, 10 µF 0603 ×4, 22 µF 0603 ×2, 4,7 µF 0603, 22 nF 0201, 5 × "REVIEW/match" | 35 | LCSC (en küçük kesim) | Eşleme kondansatörleri RF ayarında belirlenecek |
| R… | 10 k ×4, 4,7 k ×4, 100 k ×3, 100 Ω, 1 M, 0 Ω (0201) | 14 | LCSC | — |
| J1, J5–J8, TP | şarj pedleri, kart bağlantıları, test pedleri | — | kart üzerinde | Satın alma yok; J6 için 8 pinli FFC gerekli |

## 2. Güç ve sağlık kartları (v63 seçimi)

| Parça | Adet | Önerilen kaynak | Durum |
|---|---|---|---|
| BQ25628 şarj | 1 | LCSC / DigiKey / ti.com | Doğrulanmadı |
| TPS63802 buck-boost 3,3 V | 1 | LCSC / DigiKey | Doğrulanmadı |
| TPS62840 düşük Iq buck | 1 | LCSC / DigiKey | Doğrulanmadı |
| Yük anahtarları, seviye çevirici | birkaç | LCSC | OV3660 DOVDD kontrolüne göre |
| MAX30101EFD+T | 1 | LCSC C2859066 / DigiKey | Model 11,70 $. TR'de yalnız breakout kart satışı görülebilir; çıplak çip yok |

## 3. Elektromekanik

| Parça | Adet | Önerilen kaynak | Durum |
|---|---|---|---|
| Kamera: OV3660 + M5 FL2.9 mercek, 6×6 mm, 24p FPC | 1 | Shenzhen modül üreticisi (Alibaba "custom camera module") | **Teklif gerekli, en belirsiz kalem (15–30 $).** Hazır 24p OV3660 modülleri (ESP32-CAM tipi) AliExpress'te var ama 6×6 mm ve M5 mercek değil; yalnız yazılım denemesi için kullanılabilir |
| Ø6 mm vidalı mil mikro adım motoru (M2×0,4, 20 adım/tur) | 1 | AliExpress | TR'de satıcı bulunamadı |
| 3 V coin ERM, **Ø7 × ≤2,0 mm** (3 V'ta ≥11.000 devir/dk, τ ≤ 50 ms) | 1 | LCSC LEADER LCM0720A3134F (C2895081), ≈0,59 $ | **Türkiye'de satılan 10 mm coin motorlar (Robotistan 10×3, Direnc.net FIT0774) kasaya sığmıyor** ([v66 mekanik kontrol](../../../../mechanical/v66-ucuz-yapim/README.md)). Devir şartı veri sayfasından teyit edilmeli |
| LiPo 270 mAh, PCM + NTC, ≤19×28×7,1 mm | 1 | Yerli pazar yerlerinde 200/300 mAh "devreli" piller var (n11, Çiçeksepeti); 270 mAh bulunamadı | **NTC şart** (BQ25628 TS girişi). Yerli "devreli" pillerin çoğunda NTC yok; isimli üreticiden NTC'li hücre (AliExpress/Alibaba) gerekebilir |
| 2 × EVPBB1AAE000 tuş | 2 | LCSC / DigiKey | Doğrulanmadı |
| ePTFE yapışkanlı vent | 1 | AliExpress / LCSC | Doğrulanmadı |
| Antenler: LTE esnek + GNSS çip | 1 takım | LCSC / pazar yeri | Doğrulanmadı |
| Jel takoz, V-ring, mıknatıs, pim, ray | takım | AliExpress + yerel | — |

## 4. Kart üretimi ve yurt içi sarf

| Kalem | Nereden |
|---|---|
| Ana kart 4 katman 0,6 mm, küçük kartlar tek panel, şablonlar | JLCPCB (LCSC parçalarıyla aynı koli) |
| Reçine, PC levha, 0,5 mm 5052 alüminyum, lazer kesim | yerel tedarikçi / atölye |
| Platin silikon kiti, yapıştırıcı, konformal kaplama, pogo pin | yerel tedarikçi |
| Lehim pastası, flux | Direnc.net / Robotistan gibi yerli mağazalar |

## 5. Önerilen sipariş planı (en az koli)

1. **JLCPCB + LCSC (tek DHL kolisi):** kartlar, şablonlar, ESP32-S3, TMAG5273, MAX98357A, MAX30101, güç entegreleri, LDO'lar, kristal, anten, konektörler, bütün pasifler.
2. **DigiKey / Mouser TR (tek koli, ya da gümrüksüz uğraşmak için e-komponent.com üzerinden):** nRF9151, TMC2300, LIS2DW12, LS401, eSIM. LCSC'de stok dışı olan her kalem buraya.
3. **AliExpress / Alibaba:** adım motoru, NTC'li LiPo, vent, kamera modülü teklifi.
4. **Yurt içi:** mekanik malzeme, sarf. (ERM LCSC kolisine girer.)

## 6. Süre tahmini (Ankara'ya teslim)

Resmî kaynak yalnız JLCPCB üretim süresi ve e-komponent teslim süresi için var; diğer satırlar tahmin.

| Kalem | Hazırlama / üretim | Kargo + gümrük | Ankara'da |
|---|---|---|---|
| JLCPCB ana kart (4 katman, 0,6 mm, 5 adet) + LCSC parçaları | 2–5 gün (yalnız kart); dizgi istenirse standart PCBA ≥4 gün | DHL Express ≈3–5 gün + gümrük 1–3 gün | **≈7–13 gün** |
| DigiKey / Mouser (stoktaki kalemler) | 1–2 gün | ≈3–5 gün + gümrük | **≈5–10 gün** |
| e-komponent.com (DigiKey ürünleri, vergiler dahil) | — | 7–10 iş günü | **≈9–14 gün** |
| AliExpress (adım motoru, LiPo, vent) | 1–3 gün | standart gönderi ≈10–25 gün | **≈2–4 hafta** |
| Özel kamera modülü numunesi | 2–4 hafta (teklif + numune) | ≈5–10 gün | **≈4–6 hafta** |
| Stokta olmayanlar (eSIM 13 hafta, LS401 bazı sitelerde 27 hafta) | — | — | **aylar**: başka satıcı veya muadil şart |
| Yurt içi (ERM, sarf, mekanik) | — | 1–3 gün | **≈1–3 gün** |

**Kritik yol:** Kart henüz siparişe hazır değil: 247 bağlantı çizilmedi, TMC2300 pad'leri atanmadı. Siparişten önce iz çekme, DRC ve veri sayfası kontrolleri bitmeli. Parçalar bunu beklemeden şimdi sipariş edilebilir; en uzun kalem kamera modülü.

**2204-A için:** Son başvuru 4 Ocak 2027, 17:30. Çağrı metnine göre başvuru "hazırlanan ve tamamlanan" projeyle yapılıyor. Özel kart bu tarihe yetişmezse yedek plan: hazır kartlarla çalışan prototip (ESP32-S3 geliştirme kartı + OV3660 modülü + MAX30101 kartı + TMC2300 kartı; LTE için nRF9151 DK).

## Riskler

- **ST4SIM-200M** stokta yok. Alternatif kod veya başka bir MFF2 eSIM araştırılmalı; ayakizi değişmez (MFF2 = DFN-8 5×6).
- **TMC2300** ve **LIS2DW12** LCSC'de stok dışı. LCSC kolisinin vergisi bu yüzden azalmıyor; ikinci koli şart.
- **Kamera modülü** teklifi alınmadan toplam fiyat belirsiz.
- **Gümrük:** 30 € muafiyeti kalktıysa v62'deki "≈17 $ gümrük" tahmini düşük kalabilir; her koli için müşavirlik ücreti ayrı ödenir.
