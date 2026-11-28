# ESP32-S3 JPEG yakalama entegrasyonu

`CameraCapture.h` ve `CameraSccb.cpp`, yeni kartın pinleriyle ESP32 hedefinde derlendi. USB servisindeki `p` komutu üç rayın açılışını bekler; kamera sürücüsünü başlatır, ilk iki kareyi bırakır, üçüncü 1600 × 1200 JPEG'i PSRAM'e kopyalar, framebuffer/DMA kaynaklarını bırakır ve kamera beslemelerini kapatır. JPEG yalnız RAM'dedir; otomatik yükleme veya kalıcı kayıt yapılmaz. Bir sonraki kamera isteği veya `s` kalan görüntüyü siler. `jpeg()`/`bytes()` sonraki OCR taşıma katmanına yönelik arayüzdür; internet entegrasyonu henüz yoktur.

## Kaynak sahipliği

- Arduino loop görevi expander'ı, kamera raylarını ve GPIO11 LEDC saatini yönetir. LEDC 1 bit/duty=1 seçiminin %50 davranışı kurulu Arduino 3.3.2 kaynak kodundan kontrol edildi; bu sürümün tam-açık düzeltmesi 1 bit çözünürlüğü dışlar. Fiziksel saat ölçülmedi.
- Çekirdek 0'daki tek kamera görevi `esp_camera_init`, framebuffer alma/iade ve `esp_camera_deinit` çağrılarını yapar. DMA'nın başka görevden eşzamanlı kapatılması yoktur. Ana döngü güç kontrolünü sürdürür.
- S3 kamera yapılandırmasında `pin_xclk=-1` tutulur. Böylece LCD_CAM, LEDC'nin GPIO11 yönlendirmesini değiştirmez. PWDN/RESET de `-1`'dir; bunları expander yönetir.
- Kamera, Wire'ın oluşturduğu I²C bus 0 üzerinde kendine ait 0x30 cihaz tanıtıcısı kullanır. SCCB katmanı ortak bus'ı kurmaz veya silmez. Kamera ve expander işlemlerini ESP-IDF bus sürücüsü sıralar; Wire'a yalnız loop görevi erişir.

Kamera SDK'sının standart SCCB uygulaması yerine uygulamadaki aynı C ABI girişleri bağlanır. `SCCB_Init` reddedilir; yalnız mevcut port 0 kabul edilir. Sadece 0x30 yoklanır. Transferler 5 ms zaman aşımı kullanır; okumanın adres ve veri fazları ayrı olduğundan toplam süre tek transferden uzundur. Hata kilitlenir; sensör sürücüsü hata kodunu göz ardı etse bile görüntü başarı olarak teslim edilmez. OV2640'a ait olmayan 16 bit yazmaç işlemleri reddedilir.

Derleme betiği linker map içinde uygulamadaki `CameraSccb.cpp.o` ve `esp_camera_init` varlığını, SDK'nın `sccb-ng.c.obj`/`sccb.c.obj` nesnelerinin yokluğunu denetler. Bu kontrol SDK değişiminde yeniden yapılmalıdır. Kaynak davranışı [Espressif esp32-camera v2.1.4](https://github.com/espressif/esp32-camera/tree/v2.1.4) ile karşılaştırıldı; kurulu önceden derlenmiş bileşenin tam kaynak revizyonu bu karşılaştırmadan çıkarılmamalıdır. Kullanılan araç zinciri derleme kaydındadır.

## İptal ve hata

`s`, çalışan kamera görevine iptal bildirir. SCCB yeni işlemleri durdurur; görev elindeki framebuffer'ı iade edip DMA'yı kapatınca normal ray kapanışı uygulanır. SDK'nın framebuffer beklemesi hemen kesilemez; referans kaynakta 4 saniyelik bekleme vardır. Tüm istek için ana döngüde 8 saniye sınırı uygulanır. Bu sınır aşılırsa veya güç denetimi hata verirse saat durdurulur ve expander fiziksel resetiyle beslemeler kesilir; çalışan görev yine kendi kaynaklarını temizlemelidir. Diğer expander kontrollü alanlar da etkilenir.

Görev hâlâ çalışırken yeni istek/restart kabul edilmez. Görev içindeki temizleme başarısız olursa yeni yakalamalar kilitlenir; bu durumda yalnız expander `r` komutu yetmez, MCU yeniden başlatma ve hata araştırması gerekir. Bu tasarım takılmış DMA/SDK görevinden canlı kurtarmayı kanıtlamaz; gerçek watchdog ve cihaz testleri açık kalır.

## Görüntü ve bellek

Tek framebuffer ve en fazla 512 KiB JPEG kopyası kullanılır. Boyut, format, 1600 × 1200 çözünürlük ve SOI/EOI işaretleri kontrol edilir; bu kontrol JPEG'in tamamen çözülebildiğini kanıtlamaz. 2 MB PSRAM içinde SDK framebuffer'ı, DMA, JPEG kopyası ve sonradan eklenecek ağ/TLS tamponlarının birlikte sığması fiziksel yük altında doğrulanmalıdır. İlk iki kareyi bırakmak pozlamanın oturduğunun garantisi değildir. M0031 lensinin yazı okuma odağı ayrıca sınanmalıdır.

20 deterministik görev/SCCB senaryosu; normal yakalama, iptal, meşgulken yeniden istek, eski görüntünün silinmesi, kısa/yanlış kare, bellek hatası, I²C hatası ve temizleme hatasını kapsar. 16 önceki GPIO/Wire/LEDC senaryosu da geçer. Bunlar gerçek paralel donanım testi değildir. ESP32 derleme/link kontrolü geçti; **fiziksel fotoğraf alınmış veya OCR yapılmış değildir**.

[Test kaynağı](../../../tests/media/camera_capture_v10_test.cpp) · [Derleme ve test kaydı](../../../hardware/v10/electrical/reports/target-build.json) · [Hedef kullanım notu](TARGET.md).
