# v85 — mikrofonlu PoC kasası (bas-konuş ajanı)

Tarih: 7 Aralık 2026. Kaynak: [v82 rev8](../v82-poc-dilimlenmis/README.md) (değiştirilmedi; mikrofonsuz PoC olarak güncel kalır). CAD: [poc85.scad](poc85.scad).
- Neden: [TELEFONSUZ_AJAN.md §2](../../docs/architecture/TELEFONSUZ_AJAN.md) ve [mikrofonlu PoC farkı araştırma notu](../../hardware/v10/research/poc-ses-ajani/README.md) (kutu sınaması: [fit.json](../../hardware/v10/research/poc-ses-ajani/fit.json)). Yazılım `REHBER_POC_VOICE=1` ile derlenir: [firmware/poc/README.md](../../firmware/poc/README.md#mikrofonlu-poc-rehber_poc_voice1).
- Kontroller: [check_poc85.py](../../scripts/mechanical/check_poc85.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc85.py](../../scripts/mechanical/print_check_poc85.py) → [print-check.json](print-check.json)
- Dilimleme denetimi: [slice_check_poc85.py](../../scripts/mechanical/slice_check_poc85.py) → [slice-check.json](slice-check.json); ayarlar [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) (v82'ninkiyle aynı)
- Önkol beşiği denetimi: [check_poc_ergo_cradle.py](../../scripts/mechanical/check_poc_ergo_cradle.py) → [cradle-check.json](cradle-check.json) ([aşağıda](#ergonomik-kavisli-önkol-beşiği))

![Mikrofonun ortasından kesit: kapakta pahlı ses deliği, köpük halka, cebinde mikrofon kartı; altta güvertede DRV2605L](preview/2-section-mic.png)

## v82'den farkı

v82'de ESP32-CAM'in boş pini yok. Ajanla konuşmak için mikrofon gerekiyor. Bu yüzden iki parça çıkıyor, iki parça giriyor ([araştırma notu](../../hardware/v10/research/poc-ses-ajani/README.md)):

| Değişiklik | Neden | Kasada |
|---|---|---|
| **Çıkar:** GY-NEO6MV2 GPS ve 25 × 25 mm yama anten | GPIO13 boşalır. Saat Wi-Fi'den (SNTP) gelir. | GPS rafı (güverte) kalır, üstü boşalır |
| **Çıkar:** BC337 titreşim sürücüsü (v82 montaj adımı 9) | GPIO12 boşalır | Motorun yanındaki yer boş kalır |
| **Ekle:** DRV2605L titreşim sürücüsü (Adafruit 2305; 25,8 × 17,8 × 4,6 mm) | ERM'i I²C ile, 3 V sınırlı, fren ve aşırı sürüşle sürer | Güvertede, GPS modülünün yerinde, 25,8 mm'si Y yönünde |
| **Ekle:** PDM MEMS mikrofon kartı (Adafruit 3492; 14,0 × 12,8 × 2,8 mm) | Bas-konuş, isteğe bağlı çevre sesi dinleme | Kapağın altında, eski anten yerinde, kapaktan sarkan basılı bir cepte |

Basılı parçalardan yalnız **iki kapak** ve **deneme tablası** değişti. Taban, raf, güverte, tambur, kubbe, tuş başlıkları, tuş plakası, 4524 ayağı ve pil tutucusu v82'yle aynı (STL hacimleri ve sınırları birebir aynı).

### Yerleşim

- **DRV2605L:** zarfı (kart + lehim + kablo çıkışı, her yanda 0,3 mm pay) X 8,0–26,4, Y 21,0–47,4, Z 17,2–22,1 mm. Güverteye ince (köpüksüz) bantla yapışır, v82'de GPS modülü gibi.
- **2. 470 µF kondansatör (`BST_CAP`):** yeri ve yüksekliği v82'deki gibi (X 15–27, Y 20,5–28,5, Z 22,4; kapağa 1,0 mm). Artık GPS modülünün değil, DRV2605L'nin üstünde; arada 0,3 mm köpük/Kapton ara pul (11,1 × 7,2 mm). Kondansatörün taban izinin %83'ü kartın kendisinin (yayımlanan ölçü), %89'u zarfın üstünde; yatık gövdenin alt çizgisinin %92,5'i kartın üstünde.
- **Mikrofon kartı:** X 9,3–23,3, Y 38,3–51,1, Z 27,4–30,2 mm. Üstü kapağın altından 1,2 mm aşağıda. Arada 1,5 mm kalınlıkta, 1,2 mm'ye sıkışan kapalı hücreli köpük halka var (Ø3,5 / Ø2,0 mm). Halka sesi delikten mikrofona yönlendirir ve kartı dudaklara bastırır.
- **Mikrofon cebi (iki kapakta da):** kapaktan sarkan iki ray (1,2 mm), arkada bir dayanak, önü açık. X 7,8–24,8, Y 38,0–52,6, alt yüzü Z 26,4 mm. Rayların altındaki 0,6 mm'lik dudaklar kartın 12,8 mm'lik kenarlarını taşır. Karta 0,3 mm yan boşluk bırakılır (v82'deki her modül–baskı geçmesi gibi). Kapak ters basıldığı için dudaklar rayların tepesinde 0,9 mm'lik çıkıntılardır.
- **Kart cebe önden (−Y) sürülür.** Arkaya doğru çıkamaz: kapağın arka dudağı 1,2 mm sarkıyor, köpük halka kadar. Kablolar kartın arka kenarındaki ped sırasından (varsayım; aşağıya bakın) dudakların arasından aşağı iner. Kart arka dayanağa dayanınca açık ucu bir Kapton bant şeridiyle kapatılır.
- **Ses deliği:** mikrofonun ortasının (varsayılan ses girişinin) tam üstünde, Ø1,5 mm, kapak boyunca. Kapağın üst yüzünde (baskıda ilk katman, yayılır) 0,6 mm'lik 45° pah var; üstte Ø2,7 mm. Deliğin çevresinde en az 6,35 mm kapak kalıyor (proje sınırı 1,2 mm). Kapak kalınlığı değişmedi (1,6 mm).
- **Geliştirme kapağı:** penceresinin sol arka köşesi (X ≤ 25,8, Y ≥ 37,0 mm) cebi taşıyan bir dil olarak kapalı bırakıldı. Pencere ≈%18,5 küçüldü (2139 → ≈1743 mm²). Kartın, raf ve güvertenin ön tarafının üstü açık kalıyor.

## Parça farkı

| | Parça | Adet | Not |
|---|---|---|---|
| Çıkar | GY-NEO6MV2 GPS modülü + 25 × 25 mm yama anten | 1 | |
| Çıkar | BC337 + 1 kΩ + 100 kΩ (makaron içinde titreşim sürücüsü) | 1 | GPIO12'deki 10 kΩ GND direnci kalır ([firmware](../../firmware/poc/README.md#mikrofonlu-poc-rehber_poc_voice1)) |
| Ekle | DRV2605L kartı (Adafruit 2305 ya da eşi) | 1 | IN/TRIG kart üstünde GND'ye köprülenir |
| Ekle | PDM MEMS mikrofon kartı (Adafruit 3492 ya da eşi) | 1 | SEL kart üstünde GND'ye köprülenebilir (o zaman kapaktan 4 kablo iner) |
| Ekle | Kapalı hücreli köpük, 1,5 mm; Ø3,5 / Ø2,0 mm halka | 1 | Kapağa yapışan yüzü yapışkanlı olabilir |
| Ekle | 0,3 mm köpük bant ya da iki kat Kapton, ≈11 × 7 mm | 1 | Kondansatörün altına |
| Ekle | AWG30 tel: 5 × ≈130 mm (mikrofon), 4 × ≈80 mm (DRV2605L), ERM uzatması 2 × ≈100 mm | | Mikrofon tellerinde kapak servisi için ≈60 mm pay |

## Bağlantı

[Araştırma notundaki](../../hardware/v10/research/poc-ses-ajani/README.md#bağlantı) tablo:

| Kart ucu | Nereye | Kasadaki yol |
|---|---|---|
| Mikrofon 3V / GND | 3V3 / GND | WMIC1 → WMIC2 → WG1 → güverte yarığı (WG2) → WA/WH → WL → MB alt yüzü |
| Mikrofon CLK | GPIO13 (eski GPS TX teli) | aynı yol |
| Mikrofon DATA | GPIO12 | aynı yol |
| Mikrofon SEL | GND | kartta köprü ya da aynı yol |
| DRV2605L VIN / GND | 3V3 / GND (firmware README'si VDD = Pil_SW diyor; ilk numuneden önce birine karar verin) | WDRV → WT3 → WT4 → WSV3 → WADS (raf) |
| DRV2605L SDA / SCL | GPIO14 / GPIO15 (ADS1115, MPU6050 ile aynı hat; 0x5A) | aynı yol, ADS1115'in I²C uçlarına |
| DRV2605L OUT+ / OUT− | ERM | WE → WF → WSV3 → WT4 → WT3 → WDRV (ya da WDRV2 boyunca kartın sağ kenarına) |

**Yeni kablo kanalları** (her biri bir kablo demetinin kullanabileceği boş hacim; [poc85.scad](poc85.scad) `WIRES`):

| Kanal | X | Y | Z | Ne geçer |
|---|---|---|---|---|
| WDRV | 8,0–14,9 | 17,5–21,0 | 17,25–22,3 | DRV2605L ön kenarından güverte kenarının üstünden WT3/WCAP'e: VIN, GND, SDA, SCL; ERM çifti |
| WDRV2 | 26,6–32,2 | 21,0–47,8 | 17,25–21,5 | DRV2605L'nin sağ yanı boyunca (ped kenarları yayımlanmadı) |
| WMIC1 | 10,0–22,6 | 47,6–53,4 | 21,45–26,35 | Mikrofon pedlerinden kapaktan aşağı, dudakların arasından, DRV2605L'nin arkasına |
| WMIC2 | 8,0–32,2 | 47,6–55,4 | 17,25–21,5 | Güvertede DRV2605L'nin arkası: mikrofon telleri ve kapak payı, WG1'e |

ERM'in yolu ≈80–90 mm (kanal kutularından tahmin): v82'de BC337'ye giden telleri ≈100 mm'ye uzatın.

**Kapakta artık kablo var.** Beş mikrofon teli kapaktaki karta lehimli. Kapağı kaldırıp kasanın yanına koyabilmek için her telde ≈60 mm pay bırakın; kapak kapalıyken bu pay WMIC2'de (güvertede DRV2605L'nin arkasında) halka olarak durur. Kanal hacmi 1160 mm³, 5 × 60 mm AWG30 teli bunun ≈%6'sı. Kapağı çekerek açmayın: önce vidaları sökün, kapağı dik kaldırın, telleri gözetleyerek yana yatırın.

## Montaj sırası

v82'nin 23 adımından 22 adım kalır ([check.json](check.json) `assembly_order`):

1. pil hücresi · 2. pil tutucusu · 3. kabloları lehimli ESP32-CAM-MB · 4. titreşim motoru · 5. PPG · 6. ön regülatör kartı · 7. 5 V servo yükselticisi · 8. pil anahtarı · 9. TP4056 · 10. MPU6050 · 11. delikli kart · 12. ara raf · 13. ADS1115 · 14. PAM8403 · 15. hoparlör · 16. GPS rafı (güverte) · **17. DRV2605L** (güverteye ince bant) · **18. 0,3 mm ara pul + 470 µF** (DRV2605L'nin üstünde, Kapton'la yalıtılmış) · 19. 4524 ayağı · 20. servo + kol + tambur · 21. tuş plakası · 22. ESP32-CAM

v82'den farklar:
- **Eski 9. adım (BC337 titreşim sürücüsü) yok.** ERM telleri motorda kalır, uzatılır ve 4. adımda WE/WF'ye yatırılır; uçları güverteye kadar serbest bekler.
- **17. adım** (eski 18, GPS modülü + anten): DRV2605L'nin dört teli (VIN, GND, SDA, SCL) ve ERM çifti kasa dışında lehimlenir, kart güverteye yapıştırılır. I²C telleri WDRV'den aşağı, raftaki ADS1115'in I²C uçlarına iner.
- **18. adım** (eski 19): kondansatör GPS modülünün yerine DRV2605L'nin üstündeki ara pula oturur.
- **Kapak (son):** kapak ters dururken köpük halka deliğin çevresine yapıştırılır; telleri lehimli mikrofon kartı mikrofon yukarı (deliğe) bakacak şekilde cebe önden sürülür, arka dayanağa kadar itilir, açık uç Kapton şeridiyle kapatılır. Teller WMIC1 → WMIC2 → WG1 → güverte yarığı → MB alt yüzü (GPIO12, GPIO13, 3V3, GND) yolundan gelir; servis payı WMIC2'de halka yapılır. Kapak dik indirilir (yoklama 80).
- [Birleştirme rehberi PDF'i](../v82-poc-dilimlenmis/montaj-rehberi/README.md) v82 içindir; v85 için yeniden üretilmedi.

## Kontroller

Hepsi v82'nin araçlarıyla, aynı eşiklerle çalıştırıldı. Hiçbir eşik gevşetilmedi.

| Denetim | Sonuç |
|---|---|
| Çakışma yoklamaları (modüller, kasa, tambur süpürmesi, kamera şeridi, kablo kanalları, ses yolu) | **30/30**, hepsi 0,0 mm³ |
| Montaj sırası (her parça yukarıdan önceki parçaların arasına iner) | **22/22** |
| Servis (parça, üstündekiler alınınca tek başına çıkar) | **9/9** |
| Destekler (parça 0,3 mm indirilince desteğine en az 0,25 mm³ değer) | **26/26** |
| Baskı toleransı (her modül yanlara 0,3 mm büyütülür) | **19/19** |
| Basılı parça – basılı parça ve ilk katman yayılması | **19/19** |
| Kasa %0,5 küçük basılırsa | **19/19** |
| Kablo ağı | Tek ağ; 17/17 parça bir kanala değiyor (DRV2605L → WDRV 0 mm, mikrofon → WMIC1 0,05 mm) |
| Kamera şeridi | v82 gibi geçti (70 mm A tipi; kapağa 1,10 mm) |
| Mikrofonlu fark sayıları (`voice`) | Mikrofon üstü – kapak altı 1,2 mm; delik–port hizası en kötü 0,3 mm (sınır 0,5); delik Ø1,5 mm, çevresinde en az 6,35 mm kapak (sınır 1,2); kondansatör izinin %83'ü kartta (sınır %75); tel payı kanal hacminin %6,1'i |
| Katman taraması ([print-check.json](print-check.json)) | 12/12 parça + tek tabla geçti. Kapaklarda yeni çıkıntılar (dudaklar) 0,9 mm |
| PrusaSlicer 2.9.2 ([slice-check.json](slice-check.json)) | 12/12 parça + 200 × 200 mm tek tabla (6 mm etekle `X: 14,77–185,22`, `Y: 14,32–185,67 mm`) **uyarısız** dilimlendi; ağlar kapalı, basılan yükseklikler parçalarla tutuyor |

Bütün [check.json](check.json) bu makinede 8 iş parçacığıyla 14 dk 43 sn sürdü.

**Yeni ya da değişen yoklamalar** (geri kalanı v82'dekiyle aynı ve aynı sonuçta):

| No | Ne denetler | Sonuç |
|---|---|---|
| 15 | **Ses yolu** (v82: GPS antenin üstünde yalnız kapak). Ø0,4 mm'lik bir ses yolu, varsayılan portun üstünde ve 0,5 mm kaydırılmış 4 yönde, halkadan ve iki kapaktan geçiyor. Mikrofon ile delik arasında hava dışında bir şey yok (parça, kanal, tambur, şerit). Delik (pahıyla) ve halka kartın sınırları içinde: delik mikrofondan başka bir şeyin üstünde değil | 0,0 mm³ |
| 12 | Geliştirme kapağının penceresi (mikrofon dili dışında kalan kısmı) açık | 0,0 mm³ |
| 18 | Bütün kablo kanalları boş (yeni WDRV, WDRV2, WMIC1, WMIC2 dahil) | 0,0 mm³ |
| 33 | DRV2605L güvertede (v82: GPS modülü) | 145,7 mm³ |
| 43 / 79 | Kondansatör ara pulda / ara pul DRV2605L'de (v82: kondansatör GPS modülünde) | 24,0 / 24,0 mm³ |
| 84 / 85 | Mikrofon kartı dudaklarda, kapalı kapak / geliştirme kapağının dili | 4,6 / 4,6 mm³ |
| 41 | Kulakları açık 4524 — DRV2605L, kondansatör, mikrofon, tambur, kasa, kanallar (v82: anten) | 0,0 mm³ |
| 75 / 76 | 4524 ayağı 0,3 mm büyük / ilk katmanı — DRV2605L, kondansatör, mikrofon (v82: GPS) | 0,0 mm³ |
| 80 | Kapak en son: cep, mikrofon ve halka yukarıdan inerken hiçbir parçaya ve kanala değmiyor | 0,0 mm³ |
| 81 | Mikrofon, halka ve cep — tambur süpürmesi (±45°, servo yığını ±0,9 mm, dikey ±0,65 mm), hareketli kamera şeridi, servo kolu, kondansatör ve pulu, 4524 ayağı, kulakları açık 4524, DRV2605L | 0,0 mm³ |
| 82 | Servis: kapak sökülünce kart cepten öne kayarak çıkıyor (iki kapak; yalnız dudaklara yüzey teması) | 0,0 mm³ |
| 83 | Kapağın ilk katmanı (üst yüzü) 0,35 mm yayılsa da ses yolu açık (iki kapak) | 0,0 mm³ |
| Montaj 17, 18 ve servis | DRV2605L ile kondansatör + pul iner ve tek başına çıkar | 0,0 mm³ |
| Tolerans 9, 10 | DRV2605L güvertede, mikrofon cebinde (iki kapak) 0,3 mm büyütülünce | 0,0 mm³ |

**Geçme payları** (en büyük yan büyüme, sonra hâlâ temiz): mikrofon cebinde **0,3 mm** (v82'deki en dar geçmelerle aynı: ESP32-CAM, TP4056, MPU6050, delikli kart, raf, kapak dudağı). DRV2605L ve kondansatör 0,6 mm'den fazla. Diğerleri v82'yle aynı.

## Baskı süreleri (PrusaSlicer 2.9.2)

| Parça | Adet | Süre | PETG | v82 |
|---|---|---|---|---|
| Taban | 1 | 3 sa 40 dk | 32,2 g | aynı |
| **Kapalı kapak** | 1 | **1 sa 5 dk** | **7,75 g** | 1 sa 3 dk, 7,4 g |
| **Geliştirme kapağı** | 1 | **33 dk** | **4,23 g** | 24 dk, 3,07 g |
| GPS rafı (güverte) | 1 | 19 dk | 2,1 g | aynı |
| Ara raf | 1 | 17 dk | 1,9 g | aynı |
| Servo kubbesi | 2 | 10 dk | 1,4 g | aynı |
| Tambur | 1 | 9 dk | 0,9 g | aynı |
| Adafruit 4524 ayağı | 1 | 8 dk | 0,8 g | aynı |
| Pil tutucusu | 1 | 6 dk | 0,73 g | aynı |
| Tuş başlıkları | 1 | 5 dk | 0,5 g | aynı |
| Tuş plakası | 1 | 3 dk | 0,3 g | aynı |
| **Kasa toplamı (ayrı baskılar)** | | **≈6 sa 45 dk** | **≈54,1 g** | ≈6 sa 33 dk, 52,6 g |
| Tek tabla (200 × 200 mm, etekle) | | 6 sa 41 dk | 54,06 g | 6 sa 29 dk, 52,55 g |
| Deneme tablası (K örneği dahil) | 1 | 46 dk | 5,2 g | 37 dk, 4,1 g |

Süreler genel bir Marlin yazıcısının hızlarıyla hesaplandı; sizin yazıcınızda farklı olur. Yalnız iki kapak basmak (v82 parçaları elinizdeyse) ≈1 sa 38 dk ve ≈12 g.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde. Önce `poc85-fit-test.stl` (yeni K örneği: kapaktan kesilmiş mikrofon cebi ve ses deliği; gerçek mikrofon kartını kabloları lehimli olarak sürüp deneyin), sonra:

| Dosya | Adet | v82'den farkı |
|---|---|---|
| `poc85-lid-closed.stl`, `poc85-lid-dev.stl` | 1+1 | Mikrofon cebi ve pahlı Ø1,5 mm ses deliği; geliştirme kapağında cebi taşıyan dil. Yükseklik 3,75 → 6,6 mm |
| `poc85-base.stl`, `poc85-drum.stl`, `poc85-deck.stl`, `poc85-adasup.stl`, `poc85-batret.stl`, `poc85-hood.stl` (2), `poc85-shelf.stl`, `poc85-caps.stl`, `poc85-keyplate.stl` | | v82 ile aynı; v82'den basılmış parçalar kullanılabilir |

Hepsi tek tablada: `poc85-build-plate.stl` (158,1 × 159,0 mm, v82 düzeni).

## Ergonomik kavisli önkol beşiği

10 Aralık 2026. CAD: [poc_ergo_cradle.scad](poc_ergo_cradle.scad) → [stl/poc85-ergo-cradle.stl](stl/poc85-ergo-cradle.stl) (baskı yönünde ters çevrilmiş, kasa dudağı tablada).

v82/v85 PoC kasası 70 × 63 mm düz tabanlıdır; doğrudan ince bileğe takıldığında yalnızca dar bir orta şerit cilde değer ve kasa yanlara sallanır. Bunu mevcut kasayı değiştirmeden hafifletmek için **geçmeli kavisli önkol beşiği** eklendi.

**Tasarım:** Bilek çizgisinin 6–8 cm yukarısındaki önkol sırtına oturan kavisli taban (`r_arm = 46 mm`; 36–56 mm parametrik, dışını SCAD'deki `assert` reddeder). 3 boyuna yarı-eliptik ter kanalı (≈0,40 mm derin, cilt yüzünde ≈2,7 mm geniş), orta 24 × 28 mm nefes penceresi, iki yanda cilde teğet 23 mm örgü kayış yuvaları, v82/v85 tabanına 0,35 mm geçme paylı dudak ve kayış kulağı açıklığı. Yan pah yatayla R 46'da ≈49°'dir (R 36'da ≈57°, R 56'da ≈43°).

**Otomatik denetim** ([check_poc_ergo_cradle.py](../../scripts/mechanical/check_poc_ergo_cradle.py) → [cradle-check.json](cradle-check.json)):

| Denetim | Sonuç |
|---|---|
| STL OpenSCAD'den yeniden üretildi | Geometri kayıtlı STL ile aynı (OpenSCAD üçgen sırasını her koşumda değiştirir; içerik aynıysa dosyaya dokunulmaz) |
| `trimesh` ağ denetimi | Tek gövde, kapalı, 0 açık / 0 manifold olmayan kenar; hacim **28,51 cm³**; 75,5 × 68,5 × 16,9 mm |
| `r_arm` = 36 / 56 mm (geçici klasörde) | İkisi de tek gövde ve kapalı (34,72 / 25,13 cm³); `r_arm = 30` `assert` ile reddedildi |
| Model ↔ CAD | STL'in cilde bakan yüzü (önkol silindiri + kanal yüzleri) konfor modeliyle 7 x ve 7 y istasyonunda karşılaştırıldı: boy/en farkı en çok 0,0 mm (R 46), 0,0 mm (R 36), 0,5 mm (R 56); sınır 1 mm. Ayak izi örtüşmesi ≥ 0,99, alt yüz yüksekliği farkı ≤ 0,05 mm |
| PrusaSlicer 2.9.2, [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) (%25 gyroid) | **24,16 g**, 2 sa 13 dk. Önceki "≈14–16 g" tahmini doğrulanamadı (%20 gyroid ile de 23,8 g) |
| Destek | **Gerekir.** Bu baskı yönünde kasa oturma tabanı tablanın 4,8 mm üstünde ≈3964 mm²'lik bir tavan olarak kalıyor; tablaya yalnız 511 mm²'lik dudak halkası değiyor. Desteksiz dilimde PrusaSlicer "Floating bridge anchors, Long bridging extrusions" uyarısı verip destek öneriyor. Otomatik destekle uyarısız: 25,45 g, ≈2 sa 19 dk (parça kütlesi yine ≈24,2 g). Önceki "desteksiz" notu yanlıştı |

**Analitik Winkler karşılaştırması** ([wear-comfort.json](../v84-hissedilmez/wear-comfort.json) → `poc_ergo_cradle`; önkol oranı 0,78, rahat 1,5 N kayış). Beşik modeli SCAD ölçülerinden türetilir: 64,5 mm alt kemer (cilde bakan yüz kenarda 63,75, ortada 68,25 mm; ortada önkol silindirinin tepesi kabuğun dik uç yüzlerine daha geç değer), yuvarlak köşeler, pencere, kayış yuvaları ve sığ oyuk olarak ter kanalları. Kütle 120 g PoC tahmini + 24,16 g dilimlenmiş beşik = 144,2 g. Ağırlık merkezi olarak kasanınki (ciltten 16,4 mm) alındı; beşiğin kendi alçak kütlesi yok sayıldı (sallanma için ihtiyatlı).

| | Temas oranı | Tepe basınç | Ortalama basınç | Boşluk P95 | Sallanma güvenlik katsayısı |
|---|---|---|---|---|---|
| **195 mm önkol** | %16,9 → **%40,7** | 5,96 → **2,81 kPa** (−%52,9) | 4,02 → 2,08 kPa | 18,75 → **1,23 mm** | 0,23 → **0,35** (< 1) |
| **175 mm önkol** | %18,1 → **%32,4** | 6,10 → **4,59 kPa** (−%24,8) | 4,11 → 2,85 kPa | 16,57 → **3,25 mm** | 0,21 → **0,33** (< 1) |

- **Sallanma çözülmedi.** Güvenlik katsayısı beşikle ≈1,5 kat artıyor ama iki önkolda da 1'in altında kalıyor (`rock_sf_below_1: true`). Modelde yürüyüşün 15 m/s² yanal ivmesinde kasa, beşikle birlikte, temas kenarından kalkabilir. Asıl neden 33 mm yüksek, ≈144 g kasanın yüksek ağırlık merkezi. Beşik basıncı dağıtır; sallanmayı durdurmaz.
- **175 mm önkolda tepe basınç** (4,59 kPa) hâlâ 4,3 kPa kılcal kapanma sınırının üstünde. `r_arm = 46` modelde daha geniş önkola (≈195 mm, sırt yarıçapı ≈44 mm) uyuyor. İnce önkol için küçük `r_arm` basılabilir; bu çeşitlerin basıncı modelde hesaplanmadı.
- Önceki sürümdeki sayılar (195 mm: %43,1 / 2,85 kPa / −%52,2 / 1,35 mm / 0,36; 175 mm: %35,3 / 4,64 kPa / −%23,9 / 3,56 mm / 0,35) modelin SCAD'den saptığı bir geometriyle hesaplanmıştı: 68,5 mm kemer ve tam kaldırılmış ±1,4 mm kanal şeritleri.

**Denetimi çalıştırma.** OpenSCAD ve PrusaSlicer [.tools/cad-debs](../../.tools/cad-debs) içindeki Debian paketlerinden geçici bir klasöre açılır. Bu klasör yeniden başlatınca silindiği için beşik denetimi `scripts/check.sh`'e eklenmedi. Konfor sayıları (`wear_comfort_check.py --check`) ve kahin ise `check.sh`'te koşuyor; beşik modeli SCAD'den saparsa onlar da yakalar.

```sh
D=/tmp/rehber-cad; mkdir -p $D
for f in .tools/cad-debs/*.deb; do case $f in *kicad_*|*python3-*) ;; *) dpkg-deb -x "$f" $D;; esac; done
OPENSCAD=$D/usr/bin/openscad PRUSA=$D/usr/bin/prusa-slicer \
  .tools/placement-python/bin/python scripts/mechanical/check_poc_ergo_cradle.py --strict
.tools/placement-python/bin/python scripts/mechanical/wear_comfort_check.py --check
```

Araç bulunamazsa betik bunu açıkça yazar, kayıtlı STL üzerinde ağ ve model denetimini yine yapar, `cradle-check.json`'u yazmaz. `--strict` verilirse 1 ile çıkar.

**Sınır:** Yalnız CAD, ağ, dilim ve analitik modelle sınandı. Fiziksel baskı, kasaya geçme ve kolda uzun süreli giyim denenmedi.

![baskı tablası](preview/build-plate.png)

![deneme tablası (sağda K: mikrofon cebi)](preview/1-fit-test.png)

## Doğrulanmayanlar

- **Gerçek kart ölçüleri.** DRV2605L ve mikrofon kartı için yayımlanan ölçüler kullanıldı (Adafruit ürün sayfaları); kumpasla ölçülmedi. Mikrofon cebi 0,3 mm yan boşlukla bu ölçülere göre çizildi: kart 14,0 mm'den büyükse cebe girmez. Önce deneme tablasındaki K örneğinde deneyin; ölçüler farklıysa `MIC_S`/`DRV2_S` değerlerini [poc85.scad](poc85.scad)'de düzeltip bütün kontrolleri yeniden çalıştırın.
- **Mikrofonun yeri ve ses girişinin yönü.** Mikrofon parçasının kart üstündeki yeri ve ses girişinin (port) hangi yüzde olduğu yayımlanmadı. Model, kartın ortasında ve yukarı bakan (üstten girişli) bir mikrofon varsayıyor. Gerçek kartta bakın: giriş alttaysa (kartta delik varsa) kart ters takılmaz, cep ve delik yeniden çizilir; giriş ortada değilse `MIC_PORT_OFF` girilir, delik onu izler.
- **Ped sırası.** Beş pedin kartın arka (14,0 mm'lik) kenarında olduğu varsayıldı; teller dudakların arasından iner. Pedler 12,8 mm'lik bir kenardaysa dudaklar lehimlere değer: cep yeniden çizilmeli.
- **DRV2605L ped kenarları** (I²C başlığı ve ERM uçları) yayımlanmadı; kanallar kartın önünden (WDRV) ve sağından (WDRV2) geçiyor. VIN'in 3V3'e mi Pil_SW'ye mi bağlanacağı belgeler arasında farklı (araştırma notu: 3V3; firmware README: Pil_SW).
- **Akustik kalite ölçülmedi.** Delik, köpük halka ve cep yalnız geometri olarak denetlendi. Kasa içi rezonans, servo ve hoparlör gürültüsü, deliğin tıkanması (ter, toz) ve ses tanıma başarısı denenmedi. Ø1,5 mm küçük bir delik; yazıcı küçük delikleri daralttığı için baskıdan sonra Ø1,5 mm matkapla açılması gerekebilir.
- **Kütle ve denge yeniden hesaplanmadı** (GPS + anten ≈12 g çıkar, iki kart ≈3 g girer; kapaklar 0,4–1,2 g ağırlaştı).
- **Baskı yapılmadı.** Dilimleme genel bir yazıcı profiliyle yapıldı. Dudakların (0,9 mm çıkıntı) ve 6,6 mm'lik kapağın gerçek baskısı, kartın cebe sürülmesi ve köpük halkanın sıkışması denenmedi.
- **Elektrik:** DRV2605L ve mikrofon gerçek donanımda denenmedi ([firmware README](../../firmware/poc/README.md), "ölçülmedi" listesi).
- v82'nin bütün açık maddeleri (tahmini modül ölçüleri, kamera şeridi ve soket yönü, 4524 ayağının altındaki desteksiz raf köşesi) aynen geçerli: [v82 Sınırlar](../v82-poc-dilimlenmis/README.md#sınırlar).
