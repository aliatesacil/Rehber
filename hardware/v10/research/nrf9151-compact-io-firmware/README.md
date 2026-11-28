# PCAL6416AEX1Z için ayrı firmware kaynağı

47 × 41 × 9,85 mm / kordon ve toka dahil ≤60 g hedefindeki
[koşullu 238 parçalı KiCad adayının](../nrf9151-compact-io-escape/full-candidate/rehber-v11-compact-io.kicad_pro)
kontrol entegresine uygun [kaynak uygulama](../../../../firmware/esp32/RehberV11CompactIO/RehberV11CompactIO.ino)
hazırlandı. Tam PCB yerleşimi ve yolları tamamlanmış değildir.

U101 PCAL6416AEX1Z için ADDR=GND ve 7-bit I²C adresi **0x20** kullanılır.
TPS63811 adresi **0x75** korunur. HAL eski IOX adresi 0x74 ve alternatif
0x21 adresini reddeder. Eski 0x74 hedef ikilileri bu KiCad adayı için uygun
değildir; yeni kaynak adına kopyalanmış veya yeniden adlandırılmış bir ikili yoktur.

Başlangıçta yönler INPUT, latch FF/FF, polarity 00/00 ve 13 statik Agile
kontrol yazmacı reset değerleriyle doğrulanır. Güvenli çıkış latch'i 08/00,
push-pull, kapalı iç pull/latch, maskelenmiş IRQ ve varsayılan sürüş gücü
yazılıp geri okunur; en son yönler değiştirilir. Kullanılmayan 8/10/14
bitleri LOW kalır. Çalışırken 13 ek kontrol yazmacı da her çıkış komutundan
ve giriş örneklemesinden önce denetlenir. Dinamik IRQ durum yazmaçları
4C/4D sabit sıfırla karşılaştırılmaz. Bu uygulama IRQ yerine girişleri sorgular.

Kamera, GPS, LTE/TLS üzerinden JPEG/HTTP aktarımı, MP3, Android rota ve
RCF1 ayar aktarımı, 80/240 MHz bekleme politikası değişmedi. Aynı dizine
alınan başlıklar, eski dizindeki quote-include ile yanlış adresli kontrol
sınıfının seçilmesini önler. Sketch'in tek metin farkı test HAL'inin
seçilebilmesi için ilk include'un açı parantezli olmasıdır. Yeni yazmaç
arızalarında da kamera çalışanının temizliği ve I²S durması tamamlanmadan
fiziksel IOX reseti uygulanmaz; ana besleme erken kesilmez.

Masaüstü ASan/UBSan doğrulaması:

- 1.228 kontrol/probe senaryosu; 827 gerçek HAL işleminde hata konumu.
- Ek 13 yazmacın her bitinde başlangıç ve çalışma arızası: 208 durum;
  dinamik IRQ durumunu yanlış yapılandırma saymayan bir durum.
- 30 gerçek ESP32 HAL senaryosu; IDF/Wire çağrıları taklit edilir.
- 13 bekleme politikası grubu.
- 51 gerçek sketch senaryosu: önceki 36 akış, kamera/ses sırasında iki Agile
  bozulması, beklemede 13 yazmacın her birinde bozulma. Gerçek Nordic C
  aktarım backend'i bağlanır; GPIO, GNSS, socket, sertifika ve decoder API'leri
  taklit edilir. Android APK ve protokol korunur.

[Sonuçlar](reports/check.json) ve [derleme durumu](reports/target-build.json)
ayrıdır. **Yeni ESP32 hedef derlemesi UNAVAILABLE:** sabit Arduino ESP32
3.3.2 platformu önceki geçici dizinde bulunmuyor. Bu aşama kaynak ve masaüstü
testidir; yeni yüklenebilir ikili, fiziksel çalışma veya canlı OCR doğrulaması
iddia edilmez. Önceki derlenmiş Nordic profili ve eski ESP32 ikilileri korunur.

`python3 scripts/tests/check_v11_compact_io_firmware.py --sdk /tmp/rehber-compact-io-sdk-headers`
testleri çalıştırır. Altı resmi Nordic dosyasının sabit v3.2.4 URL ve SHA256
değerleri [sdk-headers.json](sdk-headers.json) içindedir; beş dosya önceki
kanıtla birebir aynı SHA256 taşır. Bu altküme tam SDK veya Nordic hedef
derlemesi değildir. `scripts/firmware/build_v11_compact_io_firmware.py` gerçek ESP32
hedef derlemesi içindir; eksik platformda açık hata döndürür.

Temel kaynaklar: [NXP PCAL6416A Rev7.1, tablolar 6 ve 9–29](https://www.nxp.com/docs/en/data-sheet/PCAL6416A.pdf),
[Nordic NCS v3.2.4 manifesti](https://github.com/nrfconnect/sdk-nrf/blob/v3.2.4/west.yml).
Yerel NXP PDF ve EX1 pin/net eşlemesi önceki incelemede dondurulmuştur.

Fiziksel I²C zamanları, 25 ms örnekleme sınırı, reset/pull davranışı, brownout,
USB uyandırmalı gerçek uyku ve watchdog doğrulanmadı. Tüm elektroniklerin
sığması, HDI üretim kabulü, kamera/FPC, RF/anten, Türkiye eSIM/IMEI/operatör
kabulü, gerçek toplam ağırlık ve pil ömrü açık kalır. Numune üretilemediği
için bunlar ölçülmüş sonuç değildir; hedef tamamlanmış sayılmaz.
