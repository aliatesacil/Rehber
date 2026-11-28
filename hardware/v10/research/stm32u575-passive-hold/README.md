# Enerjisiz konum tutma doğrulaması — 23 Ekim 2026

Yeni hedef: [RehberU575PassiveHold](../../../../firmware/stm32u575/RehberU575PassiveHold). Önceki Servo333 hedefindeki yalnız `LidMotion.h` değişti; kaynakların geri kalanı byte olarak korundu. Tutma mekanizması hâlâ fiziksel olarak doğrulanmadı.

`MotionProfile.passiveHoldVerified` varsayılan false. PWM/Hall/ADC/guard/kavrama şartlarına ek olarak bu alan true olmadan hareket profili kabul edilmez. 500ms Hall kararlılığı, ayrı bir tutma doğrulaması değildir. Doğrulama, gerçek servo/aktarma/kavrama, FPC ve örtüyle; kapalı ve açık açılarda, farklı bilek yönlerinde ve hedef sıcaklık/yük aralığında yapılmalıdır. 6g proje üst yükü düşürülmedi. Mevcut sabit sürtünmeli tutma modelinin tork sorunu çözülmüş sayılmadı.

Boşta reddedilen yeni profil artık önceki hareket iznini temizler. Geçerli profil → başarısız yeniden kalibrasyon → eski profille hareket başlangıcı yolu kapandı. Aktif hareket/temizlik sırasında profil değiştirme reddedilir; yürüyen işin parametreleri değiştirilmez ve STOP korunur. Kalibrasyon çağırıcıları yeni header ile yeniden derlenmeli; eski ikili bellek yapısı yeni profile kopyalanmamalıdır. True bayrağı donanım ölçümü veya güvenlik sertifikası üretmez; çağıran doğrulama sürecinin taahhüdüdür.

2379 ASan/UBSan senaryosu geçti:48READ,824hareket,33uygulama,1426çekim,48gerçek sürücü kaynağı testi. Bunların5'i yeni hareket/yeniden kalibrasyon senaryosudur. GPIO, Hall, ADC, motor, kamera ve HAL etkileri taklit edildi; gerçek pin/kamera kuvvet veya konum tutma testi yapılmadı. Main ve gerçek DMA sürücüsü ARM'da derlendi, hostta yürütülmedi. LSan ptrace ortamı nedeniyle kapalıdır.

ARMflash117452bayt. ELF/HEX/BIN eşitliği, reset/RAM sınırları,51GPIO neti ve tek I2C/ADC sahibi denetlendi. Firmware cihaza yüklenmedi. Varsayılan hareket ve çekim nitelendirilmemiş durumda kapalı kalır.

Bu sürüm gerçek servo bağlantısı, pasif tutma mekanizması, tam örtü/muhafaza bağlantıları, dinamik FPC, bütün PCB, ergonomi veya nabız/SpO₂ donanımını tamamlamaz. Sağlık sensörü çalışması ayrı devam eder. Ağırlık ve pil ömrü fiziksel olarak doğrulanmadı.
