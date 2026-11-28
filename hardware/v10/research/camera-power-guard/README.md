# Kamera köprüsü için açılış ve hata sonrası kapalı kalma katmanı

**Yeni yazılım bileşeni:** [BridgePowerGuard.h](../../../../firmware/protocol/BridgePowerGuard.h). Önceki 21 parçalı pencere/MR devresinin denetim davranışını tanımlar. Gerçek GPIO, ADC, UART, OCR veya mevcut STM32 hedefe bağlanmadı; fiziksel güç kesme devresi tamamlanmış değildir. Servo hareketi etkinleştirilmedi.

## Sıra ve izinler

Başlangıçta bütün yeterlilik işaretleri false. Pin/analog, kaynak akım profili, saat-zamanlama ve hata/termal yeterlilikleri çağıranın ayrı beyanlarıdır; true yapmak fiziksel doğruluk kanıtı değildir.

`begin` ve her kapatma, şu sırayla dört işlemi ister: **MR LOW → UART TX/RX iptal/temizle ve TX LOW → güç OFF → aktif görüntü alımını geçersizleştir**. Bir adım başarısız olsa da kalan adımlar denenir; uzak ACK beklenmez. Callback'lerin kısa, sınırlı süreli ve reentrant olmayan foreground işlemler olması gerekir. Gerçek backend henüz yoktur.

Yeni açılış için kaynak-kapalı durumunun taze ölçümlerle 20 ms boyunca gözlenmesi, en az üç ayrı örnek, pinlerin LOW geri okunması, UART'ın sessizliği, READY LOW ve hata hattının HIGH olması gerekir. ADC'de ≤50 mV koşulu, ayrıca doğrulanmış ≤10 mV hata bütçesi gerektirir; sıfır volt kanıtı değildir. `clearFault` açık bir yeniden kurma adımıdır; kendiliğinden tekrar açılmaz.

Açılışta MR LOW tutulur, güç ON istenir. Ray/pinler doğrulanır; köprü 3210–3400 mV aralığında en az 5 ms ve üç ayrı örnekle gözlenince MR HIGH istenir. READY, bu komuttan önceki ölçümlerle veya 7 ms'den erken kabul edilmez. MR/ON yazma ACK'si gerçek pad geri okumasının yerine geçmez. READY sonrasında görüntü alımı için ayrıca uygun kapak pozu ve host tamponunun münhasır sahipliği gerekir.

Proje bütçeleri: örnek yaşı ve foreground aralığı en fazla 5 ms, ray açılışı en fazla 100 ms, READY bekleyişi 40 ms, toplam kamera açık kalma 10 s. Host rayı 3200–3400 mV; köprü çalışırken 3210–3400 mV. Açılışta 3500 mV üstü doğrudan kapatma isteği oluşturur. Bunlar üretici veya insan güvenliği sınırları değil, ileride fiziksel ölçümlerle değerlendirilecek proje seçimleridir.

## Hatalar ve görüntü ömrü

Geçersiz/eski/gelecek zamanlı ölçüm, çelişkili aynı-ID örneği, sıralama sorunu, pin/READY/FLT/gerilim hatası, zaman aşımı veya yeterlilik iptali kapatma isteği ve yazılımda kapalı kilit oluşturur. Başarısız kapatma callback'i varken yeni açılış verilmez; `retryShutdown` yalnız açık çağrıyla yeniden OFF ister. ADC/GPIO örnekleri aynı anda alınmış gerçek ölçümler olmalı; ODR kaydı okumak yeterli değildir. 1–5 ms gecikmeli ama tutarlı örnekler desteklenir; komuttan önce alınan örnek yeni aşamada süre veya pin başarısızlığı olarak kullanılamaz.

Gerçek `CameraTransfer::Receiver` ile ortak testte, hata sonrası aktif alıcı ve yayımlanmış kaynak görüntüsü geçersizleştirildi. **Başarılı görüntünün OCR'a kalıcı devri henüz uygulanmadı.** `finish` de aktif güç oturumunun görüntüsünü geçersizleştirir. Kamera kapalıyken OCR devam edecekse, görüntü önce ayrı, değişmez, host sahipli bir iş/tampon lease'ine devredilmeli; backend yalnız kaynak oturumunu geçersizleştirmelidir. Bu sahiplik katmanı ve OCR bağlaması bu pakette yoktur. Tampon müsait değilse `canAcquire` izin vermez.

Bu bir **yazılım kilidi**dir. İşlemci çalışmazsa, saat durursa veya GPIO/anahtar arızalıysa gücü bağımsız kesemez. Testler, işlemciye yeniden sıra gelene kadar gücün açık kaldığını ve donmuş saatin süreyi ilerletmediğini özellikle gösterir. Ayrı watchdog/donanım kesici ve en kötü durum enerji/sıcaklık sınırı hâlâ gereklidir. READY, bütün güç hatalarını veya sıfır gerilimi kanıtlamaz; ADC profili ve donanım izleyicisi birlikte doğrulanmalıdır. Örnekler arasındaki görülmeyen darbeler yakalanmış kabul edilmez.

## Kanıt ve sınır

`python3 scripts/tests/test_bridge_power_guard.py`

**93 sentetik senaryo**, ASan/UBSan: normal açılış, her yeterliliğin eksikliği/iptali, yedi kapatma hata kombinasyonu, bütün aşamalarda iptal/güç kaybı, gerçek alıcıyla görüntü iptali, kapak/tampon izni, READY erken/yok/stuck durumu, pad geri okuma, gerilim sınırları, örnek kimliği/yaşı/sırası, yinelenen örnek, 1–5 ms gecikme, saat/ID taşması, toplam açık süre, sıcak başlangıç ve işlemci/saat durması sınırları. Bunlar cihaz veya geçerli JPEG/optik testleri değildir. LSan ptrace ortamında desteklenmediğinden kapalıdır.

Cortex-M33 nesne derlemesi **1302 bayt `.text`**, Guard nesnesi **64 bayt**; backend, ADC/UART/ring ve görüntü tamponları bu sayıya dahil değildir. Heap bağımlılığı yok. Nesnedeki `.bss` boyut ölçen semboldür, gerçek firmware'e eklenmiş RAM değildir. `.su` per-function stack raporu toplam çağrı/IRQ bütçesi sayılmaz. Tam firmware linki ve gerçek sürücü ölçümü yapılmadı; yeterlilik profili sevk edilmedi.

Ana kart, 47 × 41 × 9,85 mm gövde ve 60 g hedefi değişmedi. Tam yerleşim, kalıcı donanım kesme, servo sıkışma/kuvvet/tutunma, kablo çevrim dayanımı, ergonomi, kütle, pil süresi ve nabız/SpO₂ ölçümleri açık kalır.
