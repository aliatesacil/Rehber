# Çekim isteği ve kamera aktarım oturumu — 25 Ekim 2026

`firmware/protocol/CameraCaptureSession.h` host ve kamera bridge uçlarını birlikte yönetir. **Batarya, servo ve kapalı kamera ana gövdede; kapalı hedef 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g.** Bu aşama yerleşim veya fiziksel doğrulama sağlamaz.

Önceki görüntü alıcısını çekim isteği anında arm etmek, 1500 ms boyunca görüntü başlamazsa hataya düşürüyordu. Yeni akışta çekim ayrı beklenir. Alıcı yalnız kamera `READY` bildirdikten sonra arm edilir. Görüntünün host sahipliği için kullanılan zaman ise **ilk host isteğinin zamanı** olarak kalır; uzun çekim eski görüntüyü yeni saydırmaz.

## Oturum akışı

1. Güç denetimi zaten Online ve güncel, kapak pozu yeterli, RAM boşken host `REQUEST(epoch,ticket)` gönderir. Kamera güç açılışı/rearm ve gerçek poz sağlayıcısı dış katmandadır.
2. Bridge tek bir asenkron çekim başlatır. Aynı REQUEST tekrarı çekimi yeniden başlatmaz. Sürücü sonuçta aynı istek kimliğiyle kilitlenmiş görüntünün uzunluk ve CRC'sini `READY` olarak verir.
3. Host alıcıyı **o anda** arm eder, RAM'i ilk isteğin zamanıyla reserve eder ve `GO` gönderir. Bridge ancak GO'dan sonra mevcut Sender'ı başlatır. Tekrarlanan READY/GO alıcıyı/sender'ı yeniden başlatmaz veya süreleri yenilemez.
4. Mevcut RCAM BEGIN/DATA/END ve ACK akışı kullanılır. READY'deki kimlik, uzunluk ve görüntü CRC'si her görüntü paketinde ayrıca denetlenir. Host her ACK'yi ayrı sınırlı kuyruğa kopyalatır.
5. Host END'i doğruladığında henüz OCR işine devir veya normal kapatma yapmaz. Bridge göndericisi son END ACK'sini kabul edip kaynak lease'ini bıraktıktan sonra `DONE` yollar. Host yalnız doğru DONE sonrasında görüntüyü mühürleyip güç denetiminin finish yolunu çağırır. Son ACK dört kez kaybolursa aynı END yeniden ACK'lenir; normal akışta güç bu bekleme süresince korunur. Hata/STOP/güç izni kaybında kapanış beklemez.
6. Host job token'ı OCR tüketicisine verir. Sonucu yayımlamadan önce mevcut HostFrameStore.matches kontrolü ve ağ/TTS iptal politikası gerekir. Kamera güç kaybı mühürlü host işini silmez; kullanıcı STOP onu da iptal eder.

DONE, işbirliği yapan Sender'ın ACK kabul ettiğine dair protokol mesajıdır; kimlik doğrulaması veya fiziksel yeni çekim kanıtı değildir. DONE tamamen kaybolursa doğru görüntü alınmış olsa bile OCR'a devir yapılmaz. Bridge kontrol/hata sonucu hosta hemen ulaşmayabilir; host kendi mutlak zaman aşımıyla keser. Hata sonrası yeniden çekim otomatik değildir.

## Sınırlar ve zamanlar

- İlk istekten çekim bekleme: host ve bridge'de **4000 ms**. Her taraf kendi başlangıcından ölçer; taşıma gecikmesi bu bütçeyi tüketir. Tam sınırda gelen sonuç kabul edilmez.
- READY→GO/ilk BEGIN ve END→DONE bekleme: **1000 ms**. Kontrol tekrar aralığı **200 ms**. REQUEST, yalnız ilk 4000 ms içinde yinelenir. GO alıcı Armed iken yinelenir; ilk BEGIN sonrasında alıcının mevcut 1500 ms ilerleme sınırı kullanılır.
- Her uçta ilk istekten toplam aktif oturum: **8000 ms**. Kısmi ilerleme ve tekrarlar bu süreyi uzatmaz. Mevcut bağımsız yazılım güç denetiminin 10000 ms ON bütçesi de ayrıca geçerlidir; açılış ve isteğe kadar geçen zaman bu bütçeyi tüketir.
- Bridge DONE'u en fazla 1000 ms boyunca dönemsel tekrarlar. Aynı kimlikli tekrar isteği/GO'ya DONE yanıtı verebilir; bu yeni çekim değildir. Gövde gücü, gerçek host denetimi tarafından kesilmelidir.
- Host RAM'i READY öncesi henüz reserve etmez; **HostCaptureSession aktifken tek çekim yöneticisi olmalıdır**. Başka kodun eski beginHostCapture API'sini çağırması veya RAM'e/DMA'ya yazması dış sahiplik ihlalidir. READY anında RAM tekrar boşluk kontrolünden geçer.
- Monoton uint32 ms saat, düzenli foreground servis ve ortak bağlam gerekir. Guard için güncel örnek/servis aralığı ≤5 ms şartı korunur. CPU/saat durursa bu yazılım fiziksel kesme garantisi vermez.
- Nesneler kopyalanamaz/taşınamaz; referans verilen RAM, Receiver, Guard, Driver ve Link nesneleri ilgili session'dan uzun yaşamalıdır. Link/driver callback'leri sınırlı süreli, senkron ve yeniden girmeyen çağrılardır.

## Kontrol paketi v1

Bütün çok baytlı alanlar little endian; tam uzunluk **32 bayt**.

| Ofset | Boy | Alan |
|---|---|---|
| 0 | 4 | `RCTL` |
| 4 | 1 | sürüm 1 |
| 5 | 1 | REQUEST=1, READY=2, GO=3, DONE=4, CANCEL=5, ERROR=6 |
| 6 | 2 | ayrılmış, sıfır zorunlu |
| 8 | 8 | epoch, sıfır olamaz |
| 16 | 4 | ticket, sıfır olamaz |
| 20 | 4 | görüntü bayt sayısı |
| 24 | 4 | görüntü CRC32 |
| 28 | 4 | ilk 28 baytın CRC32'si |

READY/GO/DONE uzunluğu 4..524288; diğerlerinde uzunluk ve görüntü CRC alanı sıfırdır. CRC mevcut RCAM ile aynı yardımcıyı kullanır. CRC saldırgan eşe karşı güvenlik sağlamaz. REQUEST/CANCEL/ERROR yalnız kimlik taşır; hata nedeni telemetrisi bu sürümde yoktur.

Sürücü `begin` ile asenkron yakalamayı başlatır, `poll` ile Pending/Ready/Failed döndürür. Ready'deki Control metadata'sı Sender'ın acquire/read ile aynı değişmez kareyi vermelidir. Acquire sonucu farklı uzunluk/CRC dönerse ilk BEGIN hosta gönderilmeden bridge hata verir. `release` başarısız acquire sonrasında da güvenli, `cancel` idempotent olmalıdır. Bunlar sürücü sözleşmeleridir; taklit test fiziksel kamera sürücüsünün bunları sağladığını kanıtlamaz.

## Doğrulama ve teslim kapsamı

`python3 scripts/tests/test_camera_capture_session.py` **340 yeni sentetik senaryo** çalıştırdı. Bunların 256'sı kontrol paketinin her bir bitini bozma denetimidir; 340 fiziksel çevrim değildir. Gerçek BridgePowerGuard, Receiver, Sender ve HostFrameStore sınıfları birlikte kullanıldı; güç örnekleri ms başına ilerletildi, paketler en çok yön başına ms'de bir iletildi. 4/513/524288 bayt, 0/2000/3900 ms çekim gecikmeleri ve saat taşması birlikte denendi. Geçersiz sürücü metadata'sı, kuyruk hatası, kaynak edinme/okuma hatası, kayıp REQUEST/READY/GO/DONE/END ACK, STOP/poz/güç kaybı ve yavaş ilerlemeyle tam 8000 ms toplam sınırı kapsanır.

Kontrol codec'i altı mesaj için bağımsız Python struct/zlib hesabıyla eşleşti. Eski 83 sahiplik, 93 güç, 7076 alıcı ve 1420 gönderici senaryosu tekrar geçti. ASan/UBSan açık; ptrace ortamında LSan kapalı.

Cortex-M33 nesnesi **6226 bayt text**; host session **152 bayt**, Sender dahil bridge session **768 bayt** metadata. Harici Receiver/Guard/Store, görüntü belleği, capture backend'i ve link kuyrukları bu nesne boyutlarına dahil değildir. `.su` fonksiyon başı stack ölçer; çağrı zinciri üst sınırı değildir. Heap bağımlılığı yoktur. Bridge için M33 bileşen derlemesi kodun taşınabilirlik denetimidir; **ESP32 Xtensa hedef derlemesi veya tam STM32 firmware değildir**.

**Gerçek UART byte-stream ayırıcı, sınırlı ring/ACK kuyrukları, DMA sahipliği, GPIO/ADC, kamera sürücüsü, kalıcı epoch sağlayıcısı ve bulut OCR/TLS/TTS henüz bağlı değildir.** Kontrol ve RCAM tam paket girişleri testte ayrı yönlendirilir. Fiziksel byte-stream backend'i, RCTL/RCAM sihirlerini ayırmalı; parça/çerçeve zaman aşımı, taşma, reset ve eski kuyruk temizleme hatalarını oturuma bildirmelidir. Callback'in true döndürmesi tel üzerinde teslim veya gerçek güç kesme kanıtı değildir.

Güncel STM32 hedefi, 358 parçalı ana KiCad, mekanik ve önceki sabitlenmiş aşamalar değişmedi. Gövdeye tam sığma, hareketli bağlantı, kapak kuvveti/tutma/dayanıklılık/ergonomi, 60 g, pil ömrü ve nabız/SpO₂ fiziksel doğrulaması hâlâ açık. Bütün güç yeterlilik bayrakları gerçek uygulamada varsayılan false kalır.

`release/rehber-kamera-cekim-aktarim-oturumu-inceleme.zip` kaynak/test/rapor/ARM nesnesi için ayrı inceleme paketidir. Paketleme betiği ebeveyn hash'lerini denetler; arşiv ayrı dizinde aynı host/codec/ARM raporuyla tekrar üretilir. Harici Python3, g++, ARM araç zinciri `/tmp/rehber-stm32-arm/bin` gerekir; araç zinciri dahil değildir. Sonradan üretilen package-check/release replay raporları ZIP dışındadır.
