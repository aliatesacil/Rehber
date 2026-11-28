# Bileklik kamerası → LTE → OCR sesi: deneysel servis akışı

**Güncel kurulum:** [Android USB üzerinden APN, hizmet ve CA kaydı](../../../hardware/v10/research/android-cellular-settings/README.md) eklendi. Aşağıdaki derleme içi `ConfigPrivate.h` yolu yalnız kayıt bulunmadığında kullanılan geliştirme alternatifidir. Doğrulanmış boş kayıt, bozuk kayıt veya NVS hatası bu varsayılanlara dönmez. eSIM profil etkinleştirmesi/BLE ayarı henüz yoktur; fiziksel şebeke deneyi yapılmadı.

[GPS UTC ile modem saati](MODEM_CLOCK.md) READ sırasına bağlandı. TLS öncesi [CA dosyasının bayt eşleşmesi](MODEM_CA.md) ve CCLK yazma/geri okuma zorunludur.

47 × 41 × 9,85 mm v11 hedefinin ortak ESP32 firmware'ine `CellularOcrUpload.h` eklendi. Saklanan JPEG, EG800Q'nun yerel TLS soketi üzerinden `/v1/read` servisine gönderilir; doğrulanan MP3 yanıtı mevcut oynatıcıya devredilir. Akış hem USB servis komutlarına hem [fiziksel READ düğmesi denetleyicisine](READ_WORKFLOW.md) bağlandı. Önceden yapılandırılmış cihazda ilk kısa READ basışı saat hazırlığını başlatır; hazır açıklamasından sonra ikinci kısa basış çekimi onaylar; tamamlanmış ve sahada doğrulanmış kullanıcı uygulaması değildir. Gerçek kamera/modem, eSIM profili, Türkiye IMEI kabulü, internet ve hoparlör birlikte denenmedi.

## Ön koşullar ve deneme sırası

Paylaşılan firmware'de APN, OCR adresi, token ve CA içeriği boştur. Bu yüzden paylaşım binary'si ağ isteği başlatmaz. Yerel `ConfigPrivate.h` içine operatörün verdiği APN ve kendi servisine ait ayarlar konmalıdır. Aşağıdaki değerler yalnız derleme örneğidir, çalışan hizmet veya kimlik bilgisi değildir:

```cpp
#pragma once
#define REHBER_CELLULAR_APN "test.invalid"
#define REHBER_OCR_HOST "ocr.example.invalid"
#define REHBER_OCR_TOKEN "synthetic-test-token-0123456789abc"
#define REHBER_OCR_CA_FILE "UFS:rhbca.pem"
// REHBER_OCR_CA_PEM: prepare_v10_ocr_ca.py çıktısını ayrıca ekleyin.
```

Host alanı şema/yol/port içermeyen DNS adıdır; istemci 443 kullanır. Token 32–128 izinli ASCII karakterdir. CA dosya adı yalnız `UFS:rhbca.pem`; içerik, hizmet için güvenilir kaynaktan seçilmiş tek kök sertifikanın 128–4096 baytlık LF satırlı PEM biçimidir. `python3 scripts/common/prepare_v10_ocr_ca.py /mutlak/yol/root.pem` çıktısı `ConfigPrivate.h` içine eklenir. Araç sertifika biçimi, kök niteliği, süre ve öz imzayı OpenSSL ile denetler; sertifikanın güvenilir kaynaktan geldiğini veya hizmet zinciriyle eşleştiğini kendisi belirlemez.

[Modem CA akışı](MODEM_CA.md) mevcut dosyayı okur; eksik/farklıysa yalnız bu uygulama dosyasını değiştirir ve yeniden okuyarak doğrular. Saat geçerli GPS örneğinden kurulur. **eSIM profil yükleme ve BLE üzerinden ayar yönetimi henüz uygulanmadı.** Android USB kurulumu yukarıda açıklanır. Hatalı CA/saatte doğrulamayı kapatan bir geri dönüş yoktur. Özel ayarlı binary de sır içerir; genel paketleyici böyle bir derlemeyi reddeder. Kalıcı token henüz şifrelenmiş donanım depolamasında değildir.

USB ile `p` JPEG yakalamayı ister. Yakalama tamamlanıp kamera kapandıktan sonra `g`/`n` ile geçerli UTC edinilir, `x` ile GPS kapatılır. Ardından `m` modem güç sırasını başlatır. Hazır durumunda `a` AT denemesi, `j` SIM/EPS izlemesi, güncel kayıttan sonra `b` IPv4 PDP isteği uygulanır. PDP ve kayıt taze, seri sorgu boşta olduğunda READ basılı tutularak `o` gönderilir. `?` durumları gösterir. Eksik ön koşulda istek başlamaz; otomatik tekrar veya fotoğraf kuyruğu yoktur. `q`, `s` ve fiziksel STOP devam eden aktarımı iptal eder; modem ikili veri beklerken yeni AT komutu göndermek yerine güç akışı kesilir. Kamera tamponu aktarım/hata sonunda bırakılır.

Bu sıra gerçek donanımda henüz yürütülmedi. USB komutları nihai görme engelli kullanıcı arayüzünün yerini tutmaz. Tek düğme denetleyicisi ve Android USB kurulumu eklendi; yeni kartta BLE ayarı, hata açıklamalarının kullanıcı denemesi ve fiziksel doğrulama açık iştir.

## Taşıma, yanıt ve bellek sözleşmesi

UART, `ModemNetwork.takeDataContext()` ile yalnız boş komut sınırında devralınır; bekleyen baytlar temizlenmez. Böylece kuyruktaki PDP kaybı bildirimi kaybolmaz. Upload bitene kadar başka AT/PDP sorgusu başlatılmaz. TLS1.2, sunucu doğrulaması ve `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256` seçilir. Sertifika adı, tarih, zincir ve imza kontrollerini atlayan bayraklar sıfırlanır; SNI açılır, oturum önbelleği kapanır, ALPN `http/1.1` olur. CA dosyası karşılaştırması, NITZ modu ve saat geri okuması, her TLS ayarının OK yanıtı ve başarılı QSSLOPEN bildirimi alınmadan bearer token veya JPEG gönderilmez. Bu yapılandırma testleri **modemin gerçekten sertifika doğruladığının kanıtı değildir**.

`services/ocr/Caddyfile`, bu dar istemci için yeni sertifika anahtarında `rsa2048` ister. Mevcut sertifika önbelleği/yenileme sonucu ve gerçek sunucunun RSA sertifikası ayrıca denetlenmelidir. Dosya resmi Caddy sözdizimine göre düzenlendi; bu ortamda Caddy çalıştırılmadı ve servis yayımlanmadı.

İstek `Content-Length`, `Content-Type: image/jpeg`, `Accept-Encoding: identity`, `Connection: close` ve her denemede `esp_fill_random` ile üretilen 16 baytlık kimliğin 32 hexadecimal karakterlik gösterimini taşır. Kimlik, yanıt eşleştirmesi içindir; kimlik doğrulama sırrı değildir. JPEG 4–524.288 baytla sınırlıdır; başlangıç/son işaretleri kontrol edilir. UART 512 baytlık modem paketleri ve en çok 96 baytlık, kısmi kabulü destekleyen bloklarla beslenir. JPEG kopyalanmaz, son SEND OK'ye kadar kameradan ödünç alınır; sonra ana döngü tamponu bırakır. HTTP başlık tamponundaki token gönderim/hata sonunda silinir; derleme ayarındaki kopya kalır.

Yanıt en fazla 128 baytlık QSSLRECV işlemleriyle okunur. İkili MP3 içindeki AT benzeri metinler komut sayılmaz. Sıfır baytlı okuma bağlantı sonu değildir. [Alıcı sözleşmesi](TARGET.md#ocr-ses-yanıtı-alıcısı), HTTP durumunu, türü, biçimi, Content-Length ve istek kimliğini denetler; en fazla 256.000 bayt PSRAM ayırır. Tam sabit uzunluklu gövde alınınca istemci soketi açıkça kapatır ve QSSLCLOSE için OK bekler; ardından MP3 ön taraması/oynatma başlar. Soket yeniden kullanılmaz. `closed` URC'si TLS close_notify kanıtı sayılmaz; eksik gövdeyi tamamlamaz. Aynı alım parçasındaki fazla baytlar reddedilir; yerel kapamadan sonra ağda hiç ek bayt olmadığını iddia etmeyiz.

Her tur en fazla 128 RX baytı veya 96 TX baytı işler. Döngü aralığı 100 ms'yi aşarsa işlem iptal edilir. TLS açılışı 180 saniye, CA hazırlığı en çok 60 saniye (her dosya işlemi 6 saniye), diğer AT işlemleri 3 saniye, tüm yükleme/yanıt işlemi 360 saniye sınırındadır; HTTP alıcısının 60 saniye ilk başlık, 120 saniye toplam yanıt ve 15 saniye gövde hareketsizlik sınırları ayrıca geçerlidir. Sonuçta modem normal kapanış ister; hata/iptalde acil kesilir. Bellek tepe değeri, UART taşması, modem kapanışıyla eşzamanlı ses, STOP gecikmesi ve enerji tüketimi fiziksel ölçüm gerektirir.

## Doğrulananlar

`bash scripts/hardware/build_v10_firmware.sh`: ESP32-S3 / Arduino 3.3.2 hedef derlemesi ve link kontrolü geçti. ASan/UBSan altında 226 hücresel aktarım ve 318 CA dosya senaryosu; 86 PDP ve sahiplik devri; 29 UART adaptör senaryosu geçti. Bunlar simüle AT yanıtlarıdır. Parçalı 1–128 bayt alım, kısmi/sıfır TX kabulü, 512 KiB JPEG, TLS hata kodu, bütün ayarlarda ERROR, yanlış istek kimliği, kesik gövde, boş alım zaman aşımı, kapama hatası, her fazda iptal ve sayaç taşması kapsanır. Gerçek Helix ile mevcut servis yanıtı/oynatıcı testi de geçer; hücresel testte ses decoder'ı taklittir.

`bash scripts/hardware/check_v10_pdp_target.sh`, geçici sentetik APN/host/token/CA ile ayrıca hedef derler; TLS/HTTP komutlarının binary'de kaldığını denetler. Bu özel deneme binary'si silinir, dağıtılmaz; hiçbir test fiziksel cihaza yazmaz veya dış servise fotoğraf göndermez. [Hedef raporu](../../../hardware/v10/electrical/reports/target-build.json) · [Aktarım senaryoları](../../../hardware/v10/electrical/reports/cellular-ocr-test.txt) · [Sentetik ayar derlemesi](../../../hardware/v10/electrical/reports/pdp-target-build.json).

Donanım geldiğinde geçerli sertifikalı bağlantının yanında yanlış CA, yanlış DNS adı, süresi geçmiş sertifika ve hatalı saatle **yükleme başlamadığını** doğrulamak gerekir. Kullanılacak EG800Q firmware sürümü, CA zinciri ve hizmet biçimi birlikte denenmeden TLS uyumluluğu tamamlanmış sayılmaz.

Kaynaklar: [Quectel EG800Q/EG91xQ SSL Application Note V1.1, özellikle QSSLCFG/QSSLOPEN/QSSLSEND/QSSLRECV/QSSLCLOSE](https://www.quectel.com/content/uploads/2024/02/Quectel_EG800QEG91xQ_Series_SSL_Application_Note_V1.1.pdf) · [Caddy TLS anahtar tipi](https://caddyserver.com/docs/caddyfile/directives/tls) · [HTTP sabit uzunluklu ileti çerçeveleme](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3).
