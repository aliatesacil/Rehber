# STM32 USB CDC ve Android’den kalıcı rota yükleme

Hedef **47 × 41 × 9,85 mm**, tek asimetrik kordon/toka dahil **≤60 g**. 10,7 mm karşılaştırma paketi korunur. Bu aşama yeni USB firmware’ini ve ayrı Android test sürümünü ekler. [252 parçalı KiCad projesi](../stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro) değişmedi: **ERC0 / DRC262 / 499 açık**; dört USB algılama parçası hâlâ taslak konumda. Tam yerleşim, yollar ve fiziksel sığma doğrulanmadı.

[ARM firmware](../../../../release/firmware/stm32u575-usb-cdc/rehber-u575-usb-cdc.elf), [kaynak](../../../../firmware/stm32u575/RehberU575UsbCdc/main.cpp), [Android APK](../../../../release/firmware/android-u575-private/rehber-u575-private-usb-debug.apk), [native kontroller](usb-native-check.json), [Android ve ortak aktarım kontrolleri](android-private-check.json).

## Yeni davranış

- J201 pin2 **host USB VBUS**, pin1 GND, pin3/4 USB service DM/DP. **Eski 3,3 V servis fixture’ı uyumsuzdur.** Algılama U201 E11/PA9 üzerinden active-low GPIO’dur; OTG dahili VBUS algılaması kapalıdır. PA11/PA12 özel USB pinleridir; AF10 atanmaz. Fiziksel dock, ESD ve GPIO transferi henüz nitelendirilmedi.
- VBUS 50 ms kararlı olduğunda HSI48/CRS ve USB açılır; bağlantı kesilince kapanır. GPIOA saatini kapatmaz; aynı portta modem UART’ı bulunur. USB için HSI48/CRS kullanılır; işlemcinin mevcut MSI/PLL160MHz/LDO yapılandırması korunur. Gerçek saat veya akım ölçülmedi.
- Kablo bağlandığında uygulama modem/motor işlerini sıralı biçimde durdurur. Kablo bağlıyken READ navigasyon başlatmaz. Rota yüklemek için READ basılı, STOP serbest, motor sağlıklı ve modem doğrulanmış Off durumunda olmalıdır. Kablo çıkarıldıktan sonra düğme bırakılıp yeni 3 saniyelik basışla rota başlatılır.
- `H` kimlik sorgusu → `REHBER-V10-ROUTE/1 MAX=912`; `F` → `READY-V10-FLASH1`. Sonra uint16 little-endian uzunluk ve 30–912 bayt RBR2 alınır. Kayıt iki ayrılmış dahili flash sayfasında commit/geri okuma ile doğrulanır; yalnız başarıdan sonra `OK-V10-FLASH1 XXXXXXXX` CRC yanıtı hazırlanır. Otomatik rota başlatılmaz.
- Foreground bir turda en fazla 64 bayt işler. ISR yalnız sınırlı ring buffer ve bus durumunu yönetir; flash/application çağırmaz. Tek bekleyen kısa yanıt vardır; endpoint beklenirken busy-loop yapılmaz. STOP, READ bırakma, reset, disconnect, overflow ve 10 s timeout aktarımı iptal eder. Artık binary baytlar 300 ms sessizlik sağlanana kadar atılır. Overflow sonrası yeniden bağlantı gerekir.
- Suspend ISR’ı oturumu hemen geçersiz kılar. Foreground, CDC IN işlemini durdurur; LL FIFO temizleme sonucunu denetler, eski completion/disable olayları için W1C yazar ve transfer sayaçlarını sıfırlar. Resume eski rota çerçevesini sürdürmez; yeni kimlik/yükleme gerekir. Bu işlemlerin silikon/FIFO etkileri henüz sınanmadı.

## USB kimliği ve Android sınırı

**VID/PID 1209:0001, yalnız kurum içi özel test içindir; benzersiz ürün kimliği değildir.** [pid.codes kullanım şartı](https://pid.codes/1209/0001/) bu kimliğin satılan, dağıtılan veya üretilen cihazlarda kullanılmasına izin vermez. Ürün sürümü için ayrı VID/PID gerekir. Buradaki kaynak/APK test amacıyla hazırlanmıştır; bu USB kimliğiyle ürün üretim onayı verilmez. READ ve RBR2 handshake doğrulaması kriptografik cihaz kimliği değildir.

Yeni Android paket kimliği `org.rehber.bileklik.u575private`; önceki Android/ESP32 kaynakları ve APK korunur. USB CDC arayüzü, iki bulk endpoint ve uygulama kimlik yanıtı denetlenir. İlk 350 ms’lik boşaltma, firmware’in 300 ms sessizlik kapısıyla uyumludur. Yeni STM32 hedefinde hücresel ayar protokolü henüz yok; bu sürümün hücresel kurulum düğmesi kaldırıldı. Telefon OCR ve önceki BLE özellikleri devralınmıştır; yeni bileklikte BLE/kamera/OCR/audio portu veya eSIM hattının çalıştığı iddia edilmez.

## Kanıt ve kalan işler

Gerçek Cortex-M33/hardfloat ELF/HEX/BIN eşleşmesi, reset ve USB IRQ vector, C++ constructor, ayrılmış flash sınırları kontrol edildi. **91.416 bayt flash imajı; 2.064 initialized data, 9.760 zeroed BSS, ayrıca 4.096 bayt heap/stack reserve**. ARM size çıktısının BSS değeri reserve’i de içerir. Stack-usage raporları yerel derleyici değerleridir; bütün çağrı/IRQ zinciri veya fiziksel stack yüksek su seviyesi ölçülmedi.

**54 USB/uygulama + 25 önceki uygulama + 20 gerçek USB sürücü + 3 gerçek abort adaptörü senaryosu**, ASan/UBSan altında geçti. 17 saat/IRQ/USB sabiti ve iki register alanı ofseti gerçek sabitlenmiş ST SDK ile eşleşti; 40 pin–ağ yeni252 KiCad XML’iyle denetlendi. Motor/transport/flash/journal kaynakları önceki doğrulanmış hedefle bayt olarak aynı kaldı. HAL, interrupt, register, FIFO, motor ve flash etkileri taklit edildi; host STL fixture heap’i MCU heap/stack kanıtı değildir.

Android debug APK derlendi; **23 birim testi** geçti. **15 gerçek Java sender → C++ USB servis/journal etkileşimi** parçalı yanıt, kısmi yazma, 2/100 nokta, STOP, reset ve bozulmayı denetledi. Bunlar telefon/USB kablosu testleri değildir; host peer flash etkilerini taklit eder. Cihaza firmware yüklenmedi; enumeration, attach/suspend/resume, RTC/saat doğruluğu, GNSS, RF, dock/ESD, fiziksel flash kesintisi, kullanıcı yürüyüşü, ağırlık veya pil ömrü sınanmadı.

ST USB middleware `2df324bd60d4b0bb27404fd70b1c089b467f0e09`, resmi U575 örneği `0b618a853e87e6904da3ccb1c9450f0d58ceec65` commit’lerinde sabitlendi; [kaynaklar/hashler/lisanslar](sdk-source-check.json). USB ve uygulama kaynaklarının SLA0044 metni, copyright başlıkları ve örnek repository lisans tablosu korunur. HAL/CMSIS önceki sabit kaynaklardan kullanılır. Yeni USB kaynaklarına genel bir BSD lisansı atfedilmez.

Sonraki iş: bütün252 parçalı zorunlu yerleşim modelini çözmek, native yolları tamamlamak; STM32 kamera/JPEG, Nordic TLS OCR/MP3 audio, hücresel ayar ve güç/uyku entegrasyonunu tamamlamak. Kamera/FPC/anten/montaj, HDI/ısı, Türkiye operatör/eSIM/IMEI ve ölçülmüş ≤60g/pil ömrü açık. **Tam ürün veya üretime hazır PCB değildir; hedef tamamlanmadı.**
