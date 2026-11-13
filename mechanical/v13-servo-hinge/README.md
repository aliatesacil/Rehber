# Tabana bağlı, ayrılabilir tutuculu menteşe düzeltmesi

Servo **ana gövdede** kalır. Kapalı dış sınır **47 × 41 × 9,85 mm**; önceki kamera/taşıyıcı ve servo zarfları değiştirilmedi. Bu, pil veya 310 elektronik parçanın sığdığı bir montaj değildir.

![Nominal montaj sırası](preview/assembly-sequence.png)

## Düzeltilen gerçek CAD sorunu

Önceki `v12-servo-inside/stl/fixed.stl`, pozitif hacimli **iki ayrı parça** içeriyordu: ana kasa ve tabana/tavana bağlı olmayan sol yatak. Sol yatağın sınırı `[21,7;23,95;5,2] → [22,65;26,25;7,5] mm` idi. Yeni taban bağlantısı ve destek ayağıyla sabit kasa/yatak modeli **tek bağlı katı** olur. Sağ yatak da tabana bağlanır. Sağ taraftaki nominal eksenel boşluk **0,05 → 0,30 mm**; sol destek–sektör payı **0,50 mm** oldu. Bunlar tolerans veya esneme altında garanti edilen boşluklar değildir.

Kapalı iki deliğe uzun pimi sonradan sokmak mümkün olmadığından iki yatak **üstü açık alt yuva + ayrı üst tutucu** biçimine ayrıldı. Kamera taşıyıcısı önce 1,2 mm çap / 25,6 mm uzunluğundaki pime geçirilir. Bu grup, sabit üst kapak ve tutucular yokken kasaya yukarıdan indirilir; tutucular kılavuzlara yerleştirilir, ardından sabit üst kapak sabitlenir. Nominal düşey tutucu payı 0,15 mm, kılavuz payı 0,05 mm. Üst kapak **güvenli biçimde sabitlenirse** tutucular yukarıdan çıkamaz; üst kapak bağlantısının kuvveti henüz tasarlanıp ölçülmedi.

Pimin sol kör yüz payı 0,30 mm, sağ payı 0,27 mm. Sol tutucu arka yüzüne ayrılan düz duvar 0,25 mm; sağ kasa kör durdurucu yüzü 0,28 mm. İnce kılavuzlar, tutucular ve 0,6 mm sabit üst kapak üretim yöntemi/toleransı/dayanımı bakımından onaylanmadı. Ham geometry raporundaki tarihsel `thin_keeper_wall_min_mm=0.23` alanı üretim minimumu değildir; nihai kapsam `assembly-check.json` içindedir. Bütün parçaları tek STL'den basmayın: `closed_body.stl` montajı gösterir; ayrı imalat parçaları ayrıca verilir.

## Nominal geometri kanıtı ve sınırı

0–45° kamera/kapak hareketi için önceki hareketli zarf korunur. Trigonometrik uç değerlerle bu zarf kasa boşluğunda kalır; yeni yatak/tutucular X ekseninde, servo Y ekseninde ayrılır. 5° aralıklı hareket/kasa ve hareket/servo kesişimleri boş; pim/kasa, pim/tutucu ve tutucu/taban kesişimleri boş çıktı. Bunlar yalnızca rijit CAD parçalarıdır.

Çatı ve tutucular çıkarılmışken önceden pime geçirilmiş taşıyıcının **nominal düşey montaj yolu** incelendi. Pim alt yarım dairesi 0,7 mm yarıçaplı alt yuvaya, üst bölümü 1,4 mm genişlikte açık kanala sığar; hareketli taşıyıcı kasa kuyusunda kalır. 0 / 0,1 / 1 / 3 / 5 / 10 / 20 mm kaldırma kesişimleri de boş çıktı. Bu kanıt elektronik, kablo, körük, kavrama, imalat toleransı veya deformasyonu kapsamaz; gerçek montaj/sökme denemesi yapılmadı.

Sol destek için önerilen kart açıklığı `[19,6;23,3] → [22,4;26,9] mm`; iki yüzde bileşen yasağı gerekir. Eski batarya/PCB kesiti zaten bunu kapsar. Henüz seçilmemiş genişletilmiş PCB alternatifi bu deliği eklemelidir. Native KiCad kartına uygulanmadı. Eski batarya FPC projeksiyonu bu bölgeyi paylaşır; gerçek FPC yükseklik/yolu, yeni desteklerle birlikte doğrulanmalıdır. **Mevcut BAT/servo hacim çakışması ve 310 parçalı sabit PCB alan eksikliği çözülmedi.**

## Kütle

Sabit kasa + iki ayrı tutucu toplamında önceki modele göre **44,544185 mm³** polimer hacmi eklendi. [EOS PA2200](https://www.eos.info/polymer-solutions/polymer-materials/data-sheets/mds-pa-2200) katalog yoğunluğu 0,93 g/cm³ ile ek polimer tahmini **0,041426 g**. Uzayan pim için 8,0 g/cm³ **doğrulanmamış proje yoğunluk payıyla** ek tahmin **0,009924 g**; toplam nominal ek tahmin **0,051350 g**. Pim alaşımı/SKU'su seçilmedi. Katalog değerleri parçanın gerçek üretim yoğunluğu, mukavemeti veya çevrim ömrü değildir.

Önceki 56 g geliştirme bütçesi **56,1 g** olarak ayrıldı; toplam kordon/toka dahil en fazla 60 g sınırı korunur. Bu tartım sonucu değildir. Yeni desteklerin eski BAT hacmine girmesi, elektronik/batarya yerleşiminin ayrıca değişmesini gerektirir; bu geometri tek başına kullanılabilir cihaz değildir.

## Dinamik kamera FPC'si

Minco'nun 2024 rehberinin 6–7. basılı sayfaları görsel olarak incelendi. Üretici; dinamik bükümde tek iletken katman, dengeli nötr eksen ve statikten daha büyük oran önerir; **30:1 yalnızca örnektir, evrensel minimum veya çevrim garantisi değildir**. Takviyeli konektör ucu tekrar tekrar bükülmemelidir. [Üretici rehberi](https://www.minco.com/wp-content/uploads/Designing-a-Flex-Circuit-for-Flexibility.pdf).

`dynamic-flex-screen.json`, taban/üst kapak arasında 0,25 mm paylarla tam düşey U dönüşünü yalnızca gerekli çap açısından karşılaştırır. 0,10 mm varsayımsal stack bu örnek oranla geçebilir; 0,15 ve 0,30 mm örnekleri bu belirli boşluğa sığmaz. **Gerçek takviyesiz büküm bölgesi kalınlığı, dinamik FPC sipariş kodu ve tüm yol seçilmedi.** Konektör ucundaki 0,3 mm takviyeli ölçü, serbest büküm bölgesinin 0,3 mm olduğu anlamına gelmez. Bu hesap başka yatay/spiral kablo yollarını imkânsız ilan etmez.

Körük ve kuvvet sınırlayıcı kavrama hâlâ gerçek parça geometrisi değildir. Bütün hareketli açıklıklar, pimin uçları ve menteşe uçları koruma altında kalmalıdır; bu aşama sıkışma güvenliği, kuvvet veya dayanıklılık kanıtı değildir. Otomatik kapanma eklenmedi; mevcut firmware yalnız doğrulanmış profille hareket/çekim kabul eder.

## Dosyalar

- `rehber_servo_hinge.scad`: nominal kaynak, `angle=0..45`.
- `stl/base_assembly.stl`, `roof.stl`, `keeper_left.stl`, `keeper_right.stl`, `pin.stl`, `carrier.stl`: ayrı inceleme parçaları; imalata onaylı değildir.
- `stl/closed_body.stl`, `open_body.stl`: eski kamera/servo zarfıyla birleşik montaj görünüşü.
- `interface.json`: önerilen kart açıklığı ve montaj sınırları.
- `reports/hinge-geometry.json`: rijit CAD ve hacim kontrolleri.
- `hardware/v10/research/servo-hinge-retention/assembly-check.json`: nihai montaj/kütle/kapsam denetimi.

Yeni aşama dondurulduktan sonra üretici scriptleri aynı dizine yazmayın; yeni sürüme ilerleyin. Tam BOM, gerçek deri teması/konfor, ölçülmüş kütle, pim tutma kuvveti, kapak bağlantısı, körük/FPC/kavrama çevrimleri ve fiziksel çalışma doğrulanmalıdır.
