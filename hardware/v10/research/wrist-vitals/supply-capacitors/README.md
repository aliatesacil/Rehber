# Sağlık besleme kondansatörleri — PCB adayı

[KiCad projesi](rehber-v19-health-supply-caps.kicad_pro) ve [PCB](rehber-v19-health-supply-caps.kicad_pcb): **341 şema referansı / 340 ayak izi**. Kalan dokuz besleme kondansatörü adayına fiziksel ayak izi ve MPN alanları eklendi. YalnızY1501 kristalinin ayak izi eksik; gerçekLED/fotodiyot/IMU henüz bu341 referansın parçası değildir. Bu sayı tamamlanmış sağlık devresi/BOM değildir. Yeni parçalar x=280mm inceleme sütununda; gövdeye yerleştirilmedi.

| Ref | Nominal | Aday | Azami yükseklik |
|---|---|---|---|
|C1505,C1511,C1512,C1513,C1522|1uF±10%,25V|TDK C1005X5R1E105K050BC|0,55mm|
|C1520 LDO giriş|4,7uF±10%,10V|TDK C1005X5R1A475K050BC|0,65mm|
|C1521 LDO çıkış|2,2uF±10%,16V|TDK C1005X5R1C225K050BC|0,55mm|
|C1502,C1504 bulk|10uF±20%,6,3V|Murata GRM155R60J106ME47D|0,50mm|

Resmi TDK sayfaları [1uF/25V](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1E105K050BC),[4,7uF/10V](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1A475K050BC),[2,2uF/16V](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1C225K050BC) Production durumu,X5R,-55..85°C ve paket/rating aralıklarını verir.1uF/2,2uF azami gövde1,05×0,55×0,55mm;4,7uF için1,15×0,65×0,65mm. AynıC1005 kodu aynı azami yüksekliği garanti etmez.25V seçimi etkin1uF kapasite garantisi değildir; daha düşük profilli önceki1uF adayları ancak gerçek bias/yaşlanma ve montaj verileriyle kıyaslanabilir.

Murata [resmi SimSurfing parça kaydı](https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM188R60J106ME47D%22%5D&partnumbers=%5B%22GRM188R60J106ME47%22%5D&rgear=suaykx&rgearinfo=com&videoId=5970368749001) listesinde GRM155R60J106ME47,üretimde,0402/10uF/6,3V/±20%/X5R/0,50mmazami olarak görünür; Consumer/Derating1 sınırlaması vardır. D,kağıt bant paketleme adayıdır. Tam sipariş/onay sayfası, azamiXY toleransları, kullanım/derating koşulları ve efektifkapasite kabulü açık; sınıf etiketi uygulama onayı sayılmaz. Bu iki parçada mevcut genelKiCad0402 footprint kullanıldı; üreticiye özel land doğrulaması iddia edilmez.

**C1520 nominal2,2→4,7uF** yapıldı. ÖncekiaynıTPS7A20 [kamera LDO çalışması](../../camera-ldo-caps/README.md),2,2uF/16Vadayı için3,6V girişte koşullu altuç0,448uF verdiğinden onu girişte kabul etmemişti. Yeni4,7uF adayının gerilim altındaki kapasitesi henüz ölçülmedi; nominal büyütme tekbaşına bu sorunu çözdü demek değildir. ÇıkışC1521 için önceki2V referans eğrisi1,2..1,5uF; tolerans0,90/sıcaklık0,85/**varsayılan** yaşlanma0,90 çarpanlarıyla0,8262..1,03275uF koşullu aralığı oluşur. Bu hesap üretici garantisi veya bias/sıcaklık birleşimi kanıtı değildir.

[Nominal ray taraması](supply-cap-screen.json),18 sağlık kondansatörünü gerçek netlist ağlarına göre gruplar:PPG_1V8 nominal14,6uF. [TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) çıkış şartı etkin0,47..200uF veESR≤100mΩ; girişte etkin0,47uF önerilir. Nominaltoplamın200uF'tan küçük olması kararlılık/akım/rampa kanıtı değildir.4,7uF giriş için aynı varsayımlarla0,47uF eşiğini sağlamak adına gereken bias kapasite oranı raporda hesaplanır; gerçekoran bilinmiyor. ESR,ESL,sıcaklık,bias,yaşlanma,çıkışakımı,başlatma/geçiciyük vePRE/LED inrush doğrulaması açık.

C1511 etiketi WLPVDD=A3,C1512 ek1,8V bypass olarak düzeltildi; ikisi1uF kaldı. VCORE=A4 yalnızC1513'e bağlı kaldı. Diğer değerler ve tüm pin–işlev–ağlar korundu. Önceki331 footprint'in tamdosya nesneleri, yollar/via/zone/kart kenarları veDRC kuralları değişmedi. C1521 eskiaynıTDK ayak izini byte olarak korur.1uF için aynılandölçülerinde ayrıisimli footprint;4,7uF için aynıpad'ler fakat büyükpakete uygunFab/Courtyard sınırı kullanılır. ÜçündeCu0,4×0,5mm,merkezler±0,4mm. Bulk genelKiCad pad0,56×0,62mm,merkezler±0,48mm; dörtgruptaCu içaralık0,40mm. Maske/pasta proje/miras koşulları [native raporda](native-check.json) gerçek KiCad üzerinden kaydedilir; proses kabulü yoktur.

[KiCad raporu](rule-check-summary.json): **ERC0;DRC307;499 raporlanan bağlantısız öğe; parity yalnız1 eksik ayak izi.**499 bütün bağlantı grafiğinin kenar sayısı değildir. [Görünüş](preview/pcb/supply-cap-detail.png) native pad poligonlarından oluşturuldu; üçörneği gösterir,dokuzparça denetimde kontrol edilir. ÖzelDRC gevşetmesi eklenmedi. Yeniayak izleri0,49mm üstbölüm tahsisine sığmaz; tümkartın katman/yüz/kasa yerleşimi hâlâ çözülmemiştir.

Servo,kamera ve batarya tamamen ana gövdede;47×41×9,85mm ve kordon/toka dahil≤60g hedefi korunur.57,4g mekanik bütçe sağlıkelektroniğini içermez. GerçekLED/PD/IMU/optiktemas/pencere,algoritmaprofili,sensörprotokolü/ölçüm,tamPCB sığma/yönlendirme,pilömrü/ağırlık ve servo sıkışma/tutma/dayanıklılık/ergonomi tamamlanmadı. Sağlık ölçümü etkinleştirilmedi.

Üretim sırası:`build_wrist_vitals_supply_caps.py`,`check_wrist_vitals_supply_caps.py`,`audit_wrist_vitals_supply_caps.py`,`screen_wrist_vitals_supply_caps.py`,`render_wrist_vitals_supply_caps.py`; yerelKiCad9/Python ve önceki aşamalar gerekir. TedarikçiPDF/runtime/SDK pakete eklenmez; önceki aşamalar değiştirilmedi. Üretime hazır devre değildir.
