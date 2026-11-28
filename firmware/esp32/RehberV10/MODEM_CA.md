# OCR bağlantısından önce CA dosyası

`ModemCaStore.h`, READ ve USB servis OCR yolunda `ATE0` sonrasında UART'ı tek başına kullanır. Her denemede firmware'e gömülü CA içeriğiyle modem dosyasını karşılaştırır. Başarılı dosya denetiminden sonra GPS UTC ile modem saati kurulur, TLS ayarları uygulanır ve bağlantı açılır. CA eksikliği veya hatası halinde token/fotoğraf gönderilmez.

## Yapılandırma ve dosya sahipliği

`ConfigPrivate.h` içindeki `REHBER_OCR_CA_PEM` tek kök CA sertifikasıdır. Varsayılan içerik boştur; public firmware bu yüzden OCR isteği başlatamaz. Dosya adı sabit `UFS:rhbca.pem` olarak ayrılmıştır. Bu ad yalnız bu uygulamaya aittir; başka bir amaç için kullanılmamalıdır. Yol, joker karakter veya RAM seçeneği kabul edilmez. CA değiştirildiğinde aynı uygulama dosyası yenilenir; başka modem dosyası silinmez.

Kök CA, dağıtılan hizmetin gerçek sertifika zincirine göre güvenilir kaynaktan seçilmelidir. Hazırlama komutu:

```sh
python3 scripts/common/prepare_v10_ocr_ca.py /mutlak/yol/root.pem
```

Çıkan makro yerel `ConfigPrivate.h` içine eklenir. Araç tam bir PEM, CA:TRUE, sertifika imzalama yetkisi, kök öz imzası ve yerel bilgisayar saatine göre geçerlilik kontrolü yapar. PEM'i LF satırlarına dönüştürür. Bu denetim kaynağın güvenilirliğini, hizmet zincirini, iptal durumunu veya modemin algoritma uyumluluğunu onaylamaz. Giriş 16 KiB, kanonik firmware PEM'i 128–4096 baytla sınırlıdır. Firmware'in kendi başlangıç denetimi yalnız PEM/base64 sözdizimidir; X.509 doğrulaması modem TLS katmanında hâlâ gereklidir.

## Akış ve hata davranışı

1. Uygulama dosyasının boyutu sorgulanır. Eksik dosya için 405 veya boş başarılı liste yanıtı kabul edilir. Diğer dosya hataları işlemi durdurur.
2. Beklenen boyuttaki dosya salt okunur açılır. En çok 128 baytlık okumalar yapılandırmadaki PEM ile bayt bayt karşılaştırılır. Dosya kapanışı onaylanır ve boyut yeniden sorgulanır.
3. Farklı içerik/boyut bulunursa yalnız ayrılmış uygulama dosyası silinir. Yeni PEM en çok 96 baytlık yazımlarla yüklenir. Boyut/XOR aktarım özeti denetlenir; ardından dosya yeniden açılıp karşılaştırılır. XOR kriptografik doğrulama değildir.
4. Tek denemede en fazla bir yükleme vardır. Yükleme sonrası farklılıkta yeniden yazma döngüsü yapılmaz; OCR iptal edilir. Sonraki kullanıcı isteği dosyayı baştan denetler.

Doğru dosya her istekte okunur, tekrar yazılmaz. Toplam hazırlık 60 saniye, tek işlem 6 saniye, ana döngü aralığı 100 ms ile sınırlıdır. Küçük PEM aktarımı non-ACK modundadır; UART kapasitesi ve akış denetimi fiziksel olarak doğrulanmalıdır. Eksik veri, zaman aşımı, iptal veya dosya tanıtıcısı belirsizliği durumunda çağıran kod modemi kapatır. İkili veri kipinde rastgele AT kapama komutu gönderilmez; aynı modem açılışında başarısız oturum tekrar kullanılmaz.

`CAverified` yalnız bu denemede dosya karşılaştırmasının geçtiğini gösterir. Geçerli TLS bağlantısının, CA'nın güvenilirliğinin veya donanımın çalıştığının göstergesi değildir. eSIM profil/IMEI/operatör kabulü ayrı açık işlerdir.

## Kanıt ve sınır

ASan/UBSan altında **318 CA dosya senaryosu** ve **226 bütünleşik aktarım senaryosu** geçti. 1–128 bayt alım parçaları, kısmi yazma, eksik/farklı dosya, AT benzeri dosya baytları, bozuk özet/geri okuma, tanıtıcı hatası, her fazda iptal, zaman aşımı ve sayaç taşması kapsandı. Hazırlama aracı için dört Python testi, geçici OpenSSL kök/leaf sertifikalarıyla çalıştı. C++ taklit PEM'i X.509 sertifikası değildir; yalnız seri aktarım sözleşmesini sınar.

İki ESP32 profili ve sentetik özel ayar derlemesi doğrulandı. Hiçbir test fiziksel modeme dosya yazmadı veya fotoğraf göndermedi. Modem firmware sürümü, sertifika zinciri, doğru/yanlış CA, DNS adı, tarih ve TLS hatalarının gerçek cihazda denenmesi gerekir. [Güncel doğrulama kaydı](../../../hardware/v10/research/modem-ca/validation.json).

Birincil protokol kaynağı: [Quectel EG800Q-EU/EG915Q-NA FILE Application Note V1.0](https://quectel.com/content/uploads/2024/02/Quectel_EG800Q-EUEG915Q-NA_FILE_Application_Note_V1.0.pdf), bölümler 1, 2.3.2–2.3.4, 2.3.6–2.3.7, 2.3.11 ve 4. UFS desteği, komut çerçeveleri ve hata kodları bu sürüme dayanır; kullanılan fiziksel modem sürümünde teyit edilmedi. Dosya adı, boyut/süre sınırları ve yeniden yazma politikası proje kararlarıdır.
