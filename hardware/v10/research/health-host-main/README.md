# v28 — sağlık alt kartı karşı portu ve üç kartın devre ayrımı

[Ana KiCad projesi](rehber-v28-health-host-main.kicad_pro), **295 ana +45 sağlık +65 hareketli kamera =405 PCB referansı** olan yeni inceleme düzenidir. [Sağlık projesi](../under-battery-health/rehber-under-battery-health.kicad_pro) ve [hareketli kamera projesi](../compact-moving-camera/rehber-compact-moving-camera.kicad_pro) dondurulmuş girdilerdir. Kamera modülünün iç BOM'u, gerçek kablo/flex, kasa, bağlantı elemanları ve kordon bu PCB referans sayısına dahil değildir. Tam çalışan veya üretilmeye hazır bileklik teslimi değildir.

47 ×41 ×9,85mm kapalı gövde, tek24mm/55–145mm asimetrik kordon ve toka dahil≤60g hedefi korunur. Batarya, servo ve kapalı kamera ana gövdede kalır. Önceki projeler/firmware değiştirilmez; bu yeni türevde sağlık44 artık ana kartta tekrar bulunmaz.

## Yapılan gerçek devre değişikliği

Önceki338 referanslı ana kartın44 sağlık referansı, kendi45 referanslı cilt kartına ayrıldı. Kalan **294 ana footprint bloğu byte olarak aynı**, 1011 mevcut ana pin/net/fonksiyon/tip ilişkisi ve değer/alanlar aynı kaldı. Karşı16pad port **J1901** eklendi. Her J1901 pini, sağlık kartının aynı numaralı J1902 piniyle aynı nete bağlanır; GND/MCU_3V3 tekrarları dahil12 ayrı net vardır. [Pin tablosu](health-interface-pin-map.csv).

Native ana kart ERC **0 hata/4 eski boşa çıkan global etiket uyarısı**, şema–PCB paritesi0, **181 DRC** ve **750 çizilmemiş bağlantı** gösterir. 181 ihlalin tamamı önceki338 kartın raporundadır; yeni J1901 geometri ihlali0. Kameranın eski göçünden kalan5 açık uçlu bakır uyarısı temizlenmedi. Eski60 track/via nesnesinin bütün segment/via/arc tokenları korundu. Eski native pad metadatasının939'unda XML'den farklı/eksik fonksiyon-tip bilgisi vardır; bunlar düzeltilmiş sayılmadı, kaynakla aynı olduğu denetlendi. Yeni16 pad metadata ve netleri XML ile karşılaştırılır.

## Üç kartın bağlantı eşdeğerliği

[Bağımsız native denetim](native-check.json), önceki338 ana +65 kamera düzenini yeni295 ana +45 sağlık +65 kamera düzeniyle karşılaştırır. Aynı adlı netler kart kapsamındadır; yalnız açıkça belirtilen dört kamera bağlantısı ve16 sağlık bağlantısı birleştirilir. Yeni iki port referansı karşılaştırmadan ayrılınca, eski403 parçanın **1447 pin düğümü ve387 mantıksal net grubu aynı** kalır. Sağlık44'ün166 pin bağlantısı, sabit ana karttan cilt kartına geçişte korunur. Bu karşılaştırma portların gerçekten bağlandığı varsayımıyla bir **devre niyeti/topoloji** kanıtıdır; bakır routing, gerçek kablo, SI/PI, ADC hata bütçesi, geri dönüş yolu veya çalışan ölçüm değildir.

136 port mutasyonu ayrıca sınanır: farklı netler arasındaki113 pin değişimi ve10 tekil kontak kopması yakalanır. Aynı-net7 pin değişimi topoloji için eşdeğerdir. GND/3V3'ün çoklanmış6 kontağından birinin kopması topolojiyi değiştirmez; bu denetim onların akım paylaşımı, dönüş kalitesi veya temas güvenilirliğini kanıtlamaz. Kayıp kontakları fiziksel olarak algılayan bir donanım eklenmiş sayılmaz.

## J1901 için native gövde içi XY adayı

J1901 **B yüzünde**, gövde koordinatlarında courtyard kutusu **[34,9;3,1]–[43,25;4,95]mm** olacak şekilde yerleştirildi. Değişmeyen ana PCB dış çizgisinden0,60mm içeri, diğer B courtyard kutularından0,10mm pay ve önceki0,20mm kamera hareket rezervinden ek0,10mm uzaklık taramasıyla seçildi. Native KiCad kuralları/keepout'ları da port için yeni ihlal vermedi.

Bu XY sonucu portun gerçek montaj yüksekliği, barepad üzerindeki solder/flex, servo/modem/anten kutuları, batarya, kablo erişimi ve strain-relief ile birlikte sığdığını kanıtlamaz. J1901/J1902 gerçek soket veya akım derecesi onaylanmış kontak değildir. **Statik sağlık flex'i/kablo henüz çizilmedi.** Ana kartın açılması ve üretim için portların fiziksel bağlantısı ayrıca tasarlanmalıdır. Kamera dinamik FPC'si ayrı, çözülmemiş bir arayüz olarak kalır.

## Alan hesabı artık ne söylüyor?

[Kapasite raporu](capacity-check.json) bütün295 ana courtyard kutusunu yeniden sayar: eski1444,0447mm²'dan sağlık44'ün127,2446mm²'si ayrılıp yeni port15,4475mm²'si eklenince **1332,2476mm²** kalır. Önceki0–45° muhafazakâr kamera penceresi korunur; henüz kesilmez.

|Kamera pencere rezervi L∞|İki ana yüz için iyimser kullanılabilir alan|Talebe göre alan fazlası|
|---|---:|---:|
|0,00mm|1543,1768mm²|210,9292mm²|
|0,05mm|1530,4610mm²|198,2134mm²|
|0,10mm|1374,7655mm²|42,5179mm²|
|0,20mm|1367,7154mm²|35,4678mm²|

Pozitif alan sonucu yalnız önceki aynı-Z/courtyard-kutusu modelinin alan gerekli koşulunu artık elemediğini gösterir. **Tam parça yerleşimi değildir.** Bütün iki yüzü saymak iyimserdir; parça yükseklikleri, RF/anten gölgeleri, kenar ve routing boşlukları, bakır dönüşleri ve montaj için paylar ayrıca düşülmelidir.165 ana courtyard hâlâ gövde dikdörtgeninin tamamen dışındadır; haritada sayıları açıkça verilir. Eski294 ana parça taşınmadı, pencere kesilmedi. Kamera taşıyıcısı çakışması ve mekanik güvenlik soruları çözülmedi.

Sağlık alt kartının0,30mm PCB/yerel0,20mm metal taban/yükseltilmiş aynı19×28×7,1mm batarya katmanı hâlâ önceki **varsayımsal toleranslara bağlı adaydır**. Eski sağlık projesinin README'si, oluşturulduğu anda ana338'den44'ün henüz ayrılmadığını söyler; bu v28 türevi söz konusu devre ayrımını uygular, o dondurulmuş tarihsel dosyayı değiştirmez. İnce taban dayanımı, tutucular, optik bariyer/conta/kalibrasyon ve gerçek cilt basıncı nitelendirilmedi. Toplam405 PCB referansı fiziksel kütle hesabı değildir;≤60g, denge, pil ömrü, sıkışma güvenliği, tutma/dayanıklılık/ergonomi ve gerçek nabız/SpO₂ onayı yoktur.

## Yeniden üretim

`build_health_host_main.py` sağlık44'ü ayırır, karşı port şemasını ve native footprintini ekler; iki XY adayını port DRC'siyle kontrol eder. `check_health_host_main.py` bağımsız native/alan/pin/meta/topoloji/mutasyon karşılaştırmasıdır. `screen_health_host_main.py` yeni295 için kapasite ve port XY paylarını yeniden hesaplar, CSV ve görseli üretir. İnceleme paketi üç KiCad projesini içerir; ayrı kaynak ağacında ve tam ZIP çıkarımından **ana295 build/check/capacity** tekrarını çalıştırır. Dondurulmuş sağlık45/kamera65 üreticileri ve mekanik deneyleri bu yeni pakette yeniden çalıştırılmaz; girdileri ve önceki paket doğrulamaları korunur. KiCad9.0.2 CLI/pcbnew, Python/Shapely/Pillow ve DejaVuSans dış araç bağımlılıklarıdır.
