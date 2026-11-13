# v29 — ince ana PCB ve servo/kamera yükseklik denetimi

[KiCad ana proje](rehber-v29-thin-main.kicad_pro), **295 parçalı ana kartın0,40mm/altı bakır katmanlı inceleme adayıdır**. Sağlık45 ve kamera65 kartlarıyla devre düzeni405 PCB referansı olarak kalır. Kapalı47 ×41 ×9,85mm, tek24mm/55–145mm asimetrik kordon ve toka dahil≤60g; batarya, servo ve kapalı kamera ana gövdede koşulları korunur. Bu kalınlık üreticiyle onaylanmadı ve ürün olarak seçilmiş değildir.

## Native değişiklik ve korunumu

Önceki v28'e göre PCB dosyasında yalnız `general/thickness`0,60→0,40mm ve yeni açık katman tanımı değişir. **Diğer bütün PCB tokenları**,295 footprint, pin/net/fonksiyon/tip ilişkileri ve değer/alanlar korunur; eski60 bakır nesnesi taşınmaz. Şemanın1027 pin düğümü aynıdır; native pad netleriyle eşleşir. Önceki939 eksik/farklı native fonksiyon-tip metadatası aynen kalır; bunlar doğru metadata olarak onaylanmaz. ERC0 hata/4 eski boşa çıkan global etiket uyarısı, parite0,181 eski DRC ve750 çizilmemiş bağlantı kalır. Beş açık uçlu eski kamera bakırı temizlenmiş sayılmaz. Yeni routing veya parça yüzü/konumu değişikliği yapılmadı; firmware değişmedi.

[Katman önerisi](stackup-proposal.json): dış bakırlar35µm, dört iç bakır18µm, beş dielektrik47,6µm ve iki maske10µm. Toplam nominal0,400mm; bakır+yalıtkan toplamı0,380mm'dir. Native dosya bu13 fiziksel katmanı içerir. Bu ölçülerin toplamının tutması üretim, tolerans veya gerçek bitmiş dış kalınlık garantisi değildir. Malzeme sınıfı/Dk/kayıp tanjantı bilinmiyor; kontrollü empedans, via prosesi, akım kapasitesi ve termal davranış nitelendirilmedi. İç bakır ve katman aralıkları yeniden tanımlandığı için eski elektriksel/üretim kabulü taşınmaz. Kasa desteği, bükülme/darbe ve menteşe yüklerinin PCB'ye aktarılmaması ayrıca tasarlanmalı; inceltme dayanıklılık onayı değildir.

[KiCad katman biçimi açıklaması](https://dev-docs.kicad.org/en/file-formats/sexpr-pcb/) ve [PCB Editor katman dokümanı](https://docs.kicad.org/master/en/pcbnew/pcbnew.html), dosya biçimi/araç davranışı içindir; bir PCB üreticisinin kabiliyet beyanı değildir.

## Alan hesabındaki eksik yükseklik

Önceki35,47mm² alan fazlası, iki yüzü de bütünüyle kullanılabilir sayıyordu. Mevcut servo rezervi[23,8;3,6;2,95]mm'de21,2 ×15 ×6,5mm'dir. Ana PCB'nin altı2,15mm datumunda tutulursa0,60mm kartın üstü2,75mm olur; servoya yalnız0,20mm kalır. Varsayılan0,10mm açıklık düşünce monte parça bütçesi **0,10mm**'dir. Bu yüzden servo altındaki F alanı bütün bileşenlere boşmuş gibi sayılamaz.

İnce kartın nominal üstü2,55mm olur; aynı servo ve açıklıkta monte parça bütçesi **0,30mm**. Üretici garantisi olmayan+0,04mm proje kalınlık duyarlılığında üst2,59mm ve bütçe **0,26mm** kalır. Bunlar parçanın gövdesi değil, lehim/standoff dahil bütün monte zarf içindir. Gerçek komponent maksimumu ve montaj toleransı ayrıca gerekir; yalnız0201 adıyla bir parçanın sığdığına karar verilmez.

[Bütün295 yükseklik satırı](all295-height-audit.csv) çıkarıldı.57 referansın yalnız eski modelden alınan, hâlâ nitelendirilmemiş gövde yüksekliği taraması vardır; **238 referansın kesin gövde/montaj maksimumu eksiktir**. CSV bütün parçalara bakıldığını gösterir, tam bir yükseklik onayı değildir. Eski model değeri yalnız değer ve footprint kimliği uyuşunca aktarılır; ayrıca nRF paket zarfı açıkça belirtilir. Şu an F yüzündeki nRF9151(U901), servo izdüşümünü keser.1,30mm paket+0,15mm lehim rezervi0,26–0,30mm'ye sığmaz; **modülün mevcut F yerleşimi çözülmedi**. Arka cebe B yüzü yönelimi, çevre parçalar ve via/ground fanout birlikte yeniden ele alınmalıdır.

## Hareketli kamerayla birlikte tekrar hesap

[Bağlı yükseklik/kapasite raporu](headroom-check.json), bütün0–45° harekete önceki1° konveks zarf+sagitta yöntemini uygular;53.460 ara açı kontrolü ek olarak çalışır. Ana PCB'nin alt datumunun2,15mm'de sabit olduğu varsayımı korunur.0,20mm L∞ hareket rezervi için hem nominal1,15mm J701 profili hem eski2,15mm **bilinmeyen yükseklik duyarlılığı** taranır.2,15mm bir üretici maksimumu değildir. PCB pahı yalnız muhafazakâr hacim taramasında kutuya tamamlanır.

|Ana PCB varsayımı|J701 taraması|Ana kart içinde hareket penceresi|Servo altında F monte zarfı|
|---|---|---:|---:|
|0,60mm önceki|1,15 veya2,15mm|292,1423mm²|0,10mm|
|0,40mm nominal|1,15mm|225,8812mm²|0,30mm|
|0,40mm nominal|2,15mm bilinmeyen|226,7741mm²|0,30mm|
|0,44mm proje üst durumu|1,15mm|226,1312mm²|0,26mm|
|0,44mm proje üst durumu|2,15mm bilinmeyen|227,0154mm²|0,26mm|

Bu zarf değişimi ince kartın hareketli karttan daha aşağıda kalmasının etkisidir. Pencere henüz native ana karttan kesilmedi. Gerçek soket/FPC, mekanik taşıyıcı, Hall/yoke/kavrama/koruyucu ve bütün kasa temasları burada tamamlanmadı; örnek açı kontrolleri veya matematiksel zarf insan sıkışma güvenliği değildir.

Yüzlere göre bir alan gevşetmesi de yapıldı: B'de kalan tüm alan ve F'de servo dışındaki tüm alan sayılır. Daha da iyimser olarak bütün R/RN/TP ve altı çıplak arayüzün **259,0825mm²** courtyard talebi tamamen bedelsiz çıkarılır. Bu, bu parçaların gerçekten servo altına sığacağını iddia etmekten daha cömerttir; gerçek yükseklik/erişim/yüz/routing ihtiyaçlarını yok sayar. J1 şarj teması ve MHF4 RF soketleri bu muafiyete alınmaz. Diğer parçaların servo F bölgesinde bulunmadığı **bu koşullu rezerv modelinde**:

- Eski0,60mm kartta hâlâ23,3697mm² gerekli alan açığı kalır.
- 0,40mm nominal/2,15mm J701 durumunda aynı aşırı iyimser gevşetmenin107,3666mm² alan fazlası vardır.
- 0,44mm/2,15mm J701 durumunda106,8841mm² alan fazlası vardır.

Bu sonuçlar yalnız belirtilen rezerv/aynı-Z/courtyard-kutusu modeli içindir. Bütün piyasada veya bütün3D mimarilerde imkânsızlık kanıtı değildir. İnce kartta alan gevşetmesinin elenmemesi bir koordinat yerleşimi, gerçek katman prosesi, RF/empedans, montaj veya dayanıklılık kanıtı değildir.165 ana courtyard hâlâ gövde dışında;295 konum aynı kaldı. Sağlık alt kartı ve statik sağlık bağlantısı, kamera dinamik FPC'si ve gerçek kapak hareketi hâlâ açık işlerdir.

PCB'yi yalnız aşağı indirme alternatifi de not edilir: aynı0,60mm kartı alt1,90mm'ye indirmek,1,45mm nRF+lehim rezervi ve0,37mm RF cep yalıtımıyla altta0,08mm bırakır; varsayılan0,10mm payı geçmez. Alt1,92mm nominalde tam0,10mm verir; üretim/tolerans onayı yoktur. Yükseklik payı bir bölgeden başka bölgeye ücretsiz taşınmaz. [AFRC üretici sayfasındaki6mm metin](https://cn.hk-afrc.com/products/afrc-d1015pro-large-stroke-15g-super-micro-digital-linear-servo) yerine önceki6,5mm ihtiyatlı tarama korunur; üretici çizimiyle metin uyuşmazlığı çözülmedi. Alternatif servo veya mantık paketi bu sürümde seçilmedi.

## Teslim ve açık hedefler

KiCad dosyası ince kartı görmeye ve katman önerisini incelemeye yarar; üretimlik PCB değildir.≤60g, denge, uzun pil ömrü, rijitlik/retansiyon/darbe/ter ömrü, ergonomi, güvenli kuvvet/tutma/sıkışma ve gerçek nabız/SpO₂ ölçümü henüz doğrulanmadı. Batarya/servo/kamera ana gövdede koşulu değişmedi; kordona batarya alınmadı.

`build_thin_fixed_main.py`, `check_thin_fixed_main.py`, `screen_thin_fixed_headroom.py` yeni dosyaları/bağımsız native karşılaştırmayı/bağlı rezerv analizini üretir. Paket ayrı kaynak ve ZIP'ten bunları tekrarlar; önceki sağlık45/kamera65 üreticileri yeniden çalıştırılmaz. Araçlar KiCad9.0.2 CLI/pcbnew, Python/Shapely/Pillow ve DejaVuSans'tır; araç/font dış bağımlılıktır. Önceki dondurulmuş projeler değiştirilmedi.
