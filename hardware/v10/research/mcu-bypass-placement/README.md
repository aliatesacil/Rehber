# MCU besleme kondansatörlerinin zorunlu yerleşimi

**İşlemci ve yedi kondansatörün ayrı KiCad yerleşimi doğrulandı; bu koşulları sağlayan bütün kart henüz doğrulanmadı.** Önceki 205/49 ve sonraki 206/48 yerleşimleri yeni dokuz MCU yakınlık koşulunun hiçbirini birlikte karşılamıyordu. Parça sayısı tek başına uygun devre yerleşimi anlamına gelmez.

[8 parçalık KiCad projesi](gallery/mcu-bypass.kicad_pro) · [PCB](gallery/mcu-bypass.kicad_pcb) · [Görünüş](gallery/mcu-preview.png) · [Native kontrol](gallery/functional-check.json) · [Tam problem kontrolü](model-check.json).

## Eklenen koşullar

[Espressif güç yerleşimi kılavuzu](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#power-supply), besleme pinlerinde yerel kondansatörler ve kısa toprak dönüşleri önerir; RF beslemesi için yerel yüksek kapasite ve filtreleme de ele alınır. Aşağıdaki mesafeler üreticinin verdiği sınırlar değil, projenin yerleşim varsayımlarıdır.

| Pin → kondansatör | Proje L1 sınırı |
|---|---:|
| U201:20 → C202:1 | 1,5 mm |
| U201:46 → C203:1 | 1,5 mm |
| U201:55 → C204:1 | 1,5 mm |
| U201:56 → C205:1 | 1,5 mm |
| U201:2 ve U201:3 → C207:1 | her biri 1,5 mm |
| U201:29 → C208:1 | 1,5 mm |
| U201:2 ve U201:3 → C206:1 | her biri 3,0 mm |

L1, pad merkezleri arasındaki `|Δx| + |Δy|` toplamıdır; bakır yol uzunluğu değildir. Her çift aynı yüzde ve şemadaki doğru besleme netinde olmalıdır. Çözücü, yuvarlamaya karşı 2 µm pay bırakır. KiCad'e kaydedilen padler ayrıca gerçek koordinatlarıyla denetlenir. C206 mevcut ortak RF yüksek kapasite adayıdır; besleme topolojisi, etkin kapasite, RF filtre değerleri ve gerçek akım döngüleri bu çalışmada onaylanmadı. Değerler ve footprint boyutları küçültülmedi.

Tam problemde yedi kondansatör artık zorunludur: **64 zorunlu giriş ve toplam 16 saat/GNSS/MCU pin çifti**. Önceki yedi çift ve kristal açıklığı, 30 güç çifti, 16 kamera çifti, altı LTE kondansatörü, RF/delik rezervleri ve bütün seçenek geometrileri korunur. 202 çözücü girişi bütün 254 native footprint envanterini temsil etmeye devam eder; gruplar ile gerçek parça sayısı aynı değildir.

## Ayrı grup neyi kanıtlar?

Galeride U201 ve C202/C203/C204/C205/C206/C207/C208 vardır. **Diğer 246 parça galeride gösterilmez; tam tasarımdan çıkarılmaz.** Sekiz native footprint'in değeri, pad konumu, boyutu, yönü ve netleri önceki dosyayla karşılaştırıldı. Dokuz pin çifti aynı yüz/yakınlık kontrolünden geçti; montaj sınırları çakışmıyor. Uzağa taşınmış C202, yanlış yüzlü C203 ve çıkarılmış C208 ile üç olumsuz kontrol reddedildi.

Galeri çözümündeki `OPTIMAL`, boş amaç fonksiyonlu sekiz parçalık alt problem içindir. En iyi bütün kart yerleşimi, üretim toleransı veya fiziksel çalışma kanıtı değildir. Galerinin saat devresiyle ve diğer parçalarla ortak sığması ayrıca çözülmelidir.

[Saat devresiyle birlikte sonraki aday](../mcu-bypass-vdda2/README.md), yalnız C204/C205 proje hedefini 2 mm yapar ve 12 parçalık native galeri sunar; tam kart değildir. Özgün 1,5 mm problemi burada korunur.

## Bütün kart aramaları

[Arama kaydı](search-history.json) süreleri, sabitlenen girişleri, ızgarayı ve sonuç kapsamını tutar. Önceki 205/49 başlangıcından yapılan dar bölge denemesi ve yalnız zorunlu parçaları içeren sabit komşulu deneme, **yalnız kendi sabitlemeleri altında** çözüm olmadığını gösterdi. 100 µm ızgaralı, konumları serbest tam zorunlu model de yalnız bu ızgara kapsamında `INFEASIBLE` döndü. Diğer süre sınırlı denemeler `UNKNOWN` döndüğünde uygunluk veya olanaksızlık kanıtı sayılmaz. Yeni koşulları geçmeyen eski PCB bu dosyanın yerine geçirilmedi.

Tam baskı devre, kalan bypass/RTC/RF devreleri, bütün bağlantı yolları, toprak dönüşleri, antenler, kamera/arayüz seçimi, kasa ile yükseklik eşleşmesi, 60 g ve pil süresi açık kalır. Aktif elektrik PCB'si, firmware ve mekanik CAD değiştirilmedi.

Yeniden denetleme:

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_mcu_model.py
python3 scripts/hardware/check_v11_mcu_gallery.py
python3 scripts/hardware/screen_v11_mcu_bypass.py
python3 scripts/hardware/screen_v11_mcu_bypass.py --baseline front-middle-placement
python3 scripts/hardware/preview_v11_mcu_bypass.py --gallery
```

`prepare_v11_mcu_bypass.py` tam problemi üretir; `seed_v11_mcu_bypass.py` dar/geniş komşulukları hazırlar. `prepare_v11_mcu_diagnostics.py essential|cluster|global` ek tanı girdilerini üretir veya kayıtlı baytlarla doğrular. `solve_v11_power_groups.py` aynı tam problemin farklı kapsamlarını çözmek için kullanılır. Süre sınırlı çok iş parçacıklı aramalar aynı sonucu yeniden üretmek zorunda değildir; kaydedilmiş çözüm ve SHA-256 değerleri denetim girdisidir.
