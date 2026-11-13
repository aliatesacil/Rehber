# v36 — gerçek ferrit kimliği ve yerel taban oyuğu

28 Ekim 2026. **İnceleme adayıdır; üretim, güvenli kullanım veya tam sığma onayı değildir.** [KiCad projesi](rehber-v36-ferrite-floor.kicad_pro), [PCB](rehber-v36-ferrite-floor.kicad_pcb), [şema](rehber-v36-ferrite-floor.kicad_sch), [seçili beş parça](selected-parts.csv).

Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve tokayla toplam hedef 60 g. Bu hedeflerin tamamı henüz doğrulanmadı. Firmware değişmedi.

## Parça kimlikleri

FB901 için **Murata BLM18SD220SN1D** aday kodu şema ve PCB alanlarına işlendi. BLM18SD220SN1 ailesi eski [radyo BOM'unda](../nrf9151-radio/bom.csv) vardı; sonraki şema/PCB alanlarında açık MPN kaybolmuştu. Genel değer ve footprint korunur: 22 Ω @100 MHz, 6 A, 8 mΩ; `RehberRadio:DK_BLM18`.

[Murata referansı](https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf), JENF243A_0003AM-01, bölüm 3/5, üst boyutları **1,75 × 0,95 × 0,95 mm** verir. Akım tablosu 85 °C'de 6 A ve 125 °C'de 3,5 A; DCR ilk sınırı 8 mΩ, referans testleri sonrası 13 mΩ'dur. Bunlar tüm PCB'nin akım taşıma veya ısınma onayı değildir. Üretici alanındaki indekslenmiş metin kontrol edildi; tam PDF indirmesi zaman aşımına uğradı. Yerel PDF, tedarikçi onayı veya sipariş/stok teyidi verilmez. [Kaynak ve sınırlar](manufacturer-evidence.json).

**C903, C934, C935 ve C904'ün PCB'de boş kalmış MPN/üretici/veri sayfası alanları da şemayla eşitlendi.** Bunların parça seçimi, değerleri, pad'leri ve konumları değişmedi. Native dosya yeniden yüklenerek beş parçanın alanları denetlendi; yalnızca şema BOM'unun doğru olmasıyla yetinilmedi. Üç adet 22 µF ve yakındaki 10 µF adayları, etkin kapasite ve besleme empedansı bakımından hâlâ onaylanmış değildir.

## Bulunan mekanik çakışma

FB901 [25,18; 7,40] mm merkezinde B yüzünde 90° durur. Üst gövde ölçüsü, ayrı ±0,04 mm proje XY payları, 0,15 mm proje lehim payı ve 1,96 mm kart altı datumu ile ferrit zarfının altı **Z=0,86 mm** olur. Bir bölümü RF cebinin solunda kalan 1,00 mm tabana girer: hesaplanan düşey giriş 0,14 mm, CAD hacmi 0,085827 mm³. Eski yerleşimde ferritin yüksekliği bilinmediği için bu temas kontrol edilmemişti.

[Yeni SCAD](../../../../mechanical/v31-ferrite-floor/ferrite_floor.scad) yalnızca ferritin altındaki polimerde yerel oyuk açar:

| Özellik | Aday ölçü |
|---|---|
| Oyuk XY sınırları | [24,50; 6,30]–[25,80; 8,50] mm |
| Oyuk tabanının Z değeri | 0,70 mm |
| İç köşe yarıçapı | 0,10 mm |
| Proje taban yüksekliği payı | ±0,04 mm |
| Koşullu düşey ferrit boşluğu | **0,12 mm** |
| Koşullu sol / Y oyuk boşluğu | 0,125 / 0,145 mm |
| Çıkarılan nominal polimer hacmi | yaklaşık 0,329 mm³; kütle ölçümü değildir |

Çelik arka plaka ve yapışma katmanının geometrileri korunur. Nominal kalan polimer kalınlığı 0,268 mm; taban ve arka recess için ayrı proje paylarıyla en küçük hesap **0,188 mm**. **Bu ince bölgenin üretimi, dayanımı, sürünmesi ve yalıtımı doğrulanmadı.** Oyuk, gövde boyutunu büyütmeden hacim açan bir adaydır; kuvvet veya darbe güvenliği çözümü sayılmaz. Montaj/kasa payları tedarikçi kabulü değildir.

![Yerel ferrit kesiti](preview/ferrite-floor-section.png)

Kesit Y=7,40 mm'dedir; model zarfını gösterir. Tablodaki 0,12 mm düşey değer, oyuk tabanının en yüksek proje durumu Z=0,74 mm içindir. Fotoğraf veya üretilmiş numune değildir.

## Doğrulama

[Native rapor](native-check.json), [hacim raporu](geometry-check.json), [arka yüz çizimi](preview/B-native-body.png).

- 297 ana kart referansı; sağlık ve hareketli kamera kartlarıyla toplam 407. Tüm parça pozları, pad UUID/ölçü/ağları ve tüm bakır/zone blokları korunur. Diğer 292 footprint bloğu aynıdır; beş parçanın kimlik alanları düzeltilir.
- Tüm XML pin ağları ve değerler aynı. 15 seçili sinyal bağlantısı ve 10 GND dönüşü CAD grafiğinde bağlı.
- ERC 0 hata / 4 devralınan uyarı; şema–PCB eşleşmesi 0. DRC 159; ihlal türü/nesne çifti çokluğu öncekiyle aynıdır. **729 çizilmemiş bağlantı kalır.**
- 10 hacim sorgusu: eski çakışma ve çıkarılan malzeme için iki pozitif hacim tanığı; nominal ve proje paylı kasa, RF, servo, batarya, sağlık, çelik/yapışma katmanları ve mevcut kapasitör/RF rezervleri için sekiz boş kesişim. Diğer parçaların azami yükseklikleri ve tam hareket bunların kapsamında değildir.

Pozitif STL hacimleri analitik sınırla 0,00002 mm³ tolerans içinde karşılaştırılır. Rapor hacmi, üçgen toplamının son basamak farklılıklarını taşımamak için 9 ondalıkla yazılır; bu sayı ölçüm hassasiyeti değildir.

Mevcut footprint'in üretici lehimleme önerileriyle ve gerçek montajla uygunluğu; akım altında ferrit empedansı/ısınması; etkin kapasitans, kaynak dönüştürücü ve toplam besleme geçici rejimi hâlâ açık. Native Edge.Cuts önceki kesimi korur. Kalan kart yerleşimi/yönlendirme, hareketli kablo, servo sıkışma güvenliği, dayanıklılık, gerçek kütle/pil süresi, gerçek HR/SpO₂ ve operatör/eSIM/IMEI kabulü tamamlanmadı. Hedef tamamlanmış değildir. Sonraki değişiklikler yeni türevde yapılmalıdır.
