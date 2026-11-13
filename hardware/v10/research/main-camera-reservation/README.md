# Ana kartta kamera hareketi için native KiCad yasak bölgesi

[KiCad projesi](rehber-v39-camera-motion-reservation.kicad_pro) · [yerleşim çizimi](preview/main-motion-reservation.png) · [native F.Cu/Edge.Cuts SVG](preview/native-F-Cu.svg)

Bu aday, hareketli kamera ve taşıyıcı için gereken ana kart boşluğunu gerçek KiCad kural alanına aktarır. **Fiziksel kart kesimi ve mevcut yollar henüz değiştirilmedi; ana kartla önceki üç mekanik çakışma çözülmüş değildir.** Kural alanı üretilebilir bir PCB deliği oluşturmaz. Yerleşim düzeltildikten sonra Edge.Cuts, bakır dolguları ve bağlantı yolları birlikte yeniden tasarlanmalıdır.

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Hedef kapalı gövde 47 × 41 × 9,85 mm; tek asimetrik 24 mm kordon ve toka dahil en fazla 60 g. Bu hedefler ve ağırlık dengesi doğrulanmadı.

Hesap, önceki onaylanmamış parça yüksekliği rezervlerinden 65 prizmayı, hareketli kartın dış kutusunu, kameranın tüm üst profil kutusunu ve yeni taşıyıcının tam STL sınır kutusunu kullanır. Kart/kamera montajı önceki aşamadaki Y−0,65 mm konumundadır. Menteşe ekseni Y=25,1/Z=6,35 mm; hareket 0–45°. Ana kart alt konumu/kalınlığı için 1,96…2,54 mm proje zarfı, ayrıca 0,20 mm hareket açıklığı kullanılır. Bunlar gerçek parça, montaj veya üretim toleranslarının onayı değildir. Zar ve kablo bu taramada yoktur; önceki arayüz sorunları kapanmış sayılmaz.

Her 1° aralıkta uç konumların konveks zarfı, `rho × (1−cos(0,5°))` yay sapması ve açıklığın kare genişletmesiyle büyütülür; ana kartın tüm Z zarfıyla kesilir. Bu aralık sınırı modellenen kutular içindir. 0,5° aralıklı 91 pozda, toplam 6188 poz–prizma okuma kontrolü gerçek native kural poligonunun kapsamını ayrıca doğrular. Sonlu örnekleme tek başına sürekli hareket kanıtı olarak kullanılmadı.

Sürekli modelin ana kart üzerindeki izdüşümü 265,998877 mm². Kesilirse kopuk kalacak adalar da ayrılır ve serileştirme için 0,002 mm sayısal pay eklenir; bu pay üretim toleransı değildir. Native kuralın kart içindeki alanı 320,237252 mm²; tek bağlı kalan aday alan 655,762748 mm². **Bu alan bir parça yerleşim kapasitesi değildir:** ince kollar, kenar açıklığı, minimum köprü genişliği, rijitlik, mesnetler ve bakır yönlendirme henüz doğrulanmadı.

Yeni `CAMERA_MOTION_MAIN_SLAB_1p96_2p54_NOT_A_PHYSICAL_CUT` kuralı F.Cu, In1.Cu, In2.Cu ve B.Cu katmanlarında footprint, pad, iz, via ve bakır dolgusunu yasaklar. Eski native PCB'nin bütün nesneleri, 297 parçası, 794 iz/via öğesi, bakır dolguları, ağ kimlikleri ve Edge.Cuts'ı aynen korunur. Netlist'te parça değerleri, özel alanlar ve pin işlevleri değişmez. Eski dolgular yeni kurala göre yenilenmedi; içlerinde kalan çakışmalar açık kanıt olarak korunur.

KiCad DRC yeni kuralla 195 ek kayıt üretir: 34 footprint, 80 pad, 79 iz/via ve iki dolgu alanı. Gövde veya pad ihlali üzerinden 35 farklı parça etkilenir. Toplam DRC 159'dan 354'e çıkar; önceki tüm ihlal kimlik çiftleri korunur. ERC 0 hata/4 eski uyarı, şema eşleşmesi 0. Native bağlantı grafiğinde önce/sonra 729 çizilmemiş bağlantı vardır; DRC JSON'undaki 499 bağlantı rapor grubu aynı ölçü değildir.

46 parçanın courtyard veya açıkça işaretli grafik kutusu XY taramasında rezervle örtüşür; bu tarama native DRC'nin 35 parçasıyla aynı metrik değildir. 165 parça merkezi halen native kart sınırı dışındadır. Çizim yalnız gövde yakın planını gösterir; native SVG tüm park edilmiş parçaları içerir. Hiçbiri yerleşmiş veya üretime hazır kabul edilmez.

Sıradaki iş, etkilenen parçaları ve gövde dışındaki parçaları gerçek yükseklikleriyle yerleştirmek; ardından native kesim/dolgular/yolları birlikte tamamlamaktır. Kamera/FPC eşleşmesi, gerçek besleme rayları, kuvvet ve sıkışma güvenliği, dayanım/yorulma, tüm kütle/pil süresi, gerçek nabız–SpO₂, OCR/yönlendirme ve Türkiye eSIM/IMEI/operatör kabulü açık kalır. Firmware ve sağlık/kamera kartları değiştirilmedi. Fiziksel numune testi yapılmadı.
