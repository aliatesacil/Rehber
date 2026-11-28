# Telefonsuz GPS/GNSS alt devresi

21 parça eklendi: **MIA-M10Q-00B** alıcı, **TPS22992RXPR** güç anahtarı, **TXU0202DTTR** UART izolasyonu, RTC kristali, besleme/varsayılan seviye elemanları ve pasif anten bağlantısı. Alıcı 53 pad'li gerçek footprint ile birleşik PCB'ye aktarıldı. Anten seçilmedi; dolayısıyla bu henüz konum aldığı doğrulanmış bir GPS donanımı değildir.

## Güç ve bağlantılar

- Alıcının VCC ve V_IO pinleri aynı anahtarlanan 3,3 V kaynağa bağlıdır. VIO_SEL açık bırakılır. Bu yapı, 3,3 V tasarımında iki beslemeyi birlikte kapatmaya izin verir.
- V_BCKP, 0 Ω üzerinden sürekli açık **regüle 3,3 V** hattından beslenir. 4,35 V pil hücresine doğrudan bağlanmaz. Bütün sistem ship/off durumunda 3,3 V kaybolursa yedekleme de kaybolur.
- Q13FC1350000200 RTC kristali u-blox'un önerdiği parçalardan biridir. İki ucunda dış yük kondansatörü yoktur. Epson çizimine göre pad'ler 1,0 × 1,8 mm ve merkez aralığı 2,5 mm; ortadaki 1,5 × 1,8 mm alanın altında devre izi bulunmamalıdır. Bu yasak alan footprint içine işlendi; tam yönlendirmede ve montaj incelemesinde korunmalıdır.
- UART yönleri: MCU GPIO37 → TXU0202 A1/B1Y → alıcı RX; alıcı TX → TXU0202 B2/A2Y → MCU GPIO36. İki besleme alanı ayrı tutulur; OE alıcı açılmadan ve kapanmadan önce LOW olur.
- Pin genişleticide P05/bit5 `GNSS_EN`, P13/bit11 `GNSS_IO_EN`, P17/bit15 `GNSS_PG` olarak atanır. Son ikisi önceki boş pinleri kullanır. Çıkış maskesi `0x0BFF`, giriş maskesi `0xF400` oldu; yazılım başlığı ve sürücü birlikte güncellendi.
- PG'nin 100 kΩ pullup'ı `GNSS_EN` hattına bağlıdır. GNSS kapalıyken PG pullup'ı sürekli akım çekmez. Açıkken PG pinini geçerli kılan VBIAS beslemesi mevcut olmalıdır.

TPS22992'nin **PG çıkışı, çıkış gerilimini ölçmez; geçiş MOSFET'inin açıldığını bildirir.** Sürücü bunu konum veya gerçek hat gerilimi onayı saymaz. RX tarafındaki bilgiler ayrıca protokol ve konum geçerliliği denetiminden geçmelidir.

## Donanım sınırları

Alıcının başlangıçta 100 mA isteyebileceği belirtilir. Besleme yolundaki toplam seri direnç 0,2 Ω'u aşmamalıdır. TPS22992 için 3,3 V VBIAS/VIN koşulunda azami RON, −40…85 °C aralığında 12 mΩ'dur; iz, via ve bağlantıların kalan payı gerçek PCB üzerinde hesaplanmalıdır. İncelenen TPS22919'un 3,6 V'ta aynı sıcaklık aralığındaki 200 mΩ sınırı bu payı bırakmadığı için seçilmedi.

**V_IO yükselme hızı 25…35000 µs/V aralığında olmalıdır.** Çok hızlı yükselme u-blox tarafından hasar riski olarak belirtilir. CT için 2,2 nF/50 V C0G seçimi bu nedenle adaydır; 3,3 V besleme, yük ve toleranslarla osiloskopta doğrulanmadan onaylanmış sayılmaz. TI'nin yaklaşık formülü 5 V VBIAS içindir. CT pininde 15 V oluşabildiğinden en az 30 V kapasitör gerekir; modem anahtarının 4,7 nF CT kondansatörü de 50 V olarak düzeltildi.

Alıcının donanım yedekleme akımı 3,3 V'ta **tipik 28 µA**; bu ölçülmüş bileklik tüketimi veya pil süresi değildir. Çevirici, anahtar, işlemci, expander ve bütün regülatörlerin tüketimleri ayrıca hesaba katılır.

## Yazılım

`firmware/esp32/RehberV10/GnssPower.h`, UART'ı ayırır, alıcı beslemesini kapatıp yeniden açar, en az 20 ms ve iki ardışık PG okumasından sonra UART arayüzünü etkinleştirir. Başlangıç zaman aşımı 200 ms; çalışma sırasındaki PG kontrol aralığı 50 ms'dir. Kapanırken önce UART izolasyonu uygulanır. Hata kilitlenir; otomatik yeniden başlatma döngüsü yoktur.

I²C arızasında fiziksel expander RESET kullanılır. **Bu, expander tarafından kontrol edilen diğer çevrebirimleri de kapatır.** Uygulama bu durumu tüm ilgili alt sistemlere bildirmeli ve onları yeniden başlatmalıdır. Bu modül GPS konfigürasyonu, UBX/NMEA çözümlemesi, rota kararı veya hedef ESP32 HAL'i değildir. `interfaceReady()` yalnız alıcıyla konuşmaya başlanabileceğini ifade eder.

23 host senaryosu; komut/okuma hataları, zaman aşımı, PG kararsızlığı/kaybı, yeniden başlatma, kapanış, sayaç taşması ve gerçek expander adaptöründeki bit eşlemelerini kapsar. Değişen expander sürücüsünün 79 testi de yeniden çalıştırıldı. Gerçek kart ve UART dalga biçimleri test edilmedi.

Hedef program artık `GnssReceiver` ve `Esp32GnssSerial` üzerinden UART1'i GPIO36/37'ye bağlar; 38400 baud ile UBX-NAV-PVT sorgular. `GnssPower` tek başına konum çözümleyici değildir; yeni katman checksum, kalite ve yaş kontrolünü ayrıca yapar. 40 parser/alıcı ve 16 UART adaptörü senaryosu geçti; ESP32-S3 binary'si üretildi. [Komutlar ve filtre sınırları](../../../firmware/esp32/RehberV10/TARGET.md#gnss-alımı-ve-konum-filtresi). Fiziksel alıcıyla test, sahada rota yönlendirmesi, anten ve RF doğrulaması hâlâ eksiktir.

## Anten ve mekanik durum

J301, KiCad kütüphanesindeki U.FL-R-SMT-1(10) bağlantı adayıdır; yalnız pasif anten içindir, DC anten beslemesi verilmez. Konnektörün güncel üretici sayfası araçtan okunamadı. Kütüphane eşleşme uyarısının 32 katmanlık keepout'un altı katmana daraltılmasından kaynaklandığı belirlendi. Pad geometrisi korunup yasak alan bütün altı fiziksel bakır katmanına uyarlandı; uyarı bastırılmadan giderildi. Kristal için de bileşenin bulunduğu bakır yüzünde merkez bölgeye iz/via/bakır yasağı eklendi. Mated yükseklik, kablo çıkışı, gerilme önleme ve bilekte RF performansı doğrulanmalıdır.

Taoglas FXP611 (38 × 37 mm) 24 mm kordona sığmaz; ayrıca metal/ana ground düzleminden en az 10 mm açıklık ister. FXP612 (76 × 47 mm) de kordona sığmadığı için uygun aday sayılmadı. Küçük chip antenler, gövde/ground/insan dokusuyla birlikte yeniden eşleme ve ölçüm gerektirir; henüz seçilmiş anten yoktur.

U301 için PCB'nin alt yüzünde (gövde koordinatlarıyla) 40,25 / 28,75 mm merkezli aday konum kullanıldı. Bu konum eski GNSS rezervine dayanır; bütün besleme, kristal ve RF elemanları yerleşmeden sığma sonucu çıkarılamaz. LTE yakınında ek SAW filtre gerekebilir; izolasyon ve desense ölçümü yapılmadı. **60 g toplam ağırlık ve çalışma süresi doğrulanmadı.**

Kaynaklar: [u-blox veri sayfası R08](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf), [u-blox entegrasyon kılavuzu R05](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf), [TI TXU0202](https://www.ti.com/lit/ds/symlink/txu0202.pdf), [TI TPS22992](https://www.ti.com/lit/ds/symlink/tps22992.pdf), [Epson FC-135](https://download.epsondevice.com/td/pdf/app/FC-135_en.pdf), [FXP611](https://www.taoglas.com/datasheets/FXP611.07.0092C.pdf), [FXP612](https://www.taoglas.com/datasheets/FXP612.07.0095A.pdf).

GNSS hız/hareket yönü ve doğruluk alanları deneysel rota/titreşim oturumuna bağlandı. RAM/kalıcı NVS RBR2 yükleme, koridor ve yön denetimleri hedefte derlendi. [Rota sınırları](../../../firmware/esp32/RehberV10/TARGET.md#deneysel-rota-ve-titreşim-oturumu); gerçek anten/konum veya yürüyüş testi yapılmadı.
