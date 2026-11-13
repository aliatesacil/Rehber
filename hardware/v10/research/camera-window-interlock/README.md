# Daha az parçalı düşük/yüksek gerilim UART kilidi

**21 parçalı yeni KiCad adayı hazır; üretim/kullanım onayı yoktur.** Önceki 24 parçalı düşük gerilim taslağındaki ayrı AND kapısı, onun bypass kapasitörü ve OE pulldown'ı kaldırıldı. TPS3703A5330DSER'nin manuel reset girişi UART isteğini, SENSE girişi ise gerilim penceresini denetler. Ana 358 parçalı kart, firmware ve mekanik dosyalar değiştirilmedi.

[KiCad projesi](rehber-camera-window-interlock.kicad_pro) · [Şematik](rehber-camera-window-interlock.kicad_sch) · [PCB](rehber-camera-window-interlock.kicad_pcb) · [Eşik/alan hesabı](threshold-area-screen.json)

## Bağlantı ve işleyiş

U1703: 1=SENSE→BRIDGE_3V3, 2=VDD→MCU_3V3, 3=CT açık, 4=RESET_N→BRIDGE_IO_READY, 5=GND, 6=MR_N→BRIDGE_IO_REQUEST. **Bu DSE paketi yalnız altı padlidir, merkez EP yoktur.** DRV izleyicinin eski yedi terminalli ayak izi kullanılmadı.

RESET_N, TXU0202 OE'yi doğrudan sürer; host aynı hattı IO_READY olarak okur. 100 kΩ pullup host beslemesine gider. Eski 100 kΩ OE pulldown'ı kaldırıldı; aksi halde açık-drain çıkışın yüksek seviyesi direnç bölücüyle düşecekti.

MR LOW iken, gerilim uygun olsa bile UART izni verilmez. MR HIGH ve SENSE uygun pencereye geldikten sonra, A varyantı/CT açık için 7–13 ms gecikmeyle çıkış serbest bırakılır. Bu anlık AND kapısı değildir; histerezis ve gecikme vardır. **IO_READY LOW, rayın sıfır volt olduğunu veya tek başına bir güç hatasını göstermez.** [TI TPS3703 RevB, s.4,6,7,16,28–29](https://www.ti.com/lit/ds/symlink/tps3703.pdf).

Kamera kaynağı anahtarı ve akım sınırı önceki adaydan korunur. İzleyici **kamera gücünü kesmez veya düzenlemez**; yalnız UART çıkış iznini denetler. CT toprağa bağlanmadığından latch modu seçilmedi. Bağımsız kalıcı güç kesme, ray hatasında görüntü/oturum iptali ve gerçek GPIO bağlaması hâlâ eksiktir. Servo sıkışma durdurucusu olarak kullanılamaz.

## Eşikler ve dinamik sınır

Nominal ±5%/3,3 V penceresi 3,135–3,465 V. Her iki kenar için, büyük kenarın 0,7%'si kadar **24,255 mV muhafazakâr hata zarfı** kullanıldı; bu yeni bir üretici garantisi değildir:

| Statik hesap | Aralık / değer |
|---|---:|
| Düşük gerilim tetik aralığı | 3,110745–3,159255 V |
| Yüksek gerilim tetik aralığı | 3,440745–3,489255 V |
| Max histerezisle ihtiyatlı toparlanma penceresi | 3,18452904–3,41321904 V |
| 3,0 V alt sınıra yerelde kalan pay | 110,745 mV |
| 500 mA örneğinde güç+dönüş kablosu R bütçesi | 0,22149 Ω |

Bunlar kablo düşümü ve geçici olaylar için garanti değildir. Veri sayfasındaki 30 µs maksimum algılama değeri **5% overdrive, 10 kΩ pullup, 10 pF yük** koşulundadır; mevcut 100 kΩ/host/OE yükü ve dalga biçimi doğrulanmadı. Bu overdrive şartına ulaşılırken köprü zaten 3,0–3,6 V sınırının dışına çıkabilir. İzleyici eklemek, bu aralıkta kesintisiz besleme veya bozulmamış görüntü kanıtı sağlamaz.

## Varsayılan MR durumu henüz onaylanmadı

MR'nin dahili pullup'ı yalnız **100 kΩ tipik** olarak verilmiş; minimum değer yayımlanmamış. Harici 1 kΩ/1% pulldown eklendi. 3,6 V, ilave 1 µA host kaçağı proje bütçesi ve MR≤0,3 V koşulunda, dahili pullup'ın en az yaklaşık **11,15 kΩ** olması gerekir. Tipik değerle hesaplanan düşük seviye yeterlidir; yayımlanmış minimum olmadığından pasif varsayılan garanti edilmedi.

Host, güç isteğinden önce MR'yi aktif LOW sürmelidir. HIGH sürerken 1 kΩ direncin istediği akım en fazla yaklaşık **3,64 mA**; gerçek GPIO'nun yük altında en az 1,4 V HIGH verebildiği doğrulanmalı. GPIO ataması henüz yoktur. Parça azalması, otomatik olarak daha az pil tüketimi anlamına gelmez; aktif pulldown yükü ve kapalı durum tüketimi bütçeye dahil edilmelidir.

## KiCad ve alan doğrulaması

- **21 referans, 64 numaralı bakır terminal**; bunlardan biri bilerek açık CT'dir. Tüm pad/net/pin işlevleri bağımsız denetlendi. Yeni DSE ayak izi, TI PDF'sinin 37–39. sayfalarından görsel kontrolle oluşturuldu; maske payları proje seçimi, montaj kabulü yoktur.
- **ERC 0; geometri DRC 0; şematik–PCB uyumsuzluğu 0.** Global 0,2 mm net açıklığı korunur; özel açıklık kuralı veya DRC muafiyeti yoktur. **49 bağlantı çizilmedi; iz/via yoktur.**
- 19 sabit devre elemanının courtyard toplamı **32,6217 mm²**: önceki 39,4939 mm²'ye göre **6,8722 mm² azalma**. Eski iyimser modelde **2,47202 mm²** pay kalır; köprü işlemcisi, hareketli kart, gerçek bağlantı ve yönlendirme maliyetleri hâlâ eksiktir. Bu tam sığma değildir.
- 50 × 55 mm PCB yalnız inceleme sahnesidir. J1701/J1702 temas rezervleri gerçek soket/kablo seçimi değildir. 0,8 mm izleyici paketi ve montaj payı için gerçek gövde içi konum çözülmedi.

Üretici PDF'leri kaynak SHA kayıtlarıyla izlenir, ZIP'e katılmaz. Proje yerel kütüphanelerle açılır; kaynak üretim betiğini tekrar çalıştırmak için resmi PDF'ler ayrıca gerekir.

Batarya, servo ve kamera ana gövdede; hedef 47 × 41 × 9,85 mm ve toplam 60 g değişmedi. Ortak besleme/akım eşiği, kalıcı kesme, fiziksel kablo/kuvvet/koruma/dayanıklılık, ergonomi, kütle, pil süresi ve gerçek nabız/SpO₂ doğruluğu henüz doğrulanmadı.
