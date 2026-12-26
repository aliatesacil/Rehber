# GNSS (GPS) alıcısı seçimi

25 Aralık 2026. Kart üretilmedi, hiçbir şey ölçülmedi. Bu dosya belge ve stok okumasıdır; "hesap" ve "tahmin" ayrıca yazıldı. Bütün satırlar ve adresler `veriler.json` içinde; köşeli kodlar oradaki belge adlarıdır.

## Karar

- **Ana parça: u-blox MAX-M10S-00B** (LCSC C4153167). 10,1 × 9,7 × 2,5 mm, 18 uç. Stok 1130; 1 adet 9,90 $, 10 adet 9,65 $. Aynı parçanın yeni numarası da olur: C24834155, stok 256, 10,51 $.
- **Yedek: Quectel L76K** (L76KB-A58, C2916234; 4,57 $, stok 2169). Aynı ayak izi, üç parça değişir (aşağıda). **Dikkat:** LCSC tek satmıyor, yalnız JLC'nin dizdiği kartta kullanılır. Elle lehimlenecekse yerine aynı boş pedlerle ATGM336H-5NR32 (C5117921, 2,55 $, stok 1790) konur.
- **Bağlantı: UART.** GPIO0 → modülün RXD'si, modülün TXD'si → GPIO44. I2C'ye **bağlanmaz**.
- **İki parça şart:** antenle modül arasına dış SAW süzgeç, modülün beslemesine yavaş açılan yük anahtarı. Nedenleri (c) ve (e)'de.
- **Üst yüze sığmaz.** Doluluk %65'ten ≈%87'ye çıkar (hesap). Ya alt yüze elle lehimlenir ya da fabrikada dizilmiş küçük ayrı kart olur.

Neden MAX-M10S: aramada 13,8 mA (L76K 29 mA), Galileo var, uydu yörüngesini internetsiz ve hesapsız ≈3 gün kendisi tahmin ediyor, tek hatla uyuyup uyanıyor, belgesi tam, tek tek satılıyor.

## (a) Aynı ayak izine oturanlar

Hepsinde aynı uçlar: 1 GND, 2 TXD, 3 RXD, 4 PPS, 6 yedek besleme, 8 VCC, 9 RESET_N, 10 GND, 11 RF_IN, 12 GND, 14 VCC_RF. **Farklı uçlar:**

| Modül | 5 | 7 | 13 | 15 | 16 | 17 | 18 |
|---|---|---|---|---|---|---|---|
| **MAX-M10S** | EXTINT | **V_IO, beslenir** | LNA_EN | VIO_SEL, boş | SDA | SCL | SAFEBOOT_N, boş |
| MAX-M10N-10B | EXTINT | **V_IO, beslenir** | LNA_EN | VIO_SEL, boş | ayrılmış | ayrılmış | SAFEBOOT_N, boş |
| MAX-M8Q | EXTINT | **VCC_IO, beslenir** | LNA_EN | ayrılmış | SDA | SCL | SAFEBOOT_N, boş |
| **L76K** | WAKEUP (aşağı = uyku) | **boş kalmalı** | ANTON | ayrılmış | ayrılmış | ayrılmış | SET, boş |
| ATGM336H-5N, -5NR32 | ON/OFF (aşağı = kapalı) | NC | NC | ayrılmış | boş | boş | ayrılmış |
| ATGM336H-6N | ON/OFF | ayrılmış | ayrılmış | ayrılmış | RXD1 | TXD1 | ayrılmış |
| ATGM336H-F8N | ON/OFF | SCL | SDA | ayrılmış | ayrılmış | ayrılmış | ayrılmış |
| L76 / L76-L | STANDBY | NC | ANTON | NC | SDA* | SCL* | WAKEUP |
| LC76G (altta 10 uç daha) | ayrılmış | ayrılmış | ANT_ON | ayrılmış | SDA | SCL | ayrılmış |
| SIM68M | EXTINT | NC | ANTON | NC | TXD1/SDA | RXD1/SCL | FORCE_ON |
| Teseo-LIV3F | Wake-up | **VCC_IO, beslenir** | Ant_OFF | ayrılmış | SDA | SCL | ayrılmış |
| Teseo-LIV4F | WakeUp | ayrılmış | ayrılmış | ayrılmış | SDA | SCL | PRG |

\* yalnız L76-L. SIM65M'in uç tablosu okunamadı.

Sonuç: ayak izi aynı, **devre aynı değil**. Tehlikeli olan 7. uç (birinde beslenir, ötekinde boş kalmalı). 6. uç u-blox M10'da boş kalabilir; L76K, ATGM ve MAX-M8Q'da beslenmeli. 5. uç da ayrı çalışır.

## (b) Bağlantı

| | Yalnız I2C + GPIO0 | **UART + iki bacak** |
|---|---|---|
| Düşme algısının hattı | Tehlikede | **Hiç dokunulmaz** |
| Neden | MAX-M10S saat hattını 20 ms'ye kadar tutabilir [M10S-DS s.14]. Modül takılırsa onu sıfırlayacak bacak kalmaz. Örnek: LC76G, ESP32-S3'le ortak I2C'de cevap vermez olmuş; sıfırlama kurtarmamış, ancak uzun süre besleme kesmek kurtarmış [LC76G-FORUM]. L76K'da I2C zaten yok | Modül bozulsa da hareket algılayıcısı ve titreşim çalışır |
| Bedel | Bacak açmak gerekmez | GPIO44 boşaltılır |

**GPIO44'ü boşaltma:** şarj bilgisi (CHG_N) DOCK bacağına (GPIO7) katılır.

- R18 bugünkü 4,7k ile **olmaz**: şarj sürerken DOCK 1,23–1,44 V'a iner (hesap); şarj yongasının EN1 ucu en az 1,4 V ister [BQ24075-DS s.14]. Akım sınırı düşük seçilebilir.
- R18 = **22k** (C25768): şarj sürüyor 2,24–2,62 V, bitti 2,89–3,38 V, eşik 2,75 V (hesap, istasyon 4,5–5,25 V).
- DOCK artık sayısal değil **ölçüm** olarak okunmalı. Şarj sürerken 2,49 V, işlemcinin güvenceli "yüksek" sınırı 2,43 V [S3-DS s.65]: çok yakın. İstasyona konunca uyandırma ayrıca denenmeli.

**GPIO0 güvenliği:** araya Schottky (anot RXD, katot GPIO0). Modül bozulsa ya da beslemesiz kalsa bile GPIO0'ı aşağı çekip saati yükleme kipinde açtıramaz. RXD'yi modülün kendi yukarı çekmesi (8–40k) kaldırır; alçak düzey ≤0,37 V, sınır 0,63 V (hesap). GPIO0 yalnız yonga sıfırlanınca okunur [S3-DS s.32].

## (c) Kendi gürültümüz

**Wi-Fi: modülün süzgeci yetmez, dış SAW şart.**

- Wi-Fi 20,5 dBm gönderir (kartın işlemci raporu). Antenler arası yalıtım çok küçük aygıtta 6–10 dB, iyi durumda 15–20 dB [M10S-IM s.79]. Modülün ucuna +14,5 … +0,5 dBm gelir (hesap).
- MAX-M10S 2440 MHz'te −18 dBm'ye dayanır [M10S-IM s.79]: 18–32 dB aşılır. **Mutlak sınır 0 dBm** [M10S-DS s.11] da aşılır. Bu sınır modül **uyurken de** geçerlidir: konu yalnız başarım değil, hasardır.
- Süzgeç: **Murata SAFFB1G56AC0F0AR1X** (C910729, stok 3990, 0,25 $). L1 kaybı 1,1 dB (en çok 1,4), 2,4 GHz bastırması en az 41 dB [SAW-AC0 s.4]. Sonra −26,5 … −40,5 dBm: 8–22 dB pay (hesap). İkinci kaynak: SAFFB1G56KB0F0AR1X (C91647, stok 29850), bastırması en az 35 dB [SAW-KB0 s.2].
- 6 dB yalıtımda süzgecin kendi giriş sınırına (+13,5 / +15 dBm) dayanılır [SAW-AC0 s.2]. Anten yalıtımı hedefi **en az 10 dB**.
- Süzgeç bant içi gürültüyü kesmez. **Konum alırken Wi-Fi göndermez, kamera kapalı olur.**

**Saatler (hesap):**

| Kaynak | Kat | Nereye düşer |
|---|---|---|
| Kamera 20 MHz | ×78 = 1560, ×80 = 1600 | BeiDou B1I ve GLONASS bandının içi |
| Kamera 20 MHz | ×79 = 1580 | GPS/Galileo L1'e 4,6 MHz; ana bandın dışında |
| ESP kristali 40 MHz | ×39 = 1560, ×40 = 1600 | Aynı iki bant; kapatılamaz |
| Mikrofon 2,048 MHz | ×769 = 1574,9 | GPS ana bandının içi; konum alırken susturulmalı |
| Çevirici 1,4–2,1 MHz | ≈750–1125. kat | Bantta neredeyse her an bir çizgi; tek çare uzaklık ve toprak |

Bu yüzden **GPS + Galileo** (istenirse BeiDou B1C) seçilir; B1I ve GLONASS kapatılır.

## (d) Kapalıyken akım

- MAX-M10S yazılım uykusu 46 µA + 0,12 µA [M10S-DS s.13], yük anahtarı 0,5 µA (en çok 1): **≈47 µA tipik** = günde 1,1 mAh = pilin %0,24'ü (hesap).
- **En çok değeri belgede yok.** Bütçeye 100 µA yazılsın (tahmin): günde 2,3 mAh, %0,5.
- Uyutma unutulursa 13,8 mA: pil yalnız bundan ≈34 saatte biter (hesap). Yazılım her açılışta önce modülü uyutmalı.
- Modülün beslemesi **kesilmez**: beslemesizken uçlarına gerilim verilmesi yasak [M10S-DS s.10, M10S-IM s.90]; uydu belleği de silinir.
- 30 saniyelik konum ≈0,11 mAh (hesap).
- Yedek L76K: 20 µA [L76K-HD PDF s.12].

## (e) Devre

| Uç / parça | Bağlantı |
|---|---|
| 1, 10, 12 | GND |
| 2 TXD | 2,2k 0402 (C25879) → GPIO44 |
| 3 RXD | BAT54WS-7-F (C124205, SOD-323): anot RXD, katot GPIO0 |
| 4 PPS, 18 SAFEBOOT_N | Boş. Açılışta aşağı çekilirse modül onarım kipine girer |
| 5, 13, 14, 15, 16, 17 | Boş |
| 6 V_BCKP | Boş (0 Ω yeri, takılmaz) |
| 7 V_IO | 0 Ω ile 3V3_GNSS; yanında 100 nF |
| 8 VCC | 3V3_GNSS; 10 µF 0603 + 100 nF 0402 + 33 pF C0G 0402 |
| 9 RESET_N | Boş, kondansatör **konmaz**. Sıfırlama uydu belleğini siler |
| 11 RF_IN | ← SAW ← seri 0 Ω + iki boş 0402 (uyum, ölçümle) ← isteğe bağlı ESD (C907863) ← anten. RF_IN'de DC yok, içeride ayırıcısı var |
| Yük anahtarı TPS22917DBVR (C2681320, SOT-23-6, 0,37 $) | 1 VIN ve 3 ON = 3V3; 2 GND; 4 CT = 1 nF ile 3V3'e; 5 QOD = 6; 6 VOUT = 3V3_GNSS; girişte 1 µF 0402 |

**Yük anahtarı neden var:** u-blox, V_IO'nun 25 µs/V'tan hızlı yükselmesini yasaklıyor, "kalıcı hasar verebilir" diyor [M10S-DS s.11]. Bizim 3V3 hattının en dik yeri 13–26 µs/V çıkıyor (kaba hesap). Anahtar 1 nF ile ≈526 µs/V yapar (hesap, [TPS22917-DS s.7]). V_IO'ya direnç + kondansatör koymak daha ucuz ama kapanışta öbür sınırı (V_IO ≤ VCC + 0,3 V) çiğneyebiliyor; önerilmez.

**Yedeğe geçiş (L76K ya da ATGM336H-5NR32):** 7. ucun 0 Ω'u çıkar, 6. ucunki takılır, Schottky yerine BSS138 (C40912) takılır: kapı GPIO0, savak 5. uç, kaynak GND. RXD boş kalır. GPIO0 yüksekken modül uyur, aşağı çekilince çalışır; işlemci çökse de uykuda kalır. Bedeli: 29 mA, Galileo ve yörünge tahmini yok, ayar değiştirilemez.

**Lehim:** SAW 1,1 × 0,9 mm, elle lehimlenmez; üst yüzde fabrikada dizilir. Modülün uçları kenarda, 1,1 mm aralıklı; ince uçlu havyayla olur (tahmin). u-blox yalnız fırını anlatıyor; sıcak hava tabancası için hasar uyarısı var, fırında ters asılmasını önermiyor [M10S-IM s.87]. Alt yüzde modül z ≈3,7–6,2 mm; altındaki motorla arası ≈0,5 mm (hesap).

**Yazılım sırası:** açılışta uyut → konum istenince RXD'ye bayt gönder, uyanır → saat bilgisini ver → konumu al → yörünge hesabı boşta mı bak (UBX-NAV-AOPSTATUS) → UBX-RXM-PMREQ (süre 0, backup + force, uartrx) → NMEA kesildi mi denetle. Ayarlar BBR'ye yazılır, `CFG-ANA-USE_ANA = 1`.

**İnternetten yardım:** u-blox AssistNow hesap (Thingstream) ister; açılmadı, not. Eski Online/Offline hizmetine yeni belirteç verilmiyor [AN-PCN]. Modülün kendi tahmini hesapsızdır: ≈3 gün. 6 gün için flash gerekir; MAX-M10S'in belgesinde flash yok [M10S-IM s.65–66].

## Öbür adaylar

| Aday | Çalışırken | Uykuda | Fiyat, stok | Sonuç |
|---|---|---|---|---|
| MAX-M10N-10B | 13,2 mA | ≈50 µA | Satıcı bulunamadı | **Bulunursa en iyisi:** SAW-LNA-SAW içeride, bant dışı +15 dBm, aynı devre |
| MAX-M8Q (C6898733) | 26 mA | 30 µA | 9,38 $, 90 | u-blox "yeni tasarıma önerilmez" diyor; edilgen antende dış LNA + SAW istiyor [M8-HIM s.13]; elendi |
| MIA-M10Q, 4,5 × 4,5 mm | 14,9 mA | 46 µA | Satıcı bulunamadı | Üst yüze sığan tek modül (≈%70, tahmin); elle lehimlenmez |
| LC76G | 36 mA | 13 µA | 7,08 $, 103 | Uyku için besleme kesmek gerekir; elendi |
| LIV4F, ATGM336H-6N, -F8N | 42–49 mA | ≈10 µA | — | Akım; -6N ve LIV4F'te RF_IN'de gerilim var; elendi |
| L76, SIM65M, SIM68M | 12–25 mA | — | — | Giriş/çıkışı 2,8 V, hattımız 3,24 V; SIM68M RF sınırı −12 dBm; elendi |
| L96, LC86G, SAM-M10Q, CAM-M8C | — | — | — | Anteni içinde; kasaya sığmaz ya da stok 1; elendi |
| AT6558R, UBX-M10050 | — | 8 µA / — | 0,74 $ / 5,34 $ | LNA, SAW, kristal dışarıda; üst yüz ≈%73 (tahmin); elendi |

## Bilinmeyenler ve notlar

1. MAX-M10S uyku akımının en çok değeri belgede yok.
2. Anten yalıtımı, Wi-Fi'nin bant içi gürültüsü ve küçük antenle gerçek konum süresi ölçülmeden bilinemez. Belgedeki 27 s ve 1,5 m açık gökyüzü ve iyi anten içindir. Bilekte doğruluk bilinmiyor: **yol geçme ve yön için kullanılmamalı.**
3. 3V3 hattının gerçek açılış eğimi osiloskopla ölçülmeli.
4. "L76KB-A58" kodu Quectel belgesinde geçmiyor; JLC açıklamasındaki değerler L76K belgesiyle aynı. MSL çelişkili (belge 3, JLC 1).
5. L76K'nın kardeşi L76'da uyku ucunu aşağı tutmak akımı 600 µA'e çıkarıyor; L76K belgesinde uyarı yok, ölçülmeli. ATGM336H-5NR32'de RF sınırı ve kapalıyken VCC akımı yazmıyor; edilgen anten çiziminde dış LNA var.
6. MAX-M10S kilitlenirse yazılım sıfırlaması yetmeyebilir. RESET_N'i DUR'un sıfırlama hattına Schottky ile bağlamak için boş yer bırakılabilir; denenmedi.
7. GPIO44'e sürekli NMEA gelmesinin USB ile yüklemeyi etkileyip etkilemediği okunmadı.
8. Kamera PCLK ve veri hatlarının katları bilinmiyor.
9. Parça bedeli ≈10,7 $ (modül + SAW + anahtar + küçükler; anten, kargo, vergi, işçilik yok). v14 zaten 15.000 TL sınırının üstünde.