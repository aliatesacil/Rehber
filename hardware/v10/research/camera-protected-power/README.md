# Akım sınırlamalı kamera gücü — yeni KiCad adayı

**Değişiklik:** önceki TPS22916C anahtarının yerine **TPS22950YBHR**; 2,21 kΩ akım ayar direnci, FLT pullup'ı ve host arayüzünde ayrı hata teması eklendi. Yeni ayrı proje **18 referans / 53 elektriksel terminal** içerir. Önceki taslak, 358 parçalı ana kart, firmware ve mekanik dosyalar korunur. Bu aday henüz son ürün güç tasarımı olarak kabul edilmedi.

[KiCad projesi](rehber-camera-protected-power.kicad_pro) · [Şematik](rehber-camera-protected-power.kicad_sch) · [PCB](rehber-camera-protected-power.kicad_pcb) · [Güç hesabı](power-budget-screen.json)

## Kaynakla karşılaştırma sonucu

Gerçek ana kart netlistinde SYS → **U4 TPS62840DLCR** → L3 → MCU_3V3 yolu vardır; R14=267 kΩ, bu paket için nominal 3,3 V seçer. Regülatörün cihaz düzeyindeki çıkış değeri 750 mA'dır. Bu bir buck dönüştürücüdür; düşük SYS gerilimini yükseltemez. Karttaki bobin, kaynak, sıcaklık ve dinamik yüklerle 750 mA sağlandığı kanıtlanmadı. [TI TPS62840, §8.4.3 ve gerilim seçim tablosu](https://www.ti.com/lit/ds/symlink/tps62840.pdf).

ESP32-S3-PICO-1 için üretici en az **500 mA sağlayabilen kaynak** önerir. Bu, sürekli 500 mA tüketim veya radyosu kapalı kamera uygulamasının ölçülmüş akımı değildir. PSRAM/yakalama/geçici yükler için tipik CPU tablosu en kötü durum sınırı sayılmadı. [Espressif v1.2, s.17–20](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf).

Ana raydaki **29 IC grubu** listelendi. Kamera bloğu taşınsa da kameranın güç ihtiyacı ortadan kalkmaz. Bu grupların bilinmeyen akımları hesapta sıfıra çevrilmedi; şu anda tam güç bütçesi yoktur.

## 500 mA ayarı neden henüz onaylanmadı?

TPS22950 tablosunda RILIM=2,21 kΩ için **380 / 500 / 620 mA** min/typ/max bulunur; belirtilen test koşulu VIN−VOUT=0,5 V, −40…125 °C'dir. 1% ayar direncinin ek etkisi ayrıca garanti edilmedi. 500 mA nominal ayar, 500 mA yükü her koşulda besleme garantisi değildir. [TI TPS22950 RevB, s.6 ve §9.3.3](https://www.ti.com/lit/ds/symlink/tps22950.pdf).

Açıklayıcı aritmetik:

| Varsayım | Ana rayda diğer yüklere kalan nominal pay |
|---|---:|
| 750 mA'dan 500 mA kaynak bütçesi ayırmak | 250 mA |
| 750 mA'dan sınırlayıcı tablosunun 620 mA üst değerini çıkarmak | 130 mA |
| Diğer yükleri örnek olarak 150 mA varsaymak | 620+150=770 mA; 750 mA'yı aşar |

Bu sayılar ölçülmüş tüketim veya güvenli eşik değildir. Özellikle tablonun 380 mA alt sınırı, 500 mA kaynak önerisini anahtar üzerinden garanti etmez. RF kapalı gerçek kamera tepe/başlangıç akımı, kamera LDO'ları ve diğer yükler ölçülmeden ayar seçilemez. Kaynak önerisi ile gerçek uygulama yükü birbirine eşit sayılmadı.

Köprü girişinde en az 3,0 V korunması gerekir. Buck dropout'u, L3 DCR'si, anahtar/kablo düşümü, batarya/SYS çökmesi ve toleranslar çözülmeli; düşük SYS'de MCU çalışabiliyor olsa bile köprü uygun gerilimde olmayabilir. Akım sınırlayıcı eklemek ortak rayın çökmeyeceğini kanıtlamaz.

## Hata çıkışının sınırı

Seçilen parça **TPS22950YBHR**; TPS22950L değildir. Temel parça otomatik tekrar davranışına ve reverse-current-blocking özelliğine sahiptir. L varyantında latch-off vardır fakat RCB yoktur; aynı ayak izi diye birbirinin yerine kullanılamaz. RCB sıfır anlık ters akım garantisi değildir.

**Tablo 9-1'de akım sınırlanan çıkış kısa devresinde FLT=Hi-Z.** Pullup nedeniyle host bunu HIGH okuyabilir. FLT, power-good veya doğrudan bütün aşırı akımları bildiren alarm değildir. Sağlıklı gerilim doğrulaması için kullanılamaz. Ayrıca 5 µs current-limit response değeri tipiktir; kesin maksimum tepki süresi diye kullanılmadı. [TI TPS22950, s.6 ve s.15](https://www.ti.com/lit/ds/symlink/tps22950.pdf).

Kısa devrede otomatik tekrar/termal çevrim bilekte güvenli sıcaklık anlamına gelmez. Bağımsız gerilim izleme ve kalıcı kesme yolu, uygun akım ayarı ve sıcaklık/enerji doğrulaması hâlâ gerekir. Gerçek FLT/GPIO/ADC/PG bağlaması yoktur; hareket veya kamera gücü etkinleştirilmedi.

## Ayak izi ve native kontroller

TI PDF'sinin **4, 21, 22, 23. sayfaları** yerel olarak render edilip görsel incelendi. YBH0006-C02/4226594A: üst/land görünümünde A1 sol üst; 0,4 mm pitch, 0,20 mm bakır daire, 0,21 mm köşeleri yuvarlatılmış pasta karesi/R0,05. Maksimum gövde 0,726 × 1,126 × 0,4 mm. Maskenin radyal 0,025 mm büyümesi ve courtyard proje seçimidir; montajcı onayı yoktur.

Bu yeni IC daha alçaktır; ancak TXU0202 hâlâ 0,5 mm maksimum pakettedir. Lehimin ve montaj toleranslarının bütçesi bilinmeden önceki 0,49 mm batarya üstü bölgesine sığma iddiası yapılmaz.

- **ERC 0; geometri DRC 0; şematik–PCB uyumsuzluğu 0.** Buna karşılık **40 bağlantı eksik, iz/via yok**.
- 0,2 mm varsayılan net açıklığı korunur; yeni YBH içinde özel açıklık kuralı veya DRC muafiyeti kullanılmadı. Pad numaraları/koordinatları ve bütün net/pin işlevleri bağımsız kontrol edildi.
- 50 × 35 mm PCB yalnız inceleme sahnesidir; bilekliğin kartı değildir. J1701/J1702 temas rezervleri fiziksel soket/kablo seçimi değildir. Yeni 16 sabit elemanın courtyard toplamı 25,277 mm²; arayüz rezervleri ayrıca 35 mm². Önceki iyimser alan payında, yalnız 16 eleman çıkarıldığında 9,81672 mm² kalır; köprü/hareketli kart/gerçek bağlantılar hâlâ eksiktir. Tam sığma kanıtı değildir.

Üretici PDF'leri kaynak bağlantıları ve SHA kayıtlarıyla izlenir; teslim ZIP'ine katılmaz. Native proje yerel sembol/ayak izleriyle açılır. Kaynak üretim betiğini yeniden çalıştırmak için resmi PDF'ler `sources/` altında ayrıca gerekir; native ERC/DRC/netlist/audit replay için PDF gerekmez.

Batarya, servo ve kamera ana gövdede, hedef 47 × 41 × 9,85 mm ve toplam 60 g olarak korunur. Fiziksel sıkışma/kuvvet, tutunma/çevrim dayanımı, ergonomi, kütle, pil süresi ve nabız/SpO₂ doğruluğu henüz doğrulanmadı.
