# Hareketli kameradan görüntü gönderimi ve iki uçlu aktarım

**Uygulanan:** [CameraSender.h](../../../../firmware/protocol/CameraSender.h) ile stop-and-wait gönderici, sınırlı tekrar, görüntü tamponu sahipliği sözleşmesi, iptal paketi ve 40 baytlık ACK akış ayrıştırıcısı. Önceki [alıcı](../camera-serial-transfer/README.md) değiştirilmedi. Gerçek kamera yakalaması, UART sürücüleri, görüntü deposu, OCR ve güç anahtarı bu bileşenlere henüz bağlanmadı. KiCad ve mekanik parçalar değişmedi.

## İşleyiş

`Source.acquire(epoch,ticket,total,crc)`, yalnız o isteğe ait değişmez bir görüntüyü sabitler. `read` bir parçayı tam olarak kopyalar; `release` sahipliği bırakır. Başarısız acquire, okuma hatası, iptal, zaman aşımı, güç kaybı ve nesnenin yok edilmesinde sahiplik bırakılır. Source nesnesi Sender'dan uzun yaşamalıdır; Sender kopyalanamaz/taşınamaz. Gerçek kamera frame-buffer sağlayıcısı henüz yazılmadı; bu sözleşme fiziksel görüntü tazeliği kanıtı değildir.

Gönderici BEGIN → DATA → END sırasını izler. Bir paketi ACK gelmeden ilerletmez. İlk okunan DATA paketi önbellekte kalır; tekrarında kameradan yeniden okunmaz. ACK'nin kimlik, sıra, kabul sonrası offset, toplam boyut ve görüntü CRC alanları doğrulanır. Yalnız son kabul edilen ACK'nin birebir tekrarı zararsız tekrar kabul edilir; ilerleme veya zaman kazanımı sağlamaz. Yeni oturum eski görüntüyü otomatik devralmaz; epoch/ticket çiftinin yeniden kullanılmamasını üst uygulama sağlamalıdır.

Her paket en fazla **5 kez** UART kuyruğuna teslim edilir: ilk deneme + 4 tekrar. Tekrar aralığı **200 ms**, ilk teslimden başlayan paket ömrü **1000 ms**; bütün aktarım ömrü **30000 ms**. Düzenli poll gerekir. Geç poll yeni bir paket ömrü başlatmaz ve peş peşe tekrar patlamasına izin vermez. Bunlar proje bütçeleridir; gerçek UART/işlem süreleri ölçülmedi.

`next` fiziksel TX tamamlanması değil, sınırlı UART kuyruğuna teslim noktasıdır. Kuyruk hatası/overrun bildirilmeli, eski TX/RX baytları yeni oturumdan önce temizlenmeli ve ACK ayrıştırıcısı resetlenmelidir. Bütün callback ve protokol çağrıları aynı foreground bağlamında yürütülmelidir; IRQ yalnız sınırlı ring tamponlarını doldurmalıdır.

## İptal ve uzak uç sınırı

`cancel` veya aktif aktarım hatası, yerel görüntü sahipliğini bırakır. Daha önce paket teslim edildiyse tek bir best-effort ABORT hazırlanır. `takeAbort` bunu bir kez alır; otomatik tekrar veya hata ACK'si yoktur. Bekleyen ABORT tüketilmeden yeni aktarım açılamaz. `powerLost` ancak fiziksel bağlantı kuyrukları atıldıktan sonra yerel reset için kullanılmalıdır; eski baytların gerçekten atıldığını bu sınıf kanıtlayamaz.

**Yerel iptal, uzak görüntünün anında silindiği anlamına gelmez.** Son END alıcıda commit edilmiş ama ACK kaybolmuş olabilir. Bütün ACK denemeleri tükenirse gönderici ABORT hazırlar; ulaştığında alıcı commit edilmiş görüntüyü de geçersizleştirir. ABORT da kaybolursa alıcının kendi mutlak ömrü veya host'un iptal/bağlantı-hatası bildirimi gerekir. Bu iki durum ayrı test edildi. Alıcı uygulama tüketimden önce `ready(now)` denetlemeli ve kendi istek/iptal durumunu izlemelidir. Gönderici, başlamış bir dış OCR işlemini geri alamaz.

CRC aktarım bozulmasını denetler; kimlik doğrulama veya tam JPEG kod çözme değildir. Gönderici, ilk okunan bütün parçaların CRC'sini ayrıca hesaplar; kaynak metadata'sı veya daha okunmamış parça değişirse END yollamadan başarısız olur. Önceden önbelleğe alınmış parçanın kaynağı sonradan değişse bile tekrar baytları değişmez.

## Kanıt

`python3 scripts/tests/test_camera_serial_sender.py`

- **1420 yeni sentetik senaryo:** iki uçla 512 KiB aktarım, veri/ACK kaybı, her pakette ACK kaybı, END-ACK ve ABORT kaybı, birebir tekrar, bozuk ACK'nin bütün bitleri, doğru CRC ile yanlış metadata, acquire/read/CRC hataları, kaynak değişimi, iptal/güç kaybı/destructor, sınırlı tekrar, geç poll, mutlak süre ve uint32 taşması, iki byte-stream ayrıştırıcısı, kısmi ACK ve 1000 gürültü akışı.
- Önceki **7076 alıcı senaryosu** yeniden geçti. Python struct/zlib ile daha önce bağımsız üretilmiş **81 tel örneği** yeniden doğrulandı.
- ASan/UBSan açık. LSan ptrace ortamında desteklenmediğinden kapalı. Başarılı görüntüler JPEG işaretleri taşıyan sentetik baytlardır; kamera veya gerçek JPEG dosyası testi değildir.
- Cortex-M33 birleşik nesne: **3249 bayt `.text`**. ARM ölçümünde sabit uç Receiver+Stream **1736 bayt**, gönderici+ACK ayrıştırıcısı **716 bayt**. Bunlar ayrı uçların nesne belleğidir; görüntü depoları, UART ring, callback bağlamları ve yığın dahil değildir. Nesnedeki `.bss` boyut ölçen sembollerdir, gerçek firmware'e eklenmiş bellek değildir. Heap bağımlılığı yoktur.

Bu, Cortex-M33 taşınabilir C++ bileşen derlemesidir. **ESP32-S3 Xtensa derlemesi veya tam STM32 firmware linki değildir.** ARM'daki gönderici boyutları aday ESP32 köprüsünün gerçek boyutu gibi kullanılamaz. Per-function `.su` raporu toplam stack/IRQ bütçesi değildir.

## Sonraki bağlantılar

Host'un REQUEST/capture/READY alışverişi bu tel sürümünde yoktur; `start` karşı cihaza kamera komutu göndermez. Gerçek yakalama ve istek kimliği eşleştirilmelidir. Alıcının BEGIN bekleme bütçesi 1500 ms olduğundan yakalama bekleyişini körlemesine bu aralığa koymak doğru değildir; üst durum makinesi ve zamanları ayrıca sınanmalıdır.

Mevcut STM32 görüntü tamponunun tek sahiplikle yeniden kullanılması, DCMI'nin kapatılması ve PB6/PB7 UART1 ataması ayrı hedefte gerekir. Kalıcı epoch/ticket sağlayıcısı, köprü güç/geri besleme devresi ve fiziksel bağlantı hata bildirimi açık kalır. Batarya, servo ve kamera ana gövdede; 47 × 41 × 9,85 mm, toplam 60 g hedefi korunur. Tam PCB sığması, kablo çevrim dayanımı, sıkışma koruması/kuvvet, pil süresi, ergonomi ve gerçek nabız/SpO₂ ölçümleri doğrulanmadı.
