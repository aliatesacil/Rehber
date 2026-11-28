# Kamera devresi — doğrulanmamış donanım taslağı

[Yeni deneysel OV3660 profili](../research/ov3660-profile/README.md) güç sırası, 16 bit SCCB, kimlik kontrolü ve ayrı 1,5 V çekirdek şeması içerir. Varsayılan firmware/aktif kart OV2640 kalır. Aşağıdaki eski uyumsuzluk açıklamaları varsayılan profili anlatır; OV3660 deneysel profili artık derlenir, fakat modül ve fiziksel çalışma onaylanmadı.

Yeni mekanik alternatif: [OV3660 şekil ve geçiş incelemesi](../research/ov3660-camera/README.md). Aktif M0031 yerine henüz seçilmedi. Mevcut 1,3 V çekirdek, güç sırası ve SCCB sürücüsü bu adayla uyumsuzdur; yalnız pin/net işlev eşleşmesi doğrulandı. Seeed'in OV2640'dan geçiş bildirimi nedeniyle tedarik ömrü de yeniden değerlendirilmelidir.

Ortak elektrik projesine 46 eleman eklendi. M0031 OV2640 kamera için üç besleme, 8 bit görüntü hattı, saat/kontrol çeviricileri ve SCCB izolasyonu bulunur. Bütün yeni footprint'ler kart dışında yerleşim bekler. **47 × 41 × 9,85 mm kasaya tam sığma, görüntü yakalama ve yazı okuma kanıtlanmadı.**

| İşlev | Aday parça | Karar |
|---|---|---|
| IO beslemesi | TPS7A2018PDQNR | 1,8 V; aktif deşarj |
| Analog besleme | TPS7A2028PDQNR | 2,8 V; aktif deşarj |
| Çekirdek beslemesi | TPS7A2013DQNR | 1,3 V; aktif deşarj yok, 10 kΩ bleeder |
| DVP veri/senkron | 3 × TXU0104RUTR | Kamera 1,8 V → işlemci 3,3 V |
| XCLK/PWDN/RESET | TXU0104RUTR | İşlemci 3,3 V → kamera 1,8 V |
| SCCB | TCA9406DCUR | İki yönlü, reset bırakıldığında etkin |
| 24 pin FFC | F32R-1A7H1-11024 | 0,5 mm adım, alt kontak, 2 mm yükseklik; eşleşme doğrulanmadı |

OV2640'ın [üretici veri sayfası V2.2](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf) çekirdek beslemesini nominal **1,3 V**, aralığını 1,24–1,36 V verir. Eski 1,2 V değeri kullanılmadı. [M0031 üretici sayfası](https://www.arducam.com/arducam-ov2640-camera-module-2mp-mini-ccm-compact-camera-modules-compatible-with-arduino_m0031esp32-esp8266-development-board-with-dvp-24-pin-interface_.html) de 1,3 V belirtir. Modülün iç EVDD/regülatör bağlantısı ve lensin yazı okuma mesafesi ayrıca doğrulanmalı.

[TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) DQN pinleri OUT1/GND2/EN3/IN4/EP5'tir. Her giriş ve çıkışta 2,2 µF/10 V X5R 0603 adayı ve soket yakınında 100 nF kullanılır. Üretici etkin çıkış kapasitansı için en az 0,47 µF ister; BOM notunda 0,5 µF alt sınırı kullanıldı. Kesin kapasitör kodu ve DC bias/sıcaklık etkisi seçilmedi. 1,3 V parçada P eki yoktur; aktif deşarj varmış gibi davranılmamalı. 10 kΩ × 2,2 µF = 22 ms nominal zaman sabiti, 250 ms bekleme ise yalnız yazılım tasarım adayıdır; modül kapasitesi ve ölçüm olmadan garanti değildir.

DQN maskesi üretici çizimine göre adaydır. Bakır aralığı yaklaşık 0,1196 mm olduğundan yalnız U701/U702/U703 footprint'lerinde 0,10 mm açıklık kuralı kullanılır. Kartın varsayılan kuralı 0,15 mm kalır. Maske tanımlı ped, pasta, termal yapı ve 0,10 mm üretim prosesi onaylanmadı. Core LDO'nun 60 mA örnek yükte yaklaşık 0,12 W kaybı tam termal doğrulama yerine geçmez.

[TXU0104](https://www.ti.com/lit/ds/symlink/txu0104.pdf) için veri sayfasının RUT0012A land çizimi kullanıldı; farklı TXB0104 land pattern'i kullanılmadı. DVP çıkışlarında ve XCLK'te 22 Ω seri direnç adayları vardır. PCLK/veri gecikme farkı, iz uzunluğu, ESP32 giriş zamanlaması ve çalışma frekansı test edilmedi. Kamera D9..D2 pinleri işlemci D7..D0'a bağlanır; sensör D1/D0 ve STROBE kullanılmaz.

[TCA9406](https://www.ti.com/lit/ds/symlink/tca9406.pdf) kapalı kamera ile ortak I²C hattını ayırır. A tarafı 1,8 V, B tarafı 3,3 V, OE kamera RESET_N komutudur. Dahili 10 kΩ ve harici 4,7 kΩ pullup'ların toplam akımı/yükselme süresi modül üzerinde kontrol edilmeli. Kamera ve IO expander erişimleri aynı bus sahibi tarafından sıralanmalıdır.

OmniVision [Hardware Application Notes 1.04](https://w.electrodragon.com/w/images/1/1b/OV2640_Camera_Module_Hardware_Application_Notes_1.04.pdf) ayrı raylar için DOVDD → DVDD → AVDD açılışını, ters sırayla kapanışı tarif eder. RESET düşük tutulmalı; son besleme kararlı olduktan en az 3 ms sonra reset bırakılmalı, SCCB öncesinde en az 3 ms daha beklenmelidir. Kapanışta XCLK düşük olmalı. **Bu sıra taşınabilir [CameraPower sürücüsüne](../../../firmware/esp32/RehberV10/CAMERA_POWER.md) uygulandı; ESP32 saat/kimlik devreye alma programı derlendi; DMA/JPEG entegrasyonu derlendi; gerçek kamera testi henüz yoktur.** Besleme rampaları ölçülmedi.

[Amphenol soket sayfası](https://www.amphenol-cs.com/product/f32r1a7h111024.html) alt kontak ve 2 mm yüksekliği doğrular. Üretici çizimi indirmesi HTTP403 verdiği için stock KiCad footprint'i çizimle görsel karşılaştırılmadı. Pin1 yönü, modül FFC temas yüzü, büküm yarıçapı ve kamera optik ekseni açık kalır. 2 mm soket alt yüzün 1,4 mm rezervine sığmaz; üst yüzde gerçek yerleşim gerekir.

`scripts/hardware/check_v10_camera.py` dışa aktarılan pin/net eşleşmelerini, gerilim alanlarını, seri dirençleri, bazı land ölçülerini ve yerel/varsayılan açıklık kurallarını denetler. Bu kontrol geçer; taşınabilir güç sürücüsünün host testleri de gerçek hedef derlemesi, görüntü/OCR testi veya tam mekanik uyum anlamına gelmez.


## İnce soket ve yerleşim kararı — 3 Ekim 2026

Küçük çevirici paketi incelemesi: [TXU0104DTRR aday footprint'i](../research/txu-dtr-candidate/README.md) ve ayrı KiCad inceleme kartı eklendi. Nominal gövde 1 × 1,7 mm, azami yükseklik 0,4 mm; dört RUT gövdesine göre toplam 6,8 mm² nominal gövde alanı farkı vardır. Özel bakır/pasta şekilleri PDF vektörlerinden referans olarak aktarıldı; KiCad'dan okunan en dar bakır aralığı 0,174089 mm'dir. Üretici CAD'i ve montaj doğrulaması açık olduğundan aktif U704–U707 hâlâ RUT paketidir. Çeviricilerin kaldırılması için doğrudan IO seviye/zamanlama ve kapalı beslemeye geri akım davranışı doğrulanmadı. Tam kamera yerleşimi tamamlanmadı.

Kamera üreticisi eşleşen soket olarak F32R-1A7H1-11024'ü belirtir. [Amphenol F32R/F32Q kataloğu](https://cdn.amphenol-cs.com/media/wysiwyg/files/documentation/datasheet/flex/ffc_fpc_050mm_f32r_f32q.pdf), 0,30 mm kablo sınıfını doğrular. M0031'in temas ucu, takviye ve çıkış çizimi hâlâ elde değil; bu bilgi kablonun tüm ölçülerini kanıtlamaz.

**İncelenecek küçük aday: [Hirose FH34SRJ-24S-0.5SH(50)](https://www.hirose.com/en/product/p/CL0580-1255-6-50).** Üreticiye göre gövde 14 × 3,8 × 1,0 mm; 24 temas, 0,5 mm adım, üst/alt temas ve 0,30 ± 0,03 mm kablo içindir. `(50)` standart, `(99)` deneme makarası kodudur. Daha ince FH19C ise 0,20 ± 0,03 mm kablo ister; mevcut kamera için doğrudan muadil kabul edilmedi. FH19SC üretici listesinde yeni tasarımlara önerilmiyor.

[Üretici FH34 kataloğunda](https://www.hirose.com/en/product/series/FH34SRJ/documents?path=%2Fapi%2Fv1%2Fseries%2FFH34SRJ%2Fdocuments%2Fproduct_series_catalog%2Fcontent%3Flang%3DEN) 24 pin için B/E/F/G = 11,5/13,1/13,9/12,5 mm. Sinyal landı 0,3 × 0,8 mm, pasta açıklığı 0,25 × 0,65 mm, önerilen stencil 0,1 mm. Daha eski üretici çiziminin dağıtıcı kopyası görsel incelendi; boyutlar güncel çevrimiçi katalogla karşılaştırıldı. Güncel müşteri çizimi ve pin1/alt temas yönü görsel doğrulanmadığından aktif elektrik footprint'i değiştirilmedi. Aynı pin sayısı ve adım, aynı pin sırası veya eşleşme garantisi değildir.

[Alan hesabı](../research/camera-connector-fit.json) üç senaryo içerir: yalnız nominal gövde, **14,8 × 4,3 × 1,2 mm varsayılan montaj kutusu**, kutuya 2,5 mm varsayılan kablo erişim uzantısı. İkinci kutu 63,6 mm²'dir; mevcut J701'in 137,4 mm² montaj sınırı kutusundan yaklaşık %53,7 küçük görünür. Bunlar farklı güven payları içeren alan tahsisleridir; onaylı montaj alanı tasarrufu veya tam cihaz sığma kanıtı değildir.

Hiçbir senaryo mevcut sabit yerleşimde doğrudan boşluk bulmadı. Belirli büyük modül/anten/ses rezervlerini sabit tutan 0,25 mm taramada en düşük parça sayılı kapalı-kutu adayı alt yüzün sol kolundadır: merkez **11,4 / 36,65 mm**, PCB koordinatı **111,4 / 136,65 mm**. R5, R7, Q1, L1 ve C4 ile çakışır. Kablo erişim kutulu ayrı aday sekiz parçayla çakışır. Bu parçaların taşınabileceği veya şarj devresinin yeniden çizilebildiği henüz kanıtlanmadı; kamera şeridinin bu konuma yetişmesi de açık.

[Çakışma haritası](../research/camera-connector-fit.png) hangi parçaların birlikte yeniden yerleştirilmesi gerektiğini gösterir. Saklanan aday kutuları, taramadan bağımsız kesin L-kart sınır eşitsizlikleri ve tekrar hesaplanan parça kesişimleriyle kontrol edildi. Bakır/via açıklığı, FPC, açık kilit erişimi, gerçek kasa toleransları ve elektrik çalışma testi kapsam dışıdır. [Kaynak ve kabul durumu](../research/camera-connector-sources.json). Aktif J701 hâlâ Amphenol adayıdır; tam kamera bağlantısı bitmedi.

Yeni yerleşim incelemesi: [dört TXU0104 ve sekiz bypass grubu](../research/camera-bypass/README.md), gerçek KiCad padlerinden 1,153 mm yakınlık kontrolüyle hazır. Aktif PCB’ye uygulanmadı; tam devre ve toprak dönüşü doğrulanmadı.

Seri direnç incelemesi: [ERJ1GNF22R0C 0201 adayı](../research/camera-series/README.md) için 12 kaynak/net eşleşmesi ve 24 kapasitif yük senaryosu denetlendi. Darbe katsayısı ve gerçek PCLK/yük sınırı doğrulanmadığından ikame yapılmadı; olası 7,5708 mm² fark tasarıma alan kazancı olarak eklenmedi.

Güncel kamera yerleşimi: [sekiz entegre ve 16 besleme kondansatörü](../research/camera-power-groups/README.md). U701–U703 giriş/çıkış ve U708 SCCB bypass yakınlığı eklendi; bağımsız pad/net kontrolü geçti. Aktif elektrik kartı değiştirilmedi; etkin kapasite, toprak dönüşü, termal bakır ve tam montaj açık.


[LDO çıkışları için TDK 0402 adayı](../research/camera-ldo-caps/README.md): yalnız C702/C705/C708 ayrı inceleme kopyasında küçültüldü. Girişler korunur; etkin kapasite ve ESR doğrulanmadığından aktif BOM değiştirilmedi. Üç besleme padinin mutlak konumu ve yakınlığı aynı kaldı.


[Üç çıkış adayıyla birleşik yerleşim](../research/camera-ldo-packing/README.md) 232/22 sonucuna ulaştı. 16 kamera besleme çifti ve pad-net eşleşmeleri korundu; bu sonuç tamamlanmış kamera devresi veya üretim onayı değildir.
