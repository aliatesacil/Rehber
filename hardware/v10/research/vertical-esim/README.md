# Dik eSIM kartı ve sabit esnek bağlantı — nominal yerleşim adayı

Aynı ST4SIM-200M/MFF2 ve altı pasifi, batarya ile servo arasındaki boşlukta dik duran **15 × 6 × 0,4 mm** karta taşıdım. Kasa tabanı oyulmadı. Kontrol edilen rezervlerde taban, batarya ve servo çakışması yok. **Bu, bütün ürünün sığması veya üretim/güvenlik onayı değildir.**

[Çizim](preview/vertical-esim-layout.png) · [Ana KiCad projesi](host/rehber-v41-esim-host.kicad_pro) · [eSIM KiCad projesi](card/rehber-vertical-esim.kicad_pro) · [Sabit flex KiCad projesi](flex/rehber-static-esim-flex.kicad_pro) · [OpenSCAD montaj incelemesi](../../../../mechanical/v40-vertical-esim/assembly_review.scad)

Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve toka dahil en fazla 60 g. Toplam ağırlık, denge, pil süresi ve gerçek montaj toleransları henüz doğrulanmadı.

## Devre ayrımı

U910, C933, C930, C931, C932, R923 ve C908 ana karttan çıkarılıp yan karta **bir kez** aktarıldı. Aynı parçaların iki kopyası sistem BOM'una sayılmadı. Değerler, footprint kimlikleri, özel alanlar, pin işlevleri ve ağ adları korundu. Orijinal 1466 pad UUID'si iki kartın birleşiminde bir kez bulunur; iki yeni bağlantı alanı 16 pad ekler. Ana kartın kalan bütün PCB nesneleri ve 794 bakır öğesi değişmez. Yazılım pin sözleşmesi değişmedi; yeni bir işlemci veya aktif yük eklenmedi.

Ana kart 291, eSIM kartı 8 referans içerir. Sağlık45 ve hareketli kamera65 ile işlevsel kartların toplamı409. Flex çizimindeki iki terminal tanımlayıcısı da sayılırsa native toplam411'dir. Bu sayılar tüm parçaların yerleşmiş olduğu anlamına gelmez.

J2001/J2002, 0,4 mm adımlı sekiz çıplak lehim alanıdır; onaylı bir konektör değildir. Pinler her iki kartta aynı numaraya bağlanır: 1=SIM_1V8,2=GND,3=ESIM_CLK,4=GND,5=ESIM_IO,6=GND,7=ESIM_RST,8=GND. Flex üzerinde sekiz hat bağımsızdır; tekrarlanan GND hatları kart uçlarında birleşir. Native hat bağlantısı ve katlanmış modelde pin sırasının ters dönmediği denetlendi. Yan karttaki güç bayrakları, kaynağın bu bağlantıdan geldiğini modeller; yeni bir gerçek besleme oluşturmaz.

## Native sonuçlar

Yan kart dört katman/0,4 mm olarak çizildi. Sinyal yolları0,15 mm, VCC/GND yolları0,20 mm; geçiş via'ları0,50/0,30 mm. Orijinal0,20 mm ağ açıklığı ve0,50 mm kart kenarı kuralı korunur; DRC muafiyeti eklenmedi. **ERC0,DRC0,şema eşleşmesi0 ve çizilmemiş bağlantı0.** Bu kontroller SIM zamanlaması, güç bütünlüğü, RF veya gerçek şebeke bağlantısını doğrulamaz.

**C932'nin2 numaralı GND pad'inde [0,775;5,125] mm konumlu via, lehim/pasta alanıyla örtüşür.** DRC'nin geçmesi bu üretim sürecini onaylamaz. Via dolgu/kapama ve lehim işlemi üreticiyle doğrulanmalıdır; onaylanmış proses yoktur. MFF2'nin eski mühendislik land/pasta geometrisi de üretici onaylı sayılmaz.

Ana kartta ERC0 hata/4 eski uyarı, şema eşleşmesi0, **DRC352 ve720 çizilmemiş bağlantı** kalır. J2001'den modem/seri dirençlere fiziksel yollar henüz çizilmedi.729→720 farkı, devrenin kartlar arasında ayrılmasını da içerir; dokuz yeni ana kart bağlantısının tamamlandığı diye yorumlanamaz. Eski ana kart dolguları yenilenmedi. Ana kartın hareket boşluğu henüz kesilmedi; önceki kamera–ana kart rezerv çakışmaları kapanmış değildir.

## Sabit flex ve mekanik model

Flex hedef malzeme zarfı yaklaşık5,863938 ×4 ×0,10 mm. KiCad iki katmanlı bir kapsayıcı kullanır; yalnız F.Cu'da bakır vardır, B boş. DRC0 ve çizilmemiş0; sekiz hat ayrı ayrı doğru iki terminale ulaşır. F.Mask açıklıkları flex coverlay/lehime göre üretici tarafından ayrıca değerlendirilmelidir. Gerçek malzeme, bakır kalınlığı ve yapıştırıcı yığını seçilmiş/onaylanmış değildir.

Dik PCB dönüşümü `global=[21,65+z;3,0+u;3,0+v]`. Kart/modül üstü Z=9,00 mm, nominal tutucu üstü9,15 mm. Tutucu eklerinin kasa kökünde Z=0,9…1,0 mm birleşmesi amaçlıdır; bu bölge istemsiz çakışma sorgusundan ayrılır. Üst tutucu parçaları, montaj yöntemi ve tutma kuvveti onaysızdır. Batarya şişmesi ve üretim toleransları için fiziksel uygunluk kanıtı yoktur.

Sabit bağlantı servo ile hareket etmez. Ana kart F düzlemi2,26/2,40/2,54 mm için aynı analitik malzeme uzunluğu korunur; montaj sırasında lap konumu değişir. En küçük örtüşme0,920089 mm; en küçük iç bükülme yarıçapı0,36 mm. Bunlar üretici tarafından kabul edilmiş bükülme veya gerinim değerleri değildir. Export edilen ağların küçük hacim farkları, sonlu çember dilimlemesi nedeniyle birebir malzeme korunumu kanıtı olarak kullanılmaz.

Sekiz rezerv kesişimi boş: dik modül–kasa, modül–servo/batarya/sağlık, modül–yakın native ana parçalar, üç flex montaj konumu–çevre, tutucu–parçalar ve kök bölgesi dışındaki tutucu–kasa. Yakın ana parçalar için5 mm yükseklik yalnız geniş proje ekranıdır; gerçek tüm yüksekliklerin onayı değildir. Host PCB düzlemiyle amaçlı lap teması çakışma diye sayılmaz. Beş dışa aktarım kapalı/tutarlı ağdır. Modellenen rijit kamera/PCB/taşıyıcı kutularının0–45° aralığı ile yeni modül arasında Y ekseninde en az3,68 mm ayrım hesaplandı; bu, zar katlanması veya kamera kablosunun gerçek host uçlarını doğrulamaz.

Montaj görüntüleyicisi0/22,5/45° için CSG olarak derlendi. Bu yalnız sahne/sözdizimi kontrolüdür. Kesilmemiş ana kart kırmızı görünür; tüm kalan ana parçalar3D'de modellenmiş değildir. Önceki başarısız yönlendirme ve konum denemeleri ilgili `router-attempts/`, `layout-attempts/` ve `mechanical-attempts/` dizinlerinde tarihsel kanıt olarak tutulur; onların eski kaynak hashleri son kök betiklerini tarif etmez. Denemelerin başarısızlığı genel bir yerleşim/yönlendirme imkânsızlığı iddiası değildir.

## Açık işler

Önce J2001–R920/R921/R922–modem bağlantılarını gerçek konum/yükseklik ve dönüş yollarıyla tamamlamak gerekiyor. Kalan ana parçalar, kart kesimi ve bütün bakır yollar henüz bitmedi. Yeni kart/flex/tutucu için gerçek malzeme, lehim, izolasyon, sabitleme, tolerans, kuvvet ve ömür doğrulamaları gerekiyor.

Firmware, Android, sağlık kartı ve hareketli kamera kartı değiştirilmedi. Parmak sıkışması, dayanıklılık, ergonomi,60 g, pil süresi, gerçek OCR/yönlendirme, nabız–SpO₂ ve Türkiye eSIM/IMEI/operatör kabulü tamamlanmış değildir. Fiziksel numune testi yoktur.

Paket denetimi sekiz betiği ZIP'ten yeniden çalıştırır; kaynak hashleri ve raporlar ile native pad/bakır geometrisi parmak izlerini karşılaştırır. Native dosya yazım sırası veya yeni bakır UUID sırasının birebir aynı olduğu iddia edilmez. Bu tekrar üretilebilirlik kontrolü üretim veya güvenlik onayı değildir. İnceleme dosyaları KiCad9'da açılabilir; yeniden üretim betikleri ayrıca bu çalışma ortamının KiCad/OpenSCAD/Python araçlarını gerektirir.
