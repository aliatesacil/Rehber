# Kamera güç sıralaması

[OV3660 deneysel kart profili](../../../hardware/v10/research/ov3660-profile/README.md) eklendi. Aşağıdaki OV2640 sırası varsayılandır; OV3660 harici DVDD seçeneği ayrı derleme tanımlarıyla IO → analog → çekirdek sırasını kullanır. Donanım ve profil eşleşmesi gerekir; otomatik sensör/gerilim seçimi yapılmaz.

`CameraPower.h`, mevcut üç regülatörlü OV2640 devresi için taşınabilir sürücüdür. `ExpanderCameraIo`, kontrol genişleticinin gerçek bit atamalarını kullanır. `CameraSignals` için [ESP32 saat/kimlik devreye alma uygulaması](TARGET.md) derlendi; [DMA/JPEG yakalama entegrasyonu](CAPTURE.md) da derlendi; fiziksel çalışma henüz doğrulanmadı.

## Kullanım

Önce `ControlExpander` başlatılıp hazır olmalıdır. `CameraPower::begin(now)` kabul edilirse açık kalmış olabilecek kamerayı önce kapatır, sonra yeniden açar. Meşgulken yeniden `begin()` çağrısı `false` döner ve mevcut işlemi değiştirmez. `poll(now)` en geç 20 ms aralıkla, tek yürütme bağlamından çağrılmalıdır. `now` ve `CameraSignals::nowMs()` aynı taşan 32 bit milisaniye saatinden gelmelidir.

| Aşama | İşlem / sonraki adıma asgari bekleme |
|---|---|
| Kapanış başlangıcı | Kullanım iznini kaldır; DMA/yakalamayı durdur, XCLK LOW; RESET LOW, PWDN HIGH; analog kapalı |
| Analog kapalı | 5 ms, ardından çekirdek kapalı |
| Çekirdek kapalı | 250 ms, ardından IO kapalı |
| IO kapalı | 250 ms; durdurma istendiyse Off, açılış istendiyse IO açık |
| IO açık | 5 ms, ardından çekirdek açık |
| Çekirdek açık | 5 ms, ardından analog açık |
| Analog açık | 5 ms, ardından 20 MHz XCLK başlat |
| Saat çalışıyor | 10 ms, ardından PWDN LOW ve RESET HIGH |
| Reset bırakıldı | 3 ms, ardından yalnız sensör tanıma/yapılandırma izni |

Beklemeler ilgili komutun **tamamlandığı** anda başlar; I²C işlem süresi bekleme yerine sayılmaz. Her `poll()` en fazla bir aşama ilerler; gecikmiş çağrı adımları hızla atlamaz. `stop(now)` açılışın her aşamasında yeniden açılma isteğini iptal eder. Kapanış bitene kadar `poll()` sürdürülmelidir. Tekrarlanan STOP kapanış süresini uzatmaz. Nesne oluşturulduğundaki Off durumu fiziksel beslemelerin kapalı olduğunun kanıtı değildir; ilk `stop()` da kapanış dizisini yürütür.

## Hata ve paylaşılan kaynaklar

Her 20 ms kontrol genişletici yazmaçları denetlenir. I²C/geri okuma hatası, başka bir sürücünün expander'ı kapatması, saat/DMA HAL hatası veya 100 ms'yi aşan servis aralığı kullanım iznini kaldırır. Saat/yakalama durdurma denenir ve I²C'den bağımsız fiziksel expander reseti uygulanır. Bu, **GNSS, ses ve modem gibi diğer alanları da etkiler**. Uygulama bütün etkilenen sürücüleri yeniden başlatmalıdır. Hata kilitlidir; otomatik yeniden açılma yoktur.

RESET komutu aynı zamanda TCA9406 SCCB izolasyonunu kontrol eder. SCCB işlemleri, kamera yakalama ve güç sürücüsü aynı sahip tarafından sıralanmalıdır; STOP sırasında başka iş parçacığı sensör işlemi başlatmamalıdır. HAL tüm işlemleri sonlu sürede bitirmeli; `quiesce()` açılış öncesinde de güvenli olmalı, DMA'yı durdurmalı, saat çevrebirimini ayırıp GPIO11'i LOW yapmalı ve DVP pinlerini giriş bırakmalıdır. İşlemci tamamen kilitlenirse yazılım kontrolü çalışmaz; gerçek watchdog ve fiziksel reset davranışı hâlâ doğrulanmalıdır.

## Doğrulamanın sınırı

OmniVision'ın [Hardware Application Notes 1.04, bölüm 3](https://w.electrodragon.com/w/images/1/1b/OV2640_Camera_Module_Hardware_Application_Notes_1.04.pdf) ayrı beslemeler için IO → çekirdek → analog sırasını ve ters kapanışı tarif eder; donanım resetinde son besleme ile resetin bırakılması ve SCCB başlangıcı arasında beklemeler gerekir. [OV2640 veri sayfası](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf) saat elektriksel koşullarının kaynağıdır. 20 MHz bu kart için adaydır; gerçek dalga biçimi ve veri yakalama zamanlaması ölçülmedi.

5/250 ms ray beklemeleri tasarım varsayımıdır. Özellikle aktif deşarjı olmayan çekirdek LDO'sunda 10 kΩ bleeder bulunur; modül iç kapasitesi, kaçaklar ve gerçek düşüş süresi ölçülmeden 250 ms yeterli kabul edilemez. Ray gerilimi veya power-good geri bildirimi yoktur. `interfaceReady()` yalnız zaman sırasının tamamlandığını gösterir; sağlam besleme, sensör kimliği, görüntü yakalama veya OCR başarısı anlamına gelmez. M0031 modülünün EVDD bağlantısı, SCCB yazmaç kurulumu ve optik performansı açık kalır.

122 host senaryosu ve 534 farklı açılış anında STOP taraması geçti. Testler komut sırasını, beklemeleri, yavaş I²C işlemlerini, tüm başlangıç/kapanış işlemlerindeki tekil hataları, ortak expander resetini, yeniden başlatmayı ve sayaç taşmasını kapsar. Bunlar fiziksel kamera testi değildir. [Test kaynağı](../../../tests/media/camera_power_v10_test.cpp) · [Toplu sonuç](../../../hardware/v10/electrical/reports/firmware-tests.json).
