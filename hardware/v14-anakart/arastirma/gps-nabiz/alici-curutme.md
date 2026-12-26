# Çürütme notları: GPS alıcısı (iddia 1–23)

Okuma: 25.12.2026, 07:10–07:35 UTC. Her belge üreticinin adresinden yeniden açıldı; 15 PDF'in özeti (sha256) araştırmacının kopyasıyla aynı çıktı. Stok ve fiyat LCSC'den ve JLC'den yeniden okundu. Kart yok, hiçbir şey ölçülmedi.

**Sonuç: 16 iddia doğru, 7'si kısmen doğru (7, 8, 10, 11, 12, 19, 20), yanlış çıkan yok.** Parça seçimi (MAX-M10S + UART + dış SAW + yavaş anahtar) ayakta. **Ama öneri bu hâliyle karta girmez:** modül alt yüzde bugün hiçbir yere sığmıyor, yardımcı parçalar da üst yüzü %65'ten ≈%74'e çıkarıyor. İkisi de OZET.md'de yazmıyor.

## 1. Karta girmeden önce düzeltilecekler (önem sırasıyla)

| # | Gözden kaçan | Dayanak | Düzeltme |
|---|---|---|---|
| A | **Alt yüzde yer yok.** 0,1 mm adımla bütün konumlar denendi: şarj teli (J1) ve pil teli (J2) pedleri yerindeyken 0 konum. İkisi de taşınırsa yalnız ≈1,5 × 1,5 mm'lik bir oynama payı açılıyor (modülün ortası x 43,2–45,3; y 20,4–22,5) | Hesap: `scripts/hardware/v14_board.py` (J1 49;22, J2 39,95;23,6), KiCad `ublox_MAX` avlusu 11,8 × 10,6 mm; tuş direği Ø3 varsayıldı, Ø5 olursa pay ≈0,5 mm | J1 ve J2 taşınmadan modül çizilmez. Yoksa ayrı küçük kart |
| B | **Üst yüz ≈%74 olur**, modül altta olsa bile. Yardımcı parçalar ≈45 mm² tutuyor; %72'ye kadar yalnız 36 mm² var. Nabız ölçerin parçaları buna eklenecek | Hesap: KiCad avluları. En büyükleri TPS22917 13,9 ve BAT54WS 6,1 mm² | Aşağıdaki küçük parçalarla ≈22–25 mm², ≈%69–70 (hesap) |
| C | **Motorla aralık 0,3 mm.** Modülün en yüksek hâli 2,7 mm (tipik 2,5). OZET.md 0,5 yazıyor. Tek uygun yer tam motorun (43,9;22,5) üstü | M10S-DS s.17; 6,2 − 2,7 − 3,2 (hesap) | Motor da taşınmalı |
| D | **Yollar yeniden çekilmeli.** O alanda bugün B.Cu'da ≈67 mm iz ve toprak dışı 22 geçiş var (kartta 155). u-blox modülün baktığı yüzde ve bir altındaki katmanda toprak ister, sinyal geçirilmesin der. Bizde o iç katman (In2) 3,3 V düzlemi. Kartta zaten 4 bağlantı çekilemedi | M10S-IM s.81; `rehber-v14-aday.kicad_pcb` sayımı; README | In2'de modülün altına toprak adası; yer seçilince yollar baştan |
| E | **Modül kilitlenirse kurtarma yok.** Anahtarın ON'u 3V3'te, RESET_N boş. DUR'a uzun basmak yalnız işlemciyi sıfırlar, 3V3 kesilmez; modül pil sökülene kadar kilitli kalır. OZET.md bunu 6. notta açık bırakmış | `design.json` RST_N ağı; forum örneği de aynı sebeple kurtulamamış (iddia 8) | **ON'u 3V3 yerine RST_N'ye bağla.** Parça ve bacak istemez. DUR 7,5 sn basılınca besleme 0,32–0,48 sn kesilir [TPS3422 s.5]; 150 Ω × 11 µF ≈ 1,7 ms'de boşalır (hesap). Denenmedi |
| F | **L76K ana kartta yedek değildir.** Tek satılmıyor, fabrikada dizilmesi gerekir; fabrika yalnız üst yüzü diziyor; modül üst yüze sığmıyor. Elle lehim yolunda tek yedek ATGM336H-5NR32 | İddia 16 + 19 + kartın kuralı | Yedek satırına ATGM yazılsın ya da küçük kart / çift yüz dizgi (kurulum 25,56 yerine 51,12 $, `uretim/OZET.md`) |
| G | **İki yedek de anahtarlamalı besleme istemiyor.** L76K: "It is not recommended to use a switching DC-DC power supply". ATGM: dalgalanması 50 mV altında LDO. Bizim 3V3 TPS63802 (anahtarlamalı). ATGM'nin edilgen anten çiziminde dış LNA da var | L76K donanım kılavuzu V1.0, PDF s.19; ATGM336H-5NR32 kılavuzu s.11–12 | Yedekler "aynı devre" sayılmaz; başarım ölçülmeden söz verilmez |
| H | **DOCK'un bacak kuralı değişmeli.** Yerleşim aracı bacakları kurala göre kendisi dağıtıyor. DOCK'un kuralı `tus`: GPIO15 ve 16'ya da izin verir. Bunlar ADC2'dir, Wi-Fi açıkken ölçemez | `pinmap.json` | DOCK için kural `olcum` (GPIO1, 2, 4–7) |
| I | **USB ile yükleme bozulabilir.** Modül açılışta kendiliğinden NMEA gönderir; GPIO44 yükleme kipinde de dinlenir (USB ile birlikte UART0). BOOT ucu GND'ye çekilince diyot RXD'yi de çeker, modül uyanır | Espressif donanım kılavuzu (Joint Download Boot; "UART0 dışını kullanın"); S3 ROM'unun iki yolu nasıl ayırdığı **okunamadı** | Çizimde bedava çare: modülün TXD'si GPIO43'e, ses verisi (I2S_DIN) GPIO44'e. Denenmedi. J7-8'e dış seri çevirici takılacaksa seri 1k |
| J | **"Mikrofon sussun" kuralının bedeli.** Saat siren ve kornayı kendi mikrofonuyla, bileklikte tanıyor; "Rehber" sözü de aynı mikrofonda. Konum alınırken güvenlik sesi duyulmaz | `docs/architecture/SES_TANIMA.md` §1 ve tablo satır 2–3 | Susturma varsayılan olmasın. İlk kartta mikrofon açık/kapalı sinyal gücü (C/N0) ölçülsün |
| K | **Acil çağrı sırası yazmıyor.** Konum alırken Wi-Fi susacaksa ve soğuk açılış 27 sn (açık gökyüzü) ise çağrı bekler | OZET.md (c) ve 2. not | Önce çağrı gider, sonra konum alınır, sonra ikinci ileti |
| L | **Para eksik.** OZET.md ≈10,7 $ yazıyor. En az alım, 7 yeni parça çeşidi ve SAW'ın zorunlu X-ray'i eklenince ≈28 $ ≈ 1.460 TL (hesap; KDV, kargo, anten, işçilik yok) | LCSC fiyatları; JLC C910729 sayfası "Standard Only, X-ray Inspection Required"; birim ücretler ve 51,51 TL/$ `uretim/OZET.md` | v14 zaten sınırın üstünde |

Küçük uyarılar:
- **RF yolu:** modül ancak x ≥ 37,9'da; dirsek yanındaki boş şerit x 6,6'da bitiyor. Anten oraya konursa arada en az ≈31 mm RF hattı olur (hesap). u-blox kısa hat ve başka RF parçasına en az 5 mm ister [M10S-IM s.80–81].
- **Su:** koruyucu kaplama ve döküm u-blox garantisini bitirir, sıvı modülün içine girmemeli [M10S-IM s.88].
- **BOOT sırası:** GPIO0 artık çıkış. Önce EN aşağı, sonra BOOT aşağı çekilsin; yoksa çalışan yazılım GND'ye kısa devre sürer (bacak ≈40 mA verebilir) [S3-DS s.65].
- **Hız:** besleme kesilince ayar belleği (BBR) silinir, modül 9600 bauda döner [M10S-IM s.25, 73]. Yazılım iki hızı da denemeli.
- **Uykuda yanlış uyanma:** RXD'deki her kenar modülü uyandırır [M10S-IM s.44]. İşlemci derin uykudayken bunu fark etmez (GPIO44 uyandırma bacağı değil); 13,8 mA pili ≈34 saatte bitirir. GPIO0 uykuda yüksek tutulmalı, her uyanışta NMEA var mı bakılmalı.

**Dört derdi birden çözen yol (A–D): fabrikada dizilmiş küçük ayrı kart** (modül + SAW + anahtar + diyot). Ana karta yalnız 4 tel gelir: 3V3, GND, RXD, TXD. Fiyatı okunmadı; dirsek yanındaki şeridi antenle paylaşır, sığdığı hesaplanmadı.

## 2. Ana kartta kalınacaksa küçültülmüş devre (hesap, denenmedi)

| Yer | OZET.md | Öneri | Neden |
|---|---|---|---|
| Yük anahtarı | TPS22917 + 1 nF | **TPS22916CYFPR** (C2680319, stok 5435, 0,40 $/5 adet). A2 VIN = 3V3, A1 VOUT, B1 GND, **B2 ON = RST_N** | 0,78 × 0,78 mm. 3,6 V'ta 3,2 mV/µs ≈ 313 µs/V: sınırın (25) 12 katı. En çok 120 mΩ (85 °C), u-blox sınırı 0,2 Ω [TPS22916 SLVSDO5F s.3, 5, 7; M10S-IM s.73]. JLC'de Standard + X-ray |
| Diyot | BAT54WS, SOD-323 | BAT54LP-7 (C134410, stok 4575, 0,19 $), DFN1006 | Aynı aile; belgesi açılmadı, 0,1–1 mA gerilimi okunmalı |
| 6. ve 7. uç 0 Ω | iki yer | Kaldır (7. uç doğrudan) | Yalnız yedek modül içindi; bkz. F |
| 10 µF | 0603 | 0402 olabilir | Gerilim altında sığası düşer; belgesinden bakılmalı |

## 3. İddia iddia

| No | Karar | Yeniden okunan | Düzeltme |
|---|---|---|---|
| 1 | doğru | M10S-DS (UBX-20035208 R08) s.17; LCSC C4153167: 1130, 9,8974 / 9,6524 $, en az 1; JLC 1125, Economic + Standard, MSL 4 | Yer payında en büyük ölçü kullanılsın: 10,7 × 9,8 × 2,7 mm + kopma çıkıntısı 0,6 |
| 2 | doğru | M10S-DS s.13; L76K kılavuzu PDF s.12 | Önerilen GPS + Galileo'da daha az: 10 + 2,2 ve 8 + 2,2 mA |
| 3 | doğru | M10S-DS s.13 (yalnız tipik sütunu var); TPS22917 SLVSDW8B s.6 | 46,62 µA → günde 1,09 mAh → %0,24 |
| 4 | doğru | M10S-DS s.11 not 16; TPS63802 SLVSEU9D şek. 10-30; TPS22917 s.4, 7 | Kendi hesabım: TI'ın kendi resminden 14–17 µs/V. Sınırın altında, anahtar gerekli. CT boş bırakılırsa ≈23 µs/V: o da yasak |
| 5 | doğru | M10S-DS s.11; M10S-IM (UBX-20053088 R05) s.77–79 | "Şart" bizim çıkarımımız; u-blox "may be required" diyor |
| 6 | doğru | SAFFB1G56AC0F0A Rev L s.2, 4; LCSC C910729: 3990, 0,2469 $ | JLC: yalnız Standard + zorunlu X-ray |
| 7 | **kısmen** | M10S-DS s.14: 20 ms doğru | Gerekçe zayıf: 20 ms düşme algısını bozmaz, LSM6DS3TR-C'nin 4 kB tamponu var [DS s.1, 35]. Asıl tehlike hattın kilitlenmesi ve modülü sıfırlayacak bacağın olmaması. Karar (UART) değişmez |
| 8 | **kısmen** | forums.quectel.com 59469, 3 ve 13 Ağu 2026 | Olay doğru. Eksik söylenen: hattaki öbür parçalar sağlam kalmış, hat 100 kHz'teymiş, VCC sabit 3V3'teymiş, V_BCKP hep besliymiş. Yani düşme algısına zarar örneği **değil**, "beslemesi kesilemeyen modül kurtulmaz" örneği. Quectel ortak hattı da destekliyor, UART'ı "olası çare" diye önermiş |
| 9 | doğru | M10S-IM s.44, 47; arayüz belgesi (SPG 5.10 R03) s.116–117 | "force" bayrağı şart; ayarlar BBR'ye yazılmalı |
| 10 | **kısmen** | M10S-DS s.10; M10S-IM s.46, 90 | İlk yarı doğru. "Bu yüzden besleme kesilmemeli" çıkmaz: Schottky RXD'yi zaten ayırıyor, GPIO44 yalnız giriş (≈45k + 2,2k, ≤0,07 mA). Bilerek kesme E'deki kurtarma yoludur |
| 11 | **kısmen** | BQ24075 s.8, 14, 28 | Sonuç doğru, sayılar biraz yüksek: EN1'in içindeki ≈285k aşağı çekme unutulmuş. 4,7k: 1,22–1,42 V; 22k: 2,20–2,57 V; bitti: 2,83–3,30 V (4,5–5,25 V). Eşik 2,75 değil **2,70 V**. Arızada CHG 2 Hz yanıp söner; tek okuma yetmez |
| 12 | **kısmen** | S3-DS v2.2 s.65–66 | Sonuç doğru, sayı 2,49 değil **2,45 V** (5,0 V'ta). İstasyon 4,75 V verirse 2,33, 4,5 V verirse 2,20 V: 2,43'ün altı. Boş pille istasyona koymak saati uyandırmayabilir. ADC'nin güvenilir aralığı 2,9 V'a kadar, ±50 mV |
| 13 | doğru | S3-DS s.32–33; BAT54WS DS30098 Rev. 14-2 s.2 (320 mV, 1 mA); M10S-DS s.12 (0,63 V; 8–40k) | — |
| 14 | doğru | M10S-DS s.9; L76K PDF s.15–17 | — |
| 15 | doğru | L76K PDF s.11, 12, 21, 26, 35 | G'deki besleme uyarısı eklenmeli |
| 16 | doğru | LCSC ürün ucu boş, sayfa "Page Not Found"; JLC 2169, 4,5746 $; C5117921: 1790, 2,5548 $ | Bkz. F |
| 17 | doğru | u-blox MAX-M8 sayfası (MAX-M8Q-0 yanında "NRND", yeni tasarıma MAX-M10); HIM UBX-15030059 R06 s.13 | — |
| 18 | doğru | DS UBXDOC-304424225-18248 R05 s.4, 10–14 | Gürültü 3 dB; M10S 1,5 dB + SAW 1,1–1,4 dB ile hemen hemen aynı: kazancı alan ve bağışıklık, duyarlık değil |
| 19 | **kısmen** | Çarpma doğru: 338 + 112 = 450 / 520 = %86,6. MIA-M10Q 4,5 × 4,5 × 1,0 mm (u-blox sayfası) | Yardımcı parçalar sayılmamış: 18 uçlu üstte ≈%95, MIA-M10Q ≈%78. "MIA üst yüze sığar" gösterilmedi. MIA'nın RF_IN sınırı da 0 dBm, SAW yine gerekir [MIA-DS s.12] |
| 20 | **kısmen** | Çarpımlar doğru: 1560, 1600, 1574,912 MHz. 20 MHz bugünkü deneme yazılımının değeri (`PocCamera.cpp:136`); v14'ünki yazılmamış | "Mikrofon susmalı" ölçülmedi ve bedeli var (J). Saat 1,02 ile 3,2 MHz arasında değiştirilse de ana banda en az bir çizgi düşüyor (hesap); çare uzaklık ve ölçüm |
| 21 | doğru | M10S-IM s.60, 64–67; PCN UBXDOC-199822977-208025, 3.6.2025 | Aynı PCN: eski hizmetin bakımı 31.5.2026'da bitti. Tahmin, önce uydu bilgisi indirilmişse ve modül hiç beslemesiz kalmamışsa işler |
| 22 | doğru | M10S-IM s.86–87 | Aynı kılıflı MAX-M8'in kılavuzunda "Hand soldering is allowed", 350 °C [HIM s.24]: elle lehim tahmini güçlendi |
| 23 | doğru | 13,8 × 3,24 / (3,7 × 0,9) = 13,4 mA → 33,5 saat (hesap; verim 0,9 tahmin) | — |

## 4. Okunamayan ve denenmeyen

- S3'ün yükleme kipinde UART0 gürültüsünün USB'yi etkilemesi: Espressif'te yazı bulunamadı. Eski ESP32'de GPS'in yüklemeyi bozduğunu anlatan forum sayfası bot denetimi yüzünden açılamadı; yalnız arama özeti görüldü.
- MAX-M10N-10B ve MIA-M10Q için satıcı: parça aramasında yok. u-blox sayfasında bütün modellerin yanında "This product is not longer available" yazıyor; yeni modelde de yazdığı için mağaza düğmesinin notu sayıldı (tahmin).
- Tuş direklerinin çapı belgede yok; 3 mm varsayıldı.
- Anten yalıtımı, gerçek açılış eğimi, uyku akımının en çoğu, bilekte konum süresi: ölçülmeden bilinmez.

Hesap betikleri: `/tmp/claude-1000/s/308307728502/scratchpad/v14/gps_nabiz/gnss-alici-curutme/is/` (`alt_yuz.py`, `alt_yuz3.py`, `ust_alan.py`, `yol_say.py`).