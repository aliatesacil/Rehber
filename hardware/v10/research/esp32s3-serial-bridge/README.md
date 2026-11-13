# Hareketli kamera: ESP32-S3 seri köprü hedefi — 27 Ekim 2026

`firmware/esp32/RehberSerialBridge` artık gerçek kamera SDK kaynağını **BridgeCaptureSession → Sender → byte kuyruğu → native UART1** yoluna bağlar; karşı yöndeki RCTL/RCAM ACK'lerini gerçek kesme/ayrıştırıcı yolundan alır. Önceki yalnız-kaynak hedefi korunur. STM32/KiCad/CAD değiştirilmedi. Fiziksel kamera veya tel ölçümü yapılmadı; bütün başlangıç yeterlilikleri kapalıdır.

Batarya, servo ve kapalı kamera ana gövdede; 47 × 41 × 9,85 mm, tek asimetrik24mm kordon/toka dahil ≤60g hedefi korunur. Aktif hareketli kart devresi/yerleşimi, FPC ve tam gövde sığması henüz tamamlanmadı; yazılım eklenmesi kütle veya alan kredisi değildir. Kapakla birlikte gerçek hareket/sıkışma/kuvvet/tutma/yorulma/ergonomi ve nabız/SpO₂ ölçümleri açık.

## Native bağlantı

Aday UART1, **TX GPIO38 / RX GPIO39,2Mbaud8N1**, XTAL kaynak kullanır. Bunlar hareketli kart için yazılım pin rezervleridir; yeni kartın doğrulanmış pin devresi değildir. Kamera pinleri ayrı GPIO4–18/21 alt kümesindedir; örtüşmez. UART0 boot/console GPIO43/44 kullanılmaz. UART param_config, set_pin ve baud geri okuması yapılır; SDK UART driver_install/read queue yolu kullanılmaz. Böylece foreground'da eski bir SDK RX kuyruğuna yeni zaman damgası verilmez.

UART1 kesmesi loop ile aynı core1'e atanır; kamera worker core0'dadır. Core1/1kHz tick compile-time ve foreground task/core kimliği runtime denetlenir. SDK PM_ENABLE desteklenmez; dinamik güç/uyku için ayrıca PM sahibi gerekir. Kesme flash-resident'tır; IRAM güvenliği iddia edilmez. SDK uart_disable_intr_mask fonksiyonu bu sürümde kurulmamış driver nesnesine eriştiğinden çağrılmaz; kayıt maskeleri LL yoluyla yönetilir. UART driver'ının önceden kurulu olması reddedilir; yabancı sahipte pinlere dokunulmaz.

RX threshold1; her kesmede en fazla32 RX ve32 TX byte işlenir. FIFO overflow/parity/frame/break veya ring dolumu kilitli hatadır. RX zaman damgası `esp_timer/1000−2ms`, **yalnız toplam FIFO/IRQ gecikmesi bu sınırda ölçülürse** konservatif varış tahmini olabilir; donanım arrival timestamp değildir. Cache duruşu, kamera/PSRAM yükü ve diğer kesmeler bu yeterliliğe dahildir. Foreground aralığı>2ms, RX yaşı>5ms, partial frame≥20ms, protokol/CRC veya kamera oturumu hatasında aktarım kapatılır. Otomatik parser resync/reopen yoktur.

## ESP32'ye özel kuyruk ve temizlik

Bu Xtensa derleyicisi `std::atomic<uint32_t>::is_always_lock_free` garantisi vermez; eski STM32 ISR kuyruğunun statik koşulunu kaldırıp kullanmadık. Yeni SameCoreIngress/SerialTxStage yalnız **aynı CPU'nun foreground+ISR** düzeni içindir. Hizalı32bit load/store ve açık MEMW kullanır; atomik RMW, ikinci CPU veya başka task/producer desteklemez. Ring2048timestamp'li byte, TX stage256byte, TX4frame kopya kuyruğu. Reset yalnız kesme kapatılıp aynı çekirdekte quiescent olduktan sonra yapılır. Host testleri bu sıralama modelidir; çapraz çekirdek ring testi veya TSan kanıtı değildir.

Native IRQ ve üç ISR callback bloğunda MEMW ve std atomic/sync helper çağrısı bulunmaması disassembly'de kontrol edildi. Kamera worker/foreground arasındaki önceki C++ atomic sahiplik ayrı kalır; ISR bu kaynağa veya SDK kameraya erişmez. Başarılı son END ACK → Sender release → camera cancel → DONE yolu vardır. Driver init/get bloklarsa foreground iptal isteyebilir; task zorla silinmez, cleanup bitmiş varsayılmaz.

Yeni REQUEST sırasında kendi parser'ını resetleme yoktur. discard yalnız TX kesmesini kapatır, stage/kuyruk sıfırlar; fiziksel TX FIFO/shift register boş değilse yeni istek reddedilir. Hata/STOP'ta UART maskelenir ve CPU interrupt kapatılır; TX LOW/RX floating istenir. Bu GPIO işlemleri fiziksel quiet ACK veya rail güç kesme kanıtı değildir. Dışarı çıkmış byte'lar geri alınamaz; host kimlik/CRC/timeout/güç guard'ı gerekir. SDK UART clock/context ve interrupt allocation cold backend için güç çevrimine kadar tutulur; deinit/akım tasarrufu iddia edilmez. Bir gerçek open denemesi sonrası tekrar açılmaz; reset/power cycle gerekir.

## Varsayılan ve test kapsamı

Setup yalnız kamera worker'ı yaratır; loop köprüyü poll eder. `Rehber_BridgeSerialOpen(cameraPins,cameraQualification,serialQualification)` foreground commissioning API'sidir; otomatik open veya fiziksel READ akışı yoktur. Kamera pinleri boş, kamera ve seri yeterliliklerinin tamamı false. Dış rail/reset/IO/READY sırası, gerçek IRQ/foreground ölçümü ve frame tazeliği doğrulanmış profil olmadan UART açılmaz. Bu alanlara true yazılması fiziksel kanıt oluşturmaz. Eski manuel kamera acquire/read API'leri native hedefte sunulmaz; görüntünün tek sahibi session'dır.

- 36 runtime senaryosu: boş qualification kombinasyonları, open/enable hatası, source→session→ring/stage→Receiver,4/513/524288byte, saat sarımı, eski/bozuk byte, RX taşması, servis gecikmesi, IRQ fault, STOP, TX meşgulken istek reddi ve ring sayaç sarımı.
- 28 gerçek EspUart kaynak/SDK-MMIO taklit senaryosu:2M8N1/XTAL, önceden kurulu driver/yanlış CPU, beş hata konumu, baud uyuşmazlığı, RX0..128 byte/kesme32sınırı/2ms bias, dört hata bayrağı, dolu TX FIFO ve geç callback. LL get_txfifo_len bu SDK'da **boş yer** verir; FIFO dolu byte sayısı değildir.
- 62 kaynak regresyonu: kamera SDK etkileri model; worker/foreground gerçek host thread'leriyle tampon sahipliği ve iptal/cleanup sınanır. Yeni CameraSource/EspCameraBackend başlıkları parent ile byte olarak aynıdır.
- 12 birleşik STM32+S3 senaryosu: gerçek STM32 GPIO/tek ADC guard ve Stm32CaptureHost kaynakları ile yeni S3 Runtime birlikte;4/513/524288byte, saat sarımı, bir kayıp son ACK;2.764.614 kontrol. STM32 rail/GPIO/ADC/UART ve kamera fiziksel etkileri taklittir. Seri tel modeli yön başına200byte/ms; gerçek2Mbaud performansı veya kesme gecikmesi kanıtı değildir.

ASan/UBSan açık; LSan/TSan uygulanmadı. Native .ino ve gerçek STM32 main hostta yürütülmedi. Tam Xtensa ELF/BIN **353616byte**, global DRAM data+bss **53320byte**; dinamik DMA/PSRAM/task/heap bütçesi ve akım ölçülmedi. Tek SDK framebuffer'dan512byte parçalar alınır; uygulamada ikinci tam JPEG kopyası yoktur. Optik kare/tam JPEG decode/OCR doğruluğu henüz yoktur.

`build_esp32s3_serial_bridge.py`, `test_esp32s3_serial_bridge.py`, `check_esp32s3_serial_bridge.py` çalışır. Yerel Arduino core3.3.11, ESP-IDFv5.5.5 kitaplıkları ve Xtensa2601 dış bağımlılıktır; CLI ve SDK yolları REHBER_ARDUINO_CLI / REHBER_ARDUINO_DATA ile seçilir. Kaynak/lisans provenance NOTICE.txt'dedir. Paket önce ayrı kaynak ağacında, sonra ZIP'ten native build/test/image denetimiyle sınanır. ESP uygulama ELF hash'i ve Arduino debug derleme saati dışında yüklenen bölümler karşılaştırılır; byte-identical BIN iddia edilmez.

Birincil SDK davranış kaynağı: [ESP-IDFv5.5.5 uart.c](https://github.com/espressif/esp-idf/blob/v5.5.5/components/esp_driver_uart/src/uart.c); derlemede yerel LL/driver başlık hash'leri kaydedildi. Gerçek hareketli ESP32 kartı, native hosta giden fiziksel hatlar, rail/reset/READY bağları, READ/servo poz akışı, kalibrasyon, cloud OCR/TTS/eSIM ve sağlık ölçümü tamamlanmadı. Native STM32 hâlâ kalibrasyon boş/qualification false, v26 PCB384ref/328DRC/984çizilmemişkenar. Fiziksel sıkışma güvenliği ve bütün hedef tamamlanmış değildir.
