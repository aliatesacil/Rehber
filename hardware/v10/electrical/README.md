# Birleşik güç, kontrol ve işlemci devresi

[Güncel birlikte yerleşim](../research/power-groups-refined/README.md): 210 gerçek footprint içeride / 44 dışarıda. Dört güç grubu, kamera ve LTE koşulları korunarak önceki düzene göre net 10 parça daha yerleşti. Bu ayrı araştırma PCB'sidir; aşağıda anlatılan aktif elektrik PCB'si henüz değişmedi.

Önceki [kompakt güç grupları incelemesi](../research/power-groups-compact/README.md), U1–U4 ve 25 destek parçasını kamera/LTE koşullarıyla aynı ön yerleşime aldı. 30 güç ve 16 kamera yakınlık kontrolü geçer; **200 gerçek footprint içeride / 54 dışarıda**. Bu ayrı araştırma PCB'sidir; aşağıda anlatılan aktif elektrik PCB'si henüz güncellenmedi. Tam devre ve kasa uyumu açık.

**Güncel mekanik hedef 47 × 41 × 9,85 mm; v10 10,7 mm alternatif olarak korunur / kordon ve toka dahil ≤60 g hedefi. Üretime hazır değildir.** `rehber-v10-electrical.kicad_pro` KiCad 9 ile açılır; şema ve gerçek netli PCB aynı projededir. Yirmi iki alt sayfada 254 şema elemanı var. [Kamera devresi](CAMERA.md) için 46 eleman eklendi. [LTE/eSIM devresi ve açılış/kapanış sürücüsü](LTE.md) için 47 eleman eklendi. [GPS/GNSS devresi ve sürücüsü](GNSS.md) için 21 parça eklendi. 39 yeni parça işlemci, besleme filtreleri, reset, kristal, servis bağlantıları ve başlangıç RF eşleme devresidir.

PCB, 252 gerçek footprint ve 281 net içerir. **80 parça için kart içinde aday konum var; 172 footprint kart dışında yerleşim bekliyor.** İşlemci, kristal, reset, şarj ve yerel beslemeler için 488 bakır segmenti çizildi; 116 yerel bağlantı tamamlandı. 43 × 37 mm L biçimli sınır, 0,6 mm / altı bakır katman hedefi kullanıldı. İşlemci ve reset denetleyicisinin konumu v10/v11 kasa CAD'iyle eşleştirildi; kontrol genişletici ve yerel pasifleri modele eklendi, bütün BOM henüz modellenmedi. Tam BOM'un sığdığı veya 60 g sınırının sağlandığı kanıtlanmadı.

[KiCad alt yüz görünüşü](preview/placement-bottom.png) · [Aday konumlar](placement.json) · [Yerleşim ve bakır bağlantı kontrolü](reports/placement.json).

İşlemci merkezi PCB koordinatlarında (129,5; 113,0) mm; kasa modelinde gövde başlangıcı (26; 9,5; 1,5) mm oldu. Kristal, seri bobin ve iki yük kapasitesinin yolları via kullanmadan çizildi. Kristal gövdesi ile saat pini arasındaki nominal 3,65 mm açıklık, [Espressif yerleşim kılavuzunun](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#crystal) en az 2 mm önerisiyle karşılaştırıldı. **Bu yalnız bir yerleşim kontrolüdür:** Yerel GND düzlemi ve via'lar eklendi; bütün cihazın dönüş yolları, güç dağıtımı ve RF henüz tamamlanmadı. 0,2 mm besleme segmentleri yalnız yerel pin çıkışlarıdır; kılavuzdaki daha geniş ana güç hatlarının yerine geçmez.

Eski 58,5 mm² PWR rezervi kaldırıldı; dönüştürücü ve yük anahtarı yerel devreleri ayrı gövde tahsisleriyle modelleniyor. C15–C18 modem çıkış kapasitörleri yerleşti; kalan güç elemanları henüz tamamlanmadı. Şarj entegresi alt kolda yerleşti; CHG rezervinin yerini Q1/R5/R6/R7/R206 aldı. Şarj girişinin koruma ve kontak alanı henüz ayrılmadı. LTE footprint'inin montaj avlusu kart sınırını aşıyor; gövde konumunun içeride olması montaj erişimini doğrulamaz. Kristal ve yeni pasiflerin yükseklik/tolerans modeli henüz tamamlanmadı.

## İşlemci toprak ağı

B.Cu üzerinde yerel toprak dolgusu, hemen yanındaki In4.Cu (L5) katmanında GND referans düzlemi var. Toplam 137 geçişli via var: 68 GND ve 69 sinyal/besleme via'sı. Dokuz GND via'sı işlemcinin merkez pedi altında. Reset denetleyicisi ve RC, buck ve şarj devresi ve yük anahtarı ve modemin 24 GND ucu dahil 91 GND pedi doldurulmuş bakır üzerinden aynı ağa bağlı. [Kontrol raporu](reports/ground.json), etiketleri değil gerçek dolgu geometrisini inceler: iç düzlem tek adadır. Aynı katmandaki örtüşen dolgular geometrik olarak birleştirildiğinde alt yüzde altı, üst yüzde iki ada vardır; her biri düzleme bir GND via ile bağlıdır. Bakır kontrolü 2911 düzlem noktası ve saat yolları altında 362 nokta içerir. Sinyal/besleme via'larının açıklık bölgesindeki 176 ızgara noktası ayrıca sayılır, GND varmış gibi kabul edilmez.

[Espressif](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#power-supply) merkez pedinde en az dokuz toprak via'sı önerir. Standart via çapı 0,50 mm, bitmiş delik adayı 0,30 mm. U1 altında iki SW ve iki GND via adayı 0,40/0,20 mm olarak ayrıldı; bunlar kör mikrovia değil, tam geçişli deliklerdir. Her iki tipte nominal halka 0,10 mm. Küçük via dizisi ve dolgu/kapama prosesi üretici onayı gerektirir. Altı katmanlı 0,6 mm kart ve bu proses üretici tarafından onaylanmadı. İç düzlem, antenler seçildiğinde gerekli bakır yasak alanlarına göre yeniden değerlendirilecek.

**Üretim şartı:** Bu sürümün via-in-pad delikleri reçineyle doldurulmalı ve bakırla kapatılmalı. İşlemci pasta açıklıkları bazı deliklerle örtüşür; yalnız maske ile örtme yeterli varsayılmadı. [Eurocircuits'in lehim kaçması açıklaması](https://www.eurocircuits.com/technical-guidelines/pcb-assembly-guidelines/solder-escape-wick/) bu kararın dayanağıdır. Gerber dosyası tek başına bu üretim talimatının yerine geçmez; üretime hazır paket verilmedi.

C204, C211 ve C212 için en yakın GND via merkezi sırasıyla 1,742; 0,398 ve 1,662 mm uzakta; bu mesafeler yüksek frekans yeterliliği kanıtı değildir. LTE pedleriyle çakışmayan konumlar seçildi; termal performans, dönüş empedansı, RF ve EMI ölçülmedi. Yerel 3,3 V dağıtımı eklendi; 3,3 V buck çıkışı yerel ağa bağlı, buck SYS girişi de şarj entegresine bağlı; pil/giriş uçları ve bütün devre hâlâ tamamlanmadı.

## Reset ve yerel 3,3 V dağıtımı

U202 TPS3808G33DBVR, C210, R201, C211, R202 ve R203 kart içine alındı. U202 üst yüzde (126,8; 123,4) mm konumunda. Reset çıkışı, işlemcinin CHIP_PU ucuna iç In2.Cu katmanından gider; 10 kΩ pull-up ve 1 µF RC ağı yerel olarak bağlıdır. GPIO0 açılış pull-up'ı ve manuel reset pull-up'ı da bağlıdır; servis konektörü ve diğer başlangıç dirençlerinin yerleşimi sürer.

C201, işlemcinin dört 3,3 V besleme pini, yakın bypass kapasitörleri, reset devresi ve L201 filtre girişi tek yerel bakır ağında birleştirildi. In3.Cu ana dalları 0,635 mm; ince pad çıkışlarından sonra yerel bağlantılar 0,254 mm kullanır. L201–C206/C207 RF besleme yolları 0,508 mm çizildi; işlemci padleri çevresindeki kısa 0,2 mm çıkışlar korunur. Bunlar DC/topoloji kontrolüdür; gerilim düşümü, geçici yük ve EMC doğrulaması değildir. U4 ve yerel filtre yerleşti; SYS şarj entegresine bağlı olsa da pil ve şarj girişi tamamlanmadı; çalışan bir 3,3 V besleme doğrulanmış değildir.

[TI TPS3808 veri sayfası](https://www.ti.com/lit/ds/symlink/tps3808.pdf) DBV paketinin 1,45 mm azami yüksekliğini verir. Kasa modeline bağlantı uçları/kalıp payı dahil 3,1 × 3,6 × 1,6 mm rezerv eklendi; son yükseklik 0,15 mm lehim tahsisi içerir ve üretim ölçümü değildir. C210 yerel 100 nF bypass'tır. CT ucu bağlantısız kalır; nominal reset bırakma gecikmesi 20 ms'dir.

## Kısmi şarj devresi yerleşimi

U1 BQ25628, L1, C1–C7, C25, R1 ve R4 aday konumlarına alındı. SYS, 3,3 V buck girişine bağlı; iç katmandaki ana dal 0,8 mm. Bootstrap C1 üst yüzde, U1 alt yüzde; C1 GND'ye değil BTST ve SW uçlarına bağlıdır. SW iç katmana dört via ile geçer. [Bakır ve CAD kontrolü](reports/charger-layout.json), PMID kapasitörünün toprak ucuyla U1 GND'nin aynı yüzey dolgusuna bağlı olduğunu da denetler.

Bu yerleşim üretime hazır değildir. İnce güç çıkışlarının akım/ısınma sınırı hesaplanmadı; yeni C25 bypass kapasitörüne yüzey GND yolu 1,655 mm, PMID yolu 1,358 mm oldu. C4 bulk kapasitörüne ek yüzey GND yolu 7,030 mm; dönüş empedansı doğrulanmadı. [TI yerleşim kılavuzu](https://www.ti.com/lit/ds/symlink/bq25628.pdf), PMID tarafında yakın küçük bypass ve bulk kapasitör düzeni tarif eder. C4 yanında C25 100 nF / 50 V / X7R bypass eklendi. [TDK C1005X7R1H104K050BB](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X7R1H104K050BB) adayının azami gövde yüksekliği 0,55 mm; lehim için 0,20 mm varsayımla CAD tahsisi 0,75 mm. KiCad IPC0402 pedlerinin üretici land önerisine uygunluğu ve etkin kapasite hâlâ onaylanmadı. Pil/giriş konnektörleri ve pil termistörüne giden NTC hattı açık; MCU, genişletici, şarj ve dönüştürücü I²C bakırı bağlandı. R5 şarj etkinleştirme köprüsü DNP olarak kalır; 270 mAh pilin şarj profili onaylanmadı.

## 3,3 V buck yerleşimi

U4 TPS62840DLCR, L3, R14, C19, C20 ve C21 alt yüzde yerleştirildi. [Bağlantı ve mekanik kontrol raporu](reports/buck-layout.json). VIN–C19 yolu 1,845 mm; SW–L3 yolu 1,85 mm ve via içermez. Çıkış bobini C20'ye 1,425 mm yol ile bağlıdır. VOS algılama ucu C20'ye ayrı 7,424 mm yoldan gider. Giriş ve çıkışta ikişer geçişli via kullanıldı; **giriş şarj entegresinin SYS ağına bağlandı; gerçek besleme doğrulanmadı**. Bobinin merkezindeki yüzey bakırı yasağı dolgu geometrisinde denetlendi.

[TI veri sayfası](https://www.ti.com/lit/ds/symlink/tps62840.pdf), DLC sürümü için 750 mA'ya kadar çıkış ve 1 mm azami paket yüksekliği verir. Kasa modelinde U4'e 0,2 mm lehim tahsisiyle 1,2 mm, Murata L3'e aynı tahsisle 1,4 mm ayrıldı. L3 alt yüz boşluğunu tamamen kullanır; üretim toleransı ve mekanik tutma hâlâ açık. Kamera/GNSS/MCU eşzamanlı tepe yükü ve pilin düşük gerilimindeki çalışma payı ölçülmedi.

Şemadaki doğrudan MCU_3V3–GND kapasitörlerinin nominal toplamı **42,1 µF**; RF filtre kolu ayrıca 11 µF içerir. Bu sayılar gerçek etkin kapasite veya stabilite kanıtı değildir. Kesin kapasitör kodları, DC gerilim/sıcaklık eğrileri, bütün LC ağının kararlılığı ve başlangıç akımı doğrulanmalı. C20'nin tek başına 22 µF olması, bütün yük ağının onaylı olduğu anlamına gelmez.

## Doğrulama sonucu

- KiCad ERC: **0 hata, 0 uyarı**. Kamera besleme ve arayüz uçları devreye eklendi; bu sonuç görüntü yakalamanın veya fiziksel donanımın doğrulandığı anlamına gelmez.
- XML netlistinde 812 parça-pin bağlantısı kontrol edildi; sayfalar arası I²C, şarj durumları, modem PG/ON ve expander RESET ayrıca denetlendi.
- PCB'de 921 pad-net ataması kontrol edildi. Şema UUID yolları korundu; KiCad şema/PCB karşılaştırması çalıştırıldı.
- DRC: **429 çizilmemiş bağlantı ve 2 eksik footprint**. Diğer DRC ihlali yok. Bu sonuç DRC'nin temiz olduğu anlamına gelmez. 429 sayısı hem DRC raporundan hem `BuildConnectivity()` / `GetUnconnectedCount(False)` ile karttan doğrudan doğrulandı.
- Eksik footprint'ler: J1 ve J202. Şarj ve RF bağlantılarının fiziksel seçimi gerekiyor; J2 pil soketi henüz yerleştirilmemiş adaydır. Düğmeler ve servis alanı [arayüz notunda](INTERFACES.md) açıklandı. Üç güç bobininin üretici çizimlerine dayanan footprint’leri eklendi; elektriksel ve ısıl yeterlilikleri hâlâ doğrulanmalı.

0,4 mm adımlı TPS63811'in üretici önerisi pad'leri arasında 0,17 mm boşluk var. Bu nedenle bu taslağın net sınıfı için 0,15 mm açıklık kullanıldı; üreticinin PCB prosesi onaylanmış değildir. Kamera DQN regülatörlerinin üretici maskesine uygun pedleri arasındaki yaklaşık 0,1196 mm açıklık için yalnız bu üç footprint içinde 0,10 mm aday kural kullanılır; bu proses henüz onaylanmadı. Varsayılan 0,2 mm sinyal yolu / 0,5 mm via / 0,30 mm delik değerleri, güç yolları veya RF empedansı tasarımının yerine geçmez. Güç akımı, HDI gereksinimi, katman dizilimi ve üretilebilirlik daha sonra doğrulanmalı.

## İşlemciye özel kararlar

ESP32-S3FH4R2'nin paket içindeki Quad flash ve PSRAM'ı kullanılıyor. 28 ve 30–35 numaralı bacaklar harici olarak bağlantısız bırakıldı. VDD_SPI, işlemcinin bellek beslemesi çıkışı olarak 100 nF + 1 µF ile ayrıştırıldı; doğrudan 3,3 V'a kısa devre edilmedi. RF beslemesi filtresinin çıkışındaki güç bayrağı yalnız L201 üzerinden gerçek beslemeyi belgeliyor.

**Önceki pin tablosu düzeltildi:** GPIO48 paket bacağı **36**, GPIO47 paket bacağı **37**. Dolayısıyla expander RESET, U201/36; modem PG, U201/37 üzerindedir. Yazılımdaki GPIO numaraları aynı kaldı; yalnız hatalı fiziksel bacak eşlemesi düzeltildi.

Bu varyantın merkez pedi 5,7 mm nominaldir (5,6–5,8 mm paket aralığı). Standart ESP32-S3'ün 4 mm EP footprint'i kullanılmadı. Yeni footprint, 5,7 mm EP ve 0,4 mm pin adımıyla mühendislik taslağıdır. Land uzunluğu/genişliği, pasta açıklıkları ve dokuz termal via ve dolgu/kapama prosesi montaj üreticisiyle gözden geçirilmeli. Paket yüksekliği azami 0,9 mm.

TPS3808G33DBVR, 3,07 V nominal eşikle işlemci beslemesini izler. CT açık, nominal 20 ms reset bırakma gecikmesi; CHIP_PU üzerinde ayrıca 10 kΩ / 1 µF bulunur. Manuel reset MR üzerinden yapılır. SOT-23-6 paketinin azami 1,45 mm yüksekliği alt yüz rezervine uygun kabul edilmedi; üst yüzde yerleşmelidir.

ABM8-40.000MHZ-10-D1G-T, 40 MHz / 10 pF kristal adayıdır. İlk tolerans ±10 ppm, sıcaklık kararlılığı ±15 ppm; RF frekans doğruluğu tüm kullanım sıcaklığında doğrulanmadı. 15 pF yük kondansatörleri 2,5 pF parazitik varsayımı, 24 nH seri eleman üretici başlangıç önerisiyle seçildi. Bunlar ölçüm sonrası ayarlanacak değerlerdir. RF eşleme elemanları ve 2 nH besleme filtresinin kesin tedarik kodları henüz seçilmedi.

GPIO0/3/46 için açılış kutuplamaları var; GPIO45 şarj izni olarak kullanıldığından açılışta LOW tutulur. Şarj ARM direnci DNP kalır. UART0 açılış mesajlarına karşı modem izolasyonu LTE sayfalarına eklendi; ESP32 UART/AT/PDP kodu derlendi; fiziksel modem iletişimi denenmedi. Servis bağlantısı USB VBUS/şarj girişi değildir; harici 3,3 V kaynağı çalışan dahili regülatöre karşı bağlanmamalı. USB ESD ve gerçek bağlantı geometrisi henüz eksiktir.

## Kalan işler

Kameranın gerçek güç rampaları/izolasyonu/FFC, GNSS anteni ve RF doğrulaması, LTE/eSIM profil ve fiziksel doğrulaması, ses/titreşimin fiziksel doğrulaması ve antenler bu projede henüz tamamlanmadı. Fiziksel yerleşim, güç/RF yönlendirmesi, kasa bağlantıları, pil paketi, ısıl test, ağırlık ve çalışma süresi açık. ESP32 devreye alma ve JPEG yakalama kodu hedefte derlendi; tüm cihaz firmware'i ve fiziksel doğrulama henüz tamamlanmadı. Mevcut host sürücü testleri bu yeni devrenin çalıştığını kanıtlamaz.

Kaynaklar: [Espressif ESP32-S3 v2.2, IO MUX tablosu ve Şekil 7-2](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf), [Espressif donanım kontrol listesi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html), [TI TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf), [Abracon ABM8](https://abracon.com/Resonators/abm8.pdf). Güç ve expander kaynakları önceki alt devre klasörlerinde kayıtlıdır.

Yeniden üretim: proje kökünde `source scripts/env.sh`, `python3 scripts/hardware/build_v10_electrical.py`; KiCad CLI ile ERC/XML/SVG dışa aktarımı; `python3 scripts/hardware/build_v10_board.py`; KiCad DRC'yi `--schematic-parity` ile çalıştırma; ardından `python3 scripts/hardware/check_v10_electrical.py`. Bu sırayı izlemek şemadan eski netlistin karta aktarılmasını önler.

Tam elektrik doğrulama akışı `bash scripts/hardware/check_v10_all.sh` ile tekrar çalıştırılabilir. Yedi taşınabilir sürücü toplam 361 host senaryosunu geçer; gerçek cihaz doğrulaması değildir. GPS ayrıntıları, CT kondansatörlerinin 50 V düzeltmesi ve anten adaylarının neden elendiği [GNSS notundadır](GNSS.md).

## Ses devresi ve yazılımı

U401 MAX98357AETE+T, mevcut 8 Ω / 0,8 W CMS-150803-088S-X8 hoparlör adayını sürer. Yeni sayfa `audio_speech.kicad_sch`; dokuz parçanın tümü gerçek netlist ve PCB'ye aktarılır. Amplifikatör, kartın altındaki ses alanına aday konumda yerleştirildi; hoparlör temasları ve destek elemanları henüz kart dışında. Tüm ses devresinin yerleştiği iddia edilmez.

Besleme SYS üzerinden, izin verilen 2,5–5,5 V aralığında olmalı. Kazanç 100 kΩ ile 3 dB; SD_MODE, AMP_EN'den 2 kΩ seri dirençle sürülür. Bu direnç SYS gerilimi 3,3 V mantığın altına indiğinde üreticinin önerdiği giriş akımı sınırlamasını sağlar. R107 açılışta AMP_EN'i aşağı çeker. Ses yokken SD_MODE düşük tutulur; yalnız saatleri durdurmak aynı düşük tüketim modu değildir. I²S çıkışları GPIO38/39/40, fiziksel paket pinleri 43/44/45'tir. Köprü çıkışlı hoparlörün iki ucu da aktiftir; hiçbir uç GND'ye bağlanmaz.

Üretici 90-0031 Rev C çiziminden 0,8 × 0,3 mm, 0,5 mm adımlı pedler, 2,85 mm karşı sıra merkez uzaklığı ve 1,23 × 1,23 mm merkez ped üretildi. Termal via/stencil prosesi henüz onaylanmadı. Hoparlörde 2 × 2 mm yaylı temas pedleri, 13,9 mm merkez aralığı ve 3,09 mm yan kaçıklık kullanıldı; pasta açıklığı yoktur. Metal kaplama, baskı kuvveti, tutucu, polarite yönü ve akustik conta doğrulanmalı. Hoparlörün 3,5 cm³ test kutusunda verilen performansı, bu kasanın sonucu sayılmaz.

`AudioSpeech.h`, çözümlenmiş 16 kHz PCM16 mono sesi standart 16 bit stereo I²S'e çoğaltır. Başlangıçta 10 ms sessizlik, yaklaşık 10 ms dijital kazanç geçişi ve en fazla 0,5 sayısal kazanç uygulanır. 100 ms veri gelmezse ses kapanır. Durma/hata önce yükselteci kapatır, sonra DMA kuyruğunu temizler; I²C hatası expander'ın fiziksel resetini gerektirir ve diğer alt sistemleri etkiler. Kısmi tampon kabulünde işlenmeyen örnekler çağırana bırakılır. Ham WAV/HTTP verisi PCM olarak verilmemelidir. Çağrılar tek yürütme bağlamından yapılmalıdır.

**ESP32 I²S HAL hedef derlemesine eklendi.** `Esp32AudioI2s`, 16 kHz / stereo 16 bit standart I²S için yapılandırılır: nominal BCLK 512 kHz, LRCLK 16 kHz. DMA otomatik sıfırlama seçilidir; yazma sıfır zaman aşımı ve en fazla 128 kareyle sınırlı, duruşta kanal kapatılıp silinir. [Deneme komutu ve ayrıntılar](../../../firmware/esp32/RehberV10/TARGET.md#i²s-ses-çıkışı). 20 adaptör ve 11 kısa ses akışı testi geçti. 23 host senaryosu ve bütün PCM16 kod aralığı kontrol edildi; gerçek saatler, akustik seviye, konuşma anlaşılırlığı, RF etkileşimi, hoparlör sıcaklığı ve pil tüketimi doğrulanmadı. Dijital seviye sınırı akustik veya hoparlör güvenliği sertifikası değildir.

Kaynaklar: [MAX98357A veri sayfası, Rev 16](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf?isDownload=true), [ADI 90-0031 land pattern](https://mds.analog.com/api/public/content/90-0031.pdf), [hoparlör çizimi](https://www.sameskydevices.com/product/resource/cms-150803-088s-x8.pdf). [Bağlantı kontrol raporu](reports/audio-connectivity.json), [host testi](../../../tests/media/audio_speech_v10_test.cpp).

## Titreşim devresi

`haptic_motors.kicad_sch` sayfasında 15 parça eklendi. TPS7A0230PDBVR, SYS hattından ayrı 3 V / 200 mA motor beslemesi üretir; EN sürekli SYS'e bağlıdır. DBV paketi üst yüzde yerleşmeli; 1,45 mm azami yükseklik alt yüz rezervine uygun kabul edilmedi. Girişte 2,2 µF, çıkışta 4,7 µF kullanılır; gerilim/sıcaklık altında etkin çıkış kapasitesi 0,5–22 µF aralığında kalmalıdır. Regülatör ısıl ve geçici yük davranışı ölçülmedi.

Her motorda PMV20XNER MOSFET, 330 Ω kapı direnci, yerel 47 kΩ kapı–toprak direnci ve BAT54H geri tepme diyodu vardır. Diyot katodu 3 V'a, anodu anahtarlanan motor dönüşüne bağlanır. GPIO7/8 hatlarının önceki 100 kΩ dirençleri de korunur. SOT-23 ve SOD-123F standart KiCad footprint'leri adaydır; üretici montaj prosesiyle onaylanmadı. Daha küçük CSD13380F3 incelendi; üretim paylarını zorlayan maske tanımlı pedler yerine bu aşamada standart paket seçildi.

M501/M502 fiziksel olarak kordon köklerindedir. PCB üzerindeki footprint motor gövdesi değil, iki kablo lehim pedidir; pasta açıklığı yoktur. Kablo kesiti, çekme yükü, sızdırmazlık, bilekte yorulma ve mekanik tespit açık konulardır. Tüm yeni parçalar kart dışında yerleşim bekler.

307-105 adayının veri sayfası **prototip numune hedef şartnamesidir**. Belirtilen 3 V nominal / 3,6 V üst sınır ve 85 mA azami başlangıç akımı esas alındı; üretim partisi uygunluğu kanıtlanmadı. Tam dolu 4,35 V pil motora doğrudan bağlanmaz. İki motorun nominal başlangıç toplamı 170 mA olsa da yazılım yalnız birini çalıştırır. Bu karşılaştırma sıkışma, kısa devre veya sıcaklık testi değildir. Düşük SYS geriliminde LDO regülasyonu ve titreşim gücü düşebilir.

`HapticCues.h` sol/sağ için 200 ms tek darbe; düz ilerleme için sırayla 140 ms sol/sağ; varış için dört dönüşümlü 140 ms darbe üretir. Her darbeden önce en az 100 ms boşluk vardır. Desen sırasında yeni istek kuyruğa alınmaz; yön değişikliği için çağıran STOP verip yeni isteği başlatır. STOP her durumda iki çıkışı LOW yapar. 50 ms'den uzun servis gecikmesi, sürücüye yeniden girildiğinde hataya ve kapanmaya yol açar. **İşlemci durmuşken bu yazılım motoru kapatamaz:** gerçek watchdog/reset ve GPIO davranışı hedefte doğrulanmalıdır. Hatadan sonra açık `begin()` çağrısı gerekir. Navigasyonun konum geçerliliğini denetlemek üst uygulamanın görevidir.

17 host senaryosu ve desenin 961 anında STOP kontrolü geçti. Gerçek GPIO HAL, regülatör geçişleri, EMI/GNSS etkisi, titreşim algısı, motor ömrü, kordon konforu ve enerji tüketimi ölçülmedi. Motorun katalogdaki durma süresi garanti edilmiş desen ayrımı değildir.

Kaynaklar: [TI TPS7A02](https://www.ti.com/lit/ds/symlink/tps7a02.pdf), [Nexperia PMV20XNE](https://assets.nexperia.com/documents/data-sheet/PMV20XNE.pdf), [BAT54H](https://assets.nexperia.com/documents/data-sheet/BAT54H.pdf), [307-105 numune şartnamesi](https://precisionmicrodrives.com/cdn/catalog_product/396d1ea7-4702-4e8e-9a74-30515124a196/307-105-datasheet.pdf). [Devre kontrolü](reports/haptic-connectivity.json), [sürücü testi](../../../tests/media/haptic_cues_v10_test.cpp).

KiCad 9.0.2 kaynak kodundaki [EXTENDED_ERROR_LIMIT](https://raw.githubusercontent.com/KiCad/kicad-source-mirror/9.0.2/pcbnew/drc/drc_engine.cpp) 499 değerindedir. Önceki raporlar bu liste uzunluğunu toplam gibi sunuyordu; güncel `connectivity.json` hem raporlanan kayıt sayısını hem gerçek ratsnest sayısını ayrı tutar.

Pil bağlantısında J2 için AWG24 güç kablosuyla DF65 adayı eklendi. [Pin dizilimi, akım ve yerleşim sınırları](../power/BATTERY_PORT.md); [bağlantı kontrolü](reports/battery-port.json). J1 ve J202 fiziksel bağlantıları eksik kalır.

Kameranın [taşınabilir güç sürücüsü](../../../firmware/esp32/RehberV10/CAMERA_POWER.md) eklendi: 122 host senaryosu, 534 farklı açılış anında STOP ve gecikmeli komut süreleri denetlendi. Donanım gerilim geri bildirimi yoktur; sensör yapılandırması, ESP32 JPEG yakalama kodu derlendi; fiziksel görüntü/OCR doğrulaması tamamlanmadı.

[ESP32-S3 hedef programı](../../../firmware/esp32/RehberV10/TARGET.md) artık derleniyor: güvenli GPIO başlangıcı, tek sahipli I²C, expander, kamera saati ve SCCB kimlik okuması. Bu sürüm tüm bileklik işlevlerini içermez; kamera JPEG entegrasyonu derlendi; ADC/UART/AT ve IPv4 PDP kodu derlendi; I²S adaptörü, kısa deneme sesi ve Helix MP3 oynatma derlendi; canlı TLS/OCR ve fiziksel kamera/ses testi açık. [Derleme kanıtı](reports/target-build.json).

## Yerel pil sıcaklık bölücüsü

R2 (5,23 kΩ, Panasonic ERJ2RKF5231X) ve R3 (30,1 kΩ, ERJ2RKF3012X) alt yüze yerleştirildi. BQ25628 TS_BIAS → R2 ve TS → R2/R3 yolları ile R3 için ayrı GND via bağlantısı çizildi; gerçek bakır bağlantısı ve dolgu kontrolleri geçti. Pilin 103AT-2 termistörü ve konnektöre giden hat henüz bağlı değildir.

[Panasonic ERJ2R veri sayfasındaki](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf) azami 1,05 × 0,55 × 0,40 mm gövdeye 0,20 mm varsayımsal lehim payı eklenerek v10/v11 CAD modellerine işlendi. Genel KiCad 0402 ayak izi, lehim payı, montaj toleransı ve gerçek sıcaklık ölçümü doğrulanmadı. [Bağlantı ve yol uzunluğu raporu](reports/charger-layout.json).

## Şarj etkinleştirme hattı

GPIO45 (U201.51) → R6 → Q1 gate ve R206/R7 aşağı çekme dirençleri, Q1 drain → R5.1, R5.2 → R4/U1 CE yolları çizildi. R5 **DNP** kalır: boş köprünün iki tarafı bakırla birbirine bağlı değildir. Bu yerleşim şarjı etkinleştirmez. Kontroller gerçek bakırın bağlantısını, GND dolgularını ve CAD merkezlerini sınar; pil şarj profili, GPIO sürüş seviyesi ve sıcaklığa bağlı sızıntı doğrulanmadı.

Q1 için [Nexperia 2N7002](https://assets.nexperia.com/documents/data-sheet/2N7002.pdf) gövde/bacak zarfı 2,5 × 3,0 × 1,1 mm; CAD yüksekliği varsayılan 0,2 mm lehim payıyla 1,3 mm. Veri sayfası 3,3 V gate için azami iletim direnci garantisi vermez; parça elektriksel olarak kesinleştirilmedi. R6: [ERJ2RKF1000X](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF1000X), R7/R206: [ERJ2RKF1003X](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF1003X). Genel KiCad ayak izleri montaj için onaylanmadı.

CHARGE_ALLOW toplam bakır uzunluğu 62,743 mm, üç via; CE ağı 19,437 mm, üç via. MOSFET gate ağı 5,317 mm. CHARGE_ALLOW iç yolları In2.Cu/In3.Cu üzerindedir; EMC, ani darbe bağışıklığı ve açılış davranışı fiziksel test gerektirir. [Kontrol raporu](reports/charger-layout.json).

## Kontrol genişleticisi ve I²C yerleşimi

U101 TCA9539 beslemesi C101/C102 üzerinden 3,3 V ağına bağlandı; A0/A1, GND ve merkez pedi topraklandı. Şarj entegresinin SDA/SCL uçları U101 ve R15/R16 4,7 kΩ pullup dirençlerine bağlıdır. İşlemcinin SDA/SCL uçları aynı ağa bağlandı. U201.36 → U101.24 reset yolu ve R111 100 kΩ aşağı çekme direnci de bağlıdır. **Bunlar bakır bağlantı kontrolleridir; gerçek veri yolu ve reset davranışı henüz denenmedi.** Modem dönüştürücüsünün dalı bağlandı; kamera dalı açık. [Gerçek bakır kontrolü](reports/i2c-layout.json).

[TCA9539 yerleşim kılavuzu](https://www.ti.com/lit/ds/symlink/tca9539.pdf), besleme uçlarının yakınına küçük ve büyük bypass kapasitörleri önerir. C101/C102 için şimdilik genel 0402 ayak izi ve 1 mm yükseklik tahsisi var; parça kodları, etkin kapasite ve lehim yüksekliği kesinleşmedi. R15/R16 için [Panasonic ERJ2RKF4701X](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF4701X) aday. U101 gövdesi ve dört pasif v10/v11 CAD modellerinde yer alıyor.

SCL 46,164 mm, SDA 48,862 mm toplam çizilmiş yol içerir; SCL beş, SDA dört via kullanır. In3.Cu üzerindeki SCL izinin SW bakırına en yakın kenar mesafesi 0,5149 mm; SCL via bakırı da hesaba katıldığında en küçük açıklık 0,3399 mm. Bunlar geometrik mesafelerdir, EMC onayı değildir. Hedef başlangıç hızı 100 kHz; yükselme süresi ve gerçek dalga biçimleri ölçülmedi. Şarj CE yolu I²C çıkışlarına yer açmak için yeniden çizildi; R5 DNP kalır.

İşlemci çıkışına yer açmak için C211 ve R203 yeniden yerleştirildi; GPIO0 boot hattı In1.Cu üzerinden yeniden çizildi. Eski boot ve reset bağlantıları gerçek bakırdan tekrar doğrulandı. C211 yanında yeni GND via bulunur; bu via ile pad merkezi arası 0,398 mm. R111, taşınan C211 ve R203 v10/v11 mekanik modellerine eklendi. R111 için Panasonic ERJ2RKF1003X; R203 için [ERJ2RKF1002X](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF1002X) adayları kullanıldı. C211 hâlâ genel 0402, 1 mm yükseklik tahsisidir; kesin kapasitör seçimi, RC süresi ve açılış rampası doğrulanmadı.

## Modem dönüştürücüsünün yerel yerleşimi

U2 TPS63811YFFR, L2 XFL4012-471MEC, C8 ve C12 alt yüzde yerleştirildi ve v10/v11 kasa modelleriyle eşleştirildi. Giriş uçları C8'e, çıkış uçları C12'ye; iki anahtarlama ucu bobinin iki padine bağlı. Anahtarlama yolları aynı yüzde, viasız; 0,2 mm kısa pad çıkışlarından sonra 0,635 mm genişliyor. Her ağdaki dar kısımların toplamı 0,9 mm. LX1 toplamı 4,715 mm; LX2 toplamı 7,285 mm. Akım taşıma, parazitik endüktans ve ısıl davranış ölçülmedi. [Bakır ve CAD kontrolü](reports/converter-layout.json).

Altı yerel GND padinin dolguya teması doğrulandı. Yeni alt yüz dolgusu mevcut GND ağıyla birleşiyor; tüm birleşmiş adalar L5 düzlemine via ile bağlı. Bu kontrol bir RF/EMC onayı değildir. L2 azami 1,2 mm gövdeye 0,2 mm varsayılan montaj payıyla alt yüzdeki 1,4 mm alanı bütünüyle kullanıyor. U2 için TI azami 1,374 × 2,285 × 0,625 mm gövde ve ayrıca 0,2 mm montaj payı ayrıldı. C8/C12 gövdeleri kesin sipariş kodu seçilene kadar geçici tahsislerdir.

**Bu besleme devresi henüz çalıştırılamaz:** U3 yerel devresi, giriş beslemesi ve işlemci kontrol yolları bağlandı; modemin besleme uçları ve C15–C18 depolama ağı da bağlıdır. C601–C603 bypass ağı bağlandı; modemin 24 GND ucu düzleme bağlıdır. Diğer arayüzler, dar güç çıkışları, RF dönüş yeterliliği ve fiziksel çalışma tamamlanmadı. C9/C10/C11 çıkış kapasitörlerinin bakır bağlantıları tamamlandı; etkin kapasiteleri ve geçici yük tepkisi doğrulanmadı. C8'in SYS kaynağına bakır bağlantısı tamamlandı. R10/EN ve dönüştürücü I²C bakırı bağlıdır. PWR rezervi kaldırıldı; tüm güç devresinin sığdığı henüz kanıtlanmadı. Etkin giriş/çıkış kapasitesi, bobin doyumu, çıkış geçişleri, kapalı kasa sıcaklığı ve batarya akımı doğrulanmalı.

Dönüştürücü kontrol bağlantıları: U201.47 → U2.A1 → R10.1, R10.2 → GND. R10 100 kΩ'dur; açılışta EN'i aşağı çeken devre bağlantısı çizildi, fiziksel açılış ve reset davranışı ölçülmedi. SDA mevcut MCU via'sına alt yüzden, SCL ayrı bir via üzerinden iç katmandan bağlandı. Tüm çizilmiş I²C hatları/viaları ile aynı katmanda kesişen anahtarlama yolları/viaları arasındaki en küçük kenar açıklığı 0.225 mm; pad açıklıklarını ayrıca KiCad DRC kontrol eder. Bu mesafe EMC uygunluğu anlamına gelmez.

C203 sola taşındı; yerel besleme/GND via'ları, şarj izin hattı ve boot hattı buna göre yeniden çizildi. R10 ve C203 kasa modelinde ayrı gövde tahsisleri olarak bulunur. Dönüştürücünün GND padleri arasındaki dolgu ayrı bir ada oluşturduğundan (136,9; 117,2) mm konumunda L5'e geçiş eklendi. Bu via U2'nin GND lehim alanlarıyla örtüşür: dolgu ve bakır kapama işlemi, lehim şablonu ve üretici onayı gerekir. Gerçek lehimleme ve çalışma doğrulanmadı.

SYS girişi C8'e bağlandı: alt yüzde 0,635 mm yol, iki 0,5/0,3 mm geçişli via ve In1 üzerinde 0,8 mm hat kullanıldı. Bu bağlantı şarj devresinden gelen SYS ağına kadar gerçek bakırdan doğrulandı; mevcut regülatör, I²C ve GND kontrolleri tekrar geçti. PCB kenarında 0,5 mm bakır açıklığı korunuyor. Akım kapasitesi ve ısıl performans henüz ölçülmedi.

Çıkış kapasitörlerinin üst yüz denemesi **mekanik olarak reddedildi**. Modeme yakın ilk konumlar U601 montaj boşluğuna girdi; daha gerideki C9/C10/C11 gövdeleri bu kez yükseltilmiş batarya FPC'siyle kesişti. O denemedeki konumlar iptal edildi; güncel yerleşim aşağıdaki sağ kenar düzenidir. [Reddedilen yerleşim ve gerekçe](../research/converter-bulk-fit-rejected.json) korunuyor. Batarya konektörü/FPC ile sağ kenar yerleşimi birlikte yeniden düzenlendi. Çıkış döngüsünün akım, endüktans ve geçici yük tepkisi hâlâ doğrulanmalı. Elektriksel DRC'nin geçmesi, kasa uyumunu kanıtlamadı.

Güncel çıkış kapasitörleri üst yüzde x=143,25 mm'de, y=122,00 / 123,60 / 125,20 mm konumlarında. Üçü de PRE_3V8 hattına ve mevcut GND via'larına bağlı. Batarya konektörü gövde rezervi 0,65 mm sola kaydırıldı; merkez artık kasaya göre (38,85; 23,75) mm. Kapasitör gövdeleriyle bu rezerv arasında 0,65 mm yatay pay, son kapasitörle kamera arasında 0,8 mm boyuna pay var. Bunlar geçici kapasitör gövde ölçülerine göre nominal paylardır.

R3 mm batarya şeridi bükümü korunuyor. Konektör rezervinden önceki düz kısım 3,067 mm, şeridin toplam merkez çizgisi 18,672 mm oldu. Şerit, 0,25 mm taşıyıcı payı ve kapasitör gövdelerinin kesişmediği yeniden doğrulandı. Elektriksel J2 hâlâ DF65'tir; BM25 rezervinin kesin footprint, pin eşlemesi ve montaj tasarımı tamamlanmadı.

SYS via çifti C9–C11 padlerine yer açmak için (143,8;126,2) ve (143,8;126,85) mm'ye taşındı. PRE_3V8, C12 yakınından In1 ile sağ kenara çıkıyor; geniş bölümler 0,635 mm, kısa çıkışlar 0,2 mm ve geçişler 0,5/0,3 mm via. Tek çıkış via'sı ve uzun hat nedeniyle **akım/ısıl ve geçici yük doğrulaması olmadan çalışan bir modem beslemesi kabul edilemez**. Şemadaki üç adet 22 µF nominal toplam 66 µF'tır; TPS63811 için gereken en az 16 µF etkin kapasite henüz kanıtlanmadı.


## Modem yük anahtarı yerleşimi

U3 TPS22992RXPR, C13/C14 ve R11/R12/R13 alt yüze yerleştirildi. U3 merkezi (128,1;122,3) mm. VIN ve VBIAS, PRE_3V8 dönüştürücü çıkışına; PG pullup direnci MCU_3V3 ağına bağlıdır. 100 kΩ EN aşağı çekme, 100 Ω deşarj direnci ve 4,7 nF / 50 V CT kapasitörünün yerel bakır bağlantıları tamamlandı. Dört yerel GND pedi dolgu üzerinden düzleme bağlıdır. [Yük anahtarı kontrol raporu](reports/load-switch-layout.json).

[TI TPS22992 veri sayfası](https://www.ti.com/lit/ds/symlink/tps22992.pdf), SLVSFT0A bölüm 11'de çoğu durum için girişte 1 µF önerir. C13 bu nedenle 100 nF yerine **1 µF / 10 V** olarak güncellendi. PRE_3V8 hattının şemadaki toplam nominal kapasitesi C9–C13 dahil 67,1 µF oldu; etkin kapasite ve geçici yük tepkisi ölçülmedi. Uzun PRE besleme yolu, tek giriş via'sı ve dar pin çıkışları için akım/ısıl sınır belirlenmedi.

U3 için üretici azami gövdesi 1,35 × 1,60 × 0,80 mm; varsayılan 0,20 mm lehim payıyla CAD yüksekliği 1,00 mm. Altı parçanın v10/v11 gövde tahsisleri PCB merkezleriyle eşleştirildi. Pasif parça kodları, R11 darbe dayanımı, C13 gerilim altında kapasitesi ve gerçek montaj toleransları kesinleşmedi.

**U201.48 → U3.8 EN/R12 ve U3.3 PG/R13 → U201.37 bakırı tamamlandı. U3 çıkışı → modem ve C15–C18 depolama ağı da bağlıdır; modemin 24 GND ucu düzleme bağlıdır. Dar pin/via geçişleri, RF dönüş yeterliliği ve fiziksel besleme doğrulaması tamamlanmadı.** Fiziksel açılışta kapalı kalma, yükselme/deşarj süreleri, gerilim düşümü ve sıcaklık doğrulanmadı. Yerel bakır ve nominal kasa kontrolünün geçmesi çalışan modem beslemesi anlamına gelmez.


Yük anahtarının LTE_CONNECT hattı 21,237 mm, LTE_PG hattı 21,701 mm toplam bakır içerir; ikisi de 0,15 mm genişliğinde ve ikişer 0,5/0,3 mm geçişli via kullanır. Açma hattı In1.Cu, durum hattı In3.Cu üzerinden gider. İşlemcinin mevcut 3,3 V ana hattı üst bölgede yeniden dolaştırıldı; 0,635 mm genişliği korundu. Mevcut dönüştürücü EN çıkışı da bu iki hattın çıkışına yer açmak için düzenlendi. Yeni kontrol bağlantılarıyla birlikte besleme, reset, I²C ve dolgu bağlantıları gerçek bakır üzerinden tekrar denetlendi. Fiziksel reset sırasında yük anahtarının kapalı kalması ve PG zamanlaması henüz ölçülmedi.


## Modem çıkış kapasitörleri ve besleme yolu

C15/C16/C17 alt yüzde, sırasıyla (126,7;117,8), (124,4;119,0) ve (128,7;119,8) mm konumlarına yerleştirildi. C18 100 nF, (124,0;113,6) mm konumundadır. Üç 47 µF eleman için [Murata GRM188R60J476ME15 ailesi](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/dynamic-model/component-list-d-mlcc-2506.ashx?cvid=20250805040419000000&la=en) nominal 47 µF / 6,3 V / X5R / 0603 adayını destekler. Kesin sipariş kodu, DC gerilim altında kapasite ve geçici yük tepkisi henüz doğrulanmadı. Bağlanan C15–C18'in nominal toplamı 141,1 µF'tır.

U3.6 → C15–C18 → U601.42/43 artık tek bakır ağıdır. Ana koridor 2 mm, bulk dalları 0,635 mm, yerel çıkışlar 0,254/0,508/0,635 mm; dört 0,5/0,3 mm geçişli via vardır. Anahtardan iç katmana ve bulk ağındaki geçiş tek via kullanır; modem girişinde iki via bulunur. Bu geometriye 2 A çalışma yeterliliği atanmamıştır. Tam bakır uzunluğu ve genişlikler [yerel besleme raporundadır](reports/load-switch-layout.json).

U601'in 24 GND ucu üst yüz yerel dolgusuna bağlıdır. Dolgu tek bakır adasıdır ve mevcut 26 GND via üzerinden iç düzleme ulaşır. C15–C18 ve C601–C603 toprak dönüşleri de kontrol edilir. Yalnız bu süreklilik kontrolünün geçmesi RF veya çalışan modem kanıtı değildir.

Kapasitörlerin dört gövde tahsisi v10/v11 CAD'e eklendi. Büyük kapasitörler için geçici 1,8 × 1,0 × 1,4 mm tahsis kullanılır; 1,4 mm lehim dahil toplam alan bütçesidir, doğrulanmış parça yüksekliği değildir ve alt yüzün nominal payını tamamen tüketir. Kasa, PCB, batarya şeridi ve mevcut gövde tahsisleriyle kesişme kontrolleri geçti. Tüm BOM, montaj toleransları ve gerçek kütle doğrulanmış değildir.


## Modem bypass ağı ve açık güç yolu uygunsuzluğu

C601 100 nF, C602 33 pF ve C603 10 pF alt yüzde x=124,3 mm, y=109,6 / 110,6 / 111,6 mm konumlarına yerleştirildi. C18 ters çevrildi; pozitif ucu üzerinden bypass dalı beslendi. C602/C603 yanında GND via'sı var. Üç yeni parçanın pad bağlantıları, toprak dolguları ve geçici gövde tahsisleri kontrol edildi. Kesin sipariş kodları ve RF filtre davranışı doğrulanmadı.

LTE_PG işlemci çıkış via'sı (124,3;108,15) mm'ye taşındı; yanındaki işlemci uçlarına açıklık korunarak yol yeniden çizildi. Böylece bypass elemanlarına yer açıldı. Mevcut besleme, reset, I²C ve diğer çizilmiş kontrol bağlantıları tekrar kontrol edildi.

**Üretim öncesi çözülmesi gereken güç yolu eksikliği:** [Quectel EG800Q Hardware Design V1.1, bölüm 3.4.3, sayfa 27](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf) VBAT ana yolunun en az 2 mm olmasını önerir. Önceki 0,635 mm ana koridor kaldırılıp 2 mm koridor eklendi. Dar IC/modül çıkışları ve via geçişleri hâlâ 2 mm altında; bunlar onaylı istisna değildir. DRC açıklık kontrolünün geçmesi tam güç yeterliliğini kanıtlamaz. Dar çıkışlar/vialar ve yük altındaki gerilim düşümü ayrıca doğrulanmalıdır. Bu fark [kaynak denetiminde](../research/lte-source-audit.json) ve [besleme raporunda](reports/load-switch-layout.json) açık uygunsuzluk olarak kayıtlıdır.


## Geniş modem güç koridoru

In2.Cu üzerinde **2,0 mm genişliğinde, toplam 11,6 mm** ana koridor çizildi. Üç segmentin gerçek genişliği, birbirine bağlantısı ve yük anahtarı/modem via'larına doğrudan bakır teması denetlenir. [İç katman görünüşü](preview/power-inner.png). Anahtarın kısa pin çıkışı 0,254 mm; devamı 0,635 mm olarak düzenlendi. Modülün dış yüz pad bağlantıları ve dört güç via'sı için akım/ısıl yeterlilik henüz belirlenmedi. Rapordaki tam VBAT uygunluğu bu nedenle hâlâ doğrulanmış değildir.

MCU_EN, BB_EN ve CHARGE_ALLOW yolları geniş koridor ve yeni ADC parçaları çevresinde yeniden çizildi. MCU_EN iki uç via ile In2.Cu üzerinden gider; CHARGE_ALLOW için ek geçiş via'sı In1.Cu/In3.Cu arasında kullanılır. C14 GND pediyle örtüşen eski via kaldırıldı; yerel GND dolgusu ve birleşmiş adaların düzleme bağlılığı yeniden kontrol edildi. İşlemcinin BOOT ve R201 besleme via konumları ADC çıkışına yer açmak için düzenlendi. Via-in-pad dolgu/kapama prosesi hâlâ onaysızdır.

Aday sinyal yolları `route_v10_signal_detours.py` ile 0,05 mm ızgarada, mevcut yollar/padler/via'lar ve kart kenarı engel kabul edilerek arandı. Bu arama yalnız aday üretir; yetkili kontrol KiCad DRC ve gerçek bakır bağlantısıdır. Güzergâhlar [signal-detours.json](signal-detours.json) dosyasında açık koordinatlarla kayıtlıdır. Yeniden aday aramak için önce `build_v10_board.py --skip-detours`, ardından pcbnew/numpy/Pillow bulunan Python ile arama betiği çalıştırılır. Sonrasında normal `build_v10_board.py` ve tüm ilgili DRC/bağlantı kontrolleri zorunludur; ara kart teslim veya üretim dosyası değildir.


## Modem yerel toprak dolgusu

F.Cu üzerinde (125;102,2)–(142,7;118) mm sınırları arasında yerel GND dolgusu eklendi. U601'in 1, 10, 27, 34, 36, 37, 40, 41, 45–48, 70–73 ve 88–95 numaralı 24 GND pedi aynı dolgu adası içindedir. [Dolgu kontrolü](reports/ground.json), bu adanın 26 mevcut geçişli via ile In4.Cu düzlemine bağlı olduğunu doğrular. Yeni via veya yol segmenti eklenmedi. [KiCad üst yüz görünüşü](preview/modem-ground.png).

Kart genelinde 91 GND pedi bu kontrol kapsamındadır. Diğer netlerin ped ve yollarına açıklık KiCad DRC ile tekrar denetlendi; 429 eksik bağlantı ve 2 eksik footprint kaldı, başka DRC ihlali bulunmadı. Tam kart dönüş yolları henüz bitmedi. Modem RF çıkış empedansı, anten yasak alanları, yerel dönüş empedansı ve ısıl performans doğrulanmadı; RF tasarımı bu dolguyu değiştirebilir. Kasa ve parça gövdeleri değişmedi.


## Modem gerilimi ölçüm kanalı

R19/R20 (47 kΩ / %1) ve C23 (100 nF) üst yüze alındı. Anahtarlanmış LTE_3V8 hattı R19 üzerinden bölücüye, orta nokta ESP32-S3 paket pini 7 / GPIO2'ye bağlıdır. R20 ve C23 dönüşleri gerçek GND dolgusunda kontrol edilir. [ADC bakır ve RC raporu](reports/adc-layout.json). Diğer iki ölçüm kanalı ADC_PRE ve ADC_SYS henüz yerleşmedi; bu aşama çalışan modem güç denetimi anlamına gelmez.

İdeal bölücü 3,8 V girişte 1,9 V üretir ve yaklaşık 40,4 µA çeker. Nominal RC zaman sabiti 2,35 ms, ideal %1 yerleşme süresi 10,82 ms'dir. Bunlar ölçüm değildir; kapasitör toleransı, ADC yüklemesi, kaçak ve sıcaklık dahil değildir. ADC_LTE bakırı toplam 38,281 mm ve üç geçişli via içerir. Filtre ile işlemci arasındaki yolun anahtarlama gürültüsü ve örnekleme doğruluğu doğrulanmadı; fiziksel denemede yeniden yerleşim gerekebilir.

İlk aday konum batarya şeridinin destek payıyla çakıştığı için kullanılmadı. Son R19/R20/C23 gövdeleri şeridin daha yüksek bölümünün altına taşındı; v10/v11 kasa ve batarya şeridi kesişme kontrolleri geçti. Dirençler için lehim dahil 0,6 mm, C23 için geçici 1 mm yükseklik ayrıldı; kesin parça kodları ve montaj toleransları onaylanmadı.

Aday arayıcı artık footprint içindeki via/yol yasak alanlarını da dikkate alır. ADC adayını yeniden üretmek için `build_v10_board.py --skip-adc`, ardından `route_v10_signal_detours.py --adc` kullanılır; normal kart üretimi ve tüm DRC/bağlantı kontrolleri sonrasında zorunludur.


## Açık aşırı gerilim koruması kararı

[Modem besleme koruması incelemesi](LTE.md#besleme-koruması-incelemesi) eklendi. 4,7 V TVS tek başına 4,3 V çalışma / 5 V mutlak üst sınırını koruyan bir eleman olarak kabul edilmedi. TPS259474LRPWR aktif kesme alternatifi için eşik, kaçak, direnç toleransı, sıcaklık katsayısı, akım kaybı ve ideal darbe hassasiyeti hesaplandı. Tepki süresinin garantili azamisi ve gerçek darbe şekli henüz doğrulanmadığı için parça ana PCB'ye eklenmedi; mevcut U3 korunuyor. Bu inceleme güç korumasını tamamlamaz.


## Bütün parça listesinin alan taraması

[Alan haritası](../research/whole-board-packing.png) ve [sayısal döküm](../research/whole-board-packing.json), 252 footprint'in tamamını ve mevcut v11 mekanik rezervlerini kapsar. Montaj sınırı kutuları toplamı 1.960,8 mm²; iki PCB yüzü toplamı 1.952 mm². Rezervlerle paylaşım ve kart dışına montaj sınırı taşması nedeniyle bu toplam bir sığmama ispatı değildir. 172 parçanın ortak yerleşimi çözülmedi. Büyük kamera/pil/servis konnektörleri ve hoparlör kontakları yeniden ele alınmalıdır; ayrıntılar [v11 incelemesinde](../../../docs/versions/V11.md#tam-parça-listesi-için-alan-incelemesi).

Hoparlör konumu denemelerinde kenar açıklığı, yabancı net via'sı ve C1 montaj alanı çakışmaları görüldü. Denemeler uygulanmadı; LS401 dışarıdaki çalışma alanında kaldı. Son yeniden üretimde 429 çizilmemiş bağlantı ve 2 eksik footprint dışında DRC ihlali yoktur; bu sonuç üretim onayı değildir.
