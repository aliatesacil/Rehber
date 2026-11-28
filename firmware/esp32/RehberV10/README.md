# v10 firmware geliştirmesi

[Android’den APN/hizmet/CA kurulumu](../../../hardware/v10/research/android-cellular-settings/README.md) eklendi. Kalıcı kayıt geri okunarak doğrulanır; gerçek USB/eSIM/OCR deneyi henüz yapılmadı. 888 depolama/aktarım senaryosu, 13 Java→C++ örneği, toplam 22 Android testi ve dört hedef derlemesi geçti.

[GPS UTC örneği](GNSS_UTC.md) mevcut alıcıya ve USB `n` tanısına bağlandı.40 UTC senaryosu ve 36.525 bağımsız takvim günü kontrol edildi. [Modem saati hazırlığı](MODEM_CLOCK.md) artık READ sırasına bağlıdır; fiziksel GNSS/TLS doğrulaması açık.

Bu klasör taşınabilir **ModemPower.h**, **ControlExpander.h**, **GnssPower.h**, **AudioSpeech.h**, **HapticCues.h**, **ModemLifecycle.h**, **CameraPower.h** sürücülerini ve 35 GPIO atamalı **BoardPins.h** taslağını içerir. [ESP32-S3 devreye alma programı](TARGET.md) derlenmiştir; tam bileklik firmware'i değildir. Eski çift işlemcili v03 firmware burada derlenmiş/uyarlanmış sayılmaz.

`PowerIo`, `Esp32ModemPowerIo` ile hedefe bağlandı. Aşağıdaki kurallar uygulanır; fiziksel doğrulama sürer:

- EN ve LTE_CONNECT çıkışları açılışta LOW; donanımda da 100 kΩ pulldown.
- I²C adresi 0x75, başlangıç hızı 100 kHz; her işlemin sonlu zaman aşımı ve NACK/hata dönüşü olmalı. Hatlar enerjilendikten sonra TI'nin önerdiği STOP başlangıcı uygulanmalı.
- SYS, PRE_3V8 ve LTE_3V8 için 47 kΩ / 47 kΩ bölücülerden **yeni ve kalibre edilmiş, gerçek hat gerilimine çevrilmiş** mV ölçümleri. Başarısız/eski ADC örneği başarı olarak dönmemeli.
- PG, VBIAS yokken geçerli değildir. Sürücü PG'yi gerilim ölçümü olmadan yeterli saymaz.
- `begin(now)` açık isteği başlatır; `poll(now)` düzenli çağrılır; `ready()` olmadan modem PWRKEY etkinleştirilmez. `stop()` acil güç kesimidir; normal PWRKEY kapanışını `ModemLifecycle` yapar.
- Hata kilitlidir; uygulama nedenini bildirmeden otomatik yeniden başlatma döngüsü kurmamalı. Çağrılar tek yürütme bağlamından yapılmalı.
- Modem hatları UART/USB/SIM üzerinden ters beslenmemeli; güç kesildiğinde ilgili arayüz izolasyonu ayrıca uygulanmalı.

53 bilgisayar senaryosu; sıcak açılışta korunmuş yanlış yazmaçlar, her başlangıç I²C işleminde hata, hatalı geri okuma, gerilim/PG uyuşmazlığı, termal durum, düşük giriş, zaman aşımı, sayaç taşması, çalışma sırasında kayıp ve acil durdurmayı kapsar. Bunlar gerçek I²C zamanlaması, ADC doğruluğu veya donanım performansını kanıtlamaz.

[Şema ve kaynaklar](../../../hardware/v10/power/README.md) · [Test](../../../tests/app/modem_power_v10_test.cpp).

Kontrol genişletici sürücüsü 79 host senaryosunda sınandı. Önce çıkış yazmaçlarını, sonra yönleri kurar; hatada GPIO48 üzerinden reset uygular. Her 50 ms ve her komuttan önce yazmaçları denetler. Kamera/modem güç sıralaması ayrı CameraPower/ModemLifecycle sürücülerindedir. **I²C/expander ve kamera saat/kimlik katmanı hedefte derlenmiştir; kamera yakalama derlenmiştir; fiziksel doğrulama ve tam cihaz HAL entegrasyonu eksiktir.** GPIO tabloları `scripts/hardware/v10_control_pins.py` ile üretilir. [Kontrol şeması ve sınırlamalar](../../../hardware/v10/control/README.md).

GPS güç sıralaması 23 host senaryosunda doğrulandı. Önce ControlExpander hazır olmalı; `GnssPower::interfaceReady()` konum geçerliliği değildir. I²C hatasında tüm expander çıkışları fiziksel resetle kapanabilir; uygulama diğer alt sistemleri de kurtarmalıdır. P13/bit11 GNSS_IO_EN çıkışı, P17/bit15 GNSS_PG girişi oldu. `GnssPower.h` içindeki adaptör bu atamaları kullanır. [Devre ve sınırlar](../../../hardware/v10/electrical/GNSS.md).

Ses sürücüsü 23 host senaryosunda ve tüm 65.536 PCM16 değeriyle kontrol edildi. `Esp32AudioI2s.h`, bu arayüzü ESP-IDF standart I²S sürücüsüne bağlar; sıfır zaman aşımıyla en fazla 128 stereo kare kopyalar, boşalan DMA için otomatik sıfırlama seçer ve kapanışta kanalı serbest bırakır. `AudioPreview.h` üzerinden 200 ms deneme sesi hedef programa bağlandı; 20 adaptör ve 11 akış senaryosu geçer. Gerçek ses ve DMA zamanlaması ölçülmedi. `ExpanderAudioIo` için ControlExpander önce hazır olmalı. Hatalar ve STOP yükselteci kapatır; global expander reseti diğer alanları da etkiler. [Ses devresi ve sınırları](../../../hardware/v10/electrical/README.md#ses-devresi-ve-yazılımı).

Titreşim sürücüsü `HapticCues.h`, tek motor ve sonlu desen kuralını uygular; 17 senaryo ve 961 STOP anı kontrol edildi. `HapticIo` hedef HAL değildir; `allOff()` iki gerçek GPIO/PWM çıkışını LOW yapmalıdır. 50 ms gecikme kontrolü yalnız işlemci yeniden çalıştığında kapanabilir; fiziksel watchdog/reset doğrulaması eksiktir. [Devre, desenler ve sınırlar](../../../hardware/v10/electrical/README.md#titreşim-devresi).

`ModemLifecycle.h`, gerçek güç ve kontrol sürücülerini açılış/kapanış sırasıyla birleştirir. 44 host senaryosu geçti. `atProbeAllowed()` yalnız AT sorgusu deneme iznidir; internet hazır anlamına gelmez. `ModemUartSetup` gerçek ESP32 HAL ile uygulanmalıdır. [LTE devresi, zamanlamalar ve sınırlar](../../../hardware/v10/electrical/LTE.md).

[CameraPower](CAMERA_POWER.md), üç kamera rayını sıralar; STOP, ortak expander reseti ve hata kurtarması 122 host senaryosunda denetlendi. Yedi sürücüde toplam 361 senaryo geçti. Kamera yakalama entegrasyonu hedefte derlendi; fiziksel görüntü doğrulaması ve OCR hâlâ eksiktir.

[Hedef derleme ve USB servis komutları](TARGET.md): 16 ek donanım katmanı senaryosu geçti; bunlar gerçek GPIO/I²C/LEDC ölçümü değildir.

[Asenkron JPEG yakalama](CAPTURE.md) ve 5 ms SCCB katmanı eklendi; 20 ek senaryo geçer. Ana döngü güç denetimini sürdürür. Fotoğraf henüz fiziksel donanımdan alınmadı.

`GnssPosition.h`, `GnssReceiver.h` ve `Esp32Gnss.h` ile UART1/NAV-PVT konum okuması hedef programa bağlandı. 40 alıcı/parser ve 16 UART adaptörü senaryosu geçti. İki ilerleyen konum zamanı, checksum, yaş ve doğruluk tahmini denetlenir; tekrarlanan eski konum yenilenmiş sayılmaz. [USB komutları ve sınırlar](TARGET.md#gnss-alımı-ve-konum-filtresi). Gerçek alım, anten ve sahada rota yönlendirmesi doğrulanmadı.

`RouteGuidance.h`, `RouteUpload.h` ve `Esp32Haptic.h`, GPS verisini RAM veya NVS'den yüklenen rotaya ve motor çıkışlarına bağlar. 62 rota/yükleme ve 4 GPIO senaryosu geçer. Fiziksel STOP, eski konum ve rota dışı durumda titreşim durur; hareket yönü belirsizse yeni işaret verilmez. [Yükleme ve sınırlar](TARGET.md#deneysel-rota-ve-titreşim-oturumu). Ayrı NVS bölümünde kalıcı kayıt ve açılış doğrulaması eklendi; 60 depolama senaryosu geçti. Android/BLE ve saha doğrulaması eksiktir.

`Esp32ModemPower.h` ve `Esp32ModemUart.h` ile ADC1/eFuse kalibrasyonu, güç GPIO/I²C ve UART0 katmanı eklendi. `ModemProbe.h` yalnız tek AT yanıtını denetler. 32 ADC, 29 UART, 33 AT senaryosu ve gerçek ESP32 derlemesi geçti. [Komutlar, nominal bölücü ve kapsam](TARGET.md#modem-güç-adc-ve-at-denemesi). 67 SIM/EPS durum senaryosu eklendi. 86 IPv4 PDP/APN senaryosu ve ayrı örnek-APN hedef derlemesi eklendi. Gerçek şebeke/PDP/TLS/OCR, monte kart kalibrasyonu ve modem deneyi tamamlanmadı.


`Mp3Speech.h` ve `HelixSpeechDecoder.h`, servisin 16 kHz / mono / 32 kbit/s MP3 biçimini parça parça I²S'e aktarır. `w` USB komutu saklı sentetik OCR konuşmasını oynatma denemesidir; canlı OCR değildir. 26 yeni durum senaryosu, gerçek Helix ile 110 kare çözümü ve bağımsız FFmpeg karşılaştırması geçti. Hedef ESP32 derlemesi tamamlandı; eSIM/TLS yanıtını alan servis komutu eklendi; gerçek şebeke ve hoparlör testi eksiktir. [Ayrıntılar](TARGET.md#mp3-konuşma-oynatma).

`OcrAudioResponse.h`, `Esp32OcrAudioStorage.h` ve `OcrSpeechReply.h`: istek kimliği/biçim/boyut doğrulaması, sınırlı PSRAM tamponu ve oynatıcıya sahiplik devri eklendi. 64 yeni senaryo ve gerçek servis başlıkları → Helix örnek zinciri geçti. `w` yerel HTTP örneğidir; canlı eSIM/TLS/OCR aktarımı fiziksel olarak denenmedi. [Alıcı sözleşmesi](TARGET.md#ocr-ses-yanıtı-alıcısı).

`CellularOcrUpload.h`: hazır PDP üzerinden TLS1.2/JPEG gönderimi, sınırlandırılmış MP3 alımı ve kamera belleğinin bırakılması servis akışına bağlandı. 226 aktarım ve 318 CA dosya senaryosu ile ESP32 derlemesi geçti. CA yükleme/geri okuma ve GPS saat hazırlığı eklendi; özel hizmet/eSIM ayarı ve fiziksel doğrulama tamamlanmadı; READ düğmeli sıra aşağıdaki denetleyiciye bağlandı. [Kurulum, kapsam ve kaynaklar](CELLULAR_OCR.md).

[READ iş akışı](READ_WORKFLOW.md): kısa basıp bırakmayla yeni JPEG → LTE/TLS → ses → modem kapanışı sıraya alındı. 44 denetleyici/düğme ve 21 titreşim senaryosu geçti. Servis değiştiricileri, STOP ve asenkron kamera temizliği ayrıldı; fiziksel çalışma doğrulanmadı.

[İnternetsiz Türkçe hata sesleri](READ_VOICE.md) fiziksel READ yoluna eklendi: dokuz kayıt, temizlik sonrası oynatma, STOP ile kesme ve tek bekleyen bildirim. 58 sahiplik senaryosu ve bütün kayıtların gerçek çözümleyici karşılaştırması geçti; fiziksel ses/anlaşılabilirlik denenmedi.
