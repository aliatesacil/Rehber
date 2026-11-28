# STM32: güç/poz kapılı seri çekim oturumu — 27 Ekim 2026

`firmware/stm32u575/RehberU575SerialCapture` gerçek GPIO/ADC güç denetimi ile UART byte backend'ini `HostCaptureSession` üzerinden birleştirir. **96 dosya:91 parent dosyası aynı,3 değişik,2 yeni.** Batarya,servo ve kapalı kamera ana gövdede;47×41×9,85mm ve kordon/toka dahil≤60g gereksinimleri korunur. Önceki firmware/KiCad/mekanik kaynakları değiştirilmez.

## Yeni bağlantı

`Stm32CaptureHost`, main içinde UART/SRAM ve güç guard'ı başladıktan sonra statik, hizalı alana placement-new ile kurulur; heap/görüntü kopyası ayırmaz. Callback tablosu bu tek sahip nesneye kaydedilir. UART boot'ta hâlâ kapalı; dört UART qualification alanı ve güç/ADC kalibrasyonu varsayılan geçersizdir. Callback kaydı güç veya çekim başlatmaz.

Manuel request, caller'ın tekrarsız epoch/ticket kimliği, gerçek guard'ın güncel Online durumu, boş görüntü RAM'i ve mevcut `Rehber_LidImageAllowed()` kanıtıyla kabul edilir. Bu poz kapısı mevcut pasif sensör/stop/hardware-quiet yoludur; gerçek kalibrasyon/poz doğruluğu yeni testlerle kanıtlanmadı. Hareket veya drift sonrası geçersiz poz yeni çekimi reddeder, devam eden aktarımı iptal eder. Eski paralel kamera/XCLK/DMA yolu kapalı kalır.

Host REQUEST yollar; READY geldikten sonra Receiver'ı arm edip ilk istek zamanıyla RAM'i reserve eder ve GO verir. Seri BEGIN/DATA/END alıcısı bütün uzunluk/kimlik/CRC/JPEG işareti denetimlerini kullanır. Sender son END ACK'sini kabul edip DONE yollayana kadar normal kapanış yapılmaz. Ardından görüntü host OCR işine mühürlenir, gerçek güç guard'ı MR LOW/UART kapat/ON LOW yolunu çalıştırır. Receiver/source iptali mühürlü işi silmez.

İş hazır olduktan sonra token ile en fazla512baytlık parçalar okunur; mutable frame pointer'ı verilmez. Token/generation/yaş eşleşmesi sonuç yayımlanmadan hemen önce tekrar denetlenmelidir. Release ve STOP eski token'ları geçersiz kılar. STOP/READ/USB ana döngüde işi de iptal eder; daha önce dış kuyruğa kopyalanmış ağ/TTS baytları geri alınamaz. Ağ/TTS gerçek backend'i bu aşamada yoktur.

## UART yaşam döngüsü

İstek başlangıcında eski IRQ/ring/TX/stage verisi, gerçek UART close/reset yoluyla temizlenir; guard hâlâ güncelse qualified UART yeniden açılır. Kapanış callback'i içinde parser reset/reopen yapılmaz. Hata veya DONE callback'i sırasında link yalnız kapanır; parser kendi dispatch stack'inde yeniden kurulmaz. Gönderme/kuyruk hatası Session fault yoluna gider. Qualification iptali kaynak oturumunu kapatır; önceden tamamlanmış host işi sıradan transport iptalinde korunur. Kullanıcı STOP onu da siler.

Koordinatör aktifken başka valid UART profili yükleme veya dolu RAM'i yeni çekimle üzerine yazma reddedilir. UART qualification alanlarından birinin geri alınması aktif aktarımı iptal eder. Runtime callback'leri ve bütün API'ler tek foreground bağlamında kullanılmalıdır. Main ISR çağrılarını reddeder; ISR yalnız sınırlı byte kuyruğunu doldurur.

## Elle kullanılan API

`SerialCaptureApi.h`: configure,request(epoch,ticket),stop,job,read,matches,release. Güç/ADC commissioning API'si önceki `BridgeHardware.h` yolundadır. **Fiziksel READ butonu yeni request'e bağlanmadı; mevcut akışta basılması iptal eder.** Kapak hareketi için gerçek kalibrasyon sağlayıcısı hâlâ varsayılan geçersizdir; otomatik hareket/çekim veya geçerli örnek profil eklenmedi.

**Reboot boyunca kalıcı tekrarsız epoch sağlayıcısı uygulanmadı.** API bunu dış caller'dan ister; bu paketteki manuel değerler ürün kimlik politikası değildir. Aynı runtime'da eski epoch/ticket/generation reddedilir, reboot için ayrıca kalıcılık gerekir. Cloud OCR/TLS/TTS/eSIM payload yolu,Android kullanıcı akışı ve gerçek ESP32-S3 yakalama/Source/Xtensa firmware henüz yoktur.

## Test ve native kanıt

- **35 yeni birleşik senaryo**, gerçek native GPIO/tek-ADC/guard adaptörü, yeni callback sahibi, mevcut HostCaptureSession/Receiver/Sender/Store/byte parser sınıflarını birlikte çalıştırdı. UART register etkileri ve kamera sürücüsü taklittir; gerçek main hostta yürütülmedi.
- 4/513/524288bayt test yükü,0/2000ms çekim bekleme,saat taşması, bir/dört kayıp son END ACK, Request/Receiving/AwaitDone aşamalarında poz/FLT/uygulama izni/taşıma kaybı,callback içinde reopen olmaması,qualification iptali,STOP/eski token/süre/release kapsanır.
- Byte modelinde yön başına≤200bayt/ms vardır; her bayt2ms konservatif timestamp bias'ıyla sınırlı ring/parser'dan geçer. Bu gerçek 2Mbaud throughput veya IRQ gecikme ölçümü değildir.
- **72 GPIO/ADC/guard ve52 gerçek UART kaynak register regresyonu** yeni hedef dosyalarıyla tekrar geçti.1000 eşzamanlı TX stage frame'i; ASan/UBSan açık,LSan ptrace nedeniyle kapalı,TSan uygulanmadı. Kamera test verisi JPEG SOI/EOI işaretli sentetik yüktür; optik kare veya çözülebilir tam JPEG/OCR doğruluğu kanıtı değildir.
- Tam ST HAL/CMSIS ARM ELF/HEX/BIN **138548bayt** (136452text+2096data). Tek512KiB SRAM3 ve sıfır DCMI node korunur; ikinci görüntü belleği yoktur. Native main startup/callback/job API/guard/UART bağlantıları,UART vektörü ve v26 sekiz pin eşleşmesi kontrol edildi.
- `_ebss=0x200086f0`;192KiB ana RAM'de4096bayt minimum heap/stack rezervi sonrası157968bayt atanmış olmayan pay. Gerçek stack derinliği/ISR/CPU/akım ölçümü değildir.

Kalibrasyon katsayıları verilmedi; bütün gerçek güç/ADC/UART qualification alanları varsayılan false'dur. Testlerde true yapılan fizikselVerified/error alanları ölçüm kanıtı değildir. V26'nın1% divider'ı kalibrasyonsuz±33mV yapabilir;≤10mV şartı fiziksel olarak sağlandı denmez. Gerçek rail/termal/ISR/schedule qualification ve bağımsız donanım kesmesi yoktur.

V26 hâlâ384referanslı geçiş devresidir:328DRC,8eski açık hat uyarısı,984çizilmemiş kenar. Hareketli aktif kamera kartı/flex, tam47×41×9,85mm sığma/60g, kuvvet/tutma/çevrim/ergonomi, pil süresi ve nabız/SpO₂ doğrulaması açık. Firmware programlanmadı. USB1209:0001 devralınmış özel laboratuvar VID/PID'sidir.

Derleme/test/audit betikleri `build_u575_serial_capture.py`, `test_u575_serial_capture.py`, `check_u575_serial_capture_native.py` dosyalarıdır. Paketleme önce izole kaynaktan, sonra tam ZIP'ten native build/test/audit tekrarlar; BIN ve raporlar aynı olmalıdır. ST SDK kaynak/lisansları dahil, ARM araç zinciri `/tmp/rehber-stm32-arm/bin` haricidir. ELF/MAP debug yolu hash eşliği iddia edilmez.
