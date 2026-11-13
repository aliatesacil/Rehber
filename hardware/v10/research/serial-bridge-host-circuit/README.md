# KiCad v26: seri kamera köprüsü host bağlantıları — 25 Ekim 2026

[KiCad projesi](rehber-v26-serial-bridge-host.kicad_pro), [PCB](rehber-v26-serial-bridge-host.kicad_pcb), [yeni devre görünüşü](preview/serial-bridge-host.png), [pin planı](pin-plan.json), [BOM](bom.csv).

**Bu bir geçiş/devre inceleme adayıdır.** Eski358 parçalı tam projenin tamamı korunur; sekiz MCU pininin neti değiştirilir ve26 parça eklenir: **384 şema elemanı/384 footprint**. Servo ve sağlık blokları ile bütün diğer pin–ağlar korunur. Batarya/servo/kapalı kamera ana gövdede,47 ×41 ×9,85 mm ve kordon/toka dahil≤60 g gereksinimleri geçerlidir; bu kart bu hacme yerleşmiş veya üretime hazır değildir.

## MCU pinleri

| MCU topu / GPIO | Önceki ağ | Yeni işlev/ağ |
|---|---|---|
| A13 / PB6 | CAM_D5 | USART1 TX AF7 / HOST_UART_TX |
| B12 / PB7 | CAM_VSYNC | USART1 RX AF7 / HOST_UART_RX |
| G7 / PC6 | CAM_D0 | güç açma / BRIDGE_POWER_EN |
| F4 / PC7 | CAM_D1 | monitor MR_N / BRIDGE_IO_REQUEST |
| F2 / PC8 | CAM_D2 | BRIDGE_FAULT_N girişi |
| F6 / PC9 | CAM_D3 | BRIDGE_IO_READY girişi |
| H14 / PA4 | CAM_HREF | ADC1_IN9 / BRIDGE_VOLTAGE_SENSE |
| F10 / PA6 | CAM_PCLK | ADC1_IN11 / HOST_VOLTAGE_SENSE |

ST [DS13737](https://www.st.com/resource/en/datasheet/stm32u575oi.pdf) Rev10 Tablo26/27, ana projenin WLCSP90 U201 pinleri ve native netlist birlikte denetlendi. Yeni kontrol pinleri başka servo/sağlık pinini devralmaz. Sadece MCU tarafındaki etiket/pad netleri değişir; eski kamera seri dirençleri ve diğer tüm parçalar değiştirilmez.

**Eski46 parçalı DVP kamera bloğu geçiş referansı olarak kalır; aktif ESP32-S3 köprüsüne bağlanmış değildir.** Bu sekiz eski ağ artık MCU'ya gitmez; diğer eski DVP hatlarının da ürün mimarisinde taşınması/ayrılması gerekir. Yeni seri firmware hedefinde DCMI/XCLK/eski kamera güç açma yolu kapalıdır. PCB'de yeni net adının bulunması fiziksel iz veya eski kamera ayrılması kanıtı değildir:384parçalı kart henüz routing yapılmış bir ürün değildir.

## Güç ve ölçüm devresi

Önceki21parçalı bağımsız pencere/MR devresindeki host8pin rezervi J1701 kaldırılır, gerçek MCU'ya bağlantı verilir. Kalan19 parça + hareketli4pad arayüz rezervi J1702 korunur: TPS22950YBHR, TXU0202DTTR, TPS3703A5330DSER ve çevre elemanları. CT fiziksel NC'dir; sabit7..13ms reset gecikmesi suffix'ten gelir. READY, TXU OE ve MCU PC9'a; MR, PC7 ve1k default pulldown'a gider. FLT_N current-limited bütün hatalarda alarm/PG değildir. Bağımsız kesme/latch eklenmedi.

İki ölçüm yolu her biri2×10k1% [Vishay CRCW0201](https://www.vishay.com/docs/20052/crcw0201e3.pdf) ve10nF10%10V X7R [TDK C0603X7R1A103K030BA](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7R1A103K030BA) kullanır. Nominal bölme0,5; Thevenin5kΩ ve RC50µs. R1721/R1722 köprü3V3'ü PA4'e, R1723/R1724 MCU3V3'ü PA6'ya ölçer. VDD/reference, ADC giriş kaçakları, acquisition/mux settling, RC/rail geçişi ve gerçekörnek zamanı kalifiye edilmedi. Yeni ADC instance veya mevcut tek ADC1 sahibini atlayan firmware sürücüsü eklenmedi.

**Kalibrasyonsuz1% direnç oranı tek başına3,3V'ta±33mV ölçüm hatası yapabilir; mevcut güç guard'ının≤10mV şartını sağlamaz.** Bu aday kalibre edilmeden veya daha uygun analog ön uçla değiştirilmeden qualification açılmamalıdır. Gerilim divider'ı pin korumasının tüm fault/backfeed durumlarını kanıtlamaz.

MCU divider'ı sürekli165µA; iki rail açıkken divider toplam330µA çeker. Bunlar nominal devre akımlarıdır, cihaz toplamı veya ölçülmüş uyku akımı değildir. Uzun pil ömrü için bu sürekli yük ayrıca optimize edilmeli/ölçülmelidir.1k MR varsayılanı/internal pullup minimumu,GPIO akımı,750mA buck'ın gerçek kapasitesi/TPS22950min380mA sınırı ve ESP32 kaynak gereksinimi henüz kabul edilmedi.

## Yerleşim ve denetimler

26 yeni footprint gövde dışında inceleme konumundadır. J1702 bir **seçilmiş konnektör değildir**; kordon/kamera hareketi/flex/return yapısı yoktur. Eski357 MCU dışı footprint byte byte aynı, MCU'nun yalnız8 net token'ı değişik; bütün track/via/zone/kenar/kural nesneleri korunur. Yeni clearance istisnası veya ERC/DRC bastırması yoktur.

- ERC:0 hata, **8 beklenen global_label_dangling uyarısı**. Bunlar ayrılan eski CAM ağlarıdır; gizlenmedi.
- Şema–PCB parity: **0**. Tüm384 footprint'in pad netleri eşleşir; sekiz eski NC nRF netinin KiCad `{slash}` kaçışı karşılaştırmada normalize edilir. Eski pin metadata'sı byte korunur, yeni pin metadata'sı ayrıca eşleşir.
- Geometri DRC: **328**, önceki v25 ile aynı tür sayıları. Bunların hiçbiri bu çalışmayla çözülmüş sayılmaz.
- JSON499 bağlantısız öğeyi raporlar; bütün native graph **984 çizilmemiş kenar** içerir.
- Yeni26 courtyard toplamı **52,6305 mm²**. Önceki kamera46+100direnç üst kartı *bedelsiz* taşınmış iyimser35,09372mm² payından bunu çıkarınca **−17,53678mm²** kalır; köprü işlemcisi/hareketli kart/routing ve diğer eksikler ayrıca yoktur. Bu tüm3D tasarımların imkânsızlığı kanıtı değildir, mevcut basit alan modelinin sığma vermediğini gösterir. Eski kamera parçaları bu yeni projede gerçekten taşınmış veya kaldırılmış değildir.

## Kapsam

`RehberU575SerialCamera` UART1 pinleriyle şema düzeyinde eşleşir; **PC6–PC9 güç/READY/FLT GPIO'ları ve PA4/PA6 ADC firmware'e henüz bağlı değil**. Gerçek HostCaptureSession/powerguard/kamera bridge/kalıcı epoch/OCR/TLS/TTS hâlâ tamamlanmadı. Gerçek güç izni varsayılan kapalı kalır. Ana v25, önceki firmware ve mekanik dosyaları değiştirilmez.

47×41×9,85mm tam3D sığma,60g, kapak sıkışma kuvveti/tutma/dayanıklılık/ergonomi, pil süresi ve nabız/SpO₂ fiziksel doğrulaması açık. Bu ara384referanslı devre final ürün BOM'u değildir; kullanıcı numune üretemediği için yeni fiziksel kanıt yoktur.

`build_serial_bridge_host_circuit.py` native kaynakları üretir; `check_serial_bridge_host_circuit.py` bağımsız topoloji/pad/açık hat/parent byte korunumu/alan-elektrik sınırını denetler. Paketleme önce izole kopyada build+check tekrarı yapar, sonra manifest/ZIP oluşturur ve arşivi de tekrar çıkarıp aynı native raporu doğrular. Harici KiCad9CLI/pcbnew runtime gerekir; üretici PDF'leri ve runtime dağıtılmaz. Kaynak URL'leri ve okunan yerel ST PDF hash'i primary-source-review.json'dadır.
