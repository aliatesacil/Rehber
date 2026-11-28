# Hareketli kapak için ayrı kamera devresi — 27 Ekim 2026

[KiCad projesi](rehber-moving-camera.kicad_pro), [şema](rehber-moving-camera.kicad_sch), [PCB](rehber-moving-camera.kicad_pcb), [çekirdek görünüşü](preview/bridge-core.png), [sekiz sayfa görünüşü](preview/schematic-contact-sheet.png).

**65 kart referansı: 46 mevcut kamera parçası ve 19 yeni köprü parçası.** Kamera modülünün iç parçaları bu sayıda değildir; J701 üzerindeki OV3660/5034802400 ifadesi doğrulanmış modül SKU'su veya lens/mating seçimi sağlamaz. Ana v26 384 referanslı devre, firmware ve mekanik dosyaları korunur. Bu ayrı alt kartta bağlantı planı kuruldu; ana karttan 46 kamera parçası henüz silinmedi veya fiziksel olarak taşınmadı. İki projedeki kamera46'yı ürün BOM'unda iki kez saymayın.

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı sınır47 ×41 ×9,85mm, tek24mm asimetrik55/145mm kordon/toka dahil≤60g. PCB'nin125 ×220mm çerçevesi **inceleme alanıdır**; bileklik kart ölçüsü veya gövdeye yerleşim değildir. Ref etiketleri F.Fab katmanında, inceleme yazısı Dwgs.User'dadır. Bakır yollar çizilmedi.

## Gerçek bağlantılar ve korunan kamera

U1801, ESP32-S3-PICO-1-N8R2'dir. Önceki adayın üretici pin numaralı sembolü ve mühendislik lehim alanı yeniden kullanıldı; bu land pattern üretici onaylı değildir. Yerel22uF C1801,100nF C1802,10k/1uF EN RC, BOOT/JTAG/SPI voltaj strap adayları ve servis kontakları eklendi. İlgili MPN alanları native şemada ve BOM'dadır. RF pini NC: radyo init etmeyen firmware varsayımı vardır; RF terminasyonu/EMC/onay incelenmiş sayılmaz.

| İşlev | S3 GPIO | SiP pad |
|---|---|---|
|D0–D7|4–11|9–16|
|XCLK/PCLK/VSYNC/HREF|12/13/14/15|17/18/19/21|
|SDA/SCL|16/17|22/23|
|RESET_N/PWDN|18/21|24/27|
|UART TX/RX|38/39|43/44|
|CORE/ANALOG/IO enable|40/41/42|45/47/48|

GPIO38/39 mevcut native seri firmware ile eşleşir. Kamera pin adayı ve üç enable pini native firmware'e henüz seçilip bağlanmadı; mevcut kamera/seri yeterlilikleri false ve UART varsayılan kapalı kalır. Yeni devre tek başına kamera başlatmaz.

Kamera46 içindeki tüm pin işlevleri/tipleri/değerler korundu. Yalnız sınır ağları MCU_3V3→BRIDGE_3V3 ve PWR_SDA/SCL→BRIDGE_CAM_SDA/SCL olarak değişti. Üç mevcut kamera LDO'su, dört TXU0104, TCA9406, seri dirençler, bypasslar ve FPC pinleri korunur. SiP yerel pinleri bunlara bağlandı. Yeni100k çekmeler CORE/ANALOG/IO EN, reset ve XCLK'yi düşük; PWDN'yi yüksek tutmayı hedefler. Bu nominal pull düzeni rail sıralaması veya güç kapalı kaçak ölçümü değildir.

J1801 dört kontak rezervidir:1BRIDGE_3V3,2GND,3BRIDGE_UART_RX,4BRIDGE_UART_TX. Sabit taraftaki J1702 ağ sırasıyla eşleşir; gerçek flex/konnektör/pin yönü/geri dönüş/strain relief seçilmedi. J1802 sekiz servis kontağı rezervi USB,ROM UART,EN,BOOT ve güç içindir; fiziksel fixture seçilmedi. Kontak alanları geçici olduğundan alan hesabında kalıcı üretim geometrisi gibi kabul edilemez.

## Yerel bus ve güç sınırı

Yeni SDA/SCL2,2k pull-up'ları BRIDGE_3V3'e gider; eski ana kart I²C pull-up'ları bu alt karta taşınmış varsayılmaz. [TI TCA9406 RevG](https://www.ti.com/lit/ds/symlink/tca9406.pdf), iki porttaki SDA/SCL'lerde dahili10k pull-up bulunduğunu belirtir. Bu dirençler hesaptan çıkarılmadı: nominal yüksek taraf2,2k∥10k≈1,80k; düşük taraf mevcut4,7k∥10k≈3,20k. İç direnç toleransı, bus kapasitesi, edge hızlandırıcı, sink/VOL, güç sıralaması ve backfeed ölçülmedi. Nominal paralel hesap I²C uygunluğu değildir.

[Espressif v1.2](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf) N8R2/pad tablosu temel alınır. Harici22uF'nin etkin C/ESR/inrush'ı, EN RC'nin eşik/discharge/rampa davranışı ve fiziksel GPIO açılış seviyesi doğrulanmadı. Host güç adayının≥380mA alt akım sınırı ile SiP+kameranın gerçek yükü henüz yeterlilik kazanmadı. Bayraklar BRIDGE_3V3/GND dış besleme varsayımıdır; güç kaynağı veya ölçüm kanıtı değildir. Üç enable'nin sürücüsü/rail izleme/reset/READY/boot zamanlaması ve native READ akışı açık.

## Native denetim ve alan taraması

- 65 şema referansı/65 footprint;270 pin–ağ düğümü. ERC0 hata/0 uyarı; şema–PCB paritesi0. Exclusion eklenmedi.
- 8 geometri DRC ihlali: mevcut U704–U707 TXU0104 iç pad çiftleri0,1741mm; genel0,2mm kuralına göre korunmuş ihlallerdir. Yeni SiP için yalnız U1801 iç pad çiftlerine koşullu0,15mm kuralı vardır; üretici/proses onayı değildir. Diğer kurallar gevşetilmedi.
- Tam native bağlantı grafiğinde182 çizilmemiş kenar; JSON da182 gösterir. Track/via0. Geometri denetimi yönlendirme, termal veya sinyal bütünlüğü onayı değildir.
- 50 bağımsız negatif bağlantı mutasyonu reddedildi. Kamera46 pin/net/işlev/değerleri, host port sırası, sabit native UART GPIO'ları ve yerel default/pull bağlantıları denetlendi. Kaynak footprint dosyalarında yalnız kütüphane adı token'ı değişti; gövde/pad/courtyard geometrisi korunur.
- Çizgi kalınlığı dahil courtyard kutusu toplamı: kamera46 **178,7848mm²**, köprü19 **120,8013mm²**, toplam **299,5861mm²**. Eski kamera makro kutusunun21,2×12,5mm izdüşümü265mm². Bütün65parçayı tek yüzde, bu kutular çakışmadan o dikdörtgene koyma kabulü **34,5861mm² kısa** kalır. Kamera modülünün fiziksel gövdesi/izleri/kenar rezervleri dahi bu iyimser kapasiteden düşülmedi. Çift yüz, daha küçük gerçek kontak veya başka mimari için evrensel imkânsızlık kanıtı değildir; uygun yerleşim bulunmadı.

Gövde/PCB kalınlığı ve yeni hareketli kart kütlesi hesaplanıp doğrulanmadı. V21 kavrama/tutma hesabındaki eski6g hareketli yük bu aktif kartı içermez; önceki kuvvet veya57,4g pilot bütçesi yeni kart/sağlıkla geçerli toplam kabul edilemez. Servo güvenliği/kuvvet/tutma/çevrim/ter/düşme ve ergonomi yeterlilikleri açılmadı.

## Yeniden üretim ve kapsam

KiCad9.0.2 CLI ve pcbnew runtime dış bağımlılıktır. Yerel örnek komut:

```sh
LD_LIBRARY_PATH=/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu PYTHONPATH=/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/hardware/build_moving_camera_circuit.py
```

Aynı ortamla `check_moving_camera_circuit.py` çalışır. PNG'ler için CairoSVG/Pillow ortamından `render_moving_camera_circuit.py` kullanılır. Builder/checker dondurulmuş aşamanın üzerine yazmaz. Paket ayrı kaynak ağacında ve ZIP'ten native build/check tekrarıyla sınanır; native dosya UUID/tarihleri için byte eşitliği iddia edilmez. Native şema ve staging PCB görünüşleri gözle incelenir; fiziksel numune,3D montaj veya üretim onayı yoktur. Ana kart routing/sığma, dinamik bağlantı ve gerçek optik/OCR/TTS/eSIM/sağlık ölçümleri tamamlanmadı; hedef tamamlanmış sayılmaz.
