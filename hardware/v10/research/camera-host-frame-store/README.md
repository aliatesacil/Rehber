# Kamera görüntüsünü host sahipli OCR işine devir — 25 Ekim 2026

`firmware/protocol/HostFrameStore.h` mevcut seri alıcı ve kamera güç denetimi için yeni bir tampon sahibidir. **Batarya, servo ve kapalı kamera ana gövdede kalır; kapalı hedef 47 × 41 × 9,85 mm, kordon/toka dahil en fazla 60 g.** Bu yazılım aşaması yerleşim, kütle veya pil süresi doğrulaması değildir.

## Ne sağlar?

Durum akışı `Free → Reserved → Capture → Published → OcrJob → Free` olur. Alıcı CRC32, beklenen kimlik, toplam uzunluk ve JPEG başlangıç/bitiş işaretlerini doğruladığında görüntü önce `Published` olur. `sealCaptureForOcr` güç denetiminin güncel iznini, kapak pozunu, tampon sahipliğini ve alıcının geçerliliğini denetler. Ardından yalnız sahiplik durumunu `OcrJob` yapar; görüntünün tamamını kopyalamaz. Alıcı iptal edilir ve normal kamera kapatma çağrısı yapılır. Bu aşamadan sonra alıcının `powerLost/cancel/transportFault` işlemleri host işini silmez.

OCR işi tamponu tutarken yeni çekim başlayamaz. Tüketici ham tampon adresini alamaz: `read` en fazla 512 baytı taşıma katmanının ayrı kuyruğuna kopyalar. Hedef aynı görüntü belleğiyle örtüşüyorsa okuma reddedilir. İş bitince `release`, kullanıcı STOP/reset durumunda `cancelAll` çağrılır. Eski işten gelen sonuç ancak **sonucu yayımlamadan hemen önce** `matches(token,now)` başarılıysa kullanılmalıdır. Bu denetim tek foreground bağlamında yapılmalıdır; ağ/IRQ görevi sonucu doğrudan seslendiremez.

## Bağlama sözleşmesi

- `HostFrameStore` dışarıdan verilen RAM'i kullanır; heap veya ikinci 512 KiB görüntü ayırmaz. Mevcut STM32 hedefindeki `.camera_dma` alanını yeniden kullanmak için DCMI ve diğer DMA/yazıcı takma adresleri önce tamamen durdurulmalı, seri hedefe özel tek sahiplik bağlanmalıdır. **Bu bağlantı henüz yapılmadı.** Sınıf dış yazıcıyı fiziksel olarak engelleyemez.
- Nesne ve RAM tüm alıcı/iş ömrünce yaşamalı, alıcı nesnesi tampon sahibinden önce yok edilmelidir. Bütün çağrılar aynı, yeniden girilmeyen foreground bağlamında yapılır. Fonksiyonlara verilen dış tamponların belirtilen uzunlukta geçerli olması çağıranın sorumluluğudur.
- `Receiver.arm` kaynağı geçersiz kılar. `beginHostCapture` bu yüzden önce arm, sonra reserve yapar. UART Stream/ring sıfırlama, eski veriyi boşaltma ve paket/ACK taşıma gerçek backend'in sorumluluğudur; bu yardımcı fonksiyon bunları bağlamaz.
- `Backend.invalidateAcquisition` alıcının `powerLost` işlevine gider. Bu yalnız kaynak sahipliğini iptal eder. Kullanıcı STOP ayrıca `store.cancelAll`, ağ isteği/kuyrukları ve TTS iptali yapmalıdır. Bellekten daha önce kopyalanmış ağ/UART baytları geri alınamaz. Bellek güvenli silinmez; token ve sahiplik geçersiz kılınır.
- Token, epoch/ticket ve 64 bit generation taşır. Aynı nesnede epoch artmalı; aynı epoch içinde ticket artmalıdır. İptal edilmiş rezervasyon da bu kimliği tüketir. Generation taşması yeni işi kapatır. Reboot boyunca tekrarsız monoton epoch üretimi ve kalıcılığı **uygulanmadı**; RAM nesnesini yeniden kurmak tek başına bu garantiyi vermez.
- Kaynak ömrü istekten 30 s, OCR işi ömrü **aynı ilk istekten** 60 s'dir. Mühürleme/okuma/tekrar paketler süreyi uzatmaz. Bunlar proje bütçeleridir. Tick/`matches/read/release` düzenli çağrılmalı; monoton uint32 ms saat, arada tam sayaç periyodu geçmeden kullanılmalıdır. Gerçek fiziksel çekim zamanını veya yeni bir optik kareyi kanıtlamaz.
- `seal` düşük seviye durum devridir; güç/poz kanıtı sağlamaz. Üst akış `sealCaptureForOcr` kullanmalıdır. Güç yeterlilik bayrakları hâlâ varsayılan false'dur; sentetik testte true yapılmaları fiziksel doğrulama değildir.
- Son END ACK'si hostta oluşturulmuş olsa da devrin ardından alıcı iptali/`quietUart` kuyruğu boşaltabilir. Hem ACK alınmış hem düşmüş senaryo denendi. Hostun doğrulanmış işi korunur; bu yardımcı, bridge göndericisinin ACK'yi aldığı veya aktarımı tamamlandı saydığı garantisini vermez. Gerçek uçuş protokolü/kapatma sırası ayrıca bağlanmalıdır.

CRC/JPEG işaretleri tam JPEG çözücü veya kötü niyetli eş kimlik doğrulaması değildir. Görüntü yakalama, bulut OCR/TLS, eSIM gönderimi, TTS, kalıcı oturum kimliği, gerçek GPIO/ADC/UART/DMA ve tam firmware hedefi bu aşamada bağlı değildir. Kamera gücü kapatma yazılım çağrısı gerçek akım veya bağımsız donanım kesmesi kanıtı değildir.

## Doğrulama

`python3 scripts/tests/test_host_frame_store.py`:

- 83 yeni sentetik senaryo; 4/511/512/513/4097/524288 bayt, 1/37/512 bayt tüketici okumaları, gerçek Receiver+BridgePowerGuard ile 512 KiB tam aktarım ve bayt karşılaştırması.
- Normal kapatma/sonraki güç hatası, kaynak hatasının devir öncesi iptali, STOP ve eski sonuç, tekrar END/arm/BEGIN, kimlik/generation/süre taşması, 30/60 s sınırları, kısmi/yanlış CRC/işaretler, yanlış poz/güç ve örtüşen/geçersiz sınırlar.
- Eski güç denetimi 93, alıcı 7076, gönderici 1420 senaryosu tekrar geçti. Bunlar yeni senaryo sayısına eklenmez. ASan/UBSan açık; ptrace ortamında LSan desteklenmediği için kapalı.
- Cortex-M33 bileşen nesnesi: **2884 bayt text**, tampon sahibi **72 bayt** metadata. Nesne alıcı ve güç denetiminin çağrılan kısımlarını da içerir; tam firmware boyutu değildir. 512 KiB RAM, alıcı/guard/taşıma kuyrukları ve çağrı zinciri stack'i bu 72 bayta dahil değildir. Heap bağımlılığı yok; `.su` yalnız fonksiyon başı stack raporudur.

Üretimlik MCU hedefi, ana 358 parçalı KiCad, mekanik ve dondurulmuş önceki incelemeler değişmedi. Tam sığma, hareketli bağlantı, 60 g, gerçek pil ömrü, kuvvet/dayanıklılık/ergonomi ve nabız/SpO₂ fiziksel doğrulaması hâlâ açık. Kullanıcının numune üretememesi nedeniyle yeniden numune erişimi sorulmadı; tedarikçiyle iletişim kurulmadı.

## Paket

`release/rehber-kamera-host-goruntu-sahipligi-inceleme.zip` bu bileşenin kaynak, test, ARM nesne ve raporlarını içerir. `scripts/release/package_host_frame_store.py`, önceki sabitlenmiş dosya hash'lerini denetler ve arşivi ayrı dizinde çıkarıp host/ARM testlerini tekrar üretir. Python3, g++, harici ARM araç zinciri `/tmp/rehber-stm32-arm/bin` gereklidir; araç zinciri arşive alınmaz. `package-check.json` ve release yanındaki paket denetimi sonradan oluşan dış kanıtlardır; ZIP içinde kendi hash'lerini içermezler.
