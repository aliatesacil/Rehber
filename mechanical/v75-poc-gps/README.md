# v75 — GPS'li PoC kasası (satın alınacak sürüm)

> **13 Kasım 2026:** Basılacak sürüm [v76](../v76-poc-son/README.md). Bu sürümde baskı toleransı ve devre hataları düzeltildi.

Tarih: 13 Kasım 2026. Önceki: [v74](../v74-poc-gelistirme/README.md) (değiştirilmedi). CAD: [poc75.scad](poc75.scad).
- Kontroller: [check_poc75.py](../../scripts/check_poc75.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc75.py](../../scripts/print_check_poc75.py) → [print-check.json](print-check.json)
- Pin planı: [EspCamBoard.h](../../firmware/poc/EspCamBoard.h)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v75 geliştirme kapağıyla](preview/1-dev-lid.png)

**İstek:** İçinde GPS olsun. Parçalar artık satın alınacak; PoC tasarımında sorun kalmasın.

v74'ün bütün özellikleri duruyor: iki katlı sol bölme, tuş kartı destekleri, kablo kanalları, 2 × 6 konnektör ve büyük pencereli geliştirme kapağı.

## GPS nasıl eklendi

**Pin.** ESP32-CAM'in altı boş pininin hepsi kullanılıyordu. Kartın beyaz LED'i (GPIO4) kasanın içinde kalıyor; kamera ise tamburda, 75 mm kablonun ucunda. Bu yüzden LED okunan yazıyı hiçbir zaman aydınlatamıyordu. Pinler şöyle değişti:
- **GPIO4 → servo.** LED de bu pinde kaldığı için servo sürülürken kasanın içinde yanıp söner.
- **GPIO13 → GPS.** GY-NEO6MV2'nin TX ucu; UART2, 9600 baud. GPS'in RX ucuna gerek yok.

[EspCamBoard.h](../../firmware/poc/EspCamBoard.h) bu planı derleme sırasında denetliyor:
- Bir pin kartın kullandığı bir pine çakışırsa derleme durur.
- GPS ya da servo bir açılış pinine (0, 2, 5, 12, 15) verilirse derleme durur. GPS'in TX ucu boştayken yüksekte durur; açılış pinine bağlansa kartın açılış biçimini değiştirirdi.

İki hatalı atama denendi; ikisinde de derleme durdu. Mevcut testler de geçiyor: 248 senaryo / 2.394 kontrol ve 32 senaryo.

**Yazılım kuralı:** WiFi ile fotoğraf göndermeden önce servo darbelerini durdurun. Böylece LED'in akımı WiFi'nin akım tepeleriyle üst üste binmez; 3,3 V regülatörü (LR9102) 400 mA'lık.

**Yer.** Sol bölmeye üçüncü bir kat eklendi: **GPS rafı**. Basılan yeni bir parça:
- Üç ayağıyla ara rafın üstünde, bir kenarıyla sol duvardaki iki çıkıntıda duruyor.
- Üstünde GY-NEO6MV2 duruyor; 25 × 25 mm seramik anten modüle takılı geliyor ve kapağa bakıyor.
- Antenin üstünde kapaktan başka bir şey yok (15. kontrol). Geliştirme kapağında anten pencereden açıkta.

Bunun için **kasa 5 mm yükseldi: 70 × 63 × 33 mm.** Tambur, servo, tuş kartı ve kamera kablosunun kıvrımı da kasayla birlikte yükseldi. Böylece kameranın görüş açısı, tamburun kapaktan taşması ve tuş başlıkları v74'teki gibi kaldı. 2 × 6 konnektör artık ara rafın üstünde yatık duruyor.

Ara raf ile GPS rafının duvar çıkıntıları duvarın farklı bölgelerinde; ara rafta da girintiler var. Bu sayede ara raf, üstteki çıkıntılara takılmadan yerine iniyor. İlk denemede montaj kontrolü bu çakışmayı yakaladı.

## Kontroller (56/56)

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim ve kablo kanalları | 18/18. Yeni: GPS antenin üstünde yalnız kapak var. Kanallara iki tane eklendi: GPS kabloları rafın üstünden yarığa, oradan konnektöre |
| Montaj sırası: her parça öncekilere çarpmadan dik iniyor | 17/17 |
| Sökme: diğer parçalara dokunmadan çıkıyor | 8/8 |
| Destekler: parça desteğine gerçekten oturuyor | 13/13 |
| Kamera kablosu | 75 mm'nin 18,9 mm'si artıyor |
| Baskı: desteksiz basılabilir | 8/8 parça, ≈53 g PETG |

Sökme kontrolündeki 8 parça: ara raf, ADS1115, PAM8403, konnektör, GPS rafı, GPS, tuş kartı, kart yığını. Her parça, üstüne oturan parçalar alındıktan sonra çıkıyor.

Montaj sırası:
1. Titreşim motoru, nabız sensörü, anahtar, pil.
2. Alt kat: TP4056, MPU6050, pertinaks.
3. Ara raf; üstüne ADS1115, PAM8403, konnektör.
4. Hoparlör.
5. GPS rafı ve GPS.
6. Servo + tambur.
7. Tuş kartı.
8. Kart yığını.

Her adımın aletleri Excel'in "Montaj" sayfasında.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc75-build-plate.stl` (198 × 179 mm).

| Dosya | Adet |
|---|---|
| `poc75-base.stl` (taban, 31,4 mm yüksek) | 1 |
| `poc75-shelf.stl` (ara raf) | 1 |
| `poc75-deck.stl` (GPS rafı; düz yüzü tablada, ayakları yukarıda) | 1 |
| `poc75-lid-dev.stl`, `poc75-lid-closed.stl` | 1 + 1 |
| `poc75-hood.stl` | 2 |
| `poc75-drum.stl`, `poc75-caps.stl` | 1 + 1 |

Baskı ayarları v73 ile aynı: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

## Satın alma (13 Kasım'da yeniden tarandı)

Listedeki her ürünün stoku ve fiyatı 13 Kasım'da mağaza sayfalarından yeniden okundu.

| Durum | Ne yapıldı |
|---|---|
| **ESP32-CAM seti** (75 mm kameralı): stokta ama sayfada **"Son 1 Ürün"**; fiyat 1.119 → 1.169 TL | **İlk bu sipariş verilmeli.** Kasanın tamamı bu 75 mm kameraya göre tasarlandı |
| 10 × 10 cm pertinaks tükendi | 5 × 10 cm pertinaks (19,48 TL); küçük devreler ve tuş kartı için yeter |
| Prolink tüp lehim teli tükendi | Proskit 9S001 1 mm tüp lehim teli (197,82 TL) |
| JST kablolu konnektör tükendi | Silikon kablolu JST dişi-erkek (23,89 TL) |
| Havya süngeri tükendi | Gerek yok; havya standı süngerli geliyor (ürün sayfasında yazıyor) |
| Robotistan fiyatları | Yaklaşık %0,4 arttı; listede güncellendi |
| MAX30102 ve hoparlör (Trendyol, Alkatronik) | Stokta, fiyatlar aynı |

**Cihaz maliyeti: 3.117 TL** (parça + kargo, KDV dahil). 3.000 TL sınırını 117 TL aşıyor. Sebep: GPS (247 TL) ve setin 50 TL'lik zammı.

## Ölçülmesi gerekenler

Parçalar gelince ölçülüp `poc75.scad` başına yazılacak:
- v74'teki ölçüler.
- **GPS modülü ve anteninin toplam yüksekliği** (13 mm varsayıldı). Kapakla arasında 1,2 mm pay var.
- GPS modülünün kenar ölçüleri (25 × 35 mm varsayıldı).

Sonra `check_poc75.py` ve `print_check_poc75.py` yeniden çalıştırılır.

## Sınırlar

- **Fiziksel deneme yapılmadı.** Ölçülerin bir kısmı tahmin.
- GPS'in kasa içinde, PETG kapağın altında ve ESP32'nin WiFi'sinin yanında ne kadar iyi konum bulacağı ölçülmedi. Açık havada ilk konum bulma birkaç dakika sürebilir.
- Servonun GPIO4'teki LED ile birlikte çalışması ve LR9102'nin akım payı gerçek kartta denenmedi.
