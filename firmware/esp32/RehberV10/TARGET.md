# ESP32-S3 kart devreye alma firmware'i

**Ses donanımı eşleşmesi:** Varsayılan `v10` ve `pico1-n8r2` dosyaları 3 dB kazançlı TQFN devresi içindir. [Küçük WLP adayı](../../../hardware/v10/research/audio-wlp-candidate/README.md) için `python3 scripts/firmware/build_v11_pico1_firmware.py --audio-wlp`, ayrı `release/firmware/pico1-wlp-audio6` çıktısı üretir. Bu profil 6 dB donanıma sayısal 3 dB azaltma uygular; yalnız flash boyutunu seçmek ses profili seçimi yerine geçmez. Her iki ses profili için 9 senaryo ve tüm PCM16 örnekleri test edildi; fiziksel ses ölçülmedi.

**READ çekim onayı:** [İki basışlı okuma akışı](READ_WORKFLOW.md) artık GPS saatini hazırladıktan sonra Türkçe hazır açıklamasını tamamlar ve 30 saniye içinde yeni basış bekler. Kamera yalnız ikinci basışla açılır; bekleme sırasında basılı tutulan düğme çekim başlatmaz. 76 oturum, 62 ses ve 17 bütünleşik senaryo geçti; fiziksel kullanım henüz denenmedi.


PICO-1-N8R2 adayı için [ayrı 8 MB derleme profili](../../../hardware/v10/research/pico1-candidate/firmware/README.md) eklendi. Varsayılan profil 4 MB olarak kalır. Açılış bellek kontrolü seçilen profile göre yapılır; 2 MB PSRAM kapasitesi heap toplamı yerine `esp_psram_get_size()` ile sorgulanır. Fiziksel çalışma henüz doğrulanmadı.

`RehberV10.ino`, yeni kart için derlenen kart devreye alma, kamera yakalama, GNSS konum okuma ve deneysel rota/titreşim ve modem devreye alma programıdır. Tam yardımcı bileklik uygulaması değildir. Açılışta modem güç anahtarlarını, şarj izin çıkışını, motorları, kamera saatini ve üç I²S çıkışını LOW yapar; kontrol genişleticiyi fiziksel resette tutar. GPIO kurulumu, 4 MB flash / 2 MB PSRAM kontrolü ve I²C başlatma başarılıysa genişleticiyi, rota kaydını ve modem için ADC ölçüm altyapısını hazırlar. Kamera/GNSS otomatik açılmaz; şarj veya modem başlatılmaz.

## Derleme

`bash scripts/hardware/build_v10_firmware.sh`

Espressif Arduino core **3.3.2** sabittir. ESP32-S3, 4 MB QIO flash, QSPI PSRAM, `no_fs` menü seçeneği üzerinde projeye ait `partitions.csv` bölüm tablosu, donanımsal USB CDC seçenekleri kullanılır. CLI/config yolu için `REHBER_ARDUINO_CLI` ve `REHBER_ARDUINO_CONFIG` değişkenleri kullanılabilir. SDK kurulum yolu pakete dahil edilmez; mevcut `.tools/esp32.yaml` yerel geliştirme ortamına özgüdür.

[Derleme kaydı](../../../hardware/v10/electrical/reports/target-build.json), kaynak ve binary SHA256 değerlerini içerir. Güncel program boyutu hedef derleme günlüğünde kayıtlıdır; derlemedeki statik bellek sayıları çalışma anında ayrılan kamera framebuffer/PSRAM, UART tamponları veya nihai uygulamanın toplam bellek ihtiyacı değildir. SDK başlıklarından aggregate-initializer uyarıları görülür; proje kaynaklarında derleme hatası yoktur.

Çıktılar [release/firmware/v10](../../../release/firmware/v10) içindedir: uygulama, bootloader, partition tablosu, 4 MB birleşik görüntü, ELF ve map. Dosyalar oluşturuldu; hiçbir fiziksel cihaza yazılmadı. Eski çift işlemcili v03 donanımının pinleriyle uyumlu değildir. Herhangi bir flash komutu bu akışta çalıştırılmaz.

## USB servis komutları

[Android hücresel ayar kurulumu](../../../hardware/v10/research/android-cellular-settings/README.md): `K` yalnız protokol kimliğini döndürür; `P`, READ basılı ve tüm çevre birimleri boşta iken RCF1 kalıcı ayar aktarımını açar. Başarı yalnız NVS commit ve geri okuma doğrulamasından sonra bildirilir. `routes` bölümündeki ayrı `cellular` namespace kullanılır; rota korunur. NVS şifrelenmemiş prototip depolamadır.

[Android USB rota aktarımı](../../../hardware/v10/research/android-usb-route/README.md) ve kalıcı rotayı READ ≥3 saniye ile başlatma eklendi. İki kısa sol darbe isteğin kabulüdür; konum/yön hazır işareti değildir. STOP iptal eder. Fiziksel bağlantı henüz denenmedi.

| Komut | Davranış |
|---|---|
| `?` | Genişletici/kamera/GNSS durum ve hata kodları; kısa yardım |
| `c` | Kamera güç dizisini uygula; SCCB ürün/revizyon/üretici kimliği oku; sonra kamerayı kapat |
| `p` | 1600 × 1200 JPEG yakala, RAM'de tut, kamerayı kapat |
| `g` | GNSS güç dizisini ve UART üzerinden konum sorgusunu başlat |
| `m` | Kamera/GNSS/rota kapalıyken modem güç ve PWRKEY sırasını başlat |
| `a` | Modem STATUS ve bekleme şartları sağlandıysa tek AT sorgusu gönder |
| `j` | Başarılı AT denemesinden sonra SIM/EPS şebeke durumunu izle; veri oturumu açmaz |
| `b` | Geçerli APN ve güncel SIM/EPS kaydıyla IPv4 veri oturumu iste; APN modem belleğine yazılır |
| `t` | READ basılı, kamera/GNSS/rota/modem kapalıyken 200 ms ses denemesi başlat |
| `w` | Aynı koşullarda saklı sentetik OCR konuşmasını MP3 üzerinden oynat; canlı OCR yapmaz |
| `o` | READ basılıyken saklı JPEG’i yapılandırılmış OCR servisine LTE/TLS ile gönder; hazır ve boşta PDP gerekir |
| `q` | OCR aktarımında acil iptal; diğer durumda modem hazırsa PWRKEY ile normal kapanış iste |
| `z` | SYS/PRE/LTE hatlarını taze ADC örnekleriyle ölç; nominal bölücü oranıyla mV raporla |
| `n` | Güncel konum, hareket yönü ve hızını USB üzerinden raporla |
| `u` | READ basılıyken RBR2 rotasını yalnız RAM belleğe yükle |
| `H` | Salt okunur USB rota protokol kimliği ve en fazla 912 bayt sınırı |
| `F` | READ basılıyken kalıcı RBR2 kaydı; geri okuma sonrası CRC32 içeren alındı yanıtı |
| `U` | READ basılıyken RBR2 rotasını kalıcı flash alanına yükle; geri okuyarak doğrula |
| `v` | Boşta yüklü rotayı başlat; etkin rota yeniden başlatılmaz; GPS ve hareket yönü doğrulanana kadar bekle |
| `x` | Rota/titreşimi durdur; GNSS arayüzünü ayır, beslemeyi kapat ve eski konumu sil |
| `s` | Sesi sustur; modemi acil kes; rota/titreşimi durdur; GNSS'yi kapat; kamera isteğini iptal et ve görev temizlenince sıralı kapanışı tamamla |
| `r` | Sesi sustur; modemi acil kes; GNSS'yi kapat; kamera Off/Fault ise ortak genişleticiyi yeniden başlat; kamera aktifse önce kapat, ardından tekrar `r` gerekir |

USB raporlaması bağlantı veya boş tampon beklemez; yoğunlukta mesaj düşebilir. UART0 konsolu kullanılmaz çünkü GPIO43/44 modem arayüzüne ayrılmıştır. Meşgulken yinelenen `c`, mevcut isteği iptal etmez. Kimlik okuması 0x30 SCCB adresinde sensör bankasını seçer, dört kimlik baytını okur ve DSP bankasını geri seçer. Okuma başarısızsa kısmi/eski kimlik yayımlanmaz. PIDH=0x26 ve üretici=0x7FA2 yalnız aile tanımasıdır; revizyon baytı raporlanır, lens/modül uyumluluğu veya görüntü başarısı kanıtlanmaz.

## Donanım katmanı ve sınırlar

`BoardI2c` GPIO5/6 ve 100 kHz kullanır; Wire işlem zaman aşımı 5 ms'dir. Expander okumaları repeated START, SCCB adres fazı STOP kullanır. Tek Arduino loop görevi bus sahibidir; başka görevden erişim reddedilir. Wire veya I²C sürücüsü başka yerden paralel kullanılmamalıdır. Bu sahiplik kuralı kaldırılırsa Wire'ın mutex beklemesi 5 ms sınırına tabi değildir.

`ClockOnlyCameraSignals`, GPIO11 üzerinde 20 MHz, 1 bit çözünürlük ve %50 görev oranı için LEDC kanal 0 kullanır. Kapanışta LEDC ayrılır ve pin LOW yapılır. **Tek başına bu adaptör DMA yönetmez.** Yeni `CaptureCameraSignals` ve `CameraCapture` görev sahipliğini ekler; [JPEG yakalama notuna](CAPTURE.md) bakın. Ölçülen saat, elektriksel dalga biçimi veya çalışan sensör iddiası yoktur.

16 mocked GPIO/Wire/LEDC senaryosu; başlatma hatası, NACK, eksik okuma, eski değerin reddi, yanlış görev erişimi, SCCB bankasını geri seçme, saat frekansı uyuşmazlığı ve çıkışları kapatmayı denetler. Bunlar 361 taşınabilir sürücü testinden ayrı raporlanır. Gerçek ESP32 derleme/link kontrolü de geçmiştir; fiziksel çalışma, watchdog, ADC kalibrasyonu, gerçek GNSS bağlantısı, I²S elektrik/akustik doğrulaması, gerçek görüntü doğrulaması, LTE/PDP/TLS/OCR fiziksel doğrulaması ve Android entegrasyonu eksiktir.

API kaynakları: [Espressif I²C](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2c.html), [LEDC](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/ledc.html). Uygulama, kurulu 3.3.2 kaynaklarıyla derlendi; güncel doküman tek başına sürüm uyumluluğu kanıtı olarak kullanılmadı. Sensör kimlikleri [OmniVision V2.2, tablo 13](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf) esas alınarak okunur.

Yeni yakalama/SCCB katmanında ayrıca 20 deterministik senaryo geçer. SDK'nın standart SCCB nesnesinin binary'ye girmediği linker map ile denetlenir; her SDK güncellemesinde yeniden kontrol gerekir.

## GNSS alımı ve konum filtresi

`Esp32GnssSerial`, UART1'i GPIO36 RX / GPIO37 TX üzerinde 38400 baud, 8N1 ile açar. Bu hız alıcının [varsayılan ayarıdır](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_IntegrationManual_UBX-21028173.pdf); farklı kaydedilmiş alıcı ayarlarını otomatik düzeltmez. Güç/izolasyon sürücüsü hazır olmadan sorgu gönderilmez. Her saniye [UBX-NAV-PVT](https://content.u-blox.com/sites/default/files/u-blox-M10-SPG-5.10_InterfaceDescription_UBX-21035062.pdf) sorgulanır; kalıcı konfigürasyon yazılmaz. Diğer UBX mesajları ve NMEA metni konum olarak kullanılmaz.

`GnssPosition` en fazla 92 bayt NAV-PVT yükü tutar; uzunluk, iki checksum baytı, 3D fix, `gnssFixOK`, `invalidLlh`, koordinat aralığı, en az dört uydu ve 0–10 m arası pozitif yatay doğruluk tahminini denetler. Bunların son ikisi bu proje için başlangıç filtreleridir; yaya yönlendirmesi doğruluk onayı değildir. Konum zamanının ilerlediği iki mesaj gerekir. Tekrarlanan zaman konumu yenilemez; ters/büyük sıçrama ve aynı anda gelen birikmiş mesajlar yeniden edinim gerektirir. 2,5 saniyelik yaş sınırı dolunca konum verilmez. GPS haftası ve `millis()` taşmaları ele alınır; bu, GNSS sahteciliğine karşı koruma veya mutlak UTC doğrulaması değildir.

Her ana döngü geçişinde en fazla 128 bayt işlenir; UART okuması beklemez. Döngü aralığı 200 ms'yi aşarsa tampon/konum temizlenir. 256 bayttan fazla birikme, çerçeve/parite hatası, taşma veya kısmi sorgu yazımı alıcıyı kapatır; kendiliğinden yeniden başlatmaz. I²C hatasında ortak genişleticinin fiziksel reseti, kamera ve GNSS durumlarına yansıtılır. UART bırakılmadan önce arayüz izolasyonu uygulanır.

40 parser/alıcı ve 16 IDF UART adaptörü senaryosu ASan/UBSan ile geçti; bunlar gerçek UART dalga biçimi veya uydu alımı testi değildir. `n` komutu koordinatları yalnız USB üzerinden, açık istek üzerine gösterir. Deneysel rota oturumu bu veriyi aşağıdaki ek filtrelerle kullanır. `g` sonrasında GNSS, `x`/`s`/`r` veya hata gelene kadar açık kalır; rota oturumu varış veya titreşim hatasıyla sonlandığında da kapanır; pil ömrü bu derlemeden hesaplanamaz.

## Deneysel rota ve titreşim oturumu

`RouteGuidance` 2–100 noktalı, CRC32 korumalı RBR2 verisini kabul eder. Ardışık noktalar 25–200 m aralıkta olmalı; başlangıç Straight, son nokta Arrived olmalıdır. Ara noktaların sol/sağ/düz işaretleri koordinatların dönüş yönüyle karşılaştırılır. 135°'yi aşan dönüşler bu işaret kümesinde desteklenmez. Yükleme sırasında oturum durur; bozuk veri önceki rotanın yerine geçirilmez.

Yeni yön işareti için yatay doğruluk tahmini en fazla 5 m, hız 0,8–3,5 m/s, hız doğruluk tahmini en fazla 0,5 m/s ve hareket yönü doğruluk tahmini en fazla 20° olmalıdır. Hareket yönü beklenen rota doğrultusundan 45°'den fazla saparsa işaret bekletilir. Bu bir pusula değildir: durağan halde yönlendirme başlatamaz. Son noktada varış deseni için hareket yönü şartı aranmaz, ancak konum ve hızın diğer kontrolleri korunur.

Rota koridoruna uzaklık ile bildirilen yatay doğruluk tahmininin toplamı 20 m'yi aşarsa titreşim kesilir. Noktaya uzaklık ile aynı tahminin toplamı 12 m içinde iki ayrı, ilerleyen GNSS ölçümü gerekir. Bunlar saha testiyle onaylanmış sınırlar değildir; tahminler gerçek hata için kesin üst sınır sağlamaz. İşaretler bir dönüş noktasına yaklaşmayı bildirir; kaldırım, engel veya güvenli karşıya geçiş kararı vermez.

Bir işaret tamamlanmadan sonraki noktaya geçilmez. İşaret sırasında yönün değişmesi dönüşün doğal sonucu olabilir; bu sırada yeni yön açısı şartı uygulanmaz, fakat konum yaşı/kalitesi ve koridor denetimi sürer. Konum kaybı, eski veri, rota dışına çıkma veya STOP bekleyen/çalan deseni iptal eder. GPS ve yön geri geldiğinde nokta doğrulaması yeniden gerekir; eski işaretler sıraya alınmaz.

Motor GPIO7/8 çıkışları tek tek sürülür; ikisi birlikte etkinleştirilmez. Aktif desen sırasında ana döngü 50 ms'den fazla aksarsa sürücü hata durumuna geçer ve dönüşte çıkışları kapatır. İşlemci tamamen kilitliyken kapanmayı bu yazılım tek başına sağlayamaz; donanımsal watchdog/reset davranışı henüz ölçülmedi. Varış deseni tamamlandığında veya titreşim sürücüsü hata verdiğinde GNSS kapatılır.

Fiziksel STOP ilk düşük okumada modemi acil keser, rota/titreşim ve GNSS'yi durdurur; kamera iptal edilir. Yeniden başlatma için düğmenin en az 20 ms bırakılması ve açık bir komut gerekir. Kamera/GNSS/rota başlatma komutları STOP basılıyken reddedilir. USB `s`/`x`/`r` de rota oturumunu durdurur. Yükleme sırasında USB baytları ikili veri olduğundan bu sırada fiziksel STOP kullanılmalıdır.

### USB rota yükleme

USB servis bağlantısıyla, kamera ve modem kapalıyken READ düğmesini tutarak:

```sh
python3 scripts/common/route_upload.py kendi_rotam.json --port /dev/ttyACM0 --v10-ram
```

JSON'da `walked_and_reviewed: true` yalnız gerçekten yürünerek kontrol edilmiş bir rota için kullanılmalıdır. Depodaki şablon gerçek rota değildir. Başarılı `OK-V10-RAM` yanıtından sonra READ bırakılır; sessiz USB hattında en az 1 saniye sonra `v` komutu verilebilir. `?` rota durumu, hedef nokta ve toplam nokta sayısını gösterir.

`--v10-ram` ile yüklenen rota **yalnız RAM'dedir**. Yeniden başlatmada bu geçici rota kaybolur; daha önce flash'a kaydedilmiş rota varsa o geri yüklenir. Eski v0.2 yükleme protokolünün flash kayıt onayıyla karıştırılmaması için ayrı READY/OK cevapları kullanılır. Boyut sınırı 912 bayt, toplam yükleme süresi 10 saniye, döngü başına işleme sınırı 64 bayttır. Sonuç veya iptal sonrasında kalan baytlar, READ bırakılıp hat 1 saniye sessiz kalana kadar komut olarak yorumlanmaz.

62 rota/yükleme ve 4 GPIO adaptörü senaryosu geçer. Bunlar GNSS, motor ve düğme numunesi üzerindeki testlerin yerine geçmez. Android/BLE yükleme, adres arama/yeniden rota hesaplama ve gerçek erişilebilirlik/saha doğrulaması tamamlanmadı.

USB yükleyicinin eski flash protokolünü ve yeni RAM/flash protokollerini ayırt etmesi dahil 8 Python testi geçti. Gerçek USB yükleme yapılmadı.


### Kalıcı rota kaydı

```sh
python3 scripts/common/route_upload.py kendi_rotam.json --port /dev/ttyACM0 --v10-flash
```

Bu seçenek `U` / `READY-V10-FLASH` / `OK-V10-FLASH` protokolünü kullanır. RAM yüklemesindeki READ, STOP, kamera kapalı ve hat boşaltma şartları aynıdır. Motorlar ve GNSS önce durdurulur. En fazla 912 bayt veri CRC32, uzunluk, koordinat, nokta aralığı ve dönüş geometrisiyle doğrulanır; ardından NVS blob yazımı ve commit yapılır. Handle kapatılıp yeniden açılır; veri geri okunur, bayt bayt karşılaştırılır ve tekrar doğrulanır. Ancak bundan sonra başarı cevabı verilir ve RAM rotası değiştirilir. Başarısız yüklemede eski RAM rotası korunur ve oturum durmuş kalır.

Açılışta kayıt aynı doğrulamadan geçer. Eksik, okunamayan, fazla uzun veya bozuk kayıtla rota başlatılmaz. Geçerli kayıt yüklense de motor/GNSS kendiliğinden başlamaz; `v` gerekir. `?` içindeki `bootStore`: 0 geçerli, 1 kayıt yok, 2 bozuk, 3 I/O/başlatma hatasıdır; yalnız açılış sonucunu bildirir. NVS başlatma hatasında uygulama otomatik silme yapmaz. RAM yükleme bu durumda kullanılabilir.

[Espressif NVS API](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32/api-reference/storage/nvs_flash.html) kalıcılık için commit gerektirir ve güç kesilmesi sırasında yazılan yeni kaydın kaybolabileceğini belirtir. Uygulama kesinti sonrası yalnız doğrulanan bir kaydı kullanır; eski/yeni kayıt veya kayıtsız durum mümkündür. Commit başarılı olup geri okuma/USB yanıtı başarısızsa cihaz hata bildirirken yeni kayıt flash'ta bulunabilir. Yeniden açılış yine oturum başlatmaz. CRC32 hata tespiti içindir; kimlik doğrulama veya şifreleme değildir. Koordinatlar bu geliştirme sürümünde şifrelenmeden saklanır.

`routes` NVS bölümü 0x3E0000 adresinde 64 KiB'dır; varsayılan `nvs` bölümünden ayrıdır. Arduino 3.3.2 çekirdeğinin varsayılan NVS başlatma hatasında yaptığı silme bu alana uygulanmaz. app0/app1 başlangıçları korunur; app1 0x1E0000 bayta küçültülür. Mevcut uygulama iki alana da sığar; OTA akışı henüz uygulanmadı. Üretilmiş partition binary'si, MD5, çakışma/hizalama, 4 MiB sınırı ve birleşik görüntüdeki uygulama/tablo içerikleri denetlenir. Eski bölüm tablosu üzerine yalnız uygulama binary'si yazılması yeni alanı oluşturmaz. Birleşik görüntünün yeniden yazılması rota verisini silebilir; bu akış cihazı flash'lamaz.

60 depolama/NVS senaryosu ASan/UBSan ile geçti: başlatma, açma, boyut/okuma, yazma, commit ve geri okuma hataları; tüm kısaltılmış kayıt uzunlukları; fazla uzun ve CRC geçerli fakat anlamsal olarak bozuk kayıt; kalıcı yükleme hatasında RAM rotasının korunması; açılışta otomatik başlamama. Bunlar gerçek flash yıpranması, güç kesintisi veya fiziksel USB deneyi değildir.


## Modem güç, ADC ve AT denemesi

`Esp32ModemPowerIo`, mevcut `ModemPower` sürücüsünü GPIO41 EN, GPIO42 bağlantı anahtarı, GPIO47 PG ve ortak I²C bus ile bağlar. ADC1 kanalları 0/1/3 sırasıyla GPIO1 PRE, GPIO2 LTE ve GPIO4 SYS içindir. 12 bit, 12 dB zayıflatma ve kanal başına curve-fitting kalibrasyonu kullanılır. [IDF oneshot](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/adc_oneshot.html) dönüş hataları veri olarak kabul edilmez; [kalibrasyon](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/adc_calibration.html) oluşturulamazsa ham-değerden varsayılan gerilim hesabına geçilmez. Modem başlatma kapalı kalır; diğer bağımsız servisler kullanılabilir.

Her hat okuması dört yeni örnek alır. Kalibre edilmiş pin mV ortalaması, 47 kΩ / 47 kΩ nominal bölücü oranıyla ikiyle çarpılır. ADC timeout/hata, ham doyum veya aralık dışı sonuçta çıkış değeri değiştirilmez. Bu eFuse tabanlı ADC kalibrasyonudur; monte edilmiş bölücünün toleransı, RC filtresi, yük geçişi ve sıcaklık hatası ölçülmedi. Yazılım ölçümleri hızlı RF akım darbelerini veya tüm aşırı gerilimleri yakaladığını iddia etmez. GPIO sürme hatasında iki güç çıkışını da kapatma tekrar denenir ve adaptör hata kilitler; donanım arızasında kapanış garantisi değildir.

`Esp32ModemUart` UART0 GPIO43 TX / GPIO44 RX, 115200 8N1, MCU tarafında akış kontrolü kapalı olarak kurulur. Kurulum modemin seviye dönüştürücüleri izole durumdayken yapılır; en fazla 20 ms TX bitiş beklemesi ve RX temizliği vardır. Başka bir UART0 sürücüsü varsa sahipliği alınmaz. Normal SDK/Arduino günlükleri bu porttan uzaklaştırılır; tanılama yalnız USB üzerinden verilir. Mevcut SDK'nın panic/ROM konsol davranışı ve fiziksel izolasyon ayrıca doğrulanmalıdır.

`m` sonrasında besleme sürücüsü gerilimleri ve yazmaçları doğrular; PWRKEY/STATUS zamanlarını `ModemLifecycle` yürütür. `?` içinde `modem=5` yalnız AT denemesine izin demektir. `a` eski RX verisini temizler, tek `AT\r` gönderir ve 2 saniye içinde ayrı `OK` satırı bekler. Echo/diğer tamamlanmış metin satırları sonuç değildir. UART/parite/çerçeve/taşma hatası, 512 bayttan fazla birikme, 127 karakterden uzun satır, geç servis veya zaman aşımı hata verir ve uygulama modemi acil keser. Döngü başına en fazla 128 bayt okunur. Tekrar deneme otomatik değildir.

`AT=0` boşta, 1 bekliyor, 2 yanıt alındı, 3 hatadır. `AT=2` SIM/eSIM, şebeke veya internet başarısı değildir. [Quectel AT kılavuzu](https://quectel.com/content/uploads/2024/02/Quectel_EG800Q-EUEG915Q-NA_AT_Commands_Manual_V1.0.pdf) sabit baud ve veri-modu akış kontrolü ayarlarını ayrı tanımlar. AT denemesi modem baud/profilini değiştirmez; uyumsuz kaydedilmiş ayarları otomatik düzeltmez. SIM/EPS sorgulaması aşağıdaki akışa bağlandı. APN/IPv4 veri oturumu aşağıdaki akışa bağlandı. eSIM profil yükleme, kimlik doğrulamalı APN ve IPv6 sonraki entegrasyondur. TLS/JPEG aktarımı artık o servis komutuna bağlıdır; fiziksel doğrulaması yoktur.

Bu devreye alma sürümünde modem oturumu kamera/GNSS/rota ile aynı anda çalıştırılmaz. Kamera kapandıktan sonra RAM'deki görüntü tutulabilir, fakat henüz modeme gönderilmez. Rota yükleme de modem kapalıyken yapılır. `q` PWRKEY normal kapanışını ister; `s`, `r` veya fiziksel STOP acil kesmedir, şebekeden düzenli ayrılma sayılmaz. Besleme hatası, çıkışlar kapatıldıktan sonra `powerFault` alanında korunur. Başarılı yeni güç başlatması bu kaydı sıfırlar. ADC adaptörü GPIO hatasına kilitlenirse yeniden açılış gerekir.

32 ADC/GPIO, 22 modem UART ve 33 AT ayrıştırıcı senaryosu ASan/UBSan ile geçti. Mevcut 53 güç ve 44 modem yaşam döngüsü senaryosu da yeniden geçti; ADC arızası nedeninin kapanıştan sonra korunması sınandı. Gerçek ADC doğruluğu, GPIO zamanlaması, modem açılışı, AT yanıtı veya şebeke deneyi yapılmadı.


### SIM ve EPS şebeke kaydı

`m` ile modem açılışı, `a` ile başarılı AT yanıtından sonra `j` denetimi başlatır. `ModemNetwork` sırasıyla `AT+CMEE=2`, `AT+CEREG=0`, `AT+CPIN?` ve `AT+CEREG?` gönderir. Aynı anda yalnız bir sorgu yürür; bu sırada ayrı `a` sorgusu reddedilir. `q`, `s`, `r` ve fiziksel STOP denetimi iptal eder. Denetim hatası, modem hâlâ normal kapanışa uygunsa PWRKEY kapanışı ister; yaşam döngüsü kapanışı tamamlayamazsa kendi zaman aşımı/acil kesme kuralları geçerlidir.

[Quectel AT kılavuzu, s.63 ve 142–143](https://quectel.com/content/uploads/2024/02/Quectel_EG800Q-EUEG915Q-NA_AT_Commands_Manual_V1.0.pdf), SIM hazır durumunu ve EPS kayıt kodlarını tanımlar. Yalnız `+CPIN: READY` ve son `OK` kabul edilir. PIN/PUK istendiğinde `SimLocked` olur; kod PIN denemez, SIM kilidini kaldırmaz ve eSIM profili yüklemez. SIM hata cevabı ayrı `SimUnavailable` sonucudur.

EPS sorgusunda `CEREG=0` onayından sonra yalnız `+CEREG: 0,<stat>` biçimi kabul edilir. 1 ev şebekesine, 5 dolaşımda kayda karşılık gelir; 3 kayıt reddidir. 0/2/4 ile kayıt beklenir. Dolaşım bilgisi gösterilir ama veri trafiği başlatılmaz. Kayıt kaybı satırı görüldüğünde önceki hazır bilgisi son `OK` beklenmeden geçersizleşir; yeni olumlu durum için tüm yanıt ve `OK` gerekir. Yinelenen/çelişen durum satırı, hatalı alan, eksik durum veya uzun satır hata sayılır.

Kayıt yaklaşık 2 saniyede bir, SIM yaklaşık 8 saniyede bir yeniden sorgulanır. `freshRegistered` yalnız kayıt yaşı 5 saniyeden, SIM doğrulama yaşı 10 saniyeden küçükken 1 olur. Sorgu süreleri ve cevaplar bu aralıkları etkileyebilir; yaş sınırı aşılırsa önceki olumlu sonuç kullanılmaz. SIM sorgusu için 5 saniye, diğer komutlar için 2 saniye yanıt sınırı ve döngü hizmetinde 100 ms gecikme sınırı vardır. Kesintisiz kayıt bekleme durumu 90 saniyede hata olur; otomatik açma/yeniden deneme yapılmaz.

`?` içindeki `network`: 0 boşta, 1 başlangıç, 2 kayıt bekliyor, 3 son kayıt sonucu olumlu, 4 hatadır. Durum 3 tek başına güncellik kanıtı değildir; `freshRegistered` de kontrol edilir. `fault`: 0 yok, 1 UART/iletim, 2 cevap zaman aşımı, 3 geç hizmet, 4 modem izni kayboldu, 5 geçersiz yanıt, 6 SIM kilidi, 7 SIM kullanılamıyor, 8 kayıt reddi, 9 kayıt bekleme zaman aşımı, 10 PDP kaybı. Bu sonuçların hiçbiri APN/PDP, DNS, TLS veya OCR sunucusuna erişim kanıtı değildir.

67 yeni SIM/EPS senaryosu geçti: 1–32 bayt parçalar halinde cevap, ev/dolaşım kaydı, PIN/PUK, SIM kaybı, kayıt reddi/kaybı, eskime, çelişen/eksik cevap, UART hatası, komut başlatma hataları, süre/sayaç taşması ve 90 saniyelik kayıt bekleme. Testler simüle edilmiş baytlarla çalışır; fiziksel SIM, operatör veya internet bağlantısı kurulmadı.


### APN ve IPv4 veri oturumu

Paketin varsayılan APN'si boştur; `b` bu durumda veri bağlantısı açmaz. Operatörün **bu eSIM/abonelik için verdiği** APN, yerel `firmware/esp32/RehberV10/ConfigPrivate.h` içinde tanımlanıp firmware yeniden derlenir. Örnek (gerçek operatör ayarı değildir):

```cpp
#pragma once
#define REHBER_CELLULAR_APN "operator.example"
```

APN 1–63 ASCII harf/rakam, nokta veya tire içerir; tırnak, komut ayırıcı, CR/LF ve boşluk reddedilir. `CellularConfig.h` tek yapılandırma girişidir. Bu ilk akış **IPv4 context 1 ve kimlik doğrulamasız APN** içindir; kullanıcı adı/şifre, PAP/CHAP ve IPv6 henüz uygulanmadı. Doğru APN, Türkiye IMEI kabulünü veya eSIM profilinin hazır olduğunu tek başına sağlamaz.

`m` → `a` → `j` sonrasında `freshRegistered=1` ve sorgular arasındaki boşlukta `b` kabul edilir. Akış `AT+IFC=0,0`, `AT+QICSGP=1,1,"APN","","",0`, `AT+QIACT=1`, `AT+QIACT?` komutlarını tek sıra halinde yürütür. [Quectel TCP/IP uygulama notu, s.21–23 ve 43](https://forums.quectel.com/uploads/short-url/6g3G4HfqjMLLQCtjd2Ct8TSxS1o.pdf), QICSGP yapılandırmasının otomatik kaydedildiğini, QIACT işleminin 150 saniye sürebildiğini ve tamamlanmadan başka AT komutu gönderilmemesi gerektiğini belirtir. Bu nedenle `b` çalıştırıldığında APN modem belleğinde kalabilir; testlerde gerçek modeme hiçbir ayar yazılmadı.

Aktivasyon beklenirken başka sorgu gönderilmez; GPIO/STOP ve güç denetimleri çalışır. Tek `OK` veri oturumu başarısı değildir: context 1 için etkin durum, IPv4 türü ve geçerli unicast IPv4 adresi gerekir. Eksik/çelişen context, sıfır adres, loopback, multicast, link-local veya bozuk adres kabul edilmez. Özel ağ ve CGNAT adresleri geçerli olabilir. Başka context'in kaydı context 1 yerine kullanılamaz.

IP doğrulandıktan sonra SIM/EPS yeniden sorgulanır. `freshContext=1` için güncel SIM/EPS ve 7 saniyeden genç IP doğrulaması birlikte gerekir. IP yaklaşık 4 saniyede bir yeniden sorgulanır; bu süre SIM/EPS sorgularıyla sıraya girer. UART boşta da okunur; context 1 için `+QIURC: "pdpdeact",1` mesajı, aynı paketteki `OK` sonrasında gelse dahi oturumu geçersizleştirir. Yeni komut başlamadan RX temizlenerek bu mesajların kaybolmasına izin verilmez. Başlangıçta eski veriler bir kez temizlenir. Tamamlanmamış satır 2 saniye, sürekli giriş yüzünden yeni sorgu başlatılamayan boşluk 5 saniye ile sınırlıdır.

`PDP`: 0 kapalı, 1 yapılandırılıyor, 2 etkinleştiriliyor, 3 IP denetleniyor, 4 son context sonucu etkin. `IPv4` son doğrulanan adrestir; tek başına güncel bağlantı kanıtı değildir. `freshContext` olumlu olsa da DNS, internet, TLS veya OCR sunucusuna erişildiği iddia edilmez. Kayıt/context kaybı veya hata normal modem kapanışını ister; otomatik yeniden aktivasyon yapılmaz. `q` modem üzerinden normal kapanış; `s`/STOP acil kesmedir. Ayrı QIDEACT yönetimi ve otomatik OCR görev sonu enerji politikası henüz eklenmedi.

86 PDP/APN senaryosu ASan/UBSan ile geçti: yapılandırma/komut enjeksiyonunun reddi, adres ve context ayrıştırma, parçalı yanıt, uzun aktivasyonda komutların beklemesi, 150 saniye sınırı, hata yanıtları, deactivation mesajları, süre taşması ve 45 saniyelik simüle periyodik izleme. Önceki 67 SIM/EPS senaryosu da geçti. `bash scripts/hardware/check_v10_pdp_target.sh`, gerçek olmayan `test.invalid` APN'siyle ayrı geçici ESP32 derlemesi yapar. Sentetik APN/OCR ayarıyla güncel ayrı derleme 531.091 bayt flash / 43.260 bayt statik RAM kullanır; TLS/HTTP komutlarının binary içinde kaldığı denetlendi. Bu deneme binary'si pakete konulmaz ve silinir; varsayılan boş-APN derlemesi ayrı korunur.

Özel yapılandırmayla derlenen binary de ayar içerir; yalnız başlık dosyasını dışlamak yeterli değildir. v10/v11 paketleyicileri `ConfigPrivate.h` mevcutsa veya hedef derleme kaydı özel yapılandırma gösteriyorsa genel paylaşım paketini oluşturmaz. Paylaşım için varsayılan boş-APN yapılandırmasıyla yeniden derleme gerekir. Hiçbir fiziksel APN/PDP, veri trafiği, TLS veya OCR deneyi yapılmadı.


## I²S ses çıkışı

`Esp32AudioI2s.h`, `AudioSpeech` arayüzünü ESP-IDF 5.5 standart I²S kanalına bağlar. Yalnız Arduino loop görevi sahip olabilir; ikinci görevden başlatma/yazma reddedilir. I²S1 TX master, GPIO38 BCLK, GPIO39 LRCLK ve GPIO40 DIN kullanılır. MCLK ve giriş kanalı yoktur. Philips standardında iki 16 bit slot, 16 kHz örnek hızı seçilir; böylece beklenen BCLK 512 kHz'dir. Bunlar yapılandırma değerleridir, osiloskop ölçümü değildir.

[Espressif I²S belgesi](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/i2s.html) ve [sürücü kaynağı](https://github.com/espressif/esp-idf/blob/v5.5/components/esp_driver_i2s/i2s_common.c) incelendi; derleme yereldeki IDF 5.5 / `07e9bf49` başlıklarıyla geçti. Dört DMA tanımlayıcısının her biri 128 stereo kare tutar: toplam 2.048 bayt ses verisi ve 32 ms nominal kapasite. Sürücü nesneleri ve tanımlayıcıların ek RAM'i bu sayıya dahil değildir. `auto_clear_after_cb=true`, boşalan tamponların sıfırlanmasını ister; callback kullanılmaz. Donanımda DMA kesmeleri ve sıfır çıkışı henüz ölçülmedi.

Yazma çağrısı en fazla 128 stereo kare, sıfır zaman aşımı kullanır. IDF kısmen kopyalayıp zaman aşımı döndürürse yalnız tam kopyalanan kareler tüketilmiş sayılır. Kuyruk doluyken sıfır kabul normaldir; byte sayısı çerçeveye bölünmüyorsa veya beklenmeyen hata varsa ses modeli kapanır. Çağıranın tamponu IDF tarafından kopyalanır; döndükten sonra saklanması gerekmez. Giriş RAW PCM16 mono olmalı; WAV/HTTP veya sıkıştırılmış ses doğrudan bu girişe verilemez.

READ basılıyken USB üzerinden `t`, 500 Hz / 200 ms tek deneme sesini başlatır. Otomatik başlamaz. Ses modeli yüzde 25 kullanıcı seviyesine ayarlanır; dalga ayrıca düşük sayısal genliktedir ve son 20 ms yavaşça azalır. Bu ayarlar ölçülmüş ses basıncı veya akustik uygunluk garantisi değildir. Akış çevrim başına tek sınırlı yazma yapar; yalnız kabul edilen örnek sayısıyla ilerler. Son yazmadan sonra 40 ms kuyruk boşalma payı vardır. Veri kabulü 100 ms kesilirse ses modeli hata verir; tüm deneme için ayrıca 1 saniye sınırı vardır.

`t` için kamera, modem, GNSS ve rota kapalı olmalıdır. Deneme sürerken bunları başlatan USB komutları reddedilir. Fiziksel STOP, `s`, `r`, genişletici izninin kaybı ve akış hatası önce AMP_EN üzerinden amplifikatörü susturur, ardından I²S kanalını kapatıp siler. Üç pin periferikten ayrılıp LOW yapılır. I²C kapanışı başarısızsa ortak genişletici reseti kullanılır; diğer besleme alanları da etkilenir. Kanal kapatma/silme veya GPIO hatası adaptörde kilitlenir: `I2Shealthy=0`, yeni kanal tahsisini engeller; yeniden açılış gerekir. `audio` ve `fault` ses modelinin, `I2Shealthy` ayrı donanım adaptörünün durumudur.

20 adaptör senaryosu; format/pinler, bağımsız kopya, kısmi/sıfır kabul, hatalı byte sayısı, yanlış görev, kaynak serbest bırakma ve GPIO/kapanış hatalarını denetler. 11 deneme akışı senaryosu; kısmi kabulde aynı dalga, ısınma, kuyruk boşaltma, STOP, veri kesilmesi, hata ve süre taşmasını denetler. ASan/UBSan ile bu 31 test ve önceki 23 ses modeli testi geçti; yeni sınıf ve IDF I²S sembolleri gerçek ESP32 link haritasında bulunur. Hiçbir binary cihaza yüklenmedi. MP3 konuşma oynatma katmanı aşağıda eklendi. Fiziksel hoparlör, ses seviyesi, pil, RF ve canlı TLS/OCR zinciri henüz doğrulanmadı.


## MP3 konuşma oynatma

`Mp3Speech.h`, mevcut OCR servisinin `mp3_16000_mono` çıktısını `AudioSpeech` ve I²S'e bağlar. `HelixSpeechDecoder.h`, Arduino-ESP32 3.3.2'nin bildirdiği `chmorgan/esp-libhelix-mp3` **1.0.3** bileşenini kullanır. Tam sesin açılmış PCM kopyası tutulmaz: en fazla 256.000 baytlık sıkıştırılmış yanıt ödünç alınır; 2.304 örneklik / 4.608 bayt sabit PCM çalışma alanı ve çözümleyicinin dinamik iç durumu kullanılır. Kaynak tampon, oynatma sona erene veya iptal edilene kadar değişmeden yaşamalıdır. Dinamik çözümleyici belleği ve gerçek çalışma süresi cihazda ölçülmedi.

Başlangıç taraması her ana döngüde bir kare başlığını denetler. Kabul edilen biçim **etiketsiz MPEG2 Layer III, 32 kbit/s, 16 kHz, mono, CRC'siz** akıştır; bu, mevcut servis FFmpeg komutunun biçimidir. ID3, APE, VBR, serbest bitrate, başka örnek hızı, stereo, çöpler arasında yeniden senkronizasyon veya kesilmiş son kare kabul edilmez. Bozuk bir başlık/süre için amplifikatör açılmaz. Bu tarama tüm sıkıştırılmış içeriğin doğruluğunu kanıtlamaz; gövde çözümleme hatası oynatmayı durdurur.

En fazla 1.694 kare kabul edilir: çözülen süre yaklaşık 60,984 saniyedir; servisin 60 saniyelik kaynak sınırı üzerindeki küçük pay MP3 encoder gecikmesi ve son dolgu içindir. Tarama 3 saniye, bütün işlem 65 saniyeyle sınırlıdır. Her turda bir kare çözümü **veya** en fazla 128 PCM örneğinin çıkışa verilmesi yapılır. 16 kHz mono MPEG2'de bir kare 576 örnek üretmelidir. Yanlış örnek sayısı, biçim değişmesi, çözümleyici hatası veya veri çıkışının kesilmesi kapanmaya yol açar. Kısmi I²S kabulünde kalan örnekler tekrar denenir; yeni kare onların üzerine yazılmaz. Son çıktıdan sonra 40 ms kuyruk payı bırakılır, sonra amplifikatör kapanır ve decoder belleği bırakılır.

READ basılıyken `w`, firmware içindeki **“Merhaba. Bu bir bileklik okuma denemesidir.”** örneğini oynatmayı ister. `SpeechExample.h`, önceki sentetik görüntü → Tesseract → eSpeak NG → FFmpeg testinin 15.840 baytlık çıktısından üretildi; canlı kamera veya internet yanıtı değildir. Kaynak/hashi [örnek raporunda](../../../hardware/v10/electrical/reports/speech-example.json) bulunur. `w` veya `t` çalışırken diğer ses, kamera, modem, GNSS ve rota başlatma komutları reddedilir. STOP, `s`, `r` ve ortak genişletici izninin kaybı sesi durdurup ödünç giriş tamponunu serbest bırakır. `MP3` durum kodları: 0 boşta, 1 tarama, 2 oynatma, 3 kuyruk boşaltma, 4 bitti, 5 hata/iptal. Hata kodları: 0 yok, 1 giriş, 2 biçim, 3 süre, 4 decoder, 5 ses katmanı, 6 zaman aşımı, 7 iptal.

26 oynatıcı senaryosu ASan/UBSan ile geçti; iki karelik girdinin her kesilme noktası, farklı başlıklar, süre sınırı, kısmi çıktı, STOP, hata ve sayaç taşması kapsandı. Gerçek Helix kaynak koduyla 110 kare / 63.360 mono örnek çözüldü ve aynı sınıflarla oynatma/iptal denetlendi. Host derlemesinde yalnız altı işlemciye özgü aritmetik yardımcı için açıkça belirtilmiş C karşılığı kullanılır; codec ASan + `-fwrapv` ile, uygulama durum testleri ASan/UBSan ile çalışır. Sandbox nedeniyle leak detection kapalıdır. Bu testler Xtensa talimatlarının donanımda çalışması değildir.

Bağımsız FFmpeg çözümünde aynı örnek sayısı elde edildi; en büyük PCM farkı **1**, ortalama fark yaklaşık **0,0468** sayısal birimdir. [Karşılaştırma raporu](../../../hardware/v10/electrical/reports/mp3-reference-comparison.json). MP3 decoder ve oynatıcı sembolleri gerçek ESP32 link haritasında yer alır. Fiziksel ses, kesme gecikmesi, STOP'a gerçek tepki süresi, bellek tepe değeri ve enerji tüketimi ölçülmedi.

İstek kimliği/Content-Length kontrolü ve tamponun oynatıcıya devri aşağıdaki alıcıya bağlandı. TLS ayarı ve eSIM üzerinden indirme servis komutuna bağlandı; gerçek modemle doğrulanmadı. `Mp3Speech.start()` güvenilir kaynak koşulunu kendi başına sağlamaz; ağ katmanı bunu uygulamalıdır.

Kaynaklar: [bileşen v1.0.3](https://github.com/chmorgan/esp-libhelix-mp3/tree/v1.0.3), [bağlı Helix kaynak sürümü](https://github.com/chmorgan/libhelix-mp3/tree/f4430799e70a4fff44513e71bd4459411802b819). Kaynak arşivi ve RPSL/RCSL bildirimleri [release/licenses](../../../release/licenses) içindedir; mevcut SDK `mp3dec.h` dosyası bu kaynak sürümüyle byte byte eşleşti. Host aritmetik uyarlaması `tests/media/helix_host_math.h` içindedir; hedefte SDK'nın Xtensa kodu kullanılır.

Yeniden üretim: `python3 scripts/hardware/build_v10_speech_fixture.py`, `bash scripts/hardware/build_v10_firmware.sh`; bağımsız karşılaştırma için `python3 scripts/hardware/compare_v10_mp3.py --ffmpeg /path/to/ffmpeg`. Son komut, yeni üretilen `helix-reference.pcm` dosyasını kullanır. Hiçbir test cihazı flaşlamaz veya dış OCR servisine veri göndermez.


## OCR ses yanıtı alıcısı

`OcrAudioResponse.h`, servisin HTTP/1.0 veya HTTP/1.1 yanıtını her çağrıda en fazla 128 baytla işler. HTTP 200, tek Content-Length (144–256.000 bayt), audio/mpeg, mp3_16000_mono ve başlatılan isteğe ait 32 küçük hexadecimal karakterlik X-Request-Id zorunludur. Başlık adları harf boyutundan bağımsızdır; yinelenen zorunlu alan, satır katlama, bozuk CRLF, Transfer-Encoding ve identity dışındaki Content-Encoding reddedilir. 512 bayt satır tamponu, toplam 8.192 başlık baytı ve 32 alan sınırı vardır. Bu, servis için dar bir HTTP alt kümesidir; genel amaçlı istemci değildir. [HTTP ileti çerçeveleme kuralları](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3).

İlk başlık için 60 saniye; ilk bayttan sonra başlıkta 10 saniye, gövdede/EOF beklerken 15 saniye hareketsizlik; bütün yanıt için 120 saniye sınırı uygulanır. Tam gövde gelmesi tek başına oynatmayı başlatmaz: taşıma katmanı gerçek EOF veya tamamlanmış sabit uzunluklu gövdeden sonra onaylanmış yerel soket kapamasını `finish()` ile bildirir. Yeni hücresel istemci ikinci yolu kullanır; boş alım ya da closed URC, tek başına bitiş değildir. TLS taşıması sertifika doğrulaması ister, Connection: close gönderir ve yeni istekte yeni kimlik üretir. Parser TLS, bearer token, rastgele kimlik üretimi veya ağ bağlantısı sağlamaz.

`Esp32OcrAudioStorage.h` yalnız tüm başlıklar doğrulanınca PSRAM ayırır. `OcrSpeechReply.h`, bu sıkıştırılmış tamponu MP3 oynatıcıya ödünç verir; STOP/hata/bitişte oynatıcıyı durdurduktan sonra belleği bırakır. Alım sürerken de diğer ses/kamera/modem/GNSS/rota başlatmaları engellenir. Yeni hücresel akış son gönderim onayından sonra JPEG tamponunu bırakır; yanıtın sonunda modem kapanışı ister. Fiziksel bellek tepe değeri ve kapanış henüz ölçülmedi.

`w` artık saklı MP3'ü yerel, **sentetik HTTP yanıtı** üzerinden bu alıcıya verir. Yerel örnekte sabit istek kimliği kullanılır; ağ için kullanılmaz. Ses yalnız başlık/gövde/EOF ve MP3 ön taraması geçince başlar. `?` çıktısındaki OCR reply durumları: 0 boşta, 1 alım, 2 oynatma, 3 tamamlandı, 4 hata. `fault`: 0 yok, 1 yanıt, 2 oynatıcı, 3 iptal. `response_fault` değerleri `OcrResponseFault` enum sırasıdır.

64 alıcı/depolama/ömür senaryosu ASan/UBSan ile geçti; 1–128 baytlık tüm parça büyüklükleri, bozuk/eksik/fazla yanıt, sınırlar, zaman aşımı ve sayaç taşması, bellek hatası, farklı istek kimliği, bozuk MP3, STOP ve tekrar başlatma denetlendi. Gerçek `services/ocr/app.py` başlıkları, önceden üretilmiş ses döndüren örnek motorla alıcıya ve gerçek Helix çözümleyicisine verildi: 110 kare, 63.360 mono örnek; doğrudan oynatmayla aynı PCM. Servis OCR motoru ve HTTP/TLS ağı bu deneyde çalıştırılmadı. [Alıcı raporu](../../../hardware/v10/electrical/reports/ocr-response-test.txt) · [Gerçek decoder raporu](../../../hardware/v10/electrical/reports/mp3-real-codec-test.txt).

Derleme artık servis sözleşme örneği için Pillow bulunan Python gerektirir (`services/ocr/requirements.txt`). Farklı ortam için `REHBER_SERVICE_PYTHON=/yol/venv/bin/python bash scripts/hardware/build_v10_firmware.sh` kullanılabilir. Üretim cihazında fiziksel PSRAM, ses, modem ve durdurma gecikmesi henüz doğrulanmadı.

## Hücresel JPEG yükleme

`READ+o` devreye alma akışı, yapılandırma, TLS/HTTP ve sahiplik sözleşmesi [CELLULAR_OCR.md](CELLULAR_OCR.md) içinde anlatılır. Varsayılan yapılandırma boştur; paylaşım binary’si canlı hizmete bağlanmaz. 190 aktarım senaryosu, 86 PDP ve 29 UART senaryosu geçer; gerçek cihaz/ağ testi değildir.

## Fiziksel READ düğmesi

Kısa basıp bırakma artık yapılandırılmış cihazda kamera → LTE/TLS → ses sırasını başlatır. Açılışta basılı tutma, USB servis değiştiricisi ve meşgulken basış yeni istek oluşturmaz. STOP/s/q iptal eder; kamera görevi temizlenmeden tekrar başlanmaz. 44 yeni denetleyici/düğme senaryosu ve 21 titreşim senaryosu geçti. [Kullanım, kaynak sahipliği, zaman sınırları ve test kapsamı](READ_WORKFLOW.md). Varsayılan boş ayarlar bu akışı başlatmaz; fiziksel çalışma denenmedi.


## GPS UTC örneği

GPS açıkken `n` komutu artık [UTC örneğini](GNSS_UTC.md) de raporlar. Taze örnek yoksa bunu açıkça söyler; `RTCverified` yalnız o OCR denemesinde yapılan [saat geri okumasını](MODEM_CLOCK.md) bildirir. Fiziksel çalışma doğrulanmadı.

`CAverified`, bu OCR denemesindeki [CA dosyası geri okumasının](MODEM_CA.md) firmware içeriğiyle eşleştiğini bildirir. Sunucu sertifikasının geçerli olduğu veya fiziksel TLS denemesinin geçtiği anlamına gelmez.

Fiziksel READ hataları [yerel Türkçe kayıtlardan](READ_VOICE.md) seslendirilebilir. Tanıda `voice`: 0 boşta, 1 bekleyen, 2 konuşuyor, 3 bitti, 4 bekleme süresi doldu, 5 oynatma hatası, 6 iptal. `notice`: 0 yok, 1 hazır değil, 2 kurulum, 3 saat, 4 kamera, 5 bağlantı, 6 güvenli bağlantı, 7 servis yanıtı, 8 cihaz, 9 süre sınırı. Bildirimler yalnız boş kaynaklarda çalışır; USB servis hatalarının hepsi bu yola bağlı değildir.
