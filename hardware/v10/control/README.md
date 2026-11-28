# İşlemci pin planı ve kontrol alt devresi

**Tam bileklik şeması veya üretim PCB'si değildir.** `rehber-v10-control.kicad_pro` dosyası KiCad'da açılır. 17 gerçek parça içerir: TCA9539RTWR, 14 kutuplama direnci ve iki besleme kondansatörü. Güç alt devresi ayrı `../power/` projesindedir. Bu bağımsız alt devre korunur; güç ve işlemciyle birleşik güncel şema `../electrical/` klasöründedir.

`pin-map.json` ve bundan üretilen `firmware/esp32/RehberV10/BoardPins.h`, ESP32-S3FH4R2 için 35 GPIO atamasını tutar. Kamera sekiz bit verisi sensörün **D2–D9** pinlerinden alınır. GPIO26–32 paket içindeki Quad flash/PSRAM'a ayrılmıştır. GPIO45 şarj izni için kullanılacaksa açılış boyunca LOW tutulmalıdır; şarj ARM direnci hâlâ takılmayacaktır. Bu tablo işlemcinin besleme, kristal, RF veya USB devresinin tamamlandığı anlamına gelmez.

TCA9539 adresi A0=A1=GND ile `0x74`; güç dönüştürücü `0x75`, şarj entegresi `0x6A`, kamera `0x30`. Kamera SCCB ile güç I²C'sinin yazılımda ortak kullanımı ve kamera kapalıyken hat izolasyonu henüz doğrulanmadı.

Kontrolcü sıfırlanırken çıkışlar giriş olur; dış dirençler varsayılan seviyeyi belirler. GPIO48, genişleticinin RESET pinini sürer. Sürücü I²C hatasında bu pini LOW yapar, hatayı kilitler ve açık yeniden başlatma isteği bekler. Her MCU sıfırlama biçiminde GPIO'nun serbest bırakıldığı varsayılmamalıdır: watchdog, CPU-only reset ve deep-sleep hold davranışı gerçek hedefte doğrulanmalıdır.

Sürücü önce iki çıkış yazmacını, sonra yön yazmaçlarını kurar; açılışta tüm çıkışları HIGH yapan fabrika yazmacı yanlışlıkla etkinleştirilmez. 50 ms denetim ve her komut öncesinde geri okuma vardır. **Bu sürücü kamera/modem güç sıralamasını uygulamaz.** `CAM_*_CMD`, `MODEM_*_CMD` ve modem durum hatlarının uygun gerilim alanı izolasyonu sonraki devrede yapılmalıdır. Expander komutu doğrudan enerjisiz kamera girişine bağlanmamalıdır.

KiCad ERC sonucu: **1 hata, 6 uyarı**. Hata, ayrı alt devrede SCL sürücüsünün bulunmamasıdır; uyarılar diğer sayfalara bağlanmayı bekleyen arayüz etiketleridir. İstisna tanımlanmadı. Dış beslemeyi belgelemek için yalnız 3,3 V ve GND üzerinde güç bayrağı kullanıldı. XML netlistindeki 57 parça-pin bağlantısı ayrıca denetlendi.

RTW0024B footprint'i üretici çizimindeki 2,45 mm merkez pad ile üretildi; 2,7 mm merkez pad'li başka RTW footprint'i kullanılmadı. Gövde azamisi 4,15 × 4,15 × 0,8 mm, courtyard 5 × 5 mm. Stencil ve termal via uygulaması üretim sürecine göre incelenmelidir. **Bu yeni parça mevcut mekanik yerleşime henüz eklenmedi; önceki kutu-sığma ve kütle hesapları tam bileşen uyumunun kanıtı değildir.**

Kaynaklar: [TI TCA9539, SCPS202C](https://www.ti.com/lit/ds/symlink/tca9539.pdf), [Espressif ESP32-S3 veri sayfası](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf), [Arducam OV2640 bağlantı tablosu](https://blog.arducam.com/ov2640-vs-ov7670-detailed-comparisons-and-resources/). Kamera DVDD regülatör modu, gerçek FFC yönü ve konnektör yerleşimi açık konulardır.

Yeniden üretim: `source scripts/env.sh`, ardından `python3 scripts/hardware/build_v10_control.py`. KiCad CLI ile ERC ve XML netlist dışa aktarımından sonra `python3 scripts/hardware/check_v10_control.py`. Sürücü testi: `g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined tests/app/control_expander_v10_test.cpp -o /tmp/control-expander-v10-test`; `ASAN_OPTIONS=detect_leaks=0 /tmp/control-expander-v10-test`. Test, gerçek zamanlama veya elektriksel performans ölçümü değildir.

Birleşik işlemci devresi sırasında fiziksel pin eşlemesi düzeltildi: GPIO48 bacak36, GPIO47 bacak37. `pin-map.json` güncellendi; yazılım GPIO numaraları değişmedi.

GPS entegrasyonunda önceki boş bit11, GNSS_IO_EN çıkışına; bit15, GNSS_PG girişine ayrıldı. Çıkış maskesi 0x0BFF; PG pullup'ı GNSS_EN hattına bağlıdır. Sürücü ve 79 host senaryosu buna göre güncellendi.
