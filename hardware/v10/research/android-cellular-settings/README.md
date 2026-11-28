# Android’den bilekliğin hücresel okuma ayarlarını kaydetme

Güncel APK `0.4-cellular-setup-prototype` (sürüm kodu 4, Android 8+), telefonsuz okuma için gerekli APN, HTTPS hizmet alan adı, erişim anahtarı ve CA sertifikasını USB üzerinden kaydeder. Ayarlar yeniden açılışta doğrulanarak yüklenir. Normal okuma sırasında telefon gerekmez; aktif hücresel hat, erişilebilir OCR hizmeti ve bilekliğin geçerli saat elde etmesi gerekir. Gerçek cihazda bu akış henüz denenmedi.

**47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefleri korunur.** Bu yazılım değişikliği PCB’nin sığmasını veya pil ömrünü kanıtlamaz. Güncel 237 parçalı KiCad adayında yerleşim modeli 62 çakışma içerir; üretime hazır değildir.

## Kurulum

1. [APK’yi](../../../../release/rehber-debug.apk) Android telefona kurun. Ana ekranda **Telefonsuz yazı okumayı kur** düğmesini açın.
2. Operatörden alınan APN adını girin. APN kullanıcı adı/parola doğrulaması bu sürümde desteklenmez. Hizmet sağlayıcısının verdiği alan adını, erişim anahtarını ve CA dosyasını kullanın. Alan adına `https://`, port veya yol eklemeyin; firmware HTTPS 443 üzerindeki mevcut OCR uç noktasını kullanır.
3. **CA sertifikası dosyası seç** ile tek X.509 CA sertifikası seçin. Uygulama dosyayı arka planda okur; telefon saatine göre geçerlilik tarihini, CA işaretini ve varsa imza kullanımını kontrol eder. Dosya en fazla 8 KiB, dönüştürülmüş PEM en fazla 4096 bayttır. Bu kontrol, sertifikanın hizmet sağlayıcısına ait olduğunun veya modemle çalışacağının kanıtı değildir. Sertifika telefonun sistem güven deposuna yüklenmez.
4. Telefonun USB host bağlantısını bilekliğin USB veri bağlantısına bağlayın. Tasarımda kullanıma hazır bir tüketici USB soketi/doku henüz doğrulanmadı; uygun prototip bağlantısı gerekir. İlk basışta USB izni istenirse onaylayıp yeniden aktarım düğmesine basın; izin verilmesi veriyi kendiliğinden göndermez.
5. Bileklikte STOP ile mevcut işlemi durdurun; STOP’u bırakıp READ’i aktarım boyunca tutarak **Ayarları bilekliğe kaydet** düğmesine basın. Başarı açıklamasından sonra READ’i bırakın. READ’i aktarım başlamadan uzun süre tutmak kayıtlı rotayı başlatabilir; bu durumda STOP ile durdurup tekrar deneyin.
6. READ’in bırakılması, STOP, zaman aşımı veya telefonun kurulum ekranından ayrılması aktarımı iptal eder. Yeniden denemeden önce READ’i bırakıp en az bir saniye bekleyin. Kayıt tamamlanıp yanıt kaybolmuş olabilir; onay alınmadıysa uygulama sonucu doğrulanmamış bildirir. Başarı mesajı yalnız kalıcı kaydın geri okunmasını doğrular; internet veya OCR testi yapmaz.

**Bileklikteki hizmet ayarlarını sil** düğmesi doğrulanmış boş bir ayar kaydı yazar; kayıtlı rota korunur. Silinmiş, bozuk veya okunamayan ayarların yerine derleme içindeki varsayılan bilgiler kullanılmaz. Derleme varsayılanları yalnız hiç ayar kaydı bulunmadığında kullanılabilir; halka açık paketlerde bunlar boştur.

## Veri biçimi ve kalıcı kayıt

USB kimlik komutu `K` → `REHBER-V10-CONFIG/1 MAX=4366`. Boşta, READ basılı ve STOP serbest olduğunda `P` → `READY-V10-CONFIG1`. Ardından iki bayt little-endian uzunluk ve RCF1 kaydı gönderilir. Cihaz yalnız doğrulama, NVS commit ve birebir geri okuma sonrası `OK-V10-CONFIG1 XXXXXXXX` döndürür; son sekiz hane kaydın CRC32 değeridir. Android bu değer eşleşmeden başarı göstermez. Aktarımın cihaz tarafındaki sınırı 15 saniyedir. İptal/başarı sonrası kalan baytlar atılır; komut olarak işlenmez.

| Alan | Bayt / sınır |
|---|---|
| Magic | 4 bayt ASCII `RCF1` |
| APN ve alan adı uzunlukları | Birer uint8; APN 1–63, alan adı 3–63 |
| Token, PEM uzunlukları ve flags | Üç uint16 little-endian; token 32–128, PEM 128–4096 |
| İçerik | APN + alan adı + token + PEM, ASCII, NUL içermez |
| CRC | Son 4 bayt, önceki tüm baytların CRC32 değeri, little-endian |
| Silme | flags=1, tüm uzunluklar=0; toplam 16 bayt |

Normal kayıtta flags=0; toplam sınır 4366 bayttır. Bilinmeyen flags reddedilir. CRC aktarım/kayıt hatalarını bulur; şifreleme veya kimlik doğrulama sağlamaz. Modemde CA dosya adı sabittir (`UFS:rhbca.pem`); dosya okuma öncesinde mevcut CA aktarım/geri okuma adımıyla hazırlanır.

Mevcut 64 KiB `routes` NVS bölümü içinde ayrı `cellular` namespace ve `rcf1` anahtarı kullanılır. Bölüm adresi/boyutu ve rota anahtarı değiştirilmedi. Hata halinde otomatik bölüm silme yoktur. Geçersiz gelen veri önceki canlı ayarı korur; doğrulanmış bir kaydın yazma/geri okuma işlemi başarısız olursa canlı ayarlar devre dışı kalır. Sonraki açılışta flash’tan okunan kayıt yeniden doğrulanır. Güç kesintisinde eski veya yeni kaydın kalacağına dair fiziksel garanti verilmedi.

## Erişim anahtarı ve mevcut sınırlar

Android bu ekranın ayarlarını dosya, tercih veya kaydedilmiş view state içine yazmaz; otomatik doldurma ve ekran görüntüsü kapalıdır. Aktarımın bayt tamponları tamamlanırken/iptalde temizlenir. Java metin nesnelerinin bellekten adli olarak silindiği iddia edilmez. USB protokolünde ayarları veya anahtarı geri okuma komutu yoktur; günlüklerde içerik yer almaz.

**Prototipin NVS bölümü şifrelenmemiştir.** Flash’a fiziksel erişim erişim anahtarını açığa çıkarabilir. Ayar silme flash’ın eski sayfalarını adli olarak temizlemez; kayıp cihazın anahtarı hizmet tarafında iptal edilmelidir. Üretim için anahtar saklama, secure boot/flash encryption ve güncelleme düzeni ayrıca tasarlanmalıdır; bu çalışma eFuse programlamaz.

Bu ekran eSIM profili indirme/etkinleştirme, operatör aboneliği veya Türkiye IMEI uygunluğu sağlamaz. Operatör ve modül tedarikçisiyle doğrulama hâlâ gereklidir. Hizmet adresi/token/CA için varsayılan canlı hesap oluşturulmadı; [servis kodu](../../../../services/ocr/app.py) mevcut prototip HTTPS/OCR uç noktasını içerir.

## Doğrulama

[Rapor](reports/validation.json): 888 C++ depolama/aktarım senaryosu (ASan/UBSan, taklit NVS), 13 Java→C++ kayıt örneği, 8 yeni ayar testiyle toplam 22 Android JVM testi ve dört kaynakla eşleşen ESP32-S3 derlemesi. Android lint hata vermez; uyarılar raporda korunur. Bunlar gerçek telefon, USB kablosu, flash güç kesintisi, operatör, kamera veya görme engelli kullanıcı denemesi değildir.

Yeniden üretim: `source scripts/env.sh`; Android için `gradle --offline -p android testDebugUnitTest assembleDebug lintDebug`; firmware için `bash scripts/hardware/build_v10_firmware.sh`, `python3 scripts/firmware/build_v11_pico1_firmware.py`, aynı komutun `--audio-wlp` seçeneği ve `python3 scripts/firmware/build_v11_camera3660_firmware.py`. Yeni APK’yi `release/rehber-debug.apk` konumuna kopyaladıktan sonra `python3 scripts/android/check_v11_cellular_settings.py`. SDK ve ses varlığı araçlarının hazırlanması mevcut derleme ortamını gerektirir.
