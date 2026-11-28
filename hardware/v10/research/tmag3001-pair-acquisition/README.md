# İki TMAG3001A1 için tutarlı ham veri alımı

Yeni [sürücü bileşeni](../../../../firmware/sensors/Tmag3001Pair.h), 0x34 ve 0x37 adreslerindeki sensörlerden X/Z ölçüm çifti alır. **Gerçek STM32 HAL/scheduler bağlantısı ve milimetre kalibrasyonu henüz yoktur.** Güncel `RehberU575InputPark` hedefi ve hareket izinleri değiştirilmedi.

## Akış

1. Açık `begin()` isteği; önceki veri hemen geçersizleşir. Sensör başına uyanma erişimi ve en az 1 ms bekleme; ilk erişimden gelen veri kullanılmaz.
2. Kimlik `00/49/54` (A1) ve standart CRC kapalı çerçeve denetimi. A2, TMAG5273 veya farklı I2C okuma biçimi kabul edilmez; otomatik kurtarma tahmin edilmez.
3. Yazma/geri okuma: düşük gürültülü standby, AVG32, X/Z, açı hesaplaması kapalı, INT maskeli, varsayılan düzeltmeler ve kendi adresinin uyku için sabitlenmesi. POR temizlenir; başlangıç ölçüm sayacı kaydedilir.
4. İki ayrı tek-atımlı tetikleme. Tetikleme işleminden **önceki** zaman kaydedilir; tetikleme başlangıçları arasında proje sınırı en fazla 5 ms. Genel çağrı veya sürekli mod kullanılmaz.
5. Veri hazır ve sayaç tam +1 (3 bit taşmalı) olmalı. `0x12..0x18` yedi bayt tek aktarımda okunur; X ve Z işaretli 16 bit çözülür. Ardından durum tekrar okunur ve kopyalanmış durumla eşleşmelidir; cihaz hata kaydı da denetlenir. POR, tanı hatası, rezerve durum bitleri, beklenmeyen sayaç veya uç doyum kodları tüm çifti geçersiz kılar.
6. İki sensöre ayrı `0x11` uyku yazması denenir. Uyku sonrası geri okuma yapılmaz; bu erişim sensörü uyandırır. Ancak iki ACK ve tüm zaman denetimleri geçerse ham çift yayımlanır.

`valid`, yalnız tutarlı **ham ölçüm** anlamındadır. `fresh(now)` iki tetikleme zamanını ayrı ayrı 20 ms ile denetler. Bu veriyi doğrudan milimetre, güvenli kapak açısı veya motor izni olarak kullanmayın. Offset/gain/sıcaklık, aktif nokta yönü, gerçek çelik/motor alanı ve birime özel kalibrasyon hâlâ açık.

## İptal, süre ve güç

Her `poll()` en çok bir IO aktarımı yapar. IO adaptörü tek ortak I2C sahibini, kesme/lease koşullarını ve aktarım süresini kendisi sağlamalıdır. Hazırlık proje bütçesi 250 ms; tetikleme sonrası çift bütçesi 20 ms, tek sensörün hazır beklemesi 10 ms; temizleme bütçesi 50 ms. Süreler **proje sınırlarıdır**, üretici zaman garantisi veya gerçek scheduler hızı değildir. HAL aktarımının kendisi sınırlı olmalı ve monotonic saat çalışmalıdır.

Hata/iptal hemen veriyi geçersizleştirir ve kalan süre/IO erişimi içinde iki sensöre de ayrı uyku denemesi yapar. Bir NACK diğer sensörü atlatmaz. Bus hiç açılmazsa denenemeyen sensörler maskede görünür. Tekrarlanan iptal temizleme süresini uzatmaz. Yeniden deneme yalnız yeni açık istekle olur; otomatik çalışma yoktur. ACK gerçek düşük akım veya kalıcı uyku kanıtı değildir.

Her istek tam ayar/geri okuma akışını tekrarlar; örnek başarılı taklit akış **62 aktarım** kullanır. Bu yaklaşımın hareket sırasında gereken örnekleme hızı/20 ms tazelik sınırını gerçek ortak bus üzerinde sağlayacağı henüz gösterilmedi. Mevcut açılış uyku adaptörü hareket lease'i açıkken erişimi reddeder; bu bileşen ona doğrudan bağlanamaz. Sonraki bağlantı mevcut bus sahibiyle tasarlanmalı, yeni bağımsız HAL sahibi eklenmemelidir.

## Doğrulama

`python3 scripts/tests/test_tmag3001_pair.py`

163 senaryo ASan/UBSan altında gerçek sürücü kodunu, taklit cihaz/bus/saat ile çalıştırır. Başarılı paket sırası ayrı açık komut tablosuyla karşılaştırılır. Başarılı yolun her aktarımındaki tekil hata, tüm sayaç başlangıçları, işaretli değerler, saat taşması, ayar geri okuma hataları, kimlik/çerçeve uyuşmazlığı, her aşamada iptal, donmuş bus, yarım çift, reset/tanı/sayaç değişimi, doygunluk, zaman/skew sınırları ve uyku hata yolları denetlenir. Donanım ve HAL çalıştırılmaz.

Aynı kaynak Cortex-M33 için **1414 bayt `.text` içeren nesne** olarak derlendi; bu tam firmware flash büyüklüğü değildir. Derleyici `poll()` için 40 bayt yerel stack raporlar; sanal IO çağrılarının toplam stack'i buna dahil değildir. Fiziksel ölçüm, CRC koruması, sürücü-HAL bağlama, gerçek konum sağlayıcısı ve hareket kalibrasyonu tamamlanmadı.

Birincil kayıt dayanağı: TI TMAG3001 SLYS053C, Mayıs 2025; sayfa 25–28 kontrol/standart I2C, 40–44 register/ayarlar, 48–53 INT/adres/kimlik, 54–59 sonuç/durum. Kaynak doğrulama ayrıntıları `source-review.json` içindedir. Üretici PDF'si inceleme paketinde yeniden dağıtılmaz.
