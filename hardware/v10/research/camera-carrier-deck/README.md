# Yeni kamera taşıyıcısı: ince plaka, üç PCB desteği ve açık koruyucu sorunu

[Taşıyıcı SCAD](../../../../mechanical/v37-camera-carrier-deck/camera_carrier_deck.scad), [katman çizimi](preview/deck-layout.png), [native parçalar ve31 sorgu](native-check.json), [gerçek PCB ile destek denetimi](mount-audit.json), [yeni kablo eğrisi](coil-profile.json).

**Bu aday kullanım/üretim için kabul edilmedi.** Taşıyıcının kart, kamera ve kablo çakışmaları giderildi; mevcut koruyucu zar yeni PCB ile çakışıyor ve bir bölümünün desteği azalıyor. Eski ana kartla çakışmalar bu çalışmada giderilmedi. El sıkışması, dayanıklılık ve60 g hedefi doğrulanmadı.

## Yapılan mekanik değişiklik

Eski polimer tabanın alt bölümü kaldırıldı;0,20 mm metal plaka,0,05 mm yalıtkan film ve bağ katmanlarıyla bir taşıyıcı adayı oluşturuldu. Malzeme sınıfı ve yapıştırıcı henüz seçilmedi. Üç adet1,2 mm çaplı yalıtkan ara parça ve PCB bağ diski için merkezler[31,8;28,8], [33,0;38,4], [44,0;28,8]mm'dir. Destek üçgeninin alanı58,56 mm². Bunlar delik veya vida değildir; bağ dayanımı/soyulma ve montaj yöntemi doğrulanmadı.

Gerçek KiCad dosyasından kart kenarı, bütün F pad kutuları ve F courtyard'lar yeniden okundu. Destek diskinin en yakın F courtyard boşluğu0,329 mm, F pad kutusu boşluğu0,735 mm; en küçük kart kenarı boşluğu0,350 mm. Bu kartta track/via ve matkap deliği yoktur. Gelecek routing ve parça değişikliklerinde destek yerleri yeniden denetlenmelidir.

Kamera referansının tamamı X'te−0,0625 mm merkezlendi. Yerel cepler, kullanılan üst gövde sınırına nominal0,10 mm yan boşluk bırakır; bazı polimer yan duvarlar0,1875 mm'ye iner. Bu ince kesit, montaj toleransı ve dayanımı onaylanmadı. Kamera varyantı, lens, FPC/temas yüzü/pin1, giriş derinliği, mandal erişimi, güç rail'i ve sensör modu hâlâ açık. Önceki OV3660 firmware'i etkinleştirilmedi.

Menteşe ekseni ve1,4 mm yarıçaplı çekirdekte eski/yeni polimer simetrik farkı native sorguda boş çıktı. Kablo geçişi1,55–3,33 mm yarıçaplı halkadır. Bu, menteşe çekirdeğini korur; tüm yük yolunun veya kalan ince duvarın sağlamlık kanıtı değildir. Ayrı cam, pin ve kam geometrileri korunur.

## Kablo ailesindeki değişiklik

28 mikrokoaksiyel/4 işlevsel net ve40 mm toplam kablo **bütçesi** korunur. Yeni nötr uç yarıçapları2,20/3,00 mm'dir; bunlar tüm eğrinin en küçük/en büyük yarıçapı değildir. Sabit uzunluğu sağlayan yumuşak radyal çıkıntıya izin verilir; polar radyal türev her yerde pozitif değildir. Açı parametresi monoton kalır ve olası komşu tur yaklaşımı ayrıca örneklenir.

93 örnek kapak açısında nötr uzunluk16,3599 mm, en küçük hesaplanan iç bükülme yarıçapı2,0451 mm; örneklenmiş yerel olmayan dal yüzey boşluğu en az0,5410 mm. Dış yüzeyin radyal üst taraması3,1697 mm; nominal portla0,1603 mm proje farkı kalır. Beş watertight kablo zarfı üretildi. Bunlar sürekli aralık, kablolar arası sürtünme, yorulma, gerçek tutucu veya malzeme onayı değildir. Önceki tek tel R2 mm katalog testi bu montajın çevrim ömrünü kanıtlamaz.

Kalan23,6401 mm yalnız iki uç için uzunluk bütçesidir. Gerçek uçlar/sonlandırma ve ana gövde içi karşı port çizilmedi; J1702 hâlâ gövde dışında. Önceki direnç hesabının40 mm varsayımı ve380 mA alt kaynak sınırı sorunu çözülmedi. Çalışan kablo bağlantısı iddia edilmez.

## Native kontrolün sonucu

Yedi malzeme grubu ve bir birleşik taşıyıcı mesh'i, toplam8 dosya olarak çıkarıldı. Polimer, metal, yalıtkan ve birleşik taşıyıcı kapalı, tutarlı yönlü ve tek kenar-bağlı hacimdir. Üç ara parça ve üç PCB bağ diski ayrı hacimlerdir. Birleşik mesh'in bağlantılı olması fiziksel yapışma veya yük dayanımı değildir.

31 sorgunun23'ü boş,4'ü pozitif rezerv çakışması,3'ü değerlendirilmemiş yüzey/non-manifold temas,1'i temas alanı için1 mm yüksekliğinde yardımcı hacimdir:

|Kontrol|Sonuç|
|---|---|
|Taşıyıcı–PCB;kapalı, planlanan yapışma yüzeyi hariç|Boş|
|Taşıyıcı–kablo;0/11,25/22,5/33,75/45°|Beşi boş|
|Taşıyıcı–sabit kasa;0/22,5/45°|Üçü boş|
|Taşıyıcı–kamera,kam,pin,servo/batarya;kapalı|Boş|
|Yeni taban parçaları–korunan cam|Boş; eski cam temasları kabul testi değildir|
|PCB+kamera–yeni kablo;beş açı|Beşi boş|
|Kamera–koruyucu zar;0/22,5/45°|Üçü boş|
|PCB–koruyucu zar;0/22,5/45°|0,262615 /0,127516 /1,884725 mm³ çakışma|
|Zar flanşının0,02 mm genişletilmiş tanığı–kaldırılan eski malzeme|0,131410 mm³; yerel destek kaybı tanığı|
|Taşıyıcı–zar;üç açı|Non-manifold/yüzey uyarısı; geçerli hacim sonucu veya geçer kararı yok|

PCB bağ disklerinin kart üst yüzeyiyle ortak düzlemi çakışma sayılmadı; ayrı native izdüşümde temas alanı3,3833 mm² çıktı. **Temas alanı yapışma kuvveti değildir.** Non-manifold zar çıktılarının sayısal mesh hacmi kullanılmadı; ilgili satırlarda volume null bırakıldı. Zar kesilerek veya sorgudan çıkarılarak geçer sonuç elde edilmedi.

Önceki taşıyıcı34,52 mm³ kart çakışması yerine bu nominal adayda kart/taşıyıcı çakışması yoktur. Ancak koruyucu, ana kart kesimi/yerleşimi, bütün routing ve gerçek mating tamamlanmadan bu taşıyıcı mevcut cihazın içine takılmış sayılmaz. Metal/yalıtkan/yapıştırıcı yoğunlukları seçilmedi; mount-audit yalnız hacim katsayılarını verir. Hacim azalmasından ağırlık kazancı çıkarılamaz.

Ana PCB, hareketli native PCB, sağlık kartı ve firmware değişmedi. Batarya, servo ve kapalı kamera ana gövdede;47 ×41 ×9,85 mm ve kordon/toka dahil60 g hedefleri korunur. Tam sığma, ağırlık/denge, güvenli kuvvet/kavrama, dayanıklılık/ergonomi, uzun pil, gerçek HR/SpO₂ ve Türkiye eSIM/IMEI kabulü açık. Fiziksel numune yok; hedef tamamlanmadı.

## Yeniden üretim

Küçük mekanik araştırma paketi, gerekli kaynak kapanımını ve denetim için kullanılan native hareketli PCB dosyasını içerir; tam KiCad projesi veya önceki paketlerin bütününü içermez. Tam hareketli proje front-socket-clearance-moving239 dosyalık paketinde kalır.

Kopyada yalnız bu çalışmanın review-manifest.json dosyası kaldırılıp `build_carrier_microcoax.py`, `build_camera_carrier_deck.py`, `check_camera_carrier_deck.py`, `audit_carrier_mounts.py`, `render_camera_carrier_deck.py` sırasıyla çalıştırılır. NumPy/trimesh/Shapely/CairoSVG, KiCad9 pcbnew ve OpenSCAD dış çalışma bağımlılıklarıdır. ZIP denetimi bu sırayı ayrı dizinde tekrarlar; iyi ve kötü sonuçlar birlikte korunur. STL dosyaları inceleme adaylarıdır, üretim onayı değildir.
