# Küçük kontrol entegresi: yollar, bypass ve tam KiCad adayı

**47 × 41 × 9,85 mm / kordon ve toka dahil ≤60 g hedefi korunur.** Yeni PCAL6416AEX1Z, iki mevcut kondansatörüyle birlikte önceki 79 parçanın konumlarını koruyarak yerleşti. **82 parçalık tanı kartı DRC 0 / 212 açık bağlantı** aldı. Ayrı **tam 238 parçalı adayda ERC 0; 287 DRC bulgusu / 499 açık bağlantı** var. 156 parça hâlâ taslak konumda. Üretime hazır değildir.

[Tam KiCad projesi](full-candidate/rehber-v11-compact-io.kicad_pro), [tam PCB](full-candidate/rehber-v11-compact-io.kicad_pcb), [82 parçalık konum tanısı](compact-io-82.kicad_pcb), [görünüş](preview.png), [şema/pin ve alt yüz kontrolü](variant-check.json).

## Yapılan elektrik ve yerleşim değişikliği

TCA9539RTWR yerine **koşullu EX1 adayı** ayrı bir projeye alındı. Eski kart ve firmware değiştirilmedi. 26 şema dosyası ve 238 bileşen korunur. Yeni LGA'nın 24 padinde gerçek işlev eşlemesi kullanıldı: iki VDD, tek ADDR ve ayrı toprak; eski EP ve ikinci adres pini yoktur. Bu nedenle bağlı pin–ağ sayısı 771'den **770**'e iner. Şemadan yeniden alınan netlist, PCB'nin tüm 770 eşleşmesiyle aynıdır; diğer **237 parçanın pin–ağ eşlemeleri değişmez**.

C101 100 nF ve C102 1 µF korunur. Native montaj sınırları ve 2 µm sayısal payla üçlü grup **2,764 × 4,669 mm**'dir. Besleme pininden ilgili kondansatör pinine Manhattan mesafeleri **1,270 / 1,470 mm**; proje limiti 1,5 mm. Bu bir empedans, kapasite veya geçici rejim ölçümü değildir. Sekiz yüz/dönüş seçeneği native geometriden türetildi; tüm eski kart kenarı, anten, kamera ve karşı yüz rezervleri tutuldu. 183 girdili model 236 fiziksel üyeyi ve iki sabit parçayı, toplam 238 parçayı zorunlu tutar.

82 parçalık tanı kartında önceki 79 konum, nRF'nin 36 toprak via'sı ve iki dolu iç toprak bölgesi korunur. Üç yeni yerleştirilmiş parçanın yolları henüz çizilmedi. Tam adayda eski yerleşmiş 79 parçaya ek olarak bu üç konum aktarılır; diğer 156 parçanın taslak konumları korunur. Tam kartın 30 yeni / 6 kaldırılmış DRC bulgusu [ayrı delta raporundadır](full-drc-delta.json). Yeni bulgular U101/C101 ile henüz yerleşmemiş U706/C714/C716 etkileşimleridir; bastırılmadı.

## İç padlerden gerçek çıkış

[Üst yüz çıkış tanısı](compact-io-escape.kicad_pcb) ve gerçek adayın alt yüz/dönüşüne uygun [B.Cu–In4.Cu tanısı](compact-io-escape-back.kicad_pcb) ayrı devrelerdir. **21 atanmış padin tamamı bir yerel çıkış portuna bağlanır.** İçteki altı sinyal için **0,25 mm bakır / 0,10 mm lazer delik / 0,075 mm halka** mikrovia kullanılır; üretici çizimindeki 0,25 mm kare padin içine sığar. 0,10 mm yollar çizildi. Her iki kart **DRC 0 / 2 açık bağlantı** aldı; açık iki bağlantı, aynı besleme/toprak çiftlerinin henüz birbirine bağlanmamasıdır.

Native bağlantı grafiği her padden doğru ağdaki yollara, gerekiyorsa mikrovia ve dış çıkış via'sına, sonra port padine ulaşmayı denetler. Alt yüz için mikrovia çifti **In4.Cu–B.Cu** ve iç yollar In4.Cu olarak açıkça ayarlanıp yeniden okunur. Tanıdaki 21 port ve altı dış through-via ürün parçaları değildir. Çıkış tanısı tam PCB yolları veya anten referans düzlemi değildir; yeni entegreye ait mikrovia/yollar tam 238 parçalı karta henüz aktarılmadı.

Koşullu kurallar yalnız U101'in pad çiftlerine, altı adlandırılmış mikrovia grubuna ve bunların U101 padleriyle ilişkisine uygulanır. Diğer parçalar ve yolların 0,20 mm, kart kenarının 0,50 mm kuralı korunur. Beş native olumsuz deneme; istisnasız halka/çap ve açıklık kontrollerini, grubun içindeki through-via'yı, başka footprint'in padini ve yakın iki yolu reddetti. [Sonuç](rule-probes-check.json). `rule-probes/` içindeki kasıtlı hatalı kartlar üretim çıktıları değildir.

## Açık üretim ve yazılım işleri

Bu çıkış **doldurulmuş, düzleştirilmiş/kapatılmış mikrovia** ve uyumlu HDI yığını gerektirir. Kart nominal altı katman / 0,6 mm'dir; gerçek dielektrik/katman kalınlıkları henüz seçilmedi. 0,1 mm delik için dış katman dielektrik kalınlığı ve via derinliği üreticiyle doğrulanmalıdır. 0,08 mm maske köprüsü, delik kayıt toleransı, 0,075 mm halka, ENIG/lehime uygun yüzey, tüm RF referansları ve bu 0,6 mm kombinasyonunun üretim kabulü açık.

[JLCPCB'nin 7 Eylül 2026 güncellenen HDI açıklaması](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq), 0,1 mm lazer delik, doldurulup düzleştirilen blind via, en az 0,075 mm halka ve ≤1:1 kalınlık/delik oranı bildirir. Buradaki mikrovia delikleri arasındaki en küçük kenar mesafesi 0,30 mm'dir. Bunlar katalog süzgecidir; **bu kartın kabulü, teklifi veya siparişi yoktur**. Başka üreticinin 3 mil halkası 0,0762 mm eder; bu tasarımın 0,075 mm halkasını ona uygun diye yuvarlamadık.

**Mevcut firmware bu adaya uygun değildir.** IOX adresi artık 0x20 olur; mevcut controller/HAL 0x74 kullanır. Yeni Agile I/O başlangıç/audit/reset yazmaçları, kesme maskelemesi ve güvenli güç sıralaması birlikte uyarlanmalıdır. Eski firmware/binary/APK korunmuştur. Tüm kart araması 120 saniyede `UNKNOWN` aldı; bu sığmazlık kanıtı değildir. Kamera kablosu, antenler, tam yollar/katman yığını, fiziksel çalışma, ağırlık, pil ömrü ve Türkiye eSIM kabulü henüz doğrulanmadı.

Kaynaklar: [NXP EX1 veri sayfası](https://www.nxp.com/docs/en/data-sheet/PCAL6416A.pdf), [SOT1895-1 lehim alanı](https://www.nxp.com/docs/en/package-information/SOT1895-1.pdf), [KiCad 9 kural ve katman dokümantasyonu](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html). Önceki PDF kaynakları ve pin çizimi incelemesi korunmuştur.
