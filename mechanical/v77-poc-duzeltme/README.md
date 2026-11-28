# v77 — Gerçek parçalara göre düzeltilmiş PoC kasası

> **Yeni sürüm: [v78](../v78-poc-kablo-yollari/README.md).** Basılan parçalar aynı; v78 servo ve hoparlör kablolarının yolunu ve 2 × 6 konnektörün yerini düzeltiyor.

Tarih: 14 Kasım 2026. Önceki: [v76](../v76-poc-son/README.md) (değiştirilmedi). CAD: [poc77.scad](poc77.scad).
- Kontroller: [check_poc77.py](../../scripts/mechanical/check_poc77.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc77.py](../../scripts/mechanical/print_check_poc77.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v77, kesit](preview/2-cutaway.png)

**İstek:** Bir incelemede bulunan kasa ve devre hatalarını düzeltmek.

İncelemedeki her iddia mümkün olduğunca kaynağından kontrol edildi:
- **MAX30102 ölçüsü:** Alkatronik'in ürün fotoğrafında 20,6 × 15,5 mm.
- **IC206 ölçüsü:** Robotistan'da 10,5 × 5,7 × 10 mm.
- **Kamera soketinin yeri ve kablo boyu:** setin Trendyol fotoğrafları.
- **TPS7333 kondansatör şartı:** TI veri sayfası SLVS124.

Dış ölçü ve geri kalan tasarım v76 ile aynı: 70 × 63 × 33 mm, GPS'li, üç katlı sol bölme, geliştirme kapağı.

## Kasada düzeltilenler

| # | Sorun (v76) | Kanıt | Düzeltme (v77) |
|---|---|---|---|
| 1 | Nabız sensörü yuvasına sığmıyordu | Modül 20,6 × 15,5 mm; kasada 14 × 14 mm modellenmişti. Servo yuvası ile tambur dikmesi arasında 20,3 × 14,8 mm yer vardı | Servo yuvası, SG90 gövdesinin bittiği yerde bitiyor. SG90'ın dişli kulesi milin olduğu uçta, tabanda değil. Sensörün önündeki duvar 1,2 mm'ye inceltildi; ön kablo kanalı sensörün arkasına alındı. Sensörün her yanında 0,35 mm boşluk var |
| 2 | Kamera kablosu yetmiyordu | Soket kartın ön (microSD) kenarından ≈21 mm içeride. Setin "75 mm"si kamera modülünü de kapsıyor, yani kablo ≈64 mm. Tamburun altından dolaşan eski yol ≈10 mm kısa kalıyordu | Kablo artık tamburun **arka duvarındaki** yarıktan, kameranın tabanı hizasında çıkıyor. Tamburla kart arasında bir kez sarkıyor; bu sarkma ±45° dönüşün payı. Sonra kartın üstüne düz yatıyor ve iki 45° katlamayla 13,3 mm sağa kayıp sokete önden giriyor. **Pay: ≈7 mm.** "75 mm" yalnız kabloysa pay ≈18 mm |
| 3 | Servo kablosuna yer yoktu | SG90'ın kablosu, milin karşısındaki uç yüzden çıkıyor. O yüz yuvanın dolu tabanına oturuyordu; servo tam inmez, tambur ekseni kayardı | Yuvanın tabanında kablo oluğu var. Oluk yuvanın arka duvarındaki açık yarıktan çıkıyor; fiş yukarıdan geçiyor. Kablo, rafın önünden bölmeye çıkıyor (yeni kablo kanalı) |
| 4 | Tuş kartı yapılamıyordu, başlıklar düşüyordu | 6 × 6 tuşun bacakları 6,5 × 4,5 mm aralıklı. 9 mm tuş aralığında 2,54 mm'lik pertinaksın deliklerine denk gelmiyor. Başlık düz bir silindirdi | Tuş kartı artık **basılan bir tuş plakası** (`poc77-keyplate.stl`). Deliklerin aralığı bacakların gerçek aralığı. Kablolar doğrudan bacaklara lehimleniyor. Başlıkların kapağın altında kalan **flanşı** var (r 4,8 mm; kapak deliği r 4,1); cihaz ters çevrilince düşmüyor. Başlıklar kapağın altından takılıyor |
| 5 | Pil anahtarı sığmıyordu | IC206 10,5 × 5,7 × 10 mm (10 mm = 5,6 gövde + 4,6 kol); yuva 9,3 × 4,5 mm'ydi | Anahtar dik duruyor ve kolu yukarı-aşağı kayıyor. Titreşim motorunun yanındaki bir ayağa, ön ve arka dayamaların arasına oturuyor. Kasanın yuvarlatılmış iç köşesinin ve tuş plakası rafının arkasında kalıyor. Duvardaki yarık dikey |

İlk denemede kontroller yeni düzende 5 hata buldu; hepsi düzeltildi:
- **Nabız sensörü yerine inmiyordu:** duvar yalnız altta inceltilmişti. Şimdi tam boy inceltildi.
- **Anahtar takılıyordu:** tuş plakası rafının altında kalıyor ve kasanın yuvarlatılmış iç köşesine giriyordu. Anahtar dik çevrildi.
- **Başlık kulakları vida direğine değiyordu:** kulaklar yerine kırpılmış bir flanş kondu.

## Devrede düzeltilenler (Excel'in Bağlantılar ve Montaj sayfaları)

| Sorun | Düzeltme |
|---|---|
| Kart demetinde yalnız "GND" yazıyordu. U0T'nin yanındaki "GND" (bazı kartlarda "GND/R") çoğu kartta reset hattı; oraya lehimlenirse kart açılmaz | **5V'un yanındaki GND** kullanılacak. Lehimden önce multimetreyle MB'nin USB-C kılıfına süreklilik ölçülecek |
| TPS7333: veri sayfasına göre çıkışta seramik kondansatör varken çıkış kondansatörünün ESR'si 1,2 Ω'un altında olmalı. ESP32-CAM kartında seramik kondansatörler var | 470 µF **zorunlu**; 10 µF ile birlikte regülatörün OUT–GND bacaklarının dibinde. Bacak sırası veri sayfasıyla aynı. Yeni **besleme testi**: kart yalnız pil + TPS7333 ile WiFi'den fotoğraf gönderir, sıfırlanmazsa devre kasaya girer |
| 3,3 V'luk PWM doğrudan PAM8403'e gidiyordu (kazanç ≈16): ses kırpılır | Süzgeçten sonra 10 kΩ seri + 1 kΩ GND'ye bölücü (÷11) |
| "RC süzgeç GPIO2'yi düşük tutuyor" yanlıştı: kondansatör DC yol vermez | Açıklama düzeltildi ([EspCamBoard.h](../../firmware/poc/EspCamBoard.h)). Bölücü, GPIO2'ye ≈13 kΩ'luk bir GND yolu veriyor. Yükleme "boot mode" hatası verirse GPIO2–GND arasına 10 kΩ takılacak |
| Pil bölücüsü anahtardan sonraydı: USB takılı ve anahtar kapalıyken ≈2,7 V gibi yanlış okur | Bölücü pil + ucuna, anahtardan **önce** bağlanıyor. Anahtar kapalıyken ≈20 µA çeker |
| Pil süresi yazılmamıştı | Bağlantılar sayfasına eklendi: GPS ve amfi kapatılamıyor (boş pin yok), 400 mAh ile kabaca **2–2,5 saat**. Bu bir hesap, ölçülmedi |

Malzeme listesi değişikliği:
- 1 kΩ: 6 → 7 adet.
- 10 kΩ: 4 → 6 adet.
- 470 µF: 1 → 2 adet.

**Cihaz maliyeti: 3.174 TL** (parça + kargo, KDV dahil; fiyatlar 13 Kasım). Yazılım testleri geçiyor: 248 senaryo / 2.394 kontrol ve 32 senaryo.

## Kontroller: 72/72 temiz

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanalları (servo kablosu dahil) | 18/18 |
| Montaj sırası | 17/17 |
| Sökme | 8/8 |
| Destekler (tuş plakası rafa ve iki direğe basıyor) | 13/13 |
| Baskı toleransı: 0,3 mm büyütülen 16 parça | 16/16 |
| Kamera kablosu: 64 mm kablonun yolu 46,6 mm + dönüş payı 10,2 mm | 7,2 mm artıyor |
| Baskı: desteksiz basılabilir | 9/9 parça, ≈52 g PETG; tek tabla 198 × 189 mm |

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc77-build-plate.stl`.

| Dosya | Adet |
|---|---|
| `poc77-base.stl` | 1 |
| `poc77-shelf.stl`, `poc77-deck.stl` | 1 + 1 |
| `poc77-lid-dev.stl`, `poc77-lid-closed.stl` | 1 + 1 |
| `poc77-hood.stl` | 2 |
| `poc77-drum.stl` (kablo yarığı arka duvarda) | 1 |
| `poc77-caps.stl` (flanşlı başlıklar) | 1 |
| `poc77-keyplate.stl` (yeni) | 1 |

Baskı ayarları: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

**Basmadan önce:**
- Dosyaları dilimleyicide açıp önizlemeye bakın; bu makinede dilimleyici yok.
- Önce yalnız tabanı basıp nabız sensörünü, anahtarı ve servoyu yerine koyarak deneyin.
- Kamera kablosunun yolunu, 13 mm genişliğinde ve 64 mm uzunluğunda bir kağıt şeritle önceden deneyin.

## Sınırlar

- **Fiziksel deneme yapılmadı.**
- Kamera kablosunun ölçüleri fotoğraftan tahmin; parçalar gelince ölçülüp `poc77.scad` başına yazılmalı:
  - kablonun boyu (modül hariç 64 mm varsayıldı);
  - soketin kartın ön kenarına uzaklığı (21 mm varsayıldı);
  - kablonun genişliği (13 mm varsayıldı).
- Kablo kartın üstünde iki kez katlanıyor. FPC kablolar katlamaya dayanır ama aynı yerden tekrar tekrar bükülmemeli; katlamalar bantla sabitlenmeli, yalnız sarkan kısım hareket etmeli.
- IC206'nın ayaklarının hangi yöne büküldüğü fotoğraftan kesin değil. Ayak ve lehim payı, gövdenin içe bakan yüzünün önünde 1,2 mm olarak ayrıldı; parça gelince bakılmalı.
- Ölçülecek diğer şeyler v76'daki gibi: kart yığını, MB lehimleri, GPS + anten, TP4056 ve ADS1115. Sonra iki kontrol yeniden çalıştırılır.
- Pil süresi hesap; ölçülmedi.
