# Sabit ana kart / hareketli kamera ayrımı — v27 inceleme adayı

Kapalı gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik kordon ve toka dahil **≤60 g**. Batarya, servo ve kapalı kamera ana gövdede kalır. Bu sürüm tam sığma, güvenli hareket veya ağırlık onayı değildir; v26 ve önceki dondurulmuş çalışmalar korunur.

## Elektronik ayrımı

[Ana KiCad projesi](rehber-v27-split-camera-main.kicad_pro): v26'daki 384 referanstan eski kamera devresinin 46 referansı çıkarıldı. Bu işlevler [ayrı hareketli kamera kartında](../compact-moving-camera/rehber-compact-moving-camera.kicad_pro) korunur. Sabit kart **338**, hareketli kart **65**, toplam **403 PCB referansı**; gerçek kamera modülünün iç BOM'u bu sayıya dahil değildir. Kartlar aynı parça referanslarını paylaşmaz.

Kalan 338 footprint bloğu byte olarak, değerler/alanlar ve bütün kalan şema pin-net/fonksiyon/tip ilişkileri karşılaştırılarak korundu. Nabız/SpO₂ adayı MAX86141, MAX32664C, optikler ve LIS2DW12 dahil **44 sağlık referansı** aynı kaldı. Bu koruma çalışır veya klinik doğruluğu olan bir sağlık ölçümü anlamına gelmez. Eski native padlerin 1091'inde XML'den farklı/eksik fonksiyon-tip metadatası zaten vardı; bunlar sessizce doğrulanmış sayılmadı, aynen korundu. Yeni 26 host parçasında native metadata XML ile ayrıca karşılaştırılır.

İki kart yalnız J1702/J1801 dört hat portuyla eşleştirilir: 1 BRIDGE_3V3, 2 GND, 3 BRIDGE_UART_RX, 4 BRIDGE_UART_TX. Aynı adlı diğer CAM netleri **kart kapsamındadır**, kartlar arasında otomatik birleştirilmez. Gerçek kablo, dinamik FPC, kontak ve mating henüz nitelendirilmedi. Ana kartın eski IO-expander kamera komutları yüksüz kalır; hareketli kameraya yeniden bağlanmış sayılmaz. Firmware bu adımda değişmedi; kamera pin/rail/READ/OCR/TTS bağlamaları açıktır.

Native ERC **0 hata / 4 eski boşa çıkan global etiket uyarısı**, şema–PCB paritesi 0; DRC **189**, çizilmemiş bağlantı **868**. Eski 60 track/via nesnesi korundu: kamera parçalarının ayrılması **5 yeni açık uçlu track uyarısı** oluşturdu; bunlar raporda açıkça gösterilir. Bu geçiş adayında bakır temizliği/routing bitmedi. DRC sayısının düşmesi üretilebilirlik kanıtı değildir.

## Kapağın sürekli hareketi ile sabit kartın etkileşimi

[Hareket/boşluk raporu](sweep-check.json) ve [etkilenen parçalar CSV'si](window-relocation-review.csv), kapağın **0–45° bütün hareketi** için sabit PCB malzemesi düzlemine muhafazakâr bir izdüşüm çıkarır. Her 1° aralığında uç konumların YZ konveks zarfına `r × (1 − cos(0,5°))` sagitta payı eklenir. Böylece yalnız örnek açılardaki boşluklar güvenli kabul edilmez. 35.640 ara açı kontrolü matematiksel zarf uygulamasını ek olarak sınar. Bu, gerçek malzeme veya insan güvenliği doğrulaması değildir.

|L∞ rezerv boşluğu|Ana PCB içinde pencere zarfı|Pad kutusu etkilenen referans|Kalan malzeme|
|---|---:|---:|---|
|0 mm|204,4116 mm²|30|771,5274 mm² ana bölge + 0,0610 mm² küçük artık ada|
|0,05 mm|210,7695 mm²|31|764,7126 mm² ana bölge + 0,5179 mm² küçük artık ada|
|0,10 mm|288,6172 mm²|38|687,3828 mm², tek bölge|
|0,20 mm|292,1423 mm²|38|683,8577 mm², tek bölge|

İki bölgeli sonuçlar ana kartın iki büyük parçaya ayrıldığı anlamına gelmez: ikinci parçalar küçük, üretim için ayrıca temizlenmesi/değerlendirilmesi gereken adalardır. Boşluk değerleri kabul edilmiş güvenlik veya üretim toleransı değildir. Padlerin döndürülmüş gerçek şekli yerine native bounding box'ları kullanılır; bu nedenle liste inceleme için muhafazakârdır. Pencere gerçekten kesilecekse bu listeye göre yerleşim ve routing yeniden yapılmalıdır; rapor hiçbir parçayı otomatik silmez.

Sabit PCB'nin **976 mm²** native dış çizgisi değiştirilmedi. XY orijini −100/−100 mm taşınır; Z 2,15–2,75 mm eski mekanik varsayımıdır. Hareketli parçalar gerçek gövde modeli yerine önceki courtyard×yükseklik rezervlerini kullanır; PCB pahı yalnız pencere taramasında kutuya tamamlanarak fazladan muhafazakâr pay alınır. Kapalı konum için analitik **112,805565 mm³** kesişim, önceki native OpenSCAD pilotuyla 0,00001 mm³ içinde eşleşir. Bu aynı rezerv modelinin denetimidir, gerçek parçaların ölçümü değildir.

**209 sabit referansın courtyard'ı gövde dikdörtgeninin tamamen dışındadır.** Bunlar çizimden gizlenip sığmış sayılmaz. Görsel gövde bölgesini gösterir ve dışarıdaki sayıyı ayrıca yazar. Sağlık, host köprüsü ve diğer dışarıda duran devrelerin tam yerleşimi hâlâ gerekir. Kamera/taşıyıcı çakışması, kavrama/yoke/Hall, koruyucu film, FPC, bağlantı elemanları ve bütün parça–parça temasları bu pencere raporuyla çözülmez.

## Devam yönü ve yeniden üretim

Doğrudan pencere kesimi bu sürüme uygulanmadı. Etkilenen şarj/güç mantığı, servis, eSIM, haptik ve ses devreleri değerleri korunarak yeniden yerleştirilmeli; üretilebilir tek kart veya bağlı sabit kart bölgeleri, taşıyıcı desteği ve FPC birlikte tasarlanmalıdır. Tam sığma, kalınlık, ≤60 g, denge, tutma/kuvvet/sıkışma/dayanıklılık/ergonomi, pil ömrü ve gerçek HR/SpO₂ açık kalır.

`scripts/hardware/build_split_camera_main.py` native 338 referanslı projeyi oluşturur; `check_split_camera_main.py` bağımsız geri okur ve dört port/46 parçanın göçünü denetler. `screen_split_camera_sweep.py` Shapely/Pillow ortamında zarf, CSV ve görseli oluşturur. İnceleme paketi bunları ayrı kaynak ağacında ve tam ZIP çıkarımından tekrarlar. Eski hareketli kartın üreticisi bu pakette yeniden çalıştırılmaz; dondurulmuş native 65 referanslı proje girdi olarak kullanılır. KiCad 9.0.2 CLI/pcbnew, Python/Shapely/Pillow ve DejaVuSans fontu dış araç bağımlılıklarıdır.
