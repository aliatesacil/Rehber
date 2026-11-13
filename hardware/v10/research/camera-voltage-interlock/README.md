# Düşük gerilimde UART kilidi — KiCad ve sınır incelemesi

**Yeni devre oluşturuldu; son tasarım olarak seçilmedi.** TPS3808G33 izleyici ve SN74LVC1G08 AND kapısıyla `OE = IO_REQUEST AND UV_OK` kuruldu. 24 referans / 74 numaralı bakır terminal; CT terminali bilinçli olarak bağlantısızdır. Güncel 358 parçalı ana kart, firmware ve mekanik parçalar değişmedi.

[KiCad projesi](rehber-camera-voltage-interlock.kicad_pro) · [Şematik](rehber-camera-voltage-interlock.kicad_sch) · [PCB](rehber-camera-voltage-interlock.kicad_pcb) · [Eşik/alan hesabı](threshold-area-screen.json)

## İşlev ve sınır

U1703'ün VDD'si sürekli MCU_3V3'te, SENSE pini anahtarlanan BRIDGE_3V3'tedir. RESET_N çıkışı burada **BRIDGE_UV_OK** adını taşır: yalnız düşük gerilim durumu için işarettir. CT açık bırakılarak üreticinin 12–28 ms toparlanma gecikmesi kullanılır. MR yüksek, EP/GND toprakta. [TI TPS3808 RevN, s.4,6,7](https://www.ti.com/lit/ds/symlink/tps3808.pdf).

Host'un isteği doğrudan TXU0202 OE'ye gitmez. U1704'ün çıkışı gerçek OE'yi sürer; UV_OK düşükse isteğin HIGH olması UART iznini açmaz. Bu Boolean işlev, parçalar geçerli besleme/lojik koşullarındayken geçerlidir. DPW paketinde **B=1, A=2**, GND=3, Y=4, VCC=5; başka paketlerin A/B sırası kopyalanmadı. [TI SN74LVC1G08 RevAA, s.3 ve DPW çizimi](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf).

Bu devre **kamera gücünü kalıcı kesmez**, yüksek gerilimi algılamaz ve servo için sıkışma durdurucusu değildir. Host GPIO/IRQ/firmware bağlaması henüz yoktur. UART'ın kapanması, daha önce yayımlanmış görüntünün anında geçersizleştiğini de kanıtlamaz; uygulama ray hatasında aktarım oturumunu ve görüntüyü ayrıca iptal etmelidir. Fiziksel kablo kopması veya uçtaki kamera rayı bu yerel ölçümle doğrudan izlenmez.

## Statik eşik hesabının gösterdikleri

G33 nominal 3,07 V; tam sıcaklık aralığı için **±1,5% maksimum hata** kullanıldı. Tipik ±0,5% en kötü durum yerine kullanılmadı:

| Hesap | Sonuç |
|---|---:|
| Düşen gerilim eşiği min / max | 3,02395 / 3,11605 V |
| En büyük toparlanma eşiği; histerezis max 2,5% | 3,19395125 V |
| Kameranın 3,0 V alt sınırına kalan yerel statik pay | 23,95 mV |
| 500 mA örneğinde bu payın güç+dönüş kablosu direnci karşılığı | 47,9 mΩ |

Bu paydan geçici düşümler, izleyici gecikmesi ve diğer hatalar henüz çıkarılmadı. Yerelde yeterli görünen ray, kablo sonunda 3,0 V'un altında olabilir. Histerezisin 1% değeri tipiktir; asgari değer gibi kullanılmadı. SENSE→RESET için 20 µs değeri de tipiktir, kesin maksimum kesme süresi değildir.

3,25 V düzenlenmiş ray tabanı yalnız açıklayıcı proje varsayımı olarak kullanıldı; yük altındaki U4 garantisi değildir. Statik pullup/lojik hesabındaki ilave 1 µA host giriş kaçağı ve hat kapasitansı bütçesi gerçek GPIO/PCB üzerinde doğrulanmadı. Besleme orta brownout bölgesinde kapının durumu, kapalı güçte SENSE kaçağı ve gerçek dalga biçimleri açık kalır.

## Alan sınırı ve yeni karar

Yeni 22 sabit elemanın proje courtyard toplamı **39,4939 mm²**; iki proje temas rezervi ayrıca **38 mm²**. Önceki kamera ve direnç bankası taşıma varsayımı 35,09372 mm² iyimser pay bırakıyordu. Yalnız bu 22 elemanı çıkarmak bile **4,40018 mm² açık** bırakıyor; köprü işlemcisi, hareketli kart, gerçek bağlantı ve yönlendirme maliyetleri hâlâ yok.

Bu, devralınmış belirli alan modelinin bu seçilmiş izleyiciyle kapanmadığını gösterir. Bütün olası üç boyutlu tasarımların imkânsızlığı değildir. İzleyicinin 0,8 mm paketi ve montaj payı da gerçek yerleşimde çözülmedi. **Bu aday üzerinden ana kart birleştirmesine veya üretim onayına ilerlenmeyecek.** Daha küçük/toparlanmış yerleşim ve koruma mimarisi birlikte ele alınmalı.

TPS3703A5330DSER, hem düşük hem yüksek gerilim izleyebilen sonraki aday olarak kaydedildi. Nominal 3,3 V ±5% pencere 3,135–3,465 V'tur; bu yalnız ilk araştırmadır. Tam varyant gecikmesi/histerezis/latch modu, pin/land/montaj yüksekliği, stok ve gerçek ölçümler henüz doğrulanmadı; native devrede uygulanmadı. [TI parça sayfası](https://www.ti.com/product/TPS3703/part-details/TPS3703A5330DSER).

## Native kontroller

ERC 0 ve şematik–PCB uyumsuzluğu 0. Varsayılan 0,2 mm açıklıkta DPW'nin üretici kaynaklı padleri için **6 ihlal** oluştu; özgün rapor `drc-default-020.json` içinde tutulur. Yalnız U1704'ün kendi pad çiftlerinde 0,10 mm koşullu kural uygulandığında geometri DRC 0'dır. Global net sınıfı 0,2 mm kalır, DRC muafiyet listesi boştur. Bu dar pad aralıkları üretim/montaj kabulü değildir.

**58 bağlantı eksik; iz/via yoktur.** 50 × 55 mm dış çizgi yalnız inceleme sahnesidir, bileklik kartı değildir. Yerel sembol/ayak izleriyle açılır. TI kapısının pin ve land sayfaları render edilip incelendi; izleyicinin DRV land geometrisi önceki doğrulanmış kaynak incelemesinden korunur. PDF'ler ZIP'e eklenmez; harici kaynak SHA kayıtları bulunur.

Batarya, servo ve kamera ana gövdede kalır; 47 × 41 × 9,85 mm ve toplam 60 g hedefi değişmedi. Sıkışma kuvveti/koruma, dayanıklılık, kütle, ergonomi, pil süresi ve gerçek nabız/SpO₂ doğruluğu henüz fiziksel olarak doğrulanmadı.
