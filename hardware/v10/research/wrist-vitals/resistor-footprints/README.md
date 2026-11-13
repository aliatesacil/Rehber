# Sağlık devresinin küçük dirençleri — PCB incelemesi

[KiCad projesi](rehber-v17-health-resistors.kicad_pro) ve [kısmi PCB](rehber-v17-health-resistors.kicad_pcb): **341 şema referansı / 322 PCB ayak izi**. Beş sağlık direnci için üretici land ölçüleri ve sipariş kodu alanları eklendi. Önceki317 ayak izinin tam dosya nesneleri, bütün şema pin–işlev–ağ eşleşmeleri ve değerleri, yollar/via/zone/kart kenarları ve DRC kuralları korundu. Yeni dirençler x=268mm inceleme sütununda, kart/gövde dışındadır. Yeni yol çizilmedi.

| Ref | Değer | Aday MPN | Görev |
|---|---|---|---|
| R1501 |10kΩ|CRCW020110K0FKED|AFE interrupt pullup|
| R1511 |100Ω|CRCW0201100RFKED|Hub reset RC|
| R1512 |100kΩ|CRCW0201100KFKED|MFIO pullup|
| R1513 |100kΩ|CRCW0201100KFKED|Arayüz OE varsayılan düşük|
| R1514 |100kΩ|CRCW0201100KFKED|Reset sürücüsü giriş pulldown|

[Vishay20052 Rev21Sep2022](https://www.vishay.com/docs/20052/crcw0201e3.pdf) sayfa2 sipariş/paket/land çizimi yerelde render edilip görsel incelendi. Kodlar üreticinin değer+F tolerans+K TCR+ED paketleme şemasından türetildi; tedarikçi stok/sipariş kabulü doğrulanmadı.1%/100ppm/K;0,05W@70°C ve30V sınıfı, yüksek sıcaklık ve gerçek yerleşimde uygunluk ayrıca kontrol edilmelidir. Reset darbe/rampa davranışı ve arayüz elektriksel zamanlaması nitelendirilmiş değildir.

Azami gövde **0,63×0,33×0,26mm**. Üretici land'i a=0,28mm,b=0,43mm,iç boşluk l=0,23mm; iki pad merkezi X=±0,255mm. Cu ve nominal pasta0,28×0,43mm. Radyal0,025mm maske payı ve1:1 pasta proje tercihidir; stencil/montaj toleransı/fabrika kabulü yoktur. Courtyard dışa0,25mm proje payıdır; fiziksel üst bölüm sığmasını kanıtlamaz. Özel DRC gevşetmesi eklenmedi.

[Native denetim](native-check.json), gerçek KiCad PCB'sini yeniden açarak beş parçanın10 pad'ini, MPN alanlarını, şekil/ölçü/konum/katman ve ağlarını kontrol eder. Cu boşluğu0,23mm. Üretici tipik ağırlığı0,17mg/adet; beş parça0,85mg yalnız katalog tahminidir, tartım değildir ve toplam sağlık devresi kütlesini kapsamaz. [Gerçek pad poligonları](preview/pcb/resistor-land-detail.png) üç değer grubunu gösterir; aynı ayak izini kullanan R1513/R1514 ayrıca native denetimdedir.

[KiCad raporu](rule-check-summary.json): **ERC0;DRC307;499 raporlanan bağlantısız öğe; parity yalnız19 eksik ayak izi.** Eksikler18 kondansatör veY1501 kristal.499 bütün tamamlanmamış bağlantı grafiği sayısı değildir. Gerçek LED/fotodiyot/IMU henüz341 referansın parçası değildir; BOM tamamlanmadı. C1511/C1512 şema değerlerinin içindeki eski pin11/pin22 açıklamaları tarihsel etikettir: güncel WLP hubVDD=A3;C1512 ek1,8V bypass olarak kalır. VCORE=A4 yalnızC1513'e bağlıdır.

Kondansatör ve kristal seçiminde [kaynaklı eleme kaydı](component-selection-review.json) eklendi. GRM155R60J105KE19 üreticinin güncel SimSurfing aramasında üretimden kalkacak göründüğünden yeni tasarıma seçilmedi. GRM153R60J105ME15,0,33mm yüksekliğiyle1uF için aday; bias/yaşlanma/tolerans/etkin kapasite ve güncel sipariş durumu açık. İncelenen10uF/100nF seçenekleri0,50/0,55mm azami yükseklikleriyle0,49mm üst bölüm tahsisine sığmış sayılmaz.2,2uF nominal LDO kapasitörleri için≥0,47uF etkin kapasite şartı yalnız nominal değerle doğrulanamaz. FC2012AN standartCL7/9/12,5pF; hub6pF ister. TipikC0 değeri de<2pF azami garantisi değildir. Bu yüzden bu adaylardan uygunluğu doğrulanmamış bir kristal veya kondansatör eklenmedi.

Servo, kamera ve batarya ana gövdede;47×41×9,85mm kapalı gövde ve kordon/toka dahil≤60g hedefi korunur.57,4g mekanik bütçe sağlık elektroniğini içermez. Tam yerleşim/yönlendirme, optik pencere/LED/PD/IMU, sensör protokolü/doğru ölçüm, gerçek pil süresi/ağırlık ve servo sıkışma/tutma/dayanıklılık/ergonomi doğrulaması açık.

Üretim sırası: `build_wrist_vitals_resistor_pcb.py`, `check_wrist_vitals_resistor_pcb.py`, `audit_wrist_vitals_resistor_pcb.py`, `render_wrist_vitals_resistor_pcb.py`. Yerel KiCad9 runtime/Python ve önceki sensor-footprints aşaması gerekir. Ham üçüncü taraf PDF/runtime/SDK inceleme ZIP'ine eklenmez. Önceki aşamalar değiştirilmedi; bu dosyalar üretime hazır ürün değildir.
