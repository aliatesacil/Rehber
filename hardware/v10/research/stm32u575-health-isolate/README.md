# Sağlık devresinin güç sahibine bağlı GPIO izolasyonu

[Yeni firmware hedefi](../../../../firmware/stm32u575/RehberU575HealthIsolate/VitalsHardware.cpp), sağlık PRE kullanımını edinmeden veya bırakmadan önce yalnız LED kapatmak yerine bütün sağlık kontrol pinleri için kapanış isteği uygular. Bu, besleme sıralamasının gerekli bir parçasıdır; **ADC ile doğrulanmış tam açılış/deşarj akışı ve gerçek sağlık ölçümü hâlâ yoktur.** [Önceki ADC hedefi](../stm32u575-health-adc/README.md), güncel KiCad ve mekanik aşamalar korunur.

TI'nin [TXS0102 RevL bölüm8.3](https://www.ti.com/lit/ds/symlink/txs0102.pdf) ve [TCA9406 RevG bölüm10](https://www.ti.com/lit/ds/symlink/tca9406.pdf) güç önerileri OE düşükken arayüzlerin yüksek empedans isteğinde olduğunu, açılışta beslemeler kararlı olmadan etkinleştirilmemesi gerektiğini belirtir. Güncel netlistte PE9/K8 iki çeviricinin ortak OE girişini sürer. MCU pad geri okuması çevirici pinini, dış bağlantıyı veya fiziksel yüksek empedansı ölçmez.

## Kapanış isteği sırası

`Rehber_VitalsIsolate()` yalnız foreground'da çalışır; hiçbir pini HIGH yapmaz. Önce ölçüm kapısını ve güç oturumunu geçersiz kılar. Sonra LED isteğini PE3'te, ortak arayüz isteğini PE9'da ve reset bırakma isteğini PE7'de LOW yapmayı dener. Üçü de denenir; birindeki hata diğer OFF isteklerini atlatmaz. Her pin için GPIOE saati, çıkış modu, pull ayarı, push-pull tipi, latch ve pad seviyesi denetlenir.

OE düşük geri okunamazsa MFIO yeniden ayarlanmaz ve logic kapatma isteğine geçilmez. OE düşükse MFIO PE8 giriş/pullsuz yapılır. LED/reset/MFIO durumları doğrulanamazsa logic isteği bulunduğu durumda kalır; HIGH yapılmaz veya LOW olduğuna dair başarı uydurulmaz. MFIO ayarından sonra eski geri okumalar tekrar denetlenir; bu adımın bozduğu bir ön koşul saklanmaz. Ancak bütün bu kontroller geçerse PE10 logic isteği LOW yapılır ve son GPIO durumları yeniden doğrulanır.

Reset bırakma pininin LOW olması, filtrelenmiş hub RSTN pininin fiziksel olarak o anda düşük olduğunu kanıtlamaz. Buffer/RC, rail ve backfeed ölçümü eksiktir. Bu fonksiyonun true sonucu **GPIO kapanış isteği ve geri okumalarıdır**; PPG_VLED/PPG_1V8'in sıfır volt olması veya LED akımının sıfır olması değildir.

## Ortak PRE sahibi

`NrfBoardHal::vitalsIsolate()` yeni zorunlu davranış sözleşmesidir; bilinmeyen adapter varsayılan false döndürür. Gerçek Stm32NrfBoard bunu GPIO fonksiyonuna bağlar. `NrfBoardController::vitalsAcquire()` başlangıç durumunu bu hook ile denetler. Sağlık kullanımını bırakma/hata yolundaki `isolateVitals()` da aynı hook'u kullanır. Yalnız LED_OFF, kullanım hakkını bırakmak için yeterli onay sayılmaz.

İzolasyon geri bildirimi başarısızsa mevcut controller Held durumunu kullanır ve sağlık PRE kullanım hakkını bırakmaz. Başka besleme sahibi üzerinden kaynağı zorla kesmek için ikinci bir kontrolcü eklenmedi. Sağlık bırakıldığında modem hâlâ PRE sahibiyse modem çalışması korunur. Normal modem kapanışının etkin sağlık kullanımını kesmeme davranışı korunur. Eski `vitalsLedOff` API'si tek başına LED kapatma isteği için kalır; PRE edinme/bırakma onayı olarak kullanılmaz.

## Doğrulama ve sınırları

[Yeni izolasyon testi](../../../../tests/stm32u575/u575_health_isolation_sequence_test.cpp) gerçek VitalsHardware.cpp ve gerçek NrfBoardController'ı çalıştırır.45 senaryo/1640 denetim:16 ilk çıkış kombinasyonu; LED/OE/reset/logic için yazı/pad/mod/pull/tip hataları; MFIO ayar hatası; MFIO ayarı sırasında ön koşul bozulması; clock/ISR reddi; komşu pinlerin korunması; ilk GPIO yazısından önce eski ölçümün geçersizliği; OE hatasında gerçek controller'ın Held/PRE koruması ve iyileşme; modemle ortak sahiplik. HAL/GPIO/I²C/rail etkileri taklittir. GPIO fonksiyonu, fiziksel sensör veya besleme ölçümü yerine geçmez.

[Toplam host raporu](read-test-check.json):71328 taklit senaryo/kombinasyon ve1477628 denetim.65.536 kayıt/değer ve2.048 kayıt/uzunluk taraması toplamın içindedir; fiziksel test sayısı değildir.50 gerçek GPIO/başlangıç kaynak senaryosu,400 ADC senaryosu ve önceki kamera/servo/navigasyon/ortak PRE/FIFO regresyonları da geçer. ASan/UBSan kullanılır; ptrace ortamında LSan kapalıdır. Eski uygulama regresyonları hardware hook'larını taklit eder; gerçek GPIO ile PRE controller birleşimi yeni45 senaryoda ayrıca çalışır.

[Native denetim](native-check.json):124600 bayt Cortex-M33 ARM binary; ELF/HEX/BIN aynı flash içeriği.58 GPIO, güncel KiCad netlistindeki görevleriyle eşleşir. Ortak OE/LED/reset/logic/MFIO ağları ve Stm32NrfBoard'dan gerçek GPIO izolasyon fonksiyonuna ARM çağrısı denetlenir. Önceki77 dosyanın73'ü byte olarak korunur; yalnız VitalsHardware.h/.cpp, NrfBoardController.h ve Stm32NrfBoard.h değişir. main.cpp, ADC edinimi, kamera/servo sürücüleri ve startup düzeltmeleri aynı kalır. Firmware karta yüklenmedi; main.cpp/gerçek HAL transport'u hostta çalıştırılmadı.

[İnceleme paketi](../../../../release/rehber-saglik-gpio-izolasyonu-inceleme.zip), kaynak/test ve firmware çıktısını içerir; SDK/toolchain ve tam üretici PDF'leri dahil değildir. Yeniden üretim: `python3 scripts/tests/test_u575_health_isolate.py`, `python3 scripts/firmware/build_u575_health_isolate.py`, `python3 scripts/hardware/check_u575_health_isolate_native.py`.

## Tamamlanmayan işler

GPIO izolasyonunu taze ve kalibre edilmiş ADC aralıklarıyla birleştiren asenkron güç sıralaması; logic/VLED gerçek deşarjı ve ters besleme; reset/MFIO boot zamanlaması; hub host-feed ve optik algoritma/kalibrasyon açık. Otomatik sağlık başlatma veya yeni güç/LED açma API'si yoktur. Nominal ADC snapshot henüz “rail hazır” kararı değildir; gerçek nabız/satürasyon ölçümü yapılmadı.

Güncel KiCad354ref/352footprint,ERC0/DRC307/906 native bağlantısız kenarla kısmi devredir; U1561 ve Y1501 ayak izleri eksik. Servo, hareketli kamera ve batarya tamamen ana gövdede kalır. Kapalı47×41×9,85mm ve kordon/toka dahil≤60g hedefi korunur. Tam sığma, sıkışma güvenliği, tutma/aktarma/FPC, dayanıklılık, ergonomi, gerçek ağırlık/pil süresi ve Android/OCR/ses/Türkiye operatör-IMEI kabulü doğrulanmadı. Hedef tamamlanmadı.
