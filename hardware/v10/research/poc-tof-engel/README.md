# PoC — baş ve göğüs hizası engel uyarısı (ToF sensörü)

Tarih: 5 Aralık 2026. Yazılım: [ObstacleRanger.h](../../../../firmware/sensors/ObstacleRanger.h), [PocRuntime.h](../../../../firmware/poc/PocRuntime.h), [RehberPoc.ino](../../../../firmware/esp32/RehberPoc/RehberPoc.ino) ve sürücü [Vl53l1x.cpp](../../../../firmware/esp32/RehberPoc/Vl53l1x.cpp). Kasa: [v82](../../../../mechanical/v82-poc-dilimlenmis/README.md) (değiştirilmedi). Malzeme listesi: [v74](../v74-poc-malzeme/README.md) (değiştirilmedi).

## Neden

Beyaz baston yerdeki engeli bulur. Göğüs ve baş hizasında çıkıntı yapan engelleri (açık dolap kapağı, kamyon aynası, alçak dal, tabela) kaçırır. REHBER hattındaki hiçbir üründe engel algılama yok. Rakiplerde var:

- **Sunu Band** bilekte sonar kullanır. Menzili "4 m'ye kadar" verilir; engel yaklaştıkça titreşim güçlenir ([New Atlas](https://newatlas.com/sunu-band-blind/50770)). MIT Technology Review fiyatını 299 $ olarak yazmış ([2017](https://www.technologyreview.com/2017/08/04/150141/a-smart-watch-to-help-blind-people-navigate/)). Titreşim sıklığının da arttığı ve ürünün hâlâ satıldığı doğrulanamadı.
- **WeWALK** akıllı bastonu, öndeki ultrasonik sensörle göğüs hizası üstündeki engelleri haber verir ([IAPB tanıtım sayfası](https://valuedsupplier.iapb.org/media/uploads/2023/05/WeWALK-1-Pager-21.01.2023.pdf)). Algılama mesafesi 80–250 cm ([AskJAN](https://AskJAN.org/vendors/WeWALK.cfm)).

PoC'de yaklaşım şu: önkol öne tutulunca sensör ele doğru bakar. Engel yaklaştıkça titreşim darbeleri sıklaşır ("dokunsal sonar"). Acil bölgeye girişte güçlü bir uyarı gelir.

## Sensör seçimi

Belirleyici kısıt pinlerde. ESP32-CAM'in boş GPIO'larının hepsi kullanılıyor ([EspCamBoard.h](../../../../firmware/poc/EspCamBoard.h): 2, 4, 12, 13, 14, 15). Yeni bir sensör ancak mevcut I²C hattına (GPIO14/15) eklenebilir.

| Sensör | Menzil | Görüş alanı | Akım (ölçüm sırasında) | Arayüz / pin | Boyut | Türkiye fiyatı ve stok (5 Ara 2026) | Karar |
|---|---|---|---|---|---|---|---|
| **VL53L1X** (ToF, tek bölge) | Karanlıkta uzun kipte 360 cm; güçlü ortam ışığında uzun kipte 73 cm, kısa kipte 135 cm | 27° | 16 mA tipik, 18 mA en çok; bekleme 5 µA | I²C 0x29, ek pin gerekmez | Yonga 4,9 × 2,5 × 1,56 mm; Pololu kartı 13 × 18 × 2 mm | Robotistan (Pololu kartı) **1.479,85 TL, stokta**; Motorobit TOF400C **592,80 TL, stokta**; Direnc.net TOF400C 520,20 TL, stokta yok | **Seçildi** |
| VL53L5CX (8 × 8 bölge) | 400 cm; 8 × 8 kipte 15 Hz'de karanlıkta 3,5 m, 5 klx ışıkta 1,1 m | 65° köşegen (45° × 45°) | ≈95 mA tipik (sürekli kipte 313 mW) | I²C | — | Bakılan mağazalarda bulunamadı | Akım 400 mAh pil için fazla, stok yok |
| VL53L4CD | 0–120 cm; kapalı havada dışarıda ≈55–60 cm | 18° | En çok 24 mA | I²C | — | Bakılan mağazalarda bulunamadı | Yürüme için kısa |
| HC-SR04 (ultrasonik) | 2–400 cm | ≈15° koni | 15 mA, **5 V** | Trig + Echo: **2 GPIO**; 5 V Echo için bölücü gerekir | ≈45 × 20 mm | Robotistan 65,10 / Direnc.net 61,20 / Motorobit 71,76 TL, stokta | Boş pin yok, 5 V |
| US-100 (ultrasonik, 3,3 V çalışır) | ≈2–450 cm | ≈15° | — | UART veya Trig/Echo: 2 pin | ≈45 × 20 mm | Robotistan 204,59 TL, stokta | Boş pin yok |
| HLK-LD2410 (24 GHz mmWave) | 0,75–6 m, 0,75 m çözünürlük | ±60° | ≈80 mA ortalama, 5 V | UART 256000 baud: 2 pin | ≈7 × 35 mm | Robotistan LD2410B 593,49 TL, Motorobit LD2410C 530,40 TL, stokta | İnsan varlığı sensörü; duran duvara mesafe için tasarlanmamış (üretici kılavuzundan çıkarım) |

Kaynaklar: ST veri sayfaları — [VL53L1X DS12385](https://www.st.com/resource/en/datasheet/vl53l1x.pdf), [VL53L5CX DS13754](https://www.st.com/resource/en/datasheet/vl53l5cx.pdf), [VL53L4CD DS13812](https://www.st.com/resource/en/datasheet/vl53l4cd.pdf). Ayrıca [HC-SR04](https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf) ve HLK-LD2410 kullanım kılavuzu V1.02.

Mağaza bağlantıları:
- [Robotistan VL53L1X (Pololu)](https://www.robotistan.com/vl53l1x-time-of-flight-mesafe-sensoru)
- [Motorobit TOF400C](https://www.motorobit.com/tof0400c-vl53l1x-4m-mesafe-sensor-modulu)
- [Direnc.net TOF400C](https://www.direnc.net/tof400c-400cm-lazer-mesafe-sensoru)

Stok, sayfanın ham HTML'indeki JSON-LD alanından okundu: `"availability":"https:\/\/schema.org\/InStock"`. Robotistan ve Direnc.net şablonunda "Tükendi" yazısı her zaman bulunduğu için ona bakılmadı. Motorobit'in JSON-LD fiyatı KDV hariç (494,00 TL); tabloda sayfadaki KDV dahil fiyat var. Özdisan otomatik okumaya 403 döndürdüğü için denetlenemedi. Robotistan'daki `cjmcu531-vl53l1x-...` adresi artık **VL53L0X** satıyor; o ürün alınmamalı.

**Öneri:** Robotistan'daki Pololu kartı. Üzerinde 2,8 V regülatör ve SDA/SCL seviye çeviricisi var, ürün sayfası da açık. Motorobit TOF400C üçte bir fiyatına. Ancak ilanda regülatör, XSHUT ve GPIO1 bilgisi yok; ölçüsü 20 × 12 × 15 mm yazıyor ve bilek için büyük. Sipariş günü stok yeniden okunmalı.

**VL53L1X'in sınırları:**
- Güneş ışığında menzil çok düşer: veri sayfasında uzun kipte 360 cm'den 73 cm'ye iner. Dışarıda yalnız yakın engel uyarısı beklenmeli.
- Kızılötesi ışık camdan geçer. Cam kapı ve vitrin görülmeyebilir.
- Çok koyu ya da parlak yüzeylerde dönüş zayıflar.

Ultrasonik sensörün güneşte ve camda üstünlüğü var. Ancak PoC kartında ona pin kalmıyor. Son tasarımda (v61–v64) yeniden değerlendirilmeli.

## Bağlantı ve I²C paylaşımı

| Modül pini | Nereye | Not |
|---|---|---|
| VIN | 3V3 (MPU6050/ADS1115 ile aynı uç) | Pololu kartında 2,8 V regülatör var |
| GND | Ortak GND | |
| SDA | GPIO14 | Mevcut hat |
| SCL | GPIO15 | Mevcut hat |
| XSHUT | **Bağlanmaz** | Boş GPIO yok; modül kendi direnciyle açık tutar, adres 0x29'da kalır |
| GPIO1 (kesme) | **Bağlanmaz** | "Veri hazır" bilgisi I²C'den yoklanır (`GPIO__TIO_HV_STATUS`) |

- **Adresler çakışmıyor:** ADS1115 0x48, MAX30102 0x57, MPU6050 0x68, VL53L1X 0x29. Kameranın SCCB hattı ayrı I²C birimi kullanır (port 1, GPIO26/27); `Wire` port 0'dadır.
- **Hat hızı:** Yazılım hattı 400 kHz'te açar. Dört modülün çekme dirençleri paralel bağlanır. Masa testinde SDA–3V3 direnci ölçülmeli: toplam 1 kΩ'un altına inerse bir modülün çekme direnci sökülmeli. MAX30102'nin 3,3 V uyarısı geçerli: önce tek başına denenir (v74).
- **Açılışta algılama:** `Vl53l1x::begin()` önce 0x29'u yoklar, sonra model kimliğini (`0xEACC`) okur. Sensör yoksa cihaz "Engel sensörü takılı değil. Engel uyarısı kapalı." der ve engel kipi kapalı kalır. Bu cümle LittleFS'te ses dosyası yoksa uyarı tonu olarak çalınır.
- **Sürücü:** Üçüncü taraf kütüphane kullanılmadı. ST'nin ULD dizisi (kimlik, açılış, varsayılan yapılandırma, uzun kip, 33 ms bütçe, 50 ms periyot, veri hazır, mesafe ve durum) doğrudan yazıldı. 91 baytlık varsayılan yapılandırma tablosu, stm32duino/VL53L1X içindeki ST kaynağıyla bayt bayt karşılaştırıldı ve aynı çıktı. Lisans: BSD-3-Clause; not `Vl53l1x.cpp` içinde.

## Pil süresine etkisi (hesap, ölçüm değil)

Taban değer v74 listesindeki hesaptan alındı: GPS ve amfi kapatılamıyor, ortalama ≈150–180 mA, 400 mAh pille ≈2–2,5 saat. Sensör 3,3 V hattından (TPS7333 doğrusal regülatörü) beslendiği için pilden çektiği akım, kendi akımına eşittir.

- VL53L1X sürekli ölçümde (20 Hz, 33 ms bütçe), en kötü durum: **+18 mA**. Ölçümler arasındaki boşta kalma payı hesaba katılmadı.
- Kullanılabilir kapasite ≈%90 alındı: 400 × 0,9 = 360 mAh.

| | Ortalama akım | Süre (360 mAh) |
|---|---|---|
| Sensörsüz | 150–180 mA | 360 / 180 = **2,0 sa** … 360 / 150 = **2,4 sa** |
| VL53L1X ile | 168–198 mA | 360 / 198 = **1,82 sa** … 360 / 168 = **2,14 sa** |
| Fark | +18 mA (%10–12) | **−11 … −16 dk** |

Titreşim ayrıca akım çeker. Motorun ≈80 mA çektiği varsayıldı (tahmin, ölçülmedi); görev oranı en çok %71 ile sınırlı.
- **Acil bölge** (70 ms darbe / 110 ms): ≈80 × 0,71 × 70/110 ≈ **36 mA**. Bu bölge yalnız engel 0,8 m'den yakınken ve yürürken çalışır.
- **Yakın bölge** (50 ms / 160–470 ms): ≈6–18 mA.
- **Ayakta dururken** periyodik darbe yok.

Sonraki adım (yazılmadı): kullanıcı yürümezken sensörü durdurmak (`stop()`) ya da periyodu 100 ms'ye çıkarmak. İkisi de ortalama akımı yarıdan fazla düşürür.

## v82 kasasında yeri

**Dürüst durum:** Basılmış v82 kasasında ToF penceresi yok. Ön duvar dolu: nabız sensörü, regülatör kartı, titreşim motoru, tuşlar ve anahtar orada. Mekanik dosyalar bu çalışmada **değiştirilmedi**.

Sensörün yönü şöyle olmalı: kayış kulakları kasanın X uçlarında, bu yüzden önkol ekseni kasanın Y yönü. Sensör önkol boyunca **ele doğru** bakmalı. Yaklaşık 10° yukarı eğik olursa baş hizası öne çıkar.

**En küçük değişiklikler:**

1. **Şimdi (PoC denemesi, kasa dosyası değişmez):**
   - Pololu kartı (13 × 18 mm), kayışın el tarafında kasanın hemen önüne takılan küçük bir kılıfa ya da klipse konur. Çift taraflı bant da kullanılabilir.
   - Dört ince kablo **geliştirme kapağının** büyük penceresinden (`DEV_WIN`) içeri girer ve ADS1115 / MPU6050'nin I²C uçlarına lehimlenir.
   - Kapalı gösterim kapağında kablo çıkışı yok. Bu kapakla denenecekse kablo için elle Ø2 mm bir delik gerekir; yeri parçalar gelince seçilmeli.
   - Klips kayışın açısına göre eğilebildiği için sensör yönü ayarlanabilir.
   - Lensin önü açık bırakılmalı: koruyucu folyo sökülür, önüne pencere konmaz.
2. **Sonraki kasa sürümü:**
   - El tarafındaki duvara en az ≈6 × 4 mm'lik bir açıklık açılır. Sensör yüzü duvarla aynı düzleme gelmeli, ki 27°'lik koni duvar kalınlığına (1,8 mm) çarpmasın.
   - Kart arkadan iki pimle tutulur.
   - Pencereye kapak camı konacaksa ST'nin kapak camı ve çapraz konuşma (crosstalk) kalibrasyonu adımları eklenmeli; bu sürücüde yok.
   - Değişiklikten sonra `check_poc82.py`, `print_check_poc82.py` ve `slice_check_poc82.py` yeniden çalıştırılmalı.
   - Kablo kanalı da modele eklenmeli.

## Yazılımın davranışı

[ObstacleRanger.h](../../../../firmware/sensors/ObstacleRanger.h), host testi [obstacle_ranger_test.cpp](../../../../tests/media/obstacle_ranger_test.cpp).

- **Bölgeler (standart profil):**
  - acil < 0,8 m
  - yakın < 1,5 m
  - uzak < 2,5 m
  - 150 mm histerezis
- **Profile göre:**
  - çocuk ve yaşlı: acil 1,0 m, yakın 1,8 m, uzak 3,0 m (daha erken uyarı)
  - uzman: 0,6 / 1,2 / 2,0 m; uzak bölgede darbe yok
- **Darbe periyodu:** uzakta ≈900 ms, acilde 110 ms.
- **Süzgeç:** son üç geçerli okumanın ortancası alınır. ST durum kodlarından sigma hatası, dolanma (wrap-around) ve ilk ölçüm atılır; "sinyal yok" okuması "boş" sayılır.
- **Geometri:** isabet noktasının yüksekliği = sensör yüksekliği + mesafe × sin(eğim).
  - Zemin denetimi 5 Aralık 2026'dan beri koninin merkezini değil **en alt ışınını** (eksen − 13,5°) kullanır. Sensör yüksekliği de önkolun dirsek çevresinde dönmesiyle değişir (önkol = `sensorHeightMm`/4 varsayımı). Eski formül, kol yavaşça aşağı inerken koninin alt kenarının gördüğü zemini "acil engel" sayıyordu. Benzetimde yanlış alarm 10 dakikada 1,3–5,3'ten 0,03–0,25'e indi ([benzetim ölçümü](../../../../firmware/sensors/README.md)).
  - 0,3 m'nin altı zemin ya da kaldırım sayılır; orası bastonun işi.
  - 2,1 m'nin üstü tavan sayılır.
  - 1,1 m ve üstü "baş hizası" diye işaretlenir. Acil girişte bu durumda "Baş hizasında engel." denir.
- **Susturma:** önkol yere bakarken (eğim < −50°), hızlı sallanırken (> 150°/s) ve sallanmadan sonraki 250 ms boyunca uyarı verilmez. Ayakta dururken yalnız acil bölgeye giriş bir kez bildirilir. Okuma sırasında ve cevap okunurken engel kipi kapalıdır.
- **Öncelik:** Acil engel uyarısı navigasyon, bekleme ve saat titreşimlerini keser. Düşme, SOS ve duman alarmlarını kesmez.

## Normal hedefe (v84) taşınması

PoC'de sensör kayışa takılan bir ek parçadır. Normal hedefte (mekanik `v84-hissedilmez`, elektrik `v63` CP-SAT mimarisi) gövdenin içine girmesi için gerekenler aşağıdadır. Bu bölüm bir tasarım önerisidir; KiCad, CAD ve pil ölçümü yapılmadı.

- **Parça:** VL53L1X yongası (4,9 × 2,5 × 1,56 mm), ana kartın önkol yönündeki (ele bakan) kenarına. v84 gövdesi kenarda ≈7,3 mm yüksek olduğu için yonga yüksekliği sorun değil. VL53L5CX ≈95 mA çeker; 240 mAh pil için fazla. VL53L4CD'nin dış ortam menzili ≈55–60 cm; yürüme uyarısı için kısa.
- **Pencere:** Ön duvarda ≈3 × 6 mm'lik bir açıklık, kızılötesine geçirgen kapakla. ST, kapak camı kullanılırsa çapraz konuşma (crosstalk) kalibrasyonu ister; bu, montaj sonrası bir kez yapılır. Kamera penceresinden ayrı olmalı: kamera 40° eğik ve mahremiyet kapağı kapalıyken ToF yine çalışmalıdır.
- **Bakış yönü:** Kol öne uzatılınca (eli işaret eder gibi) sensör ileri bakar. Kol yanda sarkarken yere bakar; bu durumda `ObstacleRanger` uyarı vermez (IMU eğim kapısı).
- **Pin:** I²C hattına 0x29 adresiyle girer: LIS2DW12, MAX30101 ve TMAG5273 adresleriyle çakışmaz. `v63` CP-SAT yerleşiminde tek boş pin `GPIO43`'tür (37 pin atanmış, [PROJE_RAPORU Tablo 3](../../../../docs/tubitak-2204a/PROJE_RAPORU.md)). Bu pin sensörün XSHUT ucuna verilmeli: sensör kapalıyken akım 5 µA'e iner ve adres çakışmasında yeniden adresleme yapılabilir.
- **Pil hesabı:** v84 2 × 451230 ≈ 240 mAh. 72 saatlik hedef için ortalama akım ≈ 240 / 72 = 3,33 mA olmalı.
  - Sürekli açık sensör tek başına 16–18 mA çeker; bu, hedefin 5 katı. Bu yüzden normal hedefte sensör **yalnız yürürken, engel kipi açıkken ve kol kalkıkken** çalışmalı.
  - Varsayım: günde 1 saat yürüme, bunun %25'inde kol kalkık. 18 mA × 0,25 sa = 4,5 mAh/gün = ortalama **0,19 mA**. 72 saatte ≈ 13,5 mAh, pilin ≈ %5,6'sı.
  - Kol kapısı olmadan (yürürken hep açık): 18 mAh/gün = ortalama 0,75 mA, 72 saatte ≈ 54 mAh (pilin ≈ %22'si). Kapı bu yüzden zorunludur.
- **Yazılım:** `ObstacleRanger.h` donanımdan bağımsızdır; v84 hedefinde yalnız sürücü ve XSHUT güç kapısı eklenir. IMU zaten var (LIS2DW12).
- **Cam ve güneş:** VL53L1X camı görmez; güneşte menzili 73 cm'ye düşer. Normal hedefte bu sınır kullanıcıya takma rehberinde söylenmeli: "Engel uyarısı bastonun yerine geçmez; cam kapıyı göremez."

## Sınırlar

- Hiçbir parça alınmadı ve takılmadı. Fiziksel ölçüm yapılmadı.
- Eşikler bilekte denenmedi. Algılama oranı iddia edilmiyor.
- Sürücü yalnız ESP32 için derlendi; gerçek VL53L1X ile çalıştırılmadı.
- MPU6050 eksen yönü (`REHBER_IMU_TOF_AXIS`, `REHBER_IMU_TOF_SIGN`) modülün kasadaki yönüne bağlı. İlk denemede seri günlükteki eğim değeriyle doğrulanmalı.
- Stok ve fiyatlar 5 Aralık 2026'da okundu. Sipariş günü yeniden bakılmalı.
