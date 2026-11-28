# Kristal ve GNSS yakınlık koşullarıyla tam parça listesi incelemesi

**Bu bir yönlendirilmemiş KiCad yerleşim çalışmasıdır; üretim kartı değildir.** Önceki 210/44 incelemesinde kristalin iki yük kondansatörü ve GNSS'in iki besleme kondansatörü dışarıdaydı. Ayrıca saat hattındaki seri L202, işlemci pininden uzaktaydı. Bu çalışma dört kondansatörü zorunlu yerleşime ekler ve yedi pin çifti için aynı yüz/yakınlık koşulu uygular.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Tam kart kontrolü](joint-placement/readback-check.json) · [Yeni pin kontrolleri](functional-check.json) · [Dışarıda kalanlar](remaining-parts.csv).

## Sonuç ve önceki yerleşimden farkı

Son kaydedilmiş sonuç **199 gerçek footprint içeride / 55 dışarıda**. Bütün 254 footprint, değerleri, pad geometrileri ve netleri korunur; içerideki 889 padin sınır kontrolü geçti. Önceki 210/44 modeli yeni yedi koşuldan yalnız birini sağlıyordu; dolayısıyla sayılar aynı kısıtlarla elde edilmiş değildir. Parça sayısının düşmesi gizlenmedi. Eksik parçalar BOM'dan silinmedi ve kasa sınırı büyütülmedi.

[İki yüzün görünüşü](joint-placement/preview.png) · [Son karttaki kristal/GNSS yakın görünüşü](functional-preview.png). Dışarıdaki 55 parça, 52 R/C ve üç gerçek arayüz footprint'inden oluşur.

Zorunlu girişler 53'ten 57'ye çıktı: C212/C213 ve C302/C303 artık serbest doldurma havuzunda değildir. Diğer 145 R/C de tam cihaz için gereklidir; algoritmadaki “optional”, yalnız bu kısmi incelemede dışarıda kalabilmelerini ifade eder. J2/J701/U604 hâlâ aday kutularıyla temsil edilir; gerçek elektrik footprint'leri dışarıda tutulur. J701'in kablo takma alanı küçültülmedi. Kamera kutusu önceki koşullu Seeed çizimine dayanır; yeni IADIY adayına otomatik çevrilmedi.

## Yeni koşulların kapsamı

[Espressif kristal yerleşim önerileri](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#crystal), seri elemanın işlemci tarafına, yük kondansatörlerinin kristal tarafına konmasını; saat hatlarında via kullanılmamasını ve kristal/saat pini arasında en az 2 mm açıklığı ister. Bu çalışmada açıklık için daha tutucu bir **iki footprint'in montaj sınırları arasında 2 mm** koşulu kullanıldı. Via, bakır ve toprak önerileri henüz uygulanmış değildir.

| Pin çifti | L1 üst sınırı |
|---|---:|
| U201:54 – L202:1 | 1,5 mm |
| L202:2 – Y201:1 | 6,0 mm |
| U201:53 – Y201:3 | 6,0 mm |
| Y201:1 – C212:1 | 1,5 mm |
| Y201:3 – C213:1 | 1,5 mm |
| U301:J4 – C302:1 | 1,5 mm |
| U301:B1 – C303:1 | 2,0 mm |

Bu yedi üst sınır **projenin yerleşim hedefidir**, üreticinin verdiği sayılar değildir. L1, pad merkezleri arasındaki `|Δx| + |Δy|` hesabıdır; gerçek iz uzunluğu veya empedans değildir. Hepsi alt yüzde, ilgili net üzerinde denetlenir. Çözücüde yuvarlama için 2 µm pay bırakılır; kaydedilen native KiCad padleri ayrıca gerçek koordinatlarla kontrol edilir. C212/C213'ün 15 pF değerleri değişmedi; kristal frekans ayarı yapılmadı. GNSS pin/net görevleri mevcut [elektrik tasarımından](../../electrical/design.json) gelir; besleme kalitesi ve açılış dalga biçimi ölçülmedi.

Önceki 30 güç çifti, 16 kamera çifti, altı LTE kondansatörü, karşı yüz RF/delik alanları, beş yükseklik/yüz ve iki motor çıkış koşulu korunur. Tam yükseklik, bütün bypass'lar, GNSS RTC/RF yerleşimi, kristalin güç bobinlerinden yalıtımı, toprak dönüşleri ve tüm bakır yollar hâlâ eksiktir. Aktif elektrik kartı ve mekanik CAD değiştirilmedi; taşınan parçalar eski CAD kutularıyla eşleşmiş sayılmaz.

## Arama ve doğrulama

[Problem](whole-board-cp/problem.json), native pad ofsetleri ve kaynak SHA-256 değerlerini içerir. İlk süre sınırlı aramalar sonuç veremedi. 100 µm ızgarada bazı yönleri sabitleyen arama yalnız o kısıtlı modeli olanaksız buldu; yönler serbest bırakılınca 57 zorunlu girişin tümü için çözüm bulundu. Buradaki `OPTIMAL`, sıfır amaçlı zorunlu yerleşim içindir; bütün parçalar için optimum veya fiziksel sığma kanıtı değildir. Ardından kalan R/C'ler eklendi ve birlikte iyileştirildi. [Arama kaydı](search-history.json) bu ayrımı korur.

Native dosya tekrar açılarak yeni yedi çift, kristal açıklığı, tam parça/net koruması ve mevcut güç/kamera/LTE koşulları kontrol edilir. Yanlış yüz, uzağa taşınmış GNSS kondansatörü ve kaldırılan kristal açıklığıyla bozulan üç geometri örneği denetleyici tarafından reddedildi. Bu kontroller fiziksel çalışma testi değildir.

Son aktarımda RF J202'nin merkezinde 1 nm `FromMM` yuvarlama farkı katı kontrolü durdurdu. Kontrol eşiği değiştirilmedi; kaydetme aşamasındaki µm → nm dönüşümü tam sayı yapıldı. Tekrar oluşturulan PCB'de RF alanları ve bütün kontroller geçti. Bu düzeltme fiziksel üretim toleransının 1 nm olduğu anlamına gelmez.

[Sekiz parçalık ayrı galeri](gallery/clock-gnss.kicad_pcb), başlangıç çözümünün pin yakınlıklarını incelemek içindir; tam kartla aynı son koordinatları kullanmaz. Galeride 246 parça kasıtlı olarak gösterilmez, ana tasarımdan çıkarılmaz. Galeri oluşturucunun ilk denemesinde KiCad Python nesne silme hatası giderildi; son native dosya yeniden açılıp sekiz parçanın pad/net/değerleri karşılaştırıldı.

Yeniden denetleme:

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_functional_placement.py
python3 scripts/hardware/check_v11_joint.py --compact-power --review-folder clock-gnss-placement
python3 scripts/hardware/check_v11_power_cells.py --compact-power --review-folder clock-gnss-placement
python3 scripts/hardware/check_v11_camera_cells.py --compact-power --review-folder clock-gnss-placement
python3 scripts/hardware/check_v11_lte_bypass.py --compact-power --review-folder clock-gnss-placement
python3 scripts/common/check_v11_refinement.py --baseline power-groups-refined --review-folder clock-gnss-placement
```

47 × 41 × 9,85 mm içinde tam devre, 60 g ve pil ömrü henüz doğrulanmış değildir.
