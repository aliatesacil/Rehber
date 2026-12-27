# Bilekliğin bağımsız GPS’i — v0.2

> Bu belge v0.2'nin elle yüklenen rotasını anlatır. Bugünkü saatlerde (v13, v14, v82) yol ücretsiz haritadan gelir: [YOL_TARIFI.md](YOL_TARIFI.md).

Konumu SAM-M10Q-00B bulur; Android konumu veya internet gerekmez. Bilekliğin işlemcisi flash hafızadaki rotayı takip eder. Telefon kamerasıyla yazı okuma ayrı bir işlev olarak devam eder. Otomatik adres/harita arama, engel tespiti, pusula ve yeniden rota hesaplama bulunmaz.

## İki kartın montajı

Ana kart `hardware/v02/rehber.kicad_pro`, anten kartı `hardware/v02/gnss/rehber.kicad_pro` ile açılır. İkisinin şeması, PCB’si, yerel kitaplıkları, BOM’u, Gerber’i ve delik dosyaları vardır. GPS kartının tek başına işlemcisi/pili yoktur; bilekliğin ana kartına bağlı bir parçasıdır. PCB 50 × 50 mm, 2 katman, 1 mm FR-4 önerisidir. U3 parça değeri **SAM-M10Q-00B**; KiCad’deki M8Q ile uyumlu pad geometrisi kullanılmıştır. U4 **AP2112K-3.3TRG1 / SOT-23-5**, pin 1 VIN, 2 GND, 3 EN, 4 NC, 5 OUT.

| Ana kart J5 | GPS kartı J6 | Hat | Ana işlemci |
|---|---|---|---|
| 1 | 1 | VBAT, anahtardan sonra korumalı 1S pil | — |
| 2 | 2 | GND | GND |
| 3 | 3 | GPS_EN | D10 |
| 4 | 4 | GPS_TX, GPS’ten çıkan veri | D7 / RX |
| 5 | 5 | GPS_RX, GPS’e giden veri | D6 / TX |

Düz 1:1 kablo kullan; pin 1 kare peddir. Kablo ≤100 mm, yalıtılmış ve çekme yükünden korunmuş olmalı. Düşük profilli başlık veya pedlere doğrudan lehimlenmiş kablo kullanılabilir. Konektöre yalnızca ölçülmüş doğru polaritede enerji ver. **GPS modülü 4,2 V pil gerilimine doğrudan bağlanmaz**; pil yalnızca AP2112 girişine gider. VCC ve V_IO ortak 3,3 V rayından beslenir. V_BCKP açık bırakılmıştır; ayrı yedek pil yoktur. Boşta D10 düşük, UART uçları yüksek empedanstadır; böylece kapalı modüle veri pininden enerji gitmez.

Anten seramiği gökyüzüne, alt GND düzlemi cilde bakar. GPS kartını ana kartın BLE anteninin üstüne/altına istifleme; kayışta ayrı kutuda taşı. Anten üzerinde metal, pil veya motor bulunmamalı. `mechanical/gps_pod.scad` 58 × 58 × 19 mm kutu taslağıdır; üst kapağın iç yüzeyi ile seramik arasında en az 5 mm boşluk bırakılır. Bu ilk prototip hacimlidir; anten performansı ölçülmeden kart küçültülmedi. Baskı/ölçü uyumu henüz denenmedi.

## Bir kere rota yükle

1. v0.2 firmware’i yükle. Ana kartta STOP artık **D8**’dir. v0.1 PCB/firmware karışımı kullanılmaz.
2. `docs/examples/routes/template.json` dosyasını kopyala. Gerçek, yürünerek kontrol edilmiş rotanın koordinatlarını yaz. Denetim gerçekten yapıldıktan sonra `walked_and_reviewed:true` yap. Şablon koordinatlarıyla yürüme.
3. Bağımsız rota 2–100 nokta içerir. İlk `cue:3`, son `cue:4`, ara noktalar 1/2/3; komşu noktalar 25–200 m olmalı. Enlem −85…85, boylam −180…180. Dönüş talimatı, o noktada yapılacak harekettir. Sözlü `instruction` yalnız Android’de kullanılır; bileklikte ses çıkışı yoktur.
4. Anahtarı ON yap, USB bağla; motorlar ve bağımsız GPS kapanır. Python ortamında `pip install pyserial==3.5` kur.
5. READ düğmesini basılı tutarken aşağıdaki komutu çalıştır. `OK` / “Rota flash hafızaya kaydedildi” yanıtına kadar tut. Seri portu kendi cihazına göre değiştir.

```sh
python3 scripts/common/route_upload.py kendi-rotam.json --port /dev/ttyACM0
```

Dosyayı donanıma göndermeden doğrulamak için:

```sh
python3 scripts/common/route_upload.py kendi-rotam.json --output /tmp/rotam.bin
```

Yükleyici rota doğrulaması ve CRC32 uygular. Firmware tekrar doğrular, geçici dosyayı flash’a yazar ve okuyarak kontrol eder; sonra LittleFS atomik yeniden adlandırmasıyla etkin rotayı değiştirir. Başarısız/yarım yüklemede önceki rota korunur. Gerçek güç kesintisi testi kabul planındadır. Bluetooth üzerinden rota yazılmaz. Fabrika sıfırlaması/flash silme rotayı silebilir; normal açma kapama silmez. Hazır firmware’de örnek yürüyüş rotası etkin değildir.

## Telefonsuz kullanım

- USB’yi çıkar; cihazı ON yap. **READ’i tek başına 3 saniye tut**. Bu hareket telefon bağlı olsa da bağımsız GPS modunu seçer. İlk altı kısa sol titreşim uydu/rota bekleme bildirimidir. Başlangıç konumuna gidip doğru başlangıç yönünü önceden doğrula; cihaz dururken baktığın yönü ölçmez.
- GPS açık alanda konum bulana kadar bekle. Başlangıç noktasına 20 m içinde olma şartı vardır; başlangıç talimatı, 12 m içine giren iki farklı ölçümden sonra verilir. Devamında aynı koşulla sıradaki noktanın sol/sağ/düz/varış deseni verilir.
- **Altı kısa sol titreşim**, konum veya rota koşulunun uygun olmadığını bildirir; dönüş komutu değildir. Yönlendirme beklerken 15 saniyede bir tekrarlanır. Yalnızca sinyal düzeldi diye yolun güvenli olduğu varsayılmaz.
- Geçerli 3D çözüm, en az 5 uydu, ≤12 m tahmini yatay hata, ≤5 saniye yaş ve ≤3,5 m/s hız gerekir. Rota segmentinden >25 m uzaklaşınca yön komutları duraklar. Tekrarlanan GPS zaman damgası ikinci ölçüm sayılmaz. Alıcı 3 dakika kullanılabilir konum vermezse GPS kapanır; READ ile yeniden başlatılır.
- Bağımsız modda kısa READ son yön desenini tekrarlar; bekleme sırasında yön tekrarlanmaz. **STOP her zaman takibi ve GPS’i durdurur.** Varış deseninden sonra GPS kapanır. USB veya düşük pil de bağımsız modu kapatır.
- Telefonun kapanması, uygulamadan çıkılması ve Bluetooth kopması bu modu etkilemez. Android bağlıysa pil, bağımsız GPS/bekleme ve hafızada rota durumunu gösterir. Uygulamadaki DURDUR da iki modu kapatır.
- Telefonlu moda dönmek için telefon bağlantısı açıkken iki düğmeyi 1,5 saniye birlikte tut. Bu, bağımsız GPS’i kapatır. Telefonlu modda kısa READ kamera, 1–3 saniyelik basış son sözlü metni tekrar işlevini görür.

## Güç ve doğrulama

500 mAh pil, %80 kullanılabilir kapasite, 3 mA taban, 18 mA ilave GPS/UART yükü ve 300 kısa titreşim/gün varsayımıyla: GPS günde 2 saat açıkken **yaklaşık 88 saat**, sürekli açıkken **yaklaşık 19 saat** hesaplanır. Akım/pil süresi henüz ölçülmedi. Uydu arama ve antenin bilekte gölgelenmesi sonucu değiştirebilir. `scripts/common/power_budget.py` parametreleri gerçek ölçümle değiştirilmelidir.

Alıcı ilk açılışta 9600 baud, 8N1 kullanır. Firmware RAM’e UBX-CFG-VALSET gönderip NMEA çıkışını kapatır ve 1 Hz UBX-NAV-PVT açar. OTP yazılmaz. UART alıcısı uzunluk ve checksum denetimli, sınırlı tamponludur. Gerçek donanımda UART akışı, güç kapama akımı, ilk konum süresi, motor/BT paraziti ve saha doğruluğu henüz test edilmedi. DRC/ERC geçmesi RF performansını veya yürüyüş güvenliğini kanıtlamaz.
