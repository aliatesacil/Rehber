# Android U575 USB rota test sürümü

Paket: `org.rehber.bileklik.u575private`, sürüm `0.5-u575-private-usb-prototype`. [Debug APK](../../release/firmware/android-u575-private/rehber-u575-private-usb-debug.apk), [firmware ve kapsam](../../hardware/v10/research/stm32u575-usb-cdc/README.md).

Yalnız özel kurum içi prototipte **1209:0001** USB CDC arayüzünü kabul eder; RBR2 kimlik ve CRC kayıt yanıtı da gerekir. Bu VID/PID benzersiz ürün kimliği değildir ve üretilen/satılan/dağıtılan cihazlarda kullanılamaz: [pid.codes şartları](https://pid.codes/1209/0001/). Ürün kimliği alınmadı. Önceki `archive/android-esp32-0.4/` kaynakları değişmedi; eski ESP32 APK ayrı tutulur.

USB host destekli Android telefon ve henüz fiziksel olarak doğrulanmamış yeni 5 V VBUS dock gerekir. Rota dosyası seçilip kabloyla kayıt başlatılır. Android USB izni yalnız izin verir; rota otomatik gönderilmez. İzin sonrası READ basılı, STOP serbestken aktarım düğmesine yeniden basılır. Kayıt/CRC yanıtı alınmadan rota kaydedildi kabul edilmez. Kablo çıkarıldıktan sonra READ bırakılıp yeni 3 saniyelik basışla navigasyon başlatılır. STOP durdurur. Bu akış gerçek telefon veya prototipte yürütülmedi.

STM32 hedefinde hücresel ayar aktarımı henüz bulunmadığından hücresel kurulum ekranına giriş kaldırıldı. Telefon OCR/BLE özellikleri önceki kaynaklardan devralındı; yeni bilekliğin BLE, eSIM, kamera/OCR/audio çalışması kanıtlanmış değildir. 23 Java birim testi içinde hücresel binary codec testleri de bulunur; bu testler hat aktivasyonu değildir.

Yerel araçlar kurulmuş ortamda çalışma dizininin `scripts/env.sh` dosyası source edilip bu dizinde `gradle --offline --no-daemon :app:testDebugUnitTest :app:assembleDebug` çalıştırılır. `local.properties` yerel SDK yoludur; paketlere girmez. Son APK debug imzalıdır. Test/derleme kanıtı `hardware/v10/research/stm32u575-usb-cdc/android-private-check.json` içinde bulunur.
