# REHBER — tam 248 parça ve STM32 besleme yerleşimi

Güncel hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **en fazla 60 g**. Dış kasa sınırları önceki CAD kontrolüne uydu; tam elektronik montaj, ağırlık, batarya ve pil ömrü henüz doğrulanmadı.

[Güncel tam KiCad projesi](full-linked-candidate/rehber-v11-u575-3v3.kicad_pro), [tam şema](full-linked-candidate/rehber-v11-u575-3v3.kicad_sch), [tam PCB](full-linked-candidate/rehber-v11-u575-3v3.kicad_pcb), [18 parçalık ayrı inceleme kartı](native-core/u575-core18.kicad_pro), [native kontrol](native-core-check.json). Projeyi kullanmak için tüm arşivi klasör yapısını koruyarak çıkarın; tablolar korunmuş ortak parça kütüphanelerine bağlanır.

![Native KiCad geometrisinden besleme/reset yerleşimi](preview/native-core18.png)

Tam devrede kamera, GPS/LTE nRF9151, eSIM, ses, iki titreşim motoru, güç denetimi, düğmeler ve Android USB servis devresi bulunur. Önceki ESP32/Nordic/Android yazılımı korunur; STM32’de çalışır yeni ARM firmware’i henüz yoktur. Görünen alt devre, bunları çıkarıp daha kolay bir ürün oluşturmaz; yalnız işlemcinin gerekli besleme düzenini incelemek için ayrı dosyadır.

Tam adayda **248 parça / 799 bağlı pin–ağ / 26 şema sayfası / ERC 0 / DRC 262 / 499 açık bağlantı** var. Tüm 248 fiziksel parçanın KiCad şema UUID yolu kontrol edildi. Yeni MCU, 14 kondansatör ve iki SWD test pedinde eksik olan **17 eşleştirme düzeltildi**. Geometri, değerler, pin–ağlar, önceki bakır yollar ve alanlar değişmedi. Önceki tam dosya korunur. Bu düzeltme şemadan PCB güncellemesinde gereken parça bağlarını sağlar; fiziksel sığma veya devrenin çalışması için kanıt değildir.

Yerleşim modelinde **193 girdi / 246 hareketli fiziksel parça + sabit hoparlör ve batarya bağlantısı** bulunur. Altı ESP RF/strap parçasının kaldırılması ve 16 yeni besleme/test parçası tam BOM ile aynı. Kamera/FPC, antenler, batarya FPC, servis desteği, kenar açıklığı ve RF/elektrik mesafeleri korunur. 173 diğer model girdisi tamamen aynı kalır. 140 native yön seçeneğinde **968 pad kutusu / 212 işlevsel pad koordinatı** bağımsız kontrol edildi.

İlk reset kondansatörü koordinat planı dört seçenek yerine sekiz pin konumu taşıyordu. Bu model bağımsız kontrolde reddedildi ve düzeltildi; önceki aramalar [invalid-trials](invalid-trials/) içinde açıkça geçersiz olarak saklanır. Sığma veya sığmazlık sonucu olarak kullanılmazlar.

MCU, 14 yeni kondansatör, mevcut bulk/bypass ve NRST kondansatöründen oluşan **18 fiziksel parçanın** geometrik yerleşimi bulundu. Arama penceresi **10,5 × 10,5 mm**; bulunan iki yüzlü montaj alanı yaklaşık **8,514 × 8,071 mm**. Bu en küçük alan kanıtı değildir: arama ilk geçerli örüntüde durur. Ayrı deney kartının kenarı çevresine 0,6 mm eklenerek **9,714 × 9,271 mm** yapılır. İlk sıkı kenar örneğinin üç gerçek 0,5 mm bakır–kart kenarı ihlali [negatif probda](negative-probes/tight-edge-drc.json) korunur; açıklık kuralı gevşetilmedi.

Native deney kartı **DRC 0 / 51 açık / 0 yol-via** aldı. 124 gerçek pad kutusu modelle eşleşti. 16 işlemci besleme/reset bağı ve bir bulk–bypass bağı, aynı net ve gerçek pad koordinatlarıyla kontrol edildi. Yeni bağıntılardaki **1,5 mm izdüşüm L1 sınırı proje varsayımıdır**; 2 µm model yuvarlama payı kullanılır. Karşı yüz bağlantısı, üretici yerleşim önerisiyle uyumludur; gerçek üç boyutlu bakır yol, via/katman yığını, toprak dönüş döngüsü ve parazitler henüz doğrulanmadı. Bu geometriyi doğrudan dolu tam kartın üzerine uygulamadık: diğer parçalarla çakışma ayrıca çözülmelidir.

Yeni çipin beslemesi 3,3 V / dahili LDO’dur. Kamera ve UART çeviricileri ile OE ve IOX kamera kumandası korunur. VDD11 kondansatörleri, tam sipariş kodu, etkin kapasite/DC bias, ±%20 tolerans, en az 10 V ve 3 MHz’de ESR <20 mΩ için doğrulanmış MPN/tedarik seçimi ister. Eski tam yükseklik raporu tarihsel girdidir; yeni 248 parçanın yükseklik, yığın ve montaj kontrolü tamamlanmadı. LDO’nun tüketimi ölçülmedi.

Tam 193 girdiyi hareket ettiren 180 saniyelik arama **UNKNOWN** kaldı. Bu sığmazlık kanıtı değildir. Ayrıca doğrulanan 18 parçayı sekiz döndürme/yüz seçeneğiyle birlikte hareket ettiren **176 girdili tam 248 parça dalı** hazırlanır. Bu dal tüm parça ve mekanik rezervleri korur, yalnız besleme düzeninin göreli konumlarını sabitler. Dalın tam araması da 180 saniyede **UNKNOWN** kaldı. Dalın başarısız olması serbest 193 girdili modeli dışlamaz. [Arama kayıtları](reports/) gerçek sonuçları içerir; hiçbir arama sonucu HDI, yollar veya üretim kabulü değildir.

Kaynak: [ST AN5373 yerleşim ve bypass önerileri](https://www.st.com/content/st_com/en/technical-documents/an5373-getting-started-with-stm32u5-mcu-hardware-development-stmicroelectronics_asset/chunk-007-topic-an5373-an5611-swd-pin-assigt.html). WLCSP90 pin/ayak bilgileri önceki [DS13737 Rev10 kaynak çalışmasından](../stm32u575-io-domain/README.md), devre ve MPN koşulları önceki [tam 3,3 V adayından](../stm32u575-3v3-candidate/README.md) alınır.

Tam kart yerleşimi/yolları, WLCSP HDI kaçışı ve üretici kabulü, ARM kamera/GNSS/OCR/ses/Android USB ve saat/uyku yazılımı, Türkiye eSIM/IMEI/operatör kabulü, fiziksel kasa/kordon, gerçek en fazla 60 g ve pil ömrü açık. Numune mevcut değil. **Hedef tamamlanmadı; üretime hazır kart veya çalışır STM32 bileklik iddiası yoktur.**
