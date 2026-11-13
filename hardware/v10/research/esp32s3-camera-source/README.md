# Hareketli kamera için gerçek ESP32-S3 yakalama kaynağı — 27 Ekim 2026

Yeni `firmware/esp32/RehberCameraBridge` hedefi, OV3660 için Espressif kamera SDK'sını gerçek Xtensa yazılımında çağırır. Bu, hareketli kapaktaki aktif kamera mimarisinin **görüntü kaynağı bileşenidir**. Native hedefte UART veya BridgeCaptureSession henüz bağlı değildir; STM32 hedefi ve KiCad/mekanik değişmedi. Gerçek optik kare alınmadı.

Batarya, servo ve kapalı kamera ana gövdede kalır. 47 × 41 × 9,85 mm, tek 24 mm asimetrik kordon/toka dahil ≤60 g hedefi korunur. Yeni hareketli ESP32 kartının devresi/ayak izi/yerleşimi, dinamik kablosu, güçleri ve toplam kütlesi henüz çözülmedi; küçük SiP seçimi tek başına sığma kanıtı değildir.

## Kaynak ve sahiplik

`EspCameraBackend` gerçek esp_camera_init, sensor_get, fb_get, fb_return ve deinit çağrılarını yapar. Kamera SDK'sı ayrı, core0'a atanmış 8192 bayt task içinde çalışır. Ön plan capture çağrısı kamera init/fb_get bitmesini beklemez. İptal atomik bayraktır; bloklayan SDK çağrısını önceden kesmez. Görev zorla silinmez, kamera sürücüsü eşzamanlı deinit edilmez. SDK takılırsa temizleme garanti edilmez; hostun fiziksel güç kesme yolu ayrıca gerekir.

Aday profil: OV3660 PID0x3660, JPEG UXGA1600×1200, kalite12, 20MHz SDK XCLK, fb_count1, PSRAM framebuffer, WHEN_EMPTY. İlk iki SDK frame'i iade edilir; üçüncüsü boyut/format/SOI/EOI/4–524288bayt ve bütün görüntü CRC'sinden sonra yayımlanır. Üç frame sayısı fiziksel tazelik, pozlama kararlılığı, doğru odak veya tam JPEG çözülebilirliği kanıtı değildir. Bu yüzden ayrı freshFrames yeterliliği zorunludur.

Uygulama ikinci tam JPEG kopyası ayırmaz. Sender acquire kimlikle eşleşen sabit SDK tamponunu ödünç alır, read en fazla512bayt kopyalar. SDK'nın DMA/dahili çalışma alanları bundan ayrı maliyetlerdir. Hatalı/dönüşsüz frame, kısmi init, iptal ve süre aşımı için tek cleanup sahibi worker'dır. Tamponun buf alanı NULL olsa bile başarılı get ile edinilen SDK frame'i iade edilir. Worker, ödünç verme bırakılmadan frame'i iade edemez. Başarılı deinit doğrulanmazsa Poisoned, diğer normal yakalama hatalarında Failed olur; bu hedefte hata sonrası yeniden açma/recovery API'si yoktur. MCU reset gerekir.

Kaynak 4s capture süresini ilk isteğe göre denetler; zaman aşımı SDK çağrısını blok içinden kesmez. Aktarımın ayrı 8s session/30s Sender sınırları mevcut protokol bileşenlerindedir. Bu native .ino yalnız kaynak API'lerini sunar; bu session sınırlarının native çalıştığı iddia edilmez.

## Varsayılan durum ve API

Pinler -1, bütün yeterlilikler false. Setup yalnız worker task'ını oluşturur; kamera/rail/UART/radyo açmaz. Native C API'leri Configure, Request, Poll, Cancel, Acquire, Read, Release ELF içinde korunur. Bunlar yalnız setup/loop task'ından ve ISR dışında çağrılabilir. Loop kendiliğinden request üretmez; READ veya otomatik ürün akışı bağlı değildir.

Configure için doğru pin eşlemesi, rail/reset, frame tazeliği ve PSRAM/schedule yeterlilikleri gerekir. true alanları gerçek ölçüm değildir; ölçülmüş profil sağlanmadı. Çalışma zamanı PSRAM tam2MiB olmalıdır; N8R2 hedefi içindir. Pin filtresi proje için muhafazakâr GPIO4–18/21 alt kümesini kabul eder; tekrarlanan pinler reddedilir, reset/pwdn isteğe bağlı-1 olabilir. Bu bitmiş hareketli kartın pin ataması değildir. Sensörün gerçek DVDD/AVDD/DOVDD ve reset/power sırası bu backend'de yönetilmez; dış devre/izin sağlayıcısı gerekir.

## Kanıt

- 62 taklit kamera/iki thread senaryosu: boş yeterlilikler, pin çakışması/yasakları, PSRAM, bütün512KiB'ye kadar parça okuma, yanlış kimlik/ikinci lease/alias, 32bit zaman sarımı, init/PID/get/format/boyut/marker hataları, iptal ve ödünç tampon varken cleanup bekleme. ASan/UBSan açık; LSan/TSan kanıtı yoktur.
- 12 ek gerçek protokol sınıfı senaryosu: kaynak+BridgeCaptureSession+Sender+Receiver, 4/513/524288bayt sentetik veri, kayıp DATA/END ACK tekrarları, yinelenen REQUEST'te yeniden çekmeme, GO öncesi/sonrası iptal ve taşıma hatası. Kamera, tel ve karşı uç etkileri modeldir; fiziksel seri aktarım veya optik JPEG değildir.
- Yerel Arduino-ESP32 **3.3.11**, ESP-IDFv5.5.5 kitaplıkları ve Xtensa2601 ile tam ESP32-S3 ELF/BIN derlendi. QIO flash/QUAD PSRAM,8MiB flash; uygulama BIN **344336bayt**, global DRAM data+bss **33024bayt**. SDK'nın dinamik DMA/PSRAM, task stack, kalan heap ve güç bütçesi ölçülmedi. Genel GNU size çıktısındaki dummy bölümler toplamını fiziksel RAM kullanımı saymayın.
- ELF makinesi Xtensa94 ve ESP image chipID9; image checksum/validation hash, partition MD5, merged app eşliği ve bağlı SDK çağrıları denetlendi. Wi-Fi/Bluetooth init sembolleri bağlı değildir; fiziksel RF/akım ölçümü değildir.

`build_esp32s3_camera_source.py`, `test_esp32s3_camera_source.py`, `check_esp32s3_camera_source.py` repo kökünden çalışır. Arduino CLI varsayılan .tools/arduino-cli, SDK varsayılan ~/.arduino15; REHBER_ARDUINO_CLI ve REHBER_ARDUINO_DATA ile değiştirilebilir. Paket SDK/toolchain içermez. Sürüm ve belirli dış SDK/header/library/compiler hash'leri raporda kontrol edilir; bütün dış bağımlılık ağının arşivlendiği iddia edilmez. Dondurma öncesi ayrı klasörden, ardından gerçek ZIP'ten native derleme/test/denetim tekrarı yapılır. Debug ELF ve uygulama ELF hash alanı yol/derleme farkından etkilenebileceğinden byte eşitliği ayrıca sonuçta raporlanır; fiziksel kanıt değildir.

Birincil kaynaklar: [Espressif kamera API](https://github.com/espressif/esp32-camera/blob/master/driver/include/esp_camera.h), [ESP32-S3-PICO-1 v1.2](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf); derleme raporundaki yerel3.3.11 API ve önceden derlenmiş kitaplık kullanıldı. Yeni termal/RF/rail yeterlilikleri veya yeni PCB bağlantısı varsayılmadı. Önceki firmware/PCB/CAD kaynakları dondurulmuş olarak korunur. Kamera kapağıyla hareket, sıkışma kuvveti, pasif tutma, çevrim/ter/düşme, ergonomi, tam sığma/60g/pil süresi ve gerçek nabız/SpO₂ doğrulaması açık; hedef tamamlanmadı.
