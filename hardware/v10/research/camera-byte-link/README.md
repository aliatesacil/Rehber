# Sınırlı kamera bayt bağlantısı — 25 Ekim 2026

`firmware/protocol/CameraByteLink.h` önceki tam paketli oturumun altına seri bayt ayrıştırıcı, atomik tek üretici/tek tüketici RX kuyruğu ve sınırlı TX kodlayıcı kuyruğu ekler. **Batarya, servo ve kapalı kamera ana gövdede kalır; 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefleri korunur.** Bu aşama fiziksel sığma/kütle kanıtı değildir.

## Veri yolu

- `CameraIngress<2048>`: tek UART ISR üreticisi, tek foreground tüketicisi. Her baytla ilk alınma zamanı saklanır. 32 bit atomik head/tail release/acquire düzeni kullanır; ARM için always-lock-free derleme şartıdır. Dolu kuyruk yeni baytı sessizce atlamaz: hata kilitlenir, sonraki push/pop reddedilir. UART framing/parity/overrun/DMA hatası ISR'den `reportFault` ile bildirilmelidir.
- `CameraDispatcher`: tek 552 bayt çalışma alanında RCTL/32 bayt kontrol ve RCAM/40+0..512 bayt görüntü/ACK paketlerini ayırır. Sihir/sürüm, ayrılmış kontrol alanları ve uzunluk sınırı erkenden denetlenir. Tam paket asıl oturumun kontrol/görüntü girişine gider; CRC, kimlik ve durum orada denetlenir. Bilinmeyen bayt sonrası tarama/yeniden eşleme yoktur; hata kilitlenir.
- `CameraTxQueue<4>`: dört tam çerçevelik sınırlı foreground kuyruğu. Mesajlar doğrudan slotta kodlanır. Taşma veya kodlama hatası kilitlenir. Taşıma sürücüsü `take` ile her defasında en fazla 64 baytı **kendine ait** ara belleğe kopyalar. Slot adresi/DMA pointer'ı dışarı verilmez. Sıra ve kısmi çerçeve konumu korunur.
- `serviceCameraIngress`: çağrı başına en fazla 512 bayt işler. Hata, endpoint'in `transportFault` yoluna gider; host oturumu iptal ve güç denetimi kapanışını çalıştırır. Endpoint adapter host için o anki poz yeterliliğini ayrıca sağlar.

## Süre ve bellek bütçesi

Bir baytın alınma zamanından foreground işlenmesine kadar izin verilen yaş **5 ms**; bir kısmi çerçevenin ilk baytından tamamlanmasına kadar mutlak bütçe **20 ms**. Bunlar proje değerleridir; gerçek UART/ISR gecikmesiyle kalifiye edilmedi. Kuyruktan çıkarma zamanı yeni alınma zamanı olarak yazılamaz. Gelecek zaman, geriye giden alım zamanı ve saat taşması denetlenir; monoton uint32 ms kaynak ve yarım sayaç periyodundan kısa gözlem aralıkları gerekir.

**5 ms yaş sınırı tek başına sürekli aktarım servis kapasitesi sağlamaz.** Model 2 Mbaud/8N1, yani yön başına 200 bayt/ms'dir. 512 baytlık servis çağrıları sürekli veri altında ortalama en az 390,625 çağrı/s gerektirir; yalnız 5 ms'de bir çağrı yetersizdir. Testte 1 ms servis ve yön başına en fazla 200 bayt/ms kullanıldı. Gerçek firmware scheduler ve en kötü ISR/işleme gecikmesi ölçülmelidir. Testte kullanılan simüle ms, gerçek CPU çalışma süresi ölçümü değildir.

Cortex-M33 nesnesi **1474 bayt text**. Varsayılan her uç için:

| Nesne | ARM RAM |
|---|---:|
| RX 2048 bayt + bayt başı zaman + atomik metadata | 16396 bayt |
| TX 4 çerçeve + metadata | 2232 bayt |
| Ayrıştırıcı | 576 bayt |
| Toplam | **19204 bayt** |

Bunlara 512 KiB görüntü, session/sender/receiver/guard, sürücü/DMA ara belleği, stack ve diğer firmware RAM'i dahil değildir. Ek görüntü tamponu ayrılmaz. Metadata ve kuyruklar için heap veya harici atomik runtime bağımlılığı yoktur. Tam hedefe bağlanmadan toplam SRAM sığması iddia edilmez. `.su` yalnız fonksiyon başı stack raporudur.

## Gerçek bağlantı için zorunlu sözleşmeler

RX'te yalnız bir ISR üreticisi ve bir foreground tüketicisi olabilir. Başka IRQ veya DMA aynı head/tail/veri alanına yazamaz. `at` gerçek alınma zamanını ve kalifiye gecikmesini temsil etmelidir; geç çalışmış IRQ'nun zamanı eski verinin yaşını gizleyemez. Hatalı/taşan UART donanım bayrağı mutlaka bildirilmelidir. Bu backend henüz uygulanmadı.

`resetQuiesced` yalnız UART IRQ/DMA üreticisi durdurulmuş ve boşta iken çağrılabilir. TX de iptal edilip DMA/FIFO faaliyeti tamamlanmalı; eski RX/FIFO/IRQ durumları temizlenmelidir. Ardından ring/parser/TX birlikte yeni oturum için açıkça sıfırlanır. `Link.discardLink` gerçek backend'de bu quiescence işlemini sağlamadan başarılı dönemez. Sınıflar fiziksel IRQ/DMA'yı kendileri durdurmaz.

Parser callback'i içinde yeniden feed/service çağrısı yapılamaz. Hata callback'i üzerinden kendiliğinden yeni oturum veya izin verilmez. Gerçek adapter, hata kilidini yalnız quiescent rearm sırasında açmalıdır. UART/DMA'ya önceden kopyalanmış baytları TX queue reset geri alamaz; bu baytlar durdurulmadan yeni oturum başlatılamaz. Backend teslim/iletim hatası oturumun transportFault yoluna bildirilmelidir.

Güç kaybı/taşıma hatası kaynak sahipliğini iptal eder; önceden doğrulanmış/mühürlenmiş host OCR işini otomatik silmez. Kullanıcı STOP ayrıca HostCaptureSession.stop ve ağ/TTS iptalini çağırmalıdır. CRC saldırgan eşe karşı kimlik doğrulaması değildir.

## Kanıt

`python3 scripts/tests/test_camera_byte_link.py` **719 yeni sentetik senaryo**: dört çerçeve boyunun bütün bölünme noktaları, birleştirilmiş kontrol/görüntü, gürültü ve sürüm/uzunluk/CRC hataları, tam 20 ms kısmi süre, 5 ms yaş, geriye/gelecek zaman, sayaç/saat taşması, kuyruk taşması ve donanım hatası yönlendirmesi. Bu sayının çoğu çerçeve bölünme noktası denetimidir; fiziksel çevrim sayısı değildir.

Ayrı üretici/tüketici thread'leriyle **1.000.000 olay** boyunca FIFO/bayt/zaman eşleşmesi denetlendi. ASan/UBSan açık; TSan uygulanmadı ve test donanım ISR/DMA bellek/cache doğrulaması değildir. Ptrace ortamında LSan kapalıdır.

Gerçek güç denetimi, Receiver, Sender, HostFrameStore ve iki uçlu session sınıfları yeni sınırlı TX, RX ve parser üzerinden 4/513/524288 baytlık görüntüleri 0/2000 ms çekim gecikmeleri ve saat taşmasıyla aktardı. Link adapter testte tek thread içinde IRQ/DMA'nın durduğu varsayımıyla discard yapar; gerçek HAL bağlı değildir. Eski 340 oturum, 83 sahiplik, 93 güç, 7076 alıcı, 1420 gönderici senaryosu ve altı bağımsız Python codec hesabı tekrar geçti.

**Gerçek STM32/ESP32 UART ISR/DMA, kamera yakalama, GPIO/ADC, kalıcı epoch sağlayıcısı ve OCR/TLS/TTS bağlı değildir.** ARM derlemesi yalnız bileşen nesnesidir. Güncel üretimlik firmware hedefi, 358 parçalı ana KiCad ve mekanik değişmedi. Tüm güç yeterlilik bayrakları gerçek uygulamada varsayılan false kalır. Tam sığma/60 g, kapak kuvveti/tutma/dayanıklılık/ergonomi, gerçek pil ömrü ve nabız/SpO₂ fiziksel doğrulaması hâlâ açık.

`release/rehber-kamera-sinirli-bayt-baglantisi-inceleme.zip` kaynak, test, ARM ve rapor paketidir; ayrı dizinde aynı rapor/nesneyle tekrar üretilir. Harici Python3, g++/pthread ve `/tmp/rehber-stm32-arm/bin` araç zinciri gerekir. Package-check ve release replay sonradan üretilen dış kanıtlardır, ZIP içinde kendilerini hash'lemezler.
