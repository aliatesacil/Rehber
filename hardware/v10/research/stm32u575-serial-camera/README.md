# STM32U575 seri kamera taşıma hedefi — 25 Ekim 2026

**Ayrı yerel firmware hedefi:** `firmware/stm32u575/RehberU575SerialCamera`. Eski `RehberU575InputRaw` ve dondurulmuş incelemeler değiştirilmedi. Batarya/servo/kapalı kamera tamamen ana gövdede, 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefleri korunur; bu çalışma fiziksel yeterlilik kanıtı değildir.

## Gerçek hedefe eklenenler

USART1, **PB6/A13 TX, PB7/B12 RX, AF7**, PCLK2=160 MHz / BRR=80 ile 2 Mbaud 8N1 olarak uygulanmıştır. Eşleme, önceki mimari incelemesinde saklanan ST DS13737 Rev10 Table27 ve bu derlemede sabitlenmiş ST SDK enum/AF makrolarıyla denetlendi. Gerçek USART1 kesme vektörü ve ana döngü poll çağrısı ELF/disassembly üzerinden doğrulandı. RX kesmesi her girişte en fazla16 baytı atomik ring'e koyar; TX kesmesi en fazla16 baytı 256 baytlık sahiplikli ara belleğin kopyasından TDR'ye verir. UART DMA kullanılmaz.

Foreground mevcut sınırlı TX kuyruğundan en fazla256 bayt hazırlayıp ISR'ye release/acquire ile devreder; stage bitene kadar üzerine yazılmaz. RX, CRC/frame ayrıştırıcısı ve callback'e yönlendirme mevcut CameraByteLink sınıflarını kullanır. UART framing/parity/noise/overrun ve ring taşması kesmede hata kilitler; foreground callback'ine fault bildirip UART'ı kapatır. TX kuyruğu hatası da aynı iptal yoluna gider.

Close, USART1 IRQ'yu durdurur, UE/interrupt/DMA bitlerini kapatır, peripheral reset+clock-off ve pending IRQ temizliği yapar; sonra stage/RX/TX'yi sıfırlar. TX PB6 LOW, RX PB7 analog olur. DMA pointer'ı paylaşılmadığı için stage baytı alındıktan sonra onun kopyası üzerinden aktarım yapılır. Gerçek FIFO/pin/analog sessizlik ölçülmedi; bu Close henüz BridgePowerGuard'ın kalifiye güç-kesme backend'i değildir.

Foreground aralığı >2 ms, READ/STOP/USB veya mevcut uygulama izninin kaybında link kapanır. STOP ayrıca mühürlü OCR işini de iptal eder. Normal link kapanışı yalnız kaynak/alıcı sahipliğini iptal eder, mühürlü host işini korur. Kapatma transport işlemidir; üst oturum sahibi kendi iptal/finish mantığını da uygulamalıdır.

## Açılış ve güvenilirlik sınırları

**UART açılışta kapalı, callback'ler kayıtlı değil ve dört qualification varsayılan false'dur.** Manuel open için köprü kablolaması, eski DVP sensörünün fiziksel ayrılması, baud/IRQ gecikmesi ve foreground schedule yeterlilikleri ile tam callback sahibi gerekir. True bayraklar ölçüm kanıtı değildir. Açılış, butonlar bırakılmış, USB yok, diğer kamera/kapak/ham sensör/sağlık işleri boşta ve mevcut nRF/motor sahibi hizmete hazırken mümkündür. Kapak hareketi mevcut CameraQuiescent kapısından UART aktifken reddedilir. Sağlık başlangıçlarına da seri-aktif engeli eklendi; fonksiyonlar kaldırılmadı.

RX olay zamanı `HAL_GetTick()-2` olarak konservatif2 ms geri alınır. Bu seçim **IRQ gecikmesi+SysTick hatasının bu sınır içinde ayrıca kalifiye edilmesini gerektirir**; RDR okuma anı donanım alım zamanının kanıtı değildir. Ölçülmüş gecikme veya throughput yoktur. FIFO kapalı kesmeli sürücünün gerçek 2 Mbaud CPU yükü/enerjisi doğrulanmadı; en kötü foreground döngüsü de ölçülmedi. Saat/CPU durmasına karşı bağımsız kesme sağlamaz.

## Eski kamera ile çakışma engeli

Bu hedef DCMI nesnesi/DMA node dizisi oluşturmaz; eski DCMI ve GPDMA1_Channel0 vektörleri Default_Handler olarak kalır. Açılışta bu IRQ'lar devre dışı bırakılır, aktif GPDMA0 sahibi varsa başlangıç reddedilir; DCMI peripheral resetlenir. Eski XCLK/SCCB arm, CameraRequest/Data/Release ve nRF sahibinin eski DVP cameraAcquire/peripheralOutput yolları kalıcı olarak reddedilir. Bu, seri mimari alternatifinde eski paralel kameranın aynı pin/belleği sürmesini önler.

SRAM3 **0x20040000..0x200BFFFF tek512 KiB** buffer olarak kalır; HostFrameStore/Receiver tek sahibidir. Eski mutable CameraData adresi döndürülmez. DCMI nodes bölümü0 bayt zorunludur. TZEN=0, DCACHE kapalı ve cold-boot sözleşmesi çalışma zamanında denetlenir; option byte/cache ayarları değiştirilmez.

**Mevcut v25 KiCad seri kablolamaya uygun değildir:** U201 A13 hâlâ CAM_D5, B12 hâlâ CAM_VSYNC ağındadır. Bu iki sensör çıkışı fiziksel olarak ayrılıp gerçek bridge/kablo/izolasyon devresine yeniden bağlanmadan UART profile doğrulanmış sayılamaz. Native kontrol raporu bu çakışmayı açıkça kaydeder. KiCad'e hayali UART ağı eklenmedi veya eski devre seri uyumlu ilan edilmedi.

## Derleme ve test

- Tam gerçek ST HAL/CMSIS + ARM toolchain ile ELF/HEX/BIN derlendi: **129912 bayt BIN** (127820 text +2092 data). FLASH rotaları için ayrılan son16 KiB korunur.
- Tek512 KiB SRAM3, sıfır DCMI node, gerçek UART1 vector index77, BIN/HEX/ELF flash segment eşliği ve main→SerialUartPoll çağrısı denetlendi.
- `_ebss=0x200085b4`; 192 KiB ana RAM'de mevcut heap/minimum stack4096 bayt rezervi sonrası **158284 bayt atanmış olmayan pay** var. Bu en kötü çağrı zinciri/stack/ISR ölçümü değildir; her `.su` yalnız fonksiyon başı stack verir.
- Eski87 hedef dosyasının82'si byte byte aynı;5'i değişti,3 dosya eklendi: toplam90. Sağlık/servo/nRF/USB çekirdekleri korunur. Eski kamera yolu yeni hedefte bilerek devre dışıdır; yeni uçtan uca kamera henüz onun yerini almamıştır.
- **45 yeni register testi**, gerçek `serial_uart_hardware.cpp` ve iki legacy stub dosyasını taklit HAL/register ortamında çalıştırdı. Qualification16 kombinasyon, ISR/RX16 sınırı, dört donanım hatası, STOP/izin/servis boşluğu, FIFO/queue/stage iptali ve iş sahipliği kapsanır. Ana main uygulaması hostta yürütülmedi; allow/main bağlantısı native kaynak/disassembly düzeyinde denetlendi.
- 256 bayt TX stage için1000 eşzamanlı frame; önceki719 bayt bağlantısı,340 oturum,83 sahiplik,93 güç,7076 alıcı ve1420 gönderici sentetik senaryosu tekrar geçti. ASan/UBSan açık; LSan ptrace ortamı nedeniyle kapalı, TSan uygulanmadı. Taklit register davranışı gerçek UART/FIFO/IRQ ölçümü değildir.

## Henüz bağlı olmayanlar

**HostCaptureSession/BridgePowerGuard gerçek GPIO/ADC güç backend'i ve kalifiye kapak pozu ile bağlanmadı.** Yeni hedef register edilebilir byte callback'lerini ve tek buffer sahibi API'sini sağlar; boot sırasında callback kaydı veya capture request yoktur. Kalıcı epoch üretimi, gerçek ESP32-S3 yakalama/immutable Source, bulut OCR/TLS/TTS ve fiziksel eSIM/operator kabulü bu değişiklikle tamamlanmaz. Varsayılan hareket sağlayıcısı hâlâ geçersiz; kalifiye fiziksel profil sunulmadı. Ürün firmware'i tamamlandı, programlandı veya üretime hazır iddiası yoktur. USB'nin devralınmış1209:0001 VID/PID'si yalnız özel laboratuvar içindir.

Tam358 parça sığma, hareketli kamera bağlantısı,60 g, kapak kuvveti/tutma/çevrim/ergonomi, pil süresi ve nabız/SpO₂ ölçümü hâlâ açık. Kullanıcının numune üretememesi değiştirilmedi; yeniden numune sorulmadı veya tedarikçiye mesaj gönderilmedi.

## Tekrar üretme

1. `python3 scripts/firmware/build_u575_serial_camera.py`
2. `python3 scripts/tests/test_u575_serial_camera.py`
3. `python3 scripts/hardware/check_u575_serial_camera_native.py`

Bu komutlar çalışma alanında yeni inceleme henüz freeze edilmeden çalışır. `release/rehber-stm32-seri-kamera-uart-hedefi-inceleme.zip` teslimi sabit kaynaklar, rapor, firmware çıktıları ve lisanslarıyla sabitlenmiş ST SDK kaynaklarını içerir. Harici Python3/g++/pthread ve `/tmp/rehber-stm32-arm/bin` araç zinciri gerekir; toolchain dahil değildir. İzole tekrar için manifest yalnız çıkarılmış geçici kopyada kaldırılır. Paket denetimi tam native build+host test+ELF denetimini tekrarlar; BIN ve native/test raporları eşleşir. Mutlak debug/MAP yolları nedeniyle ELF/MAP hash'lerinin izole kökte aynı olduğu iddia edilmez.
