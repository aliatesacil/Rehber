# Dört yinelenen kutuplama direncinin birleştirilmesi

**6 Ekim yerleşim devamı:** [Çözümleyicide sayısal ön/arka yüz düzeltmesi ve yeni arama](../face-corrected-placement/README.md). Bu klasördeki 50 saniyelik eski kayıt tarihsel olarak korunur; yeni kontrol 179 girdiyi doğru yüz kurallarıyla tutar ve 120 saniyede `UNKNOWN` verir. Native devre ve başlangıçtaki 62 çakışma değişmedi.

Hedef **47 × 41 × 9,85 mm**, kordon ve toka dahil **en fazla 60 g**. Bu klasör, kamera/GNSS/eSIM işlevleri korunmuş **237 parçalı KiCad inceleme adayıdır**. Üretime hazır değildir.

KiCad 9 ile [rehber-pico1.kicad_pro](rehber-pico1.kicad_pro) açılır. Şema, PCB, BOM ve XML netlist aynı devreyi tarif eder. Kartın bakır yolları henüz çizilmemiştir; sayısal yerleşim denemesi PCB'ye uygulanmamıştır.

| Kontrol | Kaldırılan 100 kΩ | Korunan seri direnç | Yerel direnç: 47 kΩ → 30,1 kΩ |
|---|---|---|---|
| Sol motor | R207 | R501, 330 Ω | R502 |
| Sağ motor | R208 | R503, 330 Ω | R504 |
| Modem güç tuşu | R109 | R606, 330 Ω | R607 |
| Modem sıfırlama | R110 | R608, 330 Ω | R609 |

Kalan dirençler **Panasonic ERJ1RHD3012C, ±%0,5** olarak tanımlandı. Eski devrede kapının gördüğü nominal kapatma direnci `47k || (330 + 100k) = 32,006 kΩ` idi; yeni devrede 30,1 kΩ. Seri direnç korunur. [Hesap](electrical-screen.json), belirtilen direnç toleransları altında iki düğüme pozitif kaçak akım uygulanması durumunda yeni devrede gerilimin daha düşük olduğunu denetler. Aktif komut başına ideal 3,3 V yükü yaklaşık **5,72 µA artar**; bu değişiklik pil ömrü kazancı olarak sunulmaz.

Bu karşılaştırma sıcaklık boyunca gerçek MOSFET kapanmasını, enerjisiz GPIO davranışını veya modem sıfırlama eşiklerini kanıtlamaz. Üretici kaçak/kapı eşik verilerinin ölçüm koşulları sınırlıdır. Besleme yükselmesi, kapanma, brownout ve drain geçişleri için fiziksel doğrulama gerekir. Mevcut örnek üretilememe durumu nedeniyle bu testler yapılmadı.

[Bağımsız denetim](reports/check.json): 237 parça, 771 bağlı pin-net ve ERC'de sıfır ihlal. Dört kaldırılan direnç dışında hiçbir eleman silinmedi; kalan PCB geometrisi ve pin-netleri değişmedi. Sekiz elektriksel yakınlık kuralı, üç zorunlu çakışmama kuralı, kasa/anten/pil rezervleri korundu.

Dört direncin toplam avlu rezervi **5,076864 mm²**. Bu değer kesintisiz kullanılabilir alan veya kazanılmış bakır yol alanı değildir. Sayısal modelde 179 yerleşim girdisi ve 124 bağımsız R/C kalır; hiçbir kalan eleman isteğe bağlı atılmaz. Eski konumları koruyan [başlangıç adayında](seed.json) çakışma sayısı 65'ten **62'ye** iner. Tüm 179 girdinin zorunlu olduğu [50 saniyelik ortak arama](all-required-cp.json) `UNKNOWN` ile sonuçlandı: geçerli çözüm üretmedi, imkânsızlık kanıtı da vermedi. Tam sığma ve 60 g doğrulanmış değildir.

Motor yazılımında `gpio_reset_pin()` çağrısı kaldırıldı. Bu çağrı dahili yukarı çekmeyi etkinleştiriyordu; yerine LOW yazılıp iki dahili çekme devre dışı bırakılarak GPIO çıkışı seçilir. LOW yazılamazsa eski HIGH değerini çıkışa vermek yerine giriş durumuna geçiş denenir; diğer motoru kapatma işlemi de sürdürülür. Kaynak davranışı [kullanılan ESP-IDF revizyonunda](https://raw.githubusercontent.com/espressif/esp-idf/07e9bf49/components/esp_driver_gpio/src/gpio.c) kontrol edildi. Otuz host senaryosu, tek çağrı hatası ve yeniden deneme dahil geçti; önceki uygulama yukarı çekme kontrolünde hatayı yeniden üretti; bunlar gerçek motor ölçümü değildir. Eşleşen firmware klasörü `release/firmware/pico1-wlp-ov3660-experimental`. [Birleşik doğrulama kaydı](reports/release-check.json), dört güncel derlemenin kaynak ve dosya özetlerini denetler.

Önceki kamera eşik incelemesinin kaynak düzeltmesi: `neighborhood-repair/architecture-leads.json`, klasik ESP32-PICO dokümanına bağlanmıştı. Buradaki U201 **ESP32-S3-PICO-1-N8R2**'dir. Doğru [S3-PICO veri sayfası, s.18](https://documentation.espressif.com/esp32-s3-pico-1_datasheet_en.pdf) de nominal `VIH = 0,75 × VDD` verir. Sayısal karşılaştırma değişmez; kamera seviye çeviricileri korunur. Eski raporların kaynak özetleri değiştirilmedi, düzeltme bu adayın hesabına kaydedildi.

Yeniden oluşturma ve denetim:

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_bias_consolidation.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/bias-consolidation/candidate.net.xml hardware/v10/research/bias-consolidation/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/bias-consolidation/reports/erc.json hardware/v10/research/bias-consolidation/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_bias_consolidation.py
python3 scripts/hardware/screen_v11_gate_bias.py
```
