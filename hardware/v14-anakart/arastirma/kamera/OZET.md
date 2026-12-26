# Kamera modülü özeti (25.12.2026)

Belge okuması ve hesaptır. Hiçbir modül elde değil, hiçbir ölçüm yapılmadı. Aynı veri makine için `kamera.json` dosyasında; adreslerin tam listesi orada `kaynaklar` altında.

## 0. Kart çizmeden önce bilinmesi gerekenler

> **25 Aralık, kasa çizilince değişen karar:** Seeed 114993115'in 70,5 mm'lik kablosunun fazlası kasaya sığmıyor. Kasa **21 mm kablolu** modüle göre çizildi (Adafruit 5840'ın belgesindeki DCX FD5640 500W-V11: baş 8,5, metal çerçeve 8,7 ±0,2, yükseklik 5,1–5,25 mm). Bu modül **B ailesidir**; kartta R33 ve R34 takılır, R31 ve R32 boş kalır. Seeed'inki (A ailesi) takılırsa dört direnç yer değiştirmelidir. 21 mm'lik modülün satıcısı sonradan bulundu:
>
> - **[Shenzhen Weinan, WN-OV5640-VD V3](https://weinan8888.en.made-in-china.com/product/triRYzEgIPhd/China-5MP-1-4-0-Inch-Ov5640-Autofocus-24pin-Dvp-Camera-Module.html)**: otomatik odak, 68°, 24 uç, modül 21 × 12,5 mm, boyun 8,5 mm; **tek adet 10 $** (ilan, 25 Aralık 2026). Kargo ve gümrük okunmadı.
> - İkinci kaynak: [Alibaba ilanı](https://chinese.alibaba.com/product-detail/Module-de-cam%C3%A9ra-1-4-Ov5640-1601000495685.html), 21 mm, "68 / … / otomatik odak", en az 10 adet, 3,50–9,50 $.
> - **İlan fotoğrafından okunan** (kesinlik değil, çıkarım): baş ≈8,7 mm, temaslar merceğin arkasında. 1. uç kartın beklediği yanda: 2. uç geçişle toprağa, 4. uç kalın besleme yoluna gidiyor. 24. uç toprak dolgusuna, 23. uç ayrı kalın yola bağlı, yani **B ailesi** (R33 ve R34).
> - Bilinmeyen: başın yüksekliği (kasa 5,1–5,25 mm'ye göre) ve gelen sürüm. Fotoğraftaki kabloda "DH-OV5640-VD V5" yazıyor, ilanda "V3". Satıcıdan ölçülü çizim istenmeli.

1. **1–22. uçlar bütün modüllerde aynı. 23 ve 24 aynı değil:** bazı modüllerde AF beslemesi 24'te, bazılarında 23'te. Yanlış aile takılırsa 2,8 V modülün toprağına biner.
2. **Konnektörün uç numarasına güvenilmez.** Aynı serinin iki parçasında (C262276 ve C262669) EasyEDA numarası birbirinin tersi. Bağlantı **yere göre** yapılır (bölüm 3).
3. **DVDD için dış 1,5 V gerekir** (2,8 V G/Ç ile). İç regülatör kullanılırsa algılayıcı ısınır.
4. **Yalnız AF'li OV5640 iki işi birden yapar** (0,3 m'de küçük yazı, 5–10 m'de tabela). 2 mm harf 0,3 m'de onda bile sınırda. Sabit odaklı OV5640 işlerden birinde bulanık, OV3660'ın pikseli yetmiyor.
5. **Bu bilgisayardaki Arduino çekirdeğinde (3.3.11) AF kapalı derlenmiş.** AF işlevleri "desteklenmiyor" döndürür; ek iş gerekir (bölüm 7).

## 1. Bacak sırası (kameranın kendi numarası)

| Uç | Ad | Kartta | XIAO Sense GPIO |
|---|---|---|---|
| 1 | NC / STROBE | boş | – |
| 2 | AGND | GND | – |
| 3 | SDA (SIOD) | 4,7k ile anahtarlı 2V8'e | 40 |
| 4 | AVDD | 2,8 V, ferrit, 2,2–4,7 µF + 100 nF | – |
| 5 | SCL (SIOC) | 4,7k ile anahtarlı 2V8'e | 39 |
| 6 | RESET (düşükte sıfırlar) | 10k ile 2V8'e | – |
| 7 | VSYNC | | 38 |
| 8 | PWDN (yüksekte uyur) | 10k ile GND'ye | – |
| 9 | HREF | | 47 |
| 10 | DVDD | dış 1,5 V, 4,7 µF + 100 nF | – |
| 11 | DOVDD | 2,8 V, 4,7 µF + 100 nF | – |
| 12 | Y9 (D7) | | 48 |
| 13 | XCLK | 6–27 MHz | 10 |
| 14 | Y8 (D6) | | 11 |
| 15 | DGND | GND | – |
| 16 | Y7 (D5) | | 12 |
| 17 | PCLK | | 13 |
| 18 | Y6 (D4) | | 14 |
| 19 | Y2 (D0) | | 15 |
| 20 | Y5 (D3) | | 16 |
| 21 | Y3 (D1) | | 17 |
| 22 | Y4 (D2) | | 18 |
| 23 | AF ucu ya da NC | seçici (bölüm 2) | – |
| 24 | AF ucu ya da NC | seçici (bölüm 2) | – |

- 1–22 şu belgelerde aynı okundu: Seeed Exp Board v1.0 ve v1.2, MJY5OAF, OV5640-8225N, Seeed OV3660, ESP32-S3-EYE V2.2, Waveshare ESP32-S3-CAM V1 ve Rev1.1, Waveshare ESP32-S3-ETH, ST MB1379 A-02 ve A-05, Adafruit rev B, DCX, Supertek, CamThink.
- AI-Thinker ESP32-CAM V1.6 ile Waveshare OV5640 Camera Board aynı sırayı **tersten numaralıyor** (konnektör n = kamera 25−n).
- OmniVision'ın AF uygulama notundaki (rev 2.13, s. 5) 24 uçlu örnek konnektör **tamamen farklı sırada**. Kopyalanmaz.
- GPIO sütunu eldeki yazılımın haritasıdır (`firmware/poc/XiaoS3Board.h`); 26–37 arası (flaş/PSRAM) kullanılmıyor.

## 2. 23 ve 24: kaynaklar uyuşmuyor

| Aile | 23 | 24 | Örnek modül / kart |
|---|---|---|---|
| **A** | AF-GND ya da NC | **AF +2,8 V** | Seeed 114993115 (MJY5OAF-F3M-V1, s. 5), Seeed Exp Board v1.0/v1.2, ST MB1379 (23 NC), Waveshare OV5640 Camera Board |
| **B** | **AF +** | AF-GND ya da NC | DCX-5640-AF 21 mm (Adafruit 5840), Supertek V2.11 (24 NC), Adafruit rev B, Waveshare ESP32-S3-CAM |
| Sabit odak | NC | NC | OV5640-8225N, Seeed OV3660, CamThink; 1. uç da NC |

**Öneri:** dört adet 0 Ω yeri, hepsi fabrikadan boş.
- A çifti: 24 → AF_2V8, 23 → GND.
- B çifti: 23 → AF_2V8, 24 → GND.
- Yalnız bir çift takılır. Modül kartta değilken 23–15 ve 24–15 arası ohmmetreyle ölçülür: ≈0 Ω olan AF-GND'dir (çıkarım). İkisi de açık çıkarsa üretici çizimi olmadan AF takılmaz.
- AF beslemesi: ayrı açılıp kapanan, akım sınırlı 2,8 V; en az 100 mA (OV5640 sürücüsünün üst sınırı); 1–2,2 µF + 100 nF. Adafruit ve Waveshare 3,3 V veriyor; modül belgeleri 2,8 V diyor.

## 3. Kablo yönü ve konnektör

**Modül:** temaslar merceğin **ters** yüzünde. Merceğe bakarken, kafa yukarıda: 1 solda, 24 sağda. (Beş modül çizimi ve ESP32-S3-EYE kart çizimi aynı.)

**Kural (karta üstten bakış, konnektör ağzı kuzeyde):**
- Mercek karttan uzağa, temaslar karta bakıyor → **alttan temaslı** konnektör → **batı ucu kamera 1, doğu ucu kamera 24.**
- Mercek karta, temaslar yukarı bakıyor → **üstten temaslı** konnektör → batı ucu kamera 24, doğu ucu kamera 1.

**Numaraya çevirme:** 1. ped batıda + temas altta → n = n. 1. ped doğuda + temas altta → n = 25−n. Temas üstteyse ikisi yer değiştirir.

| LCSC | Parça | Temas | Yük. mm | Üreticide 1. uç* | EasyEDA'da 1. ped* | EasyEDA numarasıyla (temas altta) | Stok / 1 adet $ ** |
|---|---|---|---|---|---|---|---|
| C262276 | AFC01-S24FCC-00 | alt | 2,0 | doğu | **batı** | n = n | 3.832 / 0,094 |
| C262669 | AFC01-S24FCA-00 | alt | 2,0 | doğu | doğu | **n = 25−n** | 71.848 / 0,121 |
| C561390 | AFC05-S24FIA-00 | alt | 1,0 | doğu | doğu | **n = 25−n** | 3.362 / 0,203 |
| C512913 | F0502-B-24-10G-R | alt | 1,0 | işaret yok | batı | n = n | 4.558 / 0,215 |
| C11057 | AFC07-S24FCC-00 (sürgülü) | alt | 2,0 | işaret yok | batı | n = n | 10.723 / – |
| C262643 | AFC07-S24ECA-00 (sürgülü) | üst | 2,0 | okunmadı | doğu | temas üstte: n = n | 62.046 / – |
| C2842527 | AFC34-S24FIA-00 | çift | 1,2 | doğu | doğu | n = 25−n | – |
| C262683 | AFC24-S24FIA-00 | çift | 2,0 | doğu | doğu | n = 25−n | 45.921 / – |
| C324726 | Hirose FH34SRJ-24S | çift | 1,0 | batı | batı | n = n | 35.228 / 0,249 |

\* Konnektör ağzı kuzeye çevrilmiş halde. Üretici çizimleri okundu (AFC01 Rev A, AFC05 Rev A, F0502-B Rev A1, AFC34 Rev A, AFC24, FH34SRJ katalog s. 3–4). \*\* Resmî olmayan JLCPCB aynası, 25.12.2026.

- Şemalarda yazan parçalar: Seeed AFC01-S24FCC-00 (alttan temaslı, 2,0 mm); ST FPC05024-03200 (temas yüzü okunmadı); Waveshare "0.5-24pin, arkaya açılan kapak, 2.0H" (temas yüzü yazmıyor); ESP32-S3-EYE, AI-Thinker ve diğerlerinde parça numarası yok.
- **Tuzak 1:** C262276'nın EasyEDA numarası üreticinin kendi çiziminin tersi. Seeed şemasındaki "n = n" ancak böyle ters numaralı ayak iziyle doğru; üretici çizimiyle, KiCad'in FH12/AFC07 ayak iziyle ya da C262669 ile kullanılırsa 24 ucun hepsi ters bağlanır.
- **Tuzak 2:** C561390 ile C512913 aynı ölçüde, numaraları ters.
- **Tuzak 3:** Çift temaslı konnektörde ters takılan kablo da temas eder: 1,5 V → toprak, 2,8 V → veri uçları (25−n eşleşmesi). Tek yüzü temaslı konnektörde ters kablo hiç temas etmez. **Çift temaslı değil, tek yüzü temaslı seçilmeli** (alt ya da üst, merceğin bakacağı yöne göre).
- Kart yazısına "1" ve "24" ile mercek yönü basılmalı; Waveshare de öyle yapıyor.
- AFC05: gövde 13,77 mm, derinlik 3,35 + 0,56 mm, kapak açıkken +0,97 mm, uç başına 0,4 A. Kabloda en az 3,0 mm temas istiyor; MJY'de 2,5 ± 0,1 mm var. Kablo 2,32 ± 0,15 mm girer, temas noktası uçtan 1,24 mm içeridedir; yani dokunur, ama üretici şartının altındadır. FH34SRJ kataloğu 2,5 ± 0,3 mm'lik ucu kabul ediyor (s. 4, not 2). Konnektörün dışında ≈1,7 mm sert uç kalır (4,0 − 2,32); büküm ondan sonra başlar.

**Bükünce mercek nereye bakar (geometri, çıkarım):**

| Konnektör | Düz | 90° yukarı | 90° aşağı | 180° katlı |
|---|---|---|---|---|
| Alttan temaslı | yukarı | içeri | **dışarı** | kafa kartın altında: karttan uzağa |
| Üstten temaslı | aşağı | **dışarı** | içeri | kafa kartın üstünde: karttan uzağa |

## 4. Gerilim, açılış sırası, akım

| | AVDD V | DOVDD V | DVDD V |
|---|---|---|---|
| OV5640 (v2.03 ve v2.1, Tablo 8-3) | 2,6 / 2,8 / 3,0 | 1,71 / 1,8 / 3,0 | 1,425 / 1,5 / 1,575 |
| OV3660 (v1.3 ön sürüm, Tablo 8-3) | 2,6 / 2,8 / 3,0 | 1,71 / 1,8 / 3,0 | 1,425 / 1,5 / 1,575 |
| ESP32-S3-EYE, Waveshare S3-CAM ve S3-ETH, Seeed v1.2 | 2,8 | 2,8 | 1,5 |
| Seeed v1.0 | 2,8 | 2,8 | 1,3 (sınır dışı) |
| AI-Thinker ESP32-CAM | 2,8 | 3,3 (sınır dışı) | 1,2 (sınır dışı) |
| Adafruit rev B, Waveshare Camera Board | 2,8 | 3,3 (sınır dışı) | 1,5 |

- **Öneri:** AVDD 2,8 V ≥40 mA (ferritli), DOVDD 2,8 V ≥12 mA (dış 1,5 V varken), DVDD dış 1,5 V ≥125 mA, AF 2,8 V ≥100 mA. Hepsi kapatılabilir. Supertek'in "DVDD 1,8 V" etiketi algılayıcı sınırını aşıyor, kullanılmaz.
- DOVDD 1,8 V doğrudan bağlanamaz: ESP32-S3 en az 2,475 V "yüksek" ister (Tablo 5-4), OV5640 1,8 V'ta en az 1,62 V verir. 2,8 V'ta pay kâğıtta ≈45 mV'tur (oranla hesap); regülatör sapması küçük olmalı.
- SDA/SCL dirençleri 3,3 V'a değil 2,8 V'a (sınır 3,0 V).
- **Sıra:** DOVDD → AVDD → DVDD; ≥5 ms sonra PWDN düşük; ≥1 ms sonra RESET yüksek; ≥20 ms sonra SCCB. XCLK, SCCB'den ≥1 ms önce (OV3660'ta 2 ms). Kapanış: XCLK → DVDD → AVDD → DOVDD.
- Boşta uyku yerine **bütün gücü kes** (veri sayfası §2.7). Güç kesikken ESP32 bacakları düşük ya da yüksek empedans olmalı; G/Ç sınırı DOVDD + 1 V (çıkarım).
- **Akım (tipik / en çok, 5 MP 15 kare JPEG):** dış 1,5 V ile AVDD 30/40, DVDD 98/125, DOVDD 9/12 mA (≈256 mW). İç regülatörle AVDD 30/40, DOVDD 110/140 mA (≈392 mW). Bekleme 20/50 µA. OV3660 (dış 1,5 V, tipik): 28 / 64 / 6 mA.
- AF motorunun gerçek akımı hiçbir belgede okunmadı; yalnız sürücü sınırı 100 mA.

## 5. Mekanik

| Modül | Baş mm | Yükseklik mm | Boy mm | Kablo eni / kalınlık | Düz boyun |
|---|---|---|---|---|---|
| MJY5OAF AF (Seeed) | 8,5 × 8,5 | 5,5 ± 0,2 (0,5 sünger dahil); süngersiz mercek gövdesi 5,0, makroda 5,2 | 70,5 ± 0,2 | 6 / 0,12 ± 0,03 | 58 mm |
| DCX AF | 8,5 × 8,5 (arka 8,7, çelik, GND'ye bağlı) | 5,1 ± 0,2; makroda 5,25 | 21 ± 0,2 | – | 8 mm |
| Supertek AF | 8,5 × 8,5 | okunamadı | 50 | 7 / 0,15 | 36,5 mm |
| OV5640-8225N sabit | 8,5 × 8,5 | 4,29 | 21,25 | 6,5 / – | 8,75 mm |
| OV3660 sabit | 8,0 × 8,0 | 5,30 | 21,20 | 6,5 / – | 9,2 mm |
| CamThink sabit | 8,5 × 8,5 | 6,6 ± 0,2 | 38,5 | 7,0 / – | – |

- Kablo ucu hepsinde 12,5 mm geniş, 0,3 mm kalın. 48 mm modül de var (YXF); 75 mm yalnız ilan başlıklarında görüldü.
- **Bükme yarıçapını hiçbir modül üreticisi yazmıyor.** Genel kural kalınlığın 10 katı (JLCPCB): 1,2–1,8 mm. **İç yarıçap ≥1,5 mm, tek sefer, sertleştiriciden ≥0,5 mm uzakta.**
- 90° büküm ≈2,5 mm kablo ister, 21 mm modüle sığar. 180° ≈4,9 mm ister, 21 mm modülde ancak ucu ucuna. Kablo kendi düzleminde yana bükülmez. Eğik katlama için izin veren belge bulunamadı.

## 6. Optik ve hesap

p = 0,0014 mm. Büyütme m = f/(d−f); piksel/mm = m/p; bulanıklık c = (f/N)·|v_s−v_d|/v_d, v = f·d/(d−f); mercek yolu f²/(d−f). Betikler: `hesap/optik.py`, `hesap/netlik_yon.py`.

| | MJY AF | DCX AF | 8225N sabit 120° | OV3660 sabit |
|---|---|---|---|---|
| Odak / F (okundu) | 3,29 / 2,8 | 3,5 / 2,4 | 2,1 / 2,2 | 1,63 / 2,2 |
| Görüş köşegen (okundu) | 69° | 68° | 120° | 102° |
| Yatay × düşey | 57,8 × 44,9° (hesap) | 54,8 × 42,5° (hesap) | 90° yatay (okundu) | 85° yatay (okundu) |
| px/mm, 0,3 m | 7,92 | 8,43 | 5,04 | 3,90 |
| 2 mm harf, 0,3 m (tam / UXGA) | 15,8 / 9,8 px | 16,9 / 10,4 | 10,1 / 6,2 | 7,8 / 6,1 |
| 2 mm harf, 0,15 m (tam) | 32,0 px | 34,1 | 20,3 | 15,7 |
| 0,3 m'de bulanıklık, odak sonsuzda | 9,2 px | 12,2 px | 4,8 px | 2,9 px |
| 10 m'de bulanıklık, odak 0,3 m'de | 9,0 px | 11,9 px | 4,7 px | 2,8 px |
| 2 px'le sonsuza net en yakın | 0,69 m | 0,91 m | 0,36 m | 0,22 m |
| 200 mm ışık, 10 m (tam / UXGA) | 47 / 29 px | 50 / 31 | 30 / 18,5 | 23 / 18 |
| 100 mm tabela harfi, 5 m (tam / UXGA) | 47 / 29 px | 50 / 31 | 30 / 18,5 | 23 / 18 |
| 100 mm tabela harfi, 10 m (tam / UXGA) | 23,5 / 14,5 px | 25 / 15 | 15 / 9 | 11,6 / 9 |

- Geniş açılı 8225N ve OV3660'ta değerler yalnız görüntünün ortası için geçerli (kenarda bükülme var).
- Eski Tesseract SSS'si x-yüksekliği için ≈20 px der, 10 px altını çok zayıf sayar. Yani 2 mm harf 0,3 m'de **tam çözünürlükte bile sınırda**; UXGA'da yetmez. 0,15 m'ye yaklaşınca 32 px olur.
- MJY'de odak 0,3 m'deyken 2 px'ten net aralık yalnız 0,25–0,38 m. Üç sabit durak (0,30 / 0,50 / 1,38 m) 0,25 m'den sonsuza ≤2 px ile örter (hesap).
- AF en yakın uzaklık **çelişkili:** bir satıcı 10 cm, Supertek 60 cm, MJY çizimi 100 cm yazıyor. Makro yükseklik farkından hesap ≈6–9 cm verir; tolerans aynı büyüklükte, güvenilmez. Gerçek modülde ölçülmeli.
- Sabit odaklı CamThink 60° sürümü 15 ya da 400 cm'ye, 120° sürümü 8 ya da 300 cm'ye ayarlı satılıyor. Seeed'in sabit odaklı modüllerinin ayar uzaklığı yazmıyor.
- Enerjisiz AF motoru merceği sonsuzda bırakır: AF çalışmazsa 0,3 m'deki yazı ≈9 px bulanık olur.

## 7. Yazılım ve ısı

- esp32-camera v2.2.0 (24.11.2026): OV5640 en çok 2560×1920 JPEG, OV3660 en çok 2048×1536 JPEG. Tam 2592×1944 yalnız taslak PR #877'de. SCCB adresi ikisinde de 0x3C; hatta başka 0x3C aygıt olmamalı.
- AF v2.1.5'te geldi (13.02.2026), `CAMERA_AF_SUPPORT` varsayılan kapalı. AF yazılımını sürücü SCCB'den yükler, ek paket gerekmez.
- **Eldeki Arduino çekirdeği 3.3.11'de bu ayar kapalı;** `esp_camera_af_*` işlevleri hep 0x106 (ESP_ERR_NOT_SUPPORTED) döndürüyor (kitaplık açılıp bakıldı). Yollar: ESP-IDF bileşeni olarak AF açık derlemek; `0015/ESP32-OV5640-AF` (MIT, yalnız sürekli AF); ya da merceği 0x3603/0x3602 yazmaçlarıyla sabit duraklara sürmek (denenmedi, modül başına ayar ister).
- JPEG belleği en×boy/5: 2560×1920 için 960 kB, UXGA için 375 kB (PSRAM).
- Isı: Seeed sürekli yayında >70 °C yazıyor; 0x302C[7:6] 11 → 00 ile ≈54 °C. Dış 1,5 V varsa 0x3031[3] = 1 iç regülatörü devreden çıkarır; **dış 1,5 V yoksa yazılmaz.** Bir kullanıcı ≈5 °C düşüş bildirdi. Hiçbiri bizde ölçülmedi. Saatte: kısa çekim, sonra gücü kesmek.

## 8. Satış (25.12.2026'da okundu)

| Yer | Ürün | Fiyat | Stok |
|---|---|---|---|
| [Seeed Türkiye](https://www.seeedturkiye.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html) | OV5640 AF 114993115 (A ailesi) | 1.237,00 TL + KDV (≈1.484 TL, %20 ile) | yazmıyor; 3–4 hafta; **en az sipariş 100 $ + KDV** |
| [Seeed](https://www.seeedstudio.com/OV5640-Camera-for-XIAO-ESP32S3-Sense-With-Heat-Sink-p-5739.html) | aynı modül | 11,99 $ | yazmıyor; kargo ve gümrük okunmadı |
| Robotistan | Waveshare OV5640 Camera Board (C) AF | 2.057,11 TL KDV dahil | yok |
| Robotistan | ESP32-CAM + OV5640 | 1.028,24 TL KDV dahil | tükendi |
| [Electropeak](https://electropeak.com/ov3660-3mp-24pin-camera-module-suitable-for-esp32-cam) | OV3660 24 uçlu | 5,99 $ | var |
| Adafruit 5840 | OV5640 AF kartı (DCX, B ailesi) | 9,95 $ | yok |
| LCSC / JLCPCB | hazır 24 uçlu OV5640 / OV3660 modülü | – | **bulunamadı** |

**Modül önerisi:** Seeed 114993115. Tek satılan ürün için hem modül çizimi hem satıcının kart şeması aynı şeyi söylüyor (24 = AF +2,8 V). Kablosu uzun (70,5 mm): fazlası kutuda ≥1,5 mm yarıçapla yatırılmalı.

## 9. Modülü yakmamak için ilk çalıştırma

1. Kamera takılı değilken 2,8 V ve 1,5 V ölçülür; konnektörde **batı/doğu ucuna göre** GND, 2,8 V, 1,5 V yerleri bölüm 1 ile karşılaştırılır.
2. Modülde 2–15 (≈0 Ω), 23–15 ve 24–15 ölçülür.
3. AF seçicileri boşken takılır, akım sınırlı kaynakla açılır, kimlik 0x5640 (ya da 0x3660) okunur.
4. Görüntü geldikten sonra doğru AF çifti takılır.

## 10. Bilinmeyenler

- ESP-EYE ve DFRobot DFR0975 şemaları yalnız ZIP; indirilmedi, **okunmadı**.
- Gelecek modülün 23/24 kutbu ölçülmeden kesin değil (bir proje kaydında GND/VCC'si ters üç AF sürümü bildirilmiş).
- AF motor akımı, AF en yakın uzaklık, kablo bükme yarıçapı, Seeed Türkiye stoku ve kargo ücreti bilinmiyor.
- 8225N belgesi kendi içinde çelişkili (s. 1'de f 2,1 mm / 120°, s. 2'de 3,02 mm / 68°).
- XCLK 20 MHz'de tam 5 MP denemesinde bir açılış hatası bildirilmiş (taslak PR); 16 MHz çalışmış.
- Seeed AF beslemesindeki D6 (MSK4005) diyotunun türü okunmadı.
