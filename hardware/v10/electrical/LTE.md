# LTE modem, eSIM ve açılış/kapanış sürücüsü

Ortak elektrik tasarımına **47 şema elemanı** eklendi: Quectel EG800Q-EU modem, ST4SIM-200M MFF2 eUICC adayı, UART ve durum hatları için iki seviye dönüştürücü, iki kontrol MOSFET'i, pasif elemanlar, anten bağlantısı ve dokuz servis pedi. Beş yeni KiCad sayfası `lte_modem`, `lte_level_shift`, `lte_key_reset`, `lte_esim`, `lte_service` adlarını taşır. Servis pedleri satın alınan parça değildir; şema ve PCB'de BOM dışı işaretlidir.

U601 ve U604 gerçek pedlerle L biçimli PCB içinde aday konumlara taşındı. Modem üst yüzde, eSIM alt yüzde 90° döndürülmüştür; gövdeler v10/v11 rezervleriyle eşleşir. Bu iki paketin tüm ped köşeleri kart sınırı içindedir. **Tüm devre yerleşmedi; yollar çizilmedi.** Destek parçaları ve antenlerin sığdığı kanıtlanmış değildir. 47 × 41 × 10,7 mm v10 ve son mesajdaki 9,85 mm v11 kasa çalışmaları bu elektrik projesini paylaşır.

## Besleme ve mantık seviyeleri

Modemin iki VBAT pini 42/43, düzenlenmiş ve anahtarlanan `LTE_3V8` hattına bağlıdır. Üretici 3,3–4,3 V ve en az 2 A kaynak ister; 4,35 V tam dolu hücre doğrudan bağlanmaz. Önceki güç sayfasındaki üç adet 47 µF kapasiteyi körlemesine çoğaltmadık. Bunlar nihai yerleşimde VBAT yakınında olmalı; DC bias altındaki etkin kapasite ve 2 A geçici yükte gerilim düşümü ölçülmelidir. Modem sayfasına yakına yerleştirilecek 100 nF, 33 pF ve 10 pF eklendi. In2.Cu ana koridoru 2 mm oldu; dar pin/via geçişlerinin uygunluğu, katman/ısı tasarımı ve üreticinin 4,7 V VRWM TVS önerisinin parça seçimi açık kalır. TVS'nin yalnız adı/VRWM değeri, modemi 4,3 V altında tuttuğunu kanıtlamaz.

U602 **TXU0202DTTR**: A tarafı MCU 3,3 V, B tarafı modemin 1,8 V `VDD_EXT` çıkışı. MCU TX, modem RX'e; modem TX, MCU RX'e gider. U603 **TXU0102DTTR** iki durum sinyalini 1,8 V A tarafından 3,3 V B tarafına çevirir. TI, OE'nin iki beslemeden biriyle sürülmesine izin verir. Her iki devrenin OE ucu `MODEM_IO_EN` ile denetlenir; çıkışlar güç yokken/izole durumda yüksek empedanslıdır. UART0 açılış mesajları modemden ayrılır. VDD_EXT'in 50 mA sınırı aşılmamalıdır.

Q601/Q602, açık drenajla PWRKEY ve RESET_N hatlarını aşağı çeker; modem uçlarına 3,3 V pull-up eklenmedi. Kontrol HIGH olduğunda modem ucu LOW olur. 330 Ω gate direnci, 47 kΩ yerel pulldown ve mevcut expander pulldown'ları reset sırasında komutları bırakır. RESET_N ve PWRKEY birlikte kullanılan donanım reset sırası ayrı bir işlemdir; yazılım bu sıralamayı henüz uygulamaz.

RTS/CTS/DTR bağlantısızdır. Bu taslakta donanım akış kontrolü ve DTR ile uyku yoktur; UART HAL ve sonraki AT yapılandırması akış kontrolünü kapatmalıdır. Enerji yönetimi şimdilik görevler arasında normal kapanışa dayanır. Yeniden şebekeye kayıt maliyeti ölçülmedi; sürekli erişilebilirlik veya uzun pil ömrü kanıtlanmadı.

## eSIM

ST DB4082 Rev 5'e göre MFF2 pinleri: **1 GND, 2 kullanılmayan SWIO, 3 I/O, 4/5 NC, 6 CLK, 7 RESET, 8 VCC**. SWIO açık bırakılır. SIM beslemesi yalnız modemin USIM_VDD çıkışından gelir; 3,3 V mantık hattıyla birleştirilmez. I/O'da 20 kΩ pull-up, üç sinyalde 0 Ω seri bağlantı ve 33 pF RF filtresi vardır.

**Besleme kapasitesi henüz onaylı değil.** ST, 100 nF + 1 µF önerirken Quectel USIM bypass için en fazla 1 µF belirtir. Taslak 100 nF + 680 nF, her biri %10 kullanır: nominal 0,78 µF, pozitif toleransta 0,858 µF; iz/parazit kapasitesi ayrıca vardır. Bu, ST önerisinden açık bir mühendislik sapmasıdır. Aktivasyon, 1,8/3 V geçişi, en fazla 5 V/µs besleme eğimi ve veri/clock kenarları onaylanmadan üretim kararı sayılamaz. ESD dizisi de henüz seçilmedi; üreticinin en fazla 15 pF hat kapasitesi sınırı seçim sırasında korunmalıdır.

ST4SIM-200M **SGP.02 M2M** çözümüdür. Kesin profilli sipariş kodu, bootstrap bağlantısı, SM-SR/provisioning ve Türkiye operatör kabulü bulunmuş değildir. Standart telefon eSIM QR koduyla çalışacağı varsayılmaz. IMEI modem kimliğidir; eUICC seçimi Türkiye'de IMEI kabulü sağlamaz. Bu çalışma kayıtlı/çalışır IMEI veya aktif abonelik içermez.

## Ayak izi ve servis

EG800Q'nun 109 pedi, Quectel V1.1 Şekil 2 üst görünüş pin haritası ile Şekil 36/37 ölçülerinden üretildi. Alt görünüş yatay aynalanır. İç yatay sıra ile yan sıra merkezleri arasındaki 0,05 mm fark korunur. Yan sıraların başlangıcı merkez simetrisinden çıkarılmıştır; bu çıkarım ve tüm land pattern, tedarikçi CAD'i ile karşılaştırılmadan üretim onayı sayılmaz. 27 bağımsız konum kontrol noktası, pad ölçüleri ve bütün GND/aktif/rezerv pin bağlantıları denetlendi. Courtyard, üreticinin aynı yüzde komşu bileşenler için önerdiği **3 mm** açıklığı içerir.

eSIM için 6 × 5 mm gövdeli, 1,27 mm aralıklı mühendislik pedleri vardır; üreticinin onaylı land pattern'i değildir. Merkez metal bölgeye GND pedi uydurulmadı; bileşen yüzünde bakır/iz/via yasak alanı bırakıldı. Stencil, merkez metalin montaj yöntemi, toleranslar ve kesin sipariş kodu hâlâ doğrulanmalı.

Dokuz servis noktası PWRKEY, RESET_N, debug RX/TX, USB VBUS, GND, USB D+/D− ve USB_BOOT içindir. USB veri servis bağlantıları normal üründe DNP olan 0 Ω dirençlerin arkasındadır. BOOT, 4,7 kΩ üzerinden sadece GND'ye çekilir; normal açılışta açık kalır. Debug UART 1,8 V'tur. USB VBUS yalnız uygun servis fikstüründen 3–5,25 V almalıdır. Fabrika fikstürü, ESD, 90 Ω USB çifti, LTE anteni ve koaksiyel bağlantının mekanik uyumu tamamlanmadı.

## Yazılım ve doğrulama

`firmware/esp32/RehberV10/ModemLifecycle.h`, mevcut `ModemPower` ve `ControlExpander` sürücülerini birleştirir. Başlatma, kontrol genişleticisi hazırken açıkça istenir; UART izolasyonu altında UART0 115200 8N1 ve TX idle HIGH kurulur. Besleme hazır olduktan sonra en az 30 ms beklenir, PWRKEY en az 500 ms çekilir ve bırakılır. UART/status çeviricileri açılır. En az 10 saniye bekleyip iki STATUS=HIGH okumasından sonra yalnız **AT sorgusu deneme izni** verilir; modem yanıtı, SIM PIN/profil, kayıt, PDP, TLS veya OCR başarısı iddia edilmez.

Normal kapanış en az 650 ms PWRKEY darbesi, bırakmadan sonra en az 2 saniye ve iki STATUS=LOW okuması bekler; sonra arayüz ve besleme kapanır. Çevirici erken kapatılıp onun pulldown'u yanlışlıkla “modem kapandı” diye okunmaz. Başlatma/kapanış 30 saniyede tamamlanmazsa hata kilitlenir. Bu süreler uygulama politikasıdır, tüm şebekelerde başarı garantisi değildir. 100 ms'den uzun servis gecikmesi yeniden çalışmaya girildiğinde hata doğurur; durmuş işlemcinin yerine çalışmaz. `abort()` acil güç kesimidir ve normal kapanış sayılmaz. Donanım watchdog, I²C/UART sonlu çağrılar ve gerçek gerilim geri bildirimi hedefte gereklidir.

44 yeni host senaryosu; darbe süreleri, STATUS beklemeleri, tek düşük örnek, UART kurulum hatası, tüm aşamalarda I²C/ADC/kontrol kaybı, geç poll, acil kesme, sayaç taşması ve açık yeniden başlatmayı kapsar. Kamera güç sürücüsüyle birlikte yedi sürücüde toplam 361 host senaryosu vardır. ESP32 ADC/GPIO/I²C ve UART0 adaptörleri, yaşam döngüsü ve tek AT sorgusu hedefte derlendi; 32 ADC, 22 UART, 33 AT ve 67 SIM/EPS durum senaryosu geçti. `m/a/j/b/q/z` servis komutları eklendi. SIM hazır ve EPS kayıt durumları düzenli sorgulanır; güncelliği geçen olumlu sonuç kullanılmaz. PIN veya eSIM profili yazılmaz. `b` için APN/IPv4 context 1 yapılandırması ve IP doğrulaması eklendi; 82 PDP/APN senaryosu geçti. İlk akış kimlik doğrulamasız APN içindir; paket APN boşken bağlantı açmaz. APN modem belleğine kaydedilir. ADC eFuse kalibrasyonu kullanılır; 47 kΩ bölücünün monte kart kalibrasyonu değildir. Tam şebeke/PDP/TLS/OCR ve fiziksel modem çalışması tamamlanmadı. [Hedef komutları ve sınırlar](../../../firmware/esp32/RehberV10/TARGET.md#modem-güç-adc-ve-at-denemesi).

Kaynaklar: [Quectel EG800Q donanım V1.1](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf), [ST4SIM DB4082](https://www.st.com/resource/en/data_brief/st4sim-200m.pdf), [TI TXU0202](https://www.ti.com/lit/ds/symlink/txu0202.pdf), [TI TXU0102](https://www.ti.com/lit/ds/symlink/txu0102.pdf). [Devre kontrol raporu](reports/lte-connectivity.json), [host testi](../../../tests/app/modem_lifecycle_v10_test.cpp).


Modemin 24 GND pedi, F.Cu üzerindeki tek yerel dolgu adası ve 26 mevcut GND via ile iç referans düzlemine bağlandı. [Gerçek dolgu denetimi](reports/ground.json) ve [üst yüz görünüşü](preview/modem-ground.png) eklendi. Bu yalnız bakır sürekliliği kontrolüdür; RF empedansı, anten alanları, tam modem arayüzleri ve fiziksel çalışma henüz doğrulanmadı.


Anahtarlanmış modem beslemesinin R19/R20/C23 ölçüm ağı GPIO2'ye bağlandı. [ADC yerleşim raporu](reports/adc-layout.json), gerçek bakır sürekliliğini ve ideal 2,35 ms RC hesabını içerir. ADC_PRE/ADC_SYS bağlantıları henüz tamamlanmadı; fiziksel doğruluk, açılış sırası ve parazit bağışıklığı denenmedi.


## Besleme koruması incelemesi

[Quectel V1.1 bölüm 6.1/6.2](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf) VBAT çalışma üst sınırını 4,3 V, mutlak üst sınırını 5 V verir. 5 V normal çalışma hedefi değildir. Bölüm 3.4.3'teki 4,7 V VRWM TVS önerisi, bu iki sınırın otomatik olarak korunacağını göstermez.

Küçük [D4V7S1US2SLP-7B](https://www.diodes.com/datasheet/download/D4V7S1US2SLP.pdf) incelendi: 1,1 × 0,7 × 0,5 mm azami gövde, 4,7 V VRWM; 8/20 µs darbede 30 A için tipik 6 V sınırlama vardır. Garantili azami sınırlama değeri tabloda verilmez. Bu nedenle parça, modemi 5 V altında tuttuğu iddiasıyla seçilmedi. Veri sayfasının ilk sayfasındaki 5 V asgari kırılma özeti ile ikinci sayfadaki 4,8 V değeri arasındaki fark da kaydedildi.

Aktif kesme alternatifi olarak [TPS259474LRPWR](https://www.ti.com/lit/ds/symlink/tps25947.pdf) değerlendiriliyor; **mevcut U3 yerine takılabilecek eşdeğer parça değildir ve PCB'ye eklenmedi.** Nominal 2 × 2 mm paketlidir. OVLO tepki süresi yalnız tipik 1,2 µs olarak verilir; garantili azami süre yoktur. L son eki giriş aşırı gerilim hatasını kilitlemez: gerilim geri döndüğünde otomatik toparlanma davranışı ayrıca tasarlanmalıdır.

243 kΩ / 100 kΩ, başlangıçta %0,1 direnç varsayımıyla; eşik ve giriş kaçak akımı uç değerleri dahil hesaplanan kesme aralığı 4,028–4,225 V'tur. Sıcaklık katsayısı ve yaşlanma buna dahil değildir. 25/50/100 ppm/°C varsayımları için ayrı hassasiyet hesabı yapıldı; kesin direnç kodu seçilmedi. En iyimser bu başlangıç hesabında bile 4,3 V'a kalan yaklaşık 75 mV pay hızlı darbeler için küçük kalır. Örnek 47 µF etkin kapasite / 6 A net şarj akımı senaryosu bu payı yaklaşık 0,59 µs içinde tüketir; bunlar ölçülmüş kart değerleri değildir.

Entegrenin tablo koşullarındaki tipik açık durum akımı 428 µA'dır; sürekli açık tutmak aynı besleme hattından günde yaklaşık 10,3 mAh tüketim demektir. Bu değer batarya ömrü tahmini değildir. 45 mΩ üst direnç değeri kullanılarak 2 A için yaklaşık 90 mV düşüm ve 180 mW kayıp hesaplandı; kapalı kasada ısıl yeterlilik ölçülmedi.

**Karar:** TVS tek başına hassas aşırı gerilim koruması olarak onaylanmadı. Aktif kesme devresi için kesin tepki sınırı/darbe dalga şekli, etkin kapasite, geri açılma ve yerleşim doğrulanmadan mevcut güç zinciri değiştirilmedi. ADC yazılımının 50 ms çalışma aralığı hızlı darbe koruması değildir. [Girdi ve üretici kaynakları](../research/modem-protection-inputs.json) · [Tekrarlanabilir hesap](../research/modem-protection-screening.json).

## Daha küçük eSIM paketinin alan incelemesi

[ST4SIM-300M/WLCSP incelemesi](../research/compact-esim/README.md) ayrı tutulur. Aktif U604 hâlâ ST4SIM-200M/MFF2’dir. Yeni SGP.32 adayında bağlı footprint oluşturulmadı; pad yönü, 0,40 mm adım için üretilebilir kaçış, kullanılmayan/I²C uçları, profilli SKU ve Türkiye operatör uygunluğu doğrulanmalı. U604 için küçük alan kutusunun kazanımı, elektriksel veya üretim uyumluluğu değildir. Mevcut SIM kapasite sapması ayrıca açık kalır.


## Güncel yerleşim çalışması

[LTE beslemesi için yakınlık koşullu ayrı KiCad kopyası](../research/lte-bypass-packing/README.md): C15/C16/C17 ve C601/C602/C603 alt yüzde VBAT42/43 yakınında sabitlendi. Tasarım hedefleri sırasıyla en çok 2,5 / 1,6 mm XY ped merkez mesafesidir; üreticinin sayısal sınırları değildir. İşlemci U201 alt yüzde taşındı. 233 gerçek footprint içeride, 21 dışarıda; kamera besleme grupları korundu. Via/iz/toprak dönüşü ve etkin kapasite doğrulanmadı. Aktif elektrik kartı değiştirilmedi; bu inceleme üretim devresi değildir.
