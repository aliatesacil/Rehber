# İnternetsiz Türkçe okuma açıklamaları

Fiziksel READ isteği kabul edilmez veya işlem başarısız olursa, uygun olduğunda bilekliğin kendi hoparlöründen Türkçe açıklama istenir. Dokuz hata ve bir hazır açıklaması olmak üzere on kayıt firmware flash belleğinde saklanır; bunları çalmak telefon, eSIM interneti veya OCR servisi gerektirmez. Başlangıçta boş APN/hizmet/CA ayarları bulunan public firmware, READ için kurulum mesajını seçer.

| Durum | Söylenen açıklama |
|---|---|
| Çekime hazırlanma | Hazır. Kamerayı yazıya yöneltin. Çekmek için okuma düğmesine yeniden basın. |
| Kullanıma hazır değil | Yazı okuma şu anda hazır değil. Devam eden işlemi durdurup yeniden deneyin. |
| Eksik yerel ayar | Yazı okuma kurulumu tamamlanmamış. Bağlantı ayarlarının yapılması gerekiyor. |
| Saat edinimi/doğrulaması | Yazı okuma için gereken saat bilgisi doğrulanamadı. |
| Kamera/yakalama | Fotoğraf alınamadı. Yazı okuma tamamlanamadı. |
| Mobil bağlantı işlemi | Mobil bağlantı işlemi tamamlanamadı. Yazı okuma durduruldu. |
| CA veya TLS doğrulaması | Güvenli bağlantı doğrulanamadı. Bağlantı ayarlarının kontrol edilmesi gerekiyor. |
| Kullanılabilir OCR yanıtı yok | Yazı okuma hizmetinden kullanılabilir yanıt alınamadı. |
| Diğer cihaz hatası | Cihaz işlemi tamamlayamadı. Yazı okuma durduruldu. |
| Diğer süre aşımı | İşlem zamanında tamamlanamadı. Yazı okuma durduruldu. |

Mesajlar kesin arıza teşhisi değildir. Denetleyicinin hata aşamasına göre seçilir; örneğin saat aşamasındaki süre aşımı genel süre mesajı yerine saat mesajına dönüşür. `ReadSession.failedAt()` hata anındaki aşamayı temizlik boyunca korur. Bazı üst seviye PDP/cihaz hataları ayrıntılı alt neden taşımadığından genel sınıfta kalır. İşlem iptalinde konuşma istenmez.

## Kaynak sahipliği ve STOP

`ReadVoice` tek kayıt isteği tutar; ikinci isteği kuyruğa almaz. Bekleyen mesaj kamera görevinin temizlenmesini, kamera/modem denetleyicisinin kapanmasını ve diğer ses/rota/GPS/servis işlerinin boşalmasını bekler. Mevcut hata titreşimi tamamlandıktan sonra ses başlatılır. Bekleyen mesaj temizlik tamamlanmasını engellemez; yalnız çalan ses ortak MP3/I²S yolunu kullanır.

Bekleme 30 saniyeyi aşarsa mesaj düşürülür. Bir kayıt en çok 8 saniyelik kaynak ses ve 32.000 bayttır; oynatma 15 saniyeyi aşarsa durur. Ana döngü 100 ms'den uzun gecikirse bildirim iptal edilir. Bunlar yazılım sınırlarıdır; gerçek STOP gecikmesi ve watchdog davranışı fiziksel olarak ölçülmedi.

STOP, USB `s/q/r`, ortak expander hazır olmaması veya ses kaynağının başka işçe istenmesi konuşmayı keser. Bekleyen mesajı iptal etmek başka sahibin MP3'ünü durdurmaz. Konuşma veya bekleyen bildirim sırasında READ basışı yeni fotoğraf kuyruğu oluşturmaz. Bildirim bittikten sonra yeni kısa basış gerekir. Oynatıcı/çıkış arızasında konuşma tekrar denenmez; önceki hata titreşimi ve USB tanısı kalır.

Etkin yönlendirme, GPS, modem, başka ses veya kamera işi sırasında reddedilen READ için sonradan çalacak ses kuyruğu kurulmaz. Rota kendi akışını sürdürür; otomatik durdurma veya kaldığı yerden OCR sonrası devam etme henüz eklenmedi. USB servis komutlarının bütün hataları bu sesli akışa bağlanmış değildir. Hazır açıklaması READ oturumunun `AimPrompt` aşamasında çalar; bu sırada kamera ve modem kapalıdır. Yalnız başarılı ses tamamlanması çekim onayı aşamasına geçer. Ses başarısız olursa çekim yapılmaz.

## Üretim ve test

`read-notices/texts.json` metinlerin kaynağıdır. `python3 scripts/firmware/build_v10_read_notices.py --generate`, yerel eSpeak NG Türkçe sesi ve FFmpeg ile MP3 üretir. Araç yolu `REHBER_ESPEAK` ve `REHBER_FFMPEG` ile seçilebilir. Normal build komutu sesleri yeniden sentezlemez; manifest hash'leri ve MPEG2 Layer III / 16 kHz / 32 kbit/s / mono çerçevelerini denetleyip header'a gömer.

On kayıt toplam **212.256 bayt**, süreleri **4,21–6,80 saniye**. Yeni bir MP3 çözümleyicisi veya ikinci PCM tamponu ayrılmaz; mevcut oynatıcı sırayla paylaşılır. Esas ilave bellek flash'taki kayıtlardır. Kaynak kodunda yerel ayar token'ı veya görüntü bulunmaz.

**62 ASan/UBSan senaryosu**, mesaj eşleme, aynı oynatıcıyı paylaşma, gecikmeli temizlik, tekrarsız istek, 30 saniyelik bekleme, 15 saniyelik yavaş oynatma sınırı, iptal ve sayaç taşmasını sınar. 76 READ senaryosu hata aşamasının korunmasını da denetler. Gerçek Helix host portuyla on kayıt ve 1.474 MP3 çerçevesi çözüldü; FFmpeg karşılaştırmasında en büyük örnek farkı 1 oldu. Testler sentetik ses çıkışıdır; gerçek hoparlör veya insan dinlemesi değildir.

İki ESP32 profilindeki dağıtılan binary içinde on MP3'ün tamamı bayt karşılaştırmasıyla doğrulanır. [Güncel kanıt](../../../hardware/v10/research/read-aim/validation.json). Gerçek bileklikte ses düzeyi, Türkçe anlaşılabilirlik, titreşim ayırt edilebilirliği, kamera hedefleme yardımı ve görme engelli kullanıcı denemeleri hâlâ gereklidir.

[İki basışlı çekim akışı](READ_WORKFLOW.md) 17 ek bütünleşik host senaryosuyla denetlenir. Hazır açıklaması görsel hedef/odak tespiti değildir; kullanıcının kamerayı yazıya yöneltmesi gerekir.
