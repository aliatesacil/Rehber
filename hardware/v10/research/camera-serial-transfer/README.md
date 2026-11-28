# Hareketli kamera için seri görüntü alıcısı

**Uygulanan: donanımdan bağımsız protokol, akış ayrıştırıcısı ve işlemli görüntü alıcısı.** [CameraTransfer.h](../../../../firmware/protocol/CameraTransfer.h) yeni kamera köprüsü önerisinin yazılım bileşenidir. Güncel STM32 firmware'i, KiCad devresi ve mekanik parçalar değiştirilmedi. ESP32 kamera yakalama/gönderici, UART1, gerçek görüntü deposu ve OCR bağlantısı henüz uygulanmadı. Servo hareketi bu bileşenle etkinleşmez.

## Görüntü ne zaman kullanılabilir?

Ana işlemci, sıfır olmayan 64 bit `epoch` ve 32 bit `ticket` ile bir istek açar. Bu **kimlik çifti**, güç kesilmesi veya yeniden başlatma dahil tekrar kullanılmamalıdır. Bunu sağlayan kalıcı sayaç/oturum üreticisi henüz bağlı değildir. Köprü yeni istekte yeni görüntü yakalamalıdır; protokol tek başına görüntünün gerçekten o an çekildiğini kanıtlayamaz.

`BEGIN` toplam boyutu ve bütün görüntünün CRC'sini bildirir. `DATA` parçaları kesin sıra ve offset ile özel depoya yazılır. Boyut 4–524288 bayt; parça 1–512 bayttır. `END`, bütün baytlar alındığında, toplam CRC ve JPEG SOI/EOI işaretleri eşleştiğinde deponun `commit` metodunu çağırır. Bu kontroller tam JPEG kod çözme veya OCR doğruluğu kontrolü değildir.

`Sink.begin/write` yalnız yayımlanmamış depoya erişir; `commit` atomik olarak yayımlar. `invalidate`, hem yarım aktarımı hem önceki yayımlanmış görüntü referansını kaldırmalıdır. Testte bellek deposu kullanıldı; ürün deposu henüz yoktur. Depolama hatası, yanlış kimlik/sıra/offset/boyut/CRC, iptal, UART hatası veya güç kaybı görüntüyü geçersizleştirir. Başarısız oturum kendi kendine yeniden başlamaz.

Her kabul edilen paket için ACK hazırdır. Gönderici ACK almadan sonraki pakete geçmemeli; alıcı son kabul edilen paketin **tam bayt kopyasını** saklar. Kaybolan ACK sonrası aynı paket tekrarlandığında depoya yeniden yazılmaz, yeniden commit edilmez ve aynı ACK tekrar verilir. Daha eski veya değiştirilmiş paket reddedilir. ACK için yalnız parmak izi/CRC eşitliğine güvenilmez. Göndericinin retry sayacı ve ACK denetimi bu aşamada uygulanmadı.

## Tel biçimi — proje içi sürüm 1

Bütün sayılar little-endian. Sabit başlık 40 bayt, en fazla 512 bayt payload:

| Offset | Bayt | Alan |
|---:|---:|---|
| 0 | 4 | ASCII `RCAM` |
| 4 | 1 | Sürüm 1 |
| 5 | 1 | BEGIN=1, DATA=2, END=3, ABORT=4, ACK=5 |
| 6 | 2 | Payload uzunluğu |
| 8 | 8 | Epoch |
| 16 | 4 | Ticket |
| 20 | 4 | Paket sırası |
| 24 | 4 | Görüntü offset'i |
| 28 | 4 | Toplam görüntü boyutu |
| 32 | 4 | Bütün görüntünün CRC-32'si |
| 36 | 4 | Başlığın ilk 36 baytı + payload CRC-32'si |
| 40 | 0–512 | Payload |

CRC-32/ISO-HDLC: yansıtılmış polinom `0xedb88320`, başlangıç/final XOR `0xffffffff`; `123456789` → `cbf43926`. 2 Mbaud, 8N1 ve 512 KiB için 1024 DATA + BEGIN/END ve bunların 1026 ACK paketi toplam **606368 bayt** taşır. Stop-and-wait ile yalnız tel üzerindeki ideal alt süre **3,03184 s** olur; yakalama, işlem, ACK aralıkları ve tekrarlar hariçtir. Önceki 2,62144 s yalnız payload hesabıydı. Gerçek hız ölçülmedi.

CRC, kötü niyetli bir eşe karşı kimlik doğrulama sağlamaz.

BEGIN sıra/offset/payload=0. DATA sıra 1'den başlar; offset önceki kabul edilmiş bayt sayısıdır. END bir sonraki sıra, toplam offset ve boş payload taşır. BEGIN/DATA/END'de toplam ve görüntü CRC alanları sabit kalır. ACK, kabul edilen sıra ile **kabul sonrası** offset'i, aynı epoch/ticket/toplam/görüntü CRC'sini ve boş payload'ı taşır. ABORT aktif oturumu başarısız kılar; bu sürümde hata ACK'si yoktur.

## Zaman ve çağıran sistem sözleşmesi

Proje bütçeleri: ilk BEGIN dahil ilerleme yoksa **1500 ms**; istek açılışından itibaren **30000 ms** mutlak ömür. Başarılı görüntünün kullanım ömrü de bu 30 saniyelik aralığa dahildir. Tekrar paketler süreyi uzatmaz. Saat hesabı uint32 taşmasını destekler; çağıran sistem düzenli poll yapmalı ve 2³² ms'lik gözlemsiz aralık bırakmamalıdır. Bunlar ölçülmüş donanım süreleri değildir.

Her yeni `arm` öncesinde `Stream.reset()` yapılmalıdır. UART RX IRQ yalnız sınırlı bir ring tamponuna bayt koymalı; foreground kod `feed`, `tick`, alıcı ve depo çağrılarını tek bağlamda yürütmelidir. UART framing/overrun veya ring taşması `Stream.fault()` olarak bildirilir; sessizce bayt atılmaz. Akış içinde hatalı başlıktan senkron arayarak devam edilmez; yeni oturum gerekir. Yarım paket kendi ilk baytından 1500 ms sonra reddedilir.

`ready(now)` görüntüyü kullanmadan hemen önce kontrol edilmelidir. Sink metodları sınırlı süreli, reentrant olmayan çağrılardır; gelen parça pointer'ı saklanmaz. Gerçek ürün için bu süre ve zamanlayıcı/IRQ bütçeleri ölçülmelidir. Yerel `cancel/powerLost`, depoyu geçersizleştirir; köprüye komut göndermez ve fiziksel gücü kesmez. Besleme anahtarı, UART geri besleme önlemi ve güç sıralaması ayrıca gerekir.

## Bellek ve mevcut firmware ile bağlantı

Cortex-M33 nesne derlemesi: **2160 bayt `.text`**, Receiver 1168 + Stream 568 = **1736 bayt** nesne belleği. Nesne dosyasındaki `.bss`, bu iki boyutu ölçen sembollerdir; gerçek firmware'e eklenmiş bellek değildir. Görüntü deposu, UART ring, callback bağlamı, sender ve yığın bu rakama dahil değildir. Heap bağımlılığı yoktur.

Derleyici `.su` raporunda `accept` 608, `decode` 48 bayt kendi fonksiyon yığını kullanır. Bunlar toplam çağrı zinciri veya IRQ iç içe geçmesi hesabı değildir. Paketleri sıfırlarken ek 552 bayt geçici nesne oluşturulması önlendi.

Güncel `RehberU575InputRaw/camera_dma_hardware.cpp` zaten `.camera_dma` bölümünde 512 KiB görüntü tamponuna ve doğrudan DCMI yakalamasına sahiptir. **İkinci bir 512 KiB tampon eklenmiş değildir.** Seri hedefte bu tamponun yeniden kullanımı için DCMI devre dışı bırakılmalı, tek sahiplik ve tüketici ömrü bağlanmalıdır; mevcut `CameraDmaCore` aynı anda sahibi olamaz. PB6/PB7 de halen DCMI uçlarıdır. Yeni UART hedefi, linker/RAM bütçesi ve OCR tüketicisi doğrulanmadan bileşen gerçek hedefe eklenmemelidir.

## Doğrulama ve açık işler

`python3 scripts/tests/test_camera_serial_transfer.py`

**7076 sentetik senaryo**, ASan/UBSan: maksimum 512 KiB görüntü, tek bayt parçalar, chunk sınırları, bütün DATA paketinin her bitini bozma, geçerli CRC ile hatalı metadata, sıra/kısmi aktarım, depo hataları, tekrar paket, iptal/güç kaybı, süre/uint32 taşması, yarım akışın her prefix'i ve 2000 deterministik gürültü akışı. Python `struct` + `zlib` ile bağımsız üretilmiş **81 örnek** (37 geçerli codec, 44 geçersiz) endian/alan/CRC ve yeniden kodlama eşleşmesini doğrular. Codec örneği kabulü, alıcı durum makinesi kabulü anlamına gelmez. LSan ptrace ortamında desteklenmediğinden kapalıdır.

Başarılı senaryolardaki görüntü verileri SOI/EOI taşıyan sentetik baytlardır; geçerli bir JPEG dosyası veya optik kamera testi değildir.

Cortex-M33 için derlenen nesne tam firmware'e link edilmedi; gerçek UART'ta ölçüm yapılmadı. Gönderici/ACK retry, kamera yakalama, kalıcı kimlik üretimi, depo/OCR entegrasyonu ve güç devresi sonraki işlerdir. Esnek bağlantı malzemesi/çevrim dayanımı, sıkışma koruması/kuvvet, tam PCB sığması, 60 g, pil süresi ve gerçek nabız/SpO₂ ölçümleri açık kalır. Batarya, servo ve kamera tamamen ana gövdede tutulur.
