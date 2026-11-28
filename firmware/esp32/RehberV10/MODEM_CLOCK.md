# OCR öncesi modem saati

READ sırası artık saat edinimiyle başlar. RAM'de yeterince yeni GPS zamanı varsa kullanılır; yoksa GNSS açılır ve en fazla 120 saniye geçerli UTC beklenir. Örnek alınınca GPS kapatılır. Yerel hazır açıklaması bittikten sonra yeni kısa READ basışı beklenir; çekim onayında 60 saniyelik saat payı yeniden aranır. Fotoğraf ve modem sırası yalnız bu onaydan sonra başlar. STOP/hata saat kaydını temizler ve GPS'i kapatır. Saat dosyaya kaydedilmez.

`SessionUtcClock`, yalnız [GNSS filtresinin](GNSS_UTC.md) verdiği 2,5 saniyeden genç örneği kabul eder. Yerel monoton sayaçla en fazla beş dakika ilerletir. Yeni READ için önbellekte en az 60 saniye daha kullanım payı aranır; modem hazırlığı uzar ve örnek eskirse gönderim reddedilir. Bu beş dakikalık sınır proje tercihidir; kristal sapması ve seri gecikmesi ölçülmüş değildir. Uzun süreli saat tutma veya doğrulanmış RTC yedeği sayılmaz.

İlk edinimde veya süre dolduğunda GPS saati alınamazsa fotoğraf çekilmez. Özellikle kapalı alanda bu durum okumayı engelleyebilir. Kalıcı saat/uygun alternatif zaman kaynağı ve erişilebilir bekleme açıklaması ürün akışında hâlâ çözülmelidir.

## UART sırası ve gönderim engeli

`CellularOcrUpload` hazır PDP'nin UART sahipliğini aldıktan sonra şu sırayı uygular:

1. `ATE0` ile yankıyı kapatır.
2. `AT+CTZU?` sonucunu okur.0 ise yazma yapmaz;1 veya3 ise `AT+CTZU=0` uygular ve tekrar okuyarak0 olduğunu doğrular. Böylece her okumada gereksiz kalıcı ayar yazımı yapılmaz.
3. Güncel oturum tahmininden `AT+CCLK="yy/MM/dd,hh:mm:ss+00"` üretir ve OK bekler.
4. `AT+CCLK?` ile bir adet tam, geçerli UTC yanıtı ve ardından OK bekler. Tarih/geçerli takvim ve `+00` saat dilimi zorunludur. Okunan saatle oturum tahmini arasında en fazla ±2 saniye fark kabul edilir.
5. Ancak bunlar geçince TLS ayarlarına ve QSSLOPEN'e ilerler. Sertifika tarih/isim/zincir kontrolünü kapatan geri dönüş yoktur.

Modem yanlış değer döndürür, NITZ modu kapanmaz, OK dışında beklenen veri gelmez veya saat eskirse TLS açılmaz ve token/JPEG gönderilmez. Aynı komut için yinelenen veri satırları reddedilir. Saat aşamaları mevcut3 saniyelik AT ve100 ms ana döngü sınırlarını kullanır. STOP, PDP kaybı, protokol/taşıma hataları mevcut iptal yoluyla görüntüyü bırakır ve modemi kapatır.

`?` çıktısındaki `RTCverified` bu OCR denemesindeki geri okumanın geçtiğini gösterir; şu anda kapalı bir modemin saatinin geçerli olduğu anlamına gelmez. GNSS'in `authTime` bayrağı kriptografik doğrulama kanıtı değildir. İki saniyelik karşılaştırma, mutlak UTC doğruluğu veya sertifika sınır anlarındaki doğruluk garantisi sayılmaz.

## Servis kullanımı ve doğrulama

Manuel denemede `p` ile JPEG alındıktan sonra `g` ile GPS açılır; `n` çıktısında geçerli UTC görülünce `x` ile GPS kapatılır. Ardından mevcut `m`, `a`, `j`, `b`, READ+`o` sırası uygulanır. Beş dakikalık süre geçmişse `o` başlamaz. GPS aktifken modem başlatma engeli korunur; fiziksel READ bu sırayı kendisi yönetir. APN/host/token ve güvenilen CA PEM içeriğinin yerel ayarı gerekir. [CA dosyası denetimi/kurulumu](MODEM_CA.md) saat ayarlamadan önce yapılır; sertifika işlemi uzarsa saat örneğinin eskime denetimi yine geçerlidir.

23 saat tutma/CCLK senaryosu ve libc ile36.525 günün AT tarih kodlaması doğrulandı.76 READ senaryosu saat aşamasını, iptali ve süre sınırlarını içerir.212 hücresel senaryo, parçalı yanıtları, yanlış/eksik saatleri, NITZ kalıcılığını ve TLS öncesi engellemeyi denetler. Testler ASan/UBSan altında taklit UART ile yapılır; gerçek GNSS/modem, RF gecikmesi, pil tüketimi veya fiziksel STOP gecikmesi ölçülmedi.

Kaynak: [Quectel EG800Q-EU/EG915Q-NA AT kılavuzu V1.0, CTZU6.6 ve CCLK10.2](https://quectel.com/content/uploads/2024/02/Quectel_EG800Q-EUEG915Q-NA_AT_Commands_Manual_V1.0.pdf). Kullanılacak gerçek modem firmware sürümünün davranışı ayrıca doğrulanmalıdır.
