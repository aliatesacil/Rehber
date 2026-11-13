# Ana gövde içi batarya: servo yüksekliği düzeltmesi

Batarya, servo ve kamera **ana gövdede**. Kapalı hedef **47 × 41 × 9,85 mm**; tek24mm kordonun55/145mm kolları ve toka dahil60g sınırı korunur.270mAh/19×28×7,1mm batarya zarfı değişmedi. Yeni hesap bütçesi **57,2g**, tartım sonucu değildir.

[OpenSCAD modeli](rehber_servo_spec.scad), [STL parçaları](stl/) ve [yerleşim çizimi](preview/internal-body.png). `part="assembly"`, `show_strap=false`, `angle=0..45`; `front_plate`, `front_bond`, `front_insulation` ayrı parçalar. Açık45° zarfı yaklaşık18,94mm derinliğe ulaşır;9,85mm hedef yalnız kapalı gövde içindir. `legacy_height_collision` eski çatıdaki hatayı gösteren inceleme hacmidir; cihaz parçası değildir. `nrf_pcb_collision` sıfır derinlikli temas yüzeyidir; üretilecek STL değildir.

[Üretici sayfası](https://www.hk-afrc.com/products/afrc-d1015pro-large-stroke-15g-super-micro-digital-linear-servo) metninde6mm, teknik görselin yükseklik okunda6,5mm bulunuyor.6,5mm ihtiyatlı tarama değeri kullanıldı; garantili azami yükseklik/tolerans değildir. EskiZ3mm yerleşimi ve eski çatıyla79,5mm³ pozitif çakışma vardı. Yeni nominalservoZ2,95..9,45mm; üst bölgesinde0,15mm metal çatı/0,070mm iç film adayı vardır. AltPCBüstü boşluk0,20mm, servo rezervi altı0,10mm; üst nominal boşluk0,18mm, rezerv üstü0,03mm. Varsayılan tolerans senaryosu0,061mm bırakır; gerçek stok/servo/montaj toleransı ve tutma/yapışma nitelendirilmedi. Çatı flanşında0,318mm polimer kalır.

67 büyük parça boş-çakışma ihracı, kapalı sınır,12korunan zarf, tek bağlı polimer gövde/yatak ve kütle hesabı denetlendi. Eski nRF alt cep, batarya ve hareketli kamera korunur. Metal tipik yoğunluğu ve film kalınlığı önceki sabitlenmişv15 kaynak hesabından alınır; ek film/yapıştırıcı için0,10g ölçülmemiş pay ayrılır. Nominal net artış0,39676g; bütün tutma elemanlarının gerçek ağırlığı henüz yoktur.

6g/7,15mm ağırlık merkezi varsayımında salt menteşe sürtünmesiyle her bilek yönünde tutma, hareket sırasında en az0,84141mNm ister; proje kavraması0,75mNm. Bu özel tutma yaklaşımı reddedildi. Kuvvet değerini insan güvenliği eşiği saymıyoruz. Enerjisiz servo aktarmasının tutması veya bağımsız bırakılabilen kilit tasarımı hâlâ doğrulanmalı.

Tam310parçalıPCB/kablolar/bypasslar yerleşmiş değildir; mevcut alt-kart modelinin161,32844mm² gerekli alan eksiği değişmedi. Gerçekservo bağlantısı, kavrama, körük, dinamikkameraFPC, tutma, sıkışma kuvveti, çevrim, darbe, pil ömrü, sızdırmazlık ve metalRF/ısı etkileri açık. Numune veya ölçüm yok; üretime hazır tasarım değildir.

[333Hz sürücü ve READ yazılımı](../../hardware/v10/research/stm32u575-servo333/README.md). [Güncel elektrik devresi adayı](../../hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pro) yerleşim/yol tamamlanmış kart değildir.
