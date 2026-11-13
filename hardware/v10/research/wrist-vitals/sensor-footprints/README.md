# Nabız ve SpO₂ çekirdek çipleri — WLP PCB incelemesi

[KiCad projesi](rehber-v16-health-sensors.kicad_pro) ve [kısmi PCB](rehber-v16-health-sensors.kicad_pcb): **341 şema referansı / 317 PCB ayak izi**. Önceki315 ayak izinin tam dosya nesneleri, pad ağları, yollar, via'lar ve zone tanımları korundu. Yeni U1501/U1502 x=262mm inceleme konumunda, kart/gövde sınırı dışındadır. **24 sağlık ayak izi eksik:**18 kondansatör,5 direnç ve kristal. Gerçek LED/fotodiyot/IMU henüz bu referans sayısına dahil değildir; tamamlanmış BOM değildir.

| Parça | Seçim | Fiziksel paket | PCB |
|---|---|---|---|
| Optik AFE U1501 | MAX86141ENP+ | N201A2+1;20WLP;0,4mm pitch |20 uç,Cu/pastaØ0,25mm |
| Algoritma işlemcisi U1502 | MAX32664GWEC+ | W161K1+1;16WLP;0,35mm pitch |16 uç,Cu/pastaØ0,20mm |

MAX32664C, bilekten nabız ve SpO₂ için MAX86141 SPI arayüzünü destekler. [Üretici Rev4 veri sayfası](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf), SPI WLP pin tablosu sayfa14–15 ve sipariş tablosu sayfa31 metinden kontrol edildi. Büyük GTGC TQFN yerine GWEC WLP seçildi.16 işlevsel pin/ağ eşleşmesi bağımsız beklenen tabloyla denetlendi. Eski NC/DNC, ikinciVSS/ikinciVDD veEP kaldırıldı; WLP'de EP yoktur. GND=B2,VDD=A3,VCORE=A4. C1511VDD ve C1513VCORE1uF korunur; C1512 ek1,8V bypass olarak bırakıldı. Reset/MFIO/hostI²C,PPG SPI/interrupt ve IMU CS/interrupt işlevleri korunur. [Pin dönüşümü](hub-pin-remap.json).

[Resmi WLP16 çizimi21-100241A](https://mds.analog.com/api/public/content/21-100241.pdf) yerelde render edilip görsel incelendi. E=1,572±0,025mm,D=1,554±0,025mm; yükseklik0,64±0,05mm, üst sınır **0,69mm**. PCB üst görünüşteA1 sol üsttedir; üreticinin alt görünüşü aynalanmadan kopyalanmadı. Tam azami gövde1,597×1,579mm kullanıldı; courtyard her yöne0,25mm proje payıdır.

[MAX86141 Rev5](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX86140-MAX86141.pdf) pin tablosu metinden kontrol edildi; D4 ikinci fotodiyot girişi olarak korundu. [Resmi WLP20 çizimi21-100134A](https://mds.analog.com/api/public/content/21-100134.pdf) yerelde görsel incelendi. E=2,048±0,025mm,D=1,848±0,025mm, yükseklik azami0,50mm. Azami2,073×1,873mm gövde kullanıldı.

Cu çapları [üreticinin WLP kılavuzu tablo1](https://www.analog.com/en/resources/technical-articles/waferlevel-packaging-wlp-and-its-applications.html) ile seçildi. Tablo2 aynı nominal pasta boylarını ve4mil stencil referansını verir; gerçek stencil/proses henüz seçilmedi. Yuvarlak1:1 pasta şekli ve radyal0,05mm maske açıklığı proje tercihidir. Native Cu aralıkları iki pakette de0,15mm; yalnız bu iki IC'nin kendi pad çiftlerine koşullu0,15mm kuralı eklendi. Eski kurallar dosyanın başında aynen korundu; global/track kuralları değişmedi. Kaçış yolları, mask kayması, stencil aktarımı, via/fabrika kabiliyeti ve montaj onayı yoktur. Kılavuzun ≤0,10mm iz girişi önerisi gelecekteki kaçış yönlendirmesine uygulanmalıdır; bu aşamada iz çizilmedi.

[Native kontrol](native-check.json) ve [KiCad raporu](rule-check-summary.json): **ERC0; DRC307;499 raporlanan bağlantısız öğe; parity yalnız24 eksik ayak izi.**499 bu raporun öğe sayısıdır, bütün bağlantı grafiği sayısı değildir. Görsel [gerçek pad poligonları](preview/pcb/sensor-land-detail.png) native PCB'den okunur; maske/pasta genişlemeleri uygulanır ve görüntü gözle incelenir.

İki ana veri sayfasının yerel PDF indirmesi HTTP/2 hatası/HTTP1.1 zaman aşımı nedeniyle tamamlanmadı; pin/sipariş tabloları resmi web aracının PDF metninden incelendi, bu sayfaların görsel kontrolü bekler. İki paket çizimi indirildi ve görsel incelendi. Üretici ürün arama kaydında görülen2571D PIN/ERRATA bildiriminin tam içeriği doğrulanmadı; satın alma/üretim öncesi kapsamı ve güncel errata kontrol edilmelidir. AlgorithmC SPI firmware/profilinin tedariki, optik yapılandırma/lisans ve gerçek ölçüm doğrulaması açıktır; yalnız parça seçimi çalışan sağlık ölçümü sağlamaz.

**Servo, kamera ve batarya ana gövdede kalır.**47×41×9,85mm kapalı gövde ve kordon/toka dahil≤60g hedefi korunur.0,69mm hub ve0,50mm AFE önceki0,49mm batarya üstü parça tahsisine sığmış sayılmaz.57,4g mekanik bütçe sağlık elektroniğini içermez. Tam PCB sığma/yollar, sensör protokolü, optik temas/pencere, doğru ölçüm, gerçek pil süresi, sıkışma güvenliği, kuvvet/tutma/dayanıklılık ve ergonomi tamamlanmadı.

Üretim sırası: önce `build_wrist_vitals_sensor_pcb.py`, ardından `check_wrist_vitals_sensor_pcb.py`, `audit_wrist_vitals_sensor_pcb.py`, `render_wrist_vitals_sensor_pcb.py`; yerel KiCad9 runtime/Python ortamı gereklidir. Girdiler önceki power-footprints aşamasıdır. İnceleme paketi üçüncü taraf PDF'lerin tamamını ve runtime/SDK'yı içermez; kaynak URL/hash ve inceleme kapsamı source-review.json içindedir. Önceki aşamalar değiştirilmedi.
