# v57 tasarım kararları — ergonomi, maliyet, su, darbe, ağırlık, boy

Tarih: 1 Kasım 2026. Kullanıcı bütün kararları tasarıma bıraktı. Öncelik sırası: kullanıcı güvenliği ve ergonomi > su/darbe dayanımı > maliyet > ağırlık/boy (sınırlar korunarak).

Bu belge karar kaydıdır. Hesaplar CAD ve katalog verisine dayanır; **tartım, IP veya düşme testi yapılmadı.**

## Özet

| Konu | Karar | Dayanak |
|---|---|---|
| Düğmeler (v53 ile güncellendi) | **13 × 12 mm kaldıraçlı iki tuş**, merkezler 15,2 mm aralıklı, READ kubbe / STOP ‖; SW1 kaldırıldı. [v53](../../../../mechanical/v53-large-keys/README.md) | [v57 ana kart](../no-wake-button/check.json), [v56 tarama](../host-button-relocation/README.md) |
| Uyanma / kurtarma | Şarja takınca uyanma (BQ25628 §8.3.9.2); takılan yazılım için STM32 IWDG | TI SLUSEG4C |
| Gövde malzemesi | Kalıplanmış **PC**, en az 1,0 mm duvar, R5 köşeler | Ucuz polimerler içinde en yüksek darbe tokluğu |
| Kamera penceresi | Sert kaplamalı **PC** (cam yerine) | Kırılmaz, daha ucuz; çizilmeye kaplama |
| Hareketli kapak sızdırmazlığı | **LSR 30A** körük (Ecoflex 00-10 yerine) | Kalıplanabilir, yırtılmaya dayanıklı |
| Basınç dengeleme | **2 × Gore VE80510** (ePTFE, oleofobik, Ø10,2 / 5,5 mm, 784 ml/dk her biri @ 70 mbar); kapak açılışı **1,7 s** | [bellows-vent.json](bellows-vent.json), [Gore veri sayfası](sources/gore-ptv-adhesive-series-datasheet-en.pdf) |
| Kasa CAD | İticiler, çift tuşlu LSR deri, vent delikleri, 0,15 mm pencere girintisi; **10/10 çakışma sorgusu boş** | [SCAD](../../../../mechanical/v52-buttons-vents/buttons_vents52.scad), [buttons-vents-check.json](buttons-vents-check.json) |
| Birim maliyet | **≈ 102 $** (87–128 $), 1000 adet, kalıplar 5000 adede bölünmüş; %33'ü fiyat teklifli | [cost-model.json](cost-model.json) |
| Düşme (analitik) | 1,5 m köşe darbesi: 0,38 mm ezik, ≈8000 g / 0,14 ms; JEDEC 1500 g düşmesinden %15 sert | [drop-screen.json](drop-screen.json) |
| Şarj | Düz altın kaplama PCB temasları (J1), USB yok | Delik yok, konnektör maliyeti yok |
| Kayış | Tek parça **LSR 50A**, 24 mm, 1,6 mm, kollar **55 / 130 mm**, POM toka | [mass-budget.json](mass-budget.json) |
| Kütle | Gövde 23,5 g (+%20 pay → 28,2 g) + kayış 8,4 g = **≈ 36,6 g** / 60 g | [mass-budget.json](mass-budget.json) |
| Ana kart | 0,6 mm 4 katman standart FR-4 hedefi; gömülü/mikro via yalnız zorunlu yerlerde | JLCPCB HDI sınırı ([önceki denetim](../body-battery-hdi-audit/README.md)) |

## 1. Düğmeler ve ergonomi

- SW201 (READ) ana kartta STOP'un yanına alındı (28,5 / 19,5). Uzun kenara paralel iki düğme, merkezleri 3,3 mm aralıklı. Kasa başlıkları ayırt edilebilir olmalı: READ **1 nokta**, STOP **2 nokta** kabartma. Başlık yüzeyi ≥ 6 mm, basma kuvveti EVPBB'nin 1 N değeri.
- SW1 (B3U) kaldırıldı. Ne ana kartta ne güç kartında itici sütunu için yer yoktu. BQ25628 adaptör takılınca sevkiyat/kapalı moddan çıkıyor; yazılım QON'u kullanmıyor. QON iç çekme direncine bırakıldı (dış parça yok). v57'de ERC 0 hata, DRC/bağlantısız/şema eşleşmesi değişmedi.
- Kazanç: bir anahtar, bir kasa açıklığı ve bir conta daha az. Görme engelli kullanıcı için iki düğmeli, karıştırılması zor bir arayüz.
- Kapak 45° açılışı **1,7 s**: sıkıştırma riski düşük ve seçilen iki vent yetiyor.
- **Kasa uygulaması** ([SCAD](../../../../mechanical/v52-buttons-vents/buttons_vents52.scad)): READ iticisi Ø1,2 mm. STOP iticisi Ø1,0 mm ve EVPBB basma alanı içinde +0,25 mm kaydırılmış; servoya çarpmaması için. Tek LSR deri 8,8 × 2,7 mm: iki tuş 3,6 × 2,2 mm, 0,15 mm çukur, ortada ayırıcı sırt, READ 1 / STOP 2 kabartma nokta. Sırt ve noktalar Z 9,85'e ulaşır, kapalı zarf korunur.
- **Ergonomi sınırı (v53'te çözüldü):** Anahtarlar 3,3 mm aralıklı kaldı. Bunun yerine üstlerine 13 × 12 mm kaldıraçlı tuşlar kondu ([v53](../../../../mechanical/v53-large-keys/README.md)). v52 derisinin itici deliklerini tam örtmediği de bulundu; v53'te üst yüzeye yapışık zarla düzeltildi.

## 2. Su dayanımı — hedef IP67 (1 m, 30 dk) + ter/yağmur

Gövde tek bir basınç sınırıdır. Delikler ve sızdırmazlık yolları:

1. **Kamera penceresi:** sabit, yapıştırmalı PC pencere (hareketli kapak üstünde).
2. **Hareketli kapak:** sürtünmeli conta yok. LSR körük her iki kenardan yapıştırılır, servo mil uçları kapalı (v19).
3. **READ/STOP:** LSR düğme derisi kasaya yapıştırılır; EVPBB'nin kendi IP67'si ikinci bariyer.
4. **Hoparlör LS401 (…-WP):** su geçirmez hoparlör; ön yüzü yapıştırıcı conta + akustik ePTFE ile kapanır.
5. **Şarj temasları:** düz pad, delik yok. Islakken temaslarda gerilim yok: CHARGE_5V yalnız şarj cihazından gelir; OTG/bypass yazılımda kapalı tutulmalı. Elektroliz riski bu yüzden yok.
6. **Sağlık sensörü pencereleri:** yapıştırmalı PC optik pencereler (v25).
7. **Ventler:** 2 adet ePTFE (IP68 sınıfı, oleofobik).

**Yeni bulgu — vent zorunlu.** Kapak açılınca körük dışa taşıyor; kapalı zarf dışındaki hacim 45°'de ≤ 1,91 cm³ (hull üst sınırı). Gövdedeki boş hava yaklaşık 5,2 cm³ (tahmin). Ventsiz bir gövdede 45°'de ≈ 27 kPa vakum ve kapakta ≈ 8,7 N geri çekme oluşur. Kavrama hedefi 0,25 N olduğundan kapak açılamaz. Basınç kuvvetini ≤ 0,1 N tutmak için gerekli vent akışı (7 kPa'da):

| Açılış süresi | 1,0 s | 1,5 s | 2,0 s | 3,0 s |
|---|---|---|---|---|
| L/dk | 2,55 | **1,70** | 1,27 | 0,85 |

**Seçim: 2 × Gore VE80510**, toplam 1568 ml/dk @ 7 kPa. Kapak açılışı 1,7 s seçildi; gereken akış 1499 ml/dk, %4,6 pay kalıyor. Ventler, batarya üstündeki tavanın iç yüzüne (7 / 10 ve 7 / 22 mm) yapıştırılır. VE8 yalnız iç yüzeye monte edilir. Her vent için dört adet Ø1,0 mm delik var (Gore: ≥ 1 mm). Vent 0,31 mm kalın; batarya rezervinin üstünde 0,03 mm, nominal bataryanın üstünde ≈ 0,73 mm boşluk kalır. Gore veri sayfası IP67 için üreticiye danışılmasını istiyor (dipnot 2): sipariş öncesi açık madde. Hoparlörün akustik membranı vent sayılmadı.

Ayrıca iki kart da akrilik koruyucu kaplama (conformal coating) ile kaplanacak: içeri nem girse bile ikinci savunma hattı.

## 3. Darbe dayanımı — hedef: 1,5 m serbest düşme, 26 düşme (6 yüz / 8 köşe / 12 kenar), sert zemin

Gövde ≈ 28 g; 1,5 m'den düşüş enerjisi ≈ 0,41 J.

- PC gövde, en az 1,0 mm duvar, iç köşelerde R ≥ 0,5 mm (çentik etkisini azaltır), dış köşelerde mevcut R5.
- **Batarya:** XY'de 19 × 28 rezerv ile 18 × 27 nominal arasında her kenarda 0,5 mm boşluk var. Bu boşluk PORON köpük çerçeveyle doldurulacak. Z'deki 0,7 mm şişme payına dokunulmayacak.
- **Kapak:** mevcut kayabilir kavrama, darbede veya elle zorlanmada servo dişlisini korur. Pencere ve kamera 0,15 mm indirildi, taşıyıcı cep tabanı 0,35 mm kaldı. Pencere artık çerçevenin 0,15 mm altında; doğrudan çarpmayı çerçeve alıyor. Kamera ve pencere, 0–45° boyunca taşıyıcı, kasa, iç gövdeler ve ana kart düzlemiyle çakışmıyor.
- BGA/SiP köşelerine köşe yapıştırıcısı (corner-bond, düşük maliyetli underfill alternatifi).
- **Analitik kontrol** ([drop-screen.json](drop-screen.json)): 1,5 m'den R5 köşeye düşüşte kütle 28,2 g, hız 5,42 m/s. Rijit-plastik ezilme modeliyle PC köşede 0,38 mm kozmetik ezik, tepe kuvvet ≈ 2,2 kN, ≈ 8000 g / 0,14 ms. Hız değişimi, JEDEC JESD22-B111 kart düşmesinin (1500 g / 0,5 ms, 4,68 m/s) %15 üstünde. Bu yüzden köşe yapıştırma ve batarya köpük çerçevesi **zorunlu**: darbede batarya ≈ 470 N eylemsizlik yükü taşır. Düz yüz düşüşü ve kayışın sönümlemesi modellenmedi.

## 4. Ağırlık ve boy

[Kalem kalem bütçe](mass-budget.json): kasa hacimleri CAD'den, malzemeler bu kararlardan, servo kataloğu (1,5 g), batarya Grepow ailesinden tahmin (6 g).

- Gövde 23,5 g; %20 belirsizlik payıyla **28,2 g**.
- Kayış: 55/145 mm, 2 mm (10,98 g) → **55/130 mm, 1,6 mm (8,38 g)**. Uzun kol, 47 mm gövde + 55 mm kısa kol ile 140–200 mm bileği kapsayacak şekilde hesaplandı: 126 mm gerekiyor, 130 mm'ye yuvarlandı. Toplam kayış 15 mm kısaldı.
- **Toplam ≈ 36,6 g, 60 g sınırına 23 g pay.** Pay büyük olduğu için malzeme seçiminde dayanıklılık öne alındı (çelik plakalar, LSR).
- Kapalı gövde 47 × 41 × 9,85 mm değişmedi.

## 5. Maliyet

[Maliyet modeli](cost-model.json), 1000 adet; kalıplar 5000 adede bölünmüş: **≈ 102 $/adet** (−%15 / +%25 aralık: 87–128 $). Fiyat teklifli kalemler: nRF9151 13,66 $, servo 8,90 $, MAX86141 5,16 $, MAX32664 ≈ 4,30 $, BQ25628 1,74 $; toplamın %33'ü.

| Grup | $ |
|---|---|
| Silikon (nRF9151 13,66 $ fiyat teklifli) | 45,1 |
| Elektromekanik (servo 8,90 $ fiyat teklifli, batarya, hoparlör, motorlar, anten) | 18,9 |
| PCB ve flex | 6,7 |
| Kamera ve optik sensörler | 6,5 |
| Kalıp ve fikstür amortismanı | 5,2 |
| SMT dizgi | 5,0 |
| Montaj, test, ambalaj | 4,3 |
| Kasa parçaları, vent, kaplama | 3,9 |
| Pasifler | 3,2 |
| Kayış | 0,55 |

Tablo ilk sürümdür (99 $); güncel toplam ve satırlar cost-model.json'dadır. Hariç: sertifikasyon, hat ücreti, yazılım NRE, şarj adaptörü, vergiler. v57 kararlarının tasarrufu ≈ 5,1 $/adet; bunun 3,5 $'ı HDI yerine 4 katmandan geliyor.

İleride değerlendirilecek bir indirim: nRF9151'in uygulama çekirdeği yanında üç işlemci daha var (STM32U575, ESP32-S3, MAX32664). Birleştirme 6–10 $ kazandırabilir. Ancak kamera kare belleği ve yazılımın yeniden tasarımı gerekir; v57'de benimsenmedi.

- USB konnektörü yok; SW1 ve contası yok.
- Gövde: tek kalıp PC; körük ve düğme derileri tek LSR kalıbında.
- Pencereler: cam yerine PC.
- Ana kart: 6 katman 0,4 mm HDI JLCPCB sınırlarına uymuyor. Hedef 0,6 mm, 4 katman, standart via. Gömülü via'lar yalnız işlemci çevresinde, maliyeti onaylanarak.
- Kayış: tek parça LSR; toka POM (metal toka yerine).

## Fiziksel doğrulama planı (donanım gerektirir; yapılmadı)

| Test | Yöntem | Geçme ölçütü |
|---|---|---|
| Kütle | 0,01 g terazi, kayış dahil | ≤ 45 g hedef, ≤ 60 g sınır |
| Su | IEC 60529 IPX7: 1 m, 30 dk; öncesinde 30 kPa basınç düşüşü sızıntı testi | İçeride nem/iz yok; basınç kaybı < 0,5 kPa/10 s (vent kapatılarak) |
| Kapak + vent | 45° açılış süresi ve servo akımı, vent açık / kapalı | 1,7 s ± 0,2; kavrama kaymıyor |
| Düşme | IEC 60068-2-31, 1,5 m, 26 düşme, sert zemin | Çatlak yok; kapak, düğmeler, kamera çalışıyor; IPX7 tekrarında geçiyor |
| Körük ömrü | 50 000 açma/kapama, 23 °C ve −10 °C | Yırtık yok; sızıntı testi geçiyor |
| Düğme | 100 000 basış (iki tuş) | Deri yırtılmıyor, kuvvet ≤ 3 N |
| Ter / korozyon | Yapay ter (EN 1811 çözeltisi), 48 saat, şarj temasları | Temas direnci < 100 mΩ |

## Açık işler

- Gore'dan VE80510 için IP67 teyidi
- 30 güç parçasının ana karttan kaldırılması (R6 çakışması bunu bekliyor)
- Gerçek tartım, IP67 daldırma testi, 1,5 m düşme testi
