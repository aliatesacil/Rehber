# Ana işlemcinin okuyacağı ivmeölçer — şema adayı

[KiCad projesi](rehber-v21-health-motion.kicad_pro),[ivmeölçer şeması](health-motion.kicad_sch),[kısmi PCB](rehber-v21-health-motion.kicad_pcb): **348 şema referansı / 346 PCB ayak izi**. LIS2DW12TR ve üç destek kondansatörü eklendi. U1561 ivmeölçerin fiziksel ayak izi ile Y1501 kristalininki eksik. Üç yeni kondansatör x=294mm inceleme sütununda; gerçek çip yakınına veya gövdeye yerleştirilmedi.

[ST ürün sayfası](https://www.st.com/en/mems-and-sensors/lis2dw12.html) LIS2DW12TR'yi Active/volumeproduction olarak listeler. [DS11811 Rev9](https://www.st.com/resource/en/datasheet/lis2dw12.pdf) pin tablosu, besleme bağlantısı ve I²C adres tablosu resmi PDF metninden kontrol edildi. Üreticiye ait yerel PDF indirmeleri HTTP/2 hatası veya zaman aşımı verdi; pin/paket çiziminin görsel kontrolü tamamlanmadı. Sadece genel bir LGA12 dosyasını eşleştirip doğrulanmış ayak izi kabul etmedik. Paket azami2,1×2,1×0,7mm; önceki0,49mm üst bölüm tahsisine sığmış sayılmaz.

| U1561 pin | Bağlantı |
|---|---|
|1 SCL/SPC|HUB_SCL_1V8|
|2 CS|PPG_1V8; I²C etkin|
|3 SDO/SA0|PPG_1V8;7bit adres0x19|
|4 SDA/SDI/SDO|HUB_SDA_1V8|
|5 NC|Bağlantısız|
|6 GND,7 RES,8 GND|GND|
|9 VDD,10 VDD_IO|PPG_1V8|
|11 INT2,12 INT1|Bağlantısız; FIFO/polling tasarımı|

Bu bağlantı **ana işlemcinin I²C hattına** gider. Mevcut TCA9406 U1503'ün1,8V tarafı, hub'ın hostSDA/SCL'si ve yeni ivmeölçer ortak ağdadır;3,3V MCU tarafı doğrudan yeni sensöre bağlanmaz. TCA bir adres çoklayıcısı değildir; iki taraf aynı mantıksal bus'tır. Adres çakışması, tüm downstream cihazlar, pullup birleşimi, kapasite, yükselme süresi ve sink akımı denetlenmeden çalışan bus iddiası yoktur. Yeni pullup eklenmedi; mevcut TCA/pullup yapısı korunur.

LIS2DW12, MAX32664C'nin sensörSPI hattına bağlanmadı. [MAX32664C kılavuzundaki](https://www.analog.com/media/en/technical-documentation/user-guides/measuring-spo2-and-heart-rate-using-max32664c.pdf) hostaccelerationfeed yolu kullanılmalıdır. Ana işlemcinin FIFO'yu okuması, ölçek/işaret/eksen ve zaman damgalarını dönüştürmesi, örnek kaybını denetlemesi ve uygun hub komutlarını göndermesi henüz uygulanmadı. Doğrudan KX122 yazılım uyumluluğu varsayılmadı. INT çıkışları kullanılmadığı için bu bağlantı bağımsız donanım uyandırması sağlamaz; gelecekteki sürücü polling/FIFO zamanlamasıyla tasarlanmalıdır.

Mevcut STM32 hedefinin `Stm32NrfBoard` register erişim listesi IOX0x20 ve TPS0x75 ile sınırlıdır. Bu aşamada firmware değiştirilmedi; eklenen0x19 adresine mevcut sürücü üzerinden erişilebildiği iddia edilmez. Sağlık sürücüsü mevcut tek I²C sahibi, güç/OE lease'i ve iptal kurallarıyla bütünleşmelidir. İvmeölçerin veri sayfasındaki çok düşük akım değerleri bu bütün cihazın pil süresi değildir.

C1561 VDD ve C1562 VDD_IO için100nF/TDK C0603X5R1A104K030BC; C1563 yerelbulk için10uF/Murata GRM155R60J106ME47D adaylarıdır. Daha önceki aday ayak izleri yeniden kullanıldı; etkin kapasite/proses kabulü yoktur. ST bağlantı çiziminde gösterilen yerel bypass yapısı seçildi. Gerçek netlistten sağlık PPG_1V8 kondansatör toplamı nominal**24,8uF** oldu; önceki14,6uF'a10,2uF eklendi. Bu nominal değer LDO kararlılığı, ESR/ESL, rampa, inrush veya etkin kapasite kanıtı değildir.

Kapanış sözleşmesi: önce sağlık I²C OE kapanmalı, sonra PPG1V8 kesilmelidir. Tüm yeni sinyaller1,8V taraftadır; bunun geri beslemeyi gerçekten engellediği, rail boşalması ve açılış/kapanış rampaları ölçülmedi. Boşta sensör davranışı ve hostun güç kesintisinden sonra yeniden kurulum protokolü açıktır.

[Native denetim](native-check.json): kaynak pin tablosundan ayrı beklenen bağlantılar, TCA'nın SDA/SCL ve iki besleme tarafı, yeni6 kondansatör pad'i ve MPN alanları kontrol edildi. Önceki343 footprint'in tam dosya nesneleri, tüm eski pin–işlev–ağlar/değerler/FPID'ler, yollar/via/zone/kart kenarları ve DRC kuralları korundu; yeni MCU GPIO ayrılmadı. [KiCad raporu](rule-check-summary.json): **ERC0;DRC307;499 raporlanan bağlantısız öğe; parity yalnız2 eksik footprint(U1561,Y1501).**499 tam bağlantı grafiği sayısı değildir. [Şema görünüşü](preview/health-motion.png) native KiCad SVG'sinden oluşturuldu ve gözle incelendi.

[ST TN0018 Rev8](https://www.st.com/resource/en/technical_note/tn0018-surface-mounting-guidelines-for-mems-sensors--in-an-lga-package--stmicroelectronics.pdf), simetrik pad/iz, sensör altında bakır/iz/via kısıtları, dengeli pasta ve mekanik stres önerileri verir. Servo ve titreşim motorunun mekanik etkisi, düğme/vida/yatak ve batarya sıcaklığıyla yerleşim birlikte ele alınmalıdır. U1561'in doğrulanmış fiziksel ayak izi/keepout'u ve gerçek yerleşim henüz yoktur; genel LGA önerileri uygulanmış sayılmaz.

Servo,kamera ve batarya tamamen ana gövdede;47×41×9,85mm ve kordon/toka dahil≤60g hedefi korunur.57,4g mekanik bütçe sağlık elektroniğini içermez. Kristal/ivmeölçer ayak izleri, sensör protokolü/FIFO/hubfeed, optik pencere/barrier/kalibrasyon, gerçek sağlık ölçümü, tamPCB/kasa sığması/yönlendirme, güç/akım/pil süresi/ağırlık ve servo sıkışma/tutma/dayanıklılık/ergonomi doğrulaması tamamlanmadı.

Üretim sırası:`build_wrist_vitals_motion.py`,`check_wrist_vitals_motion.py`,`audit_wrist_vitals_motion.py`,`render_wrist_vitals_motion.py`. Yerel KiCad9/Python ve önceki aşamalar gerekir. KaynakURL/kapsam/indirme hataları source-review.json'dadır. Ham üçüncü taraf PDF/runtime/SDK ZIP'e dahil edilmez; önceki aşamalar değiştirilmedi. Çalışan sağlık ürünü veya üretime hazır PCB değildir.
