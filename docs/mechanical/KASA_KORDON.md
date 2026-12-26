# Su ve toz korumalı kasa ve kordon tasarımı

Güncel boyut ve montaj düzeltmeleri [v0.5 belgesinde](../versions/V05.md). Aşağıdaki ölçüler önceki v0.4 tasarımına aittir.

2 Ekim 2026. Mevcut v0.3 elektronik kartını içine alan **v0.4 mekanik mühendislik prototipi**. Su giriş yollarını kapatan bir tasarım geliştirildi; gerçek bir numune üzerinde su, toz, ter veya cilt testi yapılmadı. **IP67 bir tasarım hedefidir, ürünün kazanılmış derecesi değildir.** Güncel v84 gövdesinin IEC 60529 hesabı: [IP_HESABI.md](IP_HESABI.md) (ilk çizim IP40; contalar 15 Aralık 2026'da çizildi, çizildiği hâliyle üst sınır IP67, LED difüzörü bandı kural dışı).

[Parametrik OpenSCAD modeli](../../mechanical/v04/rehber_sealed.scad) · [STL parçaları](../../mechanical/v04/stl) · [Ölçüler ve arayüzler](../../mechanical/v04/interface.json) · [Geometri raporu](../../mechanical/v04/reports/geometry.json) · [Elektrik montaj değişiklikleri](../../hardware/v04/mechanical_harness.csv)

![Gövdenin gerçek CAD önizlemesi](../../mechanical/v04/preview/assembly.png)

## Görünüş ve boyut

Koyu gri, yuvarlatılmış gövde; tek kabartma noktalı turuncu READ ve iki noktalı koyu STOP düğmesi; üstte ayrı kamera penceresi. İki adet 24 mm değişebilir kordon ve sökülebilir yumuşak altlık tasarlandı. Farklı düğme biçimleri renk görmeye bağlı değildir.

Ana gövde 96 × 106 × 49 mm; kordon kulaklarıyla genişlik 116 mm, düğme ve altlıkla toplam yükseklik yaklaşık 54 mm. Mevcut ana PCB 70 × 80 mm, GPS kartı 50 × 50 mm'dir. Bunları küçük saat görseline gizlemek yerine gerçek hacimleri modele yerleştirdim. **Bu, günlük bileklik için büyük bir entegrasyon prototipidir.** Kart küçültme, ağırlık azaltma ve kol üzerinde basınç/denge denemesi tamamlanmadan son ergonomik tasarım sayılmaz. Kordon ayar hedefi 16–22 cm olarak alınmıştır; bu ölçüde oturuş doğrulanmadı. Hazır saat kordonlarının üretici bilek ölçüsü tablosu, bu büyük gövdeye doğrudan uygulanamaz.

GPS ana gövdenin içinde, anteni üst kapağa bakacak şekilde tutulur. Anten üzerinde nominal 6,2 mm hava boşluğu vardır. LTE anteni plastik yan duvar içinde ayrılmış hacme yerleşir; nihai anten şekli ve vücut üzerindeki RF performansı doğrulanmalıdır. GPS ve motor kabloları gövdeden dışarı çıkmaz.

## Su ve toz giriş yolları nasıl kapatılıyor

| Bölge | Tasarım |
|---|---|
| Kapak birleşimi | Kesintisiz, kalıplanmış 2 mm silikon conta; kanal 2,8 mm genişlik ve 1,5 mm derinlik. Sekiz vida conta hattının dışında. Sert durdurma yüzeyi conta ezilmesini sınırlar. |
| Kamera | 36 mm çap, 1,5 mm optik cam; ayrı 1,5 mm kesit conta ve vidalı baskı halkası. Dış halka görüş açıklığı 32 mm. |
| Düğmeler | Tek parça silikon diyafram; cilt tarafında hareketli mil deliği yok. İç flanş mekanik kelepçeyle sıkıştırılır. Takt anahtarlar içeridedir. |
| Hoparlör | 12 × 4 mm açıklık; iç yüzeyde kesintisiz yapıştırılan, en az 20 × 12 mm alan ayrılmış akustik ePTFE membran. Dış ızgara yalnız mekanik koruyucudur. |
| Basınç dengeleme | Ayrı 3 mm açıklık ve 10 mm membran montaj alanı. Su geçirmezliği kanıtlanmış uygun ePTFE parça gereklidir; açık delik olarak bırakılmaz. |
| Şarj | Açık USB/pogo pin yerine gövde içinde Qi alıcı; alttaki kesintisiz plastik duvardan şarj. |
| Kordon ve vidalar | Kulak delikleri elektronik hacmine ulaşmaz. Kapak vidaları conta dışında ve kör deliklerde kalır. |

Membran için **GORE GAW348 akustik ailesi** başlangıç adayıdır. Üretici bu aileyi IP67 uygulamaları için listeler; kesim boyutu, yapıştırıcı, mesnet ve kasa tasarımı sonucu değiştirir. Modeldeki 20 × 12 mm alan, hazır katalog parçası sipariş ölçüsü değildir. Basınç dengeleme membranının kesin kodu ayrıca seçilmelidir. [GORE akustik membran belgesi](https://www.gore.com/sites/default/files/resources/pdf/2025-09/gore-acoustic-vents-portfolio-datasheet-en.pdf?xcmp=automotive-murl-us).

Conta hesabında kesit ve kanal toleransları birlikte dikkate alındı. Ana contada ±0,05 mm kesit/derinlik toleransıyla sıkıştırma %20,51–29,27; en kötü kanal doluluğu %82,77'dir. Kamera contasında bu değerler %21,23–28,57 ve yaklaşık %82,60'tır. Bu hesap malzeme yaşlanmasını, yüzey pürüzünü veya kapak eğilmesini kanıtlamaz. [Parker O-Ring Handbook](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf) statik yüzey contaları için sıkıştırma ve boş hacmin önemini açıklar.

Conta temas yüzeyleri CNC veya uygun kalıplama ile düzgün ve kesintisiz üretilmelidir. İlk çizim hedefi yüzey pürüzlülüğü Ra ≤1,6 µm; düzlemsellik ≤0,05 mm. Bunlar imalat hedefidir ve tedarikçiyle onaylanmalıdır. Standart FDM baskı yalnız boyut/oturuş denemesi içindir; katmanlı baskıyı kendiliğinden su geçirmez kabul etmiyoruz. STL'deki kapalı ağ kontrolü de yalnız sayısal katı geometrisini sınar.

## Tahriş riskini azaltan kordon seçenekleri

| Seçenek | Kanıtlanan özellik | Kullanım kararı |
|---|---|---|
| [BARTON Elite Silicone 24 mm](https://www.bartonwatchbands.com/products/black-elite-silicone) | Üretici yüksek çekme dayanımlı, 70 Shore A silikon; 316L toka ve hızlı değişim pimini belirtiyor. 24 mm genişlik seçeneği var. | Hazır prototip kordonu için ilk aday. Gövde genişliği nedeniyle standart uzunluk uyumu numuneyle ölçülmeli. Cilt testi belgesi bu sayfada yok. |
| [HORUS Carbon Grey FKM 24 mm](https://horusstraps.com/products/24mm-lug-width-fkm-rubber-strap-carbon-grey) | FKM; 24 mm kasa/22 mm toka, 124,4 ve 74,8 mm parçalar, metal takviyeli pim deliği ve 316L toka. | Dayanıklılık alternatifi. Üreticinin malzeme/dayanım anlatımı bağımsız kullanım testi değildir; bu gövde için fazla uzun olabilir. Cilt testi belgesi doğrulanmadı. |
| [WACKER SILPURAN 6000/40 A/B ile özel üretim](https://www.wacker.com/h/en-us/medias/SILPURAN-600040-AB-en-2024.06.16.pdf) | 40 Shore A LSR; üretici kürlenmiş numunelerde seçili ISO 10993 testlerini ve mekanik özellikleri yayımlıyor. | Özel kısa kordon, diyafram ve yumuşak altlık için öncelikli malzeme adayı. Hazır kordon değildir; kalıplama, doğru son kür ve nihai parça değerlendirmesi gerekir. |

Hiçbir seçeneği herkes için “kesinlikle tahriş etmez” diye nitelemiyorum. Üretici ham madde testleri, pigment/işlem/toka/yapıştırıcı içeren bitmiş kordonun testinin yerine geçmez. Tasarımda yuvarlatılmış kenarlar, dış tarafta kalan kapama donanımı, havalandırma kanalları ve sökülüp temizlenebilen altlık kullanıldı. Doğrudan cilt temasında çıplak baskı reçinesi veya kaplama boyası kullanılmayacak. Nikel hassasiyeti için 316L “nikelsiz” sayılmaz; belgeli metal dışı veya uygun titanyum kapama seçeneği değerlendirilmelidir.

Kordon CAD dosyası genel ölçü/kalıp başlangıcıdır; BARTON veya HORUS ürününün kopyası değildir. Kulak aralığı 24,2 mm, pim ucu deliği 1,1 mm olarak tasarlandı. Gerçek pim uçları ve kordon gözleri ölçülmeden bağlantı uyumu veya çekme dayanımı doğrulanmış değildir. İki kordonu sıkmak yerine gövdeyi dengeli taşıyacak ayar ve temas basıncı kontrol edilmelidir.

## Kapalı gövdede şarj ve elektrik montajı

[Adafruit 1901 Qi alıcı](https://www.adafruit.com/product/1901) 4,8–5,2 V / 500 mA olarak listeleniyor. Sayfa donanım revizyonlarının değiştiğini belirtiyor; modelde 48 × 32 × 2 mm rezerv var, alınan revizyon ölçülmelidir. Alıcının koruyucu ekranı korunur; bobin dışarıya, şarj tabanına bakar. Pilin altına çıplak bobin koyulmaz. Qi çıkışı **J5'e** bağlanır; pil doğrudan alıcıya bağlanmaz.

BQ24074 giriş sınırını yaklaşık 376 mA yapmak için v0.3 **R16 / CHG_ILIM** direnci 3,09 kΩ yerine 4,12 kΩ %1 olmalıdır. Bu değişiklik ve SW2/SW3 DNP durumu [v0.4 KiCad projesine](../../hardware/v04/rehber-v04.kicad_pro) işlendi. v0.3 sürümü korunur; yeni kart da henüz yönlendirilmiş değildir. Diğer iç kablolar [montaj listesinde](../../hardware/v04/mechanical_harness.csv). Mevcut firmware J5 gerilimini algıladığından şarj sırasında kamera/GPS kullanımını engeller. Isıl test tamamlanana kadar bilekte şarj planlanmaz. Üreticinin alıcı için verdiği çalışma sıcaklığı üst sınırı 40 °C olduğundan kapalı kasada alıcı ve pil sıcaklığı birlikte ölçülmelidir.

Kapaktaki READ ve STOP anahtarları ilgili GPIO/GND hatlarına kabloyla bağlanır; kart üzerindeki SW2/SW3 bu varyantta takılmaz. **Omron B3U-1000P** küçük üstten basılan anahtar adayıdır; aktüatör boşluğu gerçek anahtar ve taşıyıcıyla ayarlanmalıdır. [B3U veri sayfası](https://components.omron.com/us-en/system/files/2023-01/datasheet_pdf/A162-E1.pdf). Firmware güncellemesi ve SW1 ana güç anahtarına erişim servis kapağı açılarak yapılır; dışarıda açık servis portu yoktur. Kapağın açılması sonrasında conta tekrar kontrol edilir ve sızdırmazlık yeniden sınanır.

## Yapılan kontrol ve tamamlanma kapıları

OpenSCAD katıları STL'ye üretildi; kapalı ağ, pozitif hacim, nominal PCB sığması, GPS üst boşluğu ve conta toleransları otomatik kontrol ediliyor. Komut: `python3 scripts/mechanical/check_mechanical.py` (NumPy ve trimesh gerekir). Sayısal kontroller, tüm bileşenlerin üç boyutlu çarpışma analizi veya gerçek dayanım testi değildir.

| Kalan kapı | Tamamlandığını gösterecek kanıt |
|---|---|
| Kasa/kordon ergonomisi | Gerçek bilek çevresi, ağırlık ve temas basıncı; kullanıcıyla kısa kontrollü oturuş denemesi. Bu gövde küçültülmeden günlük kullanım onayı verilmez. |
| Parça uyumu | Satın alınan kamera modülü, pil, Qi revizyonu, hoparlör, membran, pim ve anahtar ölçümleri; aktüatör boşluğu ve kamera görüş alanı kontrolü. |
| Su ve toz | Önce enerjisiz boş muhafazada kaçak ön taraması; sonra nihai montaj üzerinde IEC 60529 kapsamındaki IP6X ve IPX7 deney raporu. IPX7 geçmesi su jeti, sıcak duş veya yüzme şartlarını ayrıca kanıtlamaz. |
| Uzun ömür | Kapak açma/kapama, düğme, kordon çekme/bükme ve düşme sonrasında aynı sızdırmazlık kontrolleri. Süre ve yükler kullanım hedefiyle belirlenmeli. |
| Cilt teması | Bitmiş malzeme/pigment/kapama kombinasyonunun cilt uyumluluğu değerlendirmesi; terli kullanım ve temizlik sonrası yüzey kontrolü. |
| İşlev ve ısı | Kapak/membran takılı halde anlaşılabilir ses, okunabilir fotoğraf, ayırt edilebilir sol/sağ titreşim, GNSS/LTE ve Qi/pil sıcaklık ölçümleri. |

[IEC 60529](https://webstore.iec.ch/en/publication/2452) muhafaza koruma derecelerini tanımlar. Bu kontroller yapılmadan IP67 etiketi, tahriş etmeme garantisi veya üretim onayı verilmez. Hedef bu açık işler nedeniyle tamamlanmış sayılmıyor.
