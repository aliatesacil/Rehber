# Küçük IOX adayının gerçek ESP32 hedef derlemesi

[RehberV11CompactTarget](../../../../firmware/esp32/RehberV11CompactTarget/RehberV11CompactTarget.ino)
ESP32-S3 / Arduino ESP32 **3.3.2**, IDF 5.5 için derlendi.
Arduino raporu **732.867 bayt flash / 61.780 bayt statik RAM** gösterir;
uygulama imajı başlıklarıyla 733.008 bayttır. Yeni dosyalar
[ayrı firmware klasöründe](../../../../release/firmware/nrf9151-compact-io-target/esp32/)
bulunur. [Derleme raporu](reports/target-build.json),
[imaj bilgisi](reports/application-image-info.txt) ve
[gerçek ikili kontrolü](reports/native-contract.json) ayrı kanıtlardır.

Firmware, [238 parçalı koşullu KiCad adayının](../nrf9151-compact-io-escape/full-candidate/rehber-v11-compact-io.kicad_pro)
PCAL6416AEX1Z / ADDR=GND / 7-bit **0x20** sözleşmesi içindir.
TPS63811 **0x75** kalır. Xtensa ELF disassembly'sinde expander writeVerify,
iki input okuması ve expect çağrılarının adres argümanı 32 olarak kontrol
edildi. Gerçek HAL okuma/yazma yöntemleri 32 ve 117 adreslerini kabul eder.
ELF içindeki **26 baytlık 13 Agile yazmaç/değer tablosu** ayrıca doğrudan
okunup beklenen değerlerle karşılaştırıldı. Bu statik ikili kontrolüdür;
fiziksel I²C iletişimi veya canlı cihaz çalışması değildir.

Önceki kaynak sürümünün ilk gerçek derlemesi Arduino'nun başlık kopyaları
nedeniyle iki sınıf tanımı üretti. Bu yeni klasörde **26 başlığa açık include
guard eklendi**; uygulama ve kontrol mantığı değiştirilmedi. Arduino'nun
eklediği ilk `#line` yönergesi ayrı doğrulanarak tüm başlık kopyalarının
kaynak gövdeleri birebir kontrol edildi. Önceki kaynak, test ve UNAVAILABLE
kayıtları değiştirilmedi; [ilk hata kaydı](reports/initial-duplicate-header-build.log)
bu aşamada korunur. Kaynak farkı [source-origins.json](source-origins.json)
ile sınırlanır.

Yeni kaynak üzerinde **1.228 kontrol/probe senaryosu (827 HAL hata konumu),
30 gerçek ESP32 HAL senaryosu, 13 bekleme politikası grubu ve 51 gerçek
sketch senaryosu** ASan/UBSan ile yeniden geçti. Kamera/ses sırasında ve
beklemede ek yazmaç bozulmaları dahildir. Gerçek Nordic C aktarım backend'i
bağlanır; GPIO, GNSS, socket, sertifika ve decoder API'leri taklit edilir.
[Masaüstü raporu](reports/check.json) bu kapsamı belirtir. Android APK ve
rota/RCF1 protokolü korunur.

İkilide OV3660 kamera, MP3/Helix/I²S ses, GNSS/RPOS2, hücresel JPEG/HTTP/TLS
aktarımı, Android ayar/rota akışı ve 80/240 MHz bekleme politikası bağlıdır.
8 MB flash / qio_qspi bellek ayarları, özel partitions.csv ve 8 MB birleşik
imajdaki uygulamanın 0x10000 yerleşimi kontrol edildi. Özel kullanıcı
sertifikası, erişim anahtarı veya eSIM profili gömülmedi. Önceki derlenmiş
[nrf9151-cellular Nordic profili](../../../../release/firmware/nrf9151-cellular/nordic/)
eş profildir; bu aşamada Nordic hedefi yeniden derlenmedi.

Eski **0x74 ESP32 ikilileri bu küçük IOX kartına uygun değildir**. Yeni dosya
adları ayrı tutuldu; önceki ikililer yeniden adlandırılmadı. Kart hâlâ
238 parça / ERC 0 / **DRC 287 ve 499 açık bağlantı** durumundadır; 82 konum
doğrulanmış, 156 parça taslakta kalmıştır. Bu imaj mevcut tamamlanmamış
PCB'yi çalışır veya üretime hazır yapmaz.

Derleme: `python3 scripts/firmware/build_v11_compact_io_target.py`.
Kontroller: `python3 scripts/hardware/check_v11_compact_io_native_contract.py` ve
`python3 scripts/tests/check_v11_compact_io_target.py`.
Araçların kurulu olması gerekir; [11 resmi arşivin SHA256 doğrulaması](reports/toolchain.json)
kurulum sürümlerini kaydeder. Kurulum [Espressif'in resmi paket kaynağını](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html)
kullandı ve yalnızca geçici /tmp kullanıcı dizininde yapıldı. Araç/SDK
arşivleri genel tasarım paketine eklenmez; yazılım kaynakları, imajlar ve
raporlar eklenir.

**Güncel gövde hedefi 47 × 41 × 9,85 mm; kordon/toka dahil ≤60 g.**
Tam elektronik sığma/PCB yolları, HDI katman ve üretim kabulü, kamera/FPC,
RF/GNSS, Türkiye eSIM/IMEI/operatör kabulü, fiziksel reset/zamanlar, gerçek
uyku, toplam ağırlık ve pil ömrü açık kalır. Cihaza yükleme, fiziksel veya
canlı TLS/OCR testi yapılmadı. Hedef tamamlanmış sayılmaz.
