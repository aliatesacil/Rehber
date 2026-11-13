# Sağlık sensörü kontrol arayüzü — 23 Ekim 2026

[KiCad projesi](wrist-vitals-control-integrated.kicad_pro) üç alt sayfa içerir: MAX86141 optik AFE, MAX32664C hub/I²C ve kontrol seviye arayüzleri. Semboller gömülüdür. Ana 310 parçalı kart değiştirilmedi; bu alt devre üretime hazır değildir.

MFIO için U1504 **TXS0102DCUR**, reset için U1505 **SN74LVC1G07DCKR** eklendi. TXS'nin yalnız ikinci kanalı kullanılır; DCU paketinin pin dizilimi DQE ile karıştırılmamalı. Resetin 100 nF filtresi ayrı açık drenaj tamponu üzerinden sürülür; R1511 100 Ω proje değeridir. Hub reseti 3,3 V ile sürülmez. Reset bırakma girişi 100 kΩ ile düşük tutulur. Bu varsayılan, tampon beslendiğinde reseti etkin tutar; bütün güç sıralamalarının fiziksel kanıtı değildir.

MFIO üzerindeki harici pullup 100 kΩ seçildi; TXS etkin olduğunda iç pullupları da devreye girer. TXS ve TCA9406 ortak enable hattını kullanır; mevcut 100 kΩ pulldown açılışta kapalı tutar. Yazılım iki besleme kararlı olana kadar enable'ı düşük tutmalı, boot modunu hazırlayıp reseti bırakmalı ve üreticinin protokol zamanlamasını izlemeli. MCU MFIO'yu okumadan önce hattı bırakmalı. Kapasitif yük, yükselme süresi, düşük seviye akımı, gürültü ve besleme kapalıyken davranış henüz ölçülmedi.

[Kontrol sonucu](native-check.json): 66 IC terminali, beş SPI/kesme yolu, ayrı voltaj ağları, VCORE'un yalnız bypassa bağlı olması, DNC/NC ve referans çakışmaları denetlendi. Devrede 25 kısmi fiziksel sembol var; bu tamamlanmış BOM değildir. Ana kartın mevcut I²C pullupları 3,3 V'a bağlı olduğundan I²C için TCA9406 korunur. Yeni bağımsız I²C sürücüsü açılmamalı; mevcut bus sahibi kullanılmalı.

| İşlev | Aday GPIO | U201 ball |
|---|---|---|
| Reset bırakma | PE7 | H8 |
| MFIO | PE8 | J9 |
| Ortak enable | PE9 | K8 |

Bu üç ball mevcut ana kart XML'inde boş; mevcut BoardPins.h atamalarında kullanılmıyor. **Yalnız öneridir:** ana şema/PCB ve firmware üzerinde tahsis yapılmadı. Ball E7 ile GPIO PE7 aynı şey değildir. Diğer alternatif işlevler, reset durumları, rail sahipliği ve sürücü entegrasyonu tamamlanmalı.

Kaynaklar: [ADI MAX32664](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf), [TI TCA9406](https://www.ti.com/lit/ds/symlink/tca9406.pdf), [TI TXS0102 Rev L](https://www.ti.com/lit/gpn/TXS0102), [TI SN74LVC1G07](https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf). TXS OE'nin 1,8 V'a referanslı eşikleri, Rev L önerilen çalışma tablosundaki 5,5 V üst sınırıyla birlikte değerlendirildi; 3,3 V kontrol bu tablo içindedir. Kaynak pin tabloları metinden incelendi; PDF görsel çapraz kontrolü bekliyor. KiCad root/hub/kontrol sayfalarının dışa aktarılan görünüşleri incelendi.

Gerçek ayak izleri/pad geometrisi, regülatörler/güç anahtarları, kesin kristal ve optik LED/fotodiyotlar, IMU/algoritma profili, hub sürücüsü, tüm PCB yerleşimi ve sağlık ölçümü tamamlanmadı. Tıbbi doğruluk iddiası yok. Servo, kamera ve batarya tamamen ana gövdede kalır. 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefi korunur; 57,4 g mekanik pilot bütçesine bu sağlık donanımı dahil değildir. Tam sığma, ağırlık, pil ömrü ve sıkışma/dayanıklılık henüz doğrulanmadı.
