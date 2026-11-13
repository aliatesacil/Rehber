# REHBER — 47 × 41 × 9,85 mm için koşullu STM32 tam devre adayı

Güncel hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **en fazla 60 g**. Kasa dış sınırları önceki CAD kontrolünde hedefe uydu; tam elektronik montajı, ağırlık ve pil ömrü doğrulanmadı.

[KiCad projesi](full-candidate/rehber-v11-u575-3v3.kicad_pro), [şema](full-candidate/rehber-v11-u575-3v3.kicad_sch), [PCB](full-candidate/rehber-v11-u575-3v3.kicad_pcb), [BOM](full-candidate/BOM-CONDITIONAL.csv), [bağlantı kontrolü](candidate-check.json), [39 işlev pini](pin-allocation.csv).

![Gerçek KiCad işlemci sayfası](preview/rehber-v11-u575-3v3-mcu_core.png)

Önceki tek işlemci pin referansından farklı olarak bu dosya, kamera, nRF9151 GPS/LTE, eSIM, ses, iki titreşim motoru, güç denetimi, düğmeler ve Android USB servis arayüzünü içeren tam devrenin ayrı bir kopyasıdır. Önceki ESP32 devresi, derlenmiş ESP32/Nordic yazılımı ve Android uygulaması korunur. **Bu aday için çalışır STM32 firmware’i henüz yoktur; ESP32 ikilisi bu işlemciye yüklenemez.**

| Kontrol | Sonuç |
| --- | --- |
| Fiziksel parça / şema sayfası | 248 / 26 |
| Şema–native PCB bağlı pin–ağ eşleşmesi | 799, aynı |
| Şema ERC | 0 |
| Tam PCB DRC / açık bağlantı | 262 / 499 |
| Önceki parçaların korunan geometrisi | 231 |
| Geometrisi, değeri ve pin–ağı tamamen aynı kalan parçalar | 228 |
| Önceki kontrol edilen konumlardan korunan | 86 |
| Taslak konumda bulunan parçalar | 162 |
| Korunan önceki bakır yollar/vialar / alanlar | 60 / 4 |
| Bilerek bozulan devrelerin reddi | Yanlış BOOT0 pullup, eksik kamera izolasyonu, eksik çekirdek kondansatörü ve değişmiş DCMI bit sırası |

DRC bulgularında gerçek kısa devre, açıklık, kenar mesafesi ve montaj alanı ihlalleri bulunur. Yeni MCU, 14 kondansatör ve iki SWD test pedi kart sınırı dışında taslak konumdadır. Önceki 86 konumun değişmemesi, yeni işlemcinin besleme mesafeleri veya tüm kartın uygunluğu için kabul değildir. ERC 0, gerilim toleranslarını, zamanlamayı, HDI üretimini ve işlevsel yazılımı doğrulamaz.

İşlemci adayı **STM32U575OIY6Q / WLCSP90**; tam sipariş kodunun bulunabilirliği ve üretim kabulü açık. Ana GPIO, VDDIO2, USB, analog, referans ve yedek besleme uçları mevcut **MCU_3V3** ağına bağlanır. Dahili LDO kullanılır; kullanılmayan SMPS besleme/anahtarlama/toprak uçları GND olur. Bu seçim mevcut kamera ve UART çeviricilerini, OE bağlantılarını ve 3,3 V motor/güç kumandasını korur. Önceki 1,8 V planındaki koşullu 15 parçalık kamera çeviricisi kaldırılması uygulanmadı: kapalı kamera rayındaki donanım izolasyonu korunmalıdır.

Mevcut 22 µF bulk ve bir VDD 100 nF kondansatörü korunur. Diğer VDD, VDDIO2, USB, VBAT, VDDA ve VREF+ için bypass; her VDD11 için 2,2 µF ve önerilen ek 100 nF eklenir. C1111/C1112 için **±%20, en az 10 V, 3 MHz’de ESR <20 mΩ** şartı geçerlidir. BOM’da doğrulanmış yeni MPN seçilmiş sayılmaz: etkin kapasite/DC bias, tolerans, ESR ve tedarik kontrolü açık. Bulk kondansatörün etkin kapasitesi de doğrulanmalıdır. LDO seçiminin batarya etkisi ölçülmedi.

**R203**, STM32’nin aktif yüksek BOOT0 girişini normalde düşük tutar; J201’in 5. ucu artık **MCU_BOOT0**. Eski ESP programlama adaptörünün mantığı aynı değildir. **C211 1 µF yerine 100 nF** olur; NRST ve mevcut TPS3808 süpervizörü korunur. İki ayrı test pedi PA13/SWDIO ve PA14/SWCLK sağlar; GND, 3,3 V ve reset mevcut servis pedlerinden alınır. Gerçek fikstür erişimi, SWD/option-byte işlemi ve reset zamanlaması doğrulanmalıdır.

Dahili osilatörlere dayalı saat planı henüz uygulanmadı. DCMI/GPDMA kamera, USART2 modem, SAI2 ses, I²C1 güç/kamera kontrolü, PWM ve USB/ADC fonksiyonları için üretici pin tablosuyla eşleşen 39 uç ayrılır. Kamera reset/PWDN mevcut IOX üzerinden kalır. Önceki USB devresinde VBUS algılama bulunmadığı için yeni USB attach, telefon güç davranışı ve uyku düzeni ayrıca tasarlanıp doğrulanmalıdır; şema korunması Android işlevinin STM32’de çalıştığı anlamına gelmez.

ESP’ye özgü altı fiziksel parça kaldırılır: J202 anten konektörü, C216/C217/L203 RF ayarı, R204/R205 strap dirençleri. LTE/GNSS RF devreleri aynı kalır. Yeni MCU+besleme+test pedlerinin gerçek yerleşimi ve kaçışı tamamlanmadan yalnız küçük işlemci paketinden tüm kart için alan, ağırlık veya pil kazancı yazılmaz.

Üretici kaynakları: [ST DS13737](https://www.st.com/resource/en/datasheet/stm32u575oi.pdf) (önceki kaynak paketinde Rev10; WLCSP90 haritası, p152–153 çekirdek kapasitesi, p238–239 NRST); [AN5373 besleme](https://www.st.com/content/st_com/en/technical-documents/an5373-getting-started-with-stm32u5-mcu-hardware-development-stmicroelectronics_asset/chunk-002-topic-an5611-power-supply-schemes.html); [AN5373 SWD](https://www.st.com/content/st_com/en/technical-documents/an5373-getting-started-with-stm32u5-mcu-hardware-development-stmicroelectronics_asset/chunk-007-topic-an5373-an5611-swd-pin-assigt.html). Resmi ST PDF ile önceki distribütör PDF’inin byte kimliği doğrulanmadı; aynı teknik Rev10 bilgileri esas alındı. AN5373 sayfaları bu aşamada resmi ST sitesinden kontrol edildi.

Sıradaki mühendislik işleri: tüm yeni besleme parçaları dahil native WLCSP güç/HDI kaçış hücresi ve montaj rezervleri; tam iki yüzlü yerleşim/yollar; kamera/OCR/GNSS/ses/Android uygulamasının gerçek ARM derlemesi; pil, RF/eSIM/IMEI, kasa ve erişilebilirlik doğrulamaları. Fiziksel numune şu anda mevcut değil. **Tam sığma, ≤60 g, uzun şarj süresi ve üretim hazır olma iddiası yoktur.**
