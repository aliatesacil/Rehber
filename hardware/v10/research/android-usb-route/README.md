# Android’den USB ile rota kaydetme ve telefonsuz başlatma

Bu dosyanın test sayıları rota aktarımının eklendiği sürüme aittir. Güncel APK `0.4-cellular-setup-prototype`; [APN/hizmet ayarlarının aktarımı](../android-cellular-settings/README.md) daha sonra eklenmiştir.

Aktif hedef **47 × 41 × 9,85 mm; kordon ve toka dahil en fazla 60 g**. Bu değişiklik yazılım akışını tamamlar; devrenin kasaya sığdığını, ağırlığı veya fiziksel çalışmayı kanıtlamaz.

[Android APK](../../../../release/rehber-debug.apk) sürümü `0.3-usb-route-prototype` (kod 3, Android 8+). ESP32-S3 v10/PICO1 hedeflerine kabloyla kalıcı rota kaydı eklendi. Önceki nRF donanımının BLE düğmeleri korunur; ESP32 modeli için BLE uygulanmadı. Android USB host desteği, veri kablosu ve bilekliğin USB veri bağlantısına uygun fiziksel düzenek gerekir; mevcut tasarımda hazır tüketici USB soketi/doku doğrulanmış değildir.

## Kullanım

1. Uygulamada önceden yürünerek gözden geçirilmiş rota JSON dosyasını açın. Rota 2–100 nokta, ardışık noktalar arası 25–200 m olmalıdır. Bu aktarım rota oluşturmaz veya yolun güvenli olduğunu doğrulamaz.
2. USB bağlantısını kurup **Rotayı kabloyla kaydet** düğmesine basın. İlk kullanımda Android bağlantı izni ister. İzin verilmesi aktarımı kendiliğinden başlatmaz.
3. Bileklik boşta ve STOP bırakılmışken READ düğmesini basılı tutup **Rotayı kabloyla kaydet** düğmesine yeniden basın. Uygulama cihazı tanır, kalıcı kayıt isteğini gönderir ve kaydın geri okunmasına ait sağlama değerini bekler. READ’i yalnız aktarım için tutun; üç saniyelik bağımsız basış mevcut rotayı başlatabilir. Aktarım başlamadan rota etkinleşirse STOP ile durdurup düğmeleri bırakın ve yeniden deneyin.
4. Başarı açıklamasından sonra READ’i bırakın. Rota kaydı yükleme veya yeniden açılış sonrasında otomatik başlamaz. Hata/iptal durumunda başarılı kayıt varsayılmaz; uygulama otomatik tekrar göndermez.
5. Kabloyu çıkarın. Bileklik boşta iken READ’e en az **3 saniye** basın. **İki kısa sol titreşim** başlangıç isteğinin kabulüdür; yön veya GPS’in hazır olduğu anlamına gelmez. Yönlendirme için geçerli konum ve hareket yönü beklenir. STOP yönlendirmeyi durdurur.

Kısa READ basışı mevcut iki basışlı OCR akışını kullanır. Etkin rota varken OCR başlatılmaz; önce STOP ve ardından yeni READ basışı gerekir. Okuma/çekim/ses/servis sırasında uzun basış sonraya rota başlatma isteği bırakmaz. Rota APN’ye bağlı değildir; hücresel OCR’nin APN, hizmet adresi, token, CA ve saat ayarları ayrı ön koşullardır. Android’den APN/hizmet aktarımı için güncel kurulum bağlantısını kullanın.

## Protokol ve doğrulama

Yalnız `303A:1001` VID/PID ve CDC-ACM kontrol/veri arayüzleri kabul edilir. USB izni kullanıcıdan alınır; aktarım arka iş parçacığında yapılır. Kimlik komutu `H`, tam `REHBER-V10-ROUTE/1 MAX=912` yanıtını bekler. Kalıcı aktarım `F` → `READY-V10-FLASH1` → little-endian uint16 uzunluk + RBR2 gövdesi → `OK-V10-FLASH1 XXXXXXXX` sırasındadır. Son sekiz hane kaydın CRC32 değeridir; Android beklenen değerle eşleşmeden başarı bildirmez. CRC aktarım/kayıt bütünlüğü içindir, kimlik doğrulama veya şifreleme sağlamaz. PC araçlarının `u/U` protokolü korunur.

Uygulama duraklatıldığında veya iptal düğmesine basıldığında USB işi kapatılır. Alıcı yarım çerçeveyi iptal/süre sınırı ile temizler; READ bırakılmalı ve sonraki deneme için en az bir saniye sessizlik sağlanmalıdır. İptal sırasında kayıt tamamlanmış olabilir; alındı yanıtı yoksa uygulama sonucu doğrulanmamış bildirir.

[Doğrulama raporu](reports/validation.json): 14 Android birim testi, 21 Java→gerçek C++ kodlama/yükleme/geri okuma örneği ve 3.433 fiziksel başlatma davranışını taklit eden host senaryosu geçti. C++ testleri ASan/UBSan kullanır. Dört firmware hedefi ve APK derlendi; APK v2 imzası doğrulandı. Gerçek Android telefonu, USB kablosu, GNSS, motor veya görme engelli kullanıcı testi yapılmadı. Yerleşimdeki beş grup çakışması ve eksik 128 R/C çözülmedi.

Yeniden üretim: Android’de `gradle --offline --no-daemon :app:testDebugUnitTest :app:assembleDebug`, proje kökünde `source scripts/env.sh` ve `python3 scripts/android/check_v11_usb_route.py`. APK/hedef derlemeler ayrıca oluşturulur. [Android resmi USB host açıklaması](https://developer.android.com/develop/connectivity/usb/host).
