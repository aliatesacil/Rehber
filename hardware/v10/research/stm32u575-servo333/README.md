# 333Hz servo zamanlaması

Yeni STM32U575 hedefi: [RehberU575Servo333](../../../../firmware/stm32u575/RehberU575Servo333/). Önceki sabitlenmişREADkontrolü korundu; yalnız `LidMotion.h`, `lid_hardware.cpp` değişti, ortak `LidPwmBounds.h` eklendi. Üretici teknik görselindeki333Hz daha önce10.000µs altı periyot engeline takılıyordu.3003µs yaklaşık333Hz üretmek için kabul edilir; gerçek dalga biçimi ölçülmedi.

Ortak kontrol3000..50.000µs periyot,500..2500µs farklı uçlar, en az500µs LOW ve doğrulanmışprofil ister. TIM3 sağlığı da bu kontrolü uygular; bozulmuşprofilin eşleşenARR ileRUN izni alması engellenir.1520µs katalog merkezi ve1500..2100µs yön açıklaması,0/9mm uç kalibrasyonu değildir. VarsayılanPWM/hareket/çekim profilleri kapalı; guard/kavrama/Hall/ADC nitelendirmeleri zorunludur.

ARMflash117.404bayt; ELF/HEX/BIN, vektörler, RAMsınırları,51GPIO/net, tekI2C/ADC ve bağlıREAD/pose kapıları denetlendi. ASan/UBSan altında **2374senaryo** geçti:48READ,819hareket,33uygulama,1426çekim,48gerçeklid_hardware.cpp sürücü. GPIO/TIM3/HAL/Hall/ADC/kameraDMA etkileri taklit edildi; main.cpp ve gerçek kameraDMA sürücüsü ARM'da derlendi, hostta yürütülmedi. Fiziksel test/flash/PWM ölçümü yapılmadı.

KısaREAD nişan/çekim, uzun nişan açı seçimi, STOP/kablo kesmesi, otomatik kapanmama ve ödünç görüntü bileti korunur. Android/NordicOCR/ses tüketicisi hâlâ bağlanmadı. Bu paket tamamlanmış cihaz yazılımı değildir.
