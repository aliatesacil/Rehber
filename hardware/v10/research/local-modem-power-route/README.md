# v32 — U3 yerel güç ve kontrol bağlantıları

[KiCad projesi](rehber-v32-local-modem-power.kicad_pro) ana295 parçanın konumunu, footprintini, değerini ve şematik bağlantılarını korur. Sağlık45 ve kamera65 ile toplam405 PCB referansı değişmez. Batarya/servo/kapalı kamera ana gövdede; 47 × 41 × 9,85 mm ve kordon/toka dahil60 g hedefleri korunur. Firmware değiştirilmedi.

U3 TPS22992’nin giriş-bias, giriş kapasitörü, çıkış kapasitörleri, ON, CT ve QOD yerel bağlantıları çizildi. **Sekiz sinyal çiftinin pad/iz/via grafiğinde bağlı olduğu** ayrıca doğrulandı. PRE_3V8 kaynağından gelen bütün hat, PG zinciri, FB901 filtresi ve U901 VDD’ye devam eden tam besleme yolu henüz tamamlanmadı. Bu, çalışan bir modem güç sistemi değildir.

Giriş bypass yolu3,722 mm, çıkış bypass yolu3,573 mm; izler0,25 mm genişliğinde. Bulk bağlantısı4,674 mm. ON7,316 mm, CT4,780 mm; kontrol izleri0,15 mm. QOD için iki kısa yüzey çıkışı ve iç katmanda dolanan güzergâh toplam yaklaşık11,88 mm’dir; son yerleşimde kısaltma ve elektriksel değerlendirme gerektirir. Bu uzunluklar kaynak/varış pinleri arasındaki oluşturulmuş yolların gerçek segment toplamlarıdır; bütün netin en kısa yol/optimum yerleşim iddiası değildir. [TI TPS22992 veri sayfası12.1](https://www.ti.com/lit/ds/symlink/tps22992.pdf) giriş/çıkış kapasitörlerinin yakın olmasını ve besleme/toprak bağlantılarının geniş tutulmasını önerir; yalnız bu CAD yolları parazitik/endüktif etki onayı vermez.

U3,C13,C18,C17,R12,C14 toprakları0,537–0,625 mm yerel yüzey yollarıyla mikrovia’lara bağlandı. In1.Cu’da bir GND alanı oluşturuldu. Sinyal açıklıkları nedeniyle bu alan ve eski RF alanının birleşimi iki ayrı bakır bileşeni içerir. **C18–C13 toprakları arasında1,138 mm yüzey köprüsü** bu bileşenleri elektriksel olarak bağlar. Bağımsız kontrolde gerçek KiCad dolguları native integer Boolean birleşimiyle ele alınır; delik/fracture anlamını bozan kayan noktalı polygon onarımı veya boşluk kapatma yapılmaz. Via annulusunun sekiz noktasından en az dördü aynı dolu bakır bileşeninde olmalıdır. Pad/iz/via grafiği bu bileşen düğümleriyle birleştirilince altı dönüşün de mevcut RF toprak via’sına ulaştığı gösterildi. **Tek ve kesintisiz bir toprak düzlemi iddiası yoktur; geri dönüş akımı/EMI/empedans yeterliliği kanıtlanmadı.**

16 yeni mikrovia F.Cu–In1.Cu arasında0,30 mm çap/0,10 mm deliktir. İki komşu katman kullanılır; yeni through-via veya istifli mikrovia yok. Mevcut KiCad kuralları değiştirilmedi, yeni muafiyet eklenmedi. **Laser delik, plating/fill/capping, kesin4katman0,40mm istif ve mekanik dayanıklılık üretici tarafından onaylanmadı.** PCB üzerindeki geçerli DRC, üretilebilirlik veya akım kapasitesi kabulü değildir.

362 yeni segment +16 mikrovia =378 bakır nesnesi ve bir yeni GND alanı eklendi. Eski60 bakır nesnesi ve295 footprint aynıdır. Eski beş zone’un outline, net, kural ve parametreleri korundu; dolguları yeniden hesaplandı. Yeni bakır için önerilen kesimli mekanik kartta en az0,50 mm kenar açıklığı denetlendi; segment/via minimumu yaklaşık1,174 mm, yeni zone sınırı ayrıca denetlendi. Native Edge.Cuts hâlâ eski tam konturdur; üretime uygun kesim ve mesnetler uygulanmadı.

**ERC0 hata/4 eski uyarı, şematik–PCB paritesi0. DRC159 eski ihlal; yeni ihlal çifti yok. Çizilmemiş bağlantı736, önceki750’den14 az.** Diğer yerleşim/gerçek maksimum parça yükseklikleri ve kalan bağlantılar açık. Ana kartı tamamen sığmış kabul etmek için bu kontrol yeterli değildir.

`preview/F-native-body.svg` ve `In1-native-body.svg` yalnız yerel12 ×9mm kırpımlardır; tam SVG ayrıca saklanır. Önceki mekanik kontroller yalnız aynı kalan parça konumları için tarihsel/koşullu kanıttır; yeni fiziksel test yapılmadı.

Akım, gerilim düşümü, DC-bias altında etkin kapasitans, başlangıç ve RF geçici yükleri, mikrovia bakır kalınlığı, sıcaklık, pil ömrü, kütle/denge ve tam sığma doğrulanmadı. Kapak sıkışma güvenliği, dayanıklılık/ergonomi, Türkiye operatörü/IMEI kabulü ve gerçek nabız/SpO₂ ölçümü de açık. Bu inceleme sürümüdür.

Tekrar üretim KiCad9/pcbnew, Python, NumPy, Shapely ve CairoSVG gerektirir; araç zinciri pakete dahil değildir. KiCad projeleri yerel footprint/sembol kütüphaneleriyle pakette bulunur.
