# Batarya altında, cilde bakan sağlık kartı — inceleme adayı

[KiCad projesi](rehber-under-battery-health.kicad_pro) **17 ×25 ×0,30 mm** bir alt kart adayıdır. Mevcut MAX86141/MAX32664C, LED/iki fotodiyot, beslemeler ve LIS2DW12 dahil **44 sağlık referansı, 166 pin bağlantısı, değerler ve parça alanları korunur**; 16 çıplak kontaklı J1902 rezerviyle toplam45 referans vardır. Parçalar B yüzünde cilde bakar. Bu, çalışan veya klinik doğruluğu doğrulanmış bir nabız/SpO₂ sistemi değildir.

Native geri okuma: aynı yüzde courtyard kutusu çakışması0, ERC0 hata/0 uyarı, şema–PCB paritesi0; **8 LIS2DW12 iç-pad açıklık ihlali** (0,15 mm/0,20 mm kuralı), **138 çizilmemiş bağlantı**, track/via0. Kurallara istisna eklenmedi. Seçilmiş bypass/kristal komşularının merkez L1 uzaklığı en fazla4mm tutulur; bu gerçek pad yakınlığı, bakır uzunluğu, kristal yükü, optik analog sinyal veya güç bütünlüğü onayı değildir. Optikler için4–9mm Y bandı ve dört köşe destek alanı ayrılmıştır; LED/PD aralığı algoritma referans tasarımı olarak nitelendirilmedi.

## Gövde içinde yeni katman seçeneği

47 ×41 ×9,85mm kapalı gövde, tek24mm/55–145mm asimetrik kordon ve toka dahil≤60g hedefi korunur. Batarya, servo ve kapalı kamera ana gövdede kalır. [Rezerv CAD'i](../../../../mechanical/v25-health-under-battery/health_aux.scad) mevcut batarya19×28×7,1mm kutusunu korur; başlangıcını [1,9;3,1;1,2]mm'den **[1,9;2,9;1,81]mm**'ye taşır. Nominal kapasite270mAh amacı değiştirilmez; bu kutu üreticinin doğrulanmış korumalı paket maksimumu değildir.

Batarya altındaki yerel polimer taban, nominal0,20mm çelik levha,0,07mm dielektrik ve ince alt kartla yeniden düzenlenir. Kart global[3;4,7;1,27]mm, nominal Z1,27–1,57mm; batarya altında0,07mm tepsi Z1,74–1,81mm. LED/PD karşısında üç ayrı optik açıklık/pencere rezervi vardır. Konumlar courtyard merkezinden önerilmiştir; gerçek aktif alan, optik eksen, ışık bariyeri, conta, yansıma ve cilt basıncı tasarımı değildir. Dört köşe destek ve levha yapışma bölgesi yalnız nominal geometri; yük, darbe, ter/sızdırmazlık, yapışma ve batarya sıkışması nitelendirilmedi.

[Katman raporu](stack-check.json), **varsayılan** konum/kalınlık toleranslarıyla alt parça–dielektrik ve kart–tepsi aralarında0,10mm; hücreye ayrıca varsayılan0,20mm dikey şişme eklenince üstkapakta0,12mm pay hesaplar. 0,30±0,03mm PCB, lehim payı0,15mm, gövde toleransları ve bazı parça yükseklikleri **üreticiyle doğrulanmadı**. Bunlar kabul edilmiş üretim/güvenlik sınırları değildir. Paket maksimumu, XY şişme/toleransı ve tüm bileşen maksimumları bilinmeden fiziksel sığma iddiası yapılamaz.

Beş OpenSCAD pilotunda batarya, servo, tepsi ve yükseltilmiş batarya–değiştirilmiş kasa rezerv kesişimleri boştur. Kart–kasa sorgusu boş değildir: sıfır hacimli, kapalı olmayan yüzey mesh'i verir. Bütün vertex'lerinin Z1,27mm'deki dört amaçlanan kart destek dairesiyle sınırlı olduğu ayrıca denetlenir. Bu temas sonucu açıklık/güç/dayanıklılık onayı sayılmaz. Diğer338 sabit parçanın gövdeleri, kablo, FPC, kamera hareketi, Hall/yoke/kavrama ve tam montaj burada sınanmadı. Servo ve kamera mekanizması önceki haliyle korunur; sıkışma güvenliği çözülmüş değildir.

## Ana karta geçiş henüz uygulanmadı

12 dış net,16 kontakta eşlenir: GND ve MCU_3V3 çoklanmıştır; PRE_3V8, iki I²C hattı, IO/LED/logic enable, MFIO, reset-release ve iki rail-sense hattı taşınır. J1902 gerçek soket, akım derecesi olan kontak veya üretilmiş flex değildir. Dış besleme bayrakları yalnız arayüz varsayımıdır. Sabit ana kartın karşı portu ve statik flex/retansiyon tasarlanmadı.

**Mevcut ana338 kartından sağlık44 çıkarılmadı ve alan kazancı uygulanmadı.** Bu bağımsız aday gelecekte göç ettirilirse127,2446mm² courtyard kutusu ana düzlemden ayrılabilir; karşı port, kablo, routing ve montaj alanı ayrıca gerekecek. Bugünkü ürün toplamına45 parçayı kalıcı olarak ekleyen veya toplam403'ü yeni bir bitmiş BOM sayan bir teslim değildir. Önceki kartlar ve firmware korunur; gerçek hub algoritması/optik kalibrasyon/HR–SpO₂ akışı tamamlanmadı.

## Batarya araştırması ve teslim sınırı

[Araştırma kaydı](battery-research.json): [LiPol LP502035](https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP502035_3.7V_300mAh.pdf)300mA ve [Jauch LP561836JU](https://www.jauch.com/downloadfile/5bf529acf2902e0e6585a358571c3a4c8/350mah_-_lp561836ju_1s1p_2_wire_50mm.pdf)370mA deşarj bildirir. Yalnız daha ince oldukları için seçilmediler; [Nordic besleme rehberi](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/power_supply/maximum_output_power.html) modemin3,7V'ta yaklaşık500mA pik sağlayabilen kaynak gerektirdiğini belirtir. Koruma devresinin daha yüksek trip akımı, hücre deşarj derecesi değildir. Bu inceleme bütün pil pazarının elenmesi veya ölçülmüş bütün sistem güç bütçesi değildir.

Önceki57,4g bütçe bu sağlık/aktif kamera kartlarını kapsamaz. Yeni levha, tepsi, kart, kablo, optik conta ve bağlantıların kütlesi/denge etkisi ölçülmedi;≤60g veya uzun çalışma süresi onayı yoktur.

Yeniden üretim: `prepare_under_battery_health.py` kaynak44'ü ve port şemasını, `place_under_battery_health.py` XY aramasını, `apply_under_battery_health.py` kaydedilmiş koordinatların native PCB uygulamasını üretir. `check_under_battery_health.py` bağımsız pin/net/geometri geri okumasıdır; `screen_under_battery_health.py` CAD/katman/pilot/görseli, `render_under_battery_health.py` native copper/courtyard SVG ve PNG'yi üretir. Paket tekrarı aramayı tekrar etmez; kaydedilmiş koordinatları yeniden uygular. KiCad9.0.2, ORTools (yeni arama için), OpenSCAD, Shapely/Pillow/trimesh/CairoSVG/NumPy ve DejaVuSans dış araçlardır. Önceki dondurulmuş projeler değişmez.
